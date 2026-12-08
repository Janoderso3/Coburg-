// Natur-Karte (256 × 256 m), Erzeugung (Port von js/natur.js, Teil 1): Berge mit Serpentinenstraße, Hügel,
// Wälder, ein Fluss durch einen See, zwei Bäche, Kiesgrube und Feldwege.
// Gerechnet wird in double wie in JavaScript, damit die Karte genau gleich aussieht.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Bau
{
    public class River
    {
        public string name;
        public double[][] pts;
        public double w, depth, slope, l0, l1, speed;
        public double[][] fords;
        public int n;
        public float[] x, z, s, lv, tx, tz, fd;
        public double[] box;
        double gx0, gz0;
        int gw, gh;
        int[][] cells;

        public River(string name, double[][] pts, double w, double depth, double slope, double l0, double l1, double speed, double[][] fords)
        {
            this.name = name; this.pts = pts; this.w = w; this.depth = depth; this.slope = slope;
            this.l0 = l0; this.l1 = l1; this.speed = speed; this.fords = fords ?? new double[0][];
            Sample();
        }

        void Sample()
        {
            var P = pts;
            var xs = new List<double>(); var zs = new List<double>();
            for (int i = 0; i < P.Length - 1; i++)
            {
                var p0 = P[Math.Max(0, i - 1)]; var p1 = P[i]; var p2 = P[i + 1]; var p3 = P[Math.Min(P.Length - 1, i + 2)];
                int cnt = Math.Max(2, (int)Math.Ceiling(U.Hypot(p2[0] - p1[0], p2[1] - p1[1]) / 0.4));
                for (int k = 0; k < cnt; k++)
                {
                    double t = (double)k / cnt, t2 = t * t, t3 = t2 * t;
                    double Cr(double a, double b, double c, double d) => 0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3);
                    xs.Add(Cr(p0[0], p1[0], p2[0], p3[0]));
                    zs.Add(Cr(p0[1], p1[1], p2[1], p3[1]));
                }
            }
            xs.Add(P[P.Length - 1][0]);
            zs.Add(P[P.Length - 1][1]);
            n = xs.Count;
            x = new float[n]; z = new float[n];
            for (int i = 0; i < n; i++) { x[i] = (float)xs[i]; z[i] = (float)zs[i]; }
            s = new float[n]; lv = new float[n]; tx = new float[n]; tz = new float[n]; fd = new float[n];
            for (int i = 0; i < n; i++)
                foreach (var f in fords)
                    fd[i] = (float)Math.Max(fd[i], U.Smoothstep(f[2] + 4, f[2], U.Hypot(xs[i] - f[0], zs[i] - f[1])));
            for (int i = 1; i < n; i++) s[i] = (float)(s[i - 1] + U.Hypot(xs[i] - xs[i - 1], zs[i] - zs[i - 1]));
            for (int i = 0; i < n; i++)
            {
                int a = Math.Max(0, i - 1), b = Math.Min(n - 1, i + 1);
                double dx = xs[b] - xs[a], dz = zs[b] - zs[a], l = U.Hypot(dx, dz);
                if (l == 0) l = 1;
                tx[i] = (float)(dx / l);
                tz[i] = (float)(dz / l);
            }
            // Wasserspiegel: fällt bis zum Teich, im Teich eben, danach weiter
            double total = s[n - 1];
            double sIn = -1, sOut = -1;
            for (int i = 0; i < n; i++)
            {
                if (NaturGen.PondU(xs[i], zs[i]) < 1)
                {
                    if (sIn < 0) sIn = s[i];
                    sOut = s[i];
                }
            }
            var PL = NaturGen.POND.level;
            for (int i = 0; i < n; i++)
            {
                double si = s[i];
                if (sIn < 0) lv[i] = (float)U.Lerp(l0, l1, si / total);
                else if (si <= sIn) lv[i] = (float)U.Lerp(l0, PL, si / Math.Max(1e-3, sIn));
                else if (si <= sOut) lv[i] = (float)PL;
                else lv[i] = (float)U.Lerp(PL, l1, (si - sOut) / Math.Max(1e-3, total - sOut));
            }
            double x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9;
            for (int i = 0; i < n; i++)
            {
                x0 = Math.Min(x0, x[i]); x1 = Math.Max(x1, x[i]);
                z0 = Math.Min(z0, z[i]); z1 = Math.Max(z1, z[i]);
            }
            box = new[] { x0, x1, z0, z1 };
            // Raster (4 m) mit den Abschnitten in Reichweite
            const double GC = 4, R = 12;
            gx0 = x0 - R; gz0 = z0 - R;
            gw = (int)Math.Ceiling((x1 - x0 + 2 * R) / GC) + 1;
            gh = (int)Math.Ceiling((z1 - z0 + 2 * R) / GC) + 1;
            var lists = new List<int>[gw * gh];
            for (int i = 0; i < lists.Length; i++) lists[i] = new List<int>();
            for (int i = 0; i < n - 1; i++)
            {
                double ax = Math.Min(x[i], x[i + 1]) - R, bx = Math.Max(x[i], x[i + 1]) + R;
                double az = Math.Min(z[i], z[i + 1]) - R, bz = Math.Max(z[i], z[i + 1]) + R;
                for (int cz = (int)Math.Floor((az - gz0) / GC); cz <= (int)Math.Floor((bz - gz0) / GC); cz++)
                    for (int cx = (int)Math.Floor((ax - gx0) / GC); cx <= (int)Math.Floor((bx - gx0) / GC); cx++)
                        if (cx >= 0 && cz >= 0 && cx < gw && cz < gh) lists[cz * gw + cx].Add(i);
            }
            cells = new int[lists.Length][];
            for (int i = 0; i < lists.Length; i++) cells[i] = lists[i].ToArray();
        }

        public struct Near { public double d, lv, fx, fz, f; }

        // Abstand zur Mittellinie, Wasserspiegel und Fließrichtung am nächsten Punkt
        public bool NearAt(double px, double pz, double maxD, ref Near o)
        {
            var b = box;
            if (px < b[0] - maxD || px > b[1] + maxD || pz < b[2] - maxD || pz > b[3] + maxD) return false;
            double best = maxD * maxD, bt = 0;
            int bi = -1;
            int[] list = null;
            if (maxD <= 12)
            {
                int cx = (int)Math.Floor((px - gx0) / 4), cz = (int)Math.Floor((pz - gz0) / 4);
                if (cx < 0 || cz < 0 || cx >= gw || cz >= gh) return false;
                list = cells[cz * gw + cx];
            }
            int cnt = list != null ? list.Length : n - 1;
            for (int q = 0; q < cnt; q++)
            {
                int i = list != null ? list[q] : q;
                double ax = x[i], az = z[i];
                double ex = px - ax, ez = pz - az;
                if (ex * ex + ez * ez > best + 1.2 * Math.Sqrt(best) + 0.4) continue;
                double dx = x[i + 1] - ax, dz = z[i + 1] - az;
                double den = dx * dx + dz * dz;
                double t = (ex * dx + ez * dz) / (den != 0 ? den : 1e-6);
                t = t < 0 ? 0 : t > 1 ? 1 : t;
                double qx = ax + dx * t - px, qz = az + dz * t - pz;
                double d2 = qx * qx + qz * qz;
                if (d2 < best) { best = d2; bi = i; bt = t; }
            }
            if (bi < 0) return false;
            o.d = Math.Sqrt(best);
            o.lv = U.Lerp(lv[bi], lv[bi + 1], bt);
            o.fx = tx[bi];
            o.fz = tz[bi];
            o.f = U.Lerp(fd[bi], fd[bi + 1], bt);
            return true;
        }

        // Querschnitt: Sohle als Mulde, darüber die Uferböschung; in der Furt breit und flach
        public double Profile(double d, double level, double f = 0)
        {
            double ww = U.Lerp(w, 3.8, f), dp = U.Lerp(depth, 0.38, f), sl = U.Lerp(slope, 0.18, f);
            if (d < ww) return level - 0.05 - dp * NaturGen.Bowl(d / ww);
            return level - 0.05 + (d - ww) * sl;
        }
    }

    public static class NaturGen
    {
        public const double HALF = 128;

        public class Pond { public double x = 22, z = 6, rx = 12, rz = 8, depth = 2.2, slope = 0.25, level = -0.6, fx = 0.55, fz = 0.83, speed = 0.1; }
        public static readonly Pond POND = new Pond();
        public static double PondU(double x, double z) => U.Hypot((x - POND.x) / POND.rx, (z - POND.z) / POND.rz);
        // Mulde mit weichem Übergang zum Ufer (Kosinusform)
        public static double Bowl(double u) => 0.5 * (1 + Math.Cos(Math.PI * Math.Min(1, u)));
        static double PondProfile(double u)
        {
            if (u < 1) return POND.level - 0.05 - POND.depth * Bowl(u);
            return POND.level - 0.05 + (u - 1) * Math.Min(POND.rx, POND.rz) * POND.slope;
        }

        static double[] V2(double a, double b) => new[] { a, b };
        static double[] V3(double a, double b, double c) => new[] { a, b, c };

        public static readonly River[] RIVERS =
        {
            new River("Fluss", new[] { V2(-6, -128), V2(-2, -116), V2(6, -104), V2(3, -92), V2(-2, -82), V2(2, -72), V2(6, -64), V2(6, -58), V2(10, -50), V2(7, -41), V2(3, -33), V2(5, -24), V2(11, -15), V2(16, -6), V2(20, 2), V2(24, 8), V2(29, 14), V2(35, 20), V2(42, 25), V2(50, 29), V2(57, 31), V2(64, 31), V2(74, 34), V2(86, 32), V2(98, 37), V2(110, 44), V2(120, 46), V2(128, 47) },
                2.8, 1.2, 0.3, -0.32, -1.0, 0.75, new[] { V3(4.2, -36, 3), V3(46, 27, 3) }),
            new River("Bach", new[] { V2(-128, -34), V2(-118, -30), V2(-106, -22), V2(-94, -24), V2(-82, -18), V2(-72, -19), V2(-64, -16), V2(-58, -16), V2(-50, -11), V2(-41, -14), V2(-32, -8), V2(-24, -12), V2(-15, -6), V2(-6, -9), V2(2, -4), V2(9, -1), V2(13, 3) },
                1.2, 0.55, 0.35, -0.22, -0.6, 0.55, new[] { V3(-3.6, -7.8, 1.5) }),
            new River("Wiesenbach", new[] { V2(-44, 128), V2(-40, 116), V2(-34, 106), V2(-32, 94), V2(-26, 84), V2(-24, 74), V2(-22, 64), V2(-22, 57), V2(-15, 49), V2(-6, 42), V2(1, 35), V2(8, 28), V2(14, 20), V2(18, 13) },
                1.0, 0.45, 0.35, -0.2, -0.6, 0.45, new[] { V3(5.4, 30.8, 1.5) }),
        };

        // Enden am Spielfeldrand: dort laufen Flussbett und Wasser in die Kulisse weiter
        public class Exit { public River rv; public double x, z, dx, dz, lv; public int flow; }
        public static readonly List<Exit> EXITS = BuildExits();
        static List<Exit> BuildExits()
        {
            var l = new List<Exit>();
            foreach (var r in RIVERS)
            {
                for (int end = 0; end < 2; end++)
                {
                    int i = end == 1 ? r.n - 1 : 0;
                    if (Math.Max(Math.Abs(r.x[i]), Math.Abs(r.z[i])) < HALF - 0.01) continue; // endet im See
                    int s = end == 1 ? 1 : -1;
                    l.Add(new Exit { rv = r, x = r.x[i], z = r.z[i], dx = r.tx[i] * s, dz = r.tz[i] * s, lv = r.lv[i], flow = s });
                }
            }
            return l;
        }
        // halbe Breite des Flussbetts bis zur Grasnarbe
        public static double Corridor(River rv, double lv) => rv.w + (0.02 - lv) / rv.slope;

        public struct WaterInfo { public double y, lv, fx, fz, sp; }
        // Gewässer an einer Stelle: tiefstes Profil (Teich, Fluss oder Bach), Spiegel, Strömung
        public static WaterInfo WaterAt(double x, double z, double maxD = 10)
        {
            var o = new WaterInfo { y = double.PositiveInfinity };
            double u = PondU(x, z);
            if (u < 2.5)
            {
                o.y = PondProfile(u);
                o.lv = POND.level;
                o.fx = POND.fx; o.fz = POND.fz; o.sp = POND.speed;
            }
            var nr = new River.Near();
            foreach (var r in RIVERS)
            {
                if (!r.NearAt(x, z, maxD, ref nr)) continue;
                double y = r.Profile(nr.d, nr.lv, nr.f);
                if (y < o.y)
                {
                    o.y = y;
                    o.lv = nr.lv;
                    o.fx = nr.fx; o.fz = nr.fz;
                    o.sp = r.speed * (1 - 0.5 * U.Clamp(nr.d / r.w, 0, 1));
                }
            }
            return o;
        }

        // ---------------- Gelände ----------------
        struct Hill { public double x, z, h, r2; public Hill(double x, double z, double h, double r2) { this.x = x; this.z = z; this.h = h; this.r2 = r2; } }
        static readonly Hill[] HILLS =
        {
            new Hill(-42, 36, 6.0, 320), new Hill(40, -40, 5.0, 260), new Hill(-34, -40, 3.5, 200), new Hill(46, 50, 3.0, 160),
            new Hill(-50, 6, 2.2, 120), new Hill(14, 46, 2.0, 45), new Hill(26, -24, 1.6, 50),
            // äußerer Ring der großen Karte: Hügel zwischen den Bergen
            new Hill(-42, -100, 5.0, 520), new Hill(36, 102, 6.0, 620), new Hill(108, 14, 4.5, 420), new Hill(-108, 22, 5.0, 460),
            new Hill(48, -108, 4.0, 380), new Hill(-64, 118, 3.5, 300), new Hill(114, -34, 3.0, 260), new Hill(72, -42, 3.5, 300),
            new Hill(-70, -52, 3.0, 280), new Hill(8, 96, 3.5, 300), new Hill(-118, -122, 4.0, 300), new Hill(120, 120, 4.0, 300),
        };

        // ---------------- Berge ----------------
        public class Mountain { public double x, z, h, r, sd, face, stretch; }
        public static readonly Mountain[] MOUNTAINS =
        {
            new Mountain { x = -88, z = 88, h = 22, r = 44, sd = 1, face = Math.Atan2(-88, 88), stretch = 0.45 }, // Serpentinenberg
            new Mountain { x = 86, z = -84, h = 24, r = 40, sd = 2 }, // hoher, steiler Berg ohne Weg
            new Mountain { x = 92, z = 86, h = 11, r = 32, sd = 3 },
            new Mountain { x = -94, z = -84, h = 13, r = 34, sd = 4 },
        };
        public static double MountainH(double x, double z)
        {
            double h = 0;
            foreach (var M in MOUNTAINS)
            {
                double dx = x - M.x, dz = z - M.z;
                double ext = M.r * (1.2 + M.stretch);
                if (Math.Abs(dx) > ext || Math.Abs(dz) > ext) continue;
                double d = U.Hypot(dx, dz);
                // Grate und Rinnen: Radius je Richtung etwas anders
                double a = Math.Atan2(dz, dx);
                double rr = M.r * (1 + 0.1 * Math.Sin(a * 3 + M.sd) + 0.06 * Math.Sin(a * 7 + M.sd * 2));
                // flachere Seite (Straßenseite): dort weiter auslaufend
                if (M.stretch != 0) { double c = Math.Max(0, Math.Cos(a - M.face)); rr *= 1 + M.stretch * c * c; }
                double u = d / rr;
                if (u >= 1) continue;
                double t = 1 - u;
                double m = M.h * t * t * (3 - 2 * t);
                m *= 0.92 + 0.16 * Noise.N2(x * 0.05 + M.sd * 7, z * 0.05);
                m += 1.1 * t * Noise.Fbm(x * 0.09 + M.sd, z * 0.09 - M.sd, 3); // felsige, unruhige Oberfläche
                h += m;
            }
            return h;
        }
        // Gelände ohne Wege, Gewässer und Haufen
        public static double BaseHeight(double x, double z)
        {
            double h = 0.3 * Noise.Fbm(x / 20 + 3.3, z / 20 - 1.7, 3) + 0.09 * Noise.Fbm(x / 6 + 8, z / 6 + 2, 2) + 0.12;
            foreach (var H in HILLS) h += H.h * Math.Exp(-((x - H.x) * (x - H.x) + (z - H.z) * (z - H.z)) / H.r2);
            return h + MountainH(x, z);
        }

        // ---------------- Serpentinenstraße ----------------
        // Die Straße steigt gleichmäßig (10 %) und sucht sich dabei am Hang die passende Richtung;
        // nach jedem Abschnitt eine Spitzkehre bergauf. Am Gipfel ein ebener Platz.
        public const double ROAD_HW = 2.7, ROAD_BLEND = 6, HAIRPIN_W = 1.6;
        public class RoadData
        {
            public List<double[]> pts; // x, z, y, halbe Breite
            public double top;
            public double[] summit;
            public double gx0, gz0;
            public int gw, gh;
            public int[][] cells;
            public double[] start;
        }
        public static readonly RoadData ROAD = BuildRoad();
        static RoadData BuildRoad()
        {
            var M = MOUNTAINS[0];
            const double grade = 0.1, RHO = 7, OFF = -0.8;
            double fa = M.face;
            double[] P(double rr, double th) => new[] { M.x + Math.Cos(fa + th) * rr, M.z + Math.Sin(fa + th) * rr };
            double F(double rr, double th = 0) { var p = P(rr, th); return BaseHeight(p[0], p[1]); }
            var pts2 = new List<double[]>(); var wid = new List<double>();
            double len = 0;
            void Add(double[] p, double w = ROAD_HW)
            {
                if (pts2.Count > 0) { var q = pts2[pts2.Count - 1]; len += U.Hypot(p[0] - q[0], p[1] - q[1]); }
                pts2.Add(p);
                wid.Add(w);
            }
            // Zufahrt von außen gerade auf den Hang
            double rOut = M.r * (1 + M.stretch) * 1.02;
            double r = M.r * (1 + M.stretch) * 0.8, th0 = -0.55;
            int dir = 1;
            double thv = th0;
            for (int q = 0; q <= 10; q++) Add(P(U.Lerp(rOut, r, q / 10.0), thv));
            double y0 = F(rOut, thv);
            double YAt() => y0 + grade * len;
            // Abschnitte quer zum Hang, dazwischen Spitzkehren bergauf
            for (int leg = 0; leg < 12 && r - 2 * RHO > 9; leg++)
            {
                double r1 = r - 2 * RHO;
                double need = F(r1, 0) + OFF - YAt();
                double L = need / grade - Math.PI * RHO;
                double thEnd = thv + dir * Math.Max(0.25, L / r);
                thEnd = Math.Max(-1.15, Math.Min(1.15, thEnd));
                int cnt = Math.Max(2, (int)Math.Ceiling(Math.Abs(thEnd - thv) * r / 1.2));
                for (int q = 1; q <= cnt; q++) Add(P(r, U.Lerp(thv, thEnd, (double)q / cnt)));
                thv = thEnd;
                // Spitzkehre: Halbkreis nach vorn ausholend, endet 2·RHO weiter oben am Hang
                double[] er = { Math.Cos(fa + thv), Math.Sin(fa + thv) }, et = { -Math.Sin(fa + thv) * dir, Math.Cos(fa + thv) * dir };
                double[] C = { M.x + er[0] * (r - RHO), M.z + er[1] * (r - RHO) };
                for (int q = 1; q <= 12; q++)
                {
                    double ph = (Math.PI * q) / 12;
                    // Kurvenverbreiterung: in der Kehre braucht ein 12-m-Bus fast die doppelte Fahrbahnbreite
                    Add(new[] { C[0] + RHO * (Math.Cos(ph) * er[0] + Math.Sin(ph) * et[0]), C[1] + RHO * (Math.Cos(ph) * er[1] + Math.Sin(ph) * et[1]) }, ROAD_HW + HAIRPIN_W);
                }
                r = r1;
                dir = -dir;
            }
            // letzter Abschnitt zum Gipfelplatz
            var last = pts2[pts2.Count - 1];
            double[] sm = { M.x + Math.Cos(fa) * 4, M.z + Math.Sin(fa) * 4 };
            for (int q = 1; q <= 8; q++) Add(new[] { U.Lerp(last[0], sm[0], q / 8.0), U.Lerp(last[1], sm[1], q / 8.0) });
            var pts = new List<double[]>();
            var sA = new List<double>();
            double acc = 0;
            for (int q = 0; q < pts2.Count; q++)
            {
                if (q > 0) acc += U.Hypot(pts2[q][0] - pts2[q - 1][0], pts2[q][1] - pts2[q - 1][1]);
                sA.Add(acc);
            }
            for (int q = 0; q < pts2.Count; q++)
            {
                // Verbreiterung läuft vor und nach der Kehre über 8 m aus
                double w = wid[q];
                for (int o = 0; o < pts2.Count; o++) if (wid[o] > ROAD_HW) w = Math.Max(w, wid[o] - (HAIRPIN_W * Math.Abs(sA[o] - sA[q])) / 8);
                pts.Add(new[] { pts2[q][0], pts2[q][1], y0 + grade * sA[q], w });
            }
            double topY = pts[pts.Count - 1][2];
            // Raster 4 m: Abschnitte in Reichweite
            const double GC = 4, R = ROAD_HW + HAIRPIN_W + ROAD_BLEND + 1;
            double x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9;
            foreach (var p in pts) { x0 = Math.Min(x0, p[0]); x1 = Math.Max(x1, p[0]); z0 = Math.Min(z0, p[1]); z1 = Math.Max(z1, p[1]); }
            double gx0 = x0 - R, gz0 = z0 - R;
            int gw = (int)Math.Ceiling((x1 - x0 + 2 * R) / GC) + 1, gh = (int)Math.Ceiling((z1 - z0 + 2 * R) / GC) + 1;
            var lists = new List<int>[gw * gh];
            for (int i = 0; i < lists.Length; i++) lists[i] = new List<int>();
            for (int i = 0; i < pts.Count - 1; i++)
            {
                double ax = pts[i][0], az = pts[i][1], bx = pts[i + 1][0], bz = pts[i + 1][1];
                for (int cz = (int)Math.Floor((Math.Min(az, bz) - R - gz0) / GC); cz <= (int)Math.Floor((Math.Max(az, bz) + R - gz0) / GC); cz++)
                    for (int cx = (int)Math.Floor((Math.Min(ax, bx) - R - gx0) / GC); cx <= (int)Math.Floor((Math.Max(ax, bx) + R - gx0) / GC); cx++)
                        if (cx >= 0 && cz >= 0 && cx < gw && cz < gh) lists[cz * gw + cx].Add(i);
            }
            var cells = new int[lists.Length][];
            for (int i = 0; i < lists.Length; i++) cells[i] = lists[i].ToArray();
            return new RoadData { pts = pts, top = topY, summit = sm, gx0 = gx0, gz0 = gz0, gw = gw, gh = gh, cells = cells, start = pts[0] };
        }

        // Straße an einer Stelle: w = Anteil Straße (1 auf der Fahrbahn), y = Fahrbahnhöhe, d = Abstand zur Mitte
        public struct RoadInfo { public double w, y, d, hw; }
        public static RoadInfo RoadAt(double x, double z)
        {
            var R = ROAD;
            var o = new RoadInfo { w = 0, d = 1e9, hw = ROAD_HW };
            int cx = (int)Math.Floor((x - R.gx0) / 4), cz = (int)Math.Floor((z - R.gz0) / 4);
            if (cx < 0 || cz < 0 || cx >= R.gw || cz >= R.gh) return o;
            var list = R.cells[cz * R.gw + cx];
            double sw = 0, swy = 0;
            for (int q = 0; q < list.Length; q++)
            {
                int i = list[q];
                var a = R.pts[i]; var b = R.pts[i + 1];
                double dx = b[0] - a[0], dz = b[1] - a[1];
                double den = dx * dx + dz * dz;
                double t = ((x - a[0]) * dx + (z - a[1]) * dz) / (den != 0 ? den : 1e-6);
                t = t < 0 ? 0 : t > 1 ? 1 : t;
                double d = U.Hypot(a[0] + dx * t - x, a[1] + dz * t - z);
                double hw = a[3] + (b[3] - a[3]) * t;
                double dr = d - hw + ROAD_HW;
                if (dr < o.d) { o.d = dr; o.hw = hw; }
                double w = d <= hw ? 1 : 1 - (d - hw) / ROAD_BLEND;
                if (w <= 0) continue;
                w = w * w * (3 - 2 * w);
                sw += w; swy += w * (a[2] + (b[2] - a[2]) * t);
                if (w > o.w) o.w = w;
            }
            // Gipfelplatz
            double ds = U.Hypot(x - R.summit[0], z - R.summit[1]);
            if (ds < 9 + ROAD_BLEND)
            {
                double w = ds <= 9 ? 1 : 1 - (ds - 9) / ROAD_BLEND;
                w = w * w * (3 - 2 * w);
                sw += w * 2; swy += w * 2 * R.top;
                if (w > o.w) o.w = w;
                if (ds < 9) o.d = Math.Min(o.d, 0);
            }
            o.y = sw > 0 ? swy / sw : 0;
            return o;
        }

        public class Heap { public double x, z, r, h; public Heap(double x, double z, double r, double h) { this.x = x; this.z = z; this.r = r; this.h = h; } }
        public static readonly Heap[] HEAPS = { new Heap(-6, 22, 5, 2.4), new Heap(24, -32, 4, 1.8), new Heap(66, -56, 5, 2.2), new Heap(-60, 40, 4.5, 2.0) };
        public static Heap HEAP => HEAPS[0];
        public static readonly Heap PIT = new Heap(-30, 30, 10, 0.4); // Kiesgrube in den Hang gegraben (h = Sohle)
        public static readonly Heap[] GRAVELS = { new Heap(-32, 33, 4.5, 2.3), new Heap(-24, 28, 3.2, 1.5), new Heap(-34, 24, 2.6, 1.1) };
        public static Heap GRAVEL => GRAVELS[0];

        // Feldwege (Mittellinien), halbe Breite 1,5 m
        public static readonly double[][][] PATHS =
        {
            new[] { V2(-8, 4), V2(-14, 14), V2(-20, 22), V2(-25, 25) },
            new[] { V2(-8, 4), V2(-6, -8), V2(-1, -20), V2(3, -31), V2(4.2, -36), V2(6, -42), V2(14, -48), V2(26, -50), V2(36, -46) },
            new[] { V2(-8, 4), V2(0, 14), V2(4, 24), V2(5.4, 30.8), V2(12, 36), V2(26, 36), V2(38, 34), V2(46, 27), V2(52, 20), V2(56, 12), V2(72, 4), V2(90, 8), V2(104, 0) },
            // zur Serpentinenstraße am Berg im Nordwesten
            new[] { V2(-25, 25), V2(-33, 33), V2(-40, 40), V2(ROAD.start[0], ROAD.start[1]) },
            // zum Erdhaufen und zum hohen Berg im Südosten
            new[] { V2(36, -46), V2(48, -54), V2(60, -60), V2(70, -66) },
            // Südwesten: zum Berg am Bach
            new[] { V2(-1, -20), V2(-24, -30), V2(-46, -42), V2(-66, -56) },
        };
        public static readonly List<double[]> PSEG = BuildPSeg();
        static List<double[]> BuildPSeg()
        {
            var l = new List<double[]>();
            foreach (var P in PATHS) for (int i = 0; i < P.Length - 1; i++) l.Add(new[] { P[i][0], P[i][1], P[i + 1][0], P[i + 1][1] });
            return l;
        }
        // Abstand zum nächsten Feldweg (nur bis 6 m genau, weiter weg 1e9). Raster 4 m für schnelle Abfragen.
        const double PG_GC = 4;
        static int pgN;
        static readonly int[][] PG = BuildPG();
        static int[][] BuildPG()
        {
            const double R = 6;
            pgN = (int)Math.Ceiling((2 * HALF) / PG_GC) + 1;
            int n = pgN;
            var lists = new List<int>[n * n];
            for (int i = 0; i < lists.Length; i++) lists[i] = new List<int>();
            for (int q = 0; q < PSEG.Count; q++)
            {
                var s = PSEG[q];
                double ax = s[0], az = s[1], bx = s[2], bz = s[3];
                for (int cz = (int)Math.Floor((Math.Min(az, bz) - R + HALF) / PG_GC); cz <= (int)Math.Floor((Math.Max(az, bz) + R + HALF) / PG_GC); cz++)
                    for (int cx = (int)Math.Floor((Math.Min(ax, bx) - R + HALF) / PG_GC); cx <= (int)Math.Floor((Math.Max(ax, bx) + R + HALF) / PG_GC); cx++)
                        if (cx >= 0 && cz >= 0 && cx < n && cz < n) lists[cz * n + cx].Add(q);
            }
            var cells = new int[lists.Length][];
            for (int i = 0; i < lists.Length; i++) cells[i] = lists[i].ToArray();
            return cells;
        }
        public static double PathDist(double x, double z)
        {
            int cx = (int)Math.Floor((x + HALF) / PG_GC), cz = (int)Math.Floor((z + HALF) / PG_GC);
            if (cx < 0 || cz < 0 || cx >= pgN || cz >= pgN) return 1e9;
            var list = PG[cz * pgN + cx];
            double best = 1e9;
            for (int q = 0; q < list.Length; q++)
            {
                var s = PSEG[list[q]];
                double ax = s[0], az = s[1], bx = s[2], bz = s[3];
                double dx = bx - ax, dz = bz - az;
                double t = ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz);
                t = t < 0 ? 0 : t > 1 ? 1 : t;
                double d = U.Hypot(ax + dx * t - x, az + dz * t - z);
                if (d < best) best = d;
            }
            return best;
        }

        // Startplätze der Fahrzeuge (x, z, Gierwinkel)
        public static readonly double[][] STARTS = { V3(-12, 1, 2.6), V3(-3, 8, Math.PI), V3(-16, 8, Math.PI / 2), V3(-20, -2, Math.PI / 2) };
        public static List<double[]> Fords()
        {
            var l = new List<double[]>();
            foreach (var r in RIVERS) l.AddRange(r.fords);
            return l;
        }

        public static double ForestMask(double x, double z)
        {
            double nw = U.Smoothstep(-26, -32, z + 5 * Noise.N2(x * 0.08, 3.1)) * U.Smoothstep(-8, -14, x + 5 * Noise.N2(z * 0.08, 7.3));
            double ne = U.Smoothstep(28, 34, x + 5 * Noise.N2(z * 0.07, 1.7)) * U.Smoothstep(-2, -8, z + 5 * Noise.N2(x * 0.07, 5.2));
            double se = U.Smoothstep(36, 42, z + 4 * Noise.N2(x * 0.09, 2.2)) * U.Smoothstep(30, 36, x + 4 * Noise.N2(z * 0.09, 8.1));
            double sw = U.Smoothstep(46, 52, z + 4 * Noise.N2(x * 0.09, 6.6)) * U.Smoothstep(-44, -50, x + 4 * Noise.N2(z * 0.09, 0.4));
            double w = U.Smoothstep(-50, -56, x + 3 * Noise.N2(z * 0.1, 9.9)) * U.Smoothstep(20, 14, Math.Abs(z - 4));
            // große Karte: Wald an den Bergflanken und Waldstücke im äußeren Ring
            double mt = 0;
            for (int q = 0; q < MOUNTAINS.Length; q++)
            {
                var M = MOUNTAINS[q];
                double u = U.Hypot(x - M.x, z - M.z) / M.r;
                mt = Math.Max(mt, U.Smoothstep(1.15, 0.95, u + 0.1 * Noise.N2(x * 0.08, z * 0.08 + q)) * U.Smoothstep(0.22, 0.4, u));
            }
            double ring = U.Smoothstep(66, 76, Math.Max(Math.Abs(x), Math.Abs(z)));
            double patches = ring * U.Smoothstep(0.08, 0.22, Noise.Fbm(x * 0.022 + 5.1, z * 0.022 - 3.7, 3));
            return Math.Max(Math.Max(Math.Max(nw, ne), Math.Max(se, sw)), Math.Max(Math.Max(w, mt), patches));
        }

        public static GenResult Gen(double x, double z)
        {
            double h = BaseHeight(x, z);
            double e = Math.Max(Math.Abs(x), Math.Abs(z));
            h = U.Lerp(h, 0, U.Smoothstep(HALF - 4.5, HALF - 0.5, e));
            int surf = 0;
            if (ForestMask(x, z) > 0.5) surf = SURF.FOREST;
            // Serpentinenstraße: Fahrbahn eben in den Hang geschnitten bzw. aufgeschüttet
            var rd = RoadAt(x, z);
            if (rd.w > 0)
            {
                h = U.Lerp(h, rd.y, rd.w);
                if (rd.d < ROAD_HW) surf = SURF.PATH;
                else if (surf == SURF.FOREST && rd.d < ROAD_HW + 2.5) surf = 0;
            }
            // Kiesgrube: ebene Sohle, in den Hang geschnitten
            double dp = U.Hypot(x - PIT.x, z - PIT.z);
            double pit = 0;
            if (dp < PIT.r + 3 && h > PIT.h)
            {
                pit = 1 - U.Smoothstep(PIT.r - 1, PIT.r + 3, dp + 0.8 * Noise.N2(x * 0.4, z * 0.4));
                h = U.Lerp(h, PIT.h, pit);
                if (pit > 0.5) surf = SURF.SAND; // sandige Grubensohle
            }
            // Feldweg
            double pd = PathDist(x, z);
            if (pd < 1.5 && pit < 0.5) surf = pd < 0.3 ? 0 : SURF.PATH;
            // Flussbett, See und Bäche einschneiden
            var w = WaterAt(x, z, 10);
            double bed = 0;
            if (w.y < h - 0.005)
            {
                h = w.y;
                if (w.y < w.lv - 0.03) { surf = SURF.BED; bed = 0.15 * U.Smoothstep(w.lv - 0.03, w.lv - 0.2, w.y); }
                else if (w.y < w.lv + 0.5) surf = SURF.SAND;
                else if ((surf == SURF.FOREST || surf == SURF.PATH) && w.y < w.lv + 1.2) surf = 0;
            }
            // Erdhaufen (loser Boden) für den Radlader
            double fill = 0;
            foreach (var HP in HEAPS)
            {
                double dh = U.Hypot(x - HP.x, z - HP.z);
                if (dh < HP.r)
                {
                    double f = HP.h * Math.Pow(1 - dh / HP.r, 1.15) * (0.92 + 0.08 * Noise.Fbm(x, z, 1));
                    fill += f; h += f;
                }
            }
            int mat = fill != 0 ? MAT.SOIL : 0;
            // Kieshaufen in der Grube, loser Kies auf der Grubensohle und auf der Flusssohle
            foreach (var GR in GRAVELS)
            {
                double dg = U.Hypot(x - GR.x, z - GR.z);
                if (dg < GR.r)
                {
                    double f = GR.h * Math.Pow(1 - dg / GR.r, 1.1) * (0.94 + 0.06 * Noise.Fbm(x * 1.3, z * 1.3, 1));
                    fill += f; h += f; mat = MAT.GRAVEL;
                }
            }
            // verstreuter Kies auf der Grubensohle (Flecken)
            if (pit > 0.6 && fill == 0)
            {
                double f = 0.22 * U.Smoothstep(0.05, 0.35, Noise.Fbm(x * 0.35 + 4, z * 0.35 - 2, 2)) * U.Smoothstep(0.6, 0.9, pit);
                if (f > 0.005) { fill = f; h += f; mat = MAT.GRAVEL; }
            }
            if (bed > 0.01 && fill == 0) { fill = bed; mat = MAT.GRAVEL; }
            // Fels: in den Bergen dicht unter der Oberfläche, sonst tief unter Lehm
            double mh = MountainH(x, z);
            double rock = U.Clamp(3.0 - mh * 0.45 + 0.6 * Noise.N2(x * 0.09 + 11, z * 0.09 - 4), 0.25, 3.6);
            return new GenResult { h = h, surf = surf, fill = fill, fillMat = mat, zone = 0, rock = rock, hasRock = true };
        }
    }
}
