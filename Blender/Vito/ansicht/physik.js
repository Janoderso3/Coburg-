// Fahrphysik nach den Angaben der .bus-Datei: Längsdynamik mit einzelnen Rädern, einfache Querdynamik, Federn. Einheiten wie OMSI (t, kN/m, Nm, N).
const G = 9.81;

export class Physik {
  constructor(bus) {
    this.b = bus; const A = bus.achsen; this.m0 = bus.masse * 1000; this.lx = A[0].lang - A[1].lang; this.a = A[0].lang; this.c = -A[1].lang; this.r = A[0].rad / 2; this.h = bus.schwerpunkt;
    this.x = 0; this.y = 0; this.z = 0; this.kurs = 0; this.v = 0; this.quer = 0; this.gier = 0; this.steig = 0; this.wank = 0; this.nick = 0; this.lenk = 0; this.lenkSoll = 0;
    this.w = [0, 0, 0, 0]; this.dreh = [0, 0, 0, 0]; this.feder = [0, 0, 0, 0]; this.ax = 0; this.ay = 0; this.weg = 0; this.reib = .78; this.rutscht = 0; this.traeg = 1.25;
  }
  // Skriptwerte: M_Wheel in Nm (beide Hinterräder), F[4] Bremskraft je Rad in N (VL, VR, HL, HR)
  schritt(dt, M, F, fahrgaeste, lenkung) {
    const n = Math.max(1, Math.ceil(dt / .0045)), h = dt / n;
    this.m = this.m0 + fahrgaeste * 75; this.lenkSoll = lenkung;
    for (let i = 0; i < n; i++) this.teil(h, M, F);
  }
  teil(h, M, F) {
    const m = this.m, L = this.lx, maxLenk = Math.atan(this.b.wende * L), tempo = Math.abs(this.v); const dl = this.lenkSoll * maxLenk - this.lenk; this.lenk += Math.sign(dl) * Math.min(Math.abs(dl), h * 1.1);
    // Radlasten aus Schwerpunkt, Beschleunigung und Kurve
    const Nv = m * G * this.c / L - m * this.ax * this.h / L, Nh = m * G * this.a / L + m * this.ax * this.h / L, qu = m * this.ay * this.h / 1.62 * .5, N = [Nv / 2 + qu, Nv / 2 - qu, Nh / 2 + qu, Nh / 2 - qu].map(x => Math.max(x, 0));
    let Fx = 0; const roll = this.b.rollwiderstand;
    for (let i = 0; i < 4; i++) {
      const antrieb = i > 1 ? M / 2 / this.r : 0, grenze = this.reib * N[i], vr = this.w[i] * this.r, schlupf = vr - this.v; let k;
      // Rad: haftet es, geht die Kraft durch; sonst gleitet es mit der Reibgrenze
      const brems = Math.min(Math.abs(F[i]), 60000), will = antrieb - Math.sign(Math.abs(this.v) > .02 ? this.v : antrieb) * Math.min(brems, Math.abs(this.v) > .02 ? brems : Math.abs(antrieb));
      if (Math.abs(will) <= grenze && Math.abs(schlupf) < .25) { k = will; this.w[i] = this.v / this.r; }
      else {
        k = Math.sign(Math.abs(schlupf) > .02 ? schlupf : will) * grenze; const Mr = antrieb * this.r - k * this.r - Math.sign(this.w[i] || antrieb) * brems * this.r; const vor = this.w[i]; this.w[i] += Mr / this.traeg * h;
        if (vor * this.w[i] < 0 && brems > Math.abs(antrieb)) this.w[i] = 0; const s2 = this.w[i] * this.r - this.v; if (s2 * schlupf < 0) this.w[i] = this.v / this.r;
      }
      Fx += k; this.dreh[i] += this.w[i] * h;
    }
    Fx -= Math.sign(this.v) * Math.min(roll, Math.abs(this.v) * 4000); const Fg = -m * G * Math.sin(Math.atan(this.steig)); const halt = F[0] + F[1] + F[2] + F[3] + roll;
    if (Math.abs(this.v) < .03 && Math.abs(M / this.r + Fg) < halt) { this.v = 0; this.ax += (0 - this.ax) * Math.min(h * 14, 1); for (let i = 0; i < 4; i++) this.w[i] = 0; }
    else { const alt = this.v; this.v += (Fx + Fg) / m * h; if (alt * this.v < 0 && Math.abs(M / this.r + Fg) < halt) this.v = 0; this.ax += ((this.v - alt) / h - this.ax) * Math.min(h * 14, 1); }
    // Kurvenfahrt: der Wagen folgt den Vorderrädern, bis die Reibung nicht reicht
    let g = this.v * Math.tan(this.lenk) / L; const ay = this.v * g, gr = this.reib * G * .94; if (Math.abs(ay) > gr) { g *= gr / Math.abs(ay); this.rutscht = 1; } else this.rutscht = Math.max(this.rutscht - h * 3, 0);
    this.gier += (g - this.gier) * Math.min(h * 9, 1); this.ay = this.v * this.gier; this.kurs += this.gier * h;
    // Drehpunkt an der Hinterachse: Lage der Mitte zwischen den Achsen
    const vq = this.gier * this.c, s = Math.sin(this.kurs), c = Math.cos(this.kurs); this.x += (this.v * s + vq * c) * h; this.y += (this.v * c - vq * s) * h; this.weg += Math.abs(this.v) * h;
    // Federn: Einfederung je Rad (Feder und Dämpfer gegen den Aufbau, stark gedämpft)
    const A = this.b.achsen; for (let i = 0; i < 4; i++) { const a = A[i >> 1], ziel = Math.min(N[i], a.maxkraft * 1000) / (a.feder * 1000); this.feder[i] += (ziel - this.feder[i]) * Math.min(h * 9, 1); }
  }
  // Lage des Aufbaus: Höhe des Modellnullpunkts, Nicken, Wanken (rad)
  lage() { const f = this.feder, v = (f[0] + f[1]) / 2, h = (f[2] + f[3]) / 2, l = (f[0] + f[2]) / 2, r = (f[1] + f[3]) / 2; return { hub: -(v * this.c + h * this.a) / this.lx, nick: (h - v) / this.lx, wank: (r - l) / 1.62 }; }
}
