// Fließendes Wasser: Flachwasser-Simulation mit „virtuellen Rohren“ auf einem 0,5-m-Raster.
// Das Wasser folgt dem Gelände: Gräben laufen voll, Dämme stauen, Senken werden zu Teichen.
// Am Kartenrand halten Zu- und Abfluss den Wasserspiegel (Fluss läuft weiter).
// Schnell strömendes Wasser spült lose Erde fort und lagert sie im ruhigen Wasser wieder ab;
// Kies ist schwer und bleibt liegen.
import { clamp, packBytes, unpackBytes } from './util.js';
import { MAT } from './terrain.js';

const G = 9.81;
export const WATER_DT = 1 / 40; // fester Zeitschritt
const ERODE_DT = 0.1;

export class WaterSim {
  // levelFn(x, z) → Wasserspiegel zu Beginn oder null
  constructor(terrain, levelFn, cell = 0.5) {
    this.T = terrain;
    this.c = cell;
    this.half = terrain.half;
    this.stride = Math.round(cell / terrain.cell);
    const n = (this.n = Math.round(terrain.size / cell) + 1);
    const N = n * n;
    this.b = new Float32Array(N);
    this.d = new Float32Array(N);
    this.fL = new Float32Array(N);
    this.fR = new Float32Array(N);
    this.fT = new Float32Array(N);
    this.fB = new Float32Array(N);
    this.vx = new Float32Array(N);
    this.vz = new Float32Array(N);
    this.sed = new Float32Array(N); // schwebende Erde (m Bodenhöhe je Zelle)
    this.sed2 = new Float32Array(N);
    this.moist = new Float32Array(N); // Nässe des Bodens 0..1 (Ufer, überflutete Stellen)
    this.sedTotal = 0;
    // Kacheln (16×16 Zellen): gerechnet wird nur, wo Wasser ist, und eine Kachel drumherum
    const TS = (this.TS = 16), tn = (this.tn = Math.ceil(n / TS));
    this.wetT = new Uint8Array(tn * tn); // Kachel hat Wasser
    this.moistT = new Uint8Array(tn * tn); // Kachel hat nassen Boden
    this.actL = new Int32Array(tn * tn); // aktive Kacheln (Liste)
    this.actN = 0;
    this._mark = new Uint8Array(tn * tn);
    this.readGround(false);
    const fixed = [];
    this.fixLv = [];
    for (let j = 0; j < n; j++) {
      for (let i = 0; i < n; i++) {
        const k = j * n + i;
        const lv = levelFn(this.x(i), this.x(j));
        if (lv === null || lv <= this.b[k]) continue;
        this.d[k] = lv - this.b[k];
        // Randzellen mit Wasser: Zu- bzw. Abfluss mit festem Spiegel
        if (i === 0 || j === 0 || i === n - 1 || j === n - 1) { fixed.push(k); this.fixLv.push(lv); }
      }
    }
    this.fixed = fixed;
    this.rescan();
    this.srcK = [];
    this.srcQ = [];
    this.srcLv = [];
    this.acc = 0;
    this.erT = 0;
    // Vorlauf mit festen Spiegeln: Strömung stellt sich ein, dabei Zuflussmenge messen
    const net = new Float64Array(fixed.length);
    const PRE = 600, AVG = 150;
    for (let s = 0; s < PRE; s++) {
      this.step(WATER_DT);
      if (s >= PRE - AVG) {
        for (let q = 0; q < fixed.length; q++) net[q] += this.netOut(fixed[q]) / AVG;
      }
    }
    // Zufluss: liefert eine feste Wassermenge (staut sich hinter Dämmen auf),
    // Abfluss: hält den Spiegel (das Wasser läuft aus der Karte)
    const sinkK = [], sinkLv = [];
    for (let q = 0; q < fixed.length; q++) {
      if (net[q] > 1e-4) { this.srcK.push(fixed[q]); this.srcQ.push(net[q]); this.srcLv.push(this.fixLv[q]); }
      else { sinkK.push(fixed[q]); sinkLv.push(this.fixLv[q]); }
    }
    this.fixed = sinkK;
    this.fixLv = sinkLv;
    // übrige Randzellen: Hochwasser läuft über den Kartenrand ab
    const special = new Set([...sinkK, ...this.srcK]);
    this.rim = [];
    for (let i = 0; i < n; i++) {
      for (const k of [i, (n - 1) * n + i, i * n, i * n + n - 1]) if (!special.has(k)) this.rim.push(k);
    }
    this.inflow = this.srcQ.reduce((a, b) => a + b, 0);
    for (let q = 0; q < 8; q++) this.wetten(0);
  }

  // Nässe: unter Wasser 1, am Ufer nach außen abnehmend, trocknet langsam ab
  wetten(dt) {
    const n = this.n, d = this.d, m = this.moist, TS = this.TS, tn = this.tn;
    const dry = dt * 0.004;
    // Kacheln mit Wasser oder nassem Boden und ihre Nachbarn
    const mk = this._mark;
    mk.fill(0);
    for (let q = 0; q < tn * tn; q++) {
      if (!this.wetT[q] && !this.moistT[q]) continue;
      const ti = q % tn, tj = (q / tn) | 0;
      for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) {
        const x = ti + a, y = tj + b;
        if (x >= 0 && y >= 0 && x < tn && y < tn) mk[y * tn + x] = 1;
      }
    }
    for (let q = 0; q < tn * tn; q++) {
      if (!mk[q]) continue;
      const i0 = (q % tn) * TS, j0 = ((q / tn) | 0) * TS, i1 = Math.min(n, i0 + TS), j1 = Math.min(n, j0 + TS);
      let any = 0;
      for (let j = j0; j < j1; j++) {
        for (let i = i0; i < i1; i++) {
          const k = j * n + i;
          if (d[k] > 0.02) { m[k] = 1; any = 1; continue; }
          let nb = 0;
          if (i > 0 && m[k - 1] > nb) nb = m[k - 1];
          if (i < n - 1 && m[k + 1] > nb) nb = m[k + 1];
          if (j > 0 && m[k - n] > nb) nb = m[k - n];
          if (j < n - 1 && m[k + n] > nb) nb = m[k + n];
          let v = Math.max(nb * 0.8, m[k] - dry);
          if (v < 0.01) v = 0; else any = 1;
          m[k] = v;
        }
      }
      this.moistT[q] = any;
    }
  }

  // Kachel-Flags komplett neu bestimmen (Start, Spielstand geladen)
  rescan() {
    const n = this.n, d = this.d, TS = this.TS, tn = this.tn;
    this.wetT.fill(0);
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) if (d[j * n + i] > 0) this.wetT[((j / TS) | 0) * tn + ((i / TS) | 0)] = 1;
    this._activate();
  }

  // aktive Kacheln = Kacheln mit Wasser und ihre Nachbarn (Wasser fließt je Schritt höchstens eine Zelle weit)
  _activate() {
    const tn = this.tn, w = this.wetT, L = this.actL;
    let c = 0;
    for (let tj = 0; tj < tn; tj++) {
      for (let ti = 0; ti < tn; ti++) {
        let on = 0;
        for (let b = -1; b <= 1 && !on; b++) {
          const y = tj + b;
          if (y < 0 || y >= tn) continue;
          for (let a = -1; a <= 1; a++) {
            const x = ti + a;
            if (x >= 0 && x < tn && w[y * tn + x]) { on = 1; break; }
          }
        }
        if (on) L[c++] = tj * tn + ti;
      }
    }
    this.actN = c;
  }

  // Hat ein Zellbereich (Rasterindizes) irgendwo Wasser? (über die Kacheln, schnell)
  anyWet(i0, j0, i1, j1) {
    const TS = this.TS, tn = this.tn;
    for (let tj = Math.max(0, (j0 / TS) | 0); tj <= Math.min(tn - 1, (j1 / TS) | 0); tj++) {
      for (let ti = Math.max(0, (i0 / TS) | 0); ti <= Math.min(tn - 1, (i1 / TS) | 0); ti++) if (this.wetT[tj * tn + ti]) return true;
    }
    return false;
  }

  // Netto-Abfluss einer Zelle in die Nachbarn (m³/s)
  netOut(k) {
    const n = this.n, i = k % n, j = (k / n) | 0;
    const inL = i > 0 ? this.fR[k - 1] : 0, inR = i < n - 1 ? this.fL[k + 1] : 0;
    const inT = j > 0 ? this.fB[k - n] : 0, inB = j < n - 1 ? this.fT[k + n] : 0;
    return this.fL[k] + this.fR[k] + this.fT[k] + this.fB[k] - inL - inR - inT - inB;
  }

  x(i) {
    return i * this.c - this.half;
  }

  // Geländehöhe übernehmen. Ändert sich der Boden unter Wasser (Erde hineingekippt,
  // Loch gebaggert), bleibt der Wasserspiegel stehen statt mit angehoben zu werden.
  readGround(keepLevel = true) {
    const T = this.T, V = T.V, st = this.stride, n = this.n, b = this.b, d = this.d, h = T.h;
    const rd = (i0, j0, i1, j1) => {
      for (let j = j0; j < j1; j++) {
        const row = j * st * V;
        for (let i = i0; i < i1; i++) {
          const k = j * n + i, nb = h[row + i * st];
          if (keepLevel && d[k] > 0) d[k] = Math.max(0, d[k] + b[k] - nb);
          b[k] = nb;
        }
      }
    };
    if (!keepLevel || !this.actL) { rd(0, 0, n, n); return; }
    // nur aktive Kacheln (mit einer Zelle Rand für die Nachbarhöhen)
    const TS = this.TS, tn = this.tn, L = this.actL;
    for (let q = 0; q < this.actN; q++) {
      const t = L[q], i0 = (t % tn) * TS, j0 = ((t / tn) | 0) * TS;
      rd(Math.max(0, i0 - 1), Math.max(0, j0 - 1), Math.min(n, i0 + TS + 1), Math.min(n, j0 + TS + 1));
    }
  }

  update(dt) {
    this.acc = Math.min(this.acc + dt, WATER_DT * 3);
    let stepped = false;
    while (this.acc >= WATER_DT) {
      this.acc -= WATER_DT;
      this.readGround();
      this.step(WATER_DT);
      stepped = true;
    }
    this.erT += dt;
    if (this.erT >= ERODE_DT) {
      this.erode(this.erT);
      this.wetten(this.erT);
      this.erT = 0;
    }
    return stepped;
  }

  step(dt) {
    const { n, b, d, fL, fR, fT, fB, vx, vz } = this;
    const c = this.c, area = c * c;
    const K = dt * G * c;
    const TS = this.TS, tn = this.tn, L = this.actL, NA = this.actN, wetT = this.wetT;
    for (let q = 0; q < NA; q++) {
     const t = L[q], ti0 = (t % tn) * TS, tj0 = ((t / tn) | 0) * TS, ti1 = Math.min(n, ti0 + TS), tj1 = Math.min(n, tj0 + TS);
     for (let j = tj0; j < tj1; j++) {
      for (let i = ti0; i < ti1; i++) {
        const k = j * n + i;
        const dk = d[k];
        if (dk <= 0) { fL[k] = fR[k] = fT[k] = fB[k] = 0; continue; }
        const H = b[k] + dk;
        // Reibung an der Sohle (stärker in flachem, schnellem Wasser)
        const sp = Math.abs(vx[k]) + Math.abs(vz[k]);
        const fr = 1 / (1 + dt * (0.025 + (0.035 * sp) / Math.max(dk, 0.04)));
        let l = 0, r = 0, t = 0, o = 0;
        if (i > 0) l = Math.max(0, (fL[k] + K * (H - b[k - 1] - d[k - 1])) * fr);
        if (i < n - 1) r = Math.max(0, (fR[k] + K * (H - b[k + 1] - d[k + 1])) * fr);
        if (j > 0) t = Math.max(0, (fT[k] + K * (H - b[k - n] - d[k - n])) * fr);
        if (j < n - 1) o = Math.max(0, (fB[k] + K * (H - b[k + n] - d[k + n])) * fr);
        const sum = l + r + t + o;
        if (sum > 0) {
          const s = Math.min(1, (dk * area) / (sum * dt));
          l *= s; r *= s; t *= s; o *= s;
        }
        fL[k] = l; fR[k] = r; fT[k] = t; fB[k] = o;
      }
     }
    }
    for (let q = 0; q < NA; q++) {
     const t = L[q], ti0 = (t % tn) * TS, tj0 = ((t / tn) | 0) * TS, ti1 = Math.min(n, ti0 + TS), tj1 = Math.min(n, tj0 + TS);
     let wet = 0;
     for (let j = tj0; j < tj1; j++) {
      for (let i = ti0; i < ti1; i++) {
        const k = j * n + i;
        const inL = i > 0 ? fR[k - 1] : 0, inR = i < n - 1 ? fL[k + 1] : 0;
        const inT = j > 0 ? fB[k - n] : 0, inB = j < n - 1 ? fT[k + n] : 0;
        const d0 = d[k];
        if (d0 <= 0 && inL + inR + inT + inB === 0) {
          // trocken und kein Zufluss: nichts zu tun (häufigster Fall auf großen Karten)
          if (vx[k] !== 0 || vz[k] !== 0) vx[k] = vz[k] = 0;
          continue;
        }
        let d1 = d0 + (dt * (inL + inR + inT + inB - fL[k] - fR[k] - fT[k] - fB[k])) / area;
        if (d1 < 0.012) d1 = Math.max(0, d1 - dt * 0.004); // dünner Film versickert
        const dm = Math.max(0.05, (d0 + d1) * 0.5);
        vx[k] = clamp((inL - fL[k] + fR[k] - inR) * 0.5 / (c * dm), -3, 3);
        vz[k] = clamp((inT - fT[k] + fB[k] - inB) * 0.5 / (c * dm), -3, 3);
        d[k] = d1;
        if (d1 > 0) wet = 1;
      }
     }
     wetT[t] = wet;
    }
    for (let q = 0; q < this.fixed.length; q++) {
      const k = this.fixed[q];
      d[k] = Math.max(0, this.fixLv[q] - b[k]);
    }
    for (let q = 0; q < this.srcK.length; q++) {
      const k = this.srcK[q];
      d[k] += (dt * this.srcQ[q]) / area;
      // völlig zugeschüttet: nicht endlos aufstauen
      const top = this.srcLv[q] + 1.5;
      if (b[k] + d[k] > top) d[k] = Math.max(0, top - b[k]);
    }
    if (this.rim) {
      for (let q = 0; q < this.rim.length; q++) {
        const k = this.rim[q], dk = d[k];
        if (dk > 0) d[k] = Math.max(0, dk - (dt * Math.sqrt(G * dk) * dk) / c);
      }
    }
    // Zu- und Abflüsse sind immer nass
    for (const arr of [this.fixed, this.srcK]) {
      for (let q = 0; q < arr.length; q++) {
        const k = arr[q];
        if (d[k] > 0) wetT[((((k / n) | 0) / TS) | 0) * tn + (((k % n) / TS) | 0)] = 1;
      }
    }
    this._activate();
  }

  // Maschine oder Löffel schiebt Wasser vor sich her (Bugwelle, Sog dahinter)
  push(cx, cz, hw, hl, yaw, ux, uz, strength = 0.4) {
    const n = this.n, c = this.c, d = this.d;
    const r = Math.hypot(hw, hl);
    const i0 = Math.max(0, Math.floor((cx - r + this.half) / c)), i1 = Math.min(n - 1, Math.ceil((cx + r + this.half) / c));
    const j0 = Math.max(0, Math.floor((cz - r + this.half) / c)), j1 = Math.min(n - 1, Math.ceil((cz + r + this.half) / c));
    const cs = Math.cos(yaw), sn = Math.sin(yaw);
    let any = false;
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const k = j * n + i;
        if (d[k] < 0.04) continue;
        const dx = this.x(i) - cx, dz = this.x(j) - cz;
        const lx = dx * cs - dz * sn, lz = dx * sn + dz * cs;
        if (Math.abs(lx) > hw || Math.abs(lz) > hl) continue;
        // Fluss höchstens auf Schiebegeschwindigkeit anheben (nicht je Bild aufsummieren,
        // sonst schaukelt sich die Welle bis zur Grenzgeschwindigkeit auf)
        const q = c * Math.min(d[k], 0.8) * strength;
        if (ux > 0) this.fR[k] = Math.max(this.fR[k], ux * q); else this.fL[k] = Math.max(this.fL[k], -ux * q);
        if (uz > 0) this.fB[k] = Math.max(this.fB[k], uz * q); else this.fT[k] = Math.max(this.fT[k], -uz * q);
        any = true;
      }
    }
    return any;
  }

  // Lose Erde ausspülen, mit der Strömung tragen, im ruhigen Wasser absetzen
  erode(dt) {
    const T = this.T, V = T.V, st = this.stride, n = this.n;
    const { d, vx, vz, sed } = this;
    // berührte Stellen in 4-m-Kacheln sammeln (nicht ein Kasten über die ganze Karte)
    const TS = 16, tn = Math.ceil(V / TS);
    const tiles = this._tiles || (this._tiles = new Uint8Array(tn * tn));
    let anyT = false;
    const touch = (ti, tj) => {
      tiles[((tj / TS) | 0) * tn + ((ti / TS) | 0)] = 1;
      anyT = true;
    };
    let total = 0;
    const WS = this.TS, wn = this.tn, AL = this.actL;
    for (let q = 0; q < this.actN; q++) {
     const wt = AL[q], wi0 = (wt % wn) * WS, wj0 = ((wt / wn) | 0) * WS, wi1 = Math.min(n, wi0 + WS), wj1 = Math.min(n, wj0 + WS);
     for (let j = wj0; j < wj1; j++) {
      for (let i = wi0; i < wi1; i++) {
        const k = j * n + i;
        const dk = d[k];
        if (dk < 0.02) {
          // trockengefallen: mitgeführte Erde bleibt liegen
          if (sed[k] > 0) this._settle(i, j, sed[k], touch), (sed[k] = 0);
          continue;
        }
        const sp = Math.hypot(vx[k], vz[k]);
        const cap = 0.05 * sp;
        if (sp > 0.32 && sed[k] < cap) {
          for (let dj = 0; dj < st; dj++) {
            const tj = j * st + dj;
            if (tj >= V) continue;
            for (let di = 0; di < st; di++) {
              const ti = i * st + di;
              if (ti >= V) continue;
              const tk = tj * V + ti;
              const fl = T.fill[tk];
              if (fl < 0.002) continue;
              const m = T.fillMat[tk];
              // Kies und Schutt sind schwer: erst bei reißender Strömung
              const heavy = m === MAT.GRAVEL || m === MAT.RUBBLE || m === MAT.CONCRETE || m === MAT.ASPHALT;
              if (heavy && sp < 1.9) continue;
              if (m === MAT.HOTMIX) continue;
              // verdichteter Damm hält länger als frisch geschüttete Erde
              const e = Math.min(fl, (heavy ? 0.004 : 0.03) * (sp - 0.32) * dt * (1 - 0.75 * (T.dens[tk] / 255)));
              T.fill[tk] = fl - e;
              T.h[tk] -= e;
              if (T.fill[tk] < 0.001) T.fillMat[tk] = 0;
              sed[k] += e / (st * st);
              touch(ti, tj);
            }
          }
        } else if (sp < 0.22 && sed[k] > 0) {
          // Schwebstoff sinkt langsam ab: eine Trübungswolke hält sich einige Sekunden
          const dep = sed[k] * Math.min(1, dt * (sp < 0.08 ? 0.22 : 0.15));
          sed[k] -= dep;
          this._settle(i, j, dep, touch);
        }
        total += sed[k];
      }
     }
    }
    this.sedTotal = total;
    if (total > 1e-5) this._advect(dt);
    if (anyT) {
      for (let q = 0; q < tiles.length; q++) {
        if (!tiles[q]) continue;
        tiles[q] = 0;
        const i0 = (q % tn) * TS, j0 = ((q / tn) | 0) * TS, i1 = i0 + TS - 1, j1 = j0 + TS - 1;
        T.markDirty(Math.max(0, i0 - 1), Math.max(0, j0 - 1), Math.min(T.N, i1 + 1), Math.min(T.N, j1 + 1));
        T.markRelax(Math.max(0, i0 - 2), Math.max(0, j0 - 2), Math.min(T.N, i1 + 2), Math.min(T.N, j1 + 2));
      }
    }
  }

  _settle(i, j, dep, touch) {
    const T = this.T, V = T.V, st = this.stride;
    for (let dj = 0; dj < st; dj++) {
      const tj = j * st + dj;
      if (tj >= V) continue;
      for (let di = 0; di < st; di++) {
        const ti = i * st + di;
        if (ti >= V) continue;
        T._add(tj * V + ti, dep, MAT.SOIL);
        touch(ti, tj);
      }
    }
  }

  // Schwebstoff mit der Strömung verfrachten (semi-Lagrange)
  _advect(dt) {
    const n = this.n, c = this.c, { vx, vz, sed, sed2 } = this;
    const TS = this.TS, tn = this.tn, L = this.actL;
    // nur aktive Kacheln; Ergebnis zurückkopieren, damit kein veralteter Puffer übrig bleibt
    for (let q = 0; q < this.actN; q++) {
      const t = L[q], i0 = (t % tn) * TS, j0 = ((t / tn) | 0) * TS, i1 = Math.min(n, i0 + TS), j1 = Math.min(n, j0 + TS);
      for (let j = j0; j < j1; j++) {
        for (let i = i0; i < i1; i++) {
          const k = j * n + i;
          const fx = clamp(i - (vx[k] * dt) / c, 0, n - 1.001), fz = clamp(j - (vz[k] * dt) / c, 0, n - 1.001);
          const ia = Math.floor(fx), ja = Math.floor(fz), u = fx - ia, v = fz - ja;
          const a = ja * n + ia;
          sed2[k] = (sed[a] * (1 - u) + sed[a + 1] * u) * (1 - v) + (sed[a + n] * (1 - u) + sed[a + n + 1] * u) * v;
        }
      }
    }
    for (let q = 0; q < this.actN; q++) {
      const t = L[q], i0 = (t % tn) * TS, j0 = ((t / tn) | 0) * TS, i1 = Math.min(n, i0 + TS), j1 = Math.min(n, j0 + TS);
      for (let j = j0; j < j1; j++) for (let k = j * n + i0, e = j * n + i1; k < e; k++) sed[k] = sed2[k];
    }
  }

  idx(x, z) {
    const i = Math.round((x + this.half) / this.c), j = Math.round((z + this.half) / this.c);
    if (i < 0 || j < 0 || i >= this.n || j >= this.n) return -1;
    return j * this.n + i;
  }

  // Wasserspiegel (null = trocken)
  levelAt(x, z) {
    const k = this.idx(x, z);
    if (k < 0 || this.d[k] < 0.02) return null;
    return this.b[k] + this.d[k];
  }

  serialize() {
    const n = this.d.length, u = new Uint16Array(n);
    for (let k = 0; k < n; k++) u[k] = Math.min(65535, Math.round(this.d[k] * 1000));
    return { z: 1, n, d: packBytes(new Uint8Array(u.buffer)) };
  }

  deserialize(str) {
    if (!str) return;
    try {
      let u;
      if (typeof str === 'object') {
        if (str.n !== this.d.length) return;
        u = new Uint16Array(unpackBytes(str.d, str.n * 2).buffer);
      } else {
        const s = atob(str);
        if (s.length !== this.d.length * 2) return;
        const bytes = new Uint8Array(s.length);
        for (let i = 0; i < s.length; i++) bytes[i] = s.charCodeAt(i);
        u = new Uint16Array(bytes.buffer);
      }
      for (let k = 0; k < u.length; k++) this.d[k] = u[k] / 1000;
      this.fL.fill(0); this.fR.fill(0); this.fT.fill(0); this.fB.fill(0);
      this.vx.fill(0); this.vz.fill(0);
      this.sed.fill(0);
      this.readGround(false);
      this.rescan();
      this.moist.fill(0);
      this.moistT.fill(0);
      for (let q = 0; q < 8; q++) this.wetten(0);
    } catch (e) {
      // alter Spielstand: Wasser bleibt wie generiert
    }
  }
}
