// Kulisse der Natur-Karte (Port von buildNaturScenery in js/natur.js): Wiese rund um das Spielfeld mit
// Aussparungen für die Flussbetten, die Flussbetten nach außen, Wald ringsum und Hügel am Horizont.
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Bau
{
    public static class NaturScenery
    {
        static readonly double[] ALONG = { 0, 2, 5, 10, 20, 45, 90, 180, 350, 700, 1100 };

        class Ex { public NaturGen.Exit e; public double C; }

        // Rechteck (x0..x1, z0..z1) als zwei Dreiecke nach oben; UV = Lage × Wiederholung
        static void Rect(Geo g, double x0, double z0, double x1, double z1, float y, float rep)
        {
            if (x1 - x0 < 1e-4 || z1 - z0 < 1e-4) return;
            int o = g.p.Count;
            void V(double x, double z)
            {
                g.p.Add(new Vector3((float)x, y, (float)z));
                g.n.Add(Vector3.up);
                g.uv.Add(new Vector2((float)x * rep, (float)-z * rep));
            }
            V(x0, z0); V(x0, z1); V(x1, z1); V(x1, z0);
            g.idx.AddRange(new[] { o, o + 1, o + 2, o, o + 2, o + 3 });
        }

        // Streifen [a0, a1] ohne die gesperrten Abschnitte
        static List<double[]> Free(double a0, double a1, List<double[]> cut)
        {
            var res = new List<double[]>();
            double cur = a0;
            foreach (var c in cut.OrderBy(c => c[0]))
            {
                if (c[0] > cur) res.Add(new[] { cur, Math.Min(c[0], a1) });
                cur = Math.Max(cur, c[1]);
            }
            if (cur < a1) res.Add(new[] { cur, a1 });
            return res;
        }

        public static void Build(Transform parent)
        {
            var root = new GameObject("Kulisse").transform;
            root.SetParent(parent, false);
            var R = new Rng(311);
            double HALF = NaturGen.HALF;
            double hh = HALF - 0.1, F = 1100, S = 1200;
            var ex = NaturGen.EXITS.Select(e => new Ex { e = e, C = NaturGen.Corridor(e.rv, e.lv) + 0.05 }).ToList();
            int Side(NaturGen.Exit e) => e.dz < -0.5 ? 0 : e.dx > 0.5 ? 1 : e.dz > 0.5 ? 2 : 3;

            // Wiese rund um das Spielfeld (Rahmen aus Rechtecken), mit Aussparungen für die Flussbetten
            var g = new Geo { idx = new List<int>() };
            const float y0 = -0.03f, rep = 0.05f;
            List<double[]> Cuts(int sd, bool alongX) => ex.Where(q => Side(q.e) == sd).Select(q => alongX ? new[] { q.e.x - q.C, q.e.x + q.C } : new[] { q.e.z - q.C, q.e.z + q.C }).ToList();
            // Norden (z < -hh)
            Rect(g, -S, -S, S, -F, y0, rep);
            foreach (var f in Free(-S, S, Cuts(0, true))) Rect(g, f[0], -F, f[1], -hh, y0, rep);
            // Süden (z > hh)
            Rect(g, -S, F, S, S, y0, rep);
            foreach (var f in Free(-S, S, Cuts(2, true))) Rect(g, f[0], hh, f[1], F, y0, rep);
            // Westen (x < -hh)
            Rect(g, -S, -hh, -F, hh, y0, rep);
            foreach (var f in Free(-hh, hh, Cuts(3, false))) Rect(g, -F, f[0], -hh, f[1], y0, rep);
            // Osten (x > hh)
            Rect(g, F, -hh, S, hh, y0, rep);
            foreach (var f in Free(-hh, hh, Cuts(1, false))) Rect(g, hh, f[0], F, f[1], y0, rep);
            Mats.Obj("Wiese außen", g.ToMesh("Wiese außen"), Mats.Lambert(U.Col(0x5d7a35), false, Mats.Tex("sceneryNoise")), root, false, true);

            // Unterlage: feine Fugen zwischen Spielfeld, Rand und Flussbetten zeigen Wiese statt Himmel
            var ug = new Geo { idx = new List<int>() };
            double ui = HALF - 0.6;
            Rect(ug, -S, -S, S, -ui, -3, 0); Rect(ug, -S, ui, S, S, -3, 0);
            Rect(ug, -S, -ui, -ui, ui, -3, 0); Rect(ug, ui, -ui, S, ui, -3, 0);
            Mats.Obj("Unterlage", ug.ToMesh("Unterlage"), Mats.Basic(U.Col(0x45602a)), root, false, false);

            // Flussbetten außerhalb des Spielfelds (gleicher Querschnitt wie am Rand)
            Color cBed = U.Col(0x4e463a), cSand = U.Col(0xa89a78), cGrass = U.Col(0x5d7a35);
            var bedMat = Mats.Lambert(Color.white, true);
            foreach (var q in ex)
            {
                var e = q.e; var rv = e.rv;
                int cols = 15; double half = q.C;
                var bg = new Geo { idx = new List<int>(), c = new List<Color>() };
                double sx = -e.dz, sz = e.dx; // quer zur Fließrichtung
                foreach (var a in ALONG)
                {
                    for (int c = 0; c < cols; c++)
                    {
                        double d = -half + (2 * half * c) / (cols - 1);
                        double y = Math.Min(-0.03, rv.Profile(Math.Abs(d), e.lv));
                        bg.p.Add(new Vector3((float)(e.x + e.dx * a + sx * d), (float)y, (float)(e.z + e.dz * a + sz * d)));
                        bg.uv.Add(Vector2.zero);
                        bg.c.Add(y < e.lv - 0.03 ? cBed : y < e.lv + 0.4 ? cSand : cGrass);
                    }
                }
                // Gitter wie gridIndex(), danach Normalen nach oben (faceUp)
                for (int r = 0; r < ALONG.Length - 1; r++)
                    for (int c = 0; c < cols - 1; c++)
                    {
                        int a = r * cols + c, b = a + 1, d = a + cols, ee = d + 1;
                        bg.idx.AddRange(new[] { a, d, b, b, d, ee });
                    }
                bg.ComputeNormals();
                float sy = 0;
                foreach (var nn in bg.n) sy += nn.y;
                if (sy < 0)
                {
                    for (int i = 0; i < bg.idx.Count; i += 3) { int t = bg.idx[i + 1]; bg.idx[i + 1] = bg.idx[i + 2]; bg.idx[i + 2] = t; }
                    bg.ComputeNormals();
                }
                Mats.Obj("Flussbett " + rv.name, bg.ToMesh("Flussbett"), bedMat, root, false, true);
            }

            // Wald und Baumgruppen rundherum (einfache Formen, weit weg)
            bool InCorr(double x, double z) => ex.Any(q =>
            {
                var e = q.e;
                double rx = x - e.x, rz = z - e.z;
                double along = rx * e.dx + rz * e.dz, across = Math.Abs(rx * -e.dz + rz * e.dx);
                return along > -1 && across < q.C + 3.5;
            });
            var dec = new List<double[]>(); var con = new List<double[]>();
            for (int i = 0; i < 640; i++)
            {
                double a = R.NextD() * Math.PI * 2, d = HALF + 4 + Math.Pow(R.NextD(), 1.6) * 240;
                double x = Math.Cos(a) * d, z = Math.Sin(a) * d;
                if (InCorr(x, z)) continue;
                // Waldstreifen im Norden und Osten dichter, im Süden Wiese mit einzelnen Bäumen
                if (z > HALF + 8 && R.NextD() < 0.55) continue;
                (R.NextD() < 0.45 ? con : dec).Add(new[] { x, z, 0.8 + R.NextD() * 0.7, R.NextD() });
            }
            var decTrunk = Geo.Cylinder(0.2f, 0.32f, 3.4f, 6).Translate(0, 1.7f, 0);
            var decCrown = Geo.Icosahedron(2.5f, 0).Translate(0, 4.6f, 0);
            var conTrunk = Geo.Cylinder(0.12f, 0.3f, 3, 6).Translate(0, 1.5f, 0);
            var conCrown = Geo.Cone(2.1f, 8.5f, 7).Translate(0, 6.2f, 0);
            var trunkMat = Mats.Lambert(U.Col(0x5a4330));
            var leafMat = Mats.Lambert(Color.white, true);
            void Forest(List<double[]> list, Geo tg, Geo cg, bool conifer)
            {
                var trunks = new List<Geo>(); var crowns = new List<Geo>();
                Color b0 = conifer ? U.Col(0x24402a) : U.Col(0x3f6a2c), b1 = conifer ? U.Col(0x2f4f2c) : U.Col(0x60802e);
                foreach (var t in list)
                {
                    float x = (float)t[0], z = (float)t[1], s = (float)t[2], r = (float)t[3];
                    var m = Geo.Compose(new Vector3(x, -0.05f, z), Th.AxisAngle(Vector3.up, r * 6.28f), new Vector3(s, s * (0.9f + r * 0.3f), s));
                    trunks.Add(tg.Clone().Apply(m));
                    crowns.Add(cg.Clone().Apply(m).Paint(Color.Lerp(b0, b1, r)));
                }
                if (list.Count == 0) return;
                string nm = conifer ? "Nadelwald" : "Laubwald";
                Mats.Obj(nm + " Stämme", Geo.Merge(trunks).ToMesh(nm), trunkMat, root, false, false);
                Mats.Obj(nm + " Kronen", Geo.Merge(crowns).ToMesh(nm), leafMat, root, false, false);
            }
            Forest(dec, decTrunk, decCrown, false);
            Forest(con, conTrunk, conCrown, true);

            // sanfte Hügel am Horizont
            var hillMat = Mats.Lambert(U.Col(0x56743a));
            float[][] hills = { new float[] { -320, -480, 300, 60, 200 }, new float[] { 260, -520, 260, 75, 180 }, new float[] { 520, 120, 200, 45, 260 }, new float[] { -520, 200, 240, 55, 220 }, new float[] { 80, 560, 320, 40, 160 } };
            foreach (var hdef in hills)
            {
                var hg = Geo.Sphere(1, 20, 10, 0, Mathf.PI * 2, 0, Mathf.PI / 2).Scale(hdef[2], hdef[3], hdef[4]);
                var go = Mats.Obj("Hügel", hg.ToMesh("Hügel"), hillMat, root, false, false);
                go.transform.SetPos(hdef[0], -6, hdef[1]);
            }
        }
    }
}
