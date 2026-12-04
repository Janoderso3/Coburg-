using Godot;
using System;
using System.Collections.Generic;

namespace BauSandbox
{
    /// <summary>Schüttgüter. Asphalt = Aufbruch (Schollen), Millings = Fräsgut, HotMix = heißes Asphaltmischgut.</summary>
    public enum SoilMat : byte { None = 0, Soil = 1, Rubble = 2, Gravel = 3, Concrete = 4, Asphalt = 5, Millings = 6, HotMix = 7 }

    public struct SoilGen
    {
        public float h;          // Geländehöhe
        public float fill;       // davon loses Material obenauf
        public SoilMat fillMat;
        public byte surf;        // 0 Gras, 3 Schotter, 5 Asphalt, 6 Waldboden, 7 Sand/Ufer
        public byte zone;        // 1 Deponie
        public float pave;       // Dicke der gebundenen Asphaltdecke (Teil von h)
        public float crack;      // Vorschädigung der Decke 0..1 (Schlaglöcher, Netzrisse)
        public byte mark;        // Fahrbahnmarkierung: 1 weiß, 2 gelb (Baustelle)
    }

    /// <summary>
    /// Verformbarer Boden als Höhenfeld (25-cm-Raster).
    /// - Volumen bleibt erhalten (gewachsener Boden lockert beim Lösen um Faktor 1,25 auf)
    /// - loses Material rieselt wie Sand bis zum Schüttwinkel (ca. 34°)
    /// - gewachsener, bindiger Boden steht steil, bricht aber mit der Zeit in Brocken ab
    /// - Bodenhorizonte: Mutterboden, Lehm, Sand/Kies
    /// - Asphaltdecke: hart, muss gebrochen, gesägt oder gefräst werden; heißes Mischgut wird erst durch Verdichten zur Decke
    /// </summary>
    public partial class SoilTerrain : Node3D
    {
        public static SoilTerrain I;

        public const float Size = 128f;
        public const int Res = 513;
        public const float Cell = Size / (Res - 1);
        public const float BaseY = -16f;
        public const float Range = 48f;
        public const float Bulking = 1.25f;
        public const float AsphaltBulking = 1.4f;
        public const float Area = Cell * Cell;
        public const int MatCount = 8;
        public static bool LowLayerCount = false;

        TerrainChunks chunks;
        public float[] h, h0, fill, wear, stress, pave, crack, comp, pave0;
        public byte[] fillMat, surf, zone, paveFresh, milled, mark;
        public float[] disposed = new float[MatCount];
        public float half = Size / 2f;

        public float tanLoose = MathF.Tan(34f * (MathF.PI / 180f));
        public float tanLooseWet = MathF.Tan(38f * (MathF.PI / 180f));
        public float tanNatural = MathF.Tan(78f * (MathF.PI / 180f));
        public float tanCritBase = MathF.Tan(62f * (MathF.PI / 180f));

        RectI? dirtyH, dirtyA, relaxBox;
        float collapseTimer;
        readonly HashSet<int> collapseCand = new HashSet<int>();
        readonly List<int> tmpList = new List<int>();
        readonly List<float> tmpW = new List<float>();
        float[] critAngle; // pro Zelle zufälliger kritischer Böschungswinkel (tan)
        readonly System.Random rnd = new System.Random(77);

        public event Action<Vector3, float, SoilMat> OnClod; // Brocken abgebrochen
        public float exposedFaces; // Statistik
        public float pavedArea;    // fertig verdichteter neuer Asphalt (m²)

        // ---------------- Aufbau ----------------
        public void Init(Func<float, float, SoilGen> gen)
        {
            I = this;
            int n = Res * Res;
            h = new float[n]; h0 = new float[n]; fill = new float[n]; wear = new float[n]; stress = new float[n];
            pave = new float[n]; crack = new float[n]; comp = new float[n]; pave0 = new float[n]; mark = new byte[n];
            fillMat = new byte[n]; surf = new byte[n]; zone = new byte[n]; critAngle = new float[n]; paveFresh = new byte[n]; milled = new byte[n];
            for (int j = 0; j < Res; j++)
                for (int i = 0; i < Res; i++)
                {
                    int k = j * Res + i;
                    var g = gen(Wx(i), Wx(j));
                    h[k] = g.h;
                    fill[k] = g.fill;
                    h0[k] = g.h - g.fill;
                    fillMat[k] = (byte)g.fillMat;
                    surf[k] = g.surf;
                    zone[k] = g.zone;
                    pave[k] = g.pave; pave0[k] = g.pave;
                    crack[k] = g.crack;
                    mark[k] = g.mark;
                    critAngle[k] = MathF.Tan(Mathf.Lerp(58f, 80f, (float)rnd.NextDouble()) * (MathF.PI / 180f));
                }
            BuildTerrain();
        }

        void BuildTerrain()
        {
            chunks = new TerrainChunks(this);
            AddChild(chunks);
            chunks.BuildAll();
        }

        // ---------------- Koordinaten ----------------
        public float Gx(float x) => (x + half) / Cell;
        public float Wx(int i) => i * Cell - half;
        public int Idx(int i, int j) => j * Res + i;
        public bool Inside(float x, float z, float m = 0) => MathF.Abs(x) < half - m && MathF.Abs(z) < half - m;
        public int CellAt(float x, float z) => Math.Clamp((int)MathF.Round(Gx(z)), 0, Res - 1) * Res + Math.Clamp((int)MathF.Round(Gx(x)), 0, Res - 1);

        public float Height(float x, float z)
        {
            float fx = Math.Clamp(Gx(x), 0, Res - 1.0001f), fz = Math.Clamp(Gx(z), 0, Res - 1.0001f);
            int i = (int)fx, j = (int)fz;
            float u = fx - i, v = fz - j;
            int k = j * Res + i;
            return Mathf.Lerp(Mathf.Lerp(h[k], h[k + 1], u), Mathf.Lerp(h[k + Res], h[k + Res + 1], u), v);
        }

        public Vector3 Normal(float x, float z)
        {
            float e = Cell;
            return new Vector3(Height(x - e, z) - Height(x + e, z), 2 * e, Height(x, z - e) - Height(x, z + e)).Normalized();
        }

        /// <summary>Lockermaterial-Dicke an der Stelle (für Fahrwiderstand/Einsinken).</summary>
        public float LooseAt(float x, float z) => fill[CellAt(x, z)];
        public SoilMat LooseMatAt(float x, float z) => (SoilMat)fillMat[CellAt(x, z)];
        public float PaveAt(float x, float z) => pave[CellAt(x, z)];

        public struct Stats { public float mean, min, max; public int count; }
        public Vector3 V3(float x, float y, float z) => new Vector3(x, y, z);
        public Stats StatsRect(Vector3 c, float hw, float hd, float yaw)
        {
            float cs = MathF.Cos(yaw), sn = MathF.Sin(yaw);
            float r = MathF.Sqrt(hw * hw + hd * hd);
            int i0 = Math.Max(1, (int)MathF.Floor(Gx(c.X - r))), i1 = Math.Min(Res - 2, (int)MathF.Ceiling(Gx(c.X + r)));
            int j0 = Math.Max(1, (int)MathF.Floor(Gx(c.Z - r))), j1 = Math.Min(Res - 2, (int)MathF.Ceiling(Gx(c.Z + r)));
            var s = new Stats { min = float.MaxValue, max = float.MinValue };
            double sum = 0;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float dx = Wx(i) - c.X, dz = Wx(j) - c.Z;
                    float lx = dx * cs - dz * sn, lz = dx * sn + dz * cs;
                    if (MathF.Abs(lx) > hw || MathF.Abs(lz) > hd) continue;
                    float hh = h[j * Res + i];
                    sum += hh; s.count++;
                    if (hh < s.min) s.min = hh;
                    if (hh > s.max) s.max = hh;
                }
            s.mean = s.count > 0 ? (float)(sum / s.count) : 0;
            return s;
        }

        /// <summary>Ausgehobenes Volumen (gewachsener Boden) in einem Rechteck unterhalb der Ursprungshöhe.</summary>
        public float ExcavatedRect(Vector3 c, float hw, float hd, float yaw, float maxDepth)
        {
            float cs = MathF.Cos(yaw), sn = MathF.Sin(yaw);
            float r = MathF.Sqrt(hw * hw + hd * hd);
            int i0 = Math.Max(1, (int)MathF.Floor(Gx(c.X - r))), i1 = Math.Min(Res - 2, (int)MathF.Ceiling(Gx(c.X + r)));
            int j0 = Math.Max(1, (int)MathF.Floor(Gx(c.Z - r))), j1 = Math.Min(Res - 2, (int)MathF.Ceiling(Gx(c.Z + r)));
            double v = 0;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float dx = Wx(i) - c.X, dz = Wx(j) - c.Z;
                    float lx = dx * cs - dz * sn, lz = dx * sn + dz * cs;
                    if (MathF.Abs(lx) > hw || MathF.Abs(lz) > hd) continue;
                    int k = j * Res + i;
                    v += Math.Clamp(h0[k] - h[k], 0, maxDepth);
                }
            return (float)v * Area;
        }

        /// <summary>Zählt Zellen in einem Rechteck nach Zustand (für Aufträge auf der Autobahn); mal <see cref="Area"/> = m².</summary>
        public void PaveStats(Vector3 c, float hw, float hd, out float intactOld, out float broken, out float fresh, out float total)
        {
            intactOld = broken = fresh = total = 0;
            int i0 = Math.Max(1, (int)MathF.Floor(Gx(c.X - hw))), i1 = Math.Min(Res - 2, (int)MathF.Ceiling(Gx(c.X + hw)));
            int j0 = Math.Max(1, (int)MathF.Floor(Gx(c.Z - hd))), j1 = Math.Min(Res - 2, (int)MathF.Ceiling(Gx(c.Z + hd)));
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    int k = j * Res + i;
                    total++;
                    if (pave[k] > 0.02f && paveFresh[k] == 1) fresh++;
                    else if (pave[k] > 0.02f && milled[k] == 0) intactOld++;
                    else broken++;
                }
        }

        /// <summary>Gefräste Fläche (m²) in einem Rechteck: Rillen sichtbar oder Decke merklich dünner.</summary>
        public float MilledArea(Vector3 c, float hw, float hd)
        {
            int i0 = Math.Max(1, (int)MathF.Floor(Gx(c.X - hw))), i1 = Math.Min(Res - 2, (int)MathF.Ceiling(Gx(c.X + hw)));
            int j0 = Math.Max(1, (int)MathF.Floor(Gx(c.Z - hd))), j1 = Math.Min(Res - 2, (int)MathF.Ceiling(Gx(c.Z + hd)));
            int n = 0;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    int k = j * Res + i;
                    if (pave0[k] > 0.02f && (milled[k] == 1 || (pave0[k] - pave[k] > 0.03f && pave[k] > 0.005f)) && paveFresh[k] == 0) n++;
                }
            return n * Area;
        }

        /// <summary>Tiefe einer Mulde/eines Schlaglochs gegenüber dem Umfeld; hot = noch unverdichtetes Mischgut darin.</summary>
        public float HoleDepth(Vector3 c, float r, out bool hot)
        {
            // mittlere Tiefe im Kern des Lochs (ohne den unregelmäßigen Rand) gegenüber dem Umfeld
            GridRange(c.X, c.Z, r * 2f, out int i0, out int i1, out int j0, out int j1);
            float sumIn = 0, sumOut = 0; int nIn = 0, nOut = 0, nR = 0, nHot = 0;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float dx = Wx(i) - c.X, dz = Wx(j) - c.Z;
                    float d = MathF.Sqrt(dx * dx + dz * dz);
                    int k = j * Res + i;
                    if (d <= r) { nR++; if (fillMat[k] == (byte)SoilMat.HotMix && fill[k] > 0.004f) nHot++; }
                    if (d <= r * 0.85f) { sumIn += h[k]; nIn++; }
                    else if (d > r * 1.4f && d <= r * 2f) { sumOut += h[k]; nOut++; }
                }
            // einzelne lose Krümel am Rand zählen nicht, die Fläche muss aber überwiegend fest sein
            hot = nHot > Math.Max(1, (int)(nR * 0.12f));
            if (nOut == 0 || nIn == 0) return 0;
            return sumOut / nOut - sumIn / nIn;
        }

        // ---------------- Verformung ----------------
        void GridRange(float cx, float cz, float r, out int i0, out int i1, out int j0, out int j1)
        {
            const int m = 3;
            i0 = Math.Max(m, (int)MathF.Floor(Gx(cx - r))); i1 = Math.Min(Res - 1 - m, (int)MathF.Ceiling(Gx(cx + r)));
            j0 = Math.Max(m, (int)MathF.Floor(Gx(cz - r))); j1 = Math.Min(Res - 1 - m, (int)MathF.Ceiling(Gx(cz + r)));
        }

        public struct CutResult { public float vol; public SoilMat mat; public float hard; }

        /// <summary>Hat die (intakte) Decke an dieser Zelle eine freie Kante oder Risse, an denen ein Löffel ansetzen kann?</summary>
        bool PaveRippable(int k)
        {
            if (crack[k] >= 0.6f) return true;
            float top = h[k] - fill[k];
            foreach (int o in new[] { 1, -1, Res, -Res })
            {
                int n = k + o;
                if (n < 0 || n >= h.Length) continue;
                if (pave[n] < 0.01f || h[n] - fill[n] < top - pave[k] * 0.5f || crack[n] >= 1f) return true;
            }
            return false;
        }

        /// <summary>
        /// Schneidkante von a nach b bis Höhe y. maxVol begrenzt das gelöste (aufgelockerte) Volumen.
        /// mill = true: Fräswalze (schneidet auch intakte Decke, Asphalt wird zu Fräsgut).
        /// Rückgabe: gelöstes Lockervolumen; hard = Anteil der Zellen mit unbezwingbarer Decke.
        /// </summary>
        public CutResult CutSegment(Vector3 a, Vector3 b, float y, float halfThick, float maxVol, bool mill = false)
        {
            var res = new CutResult { mat = SoilMat.Soil };
            if (maxVol <= 0) return res;
            float r = Math.Max(MathF.Abs(b.X - a.X), MathF.Abs(b.Z - a.Z)) * 0.5f + halfThick + Cell;
            float cx = (a.X + b.X) * 0.5f, cz = (a.Z + b.Z) * 0.5f;
            GridRange(cx, cz, r, out int i0, out int i1, out int j0, out int j1);
            float dx = b.X - a.X, dz = b.Z - a.Z;
            float l2 = Math.Max(1e-6f, dx * dx + dz * dz);
            tmpList.Clear();
            float avail = 0; int hardCells = 0, cells = 0;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float px = Wx(i), pz = Wx(j);
                    float t = U.Clamp01(((px - a.X) * dx + (pz - a.Z) * dz) / l2);
                    float qx = a.X + dx * t - px, qz = a.Z + dz * t - pz;
                    if (qx * qx + qz * qz > halfThick * halfThick) continue;
                    int k = j * Res + i;
                    float d = h[k] - y;
                    if (d <= 0.001f) continue;
                    cells++;
                    float fl = Math.Min(fill[k], d);
                    float nat = d - fl;
                    if (!mill && nat > 0.005f && pave[k] > 0.005f && !PaveRippable(k))
                    {
                        // intakte Decke: nur das lose Material obenauf lässt sich abschieben
                        hardCells++;
                        if (fl > 0.001f) { tmpList.Add(k | (1 << 30)); avail += fl; }
                        continue;
                    }
                    tmpList.Add(k);
                    float pp = Math.Min(pave[k], nat);
                    avail += fl + pp * AsphaltBulking + (nat - pp) * Bulking;
                }
            res.hard = cells > 0 ? hardCells / (float)cells : 0;
            if (tmpList.Count == 0 || avail <= 0) return res;
            float f = Math.Min(1f, maxVol / (avail * Area));
            Span<float> mv = stackalloc float[MatCount];
            foreach (int kk in tmpList)
            {
                bool onlyFill = (kk & (1 << 30)) != 0;
                int k = kk & ~(1 << 30);
                float d = (h[k] - y) * f;
                if (onlyFill) d = Math.Min(d, fill[k] * f + 0.0001f);
                float fl = Math.Min(fill[k], d);
                if (fl > 0) { mv[Math.Max(1, (int)fillMat[k])] += fl; fill[k] -= fl; }
                float nat = onlyFill ? 0 : d - fl;
                if (nat > 0)
                {
                    float pp = Math.Min(pave[k], nat);
                    if (pp > 0)
                    {
                        mv[(int)(mill ? SoilMat.Millings : SoilMat.Asphalt)] += pp * AsphaltBulking;
                        pave[k] -= pp;
                        mark[k] = 0;
                        if (mill && pave[k] > 0.01f) milled[k] = 1;
                        if (pave[k] <= 0.01f) { h[k] -= pave[k]; pave[k] = 0; paveFresh[k] = 0; milled[k] = 0; if (surf[k] == 5) surf[k] = 3; }
                    }
                    float rest = nat - pp;
                    if (rest > 0) mv[(int)NaturalMatAt(k)] += rest * Bulking;
                }
                h[k] -= onlyFill ? fl : d;
                wear[k] = 1;
                if (fill[k] < 0.001f) { fillMat[k] = 0; comp[k] = 0; }
            }
            int best = 1; float bv = -1;
            for (int m = 1; m < MatCount; m++) if (mv[m] > bv) { bv = mv[m]; best = m; }
            res.vol = avail * f * Area;
            res.mat = (SoilMat)best;
            MarkDirty(i0, j0, i1, j1);
            MarkRelax(i0, j0, i1, j1);
            MarkCollapse(i0 - 2, j0 - 2, i1 + 2, j1 + 2);
            return res;
        }

        SoilMat NaturalMatAt(int k)
        {
            float depth = h0[k] - (h[k] - fill[k]);
            if ((surf[k] == 3 || surf[k] == 5) && depth < 0.75f) return SoilMat.Gravel; // Schotter-/Frostschutzschicht
            return SoilMat.Soil;
        }

        /// <summary>Hydraulikhammer / Schläge: zerbricht die Decke in Schollen. Rückgabe: gebrochenes Lockervolumen.</summary>
        public float BreakPavement(Vector3 p, float r, float energy)
        {
            GridRange(p.X, p.Z, r, out int i0, out int i1, out int j0, out int j1);
            float broken = 0;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float dx = Wx(i) - p.X, dz = Wx(j) - p.Z;
                    float d2 = dx * dx + dz * dz;
                    if (d2 > r * r) continue;
                    int k = j * Res + i;
                    if (pave[k] <= 0.005f) continue;
                    float w = 1f - MathF.Sqrt(d2) / r;
                    crack[k] += energy * (0.35f + w);
                    if (crack[k] < 1f) continue;
                    // Decke bricht: wird zu losen Schollen (aufgelockert)
                    float pv = pave[k];
                    float add = pv * AsphaltBulking;
                    pave[k] = 0; paveFresh[k] = 0; milled[k] = 0; mark[k] = 0;
                    h[k] += add - pv;
                    if (fill[k] < add * 0.8f || fillMat[k] == 0) fillMat[k] = (byte)SoilMat.Asphalt;
                    fill[k] += add;
                    if (surf[k] == 5) surf[k] = 3;
                    broken += add;
                }
            if (broken > 0) { MarkDirty(i0, j0, i1, j1); MarkRelax(i0, j0, i1, j1); }
            else MarkDirty(i0, j0, i1, j1);
            return broken * Area;
        }

        /// <summary>Fugenschneider: Sägeschnitt durch die Decke (schmale Linie mit vollem Riss).</summary>
        public bool SawCut(Vector3 p, float depthFrac)
        {
            int k = CellAt(p.X, p.Z);
            if (pave[k] <= 0.005f) return false;
            bool changed = crack[k] < 1f;
            crack[k] = MathF.Max(crack[k], 1f);
            int i = k % Res, j = k / Res;
            MarkDirty(i - 1, j - 1, i + 1, j + 1);
            return changed;
        }

        /// <summary>Lockeres Material ablegen (Gaußhügel).</summary>
        public void Deposit(float x, float z, float vol, SoilMat mat, float radius = 0.45f)
        {
            if (vol <= 0) return;
            GridRange(x, z, radius * 1.6f, out int i0, out int i1, out int j0, out int j1);
            float wsum = 0, s2 = radius * radius;
            tmpList.Clear(); tmpW.Clear();
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float dx = Wx(i) - x, dz = Wx(j) - z;
                    float d2 = dx * dx + dz * dz;
                    if (d2 > s2 * 2.56f) continue;
                    float w = MathF.Exp(-d2 / s2);
                    tmpList.Add(j * Res + i); tmpW.Add(w); wsum += w;
                }
            if (wsum <= 0) return;
            float dh = vol / Area;
            for (int q = 0; q < tmpList.Count; q++) Add(tmpList[q], dh * tmpW[q] / wsum, mat);
            MarkDirty(i0, j0, i1, j1);
            MarkRelax(i0, j0, i1, j1);
        }

        void Add(int k, float dh, SoilMat mat)
        {
            if (zone[k] == 1) { disposed[(int)mat] += dh * Area; return; }
            if (fill[k] < dh * 0.8f || fillMat[k] == 0) { if (fillMat[k] != (byte)mat) comp[k] = 0; fillMat[k] = (byte)mat; }
            fill[k] += dh;
            h[k] += dh;
        }

        /// <summary>
        /// Bohle des Fertigers: legt heißes Mischgut entlang a-b bis zur Schichtdicke thick über der Unterlage ein.
        /// Rückgabe: verbrauchtes Mischgut (m³).
        /// </summary>
        public float LayHotMix(Vector3 a, Vector3 b, float thick, float maxVol)
        {
            if (maxVol <= 0) return 0;
            float dx = b.X - a.X, dz = b.Z - a.Z;
            float l2 = Math.Max(1e-6f, dx * dx + dz * dz);
            float r = MathF.Sqrt(l2) * 0.5f + Cell;
            GridRange((a.X + b.X) * 0.5f, (a.Z + b.Z) * 0.5f, r, out int i0, out int i1, out int j0, out int j1);
            float used = 0, budget = maxVol / Area;
            for (int j = j0; j <= j1 && used < budget; j++)
                for (int i = i0; i <= i1 && used < budget; i++)
                {
                    float px = Wx(i), pz = Wx(j);
                    float t = U.Clamp01(((px - a.X) * dx + (pz - a.Z) * dz) / l2);
                    float qx = a.X + dx * t - px, qz = a.Z + dz * t - pz;
                    if (qx * qx + qz * qz > Cell * Cell * 0.6f) continue;
                    int k = j * Res + i;
                    float baseH = fillMat[k] == (byte)SoilMat.HotMix ? h[k] - fill[k] : h[k];
                    float target = baseH + thick * 1.2f; // 20 % Verdichtungsreserve
                    float add = target - h[k];
                    if (add <= 0.002f) continue;
                    add = MathF.Min(add, budget - used);
                    if (fillMat[k] != (byte)SoilMat.HotMix)
                    {
                        // vorhandenes Lockermaterial wird untergeschoben (zählt als Unterlage)
                        fill[k] = 0; comp[k] = 0;
                    }
                    fillMat[k] = (byte)SoilMat.HotMix;
                    fill[k] += add; h[k] += add; used += add;
                    mark[k] = 0;
                    wear[k] = 0;
                }
            if (used > 0) MarkDirty(i0, j0, i1, j1);
            return used * Area;
        }

        /// <summary>Verdichtung/Spurrillen durch schwere Fahrzeuge auf losem Material. vib: Walze/Rüttelplatte (verdichtet Asphalt).</summary>
        public void Compact(Vector3 p, float r, float pressure, float dt, float vib = 0f)
        {
            GridRange(p.X, p.Z, r, out int i0, out int i1, out int j0, out int j1);
            bool any = false, relax = false;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float dx = Wx(i) - p.X, dz = Wx(j) - p.Z;
                    if (dx * dx + dz * dz > r * r) continue;
                    int k = j * Res + i;
                    if (wear[k] < 1f && pave[k] <= 0.005f && fillMat[k] != (byte)SoilMat.HotMix) { wear[k] = Math.Min(1f, wear[k] + pressure * dt * 0.6f); any = true; }
                    float fl = fill[k];
                    if (fl < 0.004f) continue;
                    if (fillMat[k] == (byte)SoilMat.HotMix)
                    {
                        // Asphalt: ohne Walze nur Spurrillen, mit Walze/Platte Verdichtung zur fertigen Decke
                        float rate = vib > 0 ? vib * dt * 1.3f : pressure * dt * 0.02f;
                        comp[k] = MathF.Min(1f, comp[k] + rate);
                        if (comp[k] >= 0.999f)
                        {
                            float thick = fl / 1.2f;
                            h[k] -= fl - thick;
                            pave[k] += thick; paveFresh[k] = 1; milled[k] = 0; crack[k] = 0; surf[k] = 5; mark[k] = 0;
                            fill[k] = 0; fillMat[k] = 0; comp[k] = 0;
                            pavedArea += Area;
                            any = true;
                        }
                        continue;
                    }
                    // loses Material sackt um bis zu 12 % ein (Verdichtung), Rüttler stärker
                    float c = Math.Min(fl * (vib > 0 ? 0.2f : 0.12f), pressure * dt * 0.05f + vib * dt * 0.08f);
                    if (c <= 0.0005f) continue;
                    fill[k] -= c; h[k] -= c; any = true; relax = true;
                    if (vib > 0 && fill[k] < 0.03f) { fill[k] = 0; fillMat[k] = 0; }
                }
            if (any) { MarkDirty(i0, j0, i1, j1); if (relax) MarkRelax(i0, j0, i1, j1); }
        }

        /// <summary>Auflast (z. B. Fahrzeug an der Grubenkante) beschleunigt Böschungsbruch.</summary>
        public void Surcharge(Vector3 p, float r, float amount)
        {
            GridRange(p.X, p.Z, r, out int i0, out int i1, out int j0, out int j1);
            for (int j = j0; j <= j1; j += 2)
                for (int i = i0; i <= i1; i += 2)
                {
                    int k = j * Res + i;
                    if (pave[k] > 0.01f) continue;
                    if (h0[k] - (h[k] - fill[k]) < -0.05f) continue;
                    stress[k] += amount;
                    collapseCand.Add(k);
                }
        }

        public float LevelRect(Vector3 c, float hw, float hd, float yaw, float y, byte surface = 3)
        {
            float cs = MathF.Cos(yaw), sn = MathF.Sin(yaw);
            float r = MathF.Sqrt(hw * hw + hd * hd);
            GridRange(c.X, c.Z, r, out int i0, out int i1, out int j0, out int j1);
            float removed = 0;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float dx = Wx(i) - c.X, dz = Wx(j) - c.Z;
                    float lx = dx * cs - dz * sn, lz = dx * sn + dz * cs;
                    if (MathF.Abs(lx) > hw || MathF.Abs(lz) > hd) continue;
                    int k = j * Res + i;
                    removed += h[k] - y;
                    h[k] = y; h0[k] = y; fill[k] = 0; fillMat[k] = 0; surf[k] = surface; wear[k] = 0; pave[k] = 0; crack[k] = 0;
                }
            MarkDirty(i0, j0, i1, j1);
            MarkRelax(i0 - 2, j0 - 2, i1 + 2, j1 + 2);
            return removed * Area;
        }

        // ---------------- Verwaltung geänderter Bereiche ----------------
        static RectI Union(RectI? a, int i0, int j0, int i1, int j1)
        {
            if (!a.HasValue) return new RectI(i0, j0, i1 - i0 + 1, j1 - j0 + 1);
            var r = a.Value;
            int x0 = Math.Min(r.xMin, i0), y0 = Math.Min(r.yMin, j0), x1 = Math.Max(r.xMax - 1, i1), y1 = Math.Max(r.yMax - 1, j1);
            return new RectI(x0, y0, x1 - x0 + 1, y1 - y0 + 1);
        }
        public void MarkDirty(int i0, int j0, int i1, int j1)
        {
            i0 = Math.Clamp(i0, 0, Res - 1); j0 = Math.Clamp(j0, 0, Res - 1); i1 = Math.Clamp(i1, 0, Res - 1); j1 = Math.Clamp(j1, 0, Res - 1);
            dirtyH = Union(dirtyH, i0, j0, i1, j1);
            dirtyA = Union(dirtyA, i0, j0, i1, j1);
        }
        public void MarkRelax(int i0, int j0, int i1, int j1)
        {
            i0 = Math.Max(2, i0 - 1); j0 = Math.Max(2, j0 - 1); i1 = Math.Min(Res - 3, i1 + 1); j1 = Math.Min(Res - 3, j1 + 1);
            relaxBox = Union(relaxBox, i0, j0, i1, j1);
        }
        public void MarkCollapse(int i0, int j0, int i1, int j1)
        {
            i0 = Math.Max(3, i0); j0 = Math.Max(3, j0); i1 = Math.Min(Res - 4, i1); j1 = Math.Min(Res - 4, j1);
            for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) collapseCand.Add(j * Res + i);
        }

        // ---------------- Rieseln (Schüttwinkel) ----------------
        static readonly int[] NB = { 1, 0, -1, 0, 0, 1, 0, -1, 1, 1, -1, -1, 1, -1, -1, 1 };

        /// <summary>Schüttwinkel je Material: Asphaltschollen sperrig (steil), heißes Mischgut fließt kaum (zäh).</summary>
        float LooseTan(byte m) => m switch
        {
            (byte)SoilMat.Asphalt => 1.0f,     // 45°
            (byte)SoilMat.Rubble => 0.84f,     // 40°
            (byte)SoilMat.Gravel => 0.70f,     // 35°
            (byte)SoilMat.Millings => 0.75f,
            (byte)SoilMat.HotMix => 0.9f,
            (byte)SoilMat.Concrete => 0.12f,   // Frischbeton fließt breit
            _ => tanLoose,
        };

        public void Relax(int iterations)
        {
            if (!relaxBox.HasValue) return;
            float diag = Cell * MathF.Sqrt(2);
            float limN = tanNatural * Cell, limNd = tanNatural * diag;
            var box = relaxBox;
            for (int it = 0; it < iterations && box.HasValue; it++)
            {
                var b = box.Value;
                int ni0 = int.MaxValue, nj0 = int.MaxValue, ni1 = -1, nj1 = -1;
                bool odd = (it & 1) == 1;
                for (int jj = b.yMin; jj < b.yMax; jj++)
                {
                    int j = odd ? b.yMax - 1 - (jj - b.yMin) : jj;
                    for (int ii = b.xMin; ii < b.xMax; ii++)
                    {
                        int i = odd ? b.xMax - 1 - (ii - b.xMin) : ii;
                        int k = j * Res + i;
                        float tl = LooseTan(fillMat[k]);
                        bool paved = pave[k] > 0.005f;
                        for (int q = 0; q < 16; q += 2)
                        {
                            int ni = i + NB[q], nj = j + NB[q + 1];
                            if (ni < 2 || nj < 2 || ni >= Res - 2 || nj >= Res - 2) continue;
                            int n = nj * Res + ni;
                            float diff = h[k] - h[n];
                            bool dg = q >= 8;
                            float lim = tl * (dg ? diag : Cell);
                            if (diff <= lim) continue;
                            // Sand fließt zügig: ~30 % des Überschusses je Schritt
                            float amt = (diff - lim) * 0.3f;
                            float movable = fill[k];
                            float limNat = dg ? limNd : limN;
                            if (diff > limNat && !paved) movable += (diff - limNat) * 0.35f; // Überhang bricht nach (Decke hält)
                            if (amt > movable) amt = movable;
                            if (amt < 0.0004f) continue;
                            var mt = fillMat[k] == 0 ? NaturalMatAt(k) : (SoilMat)fillMat[k];
                            float fromFill = Math.Min(fill[k], amt);
                            fill[k] -= fromFill;
                            h[k] -= amt;
                            // gewachsener Anteil lockert auf
                            float natPart = amt - fromFill;
                            Add(n, fromFill + natPart * Bulking, mt);
                            if (fill[k] < 0.001f) { fillMat[k] = 0; comp[k] = 0; }
                            if (i < ni0) ni0 = i; if (i > ni1) ni1 = i;
                            if (j < nj0) nj0 = j; if (j > nj1) nj1 = j;
                            if (ni < ni0) ni0 = ni; if (ni > ni1) ni1 = ni;
                            if (nj < nj0) nj0 = nj; if (nj > nj1) nj1 = nj;
                        }
                    }
                }
                if (ni1 < 0) box = null;
                else
                {
                    box = new RectI(Math.Max(2, ni0 - 2), Math.Max(2, nj0 - 2), 0, 0);
                    var bb = box.Value;
                    bb.xMax = Math.Min(Res - 2, ni1 + 3); bb.yMax = Math.Min(Res - 2, nj1 + 3);
                    box = bb;
                    MarkDirty(bb.xMin, bb.yMin, bb.xMax - 1, bb.yMax - 1);
                }
            }
            relaxBox = box;
        }

        // ---------------- Böschungsbruch (gewachsener Boden) ----------------
        void CheckCollapse(float dt)
        {
            if (collapseCand.Count == 0) return;
            tmpList.Clear();
            tmpList.AddRange(collapseCand);
            collapseCand.Clear();
            exposedFaces = 0;
            int events = 0;
            foreach (int k in tmpList)
            {
                int i = k % Res, j = k / Res;
                if (i < 3 || j < 3 || i > Res - 4 || j > Res - 4) continue;
                if (pave[k] > 0.01f) continue; // gebundene Decke überbrückt
                float natTop = h[k] - fill[k];
                // steilster Abfall zu einem Nachbarn
                float worst = 0; int wn = -1;
                for (int q = 0; q < 8; q += 2)
                {
                    int n = (j + NB[q + 1]) * Res + (i + NB[q]);
                    float d = natTop - h[n];
                    if (d > worst) { worst = d; wn = n; }
                }
                float slope = worst / Cell;
                if (slope < 1.2f) { stress[k] = Math.Max(0, stress[k] - dt); continue; }
                exposedFaces++;
                // Spannung baut sich auf, je steiler und je höher die Wand
                float crit = critAngle[k];
                float over = slope / crit;
                stress[k] += dt * (0.15f + Math.Max(0, over - 0.7f) * 2.2f) * (0.6f + Math.Min(worst, 3f) * 0.4f);
                if (stress[k] < 1f || events > 6) { collapseCand.Add(k); continue; }
                // Bruch: Keil hinter der Kante löst sich als Brocken
                stress[k] = 0;
                events++;
                Failure(i, j, wn, worst);
            }
        }

        void Failure(int i, int j, int lowN, float drop)
        {
            int ni = lowN % Res, nj = lowN / Res;
            int di = i - ni, dj = j - nj; // Richtung hangaufwärts
            float vol = 0;
            // Bruchfläche ~ 50-60°: von der Kante nach hinten abnehmend
            float targetSlope = MathF.Tan(Mathf.Lerp(48f, 60f, (float)rnd.NextDouble()) * (MathF.PI / 180f));
            int depthCells = Math.Clamp((int)MathF.Ceiling(drop / (targetSlope * Cell)), 1, 8);
            int widthCells = 1 + rnd.Next(3);
            float baseH = h[lowN];
            Vector3 center = Vector3.Zero; int cnt = 0;
            for (int s = 0; s < depthCells; s++)
                for (int w = -widthCells; w <= widthCells; w++)
                {
                    int ci = i + di * s + (dj != 0 ? w : 0);
                    int cj = j + dj * s + (di != 0 ? w : 0);
                    if (ci < 3 || cj < 3 || ci > Res - 4 || cj > Res - 4) continue;
                    int k = cj * Res + ci;
                    if (pave[k] > 0.01f) continue;
                    float allowed = baseH + targetSlope * Cell * (s + 1);
                    float natTop = h[k] - fill[k];
                    if (natTop <= allowed) continue;
                    float cut = natTop - allowed;
                    // loses Material obendrauf rutscht mit
                    float total = cut + fill[k];
                    vol += cut * Bulking + fill[k];
                    h[k] -= total;
                    fill[k] = 0; fillMat[k] = 0;
                    center += new Vector3(Wx(ci), h[k] + total * 0.5f, Wx(cj)); cnt++;
                }
            if (vol <= 0 || cnt == 0) return;
            vol *= Area;
            center /= cnt;
            int i0 = i - 10, j0 = j - 10, i1 = i + 10, j1 = j + 10;
            MarkDirty(i0, j0, i1, j1);
            MarkRelax(i0, j0, i1, j1);
            MarkCollapse(i0, j0, i1, j1);
            if (OnClod != null) OnClod(center, vol, SoilMat.Soil);
            else Deposit(Wx(ni), Wx(nj), vol, SoilMat.Soil, 0.5f);
        }

        // ---------------- Darstellung ----------------
        public const int LayerCount = 12;
        readonly float[] wbuf = new float[LayerCount];
        /// <summary>Gewichte der 12 Bodenschichten an einem Gitterpunkt (siehe TerrainChunks.Layers).</summary>
        public float[] Weights(int k)
        {
            for (int q = 0; q < LayerCount; q++) wbuf[q] = 0;
            float fl = fill[k];
            float natTop = h[k] - fl;
            if (pave[k] > 0.005f)
            {
                // Asphaltdecke: neu (schwarz), gefräst (Rillen) oder alt (grau, rissig)
                if (paveFresh[k] == 1 && milled[k] == 0) wbuf[9] = 1;
                else if (milled[k] == 1) wbuf[10] = 1;
                else wbuf[8] = 1;
            }
            else
            {
                float depth = h0[k] - natTop;
                bool baseCourse = surf[k] == 3 || surf[k] == 5;
                if (depth > 0.03f || (surf[k] == 5 && depth > -0.5f))
                {
                    if (baseCourse && depth < 0.75f) wbuf[4] = 1;
                    else if (depth < 0.3f) wbuf[surf[k] == 7 ? 3 : 1] = 1;
                    else if (depth < 0.55f) { float t = (depth - 0.3f) / 0.25f; wbuf[1] = 1 - t; wbuf[2] = t; }
                    else if (depth < 2.3f) wbuf[2] = 1;
                    else if (depth < 2.8f) { float t = (depth - 2.3f) / 0.5f; wbuf[2] = 1 - t; wbuf[3] = t; }
                    else wbuf[3] = 1;
                }
                else
                {
                    if (surf[k] == 3) wbuf[4] = 1;
                    else if (surf[k] == 7) wbuf[3] = 1;
                    else
                    {
                        float wr = wear[k];
                        int top = surf[k] == 6 ? 5 : 0; // Waldboden: Laub/Humus
                        wbuf[top] = 1 - wr; wbuf[1] += wr;
                        if (depth > 0) { float t = U.Clamp01(depth / 0.03f); wbuf[top] *= 1 - t; wbuf[1] = 1 - wbuf[top]; }
                    }
                }
            }
            if (fl > 0.003f)
            {
                float t = U.Clamp01(fl / 0.05f);
                for (int q = 0; q < LayerCount; q++) wbuf[q] *= 1 - t;
                int layer = fillMat[k] switch
                {
                    (byte)SoilMat.Rubble => 6,
                    (byte)SoilMat.Gravel => 4,
                    (byte)SoilMat.Concrete => 7,
                    (byte)SoilMat.Asphalt => 10,
                    (byte)SoilMat.Millings => 10,
                    (byte)SoilMat.HotMix => 11,
                    _ => 5,
                };
                wbuf[layer] += t;
            }
            return wbuf;
        }

        public override void _Process(double delta)
        {
            float dt = (float)delta;
            Relax(3);
            collapseTimer += dt;
            if (collapseTimer > 0.2f) { CheckCollapse(collapseTimer); collapseTimer = 0; }
            if (dirtyH.HasValue)
            {
                var r = dirtyH.Value;
                dirtyH = null;
                dirtyA = null;
                chunks.MarkDirty(r.xMin - 1, r.yMin - 1, r.xMax + 1, r.yMax + 1);
            }
            chunks.Flush(dt);
        }

        /// <summary>Deponie: loses Material in der Zone wird nach und nach abgefahren.</summary>
        public void ProcessZone(RectI zoneRect, float dt)
        {
            bool any = false;
            float rate = Math.Min(1f, dt * 0.2f);
            for (int j = zoneRect.yMin; j < zoneRect.yMax; j++)
                for (int i = zoneRect.xMin; i < zoneRect.xMax; i++)
                {
                    int k = j * Res + i;
                    if (k < 0 || k >= zone.Length || zone[k] != 1 || fill[k] < 0.002f) continue;
                    float take = Math.Min(fill[k], fill[k] * rate + 0.0005f);
                    disposed[Math.Max(1, (int)fillMat[k])] += take * Area;
                    fill[k] -= take; h[k] -= take;
                    any = true;
                }
            if (any) MarkDirty(zoneRect.xMin, zoneRect.yMin, zoneRect.xMax, zoneRect.yMax);
        }

        public RectI ToGridRect(float x0, float z0, float x1, float z1)
        {
            int i0 = (int)MathF.Floor(Gx(x0)), i1 = (int)MathF.Ceiling(Gx(x1)), j0 = (int)MathF.Floor(Gx(z0)), j1 = (int)MathF.Ceiling(Gx(z1));
            return new RectI(i0, j0, i1 - i0, j1 - j0);
        }

        public float TotalDisposed(params SoilMat[] mats)
        {
            float s = 0;
            foreach (var m in mats) s += disposed[(int)m];
            return s;
        }
    }
}

namespace BauSandbox
{
    /// <summary>Ganzzahliges Rechteck (wie Unitys RectInt: xMax/yMax exklusiv).</summary>
    public struct RectI
    {
        public int xMin, yMin, width, height;
        public RectI(int x, int y, int w, int h) { xMin = x; yMin = y; width = w; height = h; }
        public int xMax { get => xMin + width; set => width = value - xMin; }
        public int yMax { get => yMin + height; set => height = value - yMin; }
    }
}
