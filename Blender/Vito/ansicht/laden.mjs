// Lädt ein Fahrzeug aus dem Paketordner für Prüfungen unter Node.
import fs from 'node:fs'; import path from 'node:path'; import { Spiel } from './spiel.js';
const cp = new TextDecoder('windows-1252');
export function dateien(ordner) { const D = {}; const geh = (o, v) => { for (const f of fs.readdirSync(o, { withFileTypes: true })) { const p = path.join(o, f.name), n = (v + f.name).toLowerCase(); if (f.isDirectory()) geh(p, n + '/'); else if (/\.(osc|txt|bus|cfg|hof|cti|oft)$/i.test(f.name)) D[n] = cp.decode(fs.readFileSync(p)); } }; geh(ordner, ''); return D; }
export const lade = (ordner, bus, wunsch) => new Spiel(dateien(ordner), bus, wunsch);
