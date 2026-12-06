// Autobahn-Baustelle: Deckenerneuerung einer Richtungsfahrbahn (4+0-Verkehrsführung auf der Gegenseite)
import { clamp, lerp, smoothstep, fbm, noise2, rng, col, noiseTexture } from './util.js';
import { MAT } from './terrain.js';
import { MATS, PartBuilder, textTexture, mergeGeometries } from './models.js';
import { Excavator, WheelLoader, DumpTruck } from './vehicles.js';
import { ColdMill, Paver, Roller, HammerExcavator } from './roadmachines.js';
import { CityBus } from './bus.js';

// Querschnitt (z) – Verkehr der gesperrten Fahrbahn liefe in +x
export const AB = {
  work: { z0: 1.0, z1: 11.5 }, // Richtungsfahrbahn in Sanierung (2 Fahrstreifen + Standstreifen)
  median: { z0: -2.5, z1: 1.0, barrier: -0.75 },
  traffic: { z0: -14.5, z1: -2.5 },
  lanes: [
    { z: -4.0, dir: 1 }, { z: -7.0, dir: 1 }, // übergeleiteter Verkehr
    { z: -10.0, dir: -1 }, { z: -13.0, dir: -1 },
  ],
  bank: 13.2,
  rail: 12.6,
  railGap: [-14, -2],
  wall: -18.6,
  plant: { x: -22, z: 21.5 },
  recycle: { x0: 6, x1: 15, z0: 20, z1: 28.5 },
  breakRect: { x0: 14, x1: 18, z0: 9.25, z1: 11.25 },
  pave: 0.14,
  goals: { mill: 120, brk: 6, pave: 100 },
};

// Fahrbahndarstellung im Gelände-Shader (Markierungen, Reifenspuren)
export const ROAD_FX = {
  lines: [{ z: 1.25, w: 0.15 }, { z: 5.0, w: 0.15, dash: 6, period: 18 }, { z: 8.5, w: 0.3 }],
  dashOff: 640,
  rect: AB.breakRect,
  lanes: [3.12, 6.75, -4, -7, -10, -13],
};

function boxDist(x, z, x0, x1, z0, z1) {
  const dx = Math.max(0, x0 - x, x - x1), dz = Math.max(0, z0 - z, z - z1);
  return Math.sqrt(dx * dx + dz * dz);
}

// Geländefunktion für Terrain.generate
export function genAutobahn(x, z) {
  let h = 0, surf = 0, zone = 0, pave = 0, mark = 0, crack = 0;
  const W = AB.work, T = AB.traffic, M = AB.median;
  if (z >= W.z0 && z <= W.z1) {
    // alte Decke auf Schottertragschicht
    pave = AB.pave;
    surf = MAT.GRAVEL;
    const near = (c) => Math.abs(z - c) < 0.13;
    if (near(1.25) || near(8.5)) mark = 1;
    else if (near(5.0) && ((x + 640) % 18) < 6) mark = 1;
    // alte Netzrisse, Flickstellen
    crack = clamp((fbm(x / 2.6 + 11, z / 2.6 - 4, 3) - 0.18) * 1.1, 0, 0.55);
    const B = AB.breakRect;
    if (x >= B.x0 && x <= B.x1 && z >= B.z0 && z <= B.z1) {
      crack = 0.45 + 0.3 * (noise2(x * 1.7, z * 1.7) * 0.5 + 0.5);
      const edge = Math.min(x - B.x0, B.x1 - x, z - B.z0, B.z1 - z);
      if (edge < 0.13) mark = 2; // gelbe Sprühmarkierung
    }
  } else if (z >= T.z0 && z <= T.z1) {
    pave = AB.pave;
    surf = MAT.GRAVEL;
  } else if (z > M.z0 && z < M.z1) {
    h = -0.06;
  } else if (z > W.z1) {
    // Bankett, dann Baustelleneinrichtung (Schotter)
    h = z < AB.bank ? -0.04 : -0.05 + 0.05 * fbm(x / 6 + 2, z / 6, 2);
    surf = MAT.GRAVEL;
    if (z > 29.5) { surf = 0; h += 0.25 * smoothstep(29.5, 31, z) * (fbm(x / 8, z / 8, 2) + 0.6); }
    const R = AB.recycle;
    const dd = boxDist(x, z, R.x0, R.x1, R.z0, R.z1);
    const din = Math.min(x - R.x0, R.x1 - x, z - R.z0, R.z1 - z);
    if (dd < 1.5) h = lerp(h, -0.05, 1 - smoothstep(0, 1.5, dd));
    if (din > 0) {
      h -= 1.0 * smoothstep(0, 2.2, din);
      if (din > 0.9) zone = 1;
    }
  } else {
    // Bankett und Böschung vor der Lärmschutzwand
    h = -0.05 + 0.18 * smoothstep(-15.5, -21, z) * (fbm(x / 7 + 5, z / 7, 2) + 0.7);
  }
  // Rand auf Null (Anschluss an die Kulisse)
  const e = Math.max(Math.abs(x), Math.abs(z));
  h = lerp(h, 0, smoothstep(29, 31.5, e));
  return { h, surf, fill: 0, fillMat: 0, zone, pave, mark, crack };
}

// Fahrzeuge der Autobahn-Baustelle
export function createAutobahnVehicles(world) {
  const mill = new ColdMill(world, -22, 3.1, Math.PI / 2);
  const k1 = new DumpTruck(world, -7.7, 3.1, Math.PI / 2);
  const paver = new Paver(world, -26.3, 9.9, Math.PI / 2);
  const roller = new Roller(world, -28.4, 6.6, Math.PI / 2);
  const hammer = new HammerExcavator(world, 16, 5.4, 0);
  const k2 = new DumpTruck(world, -13.6, 9.9, Math.PI / 2);
  k2.short = 'Kipper 2';
  k2.name = 'Kipper-Lkw (Heißasphalt)';
  k2.cargo = k2.cap;
  k2.cargoMat = MAT.HOTMIX;
  const exc = new Excavator(world, 4.5, 17.2, Math.PI / 2);
  const loader = new WheelLoader(world, 21, 17.5, -Math.PI / 2);
  const bus = new CityBus(world, -5.5, 21, Math.PI); // Blick zur Lücke in der Schutzplanke, dahinter die gesperrte Fahrbahn
  return [mill, k1, paver, roller, hammer, k2, exc, loader, bus];
}

// Wiese rund um das Spielfeld – mit Aussparung, damit Gruben und Frässpuren im Spielfeld sichtbar bleiben
export function outerGround(scene, half) {
  const gTex = noiseTexture(256, { base: 200, amp: 60, seed: 5 });
  gTex.repeat.set(0.05, 0.05);
  const S = 1200, hh = half - 0.1;
  const sh = new THREE.Shape([new THREE.Vector2(-S, -S), new THREE.Vector2(S, -S), new THREE.Vector2(S, S), new THREE.Vector2(-S, S)]);
  sh.holes.push(new THREE.Path([new THREE.Vector2(-hh, -hh), new THREE.Vector2(-hh, hh), new THREE.Vector2(hh, hh), new THREE.Vector2(hh, -hh)]));
  const outer = new THREE.Mesh(new THREE.ShapeGeometry(sh), new THREE.MeshLambertMaterial({ color: col(0x5d7a35), map: gTex }));
  outer.rotation.x = -Math.PI / 2;
  outer.position.y = -0.03;
  outer.receiveShadow = true;
  scene.add(outer);
  return outer;
}

function addCollider(world, x, z, hw, hl, yaw = 0) {
  world.colliders.push({ x, z, hw, hl, yaw });
}

function sign(world, text, x, z, yaw, w = 2.4, hgt = 0.9, bg = '#fdfcf6', fg = '#1b1b1b') {
  const tex = textTexture(text, { w: 512, h: Math.round((512 * hgt) / w), font: 'bold 52px sans-serif', bg, fg, border: fg });
  const y = world.terrain.height(x, z);
  const back = new THREE.MeshLambertMaterial({ color: col(0x8d9094) });
  const plate = new THREE.Mesh(new THREE.BoxGeometry(w, hgt, 0.04), [back, back, back, back, new THREE.MeshBasicMaterial({ map: tex }), back]);
  plate.position.set(x, y + 1.6 + hgt / 2 - 0.45, z);
  plate.rotation.y = yaw;
  const post = new THREE.Mesh(new THREE.BoxGeometry(0.08, 1.6, 0.08), MATS.steel);
  post.position.set(x, y + 0.8, z);
  world.scene.add(plate, post);
}

function stripeTexture(a, b, n = 4, diag = true) {
  const c = document.createElement('canvas');
  c.width = 128; c.height = 32;
  const g = c.getContext('2d');
  g.fillStyle = a; g.fillRect(0, 0, 128, 32);
  g.fillStyle = b;
  const w = 128 / n;
  for (let i = -1; i < n + 1; i++) {
    g.beginPath();
    if (diag) { g.moveTo(i * w, 32); g.lineTo(i * w + w / 2, 32); g.lineTo(i * w + w, 0); g.lineTo(i * w + w / 2, 0); }
    else { g.rect(i * w, 0, w / 2, 32); }
    g.fill();
  }
  const t = new THREE.CanvasTexture(c);
  t.encoding = THREE.sRGBEncoding;
  return t;
}

// Kulisse: Fahrbahnen bis zum Horizont, Schutzwand, Leitplanken, Lärmschutzwand, Brücke, Mischanlage, Windräder
export function buildAutobahnScenery(world) {
  const scene = world.scene;
  const R = rng(73);
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), v = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1);
  const LEN = 1400;
  // Außengelände
  outerGround(scene, world.terrain.half);
  // Fahrbahnen außerhalb des Spielfelds
  const aTex = noiseTexture(256, { base: 120, amp: 26, seed: 9 });
  aTex.repeat.set(160, 2);
  const asphMat = new THREE.MeshLambertMaterial({ color: col(0x55565a), map: aTex });
  const roadPlane = (z0, z1, x0, x1, mat = asphMat, y = 0) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, z1 - z0), mat);
    m.rotation.x = -Math.PI / 2;
    m.position.set((x0 + x1) / 2, y, (z0 + z1) / 2);
    m.receiveShadow = true;
    scene.add(m);
  };
  const H = world.terrain.half;
  for (const [x0, x1] of [[-LEN / 2, -H], [H, LEN / 2]]) {
    roadPlane(AB.work.z0, AB.work.z1, x0, x1);
    roadPlane(AB.traffic.z0, AB.traffic.z1, x0, x1);
    roadPlane(AB.work.z1, AB.bank, x0, x1, new THREE.MeshLambertMaterial({ color: col(0x8f8b82) }), -0.02);
  }
  // Markierungen: weiß (gesperrte Fahrbahn, außerhalb), gelb (Verkehrsführung)
  const decal = (hex) => new THREE.MeshBasicMaterial({ color: col(hex), polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  const white = decal(0xe9e7df), yellow = decal(0xf2b51c);
  const solid = (z, w, mat, x0, x1) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, w), mat);
    m.rotation.x = -Math.PI / 2;
    m.position.set((x0 + x1) / 2, 0.012, z);
    scene.add(m);
  };
  const dashed = (z, w, mat, x0, x1, dash = 6, gap = 12) => {
    const n = Math.floor((x1 - x0) / (dash + gap));
    const im = new THREE.InstancedMesh(new THREE.PlaneGeometry(dash, w), mat, n);
    e.set(-Math.PI / 2, 0, 0); q.setFromEuler(e);
    for (let i = 0; i < n; i++) {
      m4.compose(v.set(x0 + i * (dash + gap) + dash / 2, 0.012, z), q, one);
      im.setMatrixAt(i, m4);
    }
    scene.add(im);
  };
  for (const [x0, x1] of [[-LEN / 2, -H], [H, LEN / 2]]) {
    solid(1.25, 0.15, white, x0, x1);
    solid(8.5, 0.3, white, x0, x1);
    dashed(5.0, 0.15, white, x0 - (x0 % 18), x1);
  }
  solid(-2.65, 0.15, yellow, -LEN / 2, LEN / 2);
  solid(-14.35, 0.15, yellow, -LEN / 2, LEN / 2);
  solid(-8.35, 0.12, yellow, -LEN / 2, LEN / 2);
  solid(-8.65, 0.12, yellow, -LEN / 2, LEN / 2);
  dashed(-5.5, 0.15, yellow, -LEN / 2, LEN / 2, 3, 6);
  dashed(-11.5, 0.15, yellow, -LEN / 2, LEN / 2, 3, 6);
  // Leitbaken zwischen den Richtungen
  const bakTex = stripeTexture('#f4f2ec', '#c4221b', 3, true);
  const baken = [];
  for (let x = -LEN / 2 + 4; x < LEN / 2; x += 9) baken.push(x);
  const bk = new THREE.InstancedMesh(new THREE.BoxGeometry(0.06, 1.0, 0.25), new THREE.MeshLambertMaterial({ map: bakTex }), baken.length);
  const bkFoot = new THREE.InstancedMesh(new THREE.BoxGeometry(0.5, 0.12, 0.5), MATS.black, baken.length);
  baken.forEach((x, i) => {
    m4.compose(v.set(x, 0.78, -8.5), q.identity(), one);
    bk.setMatrixAt(i, m4);
    m4.compose(v.set(x, 0.06, -8.5), q.identity(), one);
    bkFoot.setMatrixAt(i, m4);
  });
  scene.add(bk, bkFoot);
  const pb = new PartBuilder();
  // Betonschutzwand im Mittelstreifen (New-Jersey-Profil) mit Blendschutz
  const zb = AB.median.barrier;
  const prof = [[-0.3, 0], [0.3, 0], [0.24, 0.12], [0.12, 0.3], [0.1, 0.82], [-0.1, 0.82], [-0.12, 0.3], [-0.24, 0.12]].map(([a, b]) => [a + zb, b - 0.06]);
  pb.profileX(MATS.concrete, prof, LEN);
  pb.box(new THREE.MeshLambertMaterial({ color: col(0x2f4a33) }), LEN, 0.55, 0.04, 0, 1.03, zb);
  addCollider(world, 0, zb, H + 2, 0.36);
  // Leitplanken (Schutzplanke) mit Lücke zur Baustelleneinrichtung
  const railMat = new THREE.MeshStandardMaterial({ color: col(0xb7bcc0), roughness: 0.45, metalness: 0.7 });
  const posts = [];
  const rail = (z, x0, x1, face) => {
    pb.box(railMat, x1 - x0, 0.32, 0.05, (x0 + x1) / 2, 0.62, z);
    pb.box(railMat, x1 - x0, 0.06, 0.12, (x0 + x1) / 2, 0.77, z + face * 0.04);
    pb.box(railMat, x1 - x0, 0.06, 0.12, (x0 + x1) / 2, 0.47, z + face * 0.04);
    for (let x = x0 + 1; x < x1; x += 2) posts.push([x, z - face * 0.12]);
  };
  const [g0, g1] = AB.railGap;
  rail(AB.rail, -LEN / 2, g0, -1);
  rail(AB.rail, g1, LEN / 2, -1);
  addCollider(world, (-H - 2 + g0) / 2, AB.rail, (g0 + H + 2) / 2, 0.18);
  addCollider(world, (g1 + H + 2) / 2, AB.rail, (H + 2 - g1) / 2, 0.18);
  rail(-14.95, -LEN / 2, LEN / 2, 1);
  const pm = new THREE.InstancedMesh(new THREE.BoxGeometry(0.1, 0.8, 0.12), railMat, posts.length);
  posts.forEach(([x, z], i) => { m4.compose(v.set(x, 0.38, z), q.identity(), one); pm.setMatrixAt(i, m4); });
  pm.castShadow = true;
  scene.add(pm);
  // Lärmschutzwand
  const wc = document.createElement('canvas');
  wc.width = 256; wc.height = 128;
  const wg = wc.getContext('2d');
  wg.fillStyle = '#7d8a74'; wg.fillRect(0, 0, 256, 128);
  for (let i = 0; i < 16; i++) { wg.fillStyle = i % 2 ? '#748168' : '#83907a'; wg.fillRect(i * 16, 0, 14, 128); }
  wg.fillStyle = '#4e5652'; wg.fillRect(0, 0, 6, 128); wg.fillRect(250, 0, 6, 128);
  wg.fillStyle = '#9aa39a'; wg.fillRect(0, 0, 256, 10);
  const wt = new THREE.CanvasTexture(wc);
  wt.encoding = THREE.sRGBEncoding;
  wt.wrapS = THREE.RepeatWrapping;
  wt.repeat.set(LEN / 5, 1);
  const wall = new THREE.Mesh(new THREE.BoxGeometry(LEN, 4.2, 0.25), new THREE.MeshLambertMaterial({ map: wt }));
  wall.position.set(0, 2.05, AB.wall);
  wall.castShadow = wall.receiveShadow = true;
  scene.add(wall);
  // Absperrschranken am Anfang und Ende des Baufelds
  const schranke = new THREE.MeshLambertMaterial({ map: stripeTexture('#f4f2ec', '#c4221b', 4, false) });
  for (const x of [-31.5, 31.5]) {
    for (let z = AB.work.z0 + 0.9; z < AB.work.z1; z += 1.9) {
      const b = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.25, 1.6), schranke);
      b.position.set(x, 1.0, z);
      scene.add(b);
      pb.box(MATS.dark, 0.05, 1.05, 0.05, x, 0.52, z - 0.7);
      pb.box(MATS.dark, 0.05, 1.05, 0.05, x, 0.52, z + 0.7);
      pb.box(MATS.black, 0.4, 0.08, 0.3, x, 0.04, z - 0.7);
      pb.box(MATS.black, 0.4, 0.08, 0.3, x, 0.04, z + 0.7);
      const lamp = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.06, 10), MATS.beacon.clone());
      lamp.rotation.z = Math.PI / 2;
      lamp.position.set(x, 1.25, z);
      scene.add(lamp);
      world.warnLights = world.warnLights || [];
      world.warnLights.push(lamp);
    }
  }
  // Fahrstreifentafel vor der Überleitung (weit draußen)
  const tafel = new THREE.Mesh(new THREE.BoxGeometry(0.1, 2.6, 3.4), new THREE.MeshLambertMaterial({ map: stripeTexture('#f2b51c', '#1b1b1b', 5, true) }));
  tafel.position.set(-120, 2.0, 6.5);
  scene.add(tafel);
  pb.box(MATS.dark, 0.1, 0.7, 0.1, -120, 0.35, 5.2);
  pb.box(MATS.dark, 0.1, 0.7, 0.1, -120, 0.35, 7.8);
  // Brücke (Überführung)
  const BX = -170;
  const conc = new THREE.MeshLambertMaterial({ color: col(0xb3b0a7) });
  pb.box(conc, 12, 1.3, 96, BX, 6.6, -2);
  pb.box(new THREE.MeshLambertMaterial({ color: col(0x6c6c6e) }), 12, 0.05, 96, BX, 7.27, -2);
  pb.box(conc, 0.3, 1.0, 96, BX - 5.9, 7.8, -2);
  pb.box(conc, 0.3, 1.0, 96, BX + 5.9, 7.8, -2);
  for (const z of [zb, -26, 20]) {
    pb.box(conc, 1.4, 6.0, 1.4, BX - 3.5, 3.0, z);
    pb.box(conc, 1.4, 6.0, 1.4, BX + 3.5, 3.0, z);
  }
  const grassM = new THREE.MeshLambertMaterial({ color: col(0x5f7d38) });
  pb.profileX(grassM, [[-50, 0], [-28, 0], [-28, 6.3], [-50, 6.3], [-80, 0]], 30, BX);
  pb.profileX(grassM, [[22, 0], [46, 0], [80, 0], [46, 6.3], [22, 6.3]], 30, BX);
  // Wegweiser
  const blue = new THREE.MeshBasicMaterial({ map: textTexture('A 73\nCoburg  Lichtenfels', { w: 512, h: 256, bg: '#1f4fa3', fg: '#ffffff', border: '#ffffff', font: 'bold 64px sans-serif' }) });
  const board = new THREE.Mesh(new THREE.BoxGeometry(0.12, 2.4, 4.8), [blue, MATS.steel, MATS.steel, MATS.steel, MATS.steel, MATS.steel]);
  board.position.set(-75, 3.6, -16.6);
  board.rotation.y = Math.PI;
  scene.add(board);
  pb.box(MATS.steel, 0.15, 3.0, 0.15, -75, 1.5, -18);
  pb.box(MATS.steel, 0.15, 3.0, 0.15, -75, 1.5, -15.2);
  // Asphaltmischanlage: Verladesilo auf Stützen (Lkw fährt in x-Richtung darunter)
  const P = AB.plant;
  const T = world.terrain;
  const py = T.height(P.x, P.z);
  const steel = MATS.steel;
  const siloMat = new THREE.MeshStandardMaterial({ color: col(0xd5d2c8), roughness: 0.6 });
  for (const [lx, lz] of [[-2.4, -2.0], [2.4, -2.0], [-2.4, 2.0], [2.4, 2.0]]) {
    pb.box(steel, 0.35, 5.4, 0.35, P.x + lx, py + 2.7, P.z + lz);
    addCollider(world, P.x + lx, P.z + lz, 0.3, 0.3);
  }
  pb.box(steel, 5.4, 0.35, 4.6, P.x, py + 5.5, P.z);
  pb.box(siloMat, 4.4, 8.0, 3.8, P.x, py + 9.7, P.z);
  pb.cyl(siloMat, 0.5, 2.0, 1.4, 4, P.x, py + 4.95, P.z, 0, Math.PI / 4, 0);
  pb.box(MATS.dark, 0.9, 0.5, 0.9, P.x, py + 4.1, P.z);
  pb.box(MATS.orange, 4.5, 0.6, 0.12, P.x, py + 13.2, P.z - 1.95);
  // Mischturm, Becherwerk, Trockentrommel, Filter, Kamin, Bitumentanks (teils außerhalb des Spielfelds)
  pb.box(siloMat, 4.6, 6, 4.2, P.x, py + 16.7, P.z);
  pb.box(MATS.dark, 4.8, 0.3, 4.4, P.x, py + 19.8, P.z);
  pb.box(steel, 0.9, 20, 0.9, P.x - 3.2, py + 10, P.z + 2.6, 0.18, 0, 0);
  pb.cyl(new THREE.MeshStandardMaterial({ color: col(0x9aa0a6), roughness: 0.5, metalness: 0.4 }), 1.4, 1.4, 11, 16, P.x - 2, py + 3.2, P.z + 13, 0, 0, Math.PI / 2 - 0.06);
  pb.box(new THREE.MeshLambertMaterial({ color: col(0x8f979c) }), 5, 7, 4, P.x + 6, py + 3.5, P.z + 14);
  pb.cyl(steel, 0.7, 0.8, 24, 12, P.x + 9, py + 12, P.z + 14);
  for (let i = 0; i < 3; i++) pb.cyl(new THREE.MeshLambertMaterial({ color: col(0x2a2a2a) }), 1.6, 1.6, 9, 14, P.x - 12 + i * 3.6, py + 4.5, P.z + 18, Math.PI / 2, 0, 0);
  for (let i = 0; i < 5; i++) {
    const x = P.x - 14 + i * 4.2, z = P.z + 24;
    pb.box(new THREE.MeshLambertMaterial({ color: col(0x9b988f) }), 3.6, 2.4, 3.6, x, py + 3.6, z);
    pb.cyl(new THREE.MeshLambertMaterial({ color: col(0x7a756c) }), 2.2, 0.01, 2.2, 4, x, py + 5.9, z, 0, Math.PI / 4, 0);
    pb.box(steel, 0.2, 2.4, 0.2, x - 1.5, py + 1.2, z - 1.5);
    pb.box(steel, 0.2, 2.4, 0.2, x + 1.5, py + 1.2, z + 1.5);
  }
  pb.box(steel, 0.8, 0.4, 22, P.x - 6, py + 4, P.z + 15, -0.28, 0, 0);
  // Recyclingplatz: Legio-Blöcke an den Rändern
  const RC = AB.recycle;
  const block = (x, z, yaw) => {
    const y = T.height(x, z);
    pb.box(MATS.concrete, 1.6, 0.8, 0.8, x, y + 0.4, z, 0, yaw, 0);
    addCollider(world, x, z, yaw ? 0.4 : 0.8, yaw ? 0.8 : 0.4);
  };
  for (let x = RC.x0 + 0.8; x < RC.x1; x += 1.65) block(x, RC.z1 + 0.9, 0);
  for (let z = RC.z0 + 1; z < RC.z1; z += 1.65) block(RC.x1 + 0.9, z, Math.PI / 2);
  // Baucontainer und WC
  const cont = (x, z, y0, mat) => {
    pb.box(mat, 6.0, 2.6, 2.45, x, y0 + 1.3, z);
    pb.box(MATS.glass, 1.4, 0.8, 2.5, x - 1, y0 + 1.6, z);
    pb.box(MATS.dark, 6.05, 0.12, 2.5, x, y0 + 2.62, z);
  };
  const cy = T.height(24, 25);
  cont(24, 25, cy, MATS.white);
  cont(24, 25, cy + 2.62, new THREE.MeshStandardMaterial({ color: col(0x3d6fb6), roughness: 0.6 }));
  cont(24, 27.6, cy, MATS.white);
  addCollider(world, 24, 26.3, 3.1, 2.6);
  pb.box(new THREE.MeshStandardMaterial({ color: col(0x2b6fd0), roughness: 0.5 }), 1.15, 2.3, 1.15, 19.5, T.height(19.5, 26) + 1.15, 26);
  addCollider(world, 19.5, 26, 0.6, 0.6);
  // Bäume (nicht auf den Fahrbahnen)
  const trunks = [];
  for (let i = 0; i < 400 && trunks.length < 170; i++) {
    const x = (R() - 0.5) * 700, z = (R() - 0.5) * 500;
    if (z > -23 && z < 16) continue;
    if (Math.abs(x) < 36 && Math.abs(z) < 36) continue;
    if (Math.abs(x - BX) < 60 && Math.abs(z) < 90) continue;
    if (Math.abs(x - P.x) < 25 && z > 0 && z < 50) continue;
    trunks.push([x, z, 0.7 + R() * 0.8, R()]);
  }
  const tm = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.18, 0.28, 3, 6), new THREE.MeshLambertMaterial({ color: col(0x5a4330) }), trunks.length);
  const cm = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(2.4, 1), new THREE.MeshLambertMaterial({ color: col(0x3f6a2c) }), trunks.length);
  const cc = new THREE.Color();
  trunks.forEach(([x, z, s, r], i) => {
    m4.compose(v.set(x, 1.5 * s, z), q.identity(), new THREE.Vector3(s, s, s));
    tm.setMatrixAt(i, m4);
    m4.compose(v.set(x, (3.6 + r) * s, z), q.identity(), new THREE.Vector3(s * (1 + r * 0.3), s * (1.2 + r * 0.4), s * (1 + r * 0.3)));
    cm.setMatrixAt(i, m4);
    cm.setColorAt(i, cc.copy(col(0x3f6a2c)).lerp(col(0x5f7f2c), r));
  });
  tm.castShadow = cm.castShadow = true;
  scene.add(tm, cm);
  // Hügel am Horizont
  const hill = new THREE.SphereGeometry(1, 20, 10, 0, Math.PI * 2, 0, Math.PI / 2);
  hill.scale(320, 60, 160);
  pb.add(hill, new THREE.MeshLambertMaterial({ color: col(0x56743a) }), 120, -8, 560);
  const hill2 = new THREE.SphereGeometry(1, 20, 10, 0, Math.PI * 2, 0, Math.PI / 2);
  hill2.scale(260, 45, 140);
  pb.add(hill2, new THREE.MeshLambertMaterial({ color: col(0x5b7a3d) }), -420, -6, -520);
  pb.build(scene, true, true);
  // Windräder (drehen sich)
  world.rotors = [];
  const wmat = new THREE.MeshLambertMaterial({ color: col(0xeeeeea) });
  for (const [x, z, s] of [[-330, 300, 1], [-210, 360, 0.9], [260, 420, 1.05], [430, -380, 0.95]]) {
    const g = new THREE.Group();
    g.position.set(x, 0, z);
    g.scale.setScalar(s);
    g.rotation.y = -0.5;
    scene.add(g);
    const tower = new THREE.Mesh(new THREE.CylinderGeometry(1.4, 2.6, 95, 12), wmat);
    tower.position.y = 47.5;
    const nac = new THREE.Mesh(new THREE.BoxGeometry(3.4, 3.4, 9), wmat);
    nac.position.set(0, 96, -1);
    g.add(tower, nac);
    const rotor = new THREE.Group();
    rotor.position.set(0, 96, 3.8);
    g.add(rotor);
    const hub = new THREE.Mesh(new THREE.SphereGeometry(1.8, 10, 8), wmat);
    rotor.add(hub);
    for (let b = 0; b < 3; b++) {
      const blade = new THREE.Mesh(new THREE.BoxGeometry(2.4, 52, 0.4), wmat);
      blade.geometry.translate(0, 27, 0);
      blade.geometry.scale(1, 1, 1);
      blade.rotation.z = (b * Math.PI * 2) / 3;
      rotor.add(blade);
    }
    rotor.rotation.z = R() * 6;
    world.rotors.push(rotor);
  }
  // Schilder
  sign(world, 'ASPHALTMISCHANLAGE\nunter dem Silo halten', P.x + 4.4, P.z - 3.2, 0.25, 2.8, 1.0);
  sign(world, 'RECYCLING\nFräsgut & Schollen', RC.x0 - 1.2, RC.z0 - 1.0, -0.5, 2.4, 1.0);
  const B = AB.breakRect;
  sign(world, 'SCHADSTELLE\naufbrechen', (B.x0 + B.x1) / 2, AB.bank + 0.4, Math.PI, 2.0, 0.8, '#f2b51c');
}

// ---------------- Gegenverkehr (4+0) ----------------
const CAR_COLORS = [0x2e3438, 0xd8d8d6, 0x8b0f14, 0x1d3f7a, 0x5a5e62, 0xf0f0ee, 0x20262b, 0x6e7b84, 0x24497a, 0xb8bcc0];
const LOOP = 900; // Strecke, auf der der Verkehr umläuft (±450 m)
export class Traffic {
  constructor(world) {
    this.world = world;
    this.cars = [];
    const R = rng(4711);
    // ein Mesh je Fahrzeug (Vertexfarben) – wenig Zeichenaufrufe, auch auf dem Handy
    const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.45, metalness: 0.25 });
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), p = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1);
    const build = (type, c) => {
      const parts = [];
      const add = (geo, hex, x, y, z, rx = 0, ry = 0, rz = 0) => {
        e.set(rx, ry, rz); q.setFromEuler(e);
        geo.applyMatrix4(m4.compose(p.set(x, y, z), q, one));
        const cc = col(hex), n = geo.attributes.position.count, arr = new Float32Array(n * 3);
        for (let i = 0; i < n; i++) { arr[i * 3] = cc.r; arr[i * 3 + 1] = cc.g; arr[i * 3 + 2] = cc.b; }
        geo.setAttribute('color', new THREE.BufferAttribute(arr, 3));
        parts.push(geo);
      };
      const box = (hex, w, h, d, x, y, z, rx, ry, rz) => add(new THREE.BoxGeometry(w, h, d), hex, x, y, z, rx, ry, rz);
      const GL = 0x1d2830, BK = 0x141414, LF = 0xfff6dc, LR = 0xb01810;
      const wheels = (xs, w, r = 0.33) => {
        for (const x of xs) for (const z of [w, -w]) add(new THREE.CylinderGeometry(r, r, 0.24, 10), BK, x, r, z, Math.PI / 2, 0, 0);
      };
      let len;
      if (type === 'car') {
        len = 4.6;
        box(c, 4.6, 0.72, 1.8, 0, 0.66, 0);
        box(c, 2.5, 0.6, 1.66, -0.25, 1.3, 0);
        box(GL, 2.3, 0.5, 1.7, -0.25, 1.32, 0);
        box(GL, 0.1, 0.48, 1.56, 1.02, 1.28, 0, 0, 0, 0.55);
        box(LF, 0.05, 0.14, 0.4, 2.31, 0.78, 0.62); box(LF, 0.05, 0.14, 0.4, 2.31, 0.78, -0.62);
        box(LR, 0.05, 0.14, 0.4, -2.31, 0.82, 0.62); box(LR, 0.05, 0.14, 0.4, -2.31, 0.82, -0.62);
        wheels([1.45, -1.4], 0.8);
      } else if (type === 'van') {
        len = 5.9;
        box(c, 5.9, 2.1, 2.0, 0, 1.4, 0);
        box(GL, 0.08, 0.7, 1.8, 2.96, 1.85, 0);
        box(GL, 1.0, 0.55, 2.04, 2.2, 1.9, 0);
        box(LF, 0.05, 0.16, 0.35, 2.96, 0.9, 0.75); box(LF, 0.05, 0.16, 0.35, 2.96, 0.9, -0.75);
        box(LR, 0.05, 0.3, 0.2, -2.96, 1.0, 0.85); box(LR, 0.05, 0.3, 0.2, -2.96, 1.0, -0.85);
        wheels([2.0, -1.8], 0.9, 0.36);
      } else {
        len = 16.5;
        box(c, 2.3, 2.6, 2.45, 7.0, 1.95, 0);
        box(GL, 0.08, 1.0, 2.2, 8.16, 2.5, 0);
        box(0x2d2d2d, 2.3, 0.4, 2.45, 7.0, 0.55, 0);
        box(LF, 0.05, 0.16, 0.35, 8.16, 0.75, 0.9); box(LF, 0.05, 0.16, 0.35, 8.16, 0.75, -0.9);
        box(R() < 0.5 ? 0xe9e9e4 : CAR_COLORS[(R() * CAR_COLORS.length) | 0], 13.4, 2.9, 2.5, -1.1, 2.45, 0);
        box(0x2d2d2d, 13.4, 0.3, 2.3, -1.1, 0.85, 0);
        box(LR, 0.05, 0.2, 0.3, -7.82, 0.9, 1.0); box(LR, 0.05, 0.2, 0.3, -7.82, 0.9, -1.0);
        wheels([7.2, 3.2, -4.6, -5.8, -7.0], 1.05, 0.5);
      }
      const g = new THREE.Mesh(mergeGeometries(parts), mat);
      g.castShadow = true;
      this.world.scene.add(g);
      return { g, len };
    };
    for (const lane of AB.lanes) {
      const slow = lane.z === -7.0 || lane.z === -10.0; // rechter Fahrstreifen: Lkw
      let x = -LOOP / 2 + R() * 60;
      while (x < LOOP / 2 - 20) {
        const r = R();
        const type = slow ? (r < 0.55 ? 'truck' : r < 0.75 ? 'van' : 'car') : r < 0.15 ? 'van' : 'car';
        const c = type === 'truck' ? [0xe9e9e4, 0x1d3f7a, 0x8b0f14, 0x2e3438][(R() * 4) | 0] : CAR_COLORS[(R() * CAR_COLORS.length) | 0];
        const o = build(type, c);
        const v = (type === 'truck' ? 22 : 24 + R() * 3) * (slow ? 0.9 : 1); // ca. 80 km/h im Baufeld
        const car = { ...o, lane, x, v, vT: v };
        car.g.position.set(x, 0, lane.z + (R() - 0.5) * 0.3);
        car.g.rotation.y = lane.dir > 0 ? 0 : Math.PI;
        this.cars.push(car);
        x += o.len + 40 + R() * 150;
      }
    }
    // pro Fahrstreifen sortiert (für Abstandshaltung)
    this.byLane = AB.lanes.map((l) => this.cars.filter((c) => c.lane === l));
  }
  update(dt) {
    for (const list of this.byLane) {
      const n = list.length;
      for (let i = 0; i < n; i++) {
        const c = list[i];
        const dir = c.lane.dir;
        // Vorausfahrzeug: nächstes in Fahrtrichtung
        let gap = 1e9;
        for (let k = 0; k < n; k++) {
          if (k === i) continue;
          let d = (list[k].x - c.x) * dir;
          if (d < 0) d += LOOP;
          d -= (list[k].len + c.len) / 2;
          if (d < gap) gap = d;
        }
        const want = gap < 25 ? Math.max(0, c.vT * (gap - 8) / 17) : c.vT;
        c.v += clamp(want - c.v, -6 * dt, 2 * dt);
        c.x += c.v * dir * dt;
        if (c.x > LOOP / 2) c.x -= LOOP;
        if (c.x < -LOOP / 2) c.x += LOOP;
        c.g.position.x = c.x;
      }
    }
  }
}

// ---------------- Aufgaben ----------------
export class AutobahnTasks {
  constructor(world) {
    this.world = world;
    this.i = 0;
    this.t = 0;
    this.val = 0;
  }
  measure() {
    const T = this.world.terrain;
    const W = AB.work, B = AB.breakRect;
    if (this.i === 0) return T.paveStats(-31, W.z0, 31, W.z1).milled + T.paveStats(-31, W.z0, 31, W.z1).fresh;
    if (this.i === 1) return T.paveStats(B.x0, B.z0, B.x1, B.z1).broken;
    if (this.i === 2) return T.paveStats(-31, W.z0, 31, W.z1).fresh;
    return 0;
  }
  update(dt) {
    this.t -= dt;
    if (this.t > 0 || this.i > 2) return;
    this.t = 0.5;
    this.val = this.measure();
    const goal = [AB.goals.mill, AB.goals.brk, AB.goals.pave][this.i];
    if (this.val >= goal) {
      const msg = [
        'Fräsen erledigt! Jetzt die gelb markierte Schadstelle auf dem Standstreifen mit dem Hammer-Bagger aufbrechen.',
        'Schadstelle aufgebrochen! Jetzt neue Decke: Kipper 2 rückwärts an den Fertiger, abkippen, einbauen und mit der Walze verdichten.',
        'Neue Deckschicht fertig gewalzt – der Abschnitt kann wieder für den Verkehr freigegeben werden!',
      ][this.i];
      this.world.ui.toast(msg, 'ok');
      this.world.audio.shot('clank', 0.6, 0.1);
      this.i++;
      this.val = this.i <= 2 ? this.measure() : 0;
    }
  }
  status() {
    const v = this.val;
    switch (this.i) {
      case 0:
        return { title: 'Aufgabe 1/3 · Alte Deckschicht abfräsen', detail: `${v.toFixed(0)} / ${AB.goals.mill} m² gefräst – Fräse fährt, Kipper davor fängt das Fräsgut`, prog: v / AB.goals.mill };
      case 1:
        return { title: 'Aufgabe 2/3 · Schadstelle aufbrechen', detail: `${v.toFixed(1)} / ${AB.goals.brk} m² aufgebrochen – Hammer-Bagger, gelb markierte Fläche am Standstreifen`, prog: v / AB.goals.brk };
      case 2:
        return { title: 'Aufgabe 3/3 · Neue Deckschicht einbauen', detail: `${v.toFixed(0)} / ${AB.goals.pave} m² fertig gewalzt – Kipper 2 → Fertiger → Walze mit Vibration`, prog: v / AB.goals.pave };
      default:
        return { title: 'Abschnitt fertig', detail: 'Alle Aufgaben erledigt. Weiter fräsen und asphaltieren nach Lust und Laune.', prog: 1 };
    }
  }
  serialize() {
    return { i: this.i };
  }
  deserialize(d) {
    this.i = (d && d.i) || 0;
    this.t = 0;
  }
}

// Umgebung animieren (Verkehr, Windräder, Warnleuchten)
export function updateAmbient(world, dt) {
  if (world.traffic) world.traffic.update(dt);
  if (world.rotors) for (const r of world.rotors) r.rotation.z -= dt * 1.4;
  if (world.warnLights) {
    world.warnT = (world.warnT || 0) + dt;
    const on = world.warnT % 1 < 0.5;
    for (let i = 0; i < world.warnLights.length; i++) world.warnLights[i].material.emissiveIntensity = on === (i % 2 === 0) ? 2.5 : 0.1;
  }
}
