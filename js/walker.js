// Zu Fuß: Bauarbeiter mit Warnweste und Helm. Aussteigen, herumlaufen, wieder einsteigen.
import { clamp, damp, approach, col } from './util.js';

const std = (hex, rough = 0.8) => new THREE.MeshStandardMaterial({ color: col(hex), roughness: rough, metalness: 0 });
const _v = new THREE.Vector3();

export const ENTER_D = 2.6; // Einsteigen bis zu diesem Abstand

export class Walker {
  constructor(world) {
    this.world = world;
    this.isWalker = true;
    this.name = 'Bauarbeiter';
    this.short = 'Zu Fuß';
    this.pos = new THREE.Vector3();
    this.yaw = 0;
    this.speed = 0;
    this.vy = 0;
    this.phase = 0;
    this.r = 0.3; // Körperradius für Kollisionen
    this.active = false;
    this.near = null; // nächste Maschine { name, short, d }
    this.onEnter = null;
    this.splashT = 0;
    this.build();
  }

  build() {
    const M = {
      vest: std(0xff7a12, 0.7),
      stripe: new THREE.MeshStandardMaterial({ color: col(0xd8dcd8), roughness: 0.35, metalness: 0.4 }),
      shirt: std(0x2f3b4a),
      pants: std(0x2b3036),
      boots: std(0x3a2a1c, 0.9),
      skin: std(0xd9a27e, 0.7),
      helmet: std(0xf2c40f, 0.45),
    };
    const box = (w, h, d, m, x, y, z, parent) => {
      const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m);
      b.position.set(x, y, z);
      b.castShadow = true;
      parent.add(b);
      return b;
    };
    const root = (this.root = new THREE.Group());
    const body = (this.body = new THREE.Group());
    root.add(body);
    // Beine (Drehpunkt in der Hüfte)
    this.legs = [];
    for (const sx of [1, -1]) {
      const g = new THREE.Group();
      g.position.set(sx * 0.1, 0.9, 0);
      body.add(g);
      box(0.15, 0.82, 0.17, M.pants, 0, -0.41, 0, g);
      box(0.16, 0.12, 0.28, M.boots, 0, -0.84, 0.04, g);
      this.legs.push(g);
    }
    // Rumpf mit Warnweste und Reflexstreifen
    box(0.4, 0.2, 0.22, M.pants, 0, 0.98, 0, body);
    box(0.44, 0.56, 0.25, M.vest, 0, 1.3, 0, body);
    box(0.452, 0.05, 0.262, M.stripe, 0, 1.16, 0, body);
    box(0.452, 0.05, 0.262, M.stripe, 0, 1.33, 0, body);
    box(0.2, 0.06, 0.2, M.skin, 0, 1.6, 0, body); // Hals
    // Arme (Drehpunkt an der Schulter)
    this.arms = [];
    for (const sx of [1, -1]) {
      const g = new THREE.Group();
      g.position.set(sx * 0.29, 1.52, 0);
      body.add(g);
      box(0.12, 0.34, 0.13, M.vest, 0, -0.15, 0, g);
      box(0.11, 0.3, 0.12, M.shirt, 0, -0.45, 0, g);
      box(0.09, 0.1, 0.1, M.skin, 0, -0.64, 0, g);
      this.arms.push(g);
    }
    // Kopf mit Helm
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.12, 12, 10), M.skin);
    head.position.set(0, 1.74, 0);
    head.scale.set(1, 1.12, 1.05);
    head.castShadow = true;
    body.add(head);
    const hat = new THREE.Mesh(new THREE.SphereGeometry(0.145, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), M.helmet);
    hat.position.set(0, 1.8, 0);
    hat.castShadow = true;
    body.add(hat);
    const brim = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.02, 16), M.helmet);
    brim.position.set(0, 1.8, 0.025);
    brim.scale.set(1, 1, 1.12);
    body.add(brim);
    root.visible = false;
    this.world.scene.add(root);
  }

  place(x, z, yaw, refY = 1e9) {
    this.pos.set(x, this.world.groundHeight(x, z, refY + 0.6), z);
    this.yaw = yaw;
    this.speed = 0;
    this.vy = 0;
    this.sync();
  }

  ground(x, z) {
    return this.world.groundHeight(x, z, this.pos.y + 0.45);
  }

  waterDepth(x, z, gy) {
    const n = this.world.nature;
    if (!n) return 0;
    const lv = n.water.levelAt(x, z);
    return lv === null ? 0 : Math.max(0, lv - gy);
  }

  // Kann man hier stehen? (Aussteigen)
  canStand(x, z, refY = 1e9) {
    const T = this.world.terrain;
    if (!T.inside(x, z, 1.2)) return false;
    const gy = this.world.groundHeight(x, z, refY + 0.6);
    if (gy > refY + 1.5) return false;
    if (this.waterDepth(x, z, gy) > 0.7) return false;
    return !this.world.walkerBlocked(x, z, this.r, gy);
  }

  update(dt, inp) {
    const W = this.world;
    // Ego-Steuerung: linker Stick vor/zurück und seitwärts gehen, Blickrichtung kommt von der Kamera (rechter Stick / Wischen)
    let fwd = 0, side = 0;
    if (inp) { fwd = inp.ly; side = inp.lx; }
    const a = Math.min(1, Math.hypot(fwd, side));
    // leicht antippen = gehen, ganz nach vorn = rennen (rückwärts und seitwärts nur gehen)
    const walkV = 1.7 * clamp(a / 0.35, 0, 1);
    const runK = fwd > 0.6 ? clamp((fwd - 0.72) / 0.25, 0, 1) : 0;
    const vmax = walkV + (5.2 - walkV) * runK;
    const gy0 = this.ground(this.pos.x, this.pos.z);
    const depth = this.waterDepth(this.pos.x, this.pos.z, gy0);
    const wade = 1 - clamp(depth / 0.9, 0, 0.7);
    const air = this.pos.y > gy0 + 0.05 || this.vy > 0;
    // gewünschte Bewegung in Weltkoordinaten (in der Luft nur wenig Steuerung)
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw);
    const len = Math.hypot(fwd, side) || 1;
    const tx = (s * fwd - c * side) / len * vmax * wade, tz = (c * fwd + s * side) / len * vmax * wade;
    const acc = (air ? 2.5 : a > 0.05 ? 12 : 16) * dt;
    this.vx = approach(this.vx || 0, tx, acc);
    this.vz = approach(this.vz || 0, tz, acc);
    this.speed = this.vx * s + this.vz * c;
    this.moveSp = Math.hypot(this.vx, this.vz);
    // Bewegung mit Kollision (an Hindernissen entlanggleiten)
    const dx = this.vx * dt, dz = this.vz * dt;
    if (this.moveSp > 1e-3) {
      const tryMove = (nx, nz) => {
        if (W.walkerBlocked(nx, nz, this.r, this.pos.y)) return false;
        const gy = this.ground(nx, nz);
        const rise = gy - gy0;
        const d = Math.hypot(nx - this.pos.x, nz - this.pos.z) || 1e-6;
        // Mauern höher als eine Stufe und sehr steile Erdwände halten auf
        if (rise > 0.45 || (rise > 0.02 && rise / d > 1.1)) return false;
        if (this.waterDepth(nx, nz, gy) > 1.25) return false;
        this.pos.x = nx; this.pos.z = nz;
        return true;
      };
      if (!tryMove(this.pos.x + dx, this.pos.z + dz)) {
        if (tryMove(this.pos.x + dx, this.pos.z)) this.vz *= 0.5;
        else if (tryMove(this.pos.x, this.pos.z + dz)) this.vx *= 0.5;
        else { this.vx *= 0.3; this.vz *= 0.3; }
      }
    }
    // Springen (nur vom Boden, nicht im tiefen Wasser)
    this.jumpCool = Math.max(0, (this.jumpCool || 0) - dt);
    if (this.wantJump) {
      this.wantJump = false;
      if (!air && this.jumpCool <= 0 && depth < 0.5) { this.vy = 4.6; this.pos.y += 0.02; this.jumpCool = 0.35; }
    }
    // Schwerkraft: Stufen hinunter fallen, kleine Unebenheiten nachgehen
    const gy = this.ground(this.pos.x, this.pos.z);
    if (this.pos.y > gy + 0.25 || this.vy > 0) {
      this.vy -= 9.81 * dt;
      this.pos.y += this.vy * dt;
      if (this.pos.y <= gy) { this.pos.y = gy; this.vy = 0; }
    } else {
      this.pos.y = damp(this.pos.y, gy, 25, dt);
      this.vy = 0;
    }
    // Spritzwasser beim Waten
    this.splashT -= dt;
    const dep = this.waterDepth(this.pos.x, this.pos.z, gy);
    if (dep > 0.05 && this.moveSp > 0.4 && this.splashT <= 0) {
      this.splashT = 0.28;
      W.effects.dust(this.pos.x + s * 0.3, this.pos.y + dep + 0.05, this.pos.z + c * 0.3, 1, 0xdfe8ec, 0.35);
    }
    // Laufanimation
    const sp = this.moveSp;
    this.phase += sp * dt * 3.2 * (this.speed < -0.05 ? -1 : 1);
    this.amp = damp(this.amp || 0, clamp(sp / 3.5, 0, 1), 8, dt);
    this.sync();
  }

  sync() {
    const sw = Math.sin(this.phase) * (0.25 + 0.5 * this.amp) * Math.min(1, this.amp * 4);
    this.legs[0].rotation.x = sw;
    this.legs[1].rotation.x = -sw;
    this.arms[0].rotation.x = -sw * 0.8;
    this.arms[1].rotation.x = sw * 0.8;
    this.body.position.y = Math.abs(Math.cos(this.phase)) * 0.05 * this.amp;
    this.body.rotation.x = 0.12 * this.amp * Math.sign(this.speed);
    this.root.position.copy(this.pos);
    this.root.rotation.y = this.yaw;
  }

  footprint() {
    return { x: this.pos.x, z: this.pos.z, hw: this.r, hl: this.r };
  }

  controls() {
    const b = [{ id: 'jump', label: 'Springen', hint: 'Leertaste' }];
    if (this.near && this.near.d < ENTER_D) b.push({ id: 'enter', label: 'Einsteigen', hint: this.near.short });
    return {
      left: { up: 'Vor', down: 'Zurück', left: 'Seitwärts', right: 'Seitwärts' },
      right: { up: 'Hochschauen', down: 'Runterschauen', left: 'Umdrehen', right: 'Umdrehen' },
      buttons: b,
    };
  }

  onButton(id) {
    if (id === 'enter' && this.onEnter) { this.onEnter(); return true; }
    if (id === 'jump') { this.wantJump = true; return true; }
    return false;
  }

  hud() {
    const sp = this.moveSp || 0;
    const rows = [['Zu Fuß', `${(sp * 3.6).toFixed(1)} km/h`, sp > 2.6 ? 'rennen' : sp > 0.2 ? 'gehen' : 'steht']];
    if (this.near) rows.push(['Nächste Maschine', this.near.short, this.near.d < ENTER_D ? 'einsteigen möglich' : `${this.near.d.toFixed(0)} m entfernt`]);
    return rows;
  }

  cameraTarget(out) {
    return out.copy(this.pos).add(_v.set(0, 1.35, 0));
  }

  cameraYaw() {
    return this.yaw;
  }

  // Ego-Sicht: Augenhöhe, Blick in Gehrichtung
  cabin(out, look) {
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw);
    // leichtes Kopfwippen beim Gehen
    const bob = Math.abs(Math.sin(this.phase)) * 0.045 * (this.amp || 0), sway = Math.sin(this.phase) * 0.03 * (this.amp || 0);
    out.set(this.pos.x + s * 0.12 + c * sway, this.pos.y + 1.66 + bob, this.pos.z + c * 0.12 - s * sway);
    look.set(s, 0, c);
  }

  soundState() {
    return { on: false, rpm: 0, load: 0, hyd: 0, reverse: false, track: 0 };
  }
}
