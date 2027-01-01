// Echte Spiegelbilder. Ein gewölbtes Glas zeigt die Welt so, als läge das Auge verkleinert dicht hinter ihm: Auge an der Glasebene spiegeln, zum Glas heranziehen
// (Abstand 1 / (1/f + 1/d), Brennweite f = halber Wölbungsradius) und von dort durch das Glas wie durch ein Fenster schauen.
import * as T from 'three';

const V = ([a, b, c]) => new T.Vector3(a, c, -b), BILD = { spiegelglas: 384, spiegelglas_weit: 288 };
export class Spiegel {
  constructor(R, szene) { this.R = R; this.szene = szene; this.glaeser = []; this.dran = 0; this.k = new T.PerspectiveCamera(); this.k.matrixAutoUpdate = false; this.kegel = new T.Frustum(); this.M = new T.Matrix4(); }
  // knoten: Teil mit der Angabe „spiegel“ (Mitte, Achsen nach rechts und oben, Breite, Höhe, Wölbungsradius je Glas); ohne = Teile, die in diesem Spiegel nicht gezeichnet werden
  dazu(knoten, ersatz, ohne = []) {
    for (const g of JSON.parse(knoten.userData.spiegel)) {
      let netz = null; knoten.updateWorldMatrix(true, true); knoten.traverse(o => { if (o.isMesh && o.material.name === g.stoff) netz = o; }); if (!netz) continue;
      const lang = BILD[g.stoff] * (g.b > .3 ? 1.5 : 1), k = lang / Math.max(g.b, g.h), ziel = new T.WebGLRenderTarget(Math.round(g.b * k), Math.round(g.h * k), { type: T.HalfFloatType, samples: 4, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter }); ziel.texture.anisotropy = 4;
      const q = { knoten, netz, ziel, ohne, m: V(g.mitte), x: V(g.x), y: V(g.y), b: g.b, h: g.h, r: g.r, blank: ersatz, bild: new T.MeshBasicMaterial({ name: g.stoff, map: ziel.texture, color: 0xe3e6e6, fog: false }) };
      this.koordinaten(q); this.glaeser.push(q);
    }
  }
  koordinaten(q) {                                                       // Bildkoordinaten aus der Lage auf dem Glas; seitenverkehrt, zum Rand hin gestaucht wie bei einer Kugelkappe
    const g = q.netz.geometry, P = g.attributes.position, u = new Float32Array(P.count * 2), m = new T.Matrix4().copy(q.knoten.matrixWorld).invert().multiply(q.netz.matrixWorld), p = new T.Vector3(), s = Math.min(.95, Math.hypot(q.b, q.h) / 2 / q.r), rand = Math.tan(Math.min(1.4, 2 * Math.asin(s)));
    for (let i = 0; i < P.count; i++) { p.fromBufferAttribute(P, i).applyMatrix4(m).sub(q.m); const a = p.dot(q.x) / q.b * 2, b = p.dot(q.y) / q.h * 2, l = Math.hypot(p.dot(q.x), p.dot(q.y)) / Math.hypot(q.b, q.h) * 2, f = l > 1e-4 ? Math.tan(Math.min(1.4, 2 * Math.asin(Math.min(1, l * s)))) / rand / l : 2 * s / rand; u[i * 2] = .5 - a * f / 2; u[i * 2 + 1] = .5 + b * f / 2; }
    g.setAttribute('uv', new T.BufferAttribute(u, 2));
  }
  an(ja) { if (ja === this.aktiv) return; this.aktiv = ja; for (const g of this.glaeser) { g.netz.material = ja ? g.bild : g.blank; g.frisch = false; } }
  lage(g) { g.knoten.updateWorldMatrix(true, false); const M = g.knoten.matrixWorld; g.c = g.m.clone().applyMatrix4(M); g.X = g.x.clone().transformDirection(M); g.Y = g.y.clone().transformDirection(M); g.n = g.X.clone().cross(g.Y); }
  male(g, auge) {
    this.lage(g); const e = auge.clone().sub(g.c), d = e.dot(g.n); if (d < .05) return; const h = 1 / (2 / g.r + 1 / d), q = e.addScaledVector(g.n, -2 * d).multiplyScalar(h / d), a = q.dot(g.X), b = q.dot(g.Y), nah = h + .006, k = nah / h, K = this.k;
    K.matrixWorld.makeBasis(g.X.clone().negate(), g.Y, g.n.clone().negate()).setPosition(q.add(g.c)); K.matrixWorldInverse.copy(K.matrixWorld).invert(); K.matrixWorldAutoUpdate = false; K.near = nah; K.far = 320; K.projectionMatrix.makePerspective((a - g.b / 2) * k, (a + g.b / 2) * k, (g.h / 2 - b) * k, (-g.h / 2 - b) * k, nah, 320); K.projectionMatrixInverse.copy(K.projectionMatrix).invert();
    const R = this.R, war = R.getRenderTarget(), weg = [g.netz, ...g.ohne].filter(o => o.visible); for (const o of weg) o.visible = false; R.setRenderTarget(g.ziel); R.render(this.szene, K); R.setRenderTarget(war); for (const o of weg) o.visible = true; g.frisch = true;
  }
  // Je Bild ein Glas erneuern, und nur solche, die gerade zu sehen sind; alle = sofort alle sichtbaren
  zeichne(kamera, alle = false, immer = false) {
    if (!this.aktiv) return false; this.kegel.setFromProjectionMatrix(this.M.multiplyMatrices(kamera.projectionMatrix, kamera.matrixWorldInverse)); const auge = kamera.getWorldPosition(new T.Vector3()), K = new T.Sphere(); let offen = false;
    for (let i = 0, n = this.glaeser.length, j = this.dran; i < n; i++) { const g = this.glaeser[(j + i) % n]; this.lage(g); K.set(g.c, Math.hypot(g.b, g.h) / 2); if (!immer && !this.kegel.intersectsSphere(K)) { g.frisch = false; continue; } if (!alle && offen) continue; this.male(g, auge); this.dran = (j + i + 1) % n; offen = true; }
    return offen;
  }
}
