// Zu Fuß: Bauarbeiter mit Warnweste und Helm. Aussteigen, herumlaufen, wieder einsteigen.
import { clamp, damp, approach, col } from './util.js';

const std = (hex, rough = 0.8) => new THREE.MeshStandardMaterial({ color: col(hex), roughness: rough, metalness: 0 });
const _v = new THREE.Vector3();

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
    let fwd = 0, turn = 0;
    if (inp) { fwd = inp.ly; turn = inp.lx; }
    // Leicht antippen = gehen, ganz nach vorn = rennen
    const a = Math.abs(fwd);
    const walkV = 1.6 * clamp(a / 0.3, 0, 1);
    const vmax = fwd >= 0 ? walkV + (4.8 - walkV) * clamp((a - 0.7) / 0.3, 0, 1) : 1.2 * clamp(a / 0.3, 0, 1);
    const gy0 = this.ground(this.pos.x, this.pos.z);
    const depth = this.waterDepth(this.pos.x, this.pos.z, gy0);
    const wade = 1 - clamp(depth / 0.9, 0, 0.7);
    this.speed = approach(this.speed, Math.sign(fwd) * vmax * wade, 9 * dt);
    this.yaw -= turn * (2.6 - Math.min(1.2, Math.abs(this.speed) * 0.25)) * dt;
    // Bewegung mit Kollision (an Hindernissen entlanggleiten)
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw);
    const dx = s * this.speed * dt, dz = c * this.speed * dt;
    if (Math.abs(this.speed) > 1e-3) {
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
      if (!tryMove(this.pos.x + dx, this.pos.z + dz) && !tryMove(this.pos.x + dx, this.pos.z) && !tryMove(this.pos.x, this.pos.z + dz)) {
        this.speed *= 0.3;
      }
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
    if (dep > 0.05 && Math.abs(this.speed) > 0.4 && this.splashT <= 0) {
      this.splashT = 0.28;
      W.effects.dust(this.pos.x + s * 0.3, this.pos.y + dep + 0.05, this.pos.z + c * 0.3, 1, 0xdfe8ec, 0.35);
    }
    // Laufanimation
    const sp = Math.abs(this.speed);
    this.phase += sp * dt * 3.2 * Math.sign(this.speed || 1);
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
    return {
      left: { up: 'Vor', down: 'Zurück', left: 'Links', right: 'Rechts' },
      right: { up: 'Hoch', down: 'Runter', left: 'Umschauen', right: 'Umschauen' },
      buttons: this.near && this.near.d < 1.8 ? [{ id: 'enter', label: 'Einsteigen', hint: this.near.short }] : [],
    };
  }

  onButton(id) {
    if (id === 'enter' && this.onEnter) { this.onEnter(); return true; }
    return false;
  }

  hud() {
    const sp = Math.abs(this.speed);
    const rows = [['Zu Fuß', `${(sp * 3.6).toFixed(1)} km/h`, sp > 2.6 ? 'rennen' : sp > 0.2 ? 'gehen' : 'steht']];
    if (this.near) rows.push(['Nächste Maschine', this.near.short, this.near.d < 1.8 ? 'einsteigen möglich' : `${this.near.d.toFixed(0)} m entfernt`]);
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
    out.set(this.pos.x + s * 0.15, this.pos.y + 1.68 + this.body.position.y, this.pos.z + c * 0.15);
    look.set(s, 0, c);
  }

  soundState() {
    return { on: false, rpm: 0, load: 0, hyd: 0, reverse: false, track: 0 };
  }
}
