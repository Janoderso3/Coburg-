// Straßenbaumaschinen für die Autobahn: Kaltfräse, Asphaltfertiger, Tandemwalze, Bagger mit Hydraulikhammer
import { clamp, approach } from './util.js';
import { MAT } from './terrain.js';
import { MATS, PartBuilder, makeTrack, HydCylinder, makeBeacon } from './models.js';
import { Vehicle, Excavator } from './vehicles.js';

const _v = new THREE.Vector3();
const _v2 = new THREE.Vector3();
const rnd = () => Math.random() - 0.5;

// Lokale Achsen einer Maschine: vorn (fx, fz), links (lx, lz)
function axes(v) {
  const s = Math.sin(v.yaw), c = Math.cos(v.yaw);
  return { fx: s, fz: c, lx: c, lz: -s };
}

// Hügelförmige Ladung (Mulde, Kübel)
function moundGeometry(w, l) {
  const g = new THREE.BoxGeometry(w, 1, l, 4, 1, 5);
  const pos = g.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    if (pos.getY(i) > 0) {
      const x = pos.getX(i) / (w / 2), z = pos.getZ(i) / (l / 2);
      pos.setY(i, 0.5 + 0.3 * (1 - x * x) * (1 - z * z * 0.7));
    }
  }
  g.computeVertexNormals();
  g.translate(0, 0.5, 0);
  return g;
}

// ---------------- Kaltfräse (2 m Fräsbreite) ----------------
export class ColdMill extends Vehicle {
  constructor(world, x, z, yaw) {
    super(world, { name: 'Kaltfräse', short: 'Fräse', kind: 'tracked', x, z, yaw, hl: 2.3, hw: 1.0, colHL: 3.4, colHW: 1.3, maxSpeed: 1.4, mass: 30, height: 3.3, exhaust: new THREE.Vector3(-0.75, 3.35, -2.4), audio: { idle: 750, max: 1900, cyl: 6, vol: 1.1 } });
    this.drumOn = false;
    this.depthT = 0.08; // eingestellte Frästiefe
    this.depth = 0; // aktuelle Frästiefe
    this.beltYaw = 0;
    this.buffer = 0;
    this.bufMat = MAT.MILLINGS;
    this.spillAcc = 0;
    this.total = 0;
    this.drumA = 0;
    this.truck = null;
    this.truckT = 0;
    this.build();
  }

  build() {
    const pb = new PartBuilder();
    const W = MATS.white, D = MATS.dark, B = MATS.black, S = MATS.steel, O = MATS.orange;
    // vier Kettenlaufwerke mit Hubsäulen
    this.tracks = [];
    for (const [sx, sz] of [[1.0, 2.3], [-1.0, 2.3], [1.0, -2.3], [-1.0, -2.3]]) {
      const t = makeTrack(this.root, sx, 0.34, 1.6, 0.34, 0.34);
      t.mesh.position.z = sz;
      this.tracks.push(t);
      pb.box(D, 0.5, 0.35, 0.6, sx, 0.75, sz);
    }
    pb.build(this.root);
    // Maschinenkörper (senkt sich mit der Frästiefe über die Hubsäulen ab)
    const body = (this.body = new THREE.Group());
    this.root.add(body);
    for (const [sx, sz] of [[1.0, 2.3], [-1.0, 2.3], [1.0, -2.3], [-1.0, -2.3]]) pb.cyl(MATS.chrome, 0.1, 0.1, 0.9, 10, sx, 1.1, sz);
    pb.box(W, 2.5, 1.2, 6.4, 0, 1.85, 0);
    pb.box(D, 2.52, 0.14, 6.42, 0, 1.22, 0);
    pb.box(O, 2.54, 0.14, 6.44, 0, 2.3, 0);
    // Fräswalzengehäuse
    pb.box(D, 2.3, 0.85, 1.6, 0, 0.82, 0.2);
    pb.box(O, 0.06, 0.65, 1.5, 1.18, 0.85, 0.2);
    pb.box(O, 0.06, 0.65, 1.5, -1.18, 0.85, 0.2);
    // Motor hinten
    pb.box(W, 2.4, 0.8, 2.3, 0, 2.85, -2.0);
    pb.box(B, 2.1, 0.04, 1.9, 0, 3.27, -2.0);
    // Fahrstand mit Dach
    pb.box(D, 2.5, 0.08, 2.6, 0, 2.5, 0.85);
    pb.box(D, 1.0, 0.85, 0.45, 0.55, 2.95, 1.95);
    pb.box(D, 0.5, 0.5, 0.35, -0.7, 2.8, 1.95);
    pb.box(B, 0.55, 0.45, 0.55, 0.55, 2.78, 0.95);
    pb.box(B, 0.55, 0.6, 0.12, 0.55, 3.2, 0.7);
    for (const [x, z] of [[1.18, 2.1], [-1.18, 2.1], [1.18, -0.35], [-1.18, -0.35]]) pb.box(D, 0.07, 1.45, 0.07, x, 3.25, z);
    pb.box(W, 2.6, 0.1, 2.7, 0, 3.98, 0.85);
    pb.box(S, 0.04, 0.04, 2.4, 1.24, 3.3, 0.85);
    pb.box(S, 0.04, 0.04, 2.4, -1.24, 3.3, 0.85);
    // Aufnahmeband vorn
    pb.box(D, 1.0, 0.7, 1.0, 0, 1.25, 3.55);
    pb.build(body);
    this.beacon = makeBeacon(body, -0.95, 4.04, 0.2);
    this.cabEye = new THREE.Vector3(0.55, 3.55, 1.05);
    this.exhaustParent = body;
    this.exhaustL = new THREE.Vector3(-0.75, 3.35, -2.4);
    // Verladeband: schwenkbar
    const piv = (this.beltPivot = new THREE.Group());
    piv.position.set(0, 1.55, 3.95);
    body.add(piv);
    const arm = (this.beltArm = new THREE.Group());
    arm.rotation.x = -0.3;
    piv.add(arm);
    pb.box(D, 0.95, 0.12, 7.6, 0, 0, 3.8);
    pb.box(W, 0.06, 0.38, 7.6, 0.5, 0.12, 3.8);
    pb.box(W, 0.06, 0.38, 7.6, -0.5, 0.12, 3.8);
    for (let i = 0; i < 6; i++) pb.box(S, 1.02, 0.06, 0.06, 0, -0.12, 0.6 + i * 1.3);
    pb.box(W, 1.1, 0.55, 0.6, 0, 0.12, 7.55);
    pb.build(arm);
    // Fräsgut auf dem Band
    this.beltLoad = new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.1, 7.2), new THREE.MeshLambertMaterial({ color: 0x2b2927 }));
    this.beltLoad.position.set(0, 0.1, 3.8);
    this.beltLoad.visible = false;
    arm.add(this.beltLoad);
    this.ram = new HydCylinder(this.world.scene, 0.08, 0.05, 1.3, MATS.steel);
  }

  controls() {
    return {
      left: { up: 'Vor', down: 'Zurück', left: 'Links', right: 'Rechts' },
      right: { up: 'Walze heben', down: 'Walze senken', left: 'Band links', right: 'Band rechts' },
      buttons: [{ id: 'drum', label: this.drumOn ? 'Walze aus' : 'Walze an', hint: 'Fräswalze' }],
    };
  }
  onButton(id) {
    if (id !== 'drum') return false;
    this.drumOn = !this.drumOn;
    this.world.ui.toast(this.drumOn ? `Fräswalze läuft – Frästiefe ${(this.depthT * 100).toFixed(0)} cm. Langsam vorwärts fahren, Kipper vor die Fräse.` : 'Fräswalze aus, Walze hebt an.', 'info');
    return true;
  }

  update(dt, inp) {
    let thr = 0, st = 0, lift = 0, sw = 0;
    if (inp) { thr = inp.ly; st = inp.lx; lift = inp.ry; sw = inp.rx; }
    this.depthT = clamp(this.depthT - lift * 0.06 * dt, 0, 0.3);
    this.beltYaw = clamp(this.beltYaw - sw * 0.5 * dt, -0.75, 0.75);
    this.depth = approach(this.depth, this.drumOn ? this.depthT : 0, dt * 0.08);
    const milling = this.drumOn && this.depth > 0.004;
    // Vorschub beim Fräsen begrenzt (je tiefer, desto langsamer)
    this.maxSpeed = milling ? clamp(0.6 - this.depth * 1.6, 0.18, 0.6) : 1.4;
    this.drive(dt, thr, st * 0.7, 0);
    this.updateGround(dt);
    this.body.position.y = -this.depth;
    this.beltPivot.rotation.y = this.beltYaw;
    this.root.updateMatrixWorld(true);
    const T = this.world.terrain;
    const { fx, fz, lx, lz } = axes(this);
    if (milling) {
      // Bezugshöhe: ungefräste Fläche unter den vorderen Ketten
      const px = this.pos.x + fx * 2.3, pz = this.pos.z + fz * 2.3;
      const ref = Math.max(T.height(px + lx, pz + lz), T.height(px - lx, pz - lz));
      const cx = this.pos.x + fx * 0.2, cz = this.pos.z + fz * 0.2;
      const r = T.millSegment(cx + lx * 0.88, cz + lz * 0.88, cx - lx * 0.88, cz - lz * 0.88, ref - this.depth, clamp(Math.abs(this.speed) * dt + 0.14, 0.14, 0.4));
      if (r.vol > 0) {
        this.buffer += r.vol;
        this.bufMat = r.mat;
        this.total += r.vol;
        if (Math.random() < 0.25) this.world.effects.dust(cx + rnd() * 2, this.pos.y + 0.3, cz + rnd() * 2, 1, 0x8b8882, 1.1);
      }
    }
    // Verladeband: Fräsgut fliegt am Bandende in die Mulde
    this.beltLoad.visible = this.buffer > 0.02;
    if (this.buffer > 0) {
      const flow = Math.min(this.buffer, dt * 0.25 + this.buffer * dt * 1.2);
      this.buffer -= flow;
      this.spillAcc += flow;
      const end = _v.set(0, 0.3, 7.85).applyMatrix4(this.beltArm.matrixWorld);
      const dir = _v2.set(0, 0, 1).transformDirection(this.beltArm.matrixWorld);
      while (this.spillAcc > 0.02) {
        this.spillAcc -= 0.02;
        this.world.soil.spawn(end.x + rnd() * 0.35, end.y, end.z + rnd() * 0.35, dir.x * 2.2 + rnd() * 0.3, dir.y * 2.2 + 0.4, dir.z * 2.2 + rnd() * 0.3, 0.02, this.bufMat, 0.09);
      }
    }
    // Kipper vor der Fräse fährt mit (der Lkw-Fahrer folgt den Hupsignalen)
    this.truckT -= dt;
    if (this.truckT <= 0) {
      this.truckT = 0.1;
      this.followTruck(milling);
    }
    // Hydraulikzylinder unter dem Band
    const a = _v.set(0, 1.0, 3.6).applyMatrix4(this.body.matrixWorld).clone();
    const b = _v2.set(0, -0.15, 2.4).applyMatrix4(this.beltArm.matrixWorld);
    this.ram.update(a, b);
    for (const t of this.tracks) t.tex.offset.x += (this.speed * dt) / 0.22;
    this.hyd = milling ? 0.6 : Math.abs(lift) * 0.5;
    this.load = milling ? clamp(0.55 + this.depth * 2 + Math.abs(this.speed), 0, 1) : clamp(Math.abs(thr) * 0.4, 0, 1);
    this.updateCommon(dt, 0.2 + (this.drumOn ? 0.55 : 0) + Math.abs(thr) * 0.25);
  }
  // Wo fällt das Fräsgut hin? Kipper darunter suchen und nachrücken lassen
  followTruck(milling) {
    const end = _v.set(0, 0.3, 7.85).applyMatrix4(this.beltArm.matrixWorld);
    const dir = _v2.set(0, 0, 1).transformDirection(this.beltArm.matrixWorld);
    const hl = Math.hypot(dir.x, dir.z) || 1;
    const lx = end.x + (dir.x / hl) * 1.7, lz = end.z + (dir.z / hl) * 1.7;
    let best = null, bd = 7, bs = 0;
    for (const v of this.world.vehicles) {
      if (!v.bedDims) continue;
      const bx = v.pos.x - v.fwd.x * 1.0, bz = v.pos.z - v.fwd.z * 1.0;
      const d = Math.hypot(lx - bx, lz - bz);
      if (d < bd) { bd = d; best = v; bs = (lx - bx) * v.fwd.x + (lz - bz) * v.fwd.z; }
    }
    this.truck = best;
    const W = this.world;
    if (!milling) return;
    W.millToastT = (W.millToastT || 0) - 0.1;
    if (!best || bd > 3.2) {
      if (this.buffer > 0.05 && W.millToastT <= 0) {
        W.millToastT = 12;
        W.ui.toast('Kein Kipper unter dem Band – das Fräsgut fällt auf die Fahrbahn. Kipper vor die Fräse stellen.', 'warn');
      }
      return;
    }
    if (best.cargo >= best.cap) {
      if (W.millToastT <= 0) {
        W.millToastT = 12;
        W.ui.toast('Kipper voll! Walze aus, Kipper zum Recyclingplatz fahren und abkippen.', 'warn');
      }
      return;
    }
    const aligned = best.fwd.x * this.fwd.x + best.fwd.z * this.fwd.z > 0.85;
    if (aligned && !best.active && best.bedA < 0.05 && bs > 0.5) best.follow = { thr: 0.07, t: 0.25 };
  }
  soundState() {
    const s = super.soundState();
    s.track = Math.abs(this.speed);
    return s;
  }
  cameraTarget(out) {
    return out.set(this.pos.x + this.fwd.x * 2, this.pos.y + 2.4, this.pos.z + this.fwd.z * 2);
  }
  cabin(out, look) {
    this.body.updateWorldMatrix(true, false);
    out.copy(this.cabEye).applyMatrix4(this.body.matrixWorld);
    look.set(0, -0.35, 1).transformDirection(this.root.matrixWorld);
  }
  hud() {
    return [
      ['Frästiefe', `${(this.depthT * 100).toFixed(0)} cm`, this.drumOn ? (this.depth > 0.004 ? 'Walze fräst' : 'Walze senkt ab') : 'Walze aus'],
      ['Vorschub', `${(Math.abs(this.speed) * 60).toFixed(1)} m/min`, `${(Math.abs(this.speed) * 3.6).toFixed(1)} km/h`],
      ['Fräsgut', `${this.total.toFixed(1)} m³`, this.truck ? `Kipper ${this.truck.cargo.toFixed(1)} / ${this.truck.cap} m³` : `Band ${Math.round((-this.beltYaw * 180) / Math.PI)}°`],
    ];
  }
  serialize() {
    return { ...super.serialize(), dt: this.depthT, by: this.beltYaw, tot: this.total };
  }
  deserialize(d) {
    super.deserialize(d);
    this.depthT = d.dt ?? 0.08; this.beltYaw = d.by || 0; this.total = d.tot || 0;
    this.drumOn = false; this.depth = 0;
  }
}

// ---------------- Asphaltfertiger ----------------
export class Paver extends Vehicle {
  constructor(world, x, z, yaw) {
    super(world, { name: 'Asphaltfertiger', short: 'Fertiger', kind: 'tracked', x, z, yaw, hl: 1.5, hw: 1.05, colHL: 3.6, colHW: 1.35, colOff: -0.15, maxSpeed: 1.2, mass: 19, height: 3.3, exhaust: new THREE.Vector3(-0.8, 3.0, -0.2), audio: { idle: 800, max: 2100, cyl: 6, vol: 0.9 } });
    this.hopper = 0;
    this.hopperCap = 6.5;
    this.laying = false;
    this.thick = 0.08;
    this.width = 3.0;
    this.laid = 0;
    this.augerA = 0;
    this.emptyWarn = false;
    this.invM = new THREE.Matrix4();
    this.build();
    world.catchers.push(this);
  }

  build() {
    const pb = new PartBuilder();
    const Y = MATS.yellow, D = MATS.dark, B = MATS.black, S = MATS.steel, W = MATS.white;
    this.tracks = [makeTrack(this.root, 1.05, 0.32, 3.0, 0.32, 0.42), makeTrack(this.root, -1.05, 0.32, 3.0, 0.32, 0.42)];
    for (const t of this.tracks) t.mesh.position.z = 0.3;
    pb.box(D, 2.2, 0.6, 4.4, 0, 0.85, 0.2);
    // Kübel vorn
    pb.box(D, 2.5, 0.1, 1.95, 0, 0.55, 2.55);
    pb.box(Y, 0.08, 0.7, 1.95, 1.25, 0.95, 2.55, 0, 0, -0.25);
    pb.box(Y, 0.08, 0.7, 1.95, -1.25, 0.95, 2.55, 0, 0, 0.25);
    pb.box(Y, 2.5, 0.3, 0.08, 0, 0.7, 3.52);
    pb.box(Y, 2.5, 0.95, 0.12, 0, 1.05, 1.55);
    pb.cylX(B, 0.14, 0.4, 10, 0.7, 0.45, 3.65);
    pb.cylX(B, 0.14, 0.4, 10, -0.7, 0.45, 3.65);
    // Motor und Fahrstand
    pb.box(Y, 2.4, 0.9, 1.6, 0, 1.6, 0.6);
    pb.box(B, 2.0, 0.04, 1.2, 0, 2.06, 0.6);
    pb.box(D, 3.0, 0.08, 1.5, 0, 1.45, -1.15);
    pb.box(D, 0.5, 0.7, 0.45, 1.05, 1.85, -0.7);
    pb.box(D, 0.5, 0.7, 0.45, -1.05, 1.85, -0.7);
    pb.box(B, 0.5, 0.45, 0.5, 0.75, 1.72, -1.4);
    pb.box(B, 0.5, 0.55, 0.1, 0.75, 2.1, -1.65);
    pb.box(Y, 2.4, 0.5, 0.5, 0, 1.15, -1.8);
    for (const [x, z] of [[1.3, 0.2], [-1.3, 0.2], [1.3, -1.85], [-1.3, -1.85]]) pb.box(D, 0.07, 1.85, 0.07, x, 2.35, z);
    pb.box(W, 2.9, 0.1, 2.6, 0, 3.28, -0.8);
    pb.build(this.root);
    this.beacon = makeBeacon(this.root, 1.1, 3.34, -0.8);
    this.cabEye = new THREE.Vector3(0.75, 2.6, -1.35);
    // Verteilerschnecke und Bohle hinten
    this.auger = new THREE.Group();
    this.auger.position.set(0, 0.28, -2.3);
    this.root.add(this.auger);
    pb.cylX(S, 0.09, 4.4, 8, 0, 0, 0);
    for (let i = 0; i < 18; i++) pb.box(S, 0.04, 0.42, 0.08, -2.1 + i * 0.25, 0, 0, i * 0.7, 0, 0);
    pb.build(this.auger);
    const sc = (this.screed = new THREE.Group());
    sc.position.set(0, 0, -2.95);
    this.root.add(sc);
    pb.box(D, 2.5, 0.42, 0.75, 0, 0.21, 0);
    pb.box(Y, 2.5, 0.35, 0.45, 0, 0.58, 0.05);
    pb.build(sc);
    this.ext = [];
    for (const s of [1, -1]) {
      const g = new THREE.Group();
      sc.add(g);
      pb.box(D, 1.0, 0.4, 0.65, 0, 0.2, -0.55);
      pb.box(Y, 1.0, 0.3, 0.4, 0, 0.52, -0.55);
      pb.box(Y, 0.06, 0.55, 0.9, s * 0.5, 0.3, -0.45);
      pb.build(g);
      this.ext.push({ g, s });
    }
    // Mischgut im Kübel
    this.content = new THREE.Mesh(moundGeometry(2.3, 1.75), new THREE.MeshLambertMaterial({ color: 0x1c1b1a }));
    this.content.position.set(0, 0.6, 2.55);
    this.content.visible = false;
    this.root.add(this.content);
    this.applyWidth();
  }
  applyWidth() {
    for (const e of this.ext) e.g.position.x = e.s * (this.width / 2 - 0.5);
  }
  // Mischgut aus dem kippenden Lkw fällt in den Kübel
  tryCatch(o) {
    if (o.mat !== MAT.HOTMIX) return false;
    _v.set(o.x, o.y, o.z).applyMatrix4(this.invM);
    if (Math.abs(_v.x) > 1.35 || _v.z < 1.4 || _v.z > 4.6 || _v.y > 2.6 || _v.y < 0.1) return false;
    if (this.hopper >= this.hopperCap * 1.03) return false;
    this.hopper += o.vol;
    if (this.hopper >= this.hopperCap && !this.fullToast) {
      this.fullToast = true;
      this.world.ui.toast('Kübel voll – der Rest bleibt in der Mulde, bis der Fertiger Platz hat. Jetzt zum Fertiger wechseln und einbauen.', 'ok');
    }
    return true;
  }
  blocksDump(p) {
    if (this.hopper < this.hopperCap) return false;
    _v.copy(p).applyMatrix4(this.invM);
    return Math.abs(_v.x) < 1.6 && _v.z > 1.2 && _v.z < 5.2 && _v.y < 3.5;
  }
  controls() {
    return {
      left: { up: 'Vor', down: 'Zurück', left: 'Links', right: 'Rechts' },
      right: { up: 'Schicht dicker', down: 'Schicht dünner', left: 'Bohle schmaler', right: 'Bohle breiter' },
      buttons: [{ id: 'lay', label: this.laying ? 'Einbau stopp' : 'Einbau an', hint: 'Bohle' }],
    };
  }
  onButton(id) {
    if (id !== 'lay') return false;
    this.laying = !this.laying;
    if (this.laying && this.hopper < 0.05) this.world.ui.toast('Einbau an – aber der Kübel ist leer. Kipper an der Mischanlage beladen und rückwärts an den Kübel.', 'warn');
    else this.world.ui.toast(this.laying ? `Einbau an: ${(this.thick * 100).toFixed(0)} cm Schicht, ${this.width.toFixed(1)} m breit. Langsam vorwärts fahren.` : 'Einbau gestoppt.', 'info');
    return true;
  }
  update(dt, inp) {
    let thr = 0, st = 0, th = 0, wd = 0;
    if (inp) { thr = inp.ly; st = inp.lx; th = inp.ry; wd = inp.rx; }
    this.thick = clamp(this.thick + th * 0.03 * dt, 0.03, 0.14);
    this.width = clamp(this.width + wd * 0.6 * dt, 2.5, 4.5);
    this.applyWidth();
    this.maxSpeed = this.laying ? 0.6 : 1.2;
    this.drive(dt, thr, st * 0.6, 0);
    this.updateGround(dt);
    this.root.updateMatrixWorld(true);
    this.invM.copy(this.root.matrixWorld).invert();
    // Kipper vor dem Kübel rollt beim Einbau mit (in echt schiebt der Fertiger ihn über die Schubrollen)
    if (thr > 0.05) {
      for (const v of this.world.vehicles) {
        if (!v.bedDims || v.active) continue;
        const dx = v.pos.x - this.pos.x, dz = v.pos.z - this.pos.z;
        const ahead = dx * this.fwd.x + dz * this.fwd.z;
        const side = Math.abs(dx * this.fwd.z - dz * this.fwd.x);
        const aligned = v.fwd.x * this.fwd.x + v.fwd.z * this.fwd.z > 0.85;
        const gap = ahead - 3.45 - 4.2; // Kübel-Vorderkante bis Lkw-Heck
        if (aligned && side < 1.2 && gap > -0.5 && gap < 0.7) v.follow = { thr: 0.07, t: 0.25 };
      }
    }
    const working = this.laying && this.hopper > 0.01 && this.speed > 0.02;
    if (working) {
      const T = this.world.terrain;
      const { fx, fz, lx, lz } = axes(this);
      const cx = this.pos.x - fx * 3.3, cz = this.pos.z - fz * 3.3;
      const hw = this.width / 2;
      const r = T.layHotMix(cx + lx * hw, cz + lz * hw, cx - lx * hw, cz - lz * hw, this.pos.y + this.thick * 1.2, clamp(this.speed * dt + 0.16, 0.16, 0.4), this.hopper);
      this.hopper = Math.max(0, this.hopper - r.vol);
      this.laid += r.area;
      this.augerA += dt * 7;
      if (Math.random() < dt * 6) this.world.effects.dust(cx + lx * rnd() * this.width, this.pos.y + 0.4, cz + lz * rnd() * this.width, 1, 0xe2e0da, 0.9);
      this.emptyWarn = false;
    } else if (this.laying && this.hopper <= 0.01 && !this.emptyWarn && Math.abs(this.speed) > 0.02) {
      this.emptyWarn = true;
      this.world.ui.toast('Kübel leer – Nachschub vom Kipper holen.', 'warn');
    }
    if (this.hopper < this.hopperCap * 0.9) this.fullToast = false;
    this.auger.rotation.x = this.augerA;
    const f = this.hopper / this.hopperCap;
    this.content.visible = f > 0.01;
    if (this.content.visible) this.content.scale.y = Math.max(0.05, f * 0.85);
    for (const t of this.tracks) t.tex.offset.x += (this.speed * dt) / 0.22;
    this.hyd = working ? 0.5 : Math.abs(wd) * 0.5 + Math.abs(th) * 0.3;
    this.load = clamp((working ? 0.5 : 0) + Math.abs(thr) * 0.4, 0, 1);
    this.updateCommon(dt, 0.2 + (this.laying ? 0.35 : 0) + Math.abs(thr) * 0.3);
  }
  payloadMass() {
    return this.hopper * 2.0;
  }
  soundState() {
    const s = super.soundState();
    s.track = Math.abs(this.speed);
    return s;
  }
  cameraTarget(out) {
    return out.set(this.pos.x - this.fwd.x * 1.0, this.pos.y + 1.8, this.pos.z - this.fwd.z * 1.0);
  }
  cabin(out, look) {
    out.copy(this.cabEye).applyMatrix4(this.root.matrixWorld);
    look.set(0, -0.3, 1).transformDirection(this.root.matrixWorld);
  }
  hud() {
    return [
      ['Kübel', `${this.hopper.toFixed(1)} / ${this.hopperCap} m³`, this.hopper > 0.05 ? `${(this.hopper * 2.0).toFixed(1)} t Heißasphalt` : 'leer'],
      ['Bohle', `${this.width.toFixed(2)} m · ${(this.thick * 100).toFixed(0)} cm`, this.laying ? 'Einbau läuft' : 'Einbau aus'],
      ['Eingebaut', `${this.laid.toFixed(0)} m²`, `${(Math.abs(this.speed) * 60).toFixed(1)} m/min`],
    ];
  }
  serialize() {
    return { ...super.serialize(), hp: this.hopper, th: this.thick, w: this.width, ld: this.laid };
  }
  deserialize(d) {
    super.deserialize(d);
    this.hopper = d.hp || 0; this.thick = d.th || 0.08; this.width = d.w || 3; this.laid = d.ld || 0;
    this.laying = false;
    this.applyWidth();
  }
}

// ---------------- Tandemwalze (10 t, Knicklenkung) ----------------
export class Roller extends Vehicle {
  constructor(world, x, z, yaw) {
    super(world, { name: 'Tandemwalze', short: 'Walze', kind: 'articulated', x, z, yaw, hl: 1.55, hw: 0.8, colHL: 2.45, colHW: 1.0, maxSpeed: 3.0, revSpeed: 3.0, mass: 10, height: 3.0, exhaust: new THREE.Vector3(-0.55, 2.5, -1.9), audio: { idle: 850, max: 2300, cyl: 4, vol: 0.8 } });
    this.wheelbase = 3.1;
    this.accel = 1.2;
    this.vib = false;
    this.compT = 0;
    this.vibPh = 0;
    this.drumSpin = 0;
    this.build();
  }
  build() {
    const pb = new PartBuilder();
    const Y = MATS.yellow, D = MATS.dark, B = MATS.black, S = MATS.steel, W = MATS.white;
    const drum = (z) => {
      const g = new THREE.Group();
      g.position.set(0, 0.6, z);
      const m = new THREE.Mesh(new THREE.CylinderGeometry(0.6, 0.6, 1.7, 26), S);
      m.rotation.z = Math.PI / 2;
      m.castShadow = true;
      const ring = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.25, 1.74, 12), D);
      ring.rotation.z = Math.PI / 2;
      g.add(m, ring);
      return g;
    };
    // Vorderwagen
    const front = (this.front = new THREE.Group());
    front.position.z = 0.2;
    this.root.add(front);
    this.drumF = drum(1.35);
    front.add(this.drumF);
    pb.box(Y, 1.95, 0.45, 1.5, 0, 1.3, 1.35);
    pb.box(Y, 0.1, 0.7, 1.3, 0.95, 0.85, 1.35);
    pb.box(Y, 0.1, 0.7, 1.3, -0.95, 0.85, 1.35);
    pb.box(W, 1.6, 0.35, 0.9, 0, 1.7, 1.35); // Wassertank
    pb.box(B, 1.7, 0.06, 0.08, 0, 0.45, 2.0);
    pb.build(front);
    // Hinterwagen mit Motor und Fahrstand
    this.drumR = drum(-1.55);
    this.root.add(this.drumR);
    pb.box(Y, 1.95, 0.45, 1.5, 0, 1.3, -1.55);
    pb.box(Y, 0.1, 0.7, 1.3, 0.95, 0.85, -1.55);
    pb.box(Y, 0.1, 0.7, 1.3, -0.95, 0.85, -1.55);
    pb.box(Y, 1.8, 0.75, 1.7, 0, 1.85, -1.55);
    pb.box(B, 1.5, 0.04, 1.3, 0, 2.23, -1.55);
    pb.box(D, 1.7, 0.1, 1.2, 0, 1.55, 0.0);
    pb.box(B, 0.55, 0.5, 0.5, 0, 1.85, -0.25);
    pb.box(B, 0.55, 0.55, 0.1, 0, 2.2, -0.5);
    pb.box(D, 0.35, 0.6, 0.3, 0, 1.9, 0.45);
    pb.cyl(B, 0.2, 0.2, 0.04, 14, 0, 2.25, 0.4, 0.6, 0, 0);
    for (const [x, z] of [[0.85, 0.55], [-0.85, 0.55], [0.85, -0.75], [-0.85, -0.75]]) pb.box(D, 0.07, 1.4, 0.07, x, 2.25, z);
    pb.box(W, 1.95, 0.08, 1.6, 0, 2.98, -0.1);
    pb.build(this.root);
    this.beacon = makeBeacon(this.root, 0.7, 3.03, -0.6);
    this.cabEye = new THREE.Vector3(0, 2.45, -0.15);
  }
  controls() {
    return {
      left: { up: 'Vor', down: 'Zurück', left: 'Links', right: 'Rechts' },
      right: { up: '', down: '', left: '', right: '' },
      buttons: [{ id: 'vib', label: this.vib ? 'Vibration aus' : 'Vibration an', hint: 'Verdichten' }],
    };
  }
  onButton(id) {
    if (id !== 'vib') return false;
    this.vib = !this.vib;
    this.world.ui.toast(this.vib ? 'Vibration an: über das frische Mischgut fahren, bis es fest ist.' : 'Vibration aus (statisch walzen).', 'info');
    return true;
  }
  update(dt, inp) {
    let thr = 0, st = 0;
    if (inp) { thr = inp.ly; st = inp.lx; }
    this.drive(dt, thr, st, 0);
    this.updateGround(dt);
    const moving = Math.abs(this.speed) > 0.08;
    if (this.vib) {
      this.vibPh += dt * 55;
      this.root.position.y += Math.sin(this.vibPh) * 0.006;
    }
    this.front.rotation.y = this.steer * 0.5;
    this.drumSpin += (this.speed * dt) / 0.6;
    this.drumF.rotation.x = this.drumSpin;
    this.drumR.rotation.x = this.drumSpin;
    // Verdichten unter beiden Bandagen
    this.compT += dt;
    if (this.compT > 0.05) {
      const cdt = this.compT;
      this.compT = 0;
      const T = this.world.terrain;
      const { fx, fz, lx, lz } = axes(this);
      for (const z of [1.55, -1.55]) {
        for (let i = 0; i < 5; i++) {
          const b = -0.7 + i * 0.35;
          T.compact(this.pos.x + fx * z + lx * b, this.pos.z + fz * z + lz * b, 0.3, 2.5, cdt, this.vib ? (moving ? 1 : 0.5) : 0);
        }
      }
    }
    this.hyd = this.vib ? 0.5 : 0.05;
    this.load = clamp(Math.abs(thr) * 0.5 + (this.vib ? 0.35 : 0), 0, 1);
    this.updateCommon(dt, 0.15 + Math.abs(thr) * 0.5 + (this.vib ? 0.3 : 0));
  }
  soundState() {
    const s = super.soundState();
    s.reverse = this.speed < -0.1;
    return s;
  }
  cameraTarget(out) {
    return out.set(this.pos.x, this.pos.y + 1.6, this.pos.z);
  }
  cabin(out, look) {
    out.copy(this.cabEye).applyMatrix4(this.root.matrixWorld);
    look.set(0, -0.3, 1).transformDirection(this.root.matrixWorld);
  }
  hud() {
    return [
      ['Tempo', `${(Math.abs(this.speed) * 3.6).toFixed(1)} km/h`, this.speed < -0.05 ? 'rückwärts' : 'vorwärts'],
      ['Vibration', this.vib ? 'an' : 'aus', this.vib ? 'verdichtet Mischgut' : 'statisch'],
      ['Neue Decke', `${this.world.terrain.pavedArea.toFixed(0)} m²`, 'fertig verdichtet'],
    ];
  }
  serialize() {
    return { ...super.serialize(), vb: this.vib };
  }
  deserialize(d) {
    super.deserialize(d);
    this.vib = false;
  }
}

// ---------------- Bagger mit Hydraulikhammer ----------------
class HammerTool {
  constructor(v, group) {
    this.v = v;
    this.world = v.world;
    this.group = group;
    this.tipL = new THREE.Vector3(0, 0, 2.28);
    this.tip = new THREE.Vector3();
    this.prevTip = null;
    this.vel = new THREE.Vector3();
    this.resist = 0;
    this.blocked = false;
    this.load = 0;
    this.cap = 0;
    this.mat = MAT.SOIL;
    this.spillT = 0;
    this.lastDepth = 0;
    this.contact = false;
    this.onPave = false;
  }
  computePoints(dt) {
    this.group.updateWorldMatrix(true, false);
    this.tip.copy(this.tipL).applyMatrix4(this.group.matrixWorld);
    if (this.prevTip && dt > 0) this.vel.subVectors(this.tip, this.prevTip).divideScalar(dt);
    else this.vel.set(0, 0, 0);
    if (!this.prevTip) this.prevTip = new THREE.Vector3();
    this.prevTip.copy(this.tip);
  }
  update() {
    const T = this.world.terrain;
    const depth = T.height(this.tip.x, this.tip.z) - this.tip.y;
    this.contact = depth > -0.04;
    this.onPave = T.paveAt(this.tip.x, this.tip.z) > 0.005;
    this.resist = this.contact ? 0.5 : 0;
  }
  // Meißel dringt nicht in die Decke ein, in losen Boden nur wenig
  wouldBlock() {
    const T = this.world.terrain;
    const depth = T.height(this.tip.x, this.tip.z) - this.tip.y;
    if (depth <= this.lastDepth + 0.004) return false;
    return depth > (this.onPave ? 0.03 : 0.35);
  }
  commitDepth() {
    this.lastDepth = this.world.terrain.height(this.tip.x, this.tip.z) - this.tip.y;
  }
}

export class HammerExcavator extends Excavator {
  constructor(world, x, z, yaw) {
    super(world, x, z, yaw);
    this.name = 'Bagger mit Hydraulikhammer';
    this.short = 'Hammer';
    this.hammerOn = false;
    this.blowT = 0;
    this.broken = 0;
    // Löffel durch Hammer ersetzen
    const g = this.bucketG;
    g.clear();
    const hg = (this.hammerG = new THREE.Group());
    g.add(hg);
    const pb = new PartBuilder();
    pb.box(MATS.dark, 0.55, 0.6, 0.6, 0, 0.12, 0.05);
    pb.box(MATS.black, 0.46, 0.46, 1.45, 0, 0, 0.95);
    pb.box(MATS.yellow, 0.48, 0.12, 1.1, 0, 0.26, 0.95);
    pb.cyl(MATS.steel, 0.08, 0.065, 0.6, 10, 0, 0, 1.95, Math.PI / 2, 0, 0);
    pb.build(hg);
    this.bucket = new HammerTool(this, g);
    this.buck = 0.6;
    this.applyJoints();
  }
  controls() {
    const c = super.controls();
    c.right.left = 'Hammer ein';
    c.right.right = 'Hammer aus';
    c.buttons = [{ id: 'hammer', label: this.hammerOn ? 'Hammer aus' : 'Hammer an', hint: 'Meißel' }, ...c.buttons];
    return c;
  }
  onButton(id) {
    if (id === 'hammer') {
      this.hammerOn = !this.hammerOn;
      this.world.ui.toast(this.hammerOn ? 'Hammer an: Meißel auf die Decke setzen (Ausleger senken) – die Decke reißt und bricht in Schollen.' : 'Hammer aus.', 'info');
      return true;
    }
    return super.onButton(id);
  }
  update(dt, inp) {
    super.update(dt, inp);
    const H = this.bucket;
    if (!this.hammerOn) {
      this.hammerG.position.set(0, 0, 0);
      return;
    }
    this.hyd = Math.max(this.hyd, 0.7);
    this.load = Math.max(this.load, H.contact ? 0.7 : 0.4);
    this.hammerG.position.set(rnd() * 0.02, rnd() * 0.02, H.contact ? Math.random() * 0.05 : rnd() * 0.02);
    this.blowT -= dt;
    if (this.blowT > 0) return;
    this.blowT = 0.11; // ca. 9 Schläge pro Sekunde
    const T = this.world.terrain;
    const A = this.world.audio;
    if (!H.contact) {
      A.shot('clank', 0.25, 0.05);
      return;
    }
    const g = T.height(H.tip.x, H.tip.z);
    const b = T.breakPave(H.tip.x, H.tip.z, 0.45, 0.3);
    if (b > 0) {
      this.broken += b;
      A.shot('thud', 0.8, 0.15);
      for (let i = 0; i < 3; i++) this.world.soil.spawn(H.tip.x + rnd() * 0.4, g + 0.1, H.tip.z + rnd() * 0.4, rnd() * 2, 1.5 + Math.random(), rnd() * 2, 0, MAT.ASPHALT, 0.1);
    } else if (T.paveAt(H.tip.x, H.tip.z) <= 0.005) {
      // Boden / Tragschicht lockern
      const r = T.cutSegment(H.tip.x - 0.12, H.tip.z, H.tip.x + 0.12, H.tip.z, H.tip.y - 0.06, 0.22, 0.012);
      if (r.vol > 0) T.deposit(H.tip.x + rnd() * 0.6, H.tip.z + rnd() * 0.6, r.vol, r.mat, 0.35);
    }
    A.shot('clank', 0.8, 0.05);
    if (Math.random() < 0.5) this.world.effects.dust(H.tip.x, g + 0.1, H.tip.z, 1, 0x9e9d98, 0.8);
  }
  hud() {
    const b = this.bucket;
    const depth = b.tip.y - this.pos.y;
    return [
      ['Hammer', this.hammerOn ? (b.contact ? 'schlägt' : 'Leerschlag') : 'aus', this.hammerOn ? (b.onPave ? 'Decke reißt' : 'Meißel aufsetzen') : 'Taste: Hammer an'],
      ['Meißelspitze', `${depth >= 0 ? '+' : ''}${depth.toFixed(2)} m`, 'zur Standfläche'],
      ['Modus', this.mode === 'work' ? 'Arbeiten' : 'Fahren', `${(Math.abs(this.speed) * 3.6).toFixed(1)} km/h`],
    ];
  }
}
