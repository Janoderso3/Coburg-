// Fließendes Wasser (Port von js/water.js): Flachwasser-Simulation mit „virtuellen Rohren“ auf einem 0,5-m-Raster.
// Das Wasser folgt dem Gelände, staut sich an Dämmen, spült lose Erde fort und lagert sie im ruhigen Wasser ab.
using System;
using System.Collections.Generic;
using System.IO;
using Unity.IL2CPP.CompilerServices;
using UnityEngine;

namespace Bau
{
    public class WaterSim
    {
        const float G = 9.81f;
        public const float WATER_DT = 1f / 40;
        const float ERODE_DT = 0.1f;

        public readonly Terrain T;
        public readonly float c, half;
        public readonly int stride, n;
        public float[] b, d, fL, fR, fT, fB, vx, vz, sed, sed2, moist;
        public float sedTotal;
        public readonly int TS, tn;
        public byte[] wetT, moistT;
        public int[] actL;
        public int actN;
        readonly byte[] _mark;
        int[] fixedK; float[] fixLv;
        int[] srcK; float[] srcQ, srcLv;
        int[] rim;
        public float inflow;
        float acc, erT;
        byte[] _tiles;

        // levelFn(x, z) → Wasserspiegel zu Beginn oder null
        public WaterSim(Terrain terrain, Func<float, float, float?> levelFn, float cell = 0.5f)
        {
            T = terrain;
            c = cell;
            half = terrain.half;
            stride = Mathf.RoundToInt(cell / terrain.cell);
            n = Mathf.RoundToInt(terrain.size / cell) + 1;
            int NN = n * n;
            b = new float[NN]; d = new float[NN]; fL = new float[NN]; fR = new float[NN]; fT = new float[NN]; fB = new float[NN];
            vx = new float[NN]; vz = new float[NN]; sed = new float[NN]; sed2 = new float[NN]; moist = new float[NN];
            TS = 16; tn = (n + TS - 1) / TS;
            wetT = new byte[tn * tn]; moistT = new byte[tn * tn]; actL = new int[tn * tn]; _mark = new byte[tn * tn];
            ReadGround(false);
            var fixedL = new List<int>(); var fixLvL = new List<float>();
            for (int j = 0; j < n; j++)
                for (int i = 0; i < n; i++)
                {
                    int k = j * n + i;
                    float? lv = levelFn(X(i), X(j));
                    if (lv == null || lv.Value <= b[k]) continue;
                    d[k] = lv.Value - b[k];
                    if (i == 0 || j == 0 || i == n - 1 || j == n - 1) { fixedL.Add(k); fixLvL.Add(lv.Value); }
                }
            fixedK = fixedL.ToArray(); fixLv = fixLvL.ToArray();
            srcK = new int[0]; srcQ = new float[0]; srcLv = new float[0];
            Rescan();
            // Vorlauf mit festen Spiegeln: Strömung stellt sich ein, dabei Zuflussmenge messen
            var net = new double[fixedK.Length];
            const int PRE = 600, AVG = 150;
            for (int s = 0; s < PRE; s++)
            {
                Step(WATER_DT);
                if (s >= PRE - AVG)
                    for (int q = 0; q < fixedK.Length; q++) net[q] += NetOut(fixedK[q]) / AVG;
            }
            var sK = new List<int>(); var sQ = new List<float>(); var sLv = new List<float>();
            var sinkK = new List<int>(); var sinkLv = new List<float>();
            for (int q = 0; q < fixedK.Length; q++)
            {
                if (net[q] > 1e-4) { sK.Add(fixedK[q]); sQ.Add((float)net[q]); sLv.Add(fixLv[q]); }
                else { sinkK.Add(fixedK[q]); sinkLv.Add(fixLv[q]); }
            }
            srcK = sK.ToArray(); srcQ = sQ.ToArray(); srcLv = sLv.ToArray();
            fixedK = sinkK.ToArray(); fixLv = sinkLv.ToArray();
            var special = new HashSet<int>(sinkK); foreach (var k in srcK) special.Add(k);
            var rimL = new List<int>();
            for (int i = 0; i < n; i++)
                foreach (int k in new[] { i, (n - 1) * n + i, i * n, i * n + n - 1 })
                    if (!special.Contains(k)) rimL.Add(k);
            rim = rimL.ToArray();
            inflow = 0; foreach (var q in srcQ) inflow += q;
            for (int q = 0; q < 8; q++) Wetten(0);
        }

        // Nässe: unter Wasser 1, am Ufer nach außen abnehmend, trocknet langsam ab
        void Wetten(float dt)
        {
            float dry = dt * 0.004f;
            Array.Clear(_mark, 0, _mark.Length);
            for (int q = 0; q < tn * tn; q++)
            {
                if (wetT[q] == 0 && moistT[q] == 0) continue;
                int ti = q % tn, tj = q / tn;
                for (int bb = -1; bb <= 1; bb++)
                    for (int a = -1; a <= 1; a++)
                    {
                        int x = ti + a, y = tj + bb;
                        if (x >= 0 && y >= 0 && x < tn && y < tn) _mark[y * tn + x] = 1;
                    }
            }
            var m = moist;
            for (int q = 0; q < tn * tn; q++)
            {
                if (_mark[q] == 0) continue;
                int i0 = (q % tn) * TS, j0 = (q / tn) * TS, i1 = Math.Min(n, i0 + TS), j1 = Math.Min(n, j0 + TS);
                byte any = 0;
                for (int j = j0; j < j1; j++)
                    for (int i = i0; i < i1; i++)
                    {
                        int k = j * n + i;
                        if (d[k] > 0.02f) { m[k] = 1; any = 1; continue; }
                        float nb = 0;
                        if (i > 0 && m[k - 1] > nb) nb = m[k - 1];
                        if (i < n - 1 && m[k + 1] > nb) nb = m[k + 1];
                        if (j > 0 && m[k - n] > nb) nb = m[k - n];
                        if (j < n - 1 && m[k + n] > nb) nb = m[k + n];
                        float v = Mathf.Max(nb * 0.8f, m[k] - dry);
                        if (v < 0.01f) v = 0; else any = 1;
                        m[k] = v;
                    }
                moistT[q] = any;
            }
        }

        // ---------- Spielstand: Wassertiefe in Millimetern; Strömung und Trübung bauen sich neu auf ----------
        public void Save(BinaryWriter w)
        {
            var u = new ushort[d.Length];
            for (int k = 0; k < d.Length; k++) u[k] = (ushort)Math.Min(65535, Mathf.RoundToInt(d[k] * 1000));
            SaveIO.UShorts(w, u);
        }
        public Action Load(BinaryReader r)
        {
            var u = SaveIO.ReadUShorts(r, d.Length);
            return () =>
            {
                for (int k = 0; k < u.Length; k++) d[k] = u[k] / 1000f;
                foreach (var a in new[] { fL, fR, fT, fB, vx, vz, sed, sed2, moist }) Array.Clear(a, 0, a.Length);
                Array.Clear(moistT, 0, moistT.Length);
                ReadGround(false);
                Rescan();
                for (int q = 0; q < 8; q++) Wetten(0);
            };
        }

        public void Rescan()
        {
            Array.Clear(wetT, 0, wetT.Length);
            for (int j = 0; j < n; j++) for (int i = 0; i < n; i++) if (d[j * n + i] > 0) wetT[(j / TS) * tn + (i / TS)] = 1;
            Activate();
        }

        void Activate()
        {
            int cnt = 0;
            for (int tj = 0; tj < tn; tj++)
                for (int ti = 0; ti < tn; ti++)
                {
                    bool on = false;
                    for (int bb = -1; bb <= 1 && !on; bb++)
                    {
                        int y = tj + bb;
                        if (y < 0 || y >= tn) continue;
                        for (int a = -1; a <= 1; a++)
                        {
                            int x = ti + a;
                            if (x >= 0 && x < tn && wetT[y * tn + x] != 0) { on = true; break; }
                        }
                    }
                    if (on) actL[cnt++] = tj * tn + ti;
                }
            actN = cnt;
        }

        // Hat ein Zellbereich (Rasterindizes) irgendwo Wasser?
        public bool AnyWet(int i0, int j0, int i1, int j1)
        {
            for (int tj = Math.Max(0, j0 / TS); tj <= Math.Min(tn - 1, j1 / TS); tj++)
                for (int ti = Math.Max(0, i0 / TS); ti <= Math.Min(tn - 1, i1 / TS); ti++)
                    if (wetT[tj * tn + ti] != 0) return true;
            return false;
        }

        float NetOut(int k)
        {
            int i = k % n, j = k / n;
            float inL = i > 0 ? fR[k - 1] : 0, inR = i < n - 1 ? fL[k + 1] : 0;
            float inT = j > 0 ? fB[k - n] : 0, inB = j < n - 1 ? fT[k + n] : 0;
            return fL[k] + fR[k] + fT[k] + fB[k] - inL - inR - inT - inB;
        }

        public float X(int i) => i * c - half;

        // Geländehöhe übernehmen; unter Wasser bleibt der Spiegel stehen
        void Rd(int i0, int j0, int i1, int j1, bool keepLevel)
        {
            int V = T.V, st = stride; var h = T.h;
            for (int j = j0; j < j1; j++)
            {
                int row = j * st * V;
                for (int i = i0; i < i1; i++)
                {
                    int k = j * n + i; float nb = h[row + i * st];
                    if (keepLevel && d[k] > 0) d[k] = Mathf.Max(0, d[k] + b[k] - nb);
                    b[k] = nb;
                }
            }
        }
        public void ReadGround(bool keepLevel = true)
        {
            if (!keepLevel || actL == null) { Rd(0, 0, n, n, keepLevel); return; }
            for (int q = 0; q < actN; q++)
            {
                int t = actL[q], i0 = (t % tn) * TS, j0 = (t / tn) * TS;
                Rd(Math.Max(0, i0 - 1), Math.Max(0, j0 - 1), Math.Min(n, i0 + TS + 1), Math.Min(n, j0 + TS + 1), true);
            }
        }

        public bool Update(float dt)
        {
            acc = Mathf.Min(acc + dt, WATER_DT * 3);
            bool stepped = false;
            while (acc >= WATER_DT)
            {
                acc -= WATER_DT;
                ReadGround();
                Step(WATER_DT);
                stepped = true;
            }
            erT += dt;
            if (erT >= ERODE_DT)
            {
                Erode(erT);
                Wetten(erT);
                erT = 0;
            }
            return stepped;
        }

        void MarkWet(int[] arr)
        {
            for (int q = 0; q < arr.Length; q++)
            {
                int k = arr[q];
                if (d[k] > 0) wetT[((k / n) / TS) * tn + ((k % n) / TS)] = 1;
            }
        }

        // heißeste Schleife des Spiels: alle Indizes sind durch die Kachelgrenzen und Randabfragen gesichert,
        // darum ohne Bereichs- und Nullprüfungen übersetzen (spürbar schneller im Browser)
        [Il2CppSetOption(Option.ArrayBoundsChecks, false)]
        [Il2CppSetOption(Option.NullChecks, false)]
        void Step(float dt)
        {
            float area = c * c;
            float K = dt * G * c;
            for (int q = 0; q < actN; q++)
            {
                int t = actL[q], ti0 = (t % tn) * TS, tj0 = (t / tn) * TS, ti1 = Math.Min(n, ti0 + TS), tj1 = Math.Min(n, tj0 + TS);
                for (int j = tj0; j < tj1; j++)
                    for (int i = ti0; i < ti1; i++)
                    {
                        int k = j * n + i;
                        float dk = d[k];
                        if (dk <= 0) { fL[k] = fR[k] = fT[k] = fB[k] = 0; continue; }
                        float H = b[k] + dk;
                        float sp = Mathf.Abs(vx[k]) + Mathf.Abs(vz[k]);
                        float fr = 1 / (1 + dt * (0.025f + 0.035f * sp / Mathf.Max(dk, 0.04f)));
                        float l = 0, r = 0, tt = 0, o = 0;
                        if (i > 0) l = Mathf.Max(0, (fL[k] + K * (H - b[k - 1] - d[k - 1])) * fr);
                        if (i < n - 1) r = Mathf.Max(0, (fR[k] + K * (H - b[k + 1] - d[k + 1])) * fr);
                        if (j > 0) tt = Mathf.Max(0, (fT[k] + K * (H - b[k - n] - d[k - n])) * fr);
                        if (j < n - 1) o = Mathf.Max(0, (fB[k] + K * (H - b[k + n] - d[k + n])) * fr);
                        float sum = l + r + tt + o;
                        if (sum > 0)
                        {
                            float s = Mathf.Min(1, dk * area / (sum * dt));
                            l *= s; r *= s; tt *= s; o *= s;
                        }
                        fL[k] = l; fR[k] = r; fT[k] = tt; fB[k] = o;
                    }
            }
            for (int q = 0; q < actN; q++)
            {
                int t = actL[q], ti0 = (t % tn) * TS, tj0 = (t / tn) * TS, ti1 = Math.Min(n, ti0 + TS), tj1 = Math.Min(n, tj0 + TS);
                byte wet = 0;
                for (int j = tj0; j < tj1; j++)
                    for (int i = ti0; i < ti1; i++)
                    {
                        int k = j * n + i;
                        float inL = i > 0 ? fR[k - 1] : 0, inR = i < n - 1 ? fL[k + 1] : 0;
                        float inT = j > 0 ? fB[k - n] : 0, inB = j < n - 1 ? fT[k + n] : 0;
                        float d0 = d[k];
                        if (d0 <= 0 && inL + inR + inT + inB == 0)
                        {
                            if (vx[k] != 0 || vz[k] != 0) vx[k] = vz[k] = 0;
                            continue;
                        }
                        float d1 = d0 + dt * (inL + inR + inT + inB - fL[k] - fR[k] - fT[k] - fB[k]) / area;
                        if (d1 < 0.012f) d1 = Mathf.Max(0, d1 - dt * 0.004f);
                        float dm = Mathf.Max(0.05f, (d0 + d1) * 0.5f);
                        vx[k] = U.Clamp((inL - fL[k] + fR[k] - inR) * 0.5f / (c * dm), -3, 3);
                        vz[k] = U.Clamp((inT - fT[k] + fB[k] - inB) * 0.5f / (c * dm), -3, 3);
                        d[k] = d1;
                        if (d1 > 0) wet = 1;
                    }
                wetT[t] = wet;
            }
            for (int q = 0; q < fixedK.Length; q++)
            {
                int k = fixedK[q];
                d[k] = Mathf.Max(0, fixLv[q] - b[k]);
            }
            for (int q = 0; q < srcK.Length; q++)
            {
                int k = srcK[q];
                d[k] += dt * srcQ[q] / area;
                float top = srcLv[q] + 1.5f;
                if (b[k] + d[k] > top) d[k] = Mathf.Max(0, top - b[k]);
            }
            if (rim != null)
                for (int q = 0; q < rim.Length; q++)
                {
                    int k = rim[q]; float dk = d[k];
                    if (dk > 0) d[k] = Mathf.Max(0, dk - dt * Mathf.Sqrt(G * dk) * dk / c);
                }
            MarkWet(fixedK);
            MarkWet(srcK);
            Activate();
        }

        // Maschine oder Löffel schiebt Wasser vor sich her (Bugwelle, Sog dahinter)
        public bool Push(float cx, float cz, float hw, float hl, float yaw, float ux, float uz, float strength = 0.4f)
        {
            float r = U.Hypot(hw, hl);
            int i0 = Math.Max(0, Mathf.FloorToInt((cx - r + half) / c)), i1 = Math.Min(n - 1, Mathf.CeilToInt((cx + r + half) / c));
            int j0 = Math.Max(0, Mathf.FloorToInt((cz - r + half) / c)), j1 = Math.Min(n - 1, Mathf.CeilToInt((cz + r + half) / c));
            float cs = Mathf.Cos(yaw), sn = Mathf.Sin(yaw);
            bool any = false;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    int k = j * n + i;
                    if (d[k] < 0.04f) continue;
                    float dx = X(i) - cx, dz = X(j) - cz;
                    float lx = dx * cs - dz * sn, lz = dx * sn + dz * cs;
                    if (Mathf.Abs(lx) > hw || Mathf.Abs(lz) > hl) continue;
                    float q = c * Mathf.Min(d[k], 0.8f) * strength;
                    if (ux > 0) fR[k] = Mathf.Max(fR[k], ux * q); else fL[k] = Mathf.Max(fL[k], -ux * q);
                    if (uz > 0) fB[k] = Mathf.Max(fB[k], uz * q); else fT[k] = Mathf.Max(fT[k], -uz * q);
                    any = true;
                }
            return any;
        }

        // Lose Erde ausspülen, mit der Strömung tragen, im ruhigen Wasser absetzen
        void Erode(float dt)
        {
            int V = T.V, st = stride;
            const int ETS = 16;
            int etn = (V + ETS - 1) / ETS;
            if (_tiles == null) _tiles = new byte[etn * etn];
            var tiles = _tiles;
            bool anyT = false;
            void Touch(int ti, int tj) { tiles[(tj / ETS) * etn + (ti / ETS)] = 1; anyT = true; }
            float total = 0;
            for (int q = 0; q < actN; q++)
            {
                int wt = actL[q], wi0 = (wt % tn) * TS, wj0 = (wt / tn) * TS, wi1 = Math.Min(n, wi0 + TS), wj1 = Math.Min(n, wj0 + TS);
                for (int j = wj0; j < wj1; j++)
                    for (int i = wi0; i < wi1; i++)
                    {
                        int k = j * n + i;
                        float dk = d[k];
                        if (dk < 0.02f)
                        {
                            if (sed[k] > 0) { Settle(i, j, sed[k], Touch); sed[k] = 0; }
                            continue;
                        }
                        float sp = U.Hypot(vx[k], vz[k]);
                        float cap = 0.05f * sp;
                        if (sp > 0.32f && sed[k] < cap)
                        {
                            for (int dj = 0; dj < st; dj++)
                            {
                                int tj = j * st + dj;
                                if (tj >= V) continue;
                                for (int di = 0; di < st; di++)
                                {
                                    int ti = i * st + di;
                                    if (ti >= V) continue;
                                    int tk = tj * V + ti;
                                    float fl = T.fill[tk];
                                    if (fl < 0.002f) continue;
                                    int m = T.fillMat[tk];
                                    bool heavy = m == MAT.GRAVEL || m == MAT.RUBBLE || m == MAT.CONCRETE || m == MAT.ASPHALT;
                                    if (heavy && sp < 1.9f) continue;
                                    if (m == MAT.HOTMIX) continue;
                                    float e = Mathf.Min(fl, (heavy ? 0.004f : 0.03f) * (sp - 0.32f) * dt * (1 - 0.75f * (T.dens[tk] / 255f)));
                                    T.fill[tk] = fl - e;
                                    T.h[tk] -= e;
                                    if (T.fill[tk] < 0.001f) T.fillMat[tk] = 0;
                                    sed[k] += e / (st * st);
                                    Touch(ti, tj);
                                }
                            }
                        }
                        else if (sp < 0.22f && sed[k] > 0)
                        {
                            float dep = sed[k] * Mathf.Min(1, dt * (sp < 0.08f ? 0.22f : 0.15f));
                            sed[k] -= dep;
                            Settle(i, j, dep, Touch);
                        }
                        total += sed[k];
                    }
            }
            sedTotal = total;
            if (total > 1e-5f) Advect(dt);
            if (anyT)
            {
                for (int q = 0; q < tiles.Length; q++)
                {
                    if (tiles[q] == 0) continue;
                    tiles[q] = 0;
                    int i0 = (q % etn) * ETS, j0 = (q / etn) * ETS, i1 = i0 + ETS - 1, j1 = j0 + ETS - 1;
                    T.MarkDirty(Math.Max(0, i0 - 1), Math.Max(0, j0 - 1), Math.Min(T.N, i1 + 1), Math.Min(T.N, j1 + 1));
                    T.MarkRelax(Math.Max(0, i0 - 2), Math.Max(0, j0 - 2), Math.Min(T.N, i1 + 2), Math.Min(T.N, j1 + 2));
                }
            }
        }

        void Settle(int i, int j, float dep, Action<int, int> touch)
        {
            int V = T.V, st = stride;
            for (int dj = 0; dj < st; dj++)
            {
                int tj = j * st + dj;
                if (tj >= V) continue;
                for (int di = 0; di < st; di++)
                {
                    int ti = i * st + di;
                    if (ti >= V) continue;
                    T.Add(tj * V + ti, dep, MAT.SOIL);
                    touch(ti, tj);
                }
            }
        }

        // Schwebstoff mit der Strömung verfrachten (semi-Lagrange)
        void Advect(float dt)
        {
            for (int q = 0; q < actN; q++)
            {
                int t = actL[q], i0 = (t % tn) * TS, j0 = (t / tn) * TS, i1 = Math.Min(n, i0 + TS), j1 = Math.Min(n, j0 + TS);
                for (int j = j0; j < j1; j++)
                    for (int i = i0; i < i1; i++)
                    {
                        int k = j * n + i;
                        float fx = U.Clamp(i - vx[k] * dt / c, 0, n - 1.001f), fz = U.Clamp(j - vz[k] * dt / c, 0, n - 1.001f);
                        int ia = (int)fx, ja = (int)fz; float u = fx - ia, v = fz - ja;
                        int a = ja * n + ia;
                        sed2[k] = (sed[a] * (1 - u) + sed[a + 1] * u) * (1 - v) + (sed[a + n] * (1 - u) + sed[a + n + 1] * u) * v;
                    }
            }
            for (int q = 0; q < actN; q++)
            {
                int t = actL[q], i0 = (t % tn) * TS, j0 = (t / tn) * TS, i1 = Math.Min(n, i0 + TS), j1 = Math.Min(n, j0 + TS);
                for (int j = j0; j < j1; j++) Array.Copy(sed2, j * n + i0, sed, j * n + i0, i1 - i0);
            }
        }

        public int Idx(float x, float z)
        {
            int i = Mathf.RoundToInt((x + half) / c), j = Mathf.RoundToInt((z + half) / c);
            if (i < 0 || j < 0 || i >= n || j >= n) return -1;
            return j * n + i;
        }

        // Wasserspiegel (null = trocken)
        public float? LevelAt(float x, float z)
        {
            int k = Idx(x, z);
            if (k < 0 || d[k] < 0.02f) return null;
            return b[k] + d[k];
        }
    }
}
