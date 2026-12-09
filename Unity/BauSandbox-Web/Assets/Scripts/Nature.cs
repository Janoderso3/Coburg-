// Bäume und Findlinge der Natur-Karte (Port der Klasse Nature in js/natur.js): Platzierung, Modelle mit
// Detailstufen, Umdrücken, Umkippen, Untergraben, schwimmende Stämme, Wegschieben von Stämmen und Steinen.
// Gezeichnet wird je 32-m-Feld mit Instanzen (Graphics.RenderMeshInstanced), ferne Felder einfacher.
using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace Bau
{
    // Rechteck in XZ mit Gierwinkel (Konvention wie vehicleBlocked in der Browser-Fassung)
    public struct Box2 { public float x, z, hw, hl, yaw; }

    // Löffel / Schaufel für Kontakte mit Bäumen und Steinen (Browser-Raum)
    public class ToolInfo { public Vector3 tip, heel, vel; public float width; }

    public class Nature
    {
        const float G = 9.81f;
        public class Tree
        {
            public int i, k, kr, reg;
            public bool con, hit;
            public float x, z, y, y0, s, yaw0, h, r, str, dmg, press, pressT = -9, toolT = -9, dx = 1, dz, lean;
            public int state; // 0 steht, 1 fällt, 2 liegt
            public float th, thv, ground = Mathf.PI / 2, chk, tint;
            public int fl; public float vx, vz, w, bob; // Treibholz
        }
        public class Rock { public float x, z, r, y; public Quaternion q; public int mesh, k; public Vector3 sc; public Color col; }

        public readonly List<Tree> trees = new List<Tree>();
        public readonly List<Rock> rocks = new List<Rock>();
        public int felled;
        public float t;
        float toastT = -99, splashT;
        readonly Terrain T;
        public readonly Water water;

        // ---------- Formen ----------
        static Geo Jitter(Geo g, float amt, int seed, float squash = 1)
        {
            var r = new Rng(seed);
            var seen = new Dictionary<(long, long, long), Vector3>();
            for (int i = 0; i < g.p.Count; i++)
            {
                var pp = g.p[i];
                var key = ((long)Math.Round(pp.x * 1000.0), (long)Math.Round(pp.y * 1000.0), (long)Math.Round(pp.z * 1000.0));
                if (!seen.TryGetValue(key, out var o))
                {
                    o = new Vector3((float)((r.NextD() - 0.5) * amt), (float)((r.NextD() - 0.5) * amt * squash), (float)((r.NextD() - 0.5) * amt));
                    seen[key] = o;
                }
                g.p[i] = pp + o;
            }
            return g.ComputeNormals();
        }
        // Laubbüschel: dunkler unten, heller oben
        static Geo Shade(Geo g, float y0, float y1, float lo = 0.62f, float hi = 1.12f)
        {
            g.c = new List<Color>(g.p.Count);
            foreach (var pp in g.p)
            {
                float tt = U.Clamp((pp.y - y0) / (y1 - y0), 0, 1);
                float v = lo + (hi - lo) * tt;
                g.c.Add(new Color(v, v, v, 1));
            }
            return g;
        }
        static Geo Branch(float x0, float y0, float z0, float x1, float y1, float z1, float r0, float r1)
        {
            float dx = x1 - x0, dy = y1 - y0, dz = z1 - z0, l = U.Hypot(dx, dy, dz);
            var g = Geo.Cylinder(r1, r0, l, 5).Translate(0, l / 2, 0);
            var q = Th.FromUnitVectors(Vector3.up, new Vector3(dx / l, dy / l, dz / l));
            g.Apply(Matrix4x4.Rotate(q));
            return g.Translate(x0, y0, z0);
        }
        class TreeGeos { public Geo dTrunk, dCrown, cTrunk, cCrown, root; }
        static TreeGeos TreeGeometries()
        {
            var o = new TreeGeos();
            // Laubbaum (Höhe ~7 m bei Maßstab 1)
            var parts = new List<Geo>
            {
                Geo.Cylinder(0.17f, 0.3f, 4.4f, 8).Translate(0, 2.2f, 0),
                Branch(0, 3.2f, 0, 1.1f, 4.8f, 0.3f, 0.11f, 0.05f),
                Branch(0, 3.4f, 0, -0.9f, 5.0f, 0.6f, 0.1f, 0.05f),
                Branch(0, 3.6f, 0, 0.2f, 5.3f, -1.0f, 0.1f, 0.05f),
            };
            for (int i = 0; i < parts.Count; i++) Shade(parts[i], 0, 5, 1, 1);
            o.dTrunk = Geo.Merge(parts);
            float[][] blobs = { new[] { 0, 5.1f, 0, 1.75f }, new[] { 0.95f, 4.7f, 0.3f, 1.3f }, new[] { -0.9f, 4.75f, 0.45f, 1.25f }, new[] { 0.2f, 4.6f, -1.05f, 1.3f }, new[] { 0, 6.0f, 0.2f, 1.2f }, new[] { -0.4f, 5.5f, -0.6f, 1.1f } };
            var cr = new List<Geo>();
            for (int i = 0; i < blobs.Length; i++)
            {
                var b = blobs[i];
                cr.Add(Shade(Jitter(Geo.Icosahedron(b[3], 1), b[3] * 0.28f, 17 + i * 7, 0.8f).Translate(b[0], b[1], b[2]), 3.4f, 7.2f));
            }
            o.dCrown = Geo.Merge(cr);
            // Nadelbaum (Höhe ~12 m)
            o.cTrunk = Shade(Geo.Cylinder(0.06f, 0.32f, 12, 7).Translate(0, 6, 0), 0, 1, 1, 1);
            var cones = new List<Geo>();
            for (int i = 0; i < 5; i++)
            {
                float y0 = 2.2f + i * 1.75f, r = 2.5f * (1 - i / 5.6f) + 0.3f, hgt = 2.7f;
                cones.Add(Shade(Jitter(Geo.Cone(r, hgt, 10, 2), 0.3f, 41 + i * 5, 0.5f).Translate(0, y0 + hgt / 2, 0), y0, y0 + hgt, 0.55f, 1.08f));
            }
            o.cCrown = Geo.Merge(cones);
            // Wurzelteller: steckt im Boden und kommt beim Umkippen heraus
            o.root = Shade(Jitter(Geo.Cylinder(0.95f, 0.7f, 0.45f, 9, 1), 0.22f, 91), -0.3f, 0.3f, 0.7f, 1.1f).Translate(0, -0.3f, 0);
            return o;
        }
        // Vereinfachte Bäume für die Ferne (gleiche Umrisse, viel weniger Dreiecke)
        static TreeGeos TreeGeometriesLow()
        {
            var o = new TreeGeos();
            o.dTrunk = Shade(Geo.Cylinder(0.17f, 0.3f, 4.4f, 5).Translate(0, 2.2f, 0), 0, 5, 1, 1);
            float[][] blobs = { new[] { 0, 5.2f, 0, 1.95f }, new[] { 0.9f, 4.6f, 0.3f, 1.4f }, new[] { -0.85f, 4.7f, 0.4f, 1.35f }, new[] { 0.1f, 4.6f, -1.0f, 1.4f } };
            var cr = new List<Geo>();
            for (int i = 0; i < blobs.Length; i++)
            {
                var b = blobs[i];
                cr.Add(Shade(Jitter(Geo.Icosahedron(b[3], 0), b[3] * 0.2f, 17 + i * 7, 0.8f).Translate(b[0], b[1], b[2]), 3.4f, 7.2f));
            }
            o.dCrown = Geo.Merge(cr);
            o.cTrunk = Shade(Geo.Cylinder(0.06f, 0.32f, 12, 5).Translate(0, 6, 0), 0, 1, 1, 1);
            var cones = new List<Geo>();
            for (int i = 0; i < 3; i++)
            {
                float y0 = 2.2f + i * 2.9f, r = 2.5f * (1 - i / 3.4f) + 0.3f, hgt = 3.6f;
                cones.Add(Shade(Geo.Cone(r, hgt, 7, 1).Translate(0, y0 + hgt / 2, 0), y0, y0 + hgt, 0.55f, 1.08f));
            }
            o.cCrown = Geo.Merge(cones);
            return o;
        }
        static Geo RockGeo(int seed)
        {
            var g = Geo.Icosahedron(1, 1);
            var r = new Rng(seed);
            var seen = new Dictionary<(long, long, long), float>();
            for (int i = 0; i < g.p.Count; i++)
            {
                var pp = g.p[i];
                var key = ((long)Math.Round(pp.x * 1000.0), (long)Math.Round(pp.y * 1000.0), (long)Math.Round(pp.z * 1000.0));
                if (!seen.TryGetValue(key, out var f)) { f = 0.75f + (float)r.NextD() * 0.4f; seen[key] = f; }
                g.p[i] = new Vector3(pp.x * f, pp.y * f * 0.8f, pp.z * f);
            }
            return g.ComputeNormals();
        }

        // 2D-Überlappung: Kreis gegen gedrehtes Rechteck
        public static bool CircleBox(float cx, float cz, float r, Box2 b)
        {
            float c = Mathf.Cos(b.yaw), s = Mathf.Sin(b.yaw);
            float dx = cx - b.x, dz = cz - b.z;
            float lx = dx * c - dz * s, lz = dx * s + dz * c;
            float qx = U.Clamp(lx, -b.hw, b.hw) - lx, qz = U.Clamp(lz, -b.hl, b.hl) - lz;
            return qx * qx + qz * qz < r * r;
        }
        public static bool Obb(Box2 a, Box2 b)
        {
            var ax = new Vector2(Mathf.Cos(a.yaw), -Mathf.Sin(a.yaw)); var af = new Vector2(Mathf.Sin(a.yaw), Mathf.Cos(a.yaw));
            var bx = new Vector2(Mathf.Cos(b.yaw), -Mathf.Sin(b.yaw)); var bf = new Vector2(Mathf.Sin(b.yaw), Mathf.Cos(b.yaw));
            var d = new Vector2(b.x - a.x, b.z - a.z);
            float Proj(Box2 o, Vector2 l, Vector2 f, Vector2 k) => Mathf.Abs(l.x * k.x + l.y * k.y) * o.hw + Mathf.Abs(f.x * k.x + f.y * k.y) * o.hl;
            foreach (var k in new[] { ax, af, bx, bf })
                if (Mathf.Abs(d.x * k.x + d.y * k.y) > Proj(a, ax, af, k) + Proj(b, bx, bf, k)) return false;
            return true;
        }

        // ---------- Zeichnen je Feld ----------
        class Batch
        {
            public Mesh hi, lo; public Material mat; public bool shadow, isRoot;
            public Matrix4x4[] m; public Vector4[] col; public int n;
            public MaterialPropertyBlock mpb;
        }
        class Region
        {
            public Vector3 center; public float radius;
            public bool far, gone, dirty = true;
            public Batch dT, dC, cT, cC, root;
            public IEnumerable<Batch> All() { foreach (var b in new[] { dT, dC, cT, cC, root }) if (b != null) yield return b; }
        }
        Region[] regions;
        const int RS = 32;
        int rn;
        Mesh[] rockMeshes;
        Material rockMat;
        Matrix4x4[][] rockM;
        Vector4[][] rockC;
        int[] rockN;
        MaterialPropertyBlock[] rockMpb;

        public Nature(Terrain terrain, Water water)
        {
            T = terrain;
            this.water = water;
            PlaceTrees();
            BuildTreeMeshes();
            PlaceRocks();
        }

        void PlaceTrees()
        {
            var R = new Rng(4242);
            var cand = new List<(double x, double z, bool con)>();
            double HALF = NaturGen.HALF;
            // Wald: Nadelwald im Nordwesten, Mischwald im Osten
            double L = HALF - 2;
            for (double gz = -L; gz <= L; gz += 3.1)
                for (double gx = -L; gx <= L; gx += 3.1)
                {
                    double x = gx + (R.NextD() - 0.5) * 2.4, z = gz + (R.NextD() - 0.5) * 2.4;
                    double f = NaturGen.ForestMask(x, z);
                    if (f < 0.55 || R.NextD() > 0.82) continue;
                    cand.Add((x, z, R.NextD() < (x < 0 ? 0.75 : 0.4)));
                }
            // Ufergehölz an Fluss und Bach
            foreach (var rv in NaturGen.RIVERS)
            {
                int i = 0;
                for (double s = 3; s < rv.s[rv.n - 1]; s += 4.2)
                {
                    while (i < rv.n - 1 && rv.s[i] < s) i++;
                    foreach (int side in new[] { 1, -1 })
                    {
                        if (R.NextD() > 0.42) continue;
                        double d = rv.w + 2.3 + R.NextD() * 1.8;
                        cand.Add((rv.x[i] - rv.tz[i] * d * side, rv.z[i] + rv.tx[i] * d * side, R.NextD() < 0.15));
                    }
                }
            }
            var P = NaturGen.POND;
            for (double a = 0; a < Math.PI * 2; a += 0.42)
            {
                if (R.NextD() > 0.45) continue;
                double u = 1.4 + R.NextD() * 0.35;
                cand.Add((P.x + Math.Cos(a) * P.rx * u, P.z + Math.Sin(a) * P.rz * u, R.NextD() < 0.2));
            }
            // einzelne Bäume auf der Wiese
            int[][] single = { new[] { -22, 6 }, new[] { 18, 28 }, new[] { -40, 18 }, new[] { 28, 24 }, new[] { 0, 2 }, new[] { -18, 14 }, new[] { 8, 42 }, new[] { -46, -24 }, new[] { -20, -32 }, new[] { 40, -16 }, new[] { 30, 46 }, new[] { -8, 50 }, new[] { 52, 6 }, new[] { -30, 4 }, new[] { 18, -40 }, new[] { -52, 26 } };
            foreach (var sgl in single) cand.Add((sgl[0], sgl[1], false));
            // lockere Baumgruppen auf den Wiesen
            for (int q = 0; q < 70; q++)
            {
                double cx = (R.NextD() * 2 - 1) * (HALF - 10), cz = (R.NextD() * 2 - 1) * (HALF - 10);
                for (int m = 0; m < 3; m++) cand.Add((cx + (R.NextD() - 0.5) * 7, cz + (R.NextD() - 0.5) * 7, R.NextD() < 0.3));
            }
            var fords = NaturGen.Fords();
            // Raster für den Mindestabstand zwischen Bäumen (gleiches Ergebnis wie die Liste, nur schneller)
            var near = new Dictionary<long, List<Tree>>();
            long Cell(double x, double z) => ((long)Math.Floor(x / 2.4) + 1000) * 4000 + (long)Math.Floor(z / 2.4) + 1000;
            foreach (var (x, z, con) in cand)
            {
                if (Math.Abs(x) > HALF - 1.8 || Math.Abs(z) > HALF - 1.8) continue;
                if (NaturGen.PathDist(x, z) < 3) continue; // Feldwege frei
                if (NaturGen.RoadAt(x, z).d < NaturGen.ROAD_HW + 2.2) continue; // Bergstraße frei
                if (U.Hypot(x - NaturGen.PIT.x, z - NaturGen.PIT.z) < NaturGen.PIT.r + 4) continue;
                // nicht an steile Kanten (würde sofort als „untergraben“ umkippen)
                float fx = (float)x, fz = (float)z;
                float g0 = T.Height(fx, fz);
                bool steep = false;
                for (int a = 0; a < 6 && !steep; a++) steep = g0 - T.Height(fx + Mathf.Cos(a * 1.047f) * 1.2f, fz + Mathf.Sin(a * 1.047f) * 1.2f) > 0.5f;
                if (steep) continue;
                var w = NaturGen.WaterAt(x, z, 10);
                if (w.y < w.lv + 0.55) continue; // nicht im Wasser oder an der Böschungskante
                bool skip = false;
                foreach (var st in NaturGen.STARTS) if (U.Hypot(x - st[0], z - st[1]) < 7) skip = true;
                foreach (var fd in fords) if (U.Hypot(x - fd[0], z - fd[1]) < 7) skip = true; // Zufahrt zur Furt frei
                foreach (var H in NaturGen.HEAPS) if (U.Hypot(x - H.x, z - H.z) < H.r + 1.5) skip = true;
                foreach (var Gv in NaturGen.GRAVELS) if (U.Hypot(x - Gv.x, z - Gv.z) < Gv.r + 1.5) skip = true;
                if (skip) continue;
                long ck = Cell(x, z);
                bool close = false;
                for (int di = -1; di <= 1 && !close; di++)
                    for (int dj = -1; dj <= 1 && !close; dj++)
                        if (near.TryGetValue(ck + di * 4000 + dj, out var lst))
                            foreach (var o in lst) if (U.Hypot(o.x - x, o.z - z) < 2.4) { close = true; break; }
                if (close) continue;
                float s = con ? 0.7f + (float)R.NextD() * 0.45f : 0.75f + (float)R.NextD() * 0.5f;
                float y = T.Height(fx, fz) - 0.05f;
                var tr = new Tree
                {
                    i = trees.Count, con = con, x = fx, z = fz, y = y, y0 = y, s = s, yaw0 = (float)(R.NextD() * Math.PI * 2),
                    h = (con ? 12 : 7) * s, r = (con ? 0.32f : 0.3f) * s, str = 1.6f + 2.4f * s * s,
                    chk = (float)R.NextD() * 0.25f, tint = (float)R.NextD(),
                };
                trees.Add(tr);
                if (!near.TryGetValue(ck, out var l2)) near[ck] = l2 = new List<Tree>();
                l2.Add(tr);
            }
        }

        // Bäume in 32-m-Feldern: jedes Feld hat eigene Instanzlisten und eine eigene Hülle
        void BuildTreeMeshes()
        {
            var G0 = TreeGeometries(); var G1 = TreeGeometriesLow();
            var trunkMat = Mats.Instanced(Mats.Lambert(U.Col(0x6a5038), true, Mats.Tex("bark"), new Vector2(1, 3)));
            var leafMat = Mats.Instanced(Mats.Lambert(Color.white, true));
            var rootMat = Mats.Instanced(Mats.Lambert(U.Col(0x5a4330), true));
            var e = U.Col(0x2e2116);
            rootMat.SetVector("_Emis", new Vector4(e.r, e.g, e.b, 0));
            Mesh dT0 = G0.dTrunk.ToMesh("Laubbaum Stamm"), dC0 = G0.dCrown.ToMesh("Laubbaum Krone"), cT0 = G0.cTrunk.ToMesh("Nadelbaum Stamm"), cC0 = G0.cCrown.ToMesh("Nadelbaum Krone"), rt0 = G0.root.ToMesh("Wurzelteller");
            Mesh dT1 = G1.dTrunk.ToMesh("Laubbaum Stamm fern"), dC1 = G1.dCrown.ToMesh("Laubbaum Krone fern"), cT1 = G1.cTrunk.ToMesh("Nadelbaum Stamm fern"), cC1 = G1.cCrown.ToMesh("Nadelbaum Krone fern");
            double HALF = NaturGen.HALF;
            rn = (int)Math.Ceiling(2 * HALF / RS);
            var groups = new List<Tree>[rn * rn][];
            for (int q = 0; q < groups.Length; q++) groups[q] = new[] { new List<Tree>(), new List<Tree>(), new List<Tree>() }; // dec, con, all
            foreach (var tr in trees)
            {
                int ri = Math.Clamp((int)Math.Floor((tr.x + HALF) / RS), 0, rn - 1), rj = Math.Clamp((int)Math.Floor((tr.z + HALF) / RS), 0, rn - 1);
                tr.reg = rj * rn + ri;
                var g = groups[tr.reg];
                tr.k = tr.con ? g[1].Count : g[0].Count;
                (tr.con ? g[1] : g[0]).Add(tr);
                tr.kr = g[2].Count;
                g[2].Add(tr);
            }
            Batch Mk(Mesh hi, Mesh lo, Material mat, int n, bool shadow)
            {
                if (n == 0) return null;
                var b = new Batch { hi = hi, lo = lo, mat = mat, shadow = shadow, m = new Matrix4x4[n], col = new Vector4[n], n = n, mpb = new MaterialPropertyBlock() };
                for (int i = 0; i < n; i++) b.col[i] = Vector4.one;
                return b;
            }
            regions = new Region[rn * rn];
            for (int q = 0; q < groups.Length; q++)
            {
                var g = groups[q];
                if (g[2].Count == 0) continue;
                float cx = (float)(((q % rn) + 0.5) * RS - HALF), cz = (float)((q / rn + 0.5) * RS - HALF);
                var R = new Region
                {
                    center = new Vector3(cx, 4, cz), radius = RS * 0.71f + 15,
                    dT = Mk(dT0, dT1, trunkMat, g[0].Count, true), dC = Mk(dC0, dC1, leafMat, g[0].Count, true),
                    cT = Mk(cT0, cT1, trunkMat, g[1].Count, true), cC = Mk(cC0, cC1, leafMat, g[1].Count, true),
                    root = Mk(rt0, null, rootMat, g[2].Count, false),
                };
                R.root.isRoot = true;
                foreach (var tr in g[1]) { var c = Color.Lerp(U.Col(0x27462c), U.Col(0x3a5a30), tr.tint); R.cC.col[tr.k] = new Vector4(c.r, c.g, c.b, 1); }
                foreach (var tr in g[0]) { var c = Color.Lerp(U.Col(0x47732f), U.Col(0x6f8a34), tr.tint); R.dC.col[tr.k] = new Vector4(c.r, c.g, c.b, 1); }
                foreach (var b in R.All()) b.mpb.SetVectorArray("_InstColor", b.col);
                regions[q] = R;
            }
            foreach (var tr in trees) SetMatrix(tr);
        }

        void SetMatrix(Tree tr)
        {
            var q = Th.AxisAngle(Vector3.up, tr.yaw0);
            float ang = tr.state == 0 ? tr.lean : tr.th;
            if (ang > 1e-4f)
            {
                var ax = new Vector3(tr.dz, 0, -tr.dx).normalized;
                q = Th.AxisAngle(ax, ang) * q; // premultiply
            }
            var m = Th.M(Matrix4x4.TRS(new Vector3(tr.x, tr.y, tr.z), q, new Vector3(tr.s, tr.s, tr.s)));
            var R = regions[tr.reg];
            if (tr.con) { R.cT.m[tr.k] = m; R.cC.m[tr.k] = m; }
            else { R.dT.m[tr.k] = m; R.dC.m[tr.k] = m; }
            R.root.m[tr.kr] = m;
            // weit weggeschobener Stamm: Hülle des Feldes mitwachsen lassen
            float dd = U.Hypot(tr.x - R.center.x, tr.z - R.center.z) + 14;
            if (dd > R.radius) R.radius = dd;
        }

        void PlaceRocks()
        {
            var geos = new[] { RockGeo(5), RockGeo(23), RockGeo(61) };
            var list = new List<float[]>
            {
                new[] { -24f, 2, 0.75f }, new[] { 20f, 32, 0.9f }, new[] { -36f, -2, 0.65f }, new[] { 36f, -10, 0.8f }, new[] { -10f, -22, 0.7f }, new[] { 44f, 40, 0.6f },
                new[] { -2f, 1, 0.55f }, new[] { -38f, 26, 0.9f }, new[] { -22f, 38, 0.7f }, new[] { -44f, -30, 0.8f }, new[] { 30f, -40, 0.75f }, new[] { 52f, -26, 0.6f },
                new[] { -56f, 40, 0.85f }, new[] { 10f, 54, 0.7f }, new[] { -14f, -46, 0.65f }, new[] { 56f, 48, 0.7f }, new[] { -24f, 25, 0.6f }, new[] { -35f, 36, 1.0f },
            };
            double HALF = NaturGen.HALF;
            // große Karte: Findlinge an den Bergflanken und im äußeren Ring (nicht auf der Straße)
            var RR = new Rng(919);
            for (int q = 0; q < 40; q++)
            {
                var M = NaturGen.MOUNTAINS[q % NaturGen.MOUNTAINS.Length];
                double a = RR.NextD() * 6.28, u = 0.35 + RR.NextD() * 0.6;
                double x = M.x + Math.Cos(a) * M.r * u, z = M.z + Math.Sin(a) * M.r * u;
                if (Math.Max(Math.Abs(x), Math.Abs(z)) > HALF - 4 || NaturGen.RoadAt(x, z).d < NaturGen.ROAD_HW + 2.5) continue;
                list.Add(new[] { (float)x, (float)z, 0.6f + (float)RR.NextD() * 0.7f });
            }
            for (int q = 0; q < 18; q++)
            {
                double x = (RR.NextD() * 2 - 1) * (HALF - 8), z = (RR.NextD() * 2 - 1) * (HALF - 8);
                if (Math.Max(Math.Abs(x), Math.Abs(z)) < 70 || NaturGen.PathDist(x, z) < 3 || NaturGen.RoadAt(x, z).d < NaturGen.ROAD_HW + 2.5) continue;
                if (NaturGen.WaterAt(x, z, 10).y < 1e8) continue;
                list.Add(new[] { (float)x, (float)z, 0.55f + (float)RR.NextD() * 0.5f });
            }
            rockMat = Mats.Instanced(Mats.Lambert(Color.white));
            rockMeshes = new Mesh[3];
            rockM = new Matrix4x4[3][]; rockC = new Vector4[3][]; rockN = new int[3]; rockMpb = new MaterialPropertyBlock[3];
            for (int i = 0; i < 3; i++)
            {
                rockMeshes[i] = geos[i].ToMesh("Findling");
                rockM[i] = new Matrix4x4[list.Count]; rockC[i] = new Vector4[list.Count];
                rockMpb[i] = new MaterialPropertyBlock();
            }
            var R = new Rng(77);
            for (int n = 0; n < list.Count; n++)
            {
                float x = list[n][0], z = list[n][1], r = list[n][2];
                int mi = n % 3;
                var o = new Rock { x = x, z = z, r = r, q = Th.AxisAngle(Vector3.up, (float)R.NextD() * 6.28f), mesh = mi, k = rockN[mi]++, sc = new Vector3(r * 1.15f, r * 0.85f, r) };
                var c = Color.Lerp(U.Col(0x8b8880), U.Col(0x6f6a60), (float)R.NextD());
                rockC[mi][o.k] = new Vector4(c.r, c.g, c.b, 1);
                o.y = T.Height(x, z) + r * 0.35f;
                rocks.Add(o);
                SetRock(o);
            }
            for (int i = 0; i < 3; i++) rockMpb[i].SetVectorArray("_InstColor", rockC[i]);
        }
        void SetRock(Rock o) => rockM[o.mesh][o.k] = Th.M(Matrix4x4.TRS(new Vector3(o.x, o.y, o.z), o.q, o.sc));

        // ---------- Kontakt ----------
        public float LogLen(Tree tr) => tr.h * (tr.con ? 0.82f : 0.58f);
        public Box2 LogBox(Tree tr)
        {
            float L = LogLen(tr) * Mathf.Min(1, Mathf.Sin(tr.th));
            return new Box2 { x = tr.x + tr.dx * L * 0.5f, z = tr.z + tr.dz * L * 0.5f, hw = tr.r * 1.2f, hl = L * 0.5f, yaw = Mathf.Atan2(tr.dx, tr.dz) };
        }
        // Fußgänger: Stämme, liegende Bäume und Findlinge sind Hindernisse
        public bool WalkerBlocked(float x, float z, float r)
        {
            foreach (var tr in trees)
            {
                float dx = tr.x - x, dz = tr.z - z;
                if (tr.state == 0)
                {
                    float R = tr.r * 1.1f + r;
                    if (dx * dx + dz * dz < R * R) return true;
                }
                else if (tr.state == 2)
                {
                    float L = LogLen(tr);
                    if (dx * dx + dz * dz > (L + 1) * (L + 1)) continue;
                    if (CircleBox(x, z, r, LogBox(tr))) return true;
                }
            }
            foreach (var o in rocks)
            {
                float R = o.r * 0.9f + r;
                if ((o.x - x) * (o.x - x) + (o.z - z) * (o.z - z) < R * R) return true;
            }
            return false;
        }
        // Stehende Bäume blockieren (und werden dabei umgedrückt), liegende Stämme und Findlinge werden weggeschoben
        public bool VehicleContact(float mass, float speed, Box2 me, Box2 cur)
        {
            bool blocked = false;
            float reach = U.Hypot(me.hw, me.hl) + 1.5f;
            float mvx = me.x - cur.x, mvz = me.z - cur.z;
            foreach (var tr in trees)
            {
                float ddx = tr.x - me.x, ddz = tr.z - me.z;
                if (tr.state == 0)
                {
                    if (ddx * ddx + ddz * ddz > (reach + tr.r) * (reach + tr.r)) continue;
                    if (!CircleBox(tr.x, tr.z, tr.r * 1.15f, me) || CircleBox(tr.x, tr.z, tr.r * 1.15f, cur)) continue;
                    blocked = true;
                    float sp = Mathf.Abs(speed);
                    tr.press = (mass / 18) * (1 + Mathf.Min(2, sp) * 0.8f);
                    tr.pressT = t;
                    // Druckrichtung: Fahrtrichtung, etwas vom Fahrzeug weg
                    float px = mvx * 4 + ddx * 0.15f, pz = mvz * 4 + ddz * 0.15f;
                    float l = U.Hypot(px, pz);
                    if (l > 1e-4f)
                    {
                        if (tr.dmg < 0.05f) { tr.dx = px / l; tr.dz = pz / l; }
                        else
                        {
                            tr.dx = U.Lerp(tr.dx, px / l, 0.1f); tr.dz = U.Lerp(tr.dz, pz / l, 0.1f);
                            float l2 = U.Hypot(tr.dx, tr.dz); if (l2 == 0) l2 = 1;
                            tr.dx /= l2; tr.dz /= l2;
                        }
                    }
                }
                else if (tr.state == 2)
                {
                    float L = LogLen(tr);
                    if (ddx * ddx + ddz * ddz > (reach + L) * (reach + L)) continue;
                    var b = LogBox(tr);
                    if (!Obb(me, b)) continue;
                    // nur schieben, wenn sich die Maschine auf den Stamm zu bewegt
                    float along = U.Clamp((me.x - tr.x) * tr.dx + (me.z - tr.z) * tr.dz, 0, L);
                    float cx = tr.x + tr.dx * along, cz = tr.z + tr.dz * along;
                    if (mvx * (cx - me.x) + mvz * (cz - me.z) <= 0) continue;
                    PushLog(tr, mvx, mvz, cx, cz);
                }
            }
            foreach (var o in rocks)
            {
                if (!CircleBox(o.x, o.z, o.r * 0.95f, me)) continue;
                if (mvx * (o.x - me.x) + mvz * (o.z - me.z) <= 0) continue;
                PushRock(o, mvx, mvz);
            }
            return blocked;
        }

        // Löffel / Schaufel: Bäume umdrücken, Stämme und Steine schieben
        public bool ToolHit(ToolInfo b, float dt)
        {
            float sp = b.vel.magnitude;
            if (sp < 0.12f) return false;
            bool hit = false;
            var mid = (b.tip + b.heel) * 0.5f;
            float hx = b.vel.x, hz = b.vel.z;
            float hl = U.Hypot(hx, hz);
            foreach (var tr in trees)
            {
                if (tr.state != 0) continue;
                foreach (var (p, rr) in new[] { (b.tip, b.width * 0.4f), (mid, b.width * 0.45f) })
                {
                    float dx = p.x - tr.x, dz = p.z - tr.z, R = rr + tr.r;
                    if (dx * dx + dz * dz > R * R) continue;
                    if (p.y < tr.y - 0.6f || p.y > tr.y + tr.h * 0.8f) continue;
                    // höher am Stamm = größerer Hebel
                    float lever = 0.6f + U.Clamp((p.y - tr.y) / 3, 0, 1) * 1.2f;
                    tr.dmg += dt * (0.8f + sp * 1.6f) * lever;
                    tr.toolT = t;
                    float px = hl > 0.05f ? hx / hl : -dx, pz = hl > 0.05f ? hz / hl : -dz;
                    float l = U.Hypot(px, pz); if (l == 0) l = 1;
                    tr.dx = px / l; tr.dz = pz / l;
                    hit = true;
                    break;
                }
            }
            if (hl > 0.15f)
            {
                foreach (var tr in trees)
                {
                    if (tr.state != 2) continue;
                    float L = LogLen(tr);
                    float along = U.Clamp((mid.x - tr.x) * tr.dx + (mid.z - tr.z) * tr.dz, 0, L);
                    float cx = tr.x + tr.dx * along, cz = tr.z + tr.dz * along;
                    if (U.Hypot(mid.x - cx, mid.z - cz) > tr.r + b.width * 0.45f) continue;
                    if (mid.y > T.Height(cx, cz) + tr.r * 2 + 0.5f) continue;
                    PushLog(tr, hx * dt, hz * dt, cx, cz);
                    hit = true;
                }
                foreach (var o in rocks)
                {
                    if (U.Hypot(mid.x - o.x, mid.z - o.z) > o.r + b.width * 0.45f) continue;
                    if (mid.y > o.y + o.r) continue;
                    PushRock(o, hx * dt, hz * dt);
                    hit = true;
                }
            }
            return hit;
        }

        void PushLog(Tree tr, float mx, float mz, float cx, float cz)
        {
            float L = LogLen(tr);
            // Drehung um die Stammmitte je nach Hebelarm
            float mcx = tr.x + tr.dx * L * 0.5f, mcz = tr.z + tr.dz * L * 0.5f;
            float ax = cx - mcx, az = cz - mcz;
            float dpsi = U.Clamp(((az * mx - ax * mz) * 6) / (L * L), -0.08f, 0.08f);
            float c = Mathf.Cos(dpsi), s = Mathf.Sin(dpsi);
            float ndx = tr.dx * c + tr.dz * s, ndz = -tr.dx * s + tr.dz * c;
            float lim = T.half - 1.5f;
            float ncx = U.Clamp(mcx + mx, -lim, lim), ncz = U.Clamp(mcz + mz, -lim, lim);
            tr.dx = ndx; tr.dz = ndz;
            tr.x = ncx - ndx * L * 0.5f;
            tr.z = ncz - ndz * L * 0.5f;
            tr.chk = 0;
            if (U.Rand() < 0.05f) Fx.Shot("soil", 0.25f, 0.25f);
        }

        void PushRock(Rock o, float mx, float mz)
        {
            float d = U.Hypot(mx, mz);
            if (d < 1e-5f) return;
            float lim = T.half - 1.2f;
            o.x = U.Clamp(o.x + mx, -lim, lim);
            o.z = U.Clamp(o.z + mz, -lim, lim);
            o.q = Th.AxisAngle(new Vector3(mz / d, 0, -mx / d), d / o.r) * o.q;
            o.y = T.Height(o.x, o.z) + o.r * 0.35f;
            SetRock(o);
            if (U.Rand() < 0.04f) Fx.Shot("soil", 0.3f, 0.2f);
        }

        // ---------- Spielstand: stehende Bäume bleiben, liegende mit Lage und Richtung, Findlinge mit Lage ----------
        public void Save(BinaryWriter w)
        {
            w.Write(felled);
            foreach (var tr in trees)
            {
                if (tr.state == 0) { w.Write((byte)0); continue; }
                w.Write((byte)1); w.Write(tr.x); w.Write(tr.z); w.Write(tr.dx); w.Write(tr.dz);
            }
            foreach (var o in rocks) { w.Write(o.x); w.Write(o.z); w.Write(o.q.x); w.Write(o.q.y); w.Write(o.q.z); w.Write(o.q.w); }
        }
        public Action Load(BinaryReader r)
        {
            int f = r.ReadInt32();
            var ts = new float[trees.Count][];
            for (int i = 0; i < trees.Count; i++)
                if (r.ReadByte() != 0) ts[i] = new[] { r.ReadSingle(), r.ReadSingle(), r.ReadSingle(), r.ReadSingle() };
            var rs = new float[rocks.Count][];
            for (int i = 0; i < rocks.Count; i++) rs[i] = new[] { r.ReadSingle(), r.ReadSingle(), r.ReadSingle(), r.ReadSingle(), r.ReadSingle(), r.ReadSingle() };
            return () =>
            {
                felled = f;
                for (int i = 0; i < trees.Count; i++)
                {
                    var tr = trees[i];
                    var s = ts[i];
                    tr.dmg = 0; tr.lean = 0; tr.press = 0; tr.thv = 0; tr.fl = 0; tr.vx = tr.vz = 0;
                    if (s == null) { tr.state = 0; tr.th = 0; tr.y = tr.y0; }
                    else
                    {
                        tr.x = s[0]; tr.z = s[1]; tr.dx = s[2]; tr.dz = s[3];
                        tr.state = 2; tr.hit = true;
                        tr.y = T.Height(tr.x, tr.z) - 0.05f;
                        tr.th = tr.ground = GroundAngle(tr, tr.y);
                    }
                    SetMatrix(tr);
                }
                for (int i = 0; i < rocks.Count; i++)
                {
                    var o = rocks[i];
                    var s = rs[i];
                    o.x = s[0]; o.z = s[1];
                    o.q = new Quaternion(s[2], s[3], s[4], s[5]).normalized;
                    o.y = T.Height(o.x, o.z) + o.r * 0.35f;
                    SetRock(o);
                }
            };
        }

        // ---------- Umfallen ----------
        float GroundAngle(Tree tr, float y)
        {
            float L = tr.h * 0.6f;
            float ex = tr.x + tr.dx * L, ez = tr.z + tr.dz * L;
            float yTip = T.Inside(ex, ez, 0.5f) ? T.Height(ex, ez) : 0;
            // die Krone stützt den Stamm etwas ab
            float lift = tr.con ? 0.08f : 0.18f;
            return U.Clamp(Mathf.PI / 2 + Mathf.Atan2(y - yTip, L) - lift, 1.0f, 2.0f);
        }

        void Fall(Tree tr, bool undermined)
        {
            tr.state = 1;
            tr.th = Mathf.Max(tr.lean, 0.04f);
            tr.thv = undermined ? 0.12f : 0.22f;
            tr.hit = false;
            felled++;
            if (!undermined)
            {
                // Wurzelteller reißt aus: Loch auf der Zugseite, Erde bröckelt ab
                float g = T.Height(tr.x, tr.z);
                var r = T.CutSegment(tr.x - tr.dx * 0.7f * tr.s, tr.z - tr.dz * 0.7f * tr.s, tr.x + tr.dx * 0.25f * tr.s, tr.z + tr.dz * 0.25f * tr.s, g - 0.4f * tr.s, 0.55f + 0.25f * tr.s, 1.3f * tr.s * tr.s);
                if (r.vol > 0)
                {
                    T.Deposit(tr.x + tr.dx * 1.1f, tr.z + tr.dz * 1.1f, r.vol * 0.55f, MAT.SOIL, 0.7f);
                    Fx.Clods(tr.x + tr.dx * 0.4f, g + 0.3f, tr.z + tr.dz * 0.4f, r.vol * 0.45f, MAT.SOIL, tr.dx, tr.dz, 0.6f);
                }
            }
            tr.ground = GroundAngle(tr, tr.y);
            Fx.Shot("crash", 0.75f, 0.2f);
            Fx.Dust(tr.x, tr.y + 0.3f, tr.z, 3, 0x8a7458, 1.1f);
            if (t - toastT > 8)
            {
                toastT = t;
                Fx.Toast(undermined ? "Baum untergraben – er kippt um!" : "Baum fällt!");
            }
        }

        void StepFall(Tree tr, float dt)
        {
            // starre Stange, die um den Fußpunkt kippt: wird immer schneller
            float k = (1.5f * G) / tr.h;
            tr.thv += k * Mathf.Sin(tr.th) * dt;
            tr.th += tr.thv * dt;
            if (tr.th >= tr.ground)
            {
                tr.th = tr.ground;
                if (!tr.hit)
                {
                    tr.hit = true;
                    float L = tr.h * 0.7f;
                    float cx = tr.x + tr.dx * L, cz = tr.z + tr.dz * L;
                    float cy = T.Inside(cx, cz) ? T.Height(cx, cz) : 0;
                    Fx.Shot("thud", U.Clamp(tr.thv * 0.35f, 0.4f, 1), 0.05f);
                    Fx.Shot("crash", 0.35f, 0.05f);
                    // Krone schlägt ins Wasser: Platscher und Welle
                    var wl = water.LevelAt(cx, cz);
                    if (wl.HasValue && cy < wl.Value - 0.1f)
                    {
                        Fx.Dust(cx, wl.Value + 0.2f, cz, 6, 0xdfe8ec, 1.8f);
                        Fx.Dust(tr.x + tr.dx * L * 0.4f, wl.Value + 0.1f, tr.z + tr.dz * L * 0.4f, 3, 0xdfe8ec, 1.2f);
                        water.sim.Push(cx, cz, 2.2f, 2.2f, Mathf.Atan2(tr.dx, tr.dz), tr.dx * 2.5f, tr.dz * 2.5f, 1.0f);
                        Fx.Shot("soil", 0.7f, 0.1f);
                    }
                    else Fx.Dust(cx, cy + 0.4f, cz, 5, 0x8f8468, 1.6f);
                    Fx.Dust(tr.x + tr.dx * L * 0.5f, cy + 0.2f, tr.z + tr.dz * L * 0.5f, 3, 0x8a7458, 1.2f);
                    tr.thv = -tr.thv * 0.16f;
                }
                else if (Mathf.Abs(tr.thv) < 0.5f)
                {
                    tr.thv = 0;
                    tr.state = 2;
                    tr.chk = 0;
                }
                else tr.thv = -tr.thv * 0.16f;
            }
            SetMatrix(tr);
        }

        // Untergraben: Boden unter dem Wurzelteller weg
        void CheckUndermined(Tree tr)
        {
            float g = T.Height(tr.x, tr.z);
            float lowest = g, ldx = 0, ldz = 0, sum = 0;
            for (int i = 0; i < 6; i++)
            {
                float a = (i * Mathf.PI * 2) / 6 + tr.yaw0;
                float dx = Mathf.Cos(a), dz = Mathf.Sin(a);
                float hh = T.Height(tr.x + dx, tr.z + dz);
                sum += hh;
                if (hh < lowest) { lowest = hh; ldx = dx; ldz = dz; }
            }
            float ring = sum / 6, bse = tr.y0 + 0.05f;
            bool dir = ldx != 0 || ldz != 0;
            if (bse - g > 0.45f || bse - ring > 0.55f || (bse - lowest > 0.9f && dir))
            {
                if (dir) { tr.dx = ldx; tr.dz = ldz; }
                tr.y = Mathf.Min(tr.y, g - 0.05f);
                Fall(tr, true);
            }
        }

        // Schwimmender Stamm: Auftrieb, Strömung an beiden Enden, im flachen Wasser setzt er auf
        bool FloatLog(Tree tr, float dt)
        {
            var sim = water.sim;
            float L = LogLen(tr);
            float mx = tr.x + tr.dx * L * 0.5f, mz = tr.z + tr.dz * L * 0.5f;
            int k = sim.Idx(mx, mz);
            if (k < 0) return false;
            float dep = sim.d[k];
            float need = Mathf.Max(0.2f, tr.r * 1.25f);
            if (tr.fl == 0)
            {
                if (dep < need) return false;
                tr.fl = 1; tr.vx = 0; tr.vz = 0; tr.w = 0; tr.bob = U.Rand() * 6;
                if (t - toastT > 8) { toastT = t; Fx.Toast("Der Stamm schwimmt auf und treibt mit der Strömung."); }
                Fx.Shot("soil", 0.3f, 0.2f);
            }
            else if (dep < need * 0.7f)
            {
                // aufgelaufen: bleibt am Ufer oder auf der Sandbank liegen
                tr.fl = 0; tr.vx = tr.vz = tr.w = 0; tr.chk = 0;
                return false;
            }
            int ka = sim.Idx(tr.x + tr.dx * L * 0.1f, tr.z + tr.dz * L * 0.1f), kb = sim.Idx(tr.x + tr.dx * L * 0.9f, tr.z + tr.dz * L * 0.9f);
            float uax = ka >= 0 && sim.d[ka] > 0.05f ? sim.vx[ka] : 0, uaz = ka >= 0 && sim.d[ka] > 0.05f ? sim.vz[ka] : 0;
            float ubx = kb >= 0 && sim.d[kb] > 0.05f ? sim.vx[kb] : 0, ubz = kb >= 0 && sim.d[kb] > 0.05f ? sim.vz[kb] : 0;
            // Oberflächenströmung ist etwas schneller als das Mittel über die Tiefe
            float ux = ((sim.vx[k] * 2 + uax + ubx) / 4) * 1.2f, uz = ((sim.vz[k] * 2 + uaz + ubz) / 4) * 1.2f;
            float rel = 1 - Mathf.Exp(-dt * 0.9f);
            tr.vx += (ux - tr.vx) * rel; tr.vz += (uz - tr.vz) * rel;
            float nx = tr.dz, nz = -tr.dx;
            float wT = (((ubx - uax) * nx + (ubz - uaz) * nz) / Mathf.Max(1, L * 0.8f)) * 0.8f;
            float us = U.Hypot(ux, uz);
            if (us > 0.08f)
            {
                float cr = (tr.dx * uz - tr.dz * ux) / us, dt2 = (tr.dx * ux + tr.dz * uz) / us;
                wT -= cr * (dt2 < 0 ? -1 : 1) * 0.25f * Mathf.Min(1, us);
            }
            tr.w += (U.Clamp(wT, -0.5f, 0.5f) - tr.w) * Mathf.Min(1, dt * 1.5f);
            float lv = sim.b[k] + dep;
            // liegt ein Ende an Land auf? Dann dreht der Stamm um dieses Ende
            float ex = mx + tr.dx * L * 0.5f, ez = mz + tr.dz * L * 0.5f, fx = mx - tr.dx * L * 0.5f, fz = mz - tr.dz * L * 0.5f;
            float hiE = T.Inside(ex, ez, 0.5f) ? T.Height(ex, ez) : lv, hiF = T.Inside(fx, fz, 0.5f) ? T.Height(fx, fz) : lv;
            float top = lv - tr.r * 0.3f;
            int pivot = 0;
            if (Mathf.Max(hiE, hiF) > top)
            {
                pivot = hiE > hiF ? 1 : -1;
                float uf = pivot > 0 ? uax * nx + uaz * nz : ubx * nx + ubz * nz;
                tr.w = U.Clamp(((pivot > 0 ? -uf : uf) / (L * 0.5f)) * 0.7f, -0.3f, 0.3f);
                tr.vx *= 1 - Mathf.Min(1, dt * 3); tr.vz *= 1 - Mathf.Min(1, dt * 3);
            }
            float dpsi = tr.w * dt;
            float c = Mathf.Cos(dpsi), s = Mathf.Sin(dpsi);
            float ndx = tr.dx * c + tr.dz * s, ndz = -tr.dx * s + tr.dz * c;
            float ncx, ncz;
            if (pivot != 0)
            {
                float px = pivot > 0 ? ex : fx, pz = pivot > 0 ? ez : fz;
                ncx = px - ndx * L * 0.5f * pivot + tr.vx * dt * 0.3f;
                ncz = pz - ndz * L * 0.5f * pivot + tr.vz * dt * 0.3f;
            }
            else { ncx = mx + tr.vx * dt; ncz = mz + tr.vz * dt; }
            float lim = T.half - 1.5f;
            if (Mathf.Abs(ncx) > lim || Mathf.Abs(ncz) > lim) { ncx = U.Clamp(ncx, -lim, lim); ncz = U.Clamp(ncz, -lim, lim); tr.vx = tr.vz = 0; }
            tr.dx = ndx; tr.dz = ndz;
            tr.x = ncx - ndx * L * 0.5f;
            tr.z = ncz - ndz * L * 0.5f;
            // schwimmt flach im Wasser, wippt leicht
            tr.bob += dt * (1.3f + us);
            tr.y = lv - tr.r * 0.45f + Mathf.Sin(tr.bob) * 0.025f;
            tr.th = tr.ground = Mathf.PI / 2 - 0.03f + Mathf.Sin(tr.bob * 0.7f) * 0.012f;
            SetMatrix(tr);
            if (us > 0.25f && U.Rand() < dt * 2) Fx.Dust(ncx, lv + 0.05f, ncz, 1, 0xdfe8ec, 0.5f);
            return true;
        }

        // liegender Stamm folgt dem Gelände
        void Settle(Tree tr)
        {
            float y = T.Height(tr.x, tr.z) - 0.05f;
            float g = GroundAngle(tr, y);
            if (Mathf.Abs(y - tr.y) > 0.01f || Mathf.Abs(g - tr.th) > 0.01f)
            {
                tr.y = y;
                tr.th = g;
                tr.ground = g;
                SetMatrix(tr);
            }
        }

        // Baumfelder in der Ferne mit einfachen Modellen zeichnen, ganz ferne gar nicht
        public void UpdateLod(Vector3 cam)
        {
            foreach (var R in regions)
            {
                if (R == null) continue;
                float d = U.Hypot(cam.x - R.center.x, cam.z - R.center.z) - 23;
                R.far = R.far ? d > 30 : d > 36;
                R.gone = R.gone ? d > 150 : d > 158;
            }
        }

        public void Update(float dt)
        {
            t += dt;
            var sim = water.sim;
            foreach (var tr in trees)
            {
                if (tr.state == 0)
                {
                    bool pressing = t - tr.pressT < 0.3f;
                    if (pressing) tr.dmg += dt * tr.press;
                    else if (t - tr.toolT > 0.3f) tr.dmg = Mathf.Max(0, tr.dmg - dt * 0.2f);
                    float lean = Mathf.Min(0.2f, (0.22f * tr.dmg) / tr.str);
                    if (Mathf.Abs(lean - tr.lean) > 0.002f)
                    {
                        tr.lean = lean;
                        SetMatrix(tr);
                        if (pressing && U.Rand() < dt * 3) Fx.Shot("soil", 0.25f, 0.3f);
                    }
                    tr.chk -= dt;
                    if (tr.chk <= 0)
                    {
                        tr.chk = 0.25f;
                        CheckUndermined(tr);
                    }
                    if (tr.state == 0 && tr.dmg > tr.str) Fall(tr, false);
                }
                else if (tr.state == 1) StepFall(tr, dt);
                else
                {
                    // Treibholz: im tiefen Wasser schwimmt der Stamm auf und treibt mit der Strömung
                    if (FloatLog(tr, dt)) continue;
                    tr.chk -= dt;
                    if (tr.chk <= 0)
                    {
                        tr.chk = 0.4f;
                        Settle(tr);
                    }
                }
            }
        }

        // Zeichnen: je Feld und Form ein Instanz-Aufruf; Schatten werfen nur nahe Bäume
        public void Draw()
        {
            foreach (var R in regions)
            {
                if (R == null || R.gone) continue;
                var bounds = new Bounds(new Vector3(-R.center.x, R.center.y, R.center.z), Vector3.one * (R.radius * 2));
                foreach (var b in R.All())
                {
                    if (b.isRoot && R.far) continue;
                    var mesh = R.far && b.lo != null ? b.lo : b.hi;
                    var rp = new RenderParams(b.mat)
                    {
                        worldBounds = bounds,
                        shadowCastingMode = b.shadow && !R.far ? ShadowCastingMode.On : ShadowCastingMode.Off,
                        receiveShadows = false,
                        matProps = b.mpb,
                    };
                    Graphics.RenderMeshInstanced(rp, mesh, 0, b.m, b.n);
                }
            }
            var all = new Bounds(Vector3.zero, new Vector3(T.size, 120, T.size));
            for (int i = 0; i < 3; i++)
            {
                if (rockN[i] == 0) continue;
                var rp = new RenderParams(rockMat) { worldBounds = all, shadowCastingMode = ShadowCastingMode.On, receiveShadows = true, matProps = rockMpb[i] };
                Graphics.RenderMeshInstanced(rp, rockMeshes[i], 0, rockM[i], rockN[i]);
            }
        }
    }
}
