// Bedienung am Fahrerplatz: jede Taste, jeder Hebel, jeder Drehknopf bewegt sich. Was sie bewirken, steht in ansicht.js (Liste „was“ je Teil).
import * as T from 'three';

const GRAD = Math.PI / 180, X = new T.Vector3(1, 0, 0), Y = new T.Vector3(0, 1, 0), Z = new T.Vector3(0, 0, 1);
// Teil: [Bezeichnung, was, Zustand für „gedrückt“ oder null bei Tasten, die zurückfedern]
export const BEDIENUNG = {
  Taste_motorstart: ['Motor starten', 'motorstart', null], Taste_motorstop: ['Motor abstellen', 'motorstop', null], Taste_innenlicht: ['Innenlicht', 'innen', 'innen'], Taste_zahltisch: ['Licht am Fahrerplatz', 'fahrer', 'fahrer'], Taste_rollo: ['Sonnenrollo', 'rollo', 'rollo'],
  Taste_birne: ['Lampentest', 'lampentest', null], Taste_nebel: ['Nebellicht', 'nebel', 'nebel'], Taste_asr: ['Anfahrhilfe ASR', 'asr', 'asr'], Taste_retarder: ['Retarder', 'retarderaus', 'retarderaus'], Taste_warnblinker: ['Warnblinker', 'warn', 'warn'],
  Taste_heben: ['Bus heben', 'heben', null], Taste_senken: ['Bus senken', 'senken', null], Taste_notheben: ['Notheben', 'heben', null], Taste_kneeling_auto: ['Absenken an jeder Haltestelle', 'knieauto', 'knieauto'], Taste_schulbus: ['Schulbus-Warnblinken', 'schulbus', 'schulbus'],
  Taste_kneeling: ['Absenken', 'knie', 'knie'], Taste_tuerfreigabe: ['Freigabe Tür 2', 'freigabe', 'freigabe'], Taste_tuersperre: ['Türflügel vorn sperren', 'sperre', 'sperre'], Taste_kinderwagen: ['Kinderwagenwunsch', 'kinderwagen', null], Taste_rampe: ['Rampe', 'rampe', 'rampe'],
  Taste_podest: ['Fußraumheizung', 'podest', 'podest'], Taste_spiegelheizung: ['Spiegelheizung', 'spiegelheizung', 'spiegelheizung'], Taste_dachluefter: ['Dachlüfter', 'dachluefter', 'dachluefter'], Taste_mikrofon: ['Mikrofon', 'mikrofon', 'mikrofon'], Taste_frontscheibe: ['Scheibenheizung', 'scheibe', 'scheibe'], Taste_rueckwaerts: ['Rückfahrwarner', 'warneraus', 'warneraus'], Taste_hupe: ['Drucklufthorn', 'horn', 'horn'], Taste_batterie: ['Batterie-Hauptschalter', 'batterie', 'batterieaus'],
  Taste_luke_1: ['Dachluke vorn', 'luke1', 'luke1'], Taste_luke_2: ['Dachluke hinten', 'luke2', 'luke2'], Taste_notaus: ['Not-Aus', 'notaus', 'notaus'], Taste_nothalt: ['Haltestellenbremse notlösen', 'nothalt', 'nothalt'],
  Taster_Tuer_1: ['Tür 1', 'tuer1', null], Taster_Tuer_2: ['Tür 2', 'tuer2', null], Taster_Tueren: ['Alle Türen schließen', 'tuerenzu', null],
  Knopf_Licht: ['Lichtschalter', 'lichtschalter'], Knopf_Gang: ['Gangwahl', 'gangwahl'], Knopf_Luftweg: ['Luftverteilung', 'luftweg'], Knopf_Temperatur: ['Temperatur', 'temperatur'], Knopf_Geblaese: ['Gebläse', 'geblaese'], Knopf_Spiegel: ['Spiegel verstellen', 'spiegelstellen'],
  Hebel_Kombi: ['Blinkerhebel', 'kombi'], Hebel_Retarder: ['Retarderhebel', 'retarder'], Hebel_Haltestellenbremse: ['Haltestellenbremse', 'hsb'], Hebel_Feststellbremse: ['Feststellbremse', 'feststell'],
  Spiegel_Innen: ['Innenspiegel', 'blick'], Spiegel_Rund: ['Spiegel für Tür 2', 'blick'], Spiegel_R: ['Rechter Außenspiegel', 'blick'], Spiegel_L: ['Linker Außenspiegel', 'blick'],
};
export const LUFTWEG = [[-38, 'zur Frontscheibe'], [180, 'in den Fußraum'], [38, 'zum Oberkörper']], GEBLAESE = [130, 35, -20, -75, -130], GAENGE = ['N', 'D', '3', '2', '1', 'R'];

export class Kabine {
  constructor(bus, gang) {
    this.teile = new Map(); this.gang = gang; this.rollo = { tuch: bus.getObjectByName('Rollo_Tuch'), stab: bus.getObjectByName('Rollo_Stab'), ist: 0 }; if (this.rollo.stab) this.rollo.oben = this.rollo.stab.position.y;
    for (const n of Object.keys(BEDIENUNG)) { const o = bus.getObjectByName(n); if (!o) continue; const e = o.userData; this.teile.set(n, { o, e, p: o.position.clone(), q: o.quaternion.clone(), ist: NaN, zurueck: 0, hoch: Y.clone().applyQuaternion(o.quaternion) }); }
  }
  // Zielstellung eines Teils aus dem Zustand des Busses; Winkel in Grad, Wege in Metern
  soll(n, t, z) {
    const was = BEDIENUNG[n][2], an = t.zurueck > 0 || (was && z[was]); if (/^Tast/.test(n)) return an ? 1 : 0;
    switch (n) {
      case 'Knopf_Licht': return [0, -35, -70][z.licht] - t.e.grad; case 'Knopf_Gang': return -(this.gang[z.gang] + 90) - t.e.grad; case 'Knopf_Luftweg': return LUFTWEG[z.luftweg][0] + 40; case 'Knopf_Temperatur': return 130 - z.temperatur * 27 + 10; case 'Knopf_Geblaese': return GEBLAESE[z.geblaese] - 35;
      case 'Hebel_Kombi': return z.blinkr ? -9 : z.blinkl ? 9 : 0; case 'Hebel_Retarder': return -8 * z.retarder; case 'Hebel_Haltestellenbremse': return z.hsb ? 1 : 0; case 'Hebel_Feststellbremse': return z.feststell ? 0 : 1; default: return 0;
    }
  }
  druecke(n) { const t = this.teile.get(n); if (t && /^Tast/.test(n) && !BEDIENUNG[n][2]) t.zurueck = .22; }
  // Teile zur Zielstellung führen; true, wenn sich etwas bewegt hat
  schritt(dt, z, anzeigen) {
    let neu = false; const D = new T.Quaternion();
    for (const [n, t] of this.teile) {
      if (/^Spiegel|^Knopf_Spiegel/.test(n)) continue; if (t.zurueck > 0) t.zurueck -= dt; const s = this.soll(n, t, z), tempo = /^Hebel_Fest/.test(n) ? 7 : 22; let w = t.ist; if (Number.isNaN(w)) w = s; else if (Math.abs(s - w) < 1e-3) { if (w === s) continue; w = s; } else w += (s - w) * Math.min(1, dt * tempo);
      t.ist = w; neu = true; const { o, e } = t; o.quaternion.copy(t.q);
      if (/^Tast/.test(n)) { if (e.kipp !== undefined) o.quaternion.multiply(D.setFromAxisAngle(X, (e.kipp || -8) * w * GRAD)); else o.position.copy(t.p).addScaledVector(t.hoch, e.hub * w); if (o.material === undefined || e.kipp !== undefined) this.leuchte(o, n, z, anzeigen); }
      else if (n === 'Hebel_Feststellbremse') o.quaternion.multiply(D.setFromAxisAngle(Z, -e.kipp * w * GRAD)); else if (n === 'Hebel_Haltestellenbremse') o.position.copy(t.p).addScaledVector(t.hoch, e.hub * w);
      else { o.quaternion.multiply(D.setFromAxisAngle(Y, w * GRAD)); if (n === 'Hebel_Kombi') o.quaternion.multiply(D.setFromAxisAngle(Z, (z.fern ? 6 : 0) * GRAD)); }
    }
    const r = this.rollo, s = z.rollo ? 1 : 0; if (r.tuch && Math.abs(r.ist - s) > 1e-4) { r.ist += Math.sign(s - r.ist) * Math.min(Math.abs(s - r.ist), dt / 2.4); const l = .135 + .50 * r.ist; r.tuch.scale.y = l / .135; r.stab.position.y = r.oben - (l - .135); neu = true; } return neu;
  }
  leuchte(o, n, z, anzeigen) { const was = BEDIENUNG[n][2], an = !!(was && z[was]) && !z.stromlos; if (/^Taste_/.test(n)) o.traverse(q => { if (q.isMesh && anzeigen.taste.includes(q.material)) q.material = anzeigen.taste[an ? 1 : 0]; }); }
  // Bedienteil unter dem Finger: direkt getroffen oder das nächste in Reichweite
  finde(o) { while (o) { if (this.teile.has(o.name)) return o.name; o = o.parent; } return null; }
  naechstes(kamera, x, y, b, h, weite) {
    const p = new T.Vector3(); let best = null, d0 = weite; kamera.updateMatrixWorld(); for (const [n, { o }] of this.teile) { p.setFromMatrixPosition(o.matrixWorld).project(kamera); if (p.z > 1 || p.z < -1) continue; const d = Math.hypot((p.x * .5 + .5) * b - x, (.5 - p.y * .5) * h - y); if (d < d0) { d0 = d; best = n; } } return best;
  }
}
