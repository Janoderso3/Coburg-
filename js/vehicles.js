// Baufahrzeuge: Fahrdynamik, Bodenkontakt, Hydraulik, Löffel/Schaufel/Schild, Mulde, Fahrmischer
import { clamp, lerp, approach, damp, wrapAngle } from './util.js';
import { MAT, MAT_NAME, MAT_DENSITY, MAT_HEX } from './terrain.js';
import { MATS, PartBuilder, makeTrack, makeWheel, HydCylinder, makeBeacon } from './models.js';
import { looseMaterial, setLooseKind } from './soiltex.js';
import { BucketFx, BedHeap } from './loadfx.js';

const G = 9.81;
const _v = new THREE.Vector3();
const _v2 = new THREE.Vector3();
const _v3 = new THREE.Vector3();
const _n = new THREE.Vector3();
const UP = new THREE.Vector3(0, 1, 0);
const _mb = new THREE.Matrix4();

// Kotflügel als Bogen aus kurzen Blechstücken (YZ-Ebene um Radmitte cy/cz, Winkel ab vorne nach oben)
function fenderArc(pb, mat, x, cy, cz, r, w, a0, a1, n = 6, t = 0.05) {
  const seg = 2 * r * Math.sin((a1 - a0) / n / 2) + 0.03;
  for (let i = 0; i < n; i++) {
    const a = a0 + ((a1 - a0) * (i + 0.5)) / n;
    pb.box(mat, w, t, seg, x, cy + Math.sin(a) * r, cz + Math.cos(a) * r, Math.PI / 2 - a, 0, 0);
  }
}

// Werkzeug mit Schneidkante (Tieflöffel / Ladeschaufel)
// Bodenschicht nach Härte (für die Anzeige)
function soilName(hd) {
  if (hd >= 3) return 'Fels';
  if (hd >= 0.95) return 'Lehm, zäh';
  if (hd >= 0.5) return 'Mutterboden';
  return 'lose Erde';
}

class Bucket {
  constructor(vehicle, group, o) {
    this.v = vehicle;
    this.world = vehicle.world;
    this.group = group;
    this.cap = o.cap;
    this.width = o.width;
    this.tipL = o.tip;
    this.heelL = o.heel;
    this.openL = o.open; // Öffnungsrichtung (lokal)
    this.tipDirL = o.tipDir;
    this.power = o.power; // Abbruchkraft
    this.dig = o.dig || (o.power >= 100 ? 1 : 0.75); // Reißkraft beim Graben (Bagger 1, Radlader-Schaufel 0,75)
    this.hardness = 0;
    this.load = 0;
    this.mat = MAT.SOIL;
    this.tip = new THREE.Vector3();
    this.heel = new THREE.Vector3();
    this.prevTip = null;
    this.vel = new THREE.Vector3();
    this.openN = new THREE.Vector3();
    this.tipDir = new THREE.Vector3();
    this.side = new THREE.Vector3();
    this.cutRate = 0;
    this.resist = 0;
    this.spillAcc = 0;
    // Inhalt (Erdhaufen im Löffel)
    this.content = new THREE.Mesh(new THREE.SphereGeometry(1, 10, 7), looseMaterial(0x5a4030));
    this.content.position.copy(o.contentPos);
    this.contentR = o.contentR;
    this.content.visible = false;
    this.content.castShadow = true;
    group.add(this.content);
    // sichtbare Brocken: rollen beim Graben hinein und liegen als Haufen im Löffel
    this.fx = new BucketFx(this, { chunkR: o.chunkR || 0.1 });
  }

  computePoints(dt) {
    this.group.updateWorldMatrix(true, false);
    this.tip.copy(this.tipL).applyMatrix4(this.group.matrixWorld);
    this.heel.copy(this.heelL).applyMatrix4(this.group.matrixWorld);
    this.openN.copy(this.openL).transformDirection(this.group.matrixWorld);
    this.tipDir.copy(this.tipDirL).transformDirection(this.group.matrixWorld);
    this.side.set(1, 0, 0).transformDirection(this.group.matrixWorld);
    if (this.prevTip && dt > 0) this.vel.subVectors(this.tip, this.prevTip).divideScalar(dt);
    else this.vel.set(0, 0, 0);
    if (!this.prevTip) this.prevTip = new THREE.Vector3();
    this.prevTip.copy(this.tip);
  }

  // Prüft, ob die Bewegung blockiert ist: voller Löffel kann nicht tiefer, max. Eindringtiefe
  // Löffel trifft auf intakte Asphaltdecke: kommt nicht hinein
  hardHit(depth) {
    this.hard = true;
    this.resist = Math.max(this.resist, 0.9);
    const now = performance.now();
    if (depth > 0.03 && now - (this.world.hardToastT || 0) > 9000) {
      this.world.hardToastT = now;
      this.world.ui.toast('Asphaltdecke ist zu hart für den Löffel – erst mit dem Hammer aufbrechen oder abfräsen.', 'warn');
      this.world.audio.shot('clank', 0.8, 0.3);
    }
  }

  // Zähne kratzen über Fels: Funken, Klirren, Hinweis
  rockHit(depth) {
    if (Math.random() < 0.25) this.world.audio.shot('clank', 0.5, 0.12);
    if (Math.random() < 0.2) this.world.effects.dust(this.tip.x, this.tip.y + 0.1, this.tip.z, 1, 0xb4b2aa, 0.5);
    const now = performance.now();
    if (depth > 0.05 && now - (this.world.rockToastT || 0) > 12000) {
      this.world.rockToastT = now;
      this.world.ui.toast('Fels! Der Löffel kommt nur Stück für Stück voran – ausgebrochenes Gestein ist Schotter.', 'warn');
    }
  }

  wouldBlock() {
    const T = this.world.terrain;
    const depth = T.height(this.tip.x, this.tip.z) - this.tip.y;
    const prev = this.lastDepth || 0;
    if (depth <= prev + 0.004) return false;
    if (this.hard && depth > 0.03) return true;
    // Fels: die Zähne dringen kaum ein, der Löffel kratzt an der Oberfläche entlang
    if (this.hardness >= 3 && depth > prev + 0.0015 && depth > 0.08) return true;
    if (this.load >= this.cap * 1.1 && depth > 0.1) return true;
    if (depth > 1.3) return true;
    return false;
  }

  update(dt) {
    const T = this.world.terrain;
    const B = this.world.buildings;
    const E = this.world.soil;
    this.cutRate = 0;
    this.resist = 0;
    this.hard = false;
    this.spillT = Math.max(0, (this.spillT || 0) - dt);
    const speed = this.vel.length();
    // 1) Graben / Schürfen
    const g = T.height(this.tip.x, this.tip.z);
    const depth = g - this.tip.y;
    const hold = this.holdFraction();
    const room = Math.max(0, this.cap * 1.15 * Math.max(0.15, hold) - this.load);
    if (depth > 0.01 && speed > 0.03) {
      const vn = _v.copy(this.vel).divideScalar(speed);
      const into = vn.dot(this.openN) * 0.75 + vn.dot(this.tipDir) * 0.5;
      const hw = this.width / 2;
      const ax = this.tip.x - this.side.x * hw, az = this.tip.z - this.side.z * hw;
      const bx = this.tip.x + this.side.x * hw, bz = this.tip.z + this.side.z * hw;
      const thick = clamp(speed * dt + 0.14, 0.14, 0.4);
      // Bodenschicht an der Schneide: lose Schüttung schneidet sich leicht, Lehm zäh, Fels kaum
      const hd = T.hardAt(this.tip.x, this.tip.z, this.tip.y - 0.05);
      this.hardness = hd;
      const eff = clamp(this.dig / hd, 0.07, 1.4);
      if (into > 0.12 && room > 0) {
        const maxV = Math.min(room, 3.5 * this.cap * dt * clamp(into, 0.2, 1) * Math.min(1, eff));
        const r = T.cutSegment(ax, az, bx, bz, this.tip.y, thick, maxV, Math.min(1, eff));
        if (r.hard) this.hardHit(depth);
        if (r.vol > 0) {
          if (this.load < 0.01 || r.vol > this.load * 0.25) this.mat = r.mat;
          this.load += r.vol;
          this.cutRate = r.vol / dt;
          this.fx.onCut(r.vol, r.mat);
          if (Math.random() < 0.15) this.world.effects.dust(this.tip.x, g, this.tip.z, 1, hd >= 3 ? 0x9a9a96 : 0x8f7a5c, 0.6);
        }
        this.resist = clamp(depth * 1.4 * Math.sqrt(hd / this.dig), 0, hd >= 3 ? 0.95 : 0.85);
        if (hd >= 3) this.rockHit(depth);
      } else {
        // seitliches Schieben: Boden wird verdrängt
        const r = T.cutSegment(ax, az, bx, bz, this.tip.y, thick, 0.6 * dt * this.cap * 2, Math.min(1, eff));
        if (r.hard) this.hardHit(depth);
        if (r.vol > 0) {
          const px = this.tip.x + vn.x * 0.6, pz = this.tip.z + vn.z * 0.6;
          T.deposit(px, pz, r.vol, r.mat, 0.45);
          this.resist = clamp(depth * 1.2, 0, 0.7);
        }
      }
    }
    // Erdbrocken aufnehmen
    if (room > 0.01 && speed > 0.05 && this.world.clods && this.world.clods.c.length) {
      const mid = _v2.addVectors(this.tip, this.heel).multiplyScalar(0.5);
      const got = this.world.clods.scoop(mid, this.width * 0.5, room, (o) => this.fx.launch(o.x, o.y, o.z, o.r * 0.85, o.col, o.q));
      if (got > 0) this.load += got;
    }
    // Trümmer aufnehmen
    if (room > 0 && speed > 0.05 && B.debris.length) {
      const mid = _v2.addVectors(this.tip, this.heel).multiplyScalar(0.5);
      const got = B.scoopDebris(mid, this.width * 0.55, room);
      if (got > 0) {
        this.load += got;
        if (got > this.load * 0.3) this.mat = MAT.RUBBLE;
      }
    }
    // 2) Abbruch: Kontakt mit Bauteilen
    this.blocked = false;
    if (B.pieces.length && this.power > 0) {
      const mid = _v2.addVectors(this.tip, this.heel).multiplyScalar(0.5);
      let res = B.hitSphere(this.tip, this.width * 0.35, this.vel, this.power, dt);
      const res2 = B.hitSphere(mid, this.width * 0.4, this.vel, this.power * 0.6, dt);
      if (res.blocked || res2.blocked) this.blocked = true;
      if (res.hit || res2.hit) this.resist = Math.max(this.resist, 0.6);
      B.pushDebris(mid, this.width * 0.45, this.vel);
    }
    // Natur-Karte: Bäume umdrücken, Stämme und Findlinge schieben
    if (this.world.nature && this.world.nature.toolHit(this, dt)) this.resist = Math.max(this.resist, 0.55);
    // 3) Ausschütten, wenn der Löffel kippt
    const maxHold = this.cap * 1.15 * hold;
    if (this.load > maxHold + 0.001) {
      const flow = Math.min(this.load - maxHold, (0.6 + 2.8 * (1 - hold)) * this.cap * dt);
      this.spill(flow);
    }
    // 4) Darstellung des Inhalts
    const f = clamp(this.load / this.cap, 0, 1.15);
    this.content.visible = f > 0.02;
    if (this.content.visible) {
      const s = Math.cbrt(f);
      const r = this.contentR;
      this.content.scale.set(r.x * Math.min(1, s * 1.1), r.y * s, r.z * Math.min(1, s * 1.05));
      this.content.material.color.setHex(MAT_HEX[this.mat] || 0x5a4030).convertSRGBToLinear();
      setLooseKind(this.content.material, this.mat === MAT.GRAVEL || this.mat === MAT.MILLINGS);
    }
    this.fx.update(dt);
  }

  commitDepth() {
    this.lastDepth = this.world.terrain.height(this.tip.x, this.tip.z) - this.tip.y;
  }

  // Anteil, den der Löffel bei aktueller Neigung halten kann
  holdFraction() {
    return clamp((this.openN.y + 0.55) / 0.9, 0, 1);
  }

  spill(vol) {
    if (vol <= 0) return;
    this.load -= vol;
    this.spillT = 0.6;
    this.spillAcc += vol;
    const E = this.world.soil;
    const chunk = 0.025;
    while (this.spillAcc > chunk) {
      this.spillAcc -= chunk;
      const t = (Math.random() - 0.5) * this.width * 0.9;
      const lipX = this.tip.x + this.side.x * t + this.openN.x * 0.15;
      const lipY = this.tip.y + this.openN.y * 0.1;
      const lipZ = this.tip.z + this.side.z * t + this.openN.z * 0.15;
      E.spawn(lipX, lipY, lipZ, this.vel.x * 0.5 + this.openN.x * 0.6 + (Math.random() - 0.5) * 0.3, Math.min(0, this.vel.y * 0.4), this.vel.z * 0.5 + this.openN.z * 0.6 + (Math.random() - 0.5) * 0.3, chunk, this.mat);
    }
    // ein Teil fällt als zusammenhängende Brocken heraus
    this.clodAcc = (this.clodAcc || 0) + vol;
    const tipped = this.holdFraction() < 0.6;
    if (this.clodAcc > (tipped ? 0.1 : 0.3) && this.mat !== MAT.CONCRETE && this.world.clods) {
      const cv = this.clodAcc * (tipped ? 0.55 : 0.3);
      this.clodAcc = 0;
      this.spillAcc -= cv;
      const t = (Math.random() - 0.5) * this.width * 0.6;
      this.world.clods.spawn(this.tip.x + this.side.x * t + this.openN.x * 0.25, this.tip.y + this.openN.y * 0.15, this.tip.z + this.side.z * t + this.openN.z * 0.25,
        this.vel.x * 0.5 + this.openN.x * 0.8, Math.min(0, this.vel.y * 0.4), this.vel.z * 0.5 + this.openN.z * 0.8, cv, this.mat);
    }
    if (Math.random() < 0.3) this.world.audio.shot('soil', 0.8, 0.2);
  }
}

// Meter mit Komma, auf 5 cm gerundet
const fmtM = (x) => String(Math.round(x * 20) / 20).replace('.', ',');

// ---------------- Basisklasse ----------------
export class Vehicle {
  constructor(world, o) {
    this.world = world;
    this.name = o.name;
    this.short = o.short;
    this.kind = o.kind; // 'tracked' | 'wheeled' | 'articulated'
    this.root = new THREE.Group();
    this.root.rotation.order = 'YXZ';
    world.scene.add(this.root);
    this.pos = new THREE.Vector3(o.x, 0, o.z);
    this.yaw = o.yaw || 0;
    this.speed = 0;
    this.trackL = 0;
    this.trackR = 0;
    this.steer = 0;
    this.yawRate = 0;
    this.hl = o.hl; // halbe Länge (Kontaktpunkte)
    this.hw = o.hw; // halbe Spurweite
    this.colHL = o.colHL || o.hl;
    this.colHW = o.colHW || o.hw;
    this.colOff = o.colOff || 0;
    this.height = o.height || 3;
    this.maxSpeed = o.maxSpeed;
    this.revSpeed = o.revSpeed || o.maxSpeed;
    this.mass = o.mass; // t
    this.susp = { y: 0, vy: 0, sf: 0, vsf: 0, sl: 0, vsl: 0, init: false };
    this.rpm = 0;
    this.load = 0;
    this.hyd = 0;
    this.engineOn = true;
    // Wattiefe: so tief darf die Maschine ins Wasser, bevor der Motor Wasser ansaugt
    this.wade = o.wade || (o.kind === 'tracked' ? 1.1 : o.kind === 'articulated' ? 0.95 : 0.75);
    this.wadeD = 0;
    this.drowned = false;
    this.floodT = 0;
    this.dryPos = [];
    this.dryT = 0;
    this.wadeWarnT = 0;
    this.active = false;
    this.beacon = null;
    this.beaconT = Math.random() * 6;
    this.exhaust = new THREE.Vector3();
    this.exhaustL = o.exhaust || new THREE.Vector3(0, 3, -1);
    this.smokeT = 0;
    this.audio = o.audio || { idle: 700, max: 2100, cyl: 6, vol: 1 };
    this.up = new THREE.Vector3(0, 1, 0);
    this.fwd = new THREE.Vector3(0, 0, 1);
    this.tilt = 0;
    this.collidedT = 0;
  }

  get forward() {
    return _v3.set(Math.sin(this.yaw), 0, Math.cos(this.yaw));
  }

  groundAt(x, z, maxY) {
    return this.world.groundHeight(x, z, maxY);
  }

  // Bodenkontakt: Höhe, Längs- und Querneigung aus Kontaktpunkten mit Federung
  updateGround(dt) {
    const c = Math.cos(this.yaw), s = Math.sin(this.yaw);
    const fx = s, fz = c, lx = c, lz = -s;
    const maxY = this.pos.y + 0.7;
    const sample = (a, b) => {
      // a: vorne(+)/hinten(-), b: links(+)/rechts(-)
      let m = -Infinity;
      const n = this.kind === 'tracked' ? 3 : 1;
      for (let i = 0; i < n; i++) {
        const aa = n === 1 ? a : a * (0.35 + 0.65 * (i / (n - 1)));
        const x = this.pos.x + fx * aa + lx * b, z = this.pos.z + fz * aa + lz * b;
        m = Math.max(m, this.groundAt(x, z, maxY));
      }
      return m;
    };
    const hl = this.hl, hw = this.hw;
    const FL = sample(hl, hw), FR = sample(hl, -hw), RL = sample(-hl, hw), RR = sample(-hl, -hw);
    const yT = (FL + FR + RL + RR) / 4;
    const sfT = clamp(((FL + FR) - (RL + RR)) / 2 / (2 * hl), -0.9, 0.9);
    const slT = clamp(((FL + RL) - (FR + RR)) / 2 / (2 * hw), -0.9, 0.9);
    const S = this.susp;
    if (!S.init) {
      S.y = yT; S.sf = sfT; S.sl = slT; S.init = true;
    }
    // Feder-Dämpfer
    const k = this.kind === 'tracked' ? 260 : 140, d = this.kind === 'tracked' ? 32 : 18;
    if (S.y < yT) {
      // Boden drückt hoch
      S.vy += (k * (yT - S.y) - d * S.vy) * dt;
      if (S.y < yT - 0.25) { S.y = yT - 0.25; S.vy = Math.max(S.vy, 0); }
    } else {
      S.vy -= G * dt;
      S.vy += (k * (yT - S.y) * 0.3 - d * S.vy * 0.3) * dt;
    }
    S.y += S.vy * dt;
    if (S.y < yT - 0.02 && S.vy < 0) S.vy *= 0.5;
    S.vsf += (k * 0.8 * (sfT - S.sf) - d * S.vsf) * dt;
    S.vsl += (k * 0.8 * (slT - S.sl) - d * S.vsl) * dt;
    S.sf += S.vsf * dt;
    S.sl += S.vsl * dt;
    this.pos.y = S.y;
    // Orientierung aus Neigung
    _n.set(0, 1, 0).addScaledVector(_v.set(lx, 0, lz), -S.sl).addScaledVector(_v2.set(fx, 0, fz), -S.sf).normalize();
    this.up.copy(_n);
    const fwd = _v.set(fx, 0, fz);
    const left = _v2.crossVectors(this.up, fwd).normalize();
    fwd.crossVectors(left, this.up).normalize();
    this.fwd.copy(fwd);
    _mb.makeBasis(left, this.up, fwd);
    this.root.quaternion.setFromRotationMatrix(_mb);
    this.root.position.copy(this.pos);
    this.tilt = Math.acos(clamp(this.up.y, -1, 1));
    this.pitchSlope = S.sf;
  }

  // Fahrantrieb. throttle/steer: -1..1
  drive(dt, throttle, steer, resist = 0) {
    const slope = this.pitchSlope || 0; // tan Steigung in Fahrtrichtung
    const loadF = this.mass / (this.mass + this.payloadMass());
    let moveF = 0, moveYaw = 0;
    if (this.kind === 'tracked') {
      let tl = throttle + steer * 0.75, tr = throttle - steer * 0.75;
      const mx = Math.max(1, Math.abs(tl), Math.abs(tr));
      tl /= mx; tr /= mx;
      // im Matsch und im Wasser kommen auch Ketten schwerer voran
      const mud = clamp((this.sinkD || 0) / 0.35, 0, 1);
      const vmax = this.maxSpeed * (1 - resist * 0.7) * (1 - 0.5 * mud) * (1 - 0.6 * this.waterDrag());
      const acc = 1.1 * dt;
      this.trackL = approach(this.trackL, tl * vmax, acc);
      this.trackR = approach(this.trackR, tr * vmax, acc);
      // Steigung bremst
      let v = (this.trackL + this.trackR) / 2;
      const slip = clamp((Math.abs(slope) - 0.55) * 2, 0, 1);
      if (slope * v > 0) v *= 1 - clamp(slope * 0.8, 0, 0.6);
      if (slip > 0) v -= Math.sign(slope) * slip * 0.8;
      moveF = v;
      moveYaw = (this.trackR - this.trackL) / (this.hw * 2) * 0.9;
      this.speed = v;
    } else {
      const maxSteer = this.kind === 'articulated' ? 0.7 : 0.6;
      this.steer = approach(this.steer, -steer * maxSteer, dt * (this.steerRate || (this.kind === 'articulated' ? 0.9 : 1.6)));
      const vmax = throttle >= 0 ? this.maxSpeed : this.revSpeed;
      // eingesunkene Räder: Rollwiderstand frisst die Kraft, im tiefen Matsch fast festgefahren
      const mud = clamp((this.sinkD || 0) / 0.35, 0, 1);
      const target = throttle * vmax * (1 - resist * 0.8) * (1 - 0.82 * mud) * (1 - this.waterDrag());
      const engAcc = (this.accel || 1.8) * loadF * (1 - 0.6 * mud);
      let a = 0;
      if (Math.abs(throttle) < 0.05) a = -Math.sign(this.speed) * Math.min(Math.abs(this.speed) / dt, 1.5);
      else if (Math.sign(target) !== Math.sign(this.speed) && Math.abs(this.speed) > 0.1) a = -Math.sign(this.speed) * 6;
      else a = clamp((target - this.speed) * 2, -6, engAcc);
      // Grip des Untergrunds begrenzt Antrieb und Bremse (Allrad: ganze Last)
      const mu = this.world.terrain.gripAt(this.pos.x, this.pos.z);
      a = clamp(a, -mu * G * 1.05, mu * G);
      // Hangabtrieb
      a -= G * Math.sin(Math.atan(slope)) * (Math.abs(throttle) < 0.05 ? 0.15 : 1) * 0.6;
      // am nassen, steilen Hang rutscht die Maschine trotz Bremse talwärts
      const cs = 1 / Math.sqrt(1 + slope * slope), sn = slope * cs;
      const slideA = G * Math.abs(sn) - mu * G * cs;
      if (slideA > 0) a -= Math.sign(sn) * slideA;
      this.speed += a * dt;
      if (Math.abs(throttle) < 0.05 && Math.abs(this.speed) < 0.05 && slideA <= 0) this.speed = 0;
      moveF = this.speed;
      if (this.kind === 'articulated') moveYaw = (this.speed * Math.sin(this.steer)) / (this.wheelbase / 2 * (1 + Math.cos(this.steer)));
      else moveYaw = (this.speed * Math.tan(this.steer)) / this.wheelbase;
    }
    this.applyMove(dt, moveF, moveYaw);
    this.groundWork(dt, moveF, moveYaw, throttle);
    return { moveF, moveYaw };
  }

  // Bewegung mit Kollisionsprüfung. pivotZ: Längsposition des Lenkdrehpunkts (z. B. Hinterachse),
  // der der Fahrtrichtung folgt – der Rest des Fahrzeugs schwenkt darum, das Heck schert aus.
  applyMove(dt, moveF, moveYaw) {
    const nyaw = this.yaw + moveYaw * dt;
    let nx, nz;
    const pz = this.pivotZ || 0;
    if (pz) {
      const mid = this.yaw + moveYaw * dt * 0.5;
      const px = this.pos.x + Math.sin(this.yaw) * pz + Math.sin(mid) * moveF * dt;
      const pzz = this.pos.z + Math.cos(this.yaw) * pz + Math.cos(mid) * moveF * dt;
      nx = px - Math.sin(nyaw) * pz;
      nz = pzz - Math.cos(nyaw) * pz;
    } else {
      nx = this.pos.x + Math.sin(nyaw) * moveF * dt;
      nz = this.pos.z + Math.cos(nyaw) * moveF * dt;
    }
    if (this.world.vehicleBlocked(this, nx, nz, nyaw)) {
      if (Math.abs(moveF) > 0.5) this.world.audio.shot('thud', Math.min(1, Math.abs(moveF) * 0.3), 0.4);
      this.speed *= -0.15;
      this.trackL *= -0.1;
      this.trackR *= -0.1;
      this.collidedT = 0.3;
      // nur drehen, falls möglich
      if (!this.world.vehicleBlocked(this, this.pos.x, this.pos.z, nyaw)) this.yaw = nyaw;
    } else {
      this.pos.x = nx;
      this.pos.z = nz;
      this.yaw = nyaw;
    }
  }

  // Spurrillen, Auflast an Grubenkanten, Einsinken
  groundWork(dt, moveF, moveYaw, throttle) {
    const sp = Math.abs(moveF) + Math.abs(moveYaw) * this.hw;
    const T = this.world.terrain;
    // Auflast: schwere Maschine nahe einer Grubenkante lässt die Wand eher abbrechen
    this.surchT = (this.surchT || 0) - dt;
    if (this.surchT <= 0) {
      this.surchT = 0.5;
      T.surcharge(this.pos.x, this.pos.z, Math.max(this.hl, this.hw) + 1.0, 0.05 * (this.mass + this.payloadMass()) / 20);
    }
    if (sp > 0.1 && Math.random() < 0.5) {
      const c = Math.cos(this.yaw), s = Math.sin(this.yaw);
      // Bodendruck: Ketten verteilen die Last, Reifen drücken stärker ein (Spurrillen in losem Boden)
      const pressure = (this.kind === 'tracked' ? 0.8 : 1.6) * (this.mass + this.payloadMass()) / 20 * Math.min(2, sp);
      for (const b of [this.hw, -this.hw]) {
        for (const a of [this.hl * 0.8, -this.hl * 0.8]) {
          const x = this.pos.x + s * a + c * b, z = this.pos.z + c * a - s * b;
          T.compact(x, z, this.kind === 'tracked' ? 0.35 : 0.3, pressure, dt * 2);
        }
      }
      if (sp > 1.5 && Math.random() < 0.15) this.world.effects.dust(this.pos.x - Math.sin(this.yaw) * this.hl, this.pos.y + 0.2, this.pos.z - Math.cos(this.yaw) * this.hl, 1, 0xa08d70, 1.0);
    }
    this.sinkIn(dt, sp, throttle);
  }

  // Wasserwiderstand: je tiefer die Maschine im Wasser steht, desto langsamer (0..0,8)
  waterDrag() {
    const nat = this.world.nature;
    if (!nat) return 0;
    const lv = nat.water.levelAt(this.pos.x, this.pos.z);
    if (lv === null) return 0;
    return clamp((lv - this.world.terrain.height(this.pos.x, this.pos.z)) / 1.1, 0, 0.8);
  }

  // Wasser unter der Maschine messen (tiefste Stelle aus Mitte, vorn, hinten). Zu tief: der Motor
  // saugt Wasser an und geht aus – dann hilft nur Abschleppen.
  wadeUpdate(dt) {
    const nat = this.world.nature;
    let dep = 0;
    if (nat) {
      const T = this.world.terrain;
      const L = Math.max(this.hl, this.colHL * 0.8);
      const fx = Math.sin(this.yaw) * L, fz = Math.cos(this.yaw) * L;
      for (let q = -1; q <= 1; q++) {
        const x = this.pos.x + fx * q, z = this.pos.z + fz * q;
        const lv = nat.water.levelAt(x, z);
        if (lv === null) continue;
        const g = q === 0 ? this.pos.y : Math.max(T.height(x, z), this.pos.y - 0.4);
        dep = Math.max(dep, lv - g);
      }
    }
    this.wadeD = damp(this.wadeD, dep, 5, dt);
    if (this.drowned) return;
    // trockene Stellen merken (dorthin wird abgeschleppt)
    this.dryT -= dt;
    if (dep < 0.03 && this.dryT <= 0) {
      this.dryT = 0.5;
      const h = this.dryPos, last = h[h.length - 1];
      if (!last || Math.hypot(last.x - this.pos.x, last.z - this.pos.z) > 1) {
        h.push({ x: this.pos.x, z: this.pos.z, yaw: this.yaw });
        if (h.length > 80) h.shift();
      }
    }
    const lim = this.wade;
    this.wadeWarnT -= dt;
    if (this.active && this.wadeD > lim * 0.72 && this.wadeWarnT <= 0) {
      this.wadeWarnT = 7;
      this.world.ui.toast(`Achtung: Wasser ${fmtM(this.wadeD)} m tief – ${this.short} verträgt höchstens ${fmtM(lim)} m!`, 'warn');
    }
    if (this.wadeD > lim) {
      // unter Last saugt der Motor schneller Wasser
      this.floodT += dt * (1 + (this.wadeD - lim) * 5) * (0.7 + this.rpm);
      if (this.floodT > 1.2) this.stall();
    } else this.floodT = Math.max(0, this.floodT - dt * 0.5);
  }

  stall() {
    this.drowned = true;
    this.engineOn = false;
    this.speed = 0; this.trackL = 0; this.trackR = 0;
    this.rpm = 0; this.load = 0;
    const W = this.world;
    W.audio.shot('thud', 0.5, 0.1);
    W.effects.dust(this.exhaust.x, this.exhaust.y, this.exhaust.z, 3, 0xe8eef0, 1.0);
    if (this.active) W.ui.toast(`Motor abgesoffen! Wasser ${fmtM(this.wadeD)} m tief – zu tief für ${this.short}. Abschleppen?`, 'warn');
  }

  // Abschleppen: zurück auf die letzte trockene, freie Stelle; Motor getrocknet
  towOut() {
    const W = this.world, nat = W.nature;
    const dry = (x, z) => !nat || nat.water.levelAt(x, z) === null;
    let p = null;
    for (let i = this.dryPos.length - 1; i >= 0 && !p; i--) {
      const q = this.dryPos[i];
      if (dry(q.x, q.z) && !W.vehicleBlocked(this, q.x, q.z, q.yaw)) p = q;
    }
    for (let r = 4; r <= 40 && !p; r += 2) {
      for (let a = 0; a < 16 && !p; a++) {
        const x = this.pos.x + Math.cos((a / 16) * 6.283) * r, z = this.pos.z + Math.sin((a / 16) * 6.283) * r;
        if (W.terrain.inside(x, z, 4) && dry(x, z) && !W.vehicleBlocked(this, x, z, this.yaw)) p = { x, z, yaw: this.yaw };
      }
    }
    if (!p) return false;
    this.pos.x = p.x; this.pos.z = p.z; this.yaw = p.yaw;
    this.speed = 0; this.steer = 0; this.trackL = 0; this.trackR = 0;
    this.susp.init = false;
    this.drowned = false; this.engineOn = true; this.floodT = 0; this.wadeD = 0;
    if (this.stuckT !== undefined) this.stuckT = 0;
    W.ui.toast(`Abgeschleppt – Motor getrocknet, ${this.short} läuft wieder.`, 'info');
    return true;
  }

  // Bodenkontakte in Weltkoordinaten: [x, z, Radius] je Reifen bzw. Kettenabschnitt
  contactPoints() {
    const out = this._cp || (this._cp = []);
    out.length = 0;
    if (this.wheels && this.wheels.length) {
      const r = (this.tireW || 0.5) * 0.5;
      for (const w of this.wheels) {
        w.getWorldPosition(_v);
        out.push(_v.x, _v.z, r);
      }
    } else if (this.kind === 'tracked') {
      const c = Math.cos(this.yaw), s = Math.sin(this.yaw), r = (this.shoeW || 0.6) * 0.5;
      for (const b of [this.hw, -this.hw]) {
        for (const a of [this.hl * 0.7, 0, -this.hl * 0.7]) out.push(this.pos.x + s * a + c * b, this.pos.z + c * a - s * b, r);
      }
    }
    return out;
  }

  // Einsinken: Reifen und Ketten drücken Spurrillen in lose Erde und Matsch, die Maschine sitzt
  // tiefer und kommt schwerer voran. Kies und Wiese tragen. Durchdrehende Räder graben sich ein.
  sinkIn(dt, sp, throttle) {
    const moving = sp > 0.08 || Math.abs(throttle) > 0.25;
    this.sinkT = (this.sinkT || 0) + dt;
    if (!moving && this.sinkT < 0.5) return;
    const sdt = Math.min(0.5, this.sinkT);
    this.sinkT = 0;
    const pts = this.contactPoints();
    const nc = pts.length / 3;
    if (!nc) return;
    const T = this.world.terrain;
    const wt = (this.mass + this.payloadMass()) / 20;
    const load = this.kind === 'tracked' ? 0.42 * wt : wt * (4 / Math.max(4, nc));
    const fx = Math.sin(this.yaw), fz = Math.cos(this.yaw);
    let sum = 0;
    for (let q = 0; q < pts.length; q += 3) sum += T.sink(pts[q], pts[q + 1], pts[q + 2], load, sdt, fx, fz, moving);
    this.sinkD = damp(this.sinkD || 0, sum / nc, 4, sdt);
    // Matsch spritzt hinter den Rädern hoch
    if (this.sinkD > 0.07 && Math.abs(throttle) > 0.3) {
      this.mudT = (this.mudT || 0) - sdt;
      if (this.mudT <= 0) {
        this.mudT = 0.12;
        const back = throttle > 0 ? -1 : 1;
        for (let q = 0; q < pts.length; q += 3) {
          const x = pts[q], z = pts[q + 1];
          if (((x - this.pos.x) * fx + (z - this.pos.z) * fz) * back < 0) continue;
          this.world.effects.dust(x + fx * back * 0.4, T.height(x, z) + 0.25, z + fz * back * 0.4, 1, 0x4a3626, 0.45 + this.sinkD);
        }
      }
    }
  }

  payloadMass() {
    return 0;
  }

  // Motor, Abgas, Rundumleuchte
  updateCommon(dt, demand) {
    this.rpm = damp(this.rpm, clamp(demand, 0, 1), 3, dt);
    this.exhaust.copy(this.exhaustL).applyMatrix4((this.exhaustParent || this.root).matrixWorld);
    this.smokeT -= dt;
    if (this.smokeT <= 0) {
      this.smokeT = 0.12 - this.rpm * 0.07;
      this.world.effects.smoke(this.exhaust.x, this.exhaust.y, this.exhaust.z, this.rpm * 0.6 + this.load * 0.4, this.load);
    }
    if (this.beacon) {
      this.beaconT += dt * 6;
      const on = this.active && Math.sin(this.beaconT) > 0.3;
      this.beacon.material.emissiveIntensity = on ? 2.5 : 0.15;
    }
    this.collidedT = Math.max(0, this.collidedT - dt);
  }

  footprint() {
    return { x: this.pos.x + Math.sin(this.yaw) * this.colOff, z: this.pos.z + Math.cos(this.yaw) * this.colOff, hw: this.colHW, hl: this.colHL };
  }

  soundState() {
    return { on: this.engineOn, rpm: this.rpm, load: this.load, hyd: this.hyd, reverse: false, track: 0, ...this.audio };
  }
  cameraTarget(out) {
    return out.copy(this.pos).add(_v.set(0, 2, 0));
  }
  cameraYaw() {
    return this.yaw;
  }
  serialize() {
    return { x: this.pos.x, z: this.pos.z, yaw: this.yaw };
  }
  deserialize(d) {
    this.pos.x = d.x; this.pos.z = d.z; this.yaw = d.yaw;
    this.susp.init = false;
  }
}

// ---------------- Kettenbagger (20 t) ----------------
export class Excavator extends Vehicle {
  constructor(world, x, z, yaw) {
    super(world, { name: 'Kettenbagger', short: 'Bagger', kind: 'tracked', x, z, yaw, hl: 1.9, hw: 1.2, colHL: 2.3, colHW: 1.5, maxSpeed: 1.5, mass: 21, height: 3.1, exhaust: new THREE.Vector3(-0.7, 3.25, -1.3), audio: { idle: 800, max: 2000, cyl: 6, vol: 1 } });
    this.mode = 'work';
    this.swing = 0; this.swingV = 0;
    this.boom = 0.55; this.boomV = 0;
    this.stick = 1.4; this.stickV = 0;
    this.buck = 1.2; this.buckV = 0;
    this.build();
  }

  build() {
    const pb = new PartBuilder();
    const Y = MATS.yellow, D = MATS.dark, B = MATS.black, S = MATS.steel;
    // Unterwagen: Mittelstück mit Drehkranz, Kettenrahmen mit Lauf- und Tragrollen, Turas hinten, Leitrad vorne
    const under = new THREE.Group();
    this.root.add(under);
    pb.rbox(D, 1.9, 0.55, 2.3, 0.14, 0, 0.62, 0);
    pb.box(D, 2.1, 0.3, 0.9, 0, 0.62, 0);
    pb.cyl(D, 1.0, 1.06, 0.2, 28, 0, 0.98, 0);
    pb.cyl(S, 1.02, 1.02, 0.04, 28, 0, 1.07, 0);
    for (const sx of [-1.2, 1.2]) {
      pb.profileX(D, [[-1.6, 0.22], [1.6, 0.22], [1.78, 0.42], [1.55, 0.66], [-1.55, 0.66], [-1.78, 0.42]], 0.34, sx);
      // Turas (Antriebsrad) mit Zähnen
      pb.cylX(D, 0.33, 0.44, 14, sx, 0.42, -1.85);
      pb.cylX(S, 0.16, 0.5, 10, sx, 0.42, -1.85);
      for (let i = 0; i < 11; i++) {
        const a = (i / 11) * Math.PI * 2;
        pb.box(S, 0.16, 0.1, 0.1, sx, 0.42 + Math.sin(a) * 0.36, -1.85 + Math.cos(a) * 0.36, -a, 0, 0);
      }
      // Leitrad
      pb.cylX(S, 0.36, 0.3, 16, sx, 0.42, 1.85);
      pb.cylX(D, 0.38, 0.12, 16, sx, 0.42, 1.85);
      pb.cylX(D, 0.14, 0.52, 8, sx, 0.42, 1.85);
      // Laufrollen unten, Tragrollen oben
      for (let i = 0; i < 7; i++) {
        pb.cylX(S, 0.12, 0.42, 10, sx, 0.14, -1.42 + i * 0.473);
        pb.cylX(D, 0.06, 0.5, 6, sx, 0.14, -1.42 + i * 0.473);
      }
      for (const z of [-0.7, 0.7]) pb.cylX(S, 0.08, 0.36, 8, sx, 0.75, z);
      // Kettenschutz an der Außenseite
      pb.box(D, 0.04, 0.16, 2.9, sx + Math.sign(sx) * 0.24, 0.26, 0);
    }
    pb.build(under);
    this.tracks = [makeTrack(under, 1.2, 0.42, 4.5, 0.42, 0.6), makeTrack(under, -1.2, 0.42, 4.5, 0.42, 0.6)];
    // Oberwagen (dreht sich)
    const upper = (this.upper = new THREE.Group());
    upper.position.y = 1.08;
    this.root.add(upper);
    const C = MATS.black, CH = MATS.chrome;
    pb.box(D, 2.7, 0.22, 4.15, 0, 0.11, -0.45); // Drehbühne
    // Motorhaube mit runden Kanten, Lüftungsgittern oben und seitlich
    pb.rbox(Y, 2.72, 0.95, 1.8, 0.22, 0, 0.7, -1.45);
    for (let i = 0; i < 8; i++) pb.box(D, 1.15, 0.025, 0.07, -0.5, 1.18, -2.1 + i * 0.13);
    for (let i = 0; i < 9; i++) pb.box(D, 0.025, 0.42, 0.055, -1.37, 0.74, -2.15 + i * 0.1);
    pb.box(D, 0.02, 0.85, 0.02, -1.365, 0.7, -0.8);
    // Gegengewicht: gerundet, unten dunkel abgesetzt, mit Rückleuchten
    pb.profileX(Y, [[-2.05, 0.26], [-2.42, 0.3], [-2.62, 0.5], [-2.7, 0.92], [-2.62, 1.2], [-2.38, 1.33], [-2.05, 1.33]], 2.82);
    pb.profileX(D, [[-2.05, 0.04], [-2.45, 0.08], [-2.6, 0.3], [-2.05, 0.3]], 2.7);
    for (const sx of [-1.05, 1.05]) {
      pb.box(MATS.tail, 0.2, 0.1, 0.04, sx, 0.95, -2.7);
      pb.box(MATS.light, 0.12, 0.08, 0.04, sx * 0.78, 0.95, -2.705);
    }
    // Werkzeugkasten rechts: Türfugen, Griffe, Hydrauliktank, Geländer
    pb.rbox(Y, 1.1, 0.95, 1.62, 0.1, -0.82, 0.7, 0.55);
    pb.box(D, 0.02, 0.84, 0.02, -1.375, 0.7, 0.5);
    for (const z of [0.15, 0.95]) pb.box(S, 0.03, 0.04, 0.16, -1.385, 0.86, z);
    pb.box(Y, 0.4, 0.5, 0.9, -0.15, 0.45, 1.0);
    pb.tube(S, 0.022, [[-1.33, 1.17, 1.28], [-1.33, 1.5, 1.28], [-1.33, 1.5, -0.15], [-1.33, 1.17, -0.15]]);
    pb.tube(S, 0.022, [[-1.33, 1.17, -0.75], [-1.33, 1.45, -0.75], [-1.33, 1.45, -2.0], [-1.33, 1.17, -2.0]]);
    for (const [y, z] of [[0.08, 1.2], [0.5, 1.33]]) pb.box(D, 0.32, 0.04, 0.24, -1.15, y, z); // Trittstufen
    // Auspuff (Chrom) und Vorfilter
    pb.cyl(CH, 0.06, 0.07, 0.68, 10, -0.7, 1.5, -1.3);
    pb.cyl(D, 0.075, 0.075, 0.04, 10, -0.7, 1.84, -1.3);
    pb.cyl(D, 0.1, 0.1, 0.28, 10, -0.15, 1.3, -1.0);
    pb.cyl(MATS.glass, 0.085, 0.085, 0.12, 10, -0.15, 1.48, -1.0);
    // Kabine (links = +X): Sockel, schwarzer Rahmen, gelbes Dach mit Überstand, Glas rundum
    pb.rbox(Y, 1.0, 0.3, 1.8, 0.07, 0.82, 0.36, 0.55);
    for (const x of [0.36, 1.28]) {
      pb.beamYZ(C, 0.07, 0.08, 0.5, 1.42, 2.02, 1.3, x);
      pb.box(C, 0.07, 1.55, 0.08, x, 1.27, -0.28);
    }
    pb.box(C, 0.06, 1.55, 0.06, 1.29, 1.27, 0.42); // Türsäule
    pb.box(C, 0.94, 0.08, 0.08, 0.82, 0.55, 1.42);
    pb.box(C, 0.94, 0.12, 0.06, 0.82, 0.62, -0.28);
    pb.rbox(Y, 1.08, 0.13, 1.96, 0.06, 0.82, 2.09, 0.55);
    pb.box(C, 1.0, 0.06, 0.05, 0.82, 2.0, 1.33);
    for (const x of [0.5, 1.14]) { pb.box(C, 0.18, 0.12, 0.09, x, 2.08, 1.55); pb.box(MATS.light, 0.14, 0.08, 0.02, x, 2.08, 1.6); }
    pb.box(C, 0.02, 0.55, 0.02, 0.95, 0.95, 1.43, 0, 0, 0.5); // Wischer
    pb.box(S, 0.025, 0.035, 0.16, 1.33, 1.25, 0.85); // Türgriff
    pb.tube(S, 0.02, [[1.33, 0.75, 1.15], [1.36, 0.75, 1.15], [1.36, 1.7, 1.15], [1.33, 1.7, 1.15]]);
    // Spiegel
    pb.tube(S, 0.015, [[-1.3, 1.17, 1.3], [-1.32, 1.62, 1.36]]);
    pb.box(C, 0.04, 0.24, 0.16, -1.34, 1.7, 1.36);
    pb.tube(S, 0.015, [[1.3, 1.9, 1.3], [1.47, 1.95, 1.3]]);
    pb.box(C, 0.04, 0.22, 0.15, 1.5, 1.85, 1.3);
    // Fahrersitz, Konsolen, Joysticks
    pb.rbox(C, 0.5, 0.18, 0.5, 0.05, 0.82, 0.68, 0.25);
    pb.rbox(C, 0.48, 0.7, 0.12, 0.05, 0.82, 1.05, -0.02, 0.15, 0, 0);
    for (const x of [0.5, 1.14]) {
      pb.box(D, 0.14, 0.35, 0.55, x, 0.68, 0.35);
      pb.cyl(C, 0.025, 0.02, 0.2, 6, x, 0.95, 0.5);
    }
    // Glas (Front leicht geneigt)
    pb.box(MATS.glass, 0.86, 1.46, 0.02, 0.82, 1.27, 1.36, -0.08, 0, 0);
    pb.box(MATS.glass, 0.02, 1.45, 1.6, 1.3, 1.28, 0.56);
    pb.box(MATS.glass, 0.02, 1.45, 1.6, 0.34, 1.28, 0.56);
    pb.box(MATS.glass, 0.86, 1.2, 0.02, 0.82, 1.38, -0.3);
    pb.build(upper);
    this.beacon = makeBeacon(upper, 0.82, 2.16, 0.0);
    this.cabEye = new THREE.Vector3(0.82, 1.75, 0.7);
    this.exhaustParent = upper;
    this.exhaustL = new THREE.Vector3(-0.7, 1.8, -1.3);
    // Ausleger (Monoblock, Bananenform). Drehpunkt
    const boom = (this.boomG = new THREE.Group());
    boom.position.set(-0.2, 1.05, 1.05);
    upper.add(boom);
    pb.beamYZ(Y, 0.55, 0.62, 0, 0, 1.25, 2.9);
    pb.beamYZ(Y, 0.5, 0.55, 1.25, 2.9, 0, 5.7);
    pb.box(Y, 0.6, 0.35, 0.5, 0, 1.2, 2.9);
    pb.cylX(S, 0.14, 0.75, 10, 0, 0, 0);
    pb.cylX(S, 0.12, 0.62, 10, 0, 0, 5.7);
    // Hydraulikschläuche auf dem Ausleger, Arbeitsscheinwerfer
    for (const x of [-0.12, 0.12]) pb.tube(B, 0.035, [[x, 0.45, 0.25], [x, 0.62, 0.55], [x, 1.63, 2.8], [x, 0.4, 5.35], [x, 0.3, 5.75]], 5);
    pb.box(B, 0.22, 0.16, 0.12, 0.33, 1.25, 2.4);
    pb.box(MATS.light, 0.17, 0.11, 0.02, 0.33, 1.25, 2.47);
    pb.box(Y, 0.04, 0.5, 1.6, 0.3, 0.95, 2.1, -0.4, 0, 0);
    pb.box(Y, 0.04, 0.5, 1.6, -0.3, 0.95, 2.1, -0.4, 0, 0);
    pb.build(boom);
    this.boomLen = 5.7;
    // Stiel
    const stick = (this.stickG = new THREE.Group());
    stick.position.set(0, 0, 5.7);
    boom.add(stick);
    pb.beamYZ(Y, 0.42, 0.48, 0.25, -0.6, 0, 2.95);
    pb.box(Y, 0.44, 0.3, 0.4, 0, 0.35, -0.5);
    pb.cylX(S, 0.1, 0.5, 10, 0, 0, 2.95);
    for (const x of [-0.14, 0.14]) pb.tube(B, 0.03, [[x, 0.55, -0.45], [x, 0.38, 0.4], [x, 0.3, 0.6]], 5);
    // Umlenkhebel zum Löffel
    for (const x of [-0.2, 0.2]) pb.beamYZ(S, 0.05, 0.14, 0.05, 2.6, 0.35, 2.95, x);
    pb.build(stick);
    this.stickLen = 2.95;
    // Löffel
    const bucket = (this.bucketG = new THREE.Group());
    bucket.position.set(0, 0, 2.95);
    stick.add(bucket);
    const W = 1.1;
    pb.profileX(MATS.yellowDirty, [[-0.12, -0.08], [-0.08, 0.32], [0.25, 0.68], [0.8, 0.78], [1.22, 0.48], [1.42, 0.02], [1.48, -0.16], [1.36, -0.16], [1.2, 0.36], [0.78, 0.62], [0.3, 0.55], [0.05, 0.25], [0.0, -0.08]], W);
    for (const sx of [-W / 2, W / 2]) pb.profileX(MATS.yellowDirty, [[-0.15, -0.1], [-0.1, 0.35], [0.25, 0.7], [0.8, 0.8], [1.25, 0.5], [1.48, -0.18], [0.6, -0.12]], 0.04, sx);
    for (let i = 0; i < 5; i++) pb.box(MATS.bucketWear, 0.09, 0.08, 0.26, -0.44 + i * 0.22, -0.2, 1.58, 0.5, 0, 0);
    pb.box(Y, 0.3, 0.3, 0.35, 0, 0.32, -0.12);
    pb.build(bucket);
    this.bucket = new Bucket(this, bucket, {
      cap: 1.0, width: W, tip: new THREE.Vector3(0, -0.24, 1.66), heel: new THREE.Vector3(0, 0.72, 0.8),
      open: new THREE.Vector3(0, -1, 0.15).normalize(), tipDir: new THREE.Vector3(0, -0.45, 1).normalize(), power: 140,
      contentPos: new THREE.Vector3(0, 0.25, 0.75), contentR: new THREE.Vector3(0.5, 0.42, 0.6), chunkR: 0.1,
    });
    // Hydraulikzylinder
    const sc = this.world.scene;
    this.cyl = {
      boomL: new HydCylinder(sc, 0.11, 0.065, 1.4), boomR: new HydCylinder(sc, 0.11, 0.065, 1.4),
      stick: new HydCylinder(sc, 0.12, 0.07, 1.6), bucket: new HydCylinder(sc, 0.1, 0.06, 1.2),
    };
    this.anch = {
      boomBaseL: new THREE.Vector3(0.12, 0.55, 1.35), boomBaseR: new THREE.Vector3(-0.52, 0.55, 1.35),
      boomMidL: new THREE.Vector3(0.33, -0.3, 2.3), boomMidR: new THREE.Vector3(-0.33, -0.3, 2.3),
      stickBase: new THREE.Vector3(0, 1.55, 2.6), stickEnd: new THREE.Vector3(0, 0.5, -0.55),
      bucketBase: new THREE.Vector3(0, 0.45, 0.5), bucketEnd: new THREE.Vector3(0, 0.42, -0.1),
    };
    this.applyJoints();
  }

  applyJoints() {
    this.upper.rotation.y = this.swing;
    this.boomG.rotation.x = -this.boom;
    this.stickG.rotation.x = this.stick;
    this.bucketG.rotation.x = this.buck;
  }

  updateCylinders() {
    const a = this.anch;
    const wp = (v, g) => _v.copy(v).applyMatrix4(g.matrixWorld);
    this.upper.updateWorldMatrix(true, true);
    const p1 = wp(a.boomBaseL, this.upper).clone(), p2 = wp(a.boomMidL, this.boomG).clone();
    this.cyl.boomL.update(p1, p2);
    const p3 = wp(a.boomBaseR, this.upper).clone();
    const p4 = wp(a.boomMidR, this.boomG).clone();
    this.cyl.boomR.update(p3, p4);
    const p5 = wp(a.stickBase, this.boomG).clone(), p6 = wp(a.stickEnd, this.stickG).clone();
    this.cyl.stick.update(p5, p6);
    const p7 = wp(a.bucketBase, this.stickG).clone(), p8 = wp(a.bucketEnd, this.bucketG).clone();
    this.cyl.bucket.update(p7, p8);
  }

  controls() {
    const iso = this.world.settings.iso;
    if (this.world.settings.digSimple) {
      // Einfach: man bewegt den Löffel selbst, Ausleger und Stiel rechnen sich passend dazu
      const right = { up: 'Löffel hoch', down: 'Löffel runter', left: 'Löffel ein', right: 'Löffel aus' };
      if (this.mode === 'drive')
        return { left: { up: 'Vor', down: 'Zurück', left: 'Links', right: 'Rechts' }, right, buttons: [{ id: 'mode', label: 'Arbeiten', hint: 'Modus' }] };
      return { left: { up: 'Löffel vor', down: 'Löffel ran', left: 'Drehen L', right: 'Drehen R' }, right, buttons: [{ id: 'mode', label: 'Fahren', hint: 'Modus' }] };
    }
    if (this.mode === 'drive')
      return {
        left: { up: 'Vor', down: 'Zurück', left: 'Links', right: 'Rechts' },
        right: { up: iso ? 'Ausleger ab' : 'Ausleger auf', down: iso ? 'Ausleger auf' : 'Ausleger ab', left: 'Löffel ein', right: 'Löffel aus' },
        buttons: [{ id: 'mode', label: 'Arbeiten', hint: 'Modus' }],
      };
    return {
      left: { up: 'Stiel aus', down: 'Stiel ein', left: 'Drehen L', right: 'Drehen R' },
      right: { up: iso ? 'Ausleger ab' : 'Ausleger auf', down: iso ? 'Ausleger auf' : 'Ausleger ab', left: 'Löffel ein', right: 'Löffel aus' },
      buttons: [{ id: 'mode', label: 'Fahren', hint: 'Modus' }],
    };
  }
  onButton(id) {
    if (id === 'mode') {
      this.mode = this.mode === 'work' ? 'drive' : 'work';
      this.world.ui.toast(this.mode === 'work' ? 'Arbeitsmodus: Oberwagen, Ausleger, Stiel, Löffel' : 'Fahrmodus: Kettenfahrwerk', 'info');
      return true;
    }
  }

  // Einfache Steuerung: gewünschte Löffelbewegung (vor/zurück, hoch/runter in m/s) -> Ausleger- und Stielgeschwindigkeit
  simpleArm(vr, vy) {
    const L1 = this.boomLen, L2 = this.stickLen, b = this.boom, s = this.stick;
    const a = -L1 * Math.sin(b) - L2 * Math.sin(b - s), bq = L2 * Math.sin(b - s);
    const c = L1 * Math.cos(b) + L2 * Math.cos(b - s), d = -L2 * Math.cos(b - s);
    const det = a * d - bq * c; // = L1·L2·sin(Stielwinkel), im Arbeitsbereich nie 0
    let db = (d * vr - bq * vy) / det, ds = (-c * vr + a * vy) / det;
    let bm = db / 0.42, sk = ds / 0.62;
    const m = Math.max(Math.abs(bm), Math.abs(sk));
    if (m > 1) { bm /= m; sk /= m; }
    // am Anschlag nicht seitlich wegrutschen: lieber stehen bleiben
    if ((bm > 0 && b >= 0.99) || (bm < 0 && b <= -0.61) || (sk > 0 && s >= 2.59) || (sk < 0 && s <= 0.51)) bm = sk = 0;
    return [bm, sk];
  }

  update(dt, inp) {
    const iso = this.world.settings.iso;
    const simple = !!this.world.settings.digSimple;
    let thr = 0, st = 0, sw = 0, sk = 0, bm = 0, bk = 0;
    if (inp) {
      if (this.mode === 'drive') { thr = inp.ly; st = inp.lx; }
      else { sw = -inp.lx; sk = -inp.ly; }
      bm = iso ? -inp.ry : inp.ry;
      bk = -inp.rx;
      if (simple) [bm, sk] = this.simpleArm(this.mode === 'drive' ? 0 : inp.ly * 2.4, inp.ry * 2.2);
    }
    // Hydraulik: Pumpenförderstrom wird auf die Funktionen aufgeteilt
    const demand = Math.abs(sw) + Math.abs(sk) + Math.abs(bm) + Math.abs(bk) + (Math.abs(thr) + Math.abs(st)) * 0.8;
    const share = demand > 1.6 ? 1.6 / demand : 1;
    const res = this.bucket.resist;
    const slow = 1 - res * 0.6;
    const acc = dt * 3.5;
    this.swingV = approach(this.swingV, sw * 0.75 * share, dt * 0.9); // Schwenkträgheit
    this.boomV = approach(this.boomV, bm * 0.42 * share * slow, acc * 0.5);
    this.stickV = approach(this.stickV, sk * 0.62 * share * slow, acc * 0.6);
    this.buckV = approach(this.buckV, bk * 0.95 * share * slow, acc);
    const prev = [this.swing, this.boom, this.stick, this.buck];
    this.swing += this.swingV * dt;
    this.boom = clamp(this.boom + this.boomV * dt, -0.62, 1.0);
    this.stick = clamp(this.stick + this.stickV * dt, 0.5, 2.6);
    // Einfach: Löffel behält seinen Winkel zum Boden, wenn der Arm sich bewegt (nur Kippen ändert ihn)
    const keep = simple ? this.boom - prev[1] - (this.stick - prev[2]) : 0;
    this.buck = clamp(this.buck + this.buckV * dt + keep, -0.85, 2.25);
    if (this.boom <= -0.62 || this.boom >= 1.0) this.boomV = 0;
    this.applyJoints();
    // Fahren
    const dr = this.drive(dt, thr, st, 0);
    this.updateGround(dt);
    this.root.updateMatrixWorld(true);
    this.bucket.computePoints(dt);
    // Blockierung: voller Löffel / Beton / max. Grabtiefe
    const tooDeep = this.bucket.tip.y < this.pos.y - 6.6;
    this.bucket.update(dt);
    const blocked = tooDeep || this.bucket.blocked || this.bucket.wouldBlock();
    if (blocked) {
      [this.swing, this.boom, this.stick, this.buck] = prev;
      this.swingV *= -0.1; this.boomV = 0; this.stickV = 0; this.buckV = 0;
      this.applyJoints();
      this.root.updateMatrixWorld(true);
      this.bucket.computePoints(0);
    }
    this.bucket.commitDepth();
    this.updateCylinders();
    // Ketten-Animation
    const vL = this.trackL, vR = this.trackR;
    this.tracks[0].tex.offset.x += (vL * dt) / 0.22;
    this.tracks[1].tex.offset.x += (vR * dt) / 0.22;
    this.hyd = clamp(demand / 1.6, 0, 1) + (blocked ? 0.4 : 0);
    this.load = clamp(res + (blocked ? 0.8 : 0) + this.hyd * 0.3, 0, 1);
    this.updateCommon(dt, 0.15 + this.hyd * 0.8 + this.load * 0.2);
  }

  soundState() {
    const s = super.soundState();
    s.track = (Math.abs(this.trackL) + Math.abs(this.trackR)) / 2;
    return s;
  }
  cameraTarget(out) {
    const a = this.yaw + this.swing;
    return out.set(this.pos.x + Math.sin(a) * 2.5, this.pos.y + 2.2, this.pos.z + Math.cos(a) * 2.5);
  }
  cameraYaw() {
    return this.mode === 'work' ? this.yaw + this.swing : this.yaw;
  }
  cabin(out, look) {
    this.upper.updateWorldMatrix(true, false);
    out.copy(this.cabEye).applyMatrix4(this.upper.matrixWorld);
    look.set(0, -0.25, 1).transformDirection(this.upper.matrixWorld);
  }
  hud() {
    const b = this.bucket;
    const T = this.world.terrain;
    const depth = b.tip.y - this.pos.y;
    return [
      ['Löffel', `${b.load.toFixed(2)} / ${b.cap.toFixed(1)} m³`, b.spillT > 0 && b.load > 0.02 ? 'verliert Material!' : b.load > 0.02 ? MAT_NAME[b.mat] : 'leer'],
      ['Schneidkante', `${depth >= 0 ? '+' : ''}${depth.toFixed(2)} m`, b.cutRate > 0 || b.resist > 0 ? soilName(b.hardness) : 'zum Planum'],
      ['Modus', this.mode === 'work' ? 'Arbeiten' : 'Fahren', `${(Math.abs(this.speed) * 3.6).toFixed(1)} km/h`],
    ];
  }
  serialize() {
    return { ...super.serialize(), sw: this.swing, bo: this.boom, st: this.stick, bu: this.buck, ld: this.bucket.load, m: this.bucket.mat };
  }
  deserialize(d) {
    super.deserialize(d);
    this.swing = d.sw; this.boom = d.bo; this.stick = d.st; this.buck = d.bu;
    this.bucket.load = d.ld || 0; this.bucket.mat = d.m || 1;
    this.applyJoints();
  }
}

// ---------------- Radlader (Knicklenkung) ----------------
export class WheelLoader extends Vehicle {
  constructor(world, x, z, yaw) {
    super(world, { name: 'Radlader', short: 'Radlader', kind: 'articulated', x, z, yaw, hl: 1.65, hw: 1.0, colHL: 3.15, colHW: 1.45, colOff: -0.6, maxSpeed: 8.0, revSpeed: 4, mass: 17, height: 3.4, exhaust: new THREE.Vector3(-0.45, 3.0, -2.6), audio: { idle: 750, max: 2200, cyl: 6, vol: 1 } });
    this.wheelbase = 3.3;
    this.accel = 1.6;
    this.tireW = 0.6; // Reifenbreite (Abdruck)
    this.lift = -0.05; this.liftV = 0;
    this.tiltA = 0.1; this.tiltV = 0;
    this.build();
  }

  build() {
    const pb = new PartBuilder();
    const Y = MATS.yellow, D = MATS.dark, B = MATS.black, S = MATS.steel;
    // Hinterwagen (Ursprung = Knickgelenk): schmale Motorhaube zwischen den Rädern, Kotflügel darüber,
    // gerundetes Heck-Gegengewicht mit Kühlergrill, Kabine mit schwarzem Rahmen
    const C = MATS.black, CH = MATS.chrome;
    const rear = (this.rearG = new THREE.Group());
    this.root.add(rear);
    pb.box(D, 1.0, 0.5, 3.0, 0, 0.95, -1.5);
    pb.profileX(Y, [[-1.45, 1.0], [-1.45, 2.2], [-2.9, 2.18], [-3.2, 2.08], [-3.3, 1.9], [-3.3, 1.0]], 1.36);
    for (const sx of [-0.69, 0.69]) for (let i = 0; i < 9; i++) pb.box(D, 0.02, 0.5, 0.05, sx, 1.75, -2.05 - i * 0.11);
    pb.box(D, 0.02, 1.05, 0.02, 0.685, 1.6, -1.85);
    pb.box(D, 0.02, 1.05, 0.02, -0.685, 1.6, -1.85);
    pb.profileX(Y, [[-3.2, 0.72], [-3.2, 1.95], [-3.5, 1.9], [-3.72, 1.62], [-3.78, 1.05], [-3.62, 0.72]], 2.2);
    for (let i = 0; i < 6; i++) pb.box(D, 1.5, 0.035, 0.05, 0, 1.62 + i * 0.045, -3.62 - i * 0.025, 0.6, 0, 0);
    pb.box(D, 2.25, 0.18, 0.2, 0, 0.78, -3.68);
    for (const sx of [-0.85, 0.85]) {
      pb.box(MATS.tail, 0.18, 0.1, 0.04, sx, 1.5, -3.77);
      pb.box(MATS.light, 0.12, 0.08, 0.04, sx * 0.8, 1.38, -3.775);
    }
    // Kotflügel über den Hinterrädern mit Trittfläche
    for (const sx of [-1.0, 1.0]) fenderArc(pb, Y, sx, 0.8, -1.65, 0.95, 0.72, 0.2, Math.PI - 0.25, 7);
    pb.box(D, 2.1, 0.06, 0.9, 0, 1.73, -2.85);
    // Auspuff, Ansaugrohr, Geländer
    pb.cyl(CH, 0.06, 0.07, 0.8, 10, -0.45, 2.6, -2.6);
    pb.cyl(D, 0.07, 0.07, 0.05, 10, -0.45, 3.02, -2.6);
    pb.cyl(D, 0.1, 0.1, 0.4, 10, 0.4, 2.4, -2.0);
    pb.tube(S, 0.022, [[0.68, 2.2, -1.6], [0.68, 2.5, -1.6], [0.68, 2.5, -2.9], [0.68, 2.18, -2.9]]);
    // Kabine
    pb.rbox(Y, 1.35, 0.26, 1.45, 0.06, 0, 1.38, -0.78);
    for (const x of [-0.64, 0.64]) {
      pb.beamYZ(C, 0.07, 0.08, 1.5, -0.02, 3.1, -0.14, x);
      pb.box(C, 0.07, 1.6, 0.08, x, 2.3, -1.5);
    }
    pb.box(C, 1.3, 0.08, 0.08, 0, 1.55, -0.03);
    pb.rbox(Y, 1.48, 0.14, 1.65, 0.06, 0, 3.17, -0.8);
    for (const [x, z, d] of [[-0.45, 0.02, 1], [0.45, 0.02, 1], [-0.45, -1.62, -1], [0.45, -1.62, -1]]) {
      pb.box(C, 0.18, 0.12, 0.09, x, 3.16, z);
      pb.box(MATS.light, 0.14, 0.08, 0.02, x, 3.16, z + d * 0.05);
    }
    pb.box(MATS.glass, 1.22, 1.5, 0.02, 0, 2.3, -0.08, -0.08, 0, 0);
    pb.box(MATS.glass, 0.02, 1.5, 1.38, 0.64, 2.32, -0.78);
    pb.box(MATS.glass, 0.02, 1.5, 1.38, -0.64, 2.32, -0.78);
    pb.box(MATS.glass, 1.22, 1.3, 0.02, 0, 2.4, -1.5);
    pb.rbox(C, 0.5, 0.16, 0.5, 0.05, 0, 1.75, -0.95);
    pb.rbox(C, 0.48, 0.65, 0.12, 0.05, 0, 2.1, -1.2, 0.15, 0, 0);
    pb.cyl(C, 0.18, 0.18, 0.04, 14, 0, 2.15, -0.45, 0.9, 0, 0); // Lenkrad
    pb.box(D, 0.12, 0.3, 0.45, 0.36, 1.75, -0.85);
    pb.box(C, 0.02, 0.6, 0.02, 0.15, 2.0, 0.0, 0, 0, 0.5); // Wischer
    // Aufstieg links mit Haltegriff, Spiegel
    for (let i = 0; i < 3; i++) pb.box(D, 0.36, 0.04, 0.22, 0.9, 0.55 + i * 0.32, -0.5);
    pb.box(D, 0.04, 1.1, 0.04, 1.06, 0.9, -0.5);
    pb.tube(S, 0.02, [[0.7, 1.6, -0.3], [0.74, 1.6, -0.3], [0.74, 2.8, -0.3], [0.7, 2.8, -0.3]]);
    for (const sx of [-1, 1]) {
      pb.tube(S, 0.015, [[sx * 0.66, 2.9, -0.15], [sx * 0.95, 2.95, -0.15]]);
      pb.box(C, 0.04, 0.24, 0.16, sx * 0.98, 2.82, -0.15);
    }
    pb.build(rear);
    this.beacon = makeBeacon(rear, 0, 3.24, -1.2);
    this.cabEye = new THREE.Vector3(0, 2.45, -0.75);
    // Vorderwagen: Rahmen, Hubgerüst-Türme, Kotflügel, Scheinwerfer
    const front = (this.frontG = new THREE.Group());
    this.root.add(front);
    pb.box(D, 1.1, 0.55, 2.2, 0, 0.95, 1.1);
    pb.box(D, 1.36, 0.45, 0.8, 0, 1.25, 0.5);
    for (const sx of [-0.62, 0.62]) pb.profileX(Y, [[0.1, 0.8], [0.95, 0.8], [0.95, 1.4], [0.85, 2.15], [0.45, 2.2], [0.25, 1.6]], 0.14, sx);
    pb.cylX(S, 0.12, 1.6, 10, 0, 2.0, 0.65);
    for (const sx of [-1.0, 1.0]) fenderArc(pb, D, sx, 0.8, 1.65, 0.95, 0.68, 0.55, Math.PI - 0.55, 5);
    for (const sx of [-0.55, 0.55]) {
      pb.box(C, 0.2, 0.15, 0.12, sx, 1.62, 1.1);
      pb.box(MATS.light, 0.16, 0.11, 0.02, sx, 1.62, 1.17);
    }
    pb.build(front);
    // Räder
    this.wheels = [];
    const wr = 0.8;
    for (const [g, z] of [[front, 1.65], [rear, -1.65]]) {
      for (const sx of [-1, 1]) {
        const w = makeWheel(wr, 0.6, MATS.yellow, 0.55, { lugs: 18 });
        w.position.set(sx * 1.0, wr, z);
        g.add(w);
        this.wheels.push(w);
      }
    }
    this.wheelR = wr;
    // Hubarm
    const arm = (this.armG = new THREE.Group());
    arm.position.set(0, 2.0, 0.65);
    front.add(arm);
    for (const sx of [-0.62, 0.62]) pb.beamYZ(Y, 0.2, 0.42, 0, 0, -0.35, 2.75, sx);
    pb.rbox(Y, 1.4, 0.3, 0.32, 0.08, 0, -0.2, 1.4);
    pb.cylX(S, 0.1, 1.5, 8, 0, 0, 0);
    pb.cylX(S, 0.08, 1.5, 8, 0, -0.35, 2.75);
    for (const sx of [-0.62, 0.62]) pb.box(D, 0.24, 0.1, 0.3, sx, -0.08, 1.4); // Zylinderaugen
    pb.build(arm);
    // Schaufel
    const bk = (this.bucketG = new THREE.Group());
    bk.position.set(0, -0.35, 2.75);
    arm.add(bk);
    const W = 2.7;
    // Profil: Drehpunkt hinten oben, Öffnung nach vorne (+Z)
    pb.profileX(MATS.yellowDirty, [[0.05, 0.25], [-0.1, 0.0], [-0.1, -0.7], [0.1, -1.0], [0.75, -1.08], [1.15, -1.1], [1.15, -1.0], [0.75, -0.98], [0.15, -0.9], [0.02, -0.65], [0.02, 0.05], [0.12, 0.3]], W);
    for (const sx of [-W / 2, W / 2]) pb.profileX(MATS.yellowDirty, [[-0.1, 0.3], [-0.12, -0.72], [0.1, -1.05], [1.15, -1.1], [0.6, 0.0]], 0.05, sx);
    pb.box(MATS.bucketWear, W, 0.06, 0.2, 0, -1.08, 1.12);
    pb.build(bk);
    this.bucket = new Bucket(this, bk, {
      cap: 2.8, width: W, tip: new THREE.Vector3(0, -1.08, 1.2), heel: new THREE.Vector3(0, -0.95, 0.1),
      open: new THREE.Vector3(0, 0.55, 1).normalize(), tipDir: new THREE.Vector3(0, -0.05, 1).normalize(), power: 45,
      contentPos: new THREE.Vector3(0, -0.6, 0.6), contentR: new THREE.Vector3(1.25, 0.5, 0.6), chunkR: 0.14,
    });
    const sc = this.world.scene;
    this.cyl = { liftL: new HydCylinder(sc, 0.1, 0.06, 1.0), liftR: new HydCylinder(sc, 0.1, 0.06, 1.0), tilt: new HydCylinder(sc, 0.12, 0.07, 1.1), steerL: new HydCylinder(sc, 0.06, 0.035, 0.45, MATS.dark), steerR: new HydCylinder(sc, 0.06, 0.035, 0.45, MATS.dark) };
    this.applyJoints();
  }

  applyJoints() {
    this.frontG.rotation.y = this.steer;
    this.armG.rotation.x = -this.lift;
    // Parallelführung: Schaufelwinkel relativ zum Arm ausgleichen
    this.bucketG.rotation.x = this.lift - this.tiltA;
  }

  updateCylinders() {
    this.root.updateMatrixWorld(true);
    const wp = (x, y, z, g) => new THREE.Vector3(x, y, z).applyMatrix4(g.matrixWorld);
    this.cyl.liftL.update(wp(0.62, 1.0, 0.2, this.frontG), wp(0.62, -0.3, 1.4, this.armG));
    this.cyl.liftR.update(wp(-0.62, 1.0, 0.2, this.frontG), wp(-0.62, -0.3, 1.4, this.armG));
    this.cyl.tilt.update(wp(0, 1.55, 0.95, this.frontG), wp(0, 0.15, -0.05, this.bucketG));
    this.cyl.steerL.update(wp(0.55, 1.0, -0.6, this.rearG), wp(0.5, 1.0, 0.35, this.frontG));
    this.cyl.steerR.update(wp(-0.55, 1.0, -0.6, this.rearG), wp(-0.5, 1.0, 0.35, this.frontG));
  }

  controls() {
    const iso = this.world.settings.iso;
    return {
      left: { up: 'Vor', down: 'Zurück', left: 'Lenken L', right: 'Lenken R' },
      right: { up: iso ? 'Senken' : 'Heben', down: iso ? 'Heben' : 'Senken', left: 'Ankippen', right: 'Auskippen' },
      buttons: [],
    };
  }

  update(dt, inp) {
    const iso = this.world.settings.iso;
    let thr = 0, st = 0, lf = 0, tl = 0;
    if (inp) {
      thr = inp.ly; st = inp.lx;
      lf = iso ? -inp.ry : inp.ry;
      tl = -inp.rx;
    }
    const res = this.bucket.resist;
    this.liftV = approach(this.liftV, lf * 0.38 * (1 - res * 0.5), dt * 1.8);
    this.tiltV = approach(this.tiltV, tl * 0.9, dt * 4);
    const prev = [this.lift, this.tiltA];
    const px = this.pos.x, pz = this.pos.z, pyaw = this.yaw;
    this.lift = clamp(this.lift + this.liftV * dt, -0.27, 1.05);
    this.tiltA = clamp(this.tiltA + this.tiltV * dt, -1.15, 0.75);
    this.drive(dt, thr, st, res * 0.6);
    this.applyJoints();
    this.updateGround(dt);
    this.root.updateMatrixWorld(true);
    this.bucket.computePoints(dt);
    this.bucket.update(dt);
    const blocked = this.bucket.blocked || this.bucket.wouldBlock();
    if (blocked) {
      [this.lift, this.tiltA] = prev;
      this.liftV = 0; this.tiltV = 0;
      this.pos.x = px; this.pos.z = pz; this.yaw = pyaw;
      if (this.speed > 0) this.speed = 0;
      this.applyJoints();
      this.updateGround(0);
      this.root.updateMatrixWorld(true);
      this.bucket.computePoints(0);
    }
    this.bucket.commitDepth();
    this.updateCylinders();
    // Räder drehen
    for (const w of this.wheels) w.userData.spin.rotation.x += (this.speed * dt) / this.wheelR;
    this.hyd = clamp(Math.abs(lf) + Math.abs(tl) * 0.6, 0, 1);
    this.load = clamp(res + (blocked ? 0.6 : 0) + Math.abs(thr) * 0.3, 0, 1);
    this.updateCommon(dt, 0.12 + Math.abs(thr) * 0.65 + this.hyd * 0.5 + this.load * 0.3);
  }

  soundState() {
    const s = super.soundState();
    s.reverse = this.speed < -0.1;
    return s;
  }
  cameraTarget(out) {
    return out.set(this.pos.x + Math.sin(this.yaw) * 1.5, this.pos.y + 2.0, this.pos.z + Math.cos(this.yaw) * 1.5);
  }
  cabin(out, look) {
    this.rearG.updateWorldMatrix(true, false);
    out.copy(this.cabEye).applyMatrix4(this.rearG.matrixWorld);
    look.set(0, -0.2, 1).transformDirection(this.root.matrixWorld);
  }
  hud() {
    const b = this.bucket;
    return [
      ['Schaufel', `${b.load.toFixed(2)} / ${b.cap.toFixed(1)} m³`, b.spillT > 0 && b.load > 0.02 ? 'verliert Material!' : b.load > 0.02 ? MAT_NAME[b.mat] : 'leer'],
      ['Tempo', `${(Math.abs(this.speed) * 3.6).toFixed(1)} km/h`, this.speed < -0.1 ? 'rückwärts' : ''],
      ['Hubhöhe', `${(b.tip.y - this.pos.y).toFixed(1)} m`, 'Schneidkante'],
    ];
  }
  serialize() {
    return { ...super.serialize(), li: this.lift, ti: this.tiltA, ld: this.bucket.load, m: this.bucket.mat };
  }
  deserialize(d) {
    super.deserialize(d);
    this.lift = d.li; this.tiltA = d.ti;
    this.bucket.load = d.ld || 0; this.bucket.mat = d.m || 1;
  }
}

// ---------------- Planierraupe ----------------
export class Dozer extends Vehicle {
  constructor(world, x, z, yaw) {
    super(world, { name: 'Planierraupe', short: 'Raupe', kind: 'tracked', x, z, yaw, hl: 1.45, hw: 0.95, colHL: 2.45, colHW: 1.75, colOff: 0.45, maxSpeed: 2.6, mass: 20, height: 3.2, exhaust: new THREE.Vector3(0.45, 3.0, 0.6), audio: { idle: 750, max: 1950, cyl: 6, vol: 1.1 } });
    this.blade = 0.3; this.bladeV = 0;
    this.bladeTilt = 0;
    this.pushVol = 0;
    this.build();
  }

  build() {
    const pb = new PartBuilder();
    const Y = MATS.yellow, D = MATS.dark, B = MATS.black, S = MATS.steel;
    const body = new THREE.Group();
    this.root.add(body);
    for (const sx of [-0.95, 0.95]) {
      pb.box(D, 0.35, 0.45, 2.9, sx, 0.45, 0);
      pb.cylX(D, 0.42, 0.5, 12, sx, 0.95, -1.3); // erhöhter Turas
      pb.cylX(S, 0.32, 0.5, 12, sx, 0.38, 1.45);
      for (let i = 0; i < 5; i++) pb.cylX(S, 0.12, 0.45, 8, sx, 0.15, -1.1 + i * 0.55);
    }
    pb.box(D, 1.6, 0.6, 3.2, 0, 0.9, 0);
    pb.box(Y, 1.45, 1.05, 2.0, 0, 1.6, 0.6); // Motorhaube
    pb.box(B, 1.2, 0.6, 0.12, 0, 1.55, 1.62); // Kühlergrill
    pb.box(Y, 2.2, 0.15, 2.3, 0, 1.25, -0.6); // Kotflügel
    pb.box(Y, 1.5, 0.2, 1.4, 0, 1.4, -0.8);
    pb.box(Y, 1.5, 0.1, 1.4, 0, 3.2, -0.85);
    for (const [x, z] of [[0.72, -0.15], [-0.72, -0.15], [0.72, -1.55], [-0.72, -1.55]]) pb.box(Y, 0.07, 1.8, 0.07, x, 2.3, z);
    pb.box(B, 0.5, 0.6, 0.5, 0, 1.8, -1.0);
    pb.box(D, 1.5, 0.5, 0.4, 0, 1.0, -1.75); // Heck
    pb.cyl(S, 0.06, 0.06, 0.8, 8, 0.45, 2.55, 0.6);
    pb.build(body);
    const glass = new THREE.Mesh(new THREE.BoxGeometry(1.38, 1.7, 1.33), MATS.glass);
    glass.position.set(0, 2.3, -0.85);
    body.add(glass);
    this.beacon = makeBeacon(body, 0.5, 3.25, -1.2);
    this.cabEye = new THREE.Vector3(0, 2.5, -0.8);
    this.tracks = [makeTrack(body, 0.95, 0.5, 3.4, 0.45, 0.5), makeTrack(body, -0.95, 0.5, 3.4, 0.45, 0.5)];
    // Schild an Schubrahmen (Drehpunkt hinten an den Laufwerken)
    const frame = (this.frameG = new THREE.Group());
    frame.position.set(0, 0.45, -0.2);
    this.root.add(frame);
    for (const sx of [-1.18, 1.18]) pb.beamYZ(Y, 0.18, 0.25, 0, 0, 0.1, 2.25, sx);
    pb.build(frame);
    const bl = (this.bladeG = new THREE.Group());
    bl.position.set(0, 0.1, 2.35);
    frame.add(bl);
    const BW = 3.4;
    pb.profileX(Y, [[0.0, -0.55], [0.18, -0.55], [0.12, -0.2], [0.18, 0.25], [0.32, 0.65], [0.38, 0.75], [0.22, 0.78], [-0.02, 0.4], [-0.1, 0.0], [-0.08, -0.5]], BW);
    for (const sx of [-BW / 2, BW / 2]) pb.profileX(Y, [[-0.1, -0.5], [0.2, -0.55], [0.38, 0.75], [-0.05, 0.6]], 0.05, sx);
    pb.box(MATS.bucketWear, BW, 0.1, 0.06, 0, -0.52, 0.18);
    pb.build(bl);
    this.bladeW = BW;
    const sc = this.world.scene;
    this.cyl = { l: new HydCylinder(sc, 0.08, 0.05, 1.0), r: new HydCylinder(sc, 0.08, 0.05, 1.0) };
    this.edge = new THREE.Vector3();
  }

  applyJoints() {
    // Schildhöhe über Rotation des Schubrahmens
    this.frameG.rotation.x = -Math.asin(clamp(this.blade / 2.35, -0.5, 0.6));
    this.bladeG.rotation.x = -this.frameG.rotation.x;
    this.bladeG.rotation.z = this.bladeTilt;
  }

  controls() {
    const iso = this.world.settings.iso;
    return {
      left: { up: 'Vor', down: 'Zurück', left: 'Links', right: 'Rechts' },
      right: { up: iso ? 'Schild ab' : 'Schild auf', down: iso ? 'Schild auf' : 'Schild ab', left: 'Neigen L', right: 'Neigen R' },
      buttons: [],
    };
  }

  update(dt, inp) {
    const iso = this.world.settings.iso;
    let thr = 0, st = 0, bl = 0, tl = 0;
    if (inp) {
      thr = inp.ly; st = inp.lx;
      bl = iso ? -inp.ry : inp.ry;
      tl = inp.rx;
    }
    this.bladeV = approach(this.bladeV, bl * 0.35, dt * 2.5);
    this.blade = clamp(this.blade + this.bladeV * dt, -0.45, 1.1);
    this.bladeTilt = clamp(this.bladeTilt + tl * 0.12 * dt, -0.1, 0.1);
    const resist = clamp(this.pushVol / 9, 0, 0.75);
    this.drive(dt, thr, st, resist);
    this.applyJoints();
    this.updateGround(dt);
    this.root.updateMatrixWorld(true);
    this.doBlade(dt);
    // Zylinder
    const wp = (x, y, z, g) => new THREE.Vector3(x, y, z).applyMatrix4(g.matrixWorld);
    this.cyl.l.update(wp(0.75, 1.75, 1.35, this.root), wp(0.75, 0.3, 0.05, this.bladeG));
    this.cyl.r.update(wp(-0.75, 1.75, 1.35, this.root), wp(-0.75, 0.3, 0.05, this.bladeG));
    this.tracks[0].tex.offset.x += (this.trackL * dt) / 0.22;
    this.tracks[1].tex.offset.x += (this.trackR * dt) / 0.22;
    this.hyd = Math.abs(bl) * 0.8;
    this.load = clamp(resist * 1.3 + Math.abs(thr) * 0.3, 0, 1);
    this.updateCommon(dt, 0.15 + Math.abs(thr) * 0.6 + this.load * 0.4 + this.hyd * 0.3);
  }

  // Schild: Boden über Schneidkante abschälen und vor dem Schild anhäufen
  doBlade(dt) {
    const T = this.world.terrain;
    const B = this.world.buildings;
    this.bladeG.updateWorldMatrix(true, false);
    const m = this.bladeG.matrixWorld;
    const n = 9;
    const fwd = this.fwd;
    let vol = 0;
    let front = 0;
    const sp = (this.trackL + this.trackR) / 2;
    const moving = Math.abs(sp) > 0.03;
    for (let i = 0; i < n; i++) {
      const lx = -this.bladeW / 2 + (this.bladeW * (i + 0.5)) / n;
      const p = _v.set(lx, -0.55, 0.15).applyMatrix4(m);
      if (i === (n >> 1)) this.edge.copy(p);
      const g = T.height(p.x, p.z);
      if (g > p.y + 0.01 && moving) {
        const seg = this.bladeW / n / 2;
        const sx = m.elements[0], sz = m.elements[2];
        const ln = Math.sqrt(sx * sx + sz * sz) || 1;
        const r = T.cutSegment(p.x - (sx / ln) * seg, p.z - (sz / ln) * seg, p.x + (sx / ln) * seg, p.z + (sz / ln) * seg, p.y, 0.3, 4);
        if (r.vol > 0) {
          const dir = sp >= 0 ? 1 : -1;
          T.deposit(p.x + fwd.x * 0.75 * dir, p.z + fwd.z * 0.75 * dir, r.vol, r.mat, 0.4);
          vol += r.vol;
        }
      }
      // Material vor dem Schild (für Widerstand)
      const fx = p.x + fwd.x * 0.6, fz = p.z + fwd.z * 0.6;
      front += Math.max(0, T.height(fx, fz) - p.y) * 0.6 * (this.bladeW / n);
    }
    this.pushVol = damp(this.pushVol, front * 1.5, 4, dt);
    if (vol > 0.002 && Math.random() < 0.2) this.world.effects.dust(this.edge.x + fwd.x, this.edge.y + 0.5, this.edge.z + fwd.z, 1, 0x9a8668, 1);
    // Abbruch mit dem Schild
    const vel = _v2.copy(fwd).multiplyScalar(sp);
    for (const lx of [-1.2, 0, 1.2]) {
      const p = _v.set(lx, 0.1, 0.1).applyMatrix4(m);
      const res = B.hitSphere(p, 0.6, vel, 55, dt);
      if (res.blocked) {
        this.trackL *= 0.3; this.trackR *= 0.3;
      }
      B.pushDebris(p, 0.8, vel);
    }
  }

  soundState() {
    const s = super.soundState();
    s.track = (Math.abs(this.trackL) + Math.abs(this.trackR)) / 2;
    s.reverse = (this.trackL + this.trackR) / 2 < -0.1;
    return s;
  }
  cabin(out, look) {
    out.copy(this.cabEye).applyMatrix4(this.root.matrixWorld);
    look.set(0, -0.25, 1).transformDirection(this.root.matrixWorld);
  }
  hud() {
    const rel = this.edge.y - this.pos.y;
    return [
      ['Schild', `${rel >= 0 ? '+' : ''}${rel.toFixed(2)} m`, 'zur Kettenauflage'],
      ['Schubvolumen', `${this.pushVol.toFixed(1)} m³`, this.pushVol > 5 ? 'schwer' : ''],
      ['Tempo', `${(Math.abs(this.speed) * 3.6).toFixed(1)} km/h`, ''],
    ];
  }
  serialize() {
    return { ...super.serialize(), bl: this.blade };
  }
  deserialize(d) {
    super.deserialize(d);
    this.blade = d.bl;
  }
}

// ---------------- Lkw-Fahrgestell (3-Achser) ----------------
class Truck extends Vehicle {
  constructor(world, o) {
    super(world, { kind: 'wheeled', hl: 2.6, hw: 1.0, colHL: 4.3, colHW: 1.3, colOff: 0.1, maxSpeed: 11, revSpeed: 3, height: 3.4, exhaust: new THREE.Vector3(-0.9, 3.4, 2.2), audio: { idle: 650, max: 1900, cyl: 6, vol: 0.9 }, ...o });
    this.wheelbase = 4.2;
    this.accel = 1.9;
  }
  // Kipper-Fahrerhaus im Stil eines modernen schweren Bau-Lkw (kantiges Tagesfahrerhaus,
  // großer dunkler Grill, Scheinwerfer mit V-Tagfahrlicht, Stahlstoßfänger mit Unterfahrschutz),
  // 8x4: zwei gelenkte Vorderachsen und Tandem hinten. Kein Markenzeichen.
  buildChassis(cabMat, accent = MATS.blue) {
    const pb = new PartBuilder();
    const D = MATS.dark, B = MATS.black, S = MATS.steel, W = cabMat, A = accent, CH = MATS.chrome;
    const ch = (this.chassis = new THREE.Group());
    this.root.add(ch);
    const AX = [3.3, 1.85, -1.5, -2.85];
    // Leiterrahmen mit Querträgern und Achsen
    for (const sx of [-0.42, 0.42]) pb.box(D, 0.14, 0.3, 8.0, sx, 0.95, -0.3);
    for (const z of [3.9, 2.6, 1.1, -0.3, -1.5, -2.85, -4.1]) pb.box(D, 0.84, 0.18, 0.12, 0, 0.95, z);
    for (const z of AX) pb.cylX(D, 0.08, 2.0, 6, 0, 0.55, z);
    for (const z of [-1.5, -2.85]) pb.box(D, 0.5, 0.36, 0.5, 0, 0.55, z); // Differentiale
    // Fahrerhaus: Seitenprofil mit geneigter Frontscheibe, kantig
    const CW = 2.32, FZ = 4.12;
    pb.profileX(W, [[2.2, 1.28], [FZ, 1.28], [FZ, 2.16], [4.09, 2.22], [3.96, 3.12], [3.86, 3.3], [2.26, 3.3], [2.2, 3.22]], CW);
    // Dach mit leicht abgesetzter Kappe
    pb.rbox(W, CW - 0.1, 0.1, 1.5, 0.05, 0, 3.34, 3.02);
    // Blaue Zierlinie rundum (Seiten und Front unter dem Grill)
    for (const sx of [-1, 1]) {
      pb.box(A, 0.012, 0.13, 1.9, sx * (CW / 2 + 0.006), 1.56, 3.17);
      pb.box(A, 0.012, 0.035, 1.9, sx * (CW / 2 + 0.006), 1.7, 3.17);
    }
    // Ecken der Front leicht abgerundet (senkrechte Kantenleisten)
    for (const sx of [-1, 1]) pb.cyl(W, 0.07, 0.07, 0.88, 8, sx * (CW / 2 - 0.03), 1.72, FZ - 0.03);
    // Sonnenblende über der Scheibe
    pb.box(D, CW - 0.04, 0.05, 0.36, 0, 3.2, 4.0, -0.22, 0, 0);
    for (const x of [-0.75, -0.25, 0.25, 0.75]) pb.box(MATS.beacon, 0.14, 0.06, 0.07, x, 3.26, 4.12);
    // Grill: große dunkle Fläche mit waagrechten Lamellen und Rahmen
    pb.box(B, 1.66, 0.62, 0.03, 0, 1.83, FZ + 0.012);
    for (let i = 0; i < 6; i++) pb.box(i === 3 ? CH : S, 1.58, i === 3 ? 0.07 : 0.045, 0.03, 0, 1.58 + i * 0.1, FZ + 0.03);
    pb.box(CH, 1.74, 0.04, 0.04, 0, 2.15, FZ + 0.02);
    for (const sx of [-1, 1]) pb.box(S, 0.05, 0.62, 0.04, sx * 0.85, 1.83, FZ + 0.02);
    // Tritt im Grill zum Scheibenputzen + Griffe an der A-Säule
    pb.box(S, 0.7, 0.04, 0.16, 0, 1.52, FZ + 0.08);
    for (const sx of [-1, 1]) pb.tube(B, 0.022, [[sx * 1.12, 2.3, 4.08], [sx * 1.17, 2.32, 4.02], [sx * 1.17, 2.95, 3.92]]);
    // Scheinwerfer in den unteren Ecken mit V-förmigem Tagfahrlicht
    for (const sx of [-1, 1]) {
      pb.box(B, 0.3, 0.3, 0.04, sx * 1.0, 1.43, FZ + 0.015);
      pb.box(A, 0.3, 0.07, 0.03, sx * 1.0, 1.31, FZ + 0.03);
    }
    // Stoßfänger: dreiteilig aus Stahl, mittig Abschleppbolzen, darunter Unterfahrschutz
    pb.rbox(D, 1.3, 0.32, 0.26, 0.05, 0, 1.06, FZ + 0.08);
    for (const sx of [-1, 1]) {
      pb.rbox(D, 0.56, 0.32, 0.26, 0.05, sx * 0.92, 1.06, FZ + 0.02, 0, sx * 0.12, 0);
      pb.box(B, 0.22, 0.04, 0.16, sx * 0.95, 0.94, FZ + 0.12); // Trittmulde in der Ecke
      pb.box(MATS.light, 0.16, 0.07, 0.02, sx * 0.88, 1.08, FZ + 0.16); // Nebelscheinwerfer
    }
    pb.box(S, 0.18, 0.12, 0.12, 0, 1.0, FZ + 0.23);
    pb.cyl(S, 0.04, 0.04, 0.22, 8, 0, 1.0, FZ + 0.27);
    pb.beamYZ(S, 1.9, 0.06, 0.88, FZ + 0.06, 0.56, FZ - 0.55);
    for (const sx of [-0.7, 0.7]) pb.box(S, 0.06, 0.12, 0.5, sx, 0.68, FZ - 0.25, 0.55, 0, 0);
    // Wischer
    for (const sx of [-0.5, 0.5]) pb.box(B, 0.72, 0.025, 0.03, sx, 2.27, 4.11, 0, 0, sx * 0.12);
    for (const sx of [-1, 1]) {
      const X = sx * (CW / 2);
      // Türfugen, Griffe, Fensterrahmen
      pb.box(D, 0.012, 1.86, 0.02, X + sx * 0.006, 2.25, 2.75);
      pb.box(D, 0.012, 1.0, 0.02, X + sx * 0.006, 1.78, 4.0);
      pb.box(D, 0.012, 0.02, 1.25, X + sx * 0.006, 1.29, 3.38);
      pb.box(S, 0.03, 0.04, 0.2, X + sx * 0.02, 2.2, 2.95);
      // Einstiegstreppe hinter der Lenkachse
      pb.box(B, 0.34, 0.05, 0.5, sx * 1.04, 1.0, 2.55);
      pb.box(B, 0.34, 0.05, 0.5, sx * 1.04, 0.62, 2.55);
      pb.box(D, 0.04, 0.48, 0.52, X + sx * 0.02, 0.84, 2.55);
      pb.tube(B, 0.02, [[X + sx * 0.03, 1.4, 2.3], [X + sx * 0.05, 2.6, 2.3]]);
      // Große Spiegel an Rohrauslegern, Weitwinkel darunter, Rampenspiegel vorn
      pb.tube(B, 0.022, [[X, 3.0, 3.85], [X + sx * 0.3, 3.05, 3.9], [X + sx * 0.3, 2.2, 3.95], [X, 2.25, 3.9]]);
      pb.rbox(B, 0.07, 0.48, 0.26, 0.05, X + sx * 0.36, 2.74, 3.95);
      pb.rbox(B, 0.07, 0.24, 0.24, 0.04, X + sx * 0.32, 2.3, 4.0);
      pb.rbox(B, 0.26, 0.06, 0.2, 0.03, sx * 0.85, 3.3, 4.22);
      // Kotflügel über beiden Lenkachsen, Spritzlappen
      for (const z of [3.3, 1.85]) {
        fenderArc(pb, B, sx * 1.02, 0.53, z, 0.64, 0.5, 0.08, 0.9, 3);
        fenderArc(pb, B, sx * 1.02, 0.53, z, 0.64, 0.5, Math.PI - 0.9, Math.PI - 0.08, 3);
      }
      pb.box(B, 0.5, 0.04, 2.15, sx * 1.02, 1.17, -2.17);
      pb.box(B, 0.46, 0.5, 0.02, sx * 1.02, 0.7, -3.5);
      pb.box(B, 0.46, 0.4, 0.02, sx * 1.02, 0.75, 1.05);
      // Seitenschutz zwischen den Achsen, Seitenmarkierungsleuchten
      pb.box(D, 0.04, 0.05, 2.0, sx * 1.08, 0.88, 0.25);
      pb.box(D, 0.04, 0.05, 2.0, sx * 1.08, 0.62, 0.25);
      for (const z of [0.9, -0.6, -2.2]) pb.box(MATS.beacon, 0.03, 0.06, 0.1, sx * 1.1, 0.9, z);
    }
    // Tank (rund) und Batteriekasten zwischen 2. Achse und Tandem, Auspuff und Luftansaugung hinter dem Haus
    pb.cyl(S, 0.27, 0.27, 1.1, 16, 0.8, 0.98, 0.25, Math.PI / 2, 0, 0);
    pb.box(B, 0.5, 0.45, 0.8, -0.82, 0.98, 0.25);
    pb.cyl(CH, 0.07, 0.07, 1.4, 10, -0.92, 2.9, 2.06);
    pb.box(S, 0.2, 0.6, 0.06, -0.92, 2.6, 2.14);
    pb.rbox(D, 0.34, 1.3, 0.28, 0.08, 0.92, 2.6, 2.04);
    pb.rbox(D, 0.4, 0.12, 0.4, 0.05, 0.92, 3.3, 2.04);
    // Rückleuchten-Träger
    pb.box(B, 2.3, 0.12, 0.08, 0, 1.0, -4.28);
    pb.build(ch);
    // Glas: Frontscheibe geneigt, Seitenfenster mit nach vorn abfallender Unterkante
    pb.box(MATS.glass, 2.1, 0.86, 0.02, 0, 2.67, 4.04, -0.135, 0, 0);
    const win = [[2.95, 2.34], [3.5, 2.34], [3.74, 2.08], [3.97, 2.08], [3.87, 3.0], [2.95, 3.0]];
    for (const sx of [-1, 1]) pb.profileX(MATS.glass, win, 0.02, sx * (CW / 2 + 0.008));
    pb.build(ch);
    for (const sx of [-1, 1]) {
      const l = new THREE.Mesh(new THREE.BoxGeometry(0.17, 0.13, 0.03), MATS.light);
      l.position.set(sx * 1.05, 1.44, FZ + 0.04);
      ch.add(l);
      // V-Tagfahrlicht: zwei schräge Leisten innen am Scheinwerfer
      for (const k of [-1, 1]) {
        const v = new THREE.Mesh(new THREE.BoxGeometry(0.022, 0.2, 0.02), MATS.light);
        v.position.set(sx * 0.9 + k * 0.038, 1.45, FZ + 0.045);
        v.rotation.z = -k * 0.38;
        ch.add(v);
      }
      const t = new THREE.Mesh(new THREE.BoxGeometry(0.25, 0.15, 0.05), MATS.tail);
      t.position.set(sx * 1.2, 1.0, -4.33);
      ch.add(t);
    }
    this.beacon = makeBeacon(ch, 0.62, 3.42, 3.3);
    this.cabEye = new THREE.Vector3(0.55, 2.78, 3.15);
    // Räder: zwei Lenkachsen vorn (hintere lenkt weniger), Tandem hinten
    this.wheels = [];
    this.steerWheels = [];
    const r = 0.53, rearMid = (AX[2] + AX[3]) / 2;
    for (const z of AX) {
      for (const sx of [-1, 1]) {
        const w = makeWheel(r, 0.42, MATS.steel, 0.6, { lugs: 20 });
        w.position.set(sx * 1.02, r, z);
        ch.add(w);
        this.wheels.push(w);
        if (z > 0) {
          w.userData.steerK = (z - rearMid) / (AX[0] - rearMid);
          this.steerWheels.push(w);
        }
      }
    }
    this.wheelR = r;
  }
  spinWheels(dt) {
    for (const w of this.wheels) w.userData.spin.rotation.x += (this.speed * dt) / this.wheelR;
    for (const w of this.steerWheels) w.rotation.y = w.userData.steerK ? Math.atan(Math.tan(this.steer) * w.userData.steerK) : this.steer;
  }
  controlsBase() {
    return { up: 'Gas', down: 'Bremse/Rück', left: 'Lenken L', right: 'Lenken R' };
  }
  soundState() {
    const s = super.soundState();
    s.reverse = this.speed < -0.1;
    return s;
  }
  cameraTarget(out) {
    return out.set(this.pos.x, this.pos.y + 2.4, this.pos.z);
  }
  cabin(out, look) {
    out.copy(this.cabEye).applyMatrix4(this.root.matrixWorld);
    look.set(0, -0.12, 1).transformDirection(this.root.matrixWorld);
  }
}

// ---------------- Dreiseitenkipper / Muldenkipper ----------------
export class DumpTruck extends Truck {
  constructor(world, x, z, yaw, o = {}) {
    super(world, { name: 'Kipper-Lkw', short: 'Kipper', x, z, yaw, mass: 13, ...o });
    this.bedA = 0; this.bedV = 0;
    this.cargo = 0;
    this.cargoMat = MAT.SOIL;
    this.cap = o.cap || 12;
    this.spillAcc = 0;
    this.build();
    world.catchers.push(this);
  }
  build() {
    this.buildChassis(MATS.white, MATS.blue);
    const pb = new PartBuilder();
    const Y = MATS.blue, D = MATS.dark;
    // Mulde mit Kipppunkt am Heck
    const bed = (this.bedG = new THREE.Group());
    bed.position.set(0, 1.2, -3.85);
    this.chassis.add(bed);
    const L = 5.4, Wd = 2.4, H = 1.15;
    this.bedDims = { L, W: Wd, H, z0: 0.15 };
    pb.box(Y, Wd, 0.12, L, 0, 0.06, L / 2 + 0.15);
    pb.box(Y, 0.08, H, L, Wd / 2 - 0.04, H / 2 + 0.1, L / 2 + 0.15);
    pb.box(Y, 0.08, H, L, -Wd / 2 + 0.04, H / 2 + 0.1, L / 2 + 0.15);
    pb.box(Y, Wd, H + 0.35, 0.1, 0, (H + 0.35) / 2 + 0.1, L + 0.15);
    pb.box(Y, Wd, 0.1, 0.6, 0, H + 0.4, L + 0.45); // Schutzdach
    for (let i = 1; i < 5; i++) {
      pb.box(D, 0.1, H * 0.9, 0.1, Wd / 2 + 0.03, H / 2 + 0.1, 0.15 + (L * i) / 5);
      pb.box(D, 0.1, H * 0.9, 0.1, -Wd / 2 - 0.03, H / 2 + 0.1, 0.15 + (L * i) / 5);
    }
    // Obergurt und Bodenkante (Stahlprofile), Hilfsrahmen unter der Mulde
    for (const sx of [-1, 1]) {
      pb.box(MATS.steel, 0.14, 0.1, L + 0.02, sx * (Wd / 2 + 0.01), H + 0.12, L / 2 + 0.15);
      pb.box(D, 0.12, 0.12, L, sx * (Wd / 2 - 0.02), 0.06, L / 2 + 0.15);
      pb.box(D, 0.14, 0.16, L - 0.3, sx * 0.42, -0.06, L / 2 + 0.2);
    }
    pb.build(bed);
    // Heckklappe (hängt oben)
    const gate = (this.gateG = new THREE.Group());
    gate.position.set(0, H + 0.1, 0.1);
    bed.add(gate);
    pb.box(Y, Wd, H, 0.08, 0, -H / 2, 0);
    pb.build(gate);
    // Ladung: Haufen als Höhenfeld mit Brocken obenauf
    this.heap = new BedHeap(bed, { W: Wd - 0.2, L: L - 0.25, z0: 0.275, floorY: 0.12 });
    this.ram = new HydCylinder(this.world.scene, 0.13, 0.09, 1.0, MATS.steel);
    this.bedInv = new THREE.Matrix4();
  }
  payloadMass() {
    return this.cargo * (MAT_DENSITY[this.cargoMat] || 1.6);
  }
  // Fängt fallendes Material in der Mulde auf
  tryCatch(o) {
    if (o.mat === MAT.CONCRETE && o.vol <= 0) return false;
    const L = this.bedDims.L, W = this.bedDims.W, Hw = this.bedDims.H;
    _v.set(o.x, o.y, o.z).applyMatrix4(this.bedInv);
    if (_v.z < 0.2 || _v.z > L + 0.1 || _v.y < -0.4) return false;
    const ax = Math.abs(_v.x), inner = W / 2 - 0.05;
    let rim = false;
    if (ax > W / 2 + 0.22) return false;
    if (ax > inner) {
      if (ax > W / 2 + 0.02 || _v.y > Hw - 0.2) {
        // schlägt auf die Bordwand-Oberkante und rutscht nach innen
        if (_v.y > Hw + 0.25 || _v.y < Hw - 0.2) return false;
        rim = true;
      }
      _v.x = Math.sign(_v.x) * (inner - 0.08);
    }
    const H = this.heap;
    const top = H.fy + H.heightAt(_v.x, _v.z);
    if (!rim && _v.y > top + 0.25) return false;
    if (this.cargo >= this.cap * 1.05) {
      // überläuft seitlich
      o.vx += _v.x > 0 ? 1.5 : -1.5;
      return false;
    }
    if (this.cargo < 0.05 || o.vol > this.cargo * 0.1) this.cargoMat = o.mat;
    // landet genau dort, wo es hinfällt; Brocken bleiben obenauf liegen
    H.addAt(_v.x, _v.z, o.vol, this.cargoMat);
    if (o.q) H.addChunk(_v.x, _v.z, o.r * 0.85, o.col, o.q);
    else if (o.sz > 0.08 && o.mat !== MAT.CONCRETE && o.mat !== MAT.HOTMIX && Math.random() < 0.35) H.addChunk(_v.x, _v.z, o.sz * 0.9, o.col);
    this.cargo += o.vol;
    return true;
  }
  // Andock-Ziele: Maschinen mit dockPose(truck) (Fertiger-Kübel, Platz vor der Fräse)
  findDock() {
    let best = null, bd = 1e9;
    for (const v of this.world.vehicles) {
      if (v === this || !v.dockPose) continue;
      const P = v.dockPose(this);
      if (!P) continue;
      const fx = Math.sin(P.yaw), fz = Math.cos(P.yaw);
      const dx = this.pos.x - P.x, dz = this.pos.z - P.z;
      const s = dx * fx + dz * fz, lat = Math.abs(dx * fz - dz * fx);
      const dy = Math.abs(wrapAngle(this.yaw - P.yaw));
      if (Math.abs(s) > 35 || lat > 7 || dy > 0.9) continue;
      if (lat > Math.abs(s) * 0.6 + 0.6) continue; // zu weit seitlich für eine Kurve
      const d = Math.abs(s) + lat * 2;
      if (d < bd) { bd = d; best = { v, label: P.label }; }
    }
    return best;
  }
  // Automatisch fahren wie ein Lkw-Fahrer: auf die Zielspur einschwenken, langsam ranfahren
  autoDock(dt) {
    const P = this.dock.v.dockPose(this);
    this.dock.t = (this.dock.t || 0) + dt;
    if (!P || this.dock.t > 60) {
      this.dock = null;
      this.speed = 0;
      return;
    }
    const fx = Math.sin(P.yaw), fz = Math.cos(P.yaw);
    const dx = this.pos.x - P.x, dz = this.pos.z - P.z;
    const s = dx * fx + dz * fz;
    const lat = dx * fz - dz * fx;
    const yawErr = wrapAngle(this.yaw - P.yaw);
    const dir = s > 0 ? -1 : 1; // rückwärts, wenn der Lkw vor dem Ziel steht
    const done = Math.abs(s) < 0.06 && Math.abs(lat) < 0.25 && Math.abs(yawErr) < 0.06;
    if (done || (this.dock.blockedT || 0) > 0.6) {
      const ok = Math.abs(s) < 0.7 && Math.abs(lat) < 0.5;
      this.dock = null;
      this.speed = 0;
      this.world.audio.shot('clank', 0.4, 0.05);
      this.world.ui.toast(ok ? P.done : 'Andocken nicht möglich – Weg frei machen oder näher heranfahren.', ok ? 'ok' : 'warn');
      return;
    }
    // Zielpunkt auf der Spur, etwas näher am Ziel (Lenkung wie beim Rangieren)
    const L = Math.min(Math.abs(s), 5);
    const ts = s - Math.sign(s) * L;
    const px = P.x + fx * ts, pz = P.z + fz * ts;
    let mx = px - this.pos.x, mz = pz - this.pos.z;
    const ml = Math.hypot(mx, mz);
    let wantYaw = P.yaw;
    if (ml > 0.2) wantYaw = dir > 0 ? Math.atan2(mx, mz) : Math.atan2(-mx, -mz);
    const vT = clamp(Math.abs(s) * 0.5, 0.35, 1.8);
    this.speed = approach(this.speed, dir * vT, dt * 1.5);
    const v = Math.abs(this.speed);
    const yawRate = clamp(wrapAngle(wantYaw - this.yaw) * 1.5, -v * 0.17, v * 0.17);
    const nyaw = this.yaw + yawRate * dt;
    const nx = this.pos.x + Math.sin(nyaw) * this.speed * dt, nz = this.pos.z + Math.cos(nyaw) * this.speed * dt;
    this.steer = clamp(dir * yawRate * 4.2 / Math.max(v, 0.3), -0.6, 0.6);
    if (this.world.vehicleBlocked(this, nx, nz, nyaw)) {
      this.dock.blockedT = (this.dock.blockedT || 0) + dt;
      this.speed = 0;
    } else {
      this.dock.blockedT = 0;
      this.pos.x = nx; this.pos.z = nz; this.yaw = nyaw;
    }
  }
  onButton(id) {
    if (id === 'dock') {
      const d = this.findDock();
      if (!d) return true;
      if (this.bedA > 0.05) { this.world.ui.toast('Erst die Mulde ganz senken.', 'warn'); return true; }
      this.dock = { v: d.v, t: 0 };
      this.follow = null;
      this.world.ui.toast(`${d.label} – der Fahrer rangiert. Stick bewegen zum Abbrechen.`, 'info');
      return true;
    }
    if (id === 'dockstop') {
      this.dock = null;
      this.speed = 0;
      return true;
    }
    return false;
  }
  // Ladung bleibt in der Mulde, wenn darunter ein voller Behälter steht (z. B. Fertiger-Kübel)
  dumpHeld() {
    const p = _v.set(0, 0.4, -0.1).applyMatrix4(this.bedG.matrixWorld);
    for (const c of this.world.catchers) if (c !== this && c.blocksDump && c.blocksDump(p)) return true;
    return false;
  }
  controls() {
    let buttons = [];
    if (this.dock) buttons = [{ id: 'dockstop', label: 'Stopp', hint: 'Andocken' }];
    else if (this.world.map === 'autobahn') {
      const d = this.findDock();
      if (d) buttons = [{ id: 'dock', label: d.label, hint: 'Automatik' }];
    }
    return { left: this.controlsBase(), right: { up: 'Mulde heben', down: 'Mulde senken', left: '', right: '' }, buttons };
  }
  update(dt, inp) {
    let thr = 0, st = 0, bd = 0;
    if (inp) { thr = inp.ly; st = inp.lx; bd = inp.ry; }
    else if (this.follow) {
      // rückt vor der Fräse automatisch nach
      thr = this.follow.thr;
      this.follow.t -= dt;
      if (this.follow.t <= 0) this.follow = null;
    }
    if (this.dock && (Math.abs(thr) > 0.3 || Math.abs(st) > 0.3) && inp) {
      this.dock = null;
      this.world.ui.toast('Andocken abgebrochen.', 'info');
    }
    if (this.dock) this.autoDock(dt);
    else this.drive(dt, thr, st, 0);
    this.updateGround(dt);
    this.bedV = approach(this.bedV, bd > 0.2 ? 0.16 : bd < -0.2 ? -0.22 : 0, dt * 1.5);
    this.bedA = clamp(this.bedA + this.bedV * dt, 0, 0.9);
    if (this.bedA <= 0 || this.bedA >= 0.9) this.bedV = 0;
    this.bedG.rotation.x = -this.bedA;
    this.gateG.rotation.x = this.bedA * 0.92;
    this.root.updateMatrixWorld(true);
    this.bedInv.copy(this.bedG.matrixWorld).invert();
    // Abkippen: Material rutscht ab ca. 22°
    let dumping = false;
    if (this.cargo > 0 && this.bedA > 0.38 && !this.dumpHeld()) {
      dumping = true;
      const flow = Math.min(this.cargo, this.cap * 0.32 * (this.bedA - 0.36) * dt * 3);
      this.cargo -= flow;
      this.spillAcc += flow;
      const chunk = 0.06;
      while (this.spillAcc > chunk) {
        this.spillAcc -= chunk;
        const p = _v.set((Math.random() - 0.5) * 2.0, 0.25 + Math.random() * 0.3, -0.1).applyMatrix4(this.bedG.matrixWorld);
        const dir = this.forward;
        if (this.world.clods && this.cargoMat !== MAT.CONCRETE && this.cargoMat !== MAT.HOTMIX && Math.random() < 0.45) {
          this.world.clods.spawn(p.x, p.y + 0.1, p.z, -dir.x * 1.4 + (Math.random() - 0.5) * 0.6, -0.2, -dir.z * 1.4 + (Math.random() - 0.5) * 0.6, chunk * (1.5 + Math.random() * 2.5), this.cargoMat);
        } else this.world.soil.spawn(p.x, p.y, p.z, -dir.x * 1.2 + (Math.random() - 0.5) * 0.4, -0.3, -dir.z * 1.2 + (Math.random() - 0.5) * 0.4, chunk, this.cargoMat);
      }
      if (Math.random() < 0.2) this.world.audio.shot('soil', 1, 0.15);
      if (Math.random() < 0.1) this.world.effects.dust(this.pos.x - this.fwd.x * 5, this.pos.y + 0.5, this.pos.z - this.fwd.z * 5, 2, 0x9b8a70, 1.4);
    }
    // Asphaltmischanlage: unter dem Verladesilo mit Heißasphalt beladen
    const ap = this.world.asphaltPlant;
    if (ap) {
      const dx = this.pos.x - ap.x, dz = this.pos.z - ap.z;
      const under = dx * dx + dz * dz < 6.5 && Math.abs(this.speed) < 0.25 && this.bedA < 0.05;
      if (under && this.cargo < this.cap) {
        if (this.cargo > 0.05 && this.cargoMat !== MAT.HOTMIX) {
          if (!this.plantWarn) { this.plantWarn = true; this.world.ui.toast('Mulde zuerst leeren – Heißasphalt nur in eine leere Mulde.', 'warn'); }
        } else {
          this.cargoMat = MAT.HOTMIX;
          this.cargo = Math.min(this.cap, this.cargo + dt * 1.6);
          if (Math.random() < 0.4) this.world.effects.dust(ap.x + (Math.random() - 0.5), this.pos.y + 3.2, ap.z + (Math.random() - 0.5), 1, 0xdedad2, 1.1);
          if (this.cargo >= this.cap) this.world.ui.toast('Kipper beladen: 12 m³ Heißasphalt (ca. 160 °C). Zum Fertiger fahren und rückwärts an den Kübel.', 'ok');
        }
      } else if (!under) this.plantWarn = false;
    }
    // Heißes Mischgut dampft
    if (this.cargoMat === MAT.HOTMIX && this.cargo > 0.5 && Math.random() < dt * 2.5) {
      const p = _v.set((Math.random() - 0.5) * 1.6, 1.3, 1 + Math.random() * 4).applyMatrix4(this.bedG.matrixWorld);
      this.world.effects.dust(p.x, p.y, p.z, 1, 0xe4e2dc, 0.7);
    }
    const f = this.cargo / this.cap;
    this.heap.update(dt, this.cargo, this.cargoMat, this.bedA, dumping);
    const wp = (x, y, z, g) => new THREE.Vector3(x, y, z).applyMatrix4(g.matrixWorld);
    const ra = this.ramA || [0, 1.05, 1.45], rb = this.ramB || [0, 0.05, 5.2];
    this.ram.update(wp(ra[0], ra[1], ra[2], this.chassis), wp(rb[0], rb[1], rb[2], this.bedG));
    this.ram.setVisible(this.bedA > 0.02);
    this.spinWheels(dt);
    this.hyd = Math.abs(this.bedV) * 5;
    this.load = clamp(Math.abs(thr) * (0.4 + f * 0.5) + this.hyd * 0.4, 0, 1);
    this.updateCommon(dt, 0.1 + Math.abs(thr) * 0.6 + Math.abs(this.speed) / this.maxSpeed * 0.3 + this.hyd * 0.4);
  }
  hud() {
    const t = this.payloadMass();
    return [
      ['Ladung', `${this.cargo.toFixed(1)} / ${this.cap} m³`, this.cargo > 0.05 ? `${MAT_NAME[this.cargoMat]}, ${t.toFixed(1)} t` : 'leer'],
      ['Tempo', `${(Math.abs(this.speed) * 3.6).toFixed(0)} km/h`, this.speed < -0.1 ? 'rückwärts' : ''],
      ['Mulde', `${Math.round((this.bedA * 180) / Math.PI)}°`, t > 15 ? 'überladen!' : ''],
    ];
  }
  serialize() {
    return { ...super.serialize(), c: this.cargo, cm: this.cargoMat };
  }
  deserialize(d) {
    super.deserialize(d);
    this.cargo = d.c || 0;
    this.cargoMat = d.cm || 1;
  }
}

// ---------------- Knickgelenkter Dumper (6×6, Muldenkipper fürs Gelände) ----------------
// Vorderwagen mit Kabine und Motor lenkt über das Knickgelenk, Hinterwagen mit Pendel-Tandemachse und Mulde.
export class ArticulatedDumper extends DumpTruck {
  constructor(world, x, z, yaw) {
    super(world, x, z, yaw, {
      name: 'Knickgelenkter Dumper', short: 'Dumper', kind: 'articulated', mass: 20, cap: 15,
      hl: 2.45, hw: 1.1, colHL: 4.45, colHW: 1.35, colOff: 0.25, maxSpeed: 10, revSpeed: 4, height: 3.6,
      audio: { idle: 680, max: 2050, cyl: 6, vol: 1 },
    });
    this.wheelbase = 4.9;
    this.accel = 1.7;
    this.tireW = 0.66;
  }
  build() {
    const pb = new PartBuilder();
    const Y = MATS.yellow, D = MATS.dark, B = MATS.black, S = MATS.steel, CH = MATS.chrome;
    const R = 0.78, TW = 0.62;
    // ----- Hinterwagen (Ursprung) -----
    const rear = (this.chassis = this.rearG = new THREE.Group());
    this.root.add(rear);
    pb.box(D, 0.9, 0.6, 0.5, 0, 1.0, 0.75);
    for (const sx of [-0.4, 0.4]) pb.box(D, 0.25, 0.4, 4.7, sx, 1.05, -1.65);
    for (const z of [-0.6, -2.45, -3.9]) pb.box(D, 0.8, 0.2, 0.14, 0, 1.05, z);
    // Pendel-Tandem: Achsen und Schwingen
    for (const z of [-1.75, -3.15]) {
      pb.cylX(D, 0.15, 2.0, 8, 0, R, z);
      pb.rbox(D, 0.5, 0.45, 0.5, 0.08, 0, R, z);
    }
    for (const sx of [-0.66, 0.66]) {
      pb.rbox(D, 0.2, 0.32, 1.95, 0.1, sx, R + 0.05, -2.45);
      pb.cylX(S, 0.12, 0.3, 10, sx, R + 0.05, -2.45);
    }
    // Kotflügel über dem Tandem, Rückleuchten, Anhängebock
    for (const sx of [-1.1, 1.1]) {
      pb.box(D, 0.74, 0.05, 2.7, sx, R + 0.92, -2.45);
      pb.box(D, 0.74, 0.05, 0.5, sx, R + 0.75, -0.95, 0.6, 0, 0);
      pb.box(D, 0.74, 0.05, 0.5, sx, R + 0.75, -3.95, -0.6, 0, 0);
      pb.box(D, 0.05, 0.3, 2.6, sx + Math.sign(sx) * 0.37, R + 0.8, -2.45);
    }
    for (const sx of [-0.75, 0.75]) {
      pb.box(B, 0.3, 0.2, 0.08, sx, 1.15, -4.05);
      pb.box(MATS.tail, 0.22, 0.12, 0.04, sx, 1.15, -4.1);
    }
    pb.box(D, 0.5, 0.25, 0.3, 0, 0.85, -4.05);
    pb.build(rear);
    // ----- Mulde: Drehpunkt hinten, offenes Heck mit hochgezogenem Boden, Schutzdach vorne -----
    const bed = (this.bedG = new THREE.Group());
    bed.position.set(0, 1.72, -3.95);
    rear.add(bed);
    const L = 4.8, Wd = 2.5, H = 1.3;
    this.bedDims = { L, W: Wd, H, z0: 0.15 };
    pb.box(Y, Wd, 0.14, L - 0.5, 0, 0.07, L / 2 + 0.25);
    pb.box(Y, Wd, 0.14, 0.75, 0, 0.18, 0.3, 0.35, 0, 0); // hochgezogener Heckboden
    for (const sx of [-1, 1]) {
      pb.profileX(Y, [[0.0, 0.05], [L, 0.05], [L, H + 0.25], [0.6, H + 0.1], [0.0, H - 0.25]], 0.1, sx * (Wd / 2 - 0.05));
      pb.rbox(Y, 0.16, 0.14, L - 0.5, 0.05, sx * (Wd / 2 - 0.02), H + 0.06, L / 2 + 0.3);
      for (let i = 0; i < 4; i++) pb.box(D, 0.08, H * 0.85, 0.12, sx * (Wd / 2 + 0.03), H * 0.5, 0.9 + i * 1.1);
    }
    pb.box(Y, Wd, H + 0.5, 0.12, 0, (H + 0.5) / 2, L);
    pb.box(Y, Wd + 0.1, 0.1, 0.45, 0, H + 0.5, L + 0.2); // Schutzdach
    for (let i = 0; i < 3; i++) pb.box(D, Wd * 0.9, 0.08, 0.1, 0, 0.4 + i * 0.4, L + 0.07);
    for (const sx of [-0.45, 0.45]) pb.box(D, 0.18, 0.22, L - 0.4, sx, -0.1, L / 2 + 0.2); // Längsträger unten
    pb.build(bed);
    this.gateG = new THREE.Group(); // offenes Heck, keine Klappe
    bed.add(this.gateG);
    this.heap = new BedHeap(bed, { W: Wd - 0.25, L: L - 0.5, z0: 0.5, floorY: 0.14 });
    this.ram = new HydCylinder(this.world.scene, 0.13, 0.09, 1.6, MATS.steel);
    this.ramA = [0, 0.9, -0.6];
    this.ramB = [0, -0.05, 2.9];
    this.bedInv = new THREE.Matrix4();
    // ----- Vorderwagen (dreht im Knickgelenk) -----
    const front = (this.frontG = new THREE.Group());
    front.position.z = 1.0;
    this.root.add(front);
    pb.cyl(D, 0.22, 0.22, 0.75, 12, 0, 1.0, 0);
    pb.box(D, 0.8, 0.5, 2.9, 0, 1.0, 1.35);
    pb.cylX(D, 0.16, 2.0, 8, 0, R, 1.45);
    pb.rbox(D, 0.5, 0.45, 0.5, 0.08, 0, R, 1.45);
    // Motorhaube mit Kühlergrill vorne, Seitenlüftung
    pb.profileX(Y, [[2.1, 1.25], [2.1, 2.72], [3.25, 2.55], [3.6, 2.35], [3.72, 2.0], [3.72, 1.25]], 1.5);
    for (let i = 0; i < 7; i++) pb.box(D, 1.2, 0.05, 0.04, 0, 1.45 + i * 0.1, 3.74);
    for (const sx of [-0.76, 0.76]) for (let i = 0; i < 6; i++) pb.box(D, 0.02, 0.45, 0.05, sx, 2.0, 2.45 + i * 0.12);
    pb.rbox(D, 2.3, 0.32, 0.28, 0.06, 0, 1.12, 3.8);
    for (const sx of [-0.62, 0.62]) {
      pb.box(B, 0.22, 0.16, 0.06, sx, 2.12, 3.68);
      pb.box(MATS.light, 0.17, 0.11, 0.02, sx, 2.12, 3.72);
    }
    // Kotflügel vorne mit Trittfläche
    for (const sx of [-1.1, 1.1]) fenderArc(pb, Y, sx, R, 1.45, 0.98, 0.72, 0.3, Math.PI - 0.3, 7);
    pb.box(D, 2.95, 0.06, 0.7, 0, R + 0.95, 1.45);
    // Kabine mittig über der Vorderachse
    pb.rbox(Y, 1.7, 0.3, 1.5, 0.06, 0, 1.72, 1.45);
    for (const sx of [-0.8, 0.8]) {
      pb.beamYZ(B, 0.07, 0.08, 1.85, 2.15, 3.35, 2.02, sx);
      pb.box(B, 0.07, 1.55, 0.08, sx, 2.62, 0.75);
    }
    pb.box(B, 1.6, 0.08, 0.08, 0, 1.9, 2.15);
    pb.rbox(Y, 1.82, 0.14, 1.66, 0.06, 0, 3.42, 1.42);
    for (const x of [-0.55, 0.55]) {
      pb.box(B, 0.18, 0.12, 0.09, x, 3.42, 2.27);
      pb.box(MATS.light, 0.14, 0.08, 0.02, x, 3.42, 2.32);
    }
    pb.box(MATS.glass, 1.54, 1.42, 0.02, 0, 2.62, 2.09, -0.08, 0, 0);
    for (const sx of [-0.8, 0.8]) pb.box(MATS.glass, 0.02, 1.4, 1.3, sx, 2.64, 1.42);
    pb.box(MATS.glass, 1.54, 1.2, 0.02, 0, 2.72, 0.76);
    pb.rbox(B, 0.5, 0.16, 0.5, 0.05, 0, 2.05, 1.3);
    pb.rbox(B, 0.48, 0.65, 0.12, 0.05, 0, 2.4, 1.05, 0.15, 0, 0);
    pb.cyl(B, 0.18, 0.18, 0.04, 14, 0, 2.45, 1.75, 0.9, 0, 0);
    pb.box(B, 0.02, 0.6, 0.02, 0.2, 2.3, 2.12, 0, 0, 0.5);
    // Aufstieg links hinter dem Vorderrad, Spiegel, Auspuff
    for (let i = 0; i < 3; i++) pb.box(D, 0.36, 0.04, 0.24, 0.98, 0.55 + i * 0.36, 0.42);
    pb.box(D, 0.04, 1.2, 0.04, 1.15, 0.95, 0.42);
    pb.tube(S, 0.02, [[0.82, 1.9, 0.6], [0.86, 1.9, 0.6], [0.86, 3.1, 0.6], [0.82, 3.1, 0.6]]);
    for (const sx of [-1, 1]) {
      pb.tube(S, 0.015, [[sx * 0.82, 3.2, 2.0], [sx * 1.2, 3.25, 2.05]]);
      pb.box(B, 0.05, 0.3, 0.18, sx * 1.24, 3.1, 2.05);
    }
    pb.cyl(CH, 0.07, 0.08, 0.9, 10, -0.6, 3.0, 2.3);
    pb.cyl(D, 0.085, 0.085, 0.05, 10, -0.6, 3.47, 2.3);
    pb.build(front);
    this.beacon = makeBeacon(front, 0, 3.49, 1.0);
    this.cabEye = new THREE.Vector3(0, 2.8, 1.4);
    this.exhaustParent = front;
    this.exhaustL = new THREE.Vector3(-0.6, 3.55, 2.3);
    // Räder: 2 vorne am Vorderwagen, 4 hinten am Tandem
    this.wheels = [];
    this.steerWheels = [];
    for (const [g, z] of [[front, 1.45], [rear, -1.75], [rear, -3.15]]) {
      for (const sx of [-1, 1]) {
        const w = makeWheel(R, TW, MATS.yellow, 0.55, { lugs: 18 });
        w.position.set(sx * 1.1, R, z);
        g.add(w);
        this.wheels.push(w);
      }
    }
    this.wheelR = R;
    const sc = this.world.scene;
    this.steerCyl = [new HydCylinder(sc, 0.06, 0.035, 0.45, MATS.dark), new HydCylinder(sc, 0.06, 0.035, 0.45, MATS.dark)];
  }
  spinWheels(dt) {
    super.spinWheels(dt);
    // Knicklenkung und Lenkzylinder
    this.frontG.rotation.y = this.steer;
    this.frontG.updateMatrixWorld(true);
    const wp = (x, y, z, g) => new THREE.Vector3(x, y, z).applyMatrix4(g.matrixWorld);
    this.steerCyl[0].update(wp(0.42, 1.0, 0.2, this.rearG), wp(0.38, 1.0, 0.75, this.frontG));
    this.steerCyl[1].update(wp(-0.42, 1.0, 0.2, this.rearG), wp(-0.38, 1.0, 0.75, this.frontG));
  }
  cameraTarget(out) {
    return out.set(this.pos.x, this.pos.y + 2.6, this.pos.z);
  }
  cabin(out, look) {
    this.frontG.updateWorldMatrix(true, false);
    out.copy(this.cabEye).applyMatrix4(this.frontG.matrixWorld);
    look.set(0, -0.12, 1).transformDirection(this.frontG.matrixWorld);
  }
}

// ---------------- Fahrmischer ----------------
export class MixerTruck extends Truck {
  constructor(world, x, z, yaw) {
    super(world, { name: 'Fahrmischer', short: 'Mischer', x, z, yaw, mass: 14, wade: 0.7 });
    this.cap = 9;
    this.concrete = 9;
    this.pouring = false;
    this.chuteYaw = 0;
    this.chuteP = 0.5;
    this.drumA = 0;
    this.pourAcc = 0;
    this.fillT = 0;
    this.build();
  }
  build() {
    this.buildChassis(MATS.blue, MATS.white);
    const pb = new PartBuilder();
    // Trommel, geneigt
    const drumG = (this.drumG = new THREE.Group());
    drumG.position.set(0, 2.45, -0.9);
    drumG.rotation.x = -0.2;
    this.chassis.add(drumG);
    const spin = (this.drumSpin = new THREE.Group());
    drumG.add(spin);
    const prof = [];
    for (let i = 0; i <= 14; i++) {
      const t = i / 14;
      const r = t < 0.12 ? 0.55 + t * 3.5 : t < 0.6 ? 1.0 : 1.0 - (t - 0.6) * 1.4;
      prof.push(new THREE.Vector2(Math.max(0.35, r), (t - 0.5) * 5.0));
    }
    const lg = new THREE.LatheGeometry(prof, 20);
    lg.rotateX(-Math.PI / 2);
    const drum = new THREE.Mesh(lg, MATS.drum);
    drum.castShadow = true;
    spin.add(drum);
    // Mischwendel (sichtbare Streifen)
    for (let i = 0; i < 6; i++) {
      const stripe = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.05, 3.2), MATS.red);
      const a = (i / 6) * Math.PI * 2;
      stripe.position.set(Math.cos(a) * 1.0, Math.sin(a) * 1.0, 0.2);
      stripe.rotation.z = a;
      spin.add(stripe);
    }
    pb.box(MATS.dark, 1.4, 0.3, 4.6, 0, 1.25, -0.9);
    pb.box(MATS.blue, 1.3, 1.0, 0.25, 0, 1.8, 1.4);
    pb.box(MATS.steel, 0.9, 0.7, 0.9, 0, 3.3, -3.6); // Einfülltrichter
    pb.build(this.chassis);
    // Schurre
    const ch = (this.chuteG = new THREE.Group());
    ch.position.set(0, 2.2, -3.95);
    this.chassis.add(ch);
    const chA = (this.chuteArm = new THREE.Group());
    ch.add(chA);
    pb.box(MATS.steel, 0.42, 0.06, 1.8, 0, 0, -0.9);
    pb.box(MATS.steel, 0.04, 0.18, 1.8, 0.21, 0.08, -0.9);
    pb.box(MATS.steel, 0.04, 0.18, 1.8, -0.21, 0.08, -0.9);
    pb.build(chA);
    this.chuteEnd = new THREE.Vector3(0, 0, -1.8);
  }
  payloadMass() {
    return this.concrete * 2.35;
  }
  controls() {
    return {
      left: this.controlsBase(),
      right: { up: 'Schurre auf', down: 'Schurre ab', left: 'Schurre L', right: 'Schurre R' },
      buttons: [{ id: 'pour', label: this.pouring ? 'Stopp' : 'Beton ablassen', hint: 'Trommel' }],
    };
  }
  onButton(id) {
    if (id === 'pour') {
      if (!this.pouring && this.concrete <= 0.01) {
        this.world.ui.toast('Trommel leer – am Betonwerk neu beladen.', 'warn');
        return true;
      }
      this.pouring = !this.pouring;
      return true;
    }
  }
  update(dt, inp) {
    let thr = 0, st = 0;
    if (inp) {
      thr = inp.ly; st = inp.lx;
      this.chuteYaw = clamp(this.chuteYaw - inp.rx * 0.8 * dt, -1.2, 1.2);
      this.chuteP = clamp(this.chuteP - inp.ry * 0.5 * dt, 0.15, 0.9);
    }
    this.drive(dt, thr, st, 0);
    this.updateGround(dt);
    this.chuteG.rotation.y = this.chuteYaw;
    this.chuteArm.rotation.x = -this.chuteP;
    // Trommel: Mischen langsam, Entleeren rückwärts schnell
    this.drumA += dt * (this.pouring ? -2.6 : 0.9);
    this.drumSpin.rotation.z = this.drumA;
    this.root.updateMatrixWorld(true);
    if (this.pouring) {
      if (this.concrete <= 0) {
        this.pouring = false;
        this.world.ui.toast('Fahrmischer leer.', 'info');
      } else {
        const rate = 0.45 * dt;
        const v = Math.min(rate, this.concrete);
        this.concrete -= v;
        this.pourAcc += v;
        const end = _v.copy(this.chuteEnd).applyMatrix4(this.chuteArm.matrixWorld);
        const dir = _v2.set(0, 0, -1).transformDirection(this.chuteArm.matrixWorld);
        while (this.pourAcc > 0.03) {
          this.pourAcc -= 0.03;
          this.world.soil.spawn(end.x + (Math.random() - 0.5) * 0.2, end.y, end.z + (Math.random() - 0.5) * 0.2, dir.x * 1.2, dir.y * 1.2, dir.z * 1.2, 0.03, MAT.CONCRETE, 0.12);
        }
      }
    }
    // Betonwerk: Beladung
    const plant = this.world.plant;
    if (plant) {
      const dx = this.pos.x - plant.x, dz = this.pos.z - plant.z;
      if (dx * dx + dz * dz < 9 && Math.abs(this.speed) < 0.2 && this.concrete < this.cap) {
        this.fillT += dt;
        this.concrete = Math.min(this.cap, this.concrete + dt * 1.2);
        if (Math.random() < 0.3) this.world.effects.dust(plant.x, this.pos.y + 3.6, plant.z, 1, 0xc8c8c2, 0.8);
        if (this.concrete >= this.cap) this.world.ui.toast('Fahrmischer beladen: 9 m³ Beton C25/30.', 'ok');
      }
    }
    this.spinWheels(dt);
    this.hyd = this.pouring ? 0.5 : 0.1;
    this.load = clamp(Math.abs(thr) * 0.5 + (this.pouring ? 0.4 : 0.1), 0, 1);
    this.updateCommon(dt, 0.15 + Math.abs(thr) * 0.6 + (this.pouring ? 0.35 : 0));
  }
  hud() {
    return [
      ['Beton', `${this.concrete.toFixed(1)} / ${this.cap} m³`, this.pouring ? 'Entleeren…' : 'Mischen'],
      ['Tempo', `${(Math.abs(this.speed) * 3.6).toFixed(0)} km/h`, ''],
      ['Schurre', `${Math.round((this.chuteYaw * 180) / Math.PI)}°`, ''],
    ];
  }
  serialize() {
    return { ...super.serialize(), c: this.concrete };
  }
  deserialize(d) {
    super.deserialize(d);
    this.concrete = d.c ?? 9;
  }
}
