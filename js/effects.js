// Partikel: fallendes Material (trägt echtes Volumen), Staub und Abgas
import { softDotTexture, col, clamp } from './util.js';
import { MAT } from './terrain.js';

const MAT_COLOR = {
  [MAT.SOIL]: [0x834f3c, 0x925a45, 0x724433, 0x9c6550],
  [MAT.RUBBLE]: [0x8f8a84, 0xa09890, 0x7a6058, 0x9a5a44],
  [MAT.GRAVEL]: [0xb4b7ba, 0x9a9da2, 0xcfd0d0, 0x84878c],
  [MAT.CONCRETE]: [0x9c9c98, 0xa8a8a2],
  [MAT.ASPHALT]: [0x4a4845, 0x5a5853, 0x3d3b39],
  [MAT.MILLINGS]: [0x3a3836, 0x46433f, 0x2f2d2b],
  [MAT.HOTMIX]: [0x1a1918, 0x232120, 0x141312],
};

export class SoilParticles {
  constructor(world, max = 700) {
    this.world = world;
    this.max = max;
    const geo = new THREE.IcosahedronGeometry(1, 0);
    const mat = new THREE.MeshLambertMaterial({ color: 0xffffff });
    this.mesh = new THREE.InstancedMesh(geo, mat, max);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.castShadow = false;
    this.mesh.frustumCulled = false;
    this.mesh.count = 0;
    // Farbpuffer in voller Größe anlegen (setColorAt bei count = 0 legt einen leeren an -> schwarz)
    this.mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(max * 3).fill(1), 3).setUsage(THREE.DynamicDrawUsage);
    world.scene.add(this.mesh);
    this.p = [];
    this.m4 = new THREE.Matrix4();
    this.q = new THREE.Quaternion();
    this.e = new THREE.Euler();
    this.s = new THREE.Vector3();
    this.v = new THREE.Vector3();
    this.colorCache = {};
  }

  // vol = echtes Volumen in m³, das bei der Landung abgelegt wird
  spawn(x, y, z, vx, vy, vz, vol, mat, size) {
    if (this.p.length >= this.max) {
      // ältestes Teilchen sofort ablegen
      const o = this.p.shift();
      this.land(o);
    }
    const sz = size || Math.max(0.06, Math.min(0.22, Math.cbrt(Math.max(vol, 0.0002)) * 0.6));
    const cols = MAT_COLOR[mat] || MAT_COLOR[MAT.SOIL];
    this.p.push({ x, y, z, vx, vy, vz, vol, mat, sz, rx: Math.random() * 6, ry: Math.random() * 6, life: 0, col: cols[(Math.random() * cols.length) | 0] });
  }

  land(o) {
    if (o.vol <= 0) return;
    const T = this.world.terrain;
    // ins Wasser gekippt: feine Erde trübt das Wasser und treibt mit, der Rest sinkt zu Boden
    const sim = T.water;
    if (sim && (o.mat === MAT.SOIL || o.mat === MAT.RUBBLE)) {
      const k = sim.idx(o.x, o.z);
      if (k >= 0 && sim.d[k] > 0.08) {
        const f = o.mat === MAT.SOIL ? 0.35 : 0.12;
        sim.sed[k] += (o.vol * f) / (sim.c * sim.c);
        T.deposit(o.x, o.z, o.vol * (1 - f), o.mat, 0.45);
        return;
      }
    }
    T.deposit(o.x, o.z, o.vol, o.mat, 0.32);
  }

  update(dt) {
    const { terrain, catchers } = this.world;
    const arr = this.p;
    let n = 0;
    for (let i = 0; i < arr.length; i++) {
      const o = arr[i];
      o.vy -= 9.81 * dt;
      o.vx *= 0.995; o.vz *= 0.995;
      o.x += o.vx * dt; o.y += o.vy * dt; o.z += o.vz * dt;
      o.life += dt;
      o.rx += dt * 5; o.ry += dt * 3;
      let gone = false;
      // Auffangbehälter (Kippermulde, Schalung, ...)
      if (o.vy < 0) {
        for (let c = 0; c < catchers.length; c++) {
          if (catchers[c].tryCatch(o)) { gone = true; break; }
        }
      }
      if (!gone && terrain.water && o.vy < 0) {
        // Eintauchen: Wasser bremst, kleiner Spritzer
        const sim = terrain.water, k = sim.idx(o.x, o.z);
        if (k >= 0 && sim.d[k] > 0.08 && o.y < sim.b[k] + sim.d[k]) {
          if (!o.inW) {
            o.inW = true;
            if (Math.random() < 0.25) this.world.effects.dust(o.x, sim.b[k] + sim.d[k] + 0.05, o.z, 1, 0xdfe8ec, 0.35 + Math.min(0.5, -o.vy * 0.08));
          }
          const dr = Math.exp(-dt * 6);
          o.vx *= dr; o.vz *= dr;
          o.vy = Math.max(o.vy, -1.2);
          o.vx += sim.vx[k] * dt * 4; o.vz += sim.vz[k] * dt * 4;
        }
      }
      if (!gone) {
        const g = terrain.height(o.x, o.z);
        if (o.y <= g || o.life > 6 || !terrain.inside(o.x, o.z, 0.6)) {
          if (terrain.inside(o.x, o.z, 0.6)) this.land(o);
          gone = true;
          if (o.vol > 0.01 && Math.random() < 0.3) this.world.effects.dust(o.x, g + 0.1, o.z, 1, o.mat === MAT.SOIL ? 0x93684f : 0xb0aeaa);
        }
      }
      if (!gone) arr[n++] = o;
    }
    arr.length = n;
    // Instanzen schreiben
    const m = this.mesh;
    const c = new THREE.Color();
    for (let i = 0; i < n; i++) {
      const o = arr[i];
      this.e.set(o.rx, o.ry, 0);
      this.q.setFromEuler(this.e);
      this.s.set(o.sz, o.sz * 0.8, o.sz);
      this.v.set(o.x, o.y, o.z);
      this.m4.compose(this.v, this.q, this.s);
      m.setMatrixAt(i, this.m4);
      let lc = this.colorCache[o.col];
      if (!lc) lc = this.colorCache[o.col] = col(o.col);
      m.setColorAt(i, lc);
    }
    m.count = n;
    m.instanceMatrix.needsUpdate = true;
    if (m.instanceColor) m.instanceColor.needsUpdate = true;
  }
}

// Staub & Rauch als weiche Punkt-Sprites
export class Puffs {
  constructor(world, max = 900) {
    this.world = world;
    this.max = max;
    const g = new THREE.BufferGeometry();
    this.pos = new Float32Array(max * 3);
    this.size = new Float32Array(max);
    this.alpha = new Float32Array(max);
    this.colr = new Float32Array(max * 3);
    g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('size', new THREE.BufferAttribute(this.size, 1).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('alpha', new THREE.BufferAttribute(this.alpha, 1).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('pcol', new THREE.BufferAttribute(this.colr, 3).setUsage(THREE.DynamicDrawUsage));
    this.uniforms = { map: { value: softDotTexture() }, scale: { value: 400 } };
    const mat = new THREE.ShaderMaterial({
      uniforms: this.uniforms,
      vertexShader: `attribute float size; attribute float alpha; attribute vec3 pcol; uniform float scale; varying float vA; varying vec3 vC;
        void main(){ vec4 mv = modelViewMatrix * vec4(position,1.0); gl_PointSize = size * scale / max(0.5, -mv.z); gl_Position = projectionMatrix * mv; vA = alpha; vC = pcol; }`,
      fragmentShader: `uniform sampler2D map; varying float vA; varying vec3 vC;
        void main(){ vec4 t = texture2D(map, gl_PointCoord); float a = t.a * vA; if (a < 0.01) discard; gl_FragColor = vec4(vC, a); }`,
      transparent: true,
      depthWrite: false,
    });
    this.points = new THREE.Points(g, mat);
    this.points.frustumCulled = false;
    this.geo = g;
    world.scene.add(this.points);
    this.p = [];
  }

  emit(x, y, z, vx, vy, vz, size, grow, life, color, alpha = 0.5) {
    if (this.p.length >= this.max) this.p.shift();
    const c = new THREE.Color(color);
    this.p.push({ x, y, z, vx, vy, vz, s: size, grow, life, t: 0, r: c.r, g: c.g, b: c.b, a: alpha });
  }

  update(dt) {
    const arr = this.p;
    let n = 0;
    for (let i = 0; i < arr.length; i++) {
      const o = arr[i];
      o.t += dt;
      if (o.t >= o.life) continue;
      o.x += o.vx * dt; o.y += o.vy * dt; o.z += o.vz * dt;
      o.vx *= 0.97; o.vz *= 0.97; o.vy = o.vy * 0.97 + 0.05 * dt;
      // leichter Wind
      o.x += 0.35 * dt; o.z += 0.12 * dt;
      o.s += o.grow * dt;
      arr[n] = o;
      const k = n * 3;
      this.pos[k] = o.x; this.pos[k + 1] = o.y; this.pos[k + 2] = o.z;
      this.colr[k] = o.r; this.colr[k + 1] = o.g; this.colr[k + 2] = o.b;
      this.size[n] = o.s;
      const f = o.t / o.life;
      this.alpha[n] = o.a * Math.min(1, o.t * 6) * (1 - f) * (1 - f);
      n++;
    }
    arr.length = n;
    this.geo.setDrawRange(0, n);
    for (const k of ['position', 'size', 'alpha', 'pcol']) this.geo.attributes[k].needsUpdate = true;
  }
}

export class Effects {
  constructor(world) {
    this.world = world;
    this.puffs = new Puffs(world);
  }
  setScale(h, fov) {
    this.puffs.uniforms.scale.value = h / (2 * Math.tan((fov * Math.PI) / 360));
  }
  dust(x, y, z, n = 3, color = 0x9b8a70, size = 0.9) {
    for (let i = 0; i < n; i++) {
      this.puffs.emit(
        x + (Math.random() - 0.5) * 0.8, y + Math.random() * 0.3, z + (Math.random() - 0.5) * 0.8,
        (Math.random() - 0.5) * 0.8, 0.3 + Math.random() * 0.6, (Math.random() - 0.5) * 0.8,
        size * (0.6 + Math.random() * 0.6), 1.2, 2 + Math.random() * 1.8, color, 0.45);
    }
  }
  smoke(x, y, z, density = 0.3, dark = 0.3) {
    const g = Math.floor(90 - dark * 60);
    const c = (g << 16) | (g << 8) | g;
    this.puffs.emit(x, y, z, (Math.random() - 0.5) * 0.2, 1.2 + Math.random() * 0.5, (Math.random() - 0.5) * 0.2, 0.25, 0.9, 1.5 + density * 1.5, c, 0.18 + density * 0.4);
  }
  update(dt) {
    this.puffs.update(dt);
  }
}

// ---------------- Erdbrocken ----------------
// Abgebrochene Brocken (Böschungsbruch, Löffel, Mulde): fallen, prallen ab, rollen den Hang hinunter
// und zerfallen dann zu losem Boden – oder zerspringen beim harten Aufprall.
export const CLOD_COLOR = {
  [MAT.SOIL]: [0x834f3c, 0x76463a, 0x925a45, 0x663b2c, 0x9c6550],
  [MAT.RUBBLE]: [0x8f8a84, 0xa09890, 0x9a5a44],
  [MAT.GRAVEL]: [0xb4b7ba, 0x9a9da2, 0xcfd0d0],
  [MAT.CONCRETE]: [0x9c9c98],
  [MAT.ASPHALT]: [0x4a4845, 0x55524e, 0x3f3d3a],
  [MAT.MILLINGS]: [0x3a3836, 0x302e2c],
  [MAT.HOTMIX]: [0x1a1918],
};
const _cq = new THREE.Quaternion(), _cv = new THREE.Vector3(), _cn = new THREE.Vector3(), _cs = new THREE.Vector3(), _cm = new THREE.Matrix4(), _cw = new THREE.Vector3();

export function rockGeometry(seed) {
  const g = new THREE.IcosahedronGeometry(1, 1);
  const pos = g.attributes.position;
  const jit = new Map();
  let s = seed;
  const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  for (let i = 0; i < pos.count; i++) {
    const key = `${pos.getX(i).toFixed(3)},${pos.getY(i).toFixed(3)},${pos.getZ(i).toFixed(3)}`;
    let f = jit.get(key);
    if (f === undefined) { f = 0.72 + rnd() * 0.5; jit.set(key, f); }
    pos.setXYZ(i, pos.getX(i) * f, pos.getY(i) * f * 0.85, pos.getZ(i) * f);
  }
  g.computeVertexNormals();
  return g;
}

export class Clods {
  constructor(world, max = 120) {
    this.world = world;
    this.max = max;
    this.meshes = [];
    const mat = new THREE.MeshLambertMaterial({ color: 0xffffff });
    // drei Formen für Abwechslung
    for (let m = 0; m < 3; m++) {
      const mesh = new THREE.InstancedMesh(rockGeometry(7 + m * 31), mat, max);
      mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      mesh.frustumCulled = false;
      mesh.count = 0;
      mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(max * 3).fill(1), 3).setUsage(THREE.DynamicDrawUsage);
      world.scene.add(mesh);
      this.meshes.push(mesh);
    }
    this.c = [];
    this.colorCache = {};
    this.crushT = 0;
    this.crumbled = 0; // Statistik
  }

  spawn(x, y, z, vx, vy, vz, vol, mat = MAT.SOIL) {
    if (vol < 0.006) {
      this.world.soil.spawn(x, y, z, vx, vy, vz, vol, mat);
      return;
    }
    if (this.c.length >= this.max) this.crumble(this.c.shift(), false);
    const r = Math.cbrt((vol * 3) / (4 * Math.PI)) * 1.08;
    const cols = CLOD_COLOR[mat] || CLOD_COLOR[MAT.SOIL];
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.random() * 6, Math.random() * 6, Math.random() * 6));
    this.c.push({
      x, y, z, vx, vy, vz, vol, mat, r, q,
      wx: (Math.random() - 0.5) * 4, wy: (Math.random() - 0.5) * 4, wz: (Math.random() - 0.5) * 4,
      sx: 0.85 + Math.random() * 0.35, sy: 0.75 + Math.random() * 0.3, sz: 0.85 + Math.random() * 0.35,
      rest: 0, life: 0, ground: false, shape: (Math.random() * 3) | 0, col: cols[(Math.random() * cols.length) | 0],
      hold: 1.6 + Math.random() * 2.5,
    });
  }

  // Volumen auf mehrere Brocken verteilen (z. B. Böschungsbruch)
  burst(x, y, z, vol, mat, dirX = 0, dirZ = 0, speed = 1) {
    // ein Viertel zerfällt sofort zu Krümeln
    const crumbs = vol * 0.25;
    let rest = vol - crumbs;
    const n = clamp(Math.round(rest / 0.07), 1, 9);
    for (let i = 0; i < n; i++) {
      const v = i === n - 1 ? rest : rest * (0.4 + Math.random() * 1.2) / (n - i);
      rest -= v;
      const a = Math.random() * Math.PI * 2;
      const sp = (0.4 + Math.random()) * speed;
      this.spawn(x + Math.cos(a) * 0.3, y + Math.random() * 0.3, z + Math.sin(a) * 0.3,
        dirX * sp + Math.cos(a) * 0.4, 0.2 + Math.random() * 0.6, dirZ * sp + Math.sin(a) * 0.4, Math.max(0, v), mat);
    }
    const k = Math.min(14, Math.max(3, Math.round(crumbs / 0.02)));
    for (let i = 0; i < k; i++) {
      this.world.soil.spawn(x + (Math.random() - 0.5) * 0.8, y + Math.random() * 0.4, z + (Math.random() - 0.5) * 0.8,
        dirX * speed * 0.8 + (Math.random() - 0.5), Math.random() * 0.5, dirZ * speed * 0.8 + (Math.random() - 0.5), crumbs / k, mat);
    }
  }

  // Brocken zerfällt: Volumen wird zu losem Boden (sichtbar als Krümel)
  crumble(o, visible = true) {
    this.crumbled++;
    const T = this.world.terrain;
    if (!visible || o.vol < 0.03) {
      if (T.inside(o.x, o.z, 0.6)) T.deposit(o.x, o.z, o.vol, o.mat, Math.max(0.3, o.r * 1.3));
      return;
    }
    const n = Math.min(8, 3 + Math.round(o.vol / 0.04));
    for (let i = 0; i < n; i++) {
      this.world.soil.spawn(o.x + (Math.random() - 0.5) * o.r * 1.4, o.y + Math.random() * o.r * 0.5, o.z + (Math.random() - 0.5) * o.r * 1.4,
        o.vx * 0.3 + (Math.random() - 0.5) * 0.7, Math.random() * 0.4, o.vz * 0.3 + (Math.random() - 0.5) * 0.7, o.vol / n, o.mat);
    }
    if (o.vol > 0.05 && Math.random() < 0.5) this.world.effects.dust(o.x, o.y, o.z, 1, o.mat === MAT.SOIL ? 0x93684f : 0xb0aeaa, 0.8);
  }

  // harter Aufprall: Brocken zerspringt in kleinere
  shatter(o, impact) {
    const parts = 2 + ((Math.random() * 3) | 0);
    const crumb = o.vol * 0.3;
    let rest = o.vol - crumb;
    for (let i = 0; i < parts; i++) {
      const v = i === parts - 1 ? rest : rest * (0.5 + Math.random()) / (parts - i);
      rest -= v;
      const a = Math.random() * Math.PI * 2, sp = 0.3 + impact * 0.15 * Math.random();
      this.spawn(o.x, o.y + o.r * 0.3, o.z, o.vx * 0.4 + Math.cos(a) * sp, Math.abs(o.vy) * 0.15 + 0.3, o.vz * 0.4 + Math.sin(a) * sp, v, o.mat);
    }
    for (let i = 0; i < 5; i++) {
      this.world.soil.spawn(o.x, o.y, o.z, (Math.random() - 0.5) * 2, Math.random() * 1.2, (Math.random() - 0.5) * 2, crumb / 5, o.mat);
    }
    this.world.effects.dust(o.x, o.y, o.z, 2, o.mat === MAT.SOIL ? 0x93684f : 0xb0aeaa, 1.0);
    this.world.audio.shot('soil', Math.min(1, impact / 6), 0.1);
  }

  // Löffel/Schaufel nimmt Brocken auf
  scoop(c, r, room, onTake) {
    let got = 0;
    for (let i = 0; i < this.c.length && got < room; i++) {
      const o = this.c[i];
      const dx = o.x - c.x, dy = o.y - c.y, dz = o.z - c.z;
      const rr = r + o.r;
      if (dx * dx + dy * dy + dz * dz > rr * rr) continue;
      if (o.vol > room * 1.5) continue;
      got += o.vol;
      if (onTake) onTake(o);
      this.c.splice(i, 1);
      i--;
    }
    return got;
  }

  update(dt) {
    const W = this.world, T = W.terrain;
    const arr = this.c;
    let n = 0;
    this.crushT -= dt;
    const checkCrush = this.crushT <= 0;
    if (checkCrush) this.crushT = 0.2;
    for (let i = 0; i < arr.length; i++) {
      const o = arr[i];
      o.life += dt;
      o.vy -= 9.81 * dt;
      o.x += o.vx * dt; o.y += o.vy * dt; o.z += o.vz * dt;
      let gone = false;
      if (!T.inside(o.x, o.z, 0.8)) { gone = true; }
      // Wasser: Auftrieb und Widerstand (Brocken sinkt langsam), Strömung trägt ihn mit, Erde löst sich auf
      const sim = T.water;
      if (!gone && sim) {
        const k = sim.idx(o.x, o.z);
        const lv = k >= 0 && sim.d[k] > 0.08 ? sim.b[k] + sim.d[k] : null;
        if (lv !== null && o.y < lv) {
          if (!o.inW) {
            o.inW = true;
            // Platscher je nach Größe und Aufprall
            const imp = Math.max(0, -o.vy);
            W.effects.dust(o.x, lv + 0.05, o.z, Math.min(4, 1 + Math.round(o.vol * 20)), 0xdfe8ec, 0.5 + Math.min(1.2, imp * 0.15 + o.r));
            if (imp > 1) W.audio.shot('soil', Math.min(0.6, imp / 10 + o.vol * 2), 0.3);
            if (sim.d[k] > 0.15) sim.push(o.x, o.z, o.r + 0.3, o.r + 0.3, 0, o.vx, o.vz, 0.6);
          }
          const sub = clamp((lv - (o.y - o.r)) / (2 * o.r), 0, 1);
          // Dichte Erde ~1,8 t/m³: netto sinkt er mit ~45 % g, Widerstand begrenzt auf ~0,5 m/s
          o.vy += 9.81 * dt * 0.55 * sub;
          const dr = Math.exp(-dt * 4 * sub);
          o.vx = sim.vx[k] + (o.vx - sim.vx[k]) * dr;
          o.vz = sim.vz[k] + (o.vz - sim.vz[k]) * dr;
          o.vy *= dr;
          o.wx *= dr; o.wy *= dr; o.wz *= dr;
          // weiche Erde zerfällt im Wasser, die feinen Teile trüben es
          if (o.mat === MAT.SOIL) {
            const dv = Math.min(o.vol, dt * sub * (0.006 + 0.012 * Math.hypot(sim.vx[k], sim.vz[k])) * o.r);
            o.vol -= dv;
            sim.sed[k] += dv / (sim.c * sim.c);
            o.r = Math.cbrt((o.vol * 3) / (4 * Math.PI)) * 1.08;
            if (o.vol < 0.004) gone = true;
          }
        } else o.inW = false;
      }
      // Auffangbehälter (Kippermulde)
      if (!gone && o.vy < 0) {
        for (let c = 0; c < W.catchers.length; c++) if (W.catchers[c].tryCatch(o)) { gone = true; break; }
      }
      if (!gone) {
        const g = W.groundHeight(o.x, o.z, o.y + o.r);
        const bottom = o.y - o.r * o.sy * 0.75;
        o.ground = false;
        if (bottom <= g) {
          o.ground = true;
          T.normal(o.x, o.z, _cn);
          if (g > T.height(o.x, o.z) + 0.05) _cn.set(0, 1, 0); // auf Trümmern/Gebäuden
          o.y += g - bottom;
          const vn = o.vx * _cn.x + o.vy * _cn.y + o.vz * _cn.z;
          if (vn < 0) {
            const imp = -vn;
            if (imp > 5.5 && o.vol > 0.025) { this.shatter(o, imp); gone = true; }
            else {
              const e = imp > 1.5 ? 0.25 : 0.05;
              o.vx -= (1 + e) * vn * _cn.x; o.vy -= (1 + e) * vn * _cn.y; o.vz -= (1 + e) * vn * _cn.z;
              if (imp > 2.2 && Math.random() < 0.5) W.audio.shot('soil', Math.min(0.8, imp / 8), 0.12);
              if (imp > 2.5 && Math.random() < 0.4) W.effects.dust(o.x, g, o.z, 1, o.mat === MAT.SOIL ? 0x93684f : 0xb0aeaa, 0.6);
            }
          }
          if (!gone) {
            // Rollreibung: auf flachem Boden schnell zur Ruhe, an steilen Hängen rollen sie weiter
            const steep = _cn.y < 0.83;
            const fr = steep ? 1.2 : 5.5;
            const sp = Math.hypot(o.vx, o.vz);
            if (sp > 1e-4) {
              const k = Math.max(0, 1 - (fr * dt) / sp);
              o.vx *= k; o.vz *= k;
            }
            // Drehung passend zum Rollen
            _cv.set(o.vx, o.vy, o.vz);
            _cw.crossVectors(_cn, _cv).divideScalar(Math.max(0.05, o.r));
            o.wx = _cw.x; o.wy = _cw.y; o.wz = _cw.z;
            const speed = Math.hypot(o.vx, o.vy, o.vz);
            if (speed < 0.3) o.rest += dt; else o.rest = 0;
            // kleine Erschütterung durch rutschenden Boden
            if (o.rest > o.hold || o.life > 20) { this.crumble(o); gone = true; }
          }
        }
      }
      // Maschinen überfahren Brocken und zerdrücken sie
      if (!gone && checkCrush && o.ground) {
        for (const v of W.vehicles) {
          const f = v.footprint();
          const c = Math.cos(v.yaw), s = Math.sin(v.yaw);
          const dx = o.x - f.x, dz = o.z - f.z;
          const lx = dx * c - dz * s, lz = dx * s + dz * c;
          if (Math.abs(lx) < f.hw && Math.abs(lz) < f.hl && o.y < v.pos.y + 1.2) { this.crumble(o, false); gone = true; break; }
        }
      }
      if (gone) continue;
      // Drehung integrieren
      const wl = Math.hypot(o.wx, o.wy, o.wz);
      if (wl > 1e-4) {
        _cq.setFromAxisAngle(_cw.set(o.wx / wl, o.wy / wl, o.wz / wl), wl * dt);
        o.q.premultiply(_cq);
      }
      arr[n++] = o;
    }
    arr.length = n;
    // Instanzen schreiben
    const counts = [0, 0, 0];
    for (let i = 0; i < n; i++) {
      const o = arr[i];
      const m = this.meshes[o.shape];
      const idx = counts[o.shape]++;
      _cs.set(o.r * o.sx, o.r * o.sy, o.r * o.sz);
      _cm.compose(_cv.set(o.x, o.y, o.z), o.q, _cs);
      m.setMatrixAt(idx, _cm);
      let lc = this.colorCache[o.col];
      if (!lc) lc = this.colorCache[o.col] = col(o.col);
      m.setColorAt(idx, lc);
    }
    for (let s = 0; s < 3; s++) {
      const m = this.meshes[s];
      m.count = counts[s];
      m.instanceMatrix.needsUpdate = true;
      if (m.instanceColor) m.instanceColor.needsUpdate = true;
    }
  }

  clear() {
    this.c.length = 0;
    for (const m of this.meshes) m.count = 0;
  }
}
