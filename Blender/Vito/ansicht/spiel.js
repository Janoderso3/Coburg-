// Kleiner Nachbau der OMSI-2-Umgebung: liest eine .bus-Datei samt Skripten, stellt Systemvariablen und Systemmakros bereit und fährt den Wagen.
import { Skript, liesKonstanten } from './osc.js';
import { Physik } from './physik.js';

export const blockliste = text => { const z = text.replace(/\r/g, '').split('\n'), B = []; for (let i = 0; i < z.length; i++) if (/^\[.+\]$/.test(z[i])) { const w = []; let j = i + 1; while (j < z.length && !/^\[.+\]$/.test(z[j])) w.push(z[j++]); B.push([z[i].slice(1, -1), w]); } return B; };

export function liesBus(text) {
  const B = blockliste(text), eins = k => (B.find(b => b[0] === k) || [0, []])[1], zahl = k => parseFloat(eins(k)[0]), liste = k => { const w = eins(k), n = parseInt(w[0]); return w.slice(1, n + 1); }, bus = { achsen: [], kameras: [], mitfahrer: [], spiegel: [] };
  let a = null;
  for (const [k, w] of B) {
    if (k === 'newachse') { a = {}; bus.achsen.push(a); }
    const x = parseFloat(w[0]); const n = { achse_long: 'lang', achse_maxwidth: 'aussen', achse_minwidth: 'innen', achse_raddurchmesser: 'rad', achse_feder: 'feder', achse_maxforce: 'maxkraft', achse_daempfer: 'daempfer', achse_antrieb: 'antrieb', achse_inertia_inv: 'traeg' }[k]; if (n) a[n] = x;
    if (/^add_camera_(driver|pax|reflexion)$/.test(k)) ({ add_camera_driver: bus.kameras, add_camera_pax: bus.mitfahrer, add_camera_reflexion: bus.spiegel })[k].push(w.slice(0, 7).map(Number));
  }
  Object.assign(bus, { name: eins('friendlyname').slice(0, 3), masse: zahl('mass'), schwerpunkt: zahl('schwerpunkt'), rollwiderstand: zahl('rollwiderstand'), wende: zahl('inv_min_turnradius'), drehpunkt: zahl('rot_pnt_long'), modell: eins('model')[0], klang: eins('sound')[0], osc: liste('script'), varl: liste('varnamelist'), textl: liste('stringvarnamelist'), konst: liste('constfile') });
  return bus;
}

export function liesHof(text) {
  const h = { ziele: [], halte: [], routen: [], glob: [], zt: 0, zh: 0 };
  for (const [k, w] of blockliste(text)) {
    if (k === 'global_strings') h.glob = w.slice(1, 1 + parseInt(w[0])); if (k === 'stringcount_terminus') h.zt = parseInt(w[0]); if (k === 'stringcount_busstop') h.zh = parseInt(w[0]);
    if (k === 'addterminus') h.ziele.push({ code: parseInt(w[0]), name: w[1], text: w.slice(2, 2 + h.zt) }); if (k === 'addbusstop') h.halte.push({ name: w[0], text: w.slice(1, 1 + h.zh) });
    if (k === 'infosystem_trip') h.routen.push({ code: parseInt(w[0]), name: w[1], ziel: w[2], linie: w[3], halte: [] }); if (k === 'infosystem_busstop_list') h.routen[h.routen.length - 1].halte = w.slice(1, 1 + parseInt(w[0]));
  }
  return h;
}

const EIGEN_ZAHL = ('Refresh_Strings Envir_Brightness StreetCond Spot_Select Colorscheme M_Wheel n_Wheel Throttle Brake Clutch Brakeforce Velocity Velocity_Ground tank_percent kmcounter_km kmcounter_m relrange Driver_Seat_VertTransl Debug_0 Debug_1 Debug_2 Debug_3 Debug_4 Debug_5 A_Trans_X A_Trans_Y A_Trans_Z ' +
  'AI AI_Blinker_L AI_Blinker_R AI_Light AI_Interiorlight AI_Brakelight AI_Engine AI_target_index target_index_int AI_Scheduled_AtStation GivenTicket humans_count FF_Vib_Period FF_Vib_Amp Snd_OutsideVol Snd_Microphone Snd_Radio Cabinair_Temp Cabinair_absHum Cabinair_relHum PrecipRate PrecipType Dirt_Norm DirtRate schedule_active TrafficPriority wearlifespan').split(' ');
for (const a of ['Wheel_Rotation', 'Wheel_RotationSpeed', 'Axle_Suspension', 'Axle_Steering', 'Axle_Springfactor', 'Axle_Brakeforce']) for (const i of [0, 1]) for (const s of 'LR') EIGEN_ZAHL.push(`${a}_${i}_${s}`);
for (const a of ['Entry', 'Exit']) for (let i = 0; i < 8; i++) for (const s of ['Open', 'Req']) EIGEN_ZAHL.push(`PAX_${a}${i}_${s}`);
const EIGEN_TEXT = ['ident', 'number', 'act_route', 'act_busstop', 'SetLineTo', 'yard', 'file_schedule'];

export class Spiel {
  // dateien: Name (klein, mit /) → Text; bus: Pfad der .bus-Datei innerhalb des Fahrzeugordners
  constructor(dateien, busname, wunsch = {}) {
    const hol = n => { const t = dateien[n.replace(/\\/g, '/').toLowerCase()]; if (t === undefined) throw new Error('Datei fehlt: ' + n); return t; }, namen = n => hol(n).split(/\r?\n/).map(s => s.trim()).filter(Boolean);
    this.bus = liesBus(hol(busname)); this.hof = wunsch.hof ? liesHof(hol(wunsch.hof)) : { ziele: [], halte: [], routen: [], glob: [], zt: 0, zh: 0 }; this.klaenge = wunsch.klang || (() => {}); this.fahrplan = wunsch.fahrplan || null; this.scheine = wunsch.scheine || []; this.textbreite = wunsch.textbreite || ((f, t) => t.length * 6);
    this.sys = Object.fromEntries('Timegap GetTime NoSound Pause Time Day Month Year DayOfYear mouse_x mouse_y PrecipType PrecipRate coll_pos_x coll_pos_y coll_pos_z coll_energy Weather_Temperature Weather_AbsHum wearlifespan AutoClutch SunAlt'.toLowerCase().split(' ').map(n => [n, 0]));
    Object.assign(this.sys, { time: 9.3 * 3600, day: 15, month: 5, year: 2025, dayofyear: 135, weather_temperature: 14, weather_abshum: 7, sunalt: 40, preciptype: 0, wearlifespan: 1 }, wunsch.sys || {});
    this.makro = this.makros(); const zahlen = [...EIGEN_ZAHL], texte = [...EIGEN_TEXT]; for (const v of this.bus.varl) zahlen.push(...namen(v)); for (const v of this.bus.textl) texte.push(...namen(v));
    this.k = liesKonstanten('', { fest: {}, kurven: {} }); this.s = new Skript({ osc: this.bus.osc.map(n => [n, hol(n)]), zahlen, texte, konst: this.bus.konst.map(hol), spiel: this }); this.ph = new Physik(this.bus);
    const s = this.s; s.setze('wearlifespan', 1); s.setze('Envir_Brightness', 1); s.setze('kmcounter_km', 0); s.setze('GivenTicket', -1); s.setze('target_index_int', -1); s.setzeText('ident', wunsch.kennzeichen || 'LIT-RV 612'); for (const a of ['0_L', '0_R', '1_L', '1_R']) s.setze('Axle_Springfactor_' + a, 1);
    this.gas = 0; this.brems = 0; this.lenkung = 0; this.leute = 0; this.t = 0; this.halten = new Map(); s.block('init'); this.iv = Object.fromEntries(['Throttle', 'Brake', 'Velocity', 'Velocity_Ground', 'n_Wheel', 'M_Wheel', 'kmcounter_km', 'kmcounter_m', 'humans_count'].map(n => [n, s.index(n)]));
    this.ib = ['0_L', '0_R', '1_L', '1_R'].map(a => ({ f: s.index('Axle_Brakeforce_' + a), w: s.index('Wheel_RotationSpeed_' + a), r: s.index('Wheel_Rotation_' + a), l: s.index('Axle_Steering_' + a), s: s.index('Axle_Suspension_' + a) }));
  }
  klang(n, datei) { this.klaenge(n, datei); }
  makros() {
    const S = this, w = f => s => f(s), h = () => S.hof, fp = () => S.fahrplan, finde = (l, i) => l[Math.trunc(i)] || null;
    return {
      getterminusindex: w(s => { const c = Math.trunc(s.pop()); s.push(h().ziele.findIndex(z => z.code === c)); }), getterminuscode: w(s => { const z = finde(h().ziele, s.pop()); s.push(z ? z.code : -1); }), getterminusstring: w(s => { const n = s.pop(), z = finde(h().ziele, s.pop()); s.tpush(z ? (z.text[n] ?? '') : ''); }),
      getbusstopindex: w(s => { const n = s.tpop(); s.push(h().halte.findIndex(z => z.name === n)); }), getbusstopstring: w(s => { const n = s.pop(), z = finde(h().halte, s.pop()); s.tpush(z ? (z.text[n] ?? '') : ''); }), getrouteindex: w(s => { const c = Math.trunc(s.pop()); s.push(h().routen.findIndex(z => z.code === c)); }),
      getrouteterminusindex: w(s => { const r = finde(h().routen, s.pop()); s.push(r ? h().ziele.findIndex(z => z.name === r.ziel) : -1); }), getbusstopcount: w(s => { const r = finde(h().routen, s.pop()); s.push(r ? r.halte.length : 0); }), getroutebusstopident: w(s => { const n = s.pop(), r = finde(h().routen, s.pop()); s.tpush(r ? (r.halte[n] ?? '') : ''); }),
      getdepotstringglobal: w(s => { const n = s.pop(); s.tpush(h().glob[n] ?? ''); }), getttlinestring: w(s => s.tpush(fp() ? fp().linie : '')), getttterminusindex: w(s => s.push(fp() ? h().ziele.findIndex(z => z.name === fp().ziel) : -1)), getttbusstopcount: w(s => s.push(fp() ? fp().halte.length : 0)), getttbusstopindex: w(s => s.push(fp() ? fp().stand : -1)),
      getttdelay: w(s => s.push(fp() ? fp().abweichung : 0)), getttbusstopname: w(s => { const n = s.pop(); s.tpush(fp() && fp().halte[n] ? fp().halte[n].name : ''); }), getttbusstoparr: w(s => { const n = s.pop(); s.push(fp() && fp().halte[n] ? fp().halte[n].an : -1); }), getttbusstopdep: w(s => { const n = s.pop(); s.push(fp() && fp().halte[n] ? fp().halte[n].ab : -1); }),
      givechangecoin: w(s => { s.pop(); }), getticketname: w(s => { const n = s.pop(); s.tpush(S.scheine[n] ? S.scheine[n][0] : ''); }), getticketvalue: w(s => { const n = s.pop(); s.push(S.scheine[n] ? S.scheine[n][1] : -1); }), gethumancountonpathlink: w(s => { s.pop(); s.push(0); }), gethumancountonseat: w(s => { s.pop(); s.push(0); }),
      nrspecrandom: w(s => { const n = s.pop(); s.push(Math.abs(Math.sin(n * 12.9898) * 43758.5453) % 1); }), getheightabovepoint: w(s => { s.pop(); s.pop(); s.st[0] = 0; }), getfontindex: w(s => { s.push(S.schriften ? S.schriften.indexOf(s.tpop()) : (s.tpop(), 0)); }), textlength: w(s => { const f = s.pop(), t = s.tpop(); s.push(S.textbreite(f, t)); }),
    };
  }
  v(n) { return this.s.var(n); }
  taste(n) { const ok = this.s.ausloeser(n); if (!ok) this.unbekannt = n; return ok; }
  los(n) { return this.s.ausloeser(n + '_off'); }
  tippe(n) { const a = this.taste(n); this.los(n); return a; }
  // ein Bild: Physik mit den Kräften des letzten Bildes, dann Skripte (Reihenfolge wie im Spiel)
  bild(dt) {
    const s = this.s, v = s.v, i = this.iv, p = this.ph; p.schritt(dt, v[i.M_Wheel], this.ib.map(b => v[b.f]), this.leute, this.lenkung); this.t += dt; const S = this.sys; S.timegap = dt; S.gettime = this.t; S.time = (S.time + dt) % 86400;
    v[i.Throttle] = this.gas; v[i.Brake] = this.brems; v[i.humans_count] = this.leute; v[i.Velocity_Ground] = p.v * 3.6; v[i.Velocity] = (p.w[2] + p.w[3]) / 2 * p.r * 3.6; v[i.n_Wheel] = (p.w[2] + p.w[3]) / 2 * 9.5493; v[i.kmcounter_km] = Math.floor(p.weg / 1000); v[i.kmcounter_m] = p.weg % 1000;
    for (let k = 0; k < 4; k++) { const b = this.ib[k], q = [0, 1, 2, 3][k]; v[b.w] = p.w[q] * 9.5493; v[b.r] = p.dreh[q] % 6.283185; v[b.l] = k < 2 ? p.lenk : 0; v[b.s] = p.feder[q]; }
    s.block('frame');
  }
}
