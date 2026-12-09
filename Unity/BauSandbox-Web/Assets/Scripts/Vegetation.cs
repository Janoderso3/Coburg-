// Bewuchs und loses Material rund um die Kamera (Port von grass.js, plants.js und rubble.js):
// Grasbüschel, Wiesenblumen, Farne, Schilf, Sträucher, Erdklumpen und Kiesel als Instanzen.
// Alles wird aus einem festen Raster gesetzt (immer gleich an derselben Stelle) und bei Bewegung
// der Kamera oder Änderungen am Boden neu verteilt. Rechnung im Browser-Raum, Zeichnen über InstSet.
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace Bau
{
    // Instanzen einer Form: Matrizen (Unity-Raum) und Farben in Blöcken zu 1023 (Grenze je Aufruf)
    public class InstSet
    {
        const int CH = 1023;
        readonly List<Matrix4x4[]> M = new List<Matrix4x4[]>();
        readonly List<Vector4[]> C = new List<Vector4[]>();
        readonly List<MaterialPropertyBlock> P = new List<MaterialPropertyBlock>();
        public readonly Mesh mesh;
        public readonly Material mat;
        public readonly int cap;
        public bool cast, receive = true;
        public int count;

        public InstSet(Mesh mesh, Material mat, int cap, bool cast)
        {
            this.mesh = mesh; this.mat = mat; this.cap = cap; this.cast = cast;
        }
        public void Clear() => count = 0;
        // Matrix im Browser-Raum, Farbe linear
        public bool Add(Matrix4x4 three, Color col) => AddU(Th.M(three), col);
        // Matrix schon im Unity-Raum (z. B. Elternobjekt × Th.M(lokal))
        public bool AddU(Matrix4x4 unity, Color col)
        {
            if (count >= cap) return false;
            int c = count / CH, i = count % CH;
            while (M.Count <= c)
            {
                M.Add(new Matrix4x4[CH]);
                C.Add(new Vector4[CH]);
                P.Add(new MaterialPropertyBlock());
            }
            M[c][i] = unity;
            C[c][i] = new Vector4(col.r, col.g, col.b, 1);
            count++;
            return true;
        }
        public void Upload()
        {
            int chunks = (count + CH - 1) / CH;
            for (int c = 0; c < chunks; c++) P[c].SetVectorArray("_InstColor", C[c]);
        }
        public void Draw(Bounds b)
        {
            int chunks = (count + CH - 1) / CH;
            for (int c = 0; c < chunks; c++)
            {
                int n = Math.Min(CH, count - c * CH);
                var rp = new RenderParams(mat)
                {
                    worldBounds = b,
                    shadowCastingMode = cast ? ShadowCastingMode.On : ShadowCastingMode.Off,
                    receiveShadows = receive,
                    matProps = P[c],
                };
                Graphics.RenderMeshInstanced(rp, mesh, 0, M[c], n);
            }
        }
    }

    // Grundfläche einer Maschine (Browser-Raum): Mitte, halbe Breite/Länge, Gierwinkel
    public struct Foot { public float x, z, hw, hl, yaw; }

    public static class Veg
    {
        // von den Fahrzeugen gefüllt (bis zu 6), drückt Gras und Pflanzen flach
        public static readonly List<Foot> Feet = new List<Foot>();

        public static float Hash(int i, int j, int s)
        {
            double h = Math.Sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453;
            return (float)(h - Math.Floor(h));
        }
        public static Vector3 Lin3(float r, float g, float b) => new Vector3(U.SrgbToLinear(r), U.SrgbToLinear(g), U.SrgbToLinear(b));

        // Maschinen als gepackte Rechtecke für den Pflanzen-Shader (Länge*10 ganzzahlig + Breite/10)
        public static void PackFeet(Vector4[] V, float addW, float addL)
        {
            for (int q = 0; q < V.Length; q++)
            {
                if (q >= Feet.Count) { V[q] = new Vector4(1e5f, 1e5f, 0.01f, 0); continue; }
                var f = Feet[q];
                float hw = Mathf.Min(0.99f, (f.hw + addW) / 10), hl = Mathf.Round((f.hl + addL) * 10);
                V[q] = new Vector4(f.x, f.z, hl + hw, f.yaw);
            }
        }

        public static Material PlantMat(float swayX, float swayZ, float f1, float f2, float crush, bool dbl)
        {
            var m = new Material(Resources.Load<Shader>("Shaders/Plant")) { enableInstancing = true };
            m.SetFloat("_SwayX", swayX); m.SetFloat("_SwayZ", swayZ);
            m.SetVector("_Freq", new Vector4(f1, f2, 0, 0));
            m.SetFloat("_Crush", crush);
            m.SetFloat("_Cull", dbl ? (float)CullMode.Off : (float)CullMode.Back);
            return m;
        }

        // Dreiecksliste mit Farben und Normalen (wie geo() in plants.js)
        public static Geo Tris(List<Vector3> pos, List<Color> col, List<Vector3> nor)
        {
            var g = new Geo { c = col };
            g.p = pos;
            foreach (var _ in pos) g.uv.Add(Vector2.zero);
            if (nor != null) g.n = nor; else g.ComputeNormals();
            return g;
        }
    }

    public class GrassField
    {
        readonly Terrain T; readonly Water W;
        readonly float R, sp, density;
        float cx = 1e9f, cz = 1e9f, timer;
        readonly InstSet[] meshes;
        readonly Material mat;
        readonly Vector4[] veh = new Vector4[6];

        static Geo Tuft(int seed, int blades)
        {
            var r = new Rng(seed);
            var pos = new List<Vector3>(); var col = new List<Color>(); var nor = new List<Vector3>();
            for (int b = 0; b < blades; b++)
            {
                float a = r.Next() * Mathf.PI * 2, d = Mathf.Sqrt(r.Next()) * 0.14f;
                float bx = Mathf.Cos(a) * d, bz = Mathf.Sin(a) * d;
                float h = 0.16f + r.Next() * 0.24f, w = 0.022f + r.Next() * 0.018f;
                float face = r.Next() * Mathf.PI * 2;
                float cxx = Mathf.Cos(face) * w, czz = Mathf.Sin(face) * w;
                float lean = 0.04f + r.Next() * 0.12f;
                float tx = bx + Mathf.Cos(a) * lean, tz = bz + Mathf.Sin(a) * lean;
                float bse = 0.4f + r.Next() * 0.12f, tip = 0.95f + r.Next() * 0.22f;
                pos.Add(new Vector3(bx - cxx, 0, bz - czz)); pos.Add(new Vector3(bx + cxx, 0, bz + czz)); pos.Add(new Vector3(tx, h, tz));
                col.Add(new Color(bse, bse, bse)); col.Add(new Color(bse, bse, bse)); col.Add(new Color(tip, tip, tip * 0.92f));
                for (int k = 0; k < 3; k++) nor.Add(Vector3.up);
            }
            return Veg.Tris(pos, col, nor);
        }

        public GrassField(Terrain terrain, Water water, float radius = 21, float spacing = 0.5f, float density = 0.75f, int max = 5200)
        {
            T = terrain; W = water; R = radius; sp = spacing; this.density = density;
            mat = Veg.PlantMat(0.18f, 0.1f, 1.9f, 3.1f, 0.12f, true);
            int cap = Mathf.CeilToInt(max / 3f);
            meshes = new[] { Tuft(11, 7), Tuft(23, 6), Tuft(37, 8) }
                .Select((g, q) => new InstSet(g.ToMesh("Gras" + q), mat, cap, false)).ToArray();
        }

        bool Grassy(int k)
        {
            if (T.surf[k] != 0 || T.fill[k] > 0.008f || T.wear[k] > 0.04f) return false;
            if (T.h0[k] - T.h[k] > 0.03f) return false;
            if (T.pave != null && T.pave0[k] > 0) return false;
            if (T.zone[k] != 0) return false;
            return true;
        }

        void Rebuild(float cx, float cz)
        {
            float R2 = R * R;
            int i0 = Mathf.FloorToInt((cx - R) / sp), i1 = Mathf.CeilToInt((cx + R) / sp);
            int j0 = Mathf.FloorToInt((cz - R) / sp), j1 = Mathf.CeilToInt((cz + R) / sp);
            foreach (var m in meshes) m.Clear();
            float E = T.half - 0.6f;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float hs = Veg.Hash(i, j, 1);
                    if (hs > density) continue;
                    float x = i * sp + (Veg.Hash(i, j, 2) - 0.5f) * sp * 0.9f, z = j * sp + (Veg.Hash(i, j, 3) - 0.5f) * sp * 0.9f;
                    float dx = x - cx, dz = z - cz, d2 = dx * dx + dz * dz;
                    if (d2 > R2 || Mathf.Abs(x) > E || Mathf.Abs(z) > E) continue;
                    if (d2 > R2 * 0.6f && Veg.Hash(i, j, 4) < (d2 / R2 - 0.6f) * 2.2f) continue;
                    int gi = Mathf.RoundToInt(T.Gx(x)), gj = Mathf.RoundToInt(T.Gx(z));
                    int k = gj * T.V + gi;
                    if (!Grassy(k)) continue;
                    float hl = T.h[k - 1], hr = T.h[k + 1], hu = T.h[k - T.V], hd = T.h[k + T.V];
                    if (Mathf.Abs(hr - hl) > 0.2f || Mathf.Abs(hd - hu) > 0.2f) continue;
                    if (W != null && W.LevelAt(x, z) != null) continue;
                    int type = (int)(Veg.Hash(i, j, 5) * 3);
                    var m = meshes[type];
                    if (m.count >= m.cap) continue;
                    float y = T.Height(x, z) - 0.02f;
                    float s = 0.7f + Veg.Hash(i, j, 6) * 0.65f;
                    var q = Th.AxisAngle(Vector3.up, Veg.Hash(i, j, 7) * 6.28f);
                    var mx = Matrix4x4.TRS(new Vector3(x, y, z), q, new Vector3(s, s * (0.8f + Veg.Hash(i, j, 8) * 0.5f), s));
                    // Farbe des Bodens an dieser Stelle (trockene Flecken gelblich), etwas aufgehellt
                    var gc = T.VertexColor(gi, gj);
                    float f = 0.92f + Veg.Hash(i, j, 9) * 0.22f;
                    m.Add(mx, new Color(gc.r * f, gc.g * f * 1.04f, gc.b * f));
                }
            foreach (var m in meshes) m.Upload();
            this.cx = cx; this.cz = cz;
        }

        public void Update(float dt, Vector3 center)
        {
            timer -= dt;
            if (U.Hypot(center.x - cx, center.z - cz) > 3 || timer <= 0)
            {
                timer = 1.2f;
                Rebuild(center.x, center.z);
            }
            Veg.PackFeet(veh, 0.25f, 0.3f);
            mat.SetVectorArray("_BauVeh", veh);
        }

        public void Draw()
        {
            var b = new Bounds(new Vector3(-cx, T.Height(cx, cz), cz), new Vector3(R * 2 + 2, 80, R * 2 + 2));
            foreach (var m in meshes) m.Draw(b);
        }
    }

    public class PlantField
    {
        readonly Terrain T; readonly Water W; readonly Nature N;
        readonly float scale;
        float cx = 1e9f, cz = 1e9f, timer;
        readonly Dictionary<string, InstSet[]> sets = new Dictionary<string, InstSet[]>();
        readonly Material thin, reedM, bushM;
        readonly Color[] bushTint;
        readonly Vector4[] veh = new Vector4[6];
        static readonly string[] ORDER = { "flower", "fern", "reed", "bush" };
        struct Kind { public float sp, R; public int cap; }
        static readonly Dictionary<string, Kind> KINDS = new Dictionary<string, Kind>
        {
            ["flower"] = new Kind { sp = 0.9f, R = 19, cap = 900 },
            ["fern"] = new Kind { sp = 1.5f, R = 26, cap = 700 },
            ["reed"] = new Kind { sp = 0.6f, R = 24, cap = 1500 },
            ["bush"] = new Kind { sp = 3.6f, R = 48, cap = 420 },
        };

        static void Push(List<Vector3> pos, List<Color> col, List<Vector3> nor, Vector3 c, params Vector3[] p)
        {
            foreach (var v in p) { pos.Add(v); col.Add(new Color(c.x, c.y, c.z)); nor.Add(Vector3.up); }
        }

        // Blumen: ein paar Stängel mit Blütenköpfen (Farbe in die Ecken gebacken)
        static Geo Flower(int seed, Vector3 head, Vector3 center)
        {
            var r = new Rng(seed);
            var pos = new List<Vector3>(); var c = new List<Color>(); var nor = new List<Vector3>();
            int n = 4 + (int)(r.Next() * 4);
            var stem = Veg.Lin3(0.3f, 0.48f, 0.2f);
            for (int q = 0; q < n; q++)
            {
                float a = r.Next() * 6.28f, d = Mathf.Sqrt(r.Next()) * 0.12f;
                float x = Mathf.Cos(a) * d, z = Mathf.Sin(a) * d, h = 0.22f + r.Next() * 0.26f;
                float lx = x + (r.Next() - 0.5f) * 0.05f, lz = z + (r.Next() - 0.5f) * 0.05f;
                const float w = 0.01f;
                Push(pos, c, nor, stem, new Vector3(x - w, 0, z), new Vector3(x + w, 0, z), new Vector3(lx, h, lz));
                float Rr = 0.045f + r.Next() * 0.03f;
                for (int p = 0; p < 5; p++)
                {
                    float a0 = (p / 5f) * 6.28f, a1 = ((p + 0.5f) / 5f) * 6.28f;
                    pos.Add(new Vector3(lx, h + 0.005f, lz)); c.Add(new Color(center.x, center.y, center.z)); nor.Add(Vector3.up);
                    pos.Add(new Vector3(lx + Mathf.Cos(a0) * Rr, h, lz + Mathf.Sin(a0) * Rr)); c.Add(new Color(head.x, head.y, head.z)); nor.Add(Vector3.up);
                    pos.Add(new Vector3(lx + Mathf.Cos(a1) * Rr * 0.45f, h + 0.004f, lz + Mathf.Sin(a1) * Rr * 0.45f)); c.Add(new Color(head.x, head.y, head.z)); nor.Add(Vector3.up);
                }
            }
            return Veg.Tris(pos, c, nor);
        }

        // Farn: Wedel strahlen aus der Mitte, gebogen, mit Fiedern
        static Geo Fern(int seed)
        {
            var r = new Rng(seed);
            var pos = new List<Vector3>(); var c = new List<Color>(); var nor = new List<Vector3>();
            int n = 6 + (int)(r.Next() * 3);
            for (int q = 0; q < n; q++)
            {
                float a = (q / (float)n) * 6.28f + r.Next() * 0.4f;
                float L = 0.45f + r.Next() * 0.35f, rise = 0.32f + r.Next() * 0.2f;
                float ca = Mathf.Cos(a), sa = Mathf.Sin(a);
                const int seg = 5;
                float px = 0, py = 0.02f, pz = 0;
                for (int s = 1; s <= seg; s++)
                {
                    float t = s / (float)seg;
                    float nx = ca * L * t, nz = sa * L * t, ny = 0.02f + rise * Mathf.Sin(t * 2.4f) * (1 - t * 0.35f);
                    float w = 0.11f * Mathf.Sin(Mathf.PI * Mathf.Min(1, t * 1.15f)) + 0.012f;
                    float ox = -sa * w, oz = ca * w;
                    float g0 = 0.55f + 0.4f * t;
                    var cc = Veg.Lin3(0.2f * g0, 0.38f * g0, 0.12f * g0);
                    Push(pos, c, nor, cc, new Vector3(px, py, pz), new Vector3(nx + ox, ny - 0.03f, nz + oz), new Vector3(nx, ny, nz));
                    Push(pos, c, nor, cc, new Vector3(px, py, pz), new Vector3(nx, ny, nz), new Vector3(nx - ox, ny - 0.03f, nz - oz));
                    px = nx; py = ny; pz = nz;
                }
            }
            return Veg.Tris(pos, c, nor);
        }

        // Schilf: hohe, schmale Halme, einige mit braunem Kolben
        static Geo Reed(int seed)
        {
            var r = new Rng(seed);
            var pos = new List<Vector3>(); var c = new List<Color>(); var nor = new List<Vector3>();
            int n = 9 + (int)(r.Next() * 5);
            for (int q = 0; q < n; q++)
            {
                float a = r.Next() * 6.28f, d = Mathf.Sqrt(r.Next()) * 0.22f;
                float x = Mathf.Cos(a) * d, z = Mathf.Sin(a) * d;
                float h = 0.9f + r.Next() * 0.8f, w = 0.016f + r.Next() * 0.01f;
                float lean = 0.05f + r.Next() * 0.18f;
                float tx = x + Mathf.Cos(a) * lean, tz = z + Mathf.Sin(a) * lean;
                float f = r.Next() * 6.28f, cxx = Mathf.Cos(f) * w, czz = Mathf.Sin(f) * w;
                var bse = Veg.Lin3(0.34f, 0.42f, 0.2f);
                var tip = r.Next() < 0.3f ? Veg.Lin3(0.66f, 0.6f, 0.38f) : Veg.Lin3(0.46f, 0.58f, 0.27f);
                pos.Add(new Vector3(x - cxx, 0, z - czz)); pos.Add(new Vector3(x + cxx, 0, z + czz)); pos.Add(new Vector3(tx, h, tz));
                c.Add(new Color(bse.x, bse.y, bse.z)); c.Add(new Color(bse.x, bse.y, bse.z)); c.Add(new Color(tip.x, tip.y, tip.z));
                for (int k = 0; k < 3; k++) nor.Add(Vector3.up);
                if (r.Next() < 0.25f)
                {
                    float k0 = h * 0.74f, k1 = h * 0.86f; const float kw = 0.017f;
                    float bx = x + (tx - x) * 0.79f, bz = z + (tz - z) * 0.79f;
                    var br = Veg.Lin3(0.34f, 0.22f, 0.13f);
                    Push(pos, c, nor, br, new Vector3(bx - kw, k0, bz), new Vector3(bx + kw, k0, bz), new Vector3(bx + kw, k1, bz),
                        new Vector3(bx - kw, k0, bz), new Vector3(bx + kw, k1, bz), new Vector3(bx - kw, k1, bz));
                    Push(pos, c, nor, br, new Vector3(bx, k0, bz - kw), new Vector3(bx, k0, bz + kw), new Vector3(bx, k1, bz + kw),
                        new Vector3(bx, k0, bz - kw), new Vector3(bx, k1, bz + kw), new Vector3(bx, k1, bz - kw));
                }
            }
            return Veg.Tris(pos, c, nor);
        }

        // Strauch: mehrere kantige Laubballen, unten dunkler
        static Geo Bush(int seed)
        {
            var r = new Rng(seed);
            var parts = new List<Geo>();
            int n = 6 + (int)(r.Next() * 3);
            for (int q = 0; q < n; q++)
            {
                float rad = 0.3f + r.Next() * 0.22f;
                var g = Geo.Icosahedron(rad, 0);
                float a = (q / (float)n) * 6.28f + r.Next() * 0.8f, d = q < 2 ? r.Next() * 0.15f : 0.35f + r.Next() * 0.35f;
                float sx = 1 + r.Next() * 0.25f, sy = 0.75f + r.Next() * 0.3f, sz = 1 + r.Next() * 0.25f;
                g.Scale(sx, sy, sz);
                g.RotateY(r.Next() * 6.28f);
                float ty = rad * 0.7f + (q < 2 ? 0.35f + r.Next() * 0.3f : r.Next() * 0.3f);
                g.Translate(Mathf.Cos(a) * d, ty, Mathf.Sin(a) * d);
                parts.Add(g);
            }
            var pos = new List<Vector3>(); var c = new List<Color>();
            foreach (var g in parts)
                foreach (var p in g.p)
                {
                    pos.Add(p);
                    float t = Mathf.Clamp01(p.y / 1.0f);
                    float v = 0.55f + 0.5f * t + (r.Next() - 0.5f) * 0.12f;
                    c.Add(new Color(v, v, v));
                }
            return Veg.Tris(pos, c, null); // ohne Index: kantige Flächen wie bei den Bäumen
        }

        public PlantField(Terrain terrain, Water water, Nature nature, float scale = 1)
        {
            T = terrain; W = water; N = nature; this.scale = scale;
            thin = Veg.PlantMat(0.16f, 0.096f, 1.7f, 2.9f, 0.1f, true);
            reedM = Veg.PlantMat(0.07f, 0.042f, 1.7f, 2.9f, 0.12f, true);
            bushM = Veg.PlantMat(0.03f, 0.018f, 1.7f, 2.9f, 0.25f, false);
            Color Y = U.Col(0xf2c818), Vv = U.Col(0x8a5ccf), Wc = U.Col(0xf4f2ea), Yc = U.Col(0xe8b020);
            int Cs(string k, int n) => Mathf.CeilToInt(KINDS[k].cap * scale / n);
            InstSet Mk(Geo g, Material m, int cap, bool shadow, string name) => new InstSet(g.ToMesh(name), m, cap, shadow);
            Vector3 V3(Color c) => new Vector3(c.r, c.g, c.b);
            sets["flower"] = new[]
            {
                Mk(Flower(3, V3(Wc), V3(Yc)), thin, Cs("flower", 3), false, "Margerite"),
                Mk(Flower(7, V3(Y), new Vector3(Y.r, Y.g * 0.9f, Y.b)), thin, Cs("flower", 3), false, "Hahnenfuß"),
                Mk(Flower(13, V3(Vv), new Vector3(Vv.r * 0.8f, Vv.g * 0.8f, Vv.b)), thin, Cs("flower", 3), false, "Glockenblume"),
            };
            sets["fern"] = new[] { Mk(Fern(5), thin, Cs("fern", 2), false, "Farn"), Mk(Fern(19), thin, Cs("fern", 2), false, "Farn") };
            sets["reed"] = new[] { Mk(Reed(8), reedM, Cs("reed", 2), false, "Schilf"), Mk(Reed(29), reedM, Cs("reed", 2), false, "Schilf") };
            sets["bush"] = new[]
            {
                Mk(Bush(4), bushM, Cs("bush", 3), true, "Strauch"), Mk(Bush(15), bushM, Cs("bush", 3), true, "Strauch"), Mk(Bush(41), bushM, Cs("bush", 3), true, "Strauch"),
            };
            bushTint = new[] { U.Col(0x4f7a2c), U.Col(0x5d8a34), U.Col(0x44692a), U.Col(0x6b8f3a) };
        }

        bool Untouched(int k)
        {
            if (T.fill[k] > 0.008f || T.wear[k] > 0.04f) return false;
            if (T.h0[k] - T.h[k] > 0.03f) return false;
            if (T.pave != null && T.pave0[k] > 0) return false;
            if (T.zone[k] != 0) return false;
            return true;
        }

        void Rebuild(float cx, float cz)
        {
            var sim = W?.sim;
            float E = T.half - 0.8f;
            var rocks = new List<Nature.Rock>();
            if (N != null) foreach (var o in N.rocks) if (U.Hypot(o.x - cx, o.z - cz) < KINDS["bush"].R + 3) rocks.Add(o);
            bool Occupied(float x, float z, float r)
            {
                foreach (var o in rocks) if ((o.x - x) * (o.x - x) + (o.z - z) * (o.z - z) < (o.r + r) * (o.r + r)) return true;
                return false;
            }
            foreach (var kind in ORDER)
            {
                var K = KINDS[kind];
                float sp = K.sp, R = K.R * (kind == "bush" ? 1 : Mathf.Sqrt(scale)), R2 = R * R;
                var meshes = sets[kind];
                foreach (var m in meshes) m.Clear();
                int seed = kind == "flower" ? 11 : kind == "fern" ? 23 : kind == "reed" ? 37 : 53;
                int i0 = Mathf.FloorToInt((cx - R) / sp), i1 = Mathf.CeilToInt((cx + R) / sp);
                int j0 = Mathf.FloorToInt((cz - R) / sp), j1 = Mathf.CeilToInt((cz + R) / sp);
                for (int j = j0; j <= j1; j++)
                    for (int i = i0; i <= i1; i++)
                    {
                        float x = i * sp + (Veg.Hash(i, j, seed + 2) - 0.5f) * sp * 0.9f, z = j * sp + (Veg.Hash(i, j, seed + 3) - 0.5f) * sp * 0.9f;
                        float dx = x - cx, dz = z - cz, d2 = dx * dx + dz * dz;
                        if (d2 > R2 || Mathf.Abs(x) > E || Mathf.Abs(z) > E) continue;
                        int gi = Mathf.RoundToInt(T.Gx(x)), gj = Mathf.RoundToInt(T.Gx(z));
                        int k = gj * T.V + gi;
                        if (!Untouched(k)) continue;
                        int surf = T.surf[k];
                        float hs = Veg.Hash(i, j, seed + 1);
                        float g = T.Height(x, z);
                        float s;
                        if (kind == "flower")
                        {
                            if (surf != 0) continue;
                            float patch = (float)Noise.N2(x * 0.09 + 3.1, z * 0.09 - 7.7);
                            if (hs > 0.22f + Mathf.Max(0, patch) * 0.9f) continue;
                            s = 0.8f + Veg.Hash(i, j, seed + 6) * 0.5f;
                        }
                        else if (kind == "fern")
                        {
                            if (surf != SURF.FOREST) continue;
                            if (hs > 0.42f) continue;
                            s = 0.7f + Veg.Hash(i, j, seed + 6) * 0.7f;
                        }
                        else if (kind == "reed")
                        {
                            if (sim == null) continue;
                            if (surf != SURF.SAND && surf != SURF.BED) continue;
                            var lv = W.LevelAt(x, z);
                            if (lv != null)
                            {
                                float dep = lv.Value - g;
                                int q = sim.Idx(x, z);
                                if (dep > 0.38f || Mathf.Abs(sim.vx[q]) + Mathf.Abs(sim.vz[q]) > 0.35f) continue;
                                if (hs > 0.75f) continue;
                            }
                            else if (surf != SURF.SAND || hs > 0.2f) continue;
                            s = 0.75f + Veg.Hash(i, j, seed + 6) * 0.5f;
                        }
                        else
                        {
                            // Sträucher: Waldrand und Unterholz, einzeln auf Wiesen und an Hängen
                            if (surf != 0 && surf != SURF.FOREST) continue;
                            if (W != null && W.LevelAt(x, z) != null) continue;
                            float thick = surf == SURF.FOREST ? 0.36f : 0.12f + Mathf.Max(0, (float)Noise.N2(x * 0.05 - 1.3, z * 0.05 + 2.2)) * 0.25f;
                            if (hs > thick) continue;
                            if (Occupied(x, z, 0.9f)) continue;
                            s = 0.7f + Veg.Hash(i, j, seed + 6) * 0.8f;
                            float e = Mathf.Sqrt(d2) / R;
                            if (e > 0.8f) s *= Mathf.Max(0.05f, (1 - e) / 0.2f);
                        }
                        // steile Stellen: keine Blumen und kein Schilf
                        if (kind != "bush" && kind != "fern")
                        {
                            float hl = T.h[k - 1], hr = T.h[k + 1], hu = T.h[k - T.V], hd = T.h[k + T.V];
                            if (Mathf.Abs(hr - hl) > 0.25f || Mathf.Abs(hd - hu) > 0.25f) continue;
                        }
                        int type = (int)(Veg.Hash(i, j, seed + 5) * meshes.Length);
                        var m = meshes[type];
                        if (m.count >= m.cap) continue;
                        var rq = Th.AxisAngle(Vector3.up, Veg.Hash(i, j, seed + 7) * 6.28f);
                        var mx = Matrix4x4.TRS(new Vector3(x, g - 0.03f, z), rq, new Vector3(s, s * (0.85f + Veg.Hash(i, j, seed + 8) * 0.35f), s));
                        Color col;
                        if (kind == "bush")
                        {
                            var tc = bushTint[(int)(Veg.Hash(i, j, seed + 9) * 4)];
                            float f = (0.9f + Veg.Hash(i, j, seed + 10) * 0.2f) * 1.3f;
                            col = new Color(tc.r * f, tc.g * f, tc.b * f);
                        }
                        else
                        {
                            float f = 0.9f + Veg.Hash(i, j, seed + 9) * 0.2f;
                            col = new Color(f, f, f);
                        }
                        m.Add(mx, col);
                    }
                foreach (var m in meshes) m.Upload();
            }
            this.cx = cx; this.cz = cz;
        }

        public void Update(float dt, Vector3 center)
        {
            timer -= dt;
            if (U.Hypot(center.x - cx, center.z - cz) > 3.5f || timer <= 0)
            {
                timer = 1.5f;
                Rebuild(center.x, center.z);
            }
            Veg.PackFeet(veh, 0.3f, 0.4f);
            thin.SetVectorArray("_BauVeh", veh); reedM.SetVectorArray("_BauVeh", veh); bushM.SetVectorArray("_BauVeh", veh);
        }

        public void Draw()
        {
            var b = new Bounds(new Vector3(-cx, T.Height(cx, cz), cz), new Vector3(KINDS["bush"].R * 2 + 4, 100, KINDS["bush"].R * 2 + 4));
            foreach (var kind in ORDER) foreach (var m in sets[kind]) m.Draw(b);
        }
    }

    // Erdbrocken und Kiesel als echte 3D-Körper auf losem Boden rund um die Kamera
    public class RubbleField
    {
        readonly Terrain T; readonly Water W;
        readonly float R, Rg;
        float effL, effS, cx = 1e9f, cz = 1e9f, timer, cool;
        int ver = -1;
        readonly InstSet[] lumps, stones;
        readonly short[] offL, offS;

        // kantiger Brocken: Ikosaeder mit verschobenen Ecken, flache Facetten
        static Geo Lump(int seed, int detail, float flat)
        {
            var g = Geo.Icosahedron(1, detail);
            var jit = new Dictionary<(long, long, long), float>();
            var r = new Rng(seed);
            for (int i = 0; i < g.p.Count; i++)
            {
                var p = g.p[i];
                var key = ((long)Math.Round(p.x * 1000.0), (long)Math.Round(p.y * 1000.0), (long)Math.Round(p.z * 1000.0));
                if (!jit.TryGetValue(key, out float f)) { f = 0.7f + r.Next() * 0.55f; jit[key] = f; }
                g.p[i] = new Vector3(p.x * f, p.y * f * flat, p.z * f);
            }
            return g.ComputeNormals();
        }

        static short[] Offsets(float sp, float R)
        {
            int n = Mathf.CeilToInt(R / sp) + 1;
            var L = new List<(int di, int dj, int d)>();
            for (int dj = -n; dj <= n; dj++)
                for (int di = -n; di <= n; di++)
                    if ((di * di + dj * dj) * sp * sp <= (R + sp) * (R + sp)) L.Add((di, dj, di * di + dj * dj));
            // stabil nach Abstand sortieren (wie Array.sort in der Browser-Fassung)
            var sorted = L.Select((o, q) => (o, q)).OrderBy(t => t.o.d).ThenBy(t => t.q).Select(t => t.o).ToList();
            var outA = new short[sorted.Count * 2];
            for (int q = 0; q < sorted.Count; q++) { outA[q * 2] = (short)sorted[q].di; outA[q * 2 + 1] = (short)sorted[q].dj; }
            return outA;
        }

        public RubbleField(Terrain terrain, Water water, float radius = 17, int max = 5200, int stonesMax = 7000)
        {
            T = terrain; W = water; R = radius; Rg = radius * 0.72f;
            effL = R; effS = Rg;
            var mat = Mats.Instanced(Mats.Lambert(Color.white));
            lumps = new[] { Lump(11, 0, 0.75f), Lump(29, 0, 0.62f), Lump(53, 0, 0.85f) }
                .Select((g, q) => new InstSet(g.ToMesh("Klumpen" + q), mat, Mathf.CeilToInt(max / 3f), false)).ToArray();
            var oct = Geo.Octahedron(1, 0);
            oct.Scale(1, 0.55f, 0.8f); oct.ComputeNormals();
            stones = new[] { oct, Lump(71, 0, 0.6f) }
                .Select((g, q) => new InstSet(g.ToMesh("Kiesel" + q), mat, Mathf.CeilToInt(stonesMax / 2f), false)).ToArray();
            offL = Offsets(0.3f, R);
            offS = Offsets(0.17f, Rg);
        }

        // Art des losen Materials: 0 keins, 1 Erde, 2 Kies, 3 dunkle Schollen, 4 frisch abgegraben
        int KindAt(int k)
        {
            float fl = T.fill[k];
            if (fl > 0.012f)
            {
                int m = T.fillMat[k];
                if (m == MAT.SOIL || m == MAT.NATURAL) return fl > 0.03f ? 1 : 0;
                if (m == MAT.GRAVEL) return 2;
                if (m == MAT.MILLINGS || m == MAT.ASPHALT || m == MAT.RUBBLE) return 3;
                return 0;
            }
            if (T.pave != null && T.pave0[k] > 0) return 0;
            if (T.h0[k] - T.h[k] > 0.06f) return 4;
            if (T.surf[k] == MAT.GRAVEL) return 2;
            return 0;
        }

        bool Wet(float x, float z)
        {
            if (W == null) return false;
            var lv = W.LevelAt(x, z);
            return lv != null && lv.Value > T.Height(x, z) + 0.04f;
        }

        void Rebuild(float cx, float cz)
        {
            float E = T.half - 0.6f;
            foreach (var m in lumps) m.Clear();
            foreach (var m in stones) m.Clear();
            float fullL = -1, fullS = -1;
            // Erdklumpen: Raster 0,3 m
            {
                float sp = 0.3f, Rr = effL, R2 = Rr * Rr;
                int ic = Mathf.RoundToInt(cx / sp), jc = Mathf.RoundToInt(cz / sp);
                for (int q = 0; q < offL.Length; q += 2)
                {
                    int i = ic + offL[q], j = jc + offL[q + 1];
                    float x = i * sp + (Veg.Hash(i, j, 2) - 0.5f) * sp, z = j * sp + (Veg.Hash(i, j, 3) - 0.5f) * sp;
                    if (Mathf.Abs(x) > E || Mathf.Abs(z) > E) continue;
                    float dx = x - cx, dz = z - cz, d2 = dx * dx + dz * dz;
                    if (d2 > R2) continue;
                    int gi = Mathf.RoundToInt(T.Gx(x)), gj = Mathf.RoundToInt(T.Gx(z));
                    int k = gj * T.V + gi;
                    int kind = KindAt(k);
                    if (kind != 1 && kind != 3 && kind != 4) continue;
                    if (kind == 4 && (Mathf.Abs(T.h[k + 1] - T.h[k - 1]) > 0.3f || Mathf.Abs(T.h[k + T.V] - T.h[k - T.V]) > 0.3f)) continue;
                    float h = Veg.Hash(i, j, 1);
                    float dens = kind == 4 ? 0.22f : kind == 3 ? 0.5f : Mathf.Min(1, 0.35f + T.fill[k] * 4);
                    if (d2 > R2 * 0.55f) dens *= 1 - (d2 / R2 - 0.55f) / 0.45f;
                    if (h > dens) continue;
                    if (Wet(x, z)) continue;
                    int type = (int)(Veg.Hash(i, j, 5) * 3);
                    var m = lumps[type];
                    if (m.count >= m.cap) { if (fullL < 0) fullL = d2; continue; }
                    float big = Veg.Hash(i, j, 6);
                    float sz = kind == 3 ? 0.06f + big * 0.08f : 0.08f + big * big * 0.17f;
                    float y = T.Height(x, z) - sz * 0.32f;
                    var rq = Th.Euler((Veg.Hash(i, j, 7) - 0.5f) * 0.8f, Veg.Hash(i, j, 8) * 6.28f, (Veg.Hash(i, j, 9) - 0.5f) * 0.8f);
                    var mx = Matrix4x4.TRS(new Vector3(x, y, z), rq, new Vector3(sz * (0.9f + Veg.Hash(i, j, 10) * 0.4f), sz, sz * (0.9f + Veg.Hash(i, j, 11) * 0.4f)));
                    var gc = T.VertexColor(gi, gj);
                    float f = 0.62f + Veg.Hash(i, j, 12) * 0.66f;
                    m.Add(mx, new Color(gc.r * f, gc.g * f, gc.b * f));
                }
            }
            // Kiesel: Raster 0,17 m, kleiner Radius
            {
                float sp = 0.17f, Rr = effS, R2 = Rr * Rr;
                int ic = Mathf.RoundToInt(cx / sp), jc = Mathf.RoundToInt(cz / sp);
                for (int q = 0; q < offS.Length; q += 2)
                {
                    int i = ic + offS[q], j = jc + offS[q + 1];
                    float x = i * sp + (Veg.Hash(i, j, 22) - 0.5f) * sp, z = j * sp + (Veg.Hash(i, j, 23) - 0.5f) * sp;
                    if (Mathf.Abs(x) > E || Mathf.Abs(z) > E) continue;
                    float dx = x - cx, dz = z - cz, d2 = dx * dx + dz * dz;
                    if (d2 > R2) continue;
                    int gi = Mathf.RoundToInt(T.Gx(x)), gj = Mathf.RoundToInt(T.Gx(z));
                    int k = gj * T.V + gi;
                    if (KindAt(k) != 2) continue;
                    float dens = 0.92f;
                    if (d2 > R2 * 0.55f) dens *= 1 - (d2 / R2 - 0.55f) / 0.45f;
                    if (Veg.Hash(i, j, 21) > dens) continue;
                    int type = Veg.Hash(i, j, 25) < 0.5f ? 0 : 1;
                    var m = stones[type];
                    if (m.count >= m.cap) { if (fullS < 0) fullS = d2; continue; }
                    float sz = 0.04f + Mathf.Pow(Veg.Hash(i, j, 26), 2) * 0.08f;
                    float y = T.Height(x, z) - sz * 0.2f;
                    var rq = Th.Euler((Veg.Hash(i, j, 27) - 0.5f) * 1.2f, Veg.Hash(i, j, 28) * 6.28f, (Veg.Hash(i, j, 29) - 0.5f) * 1.2f);
                    var mx = Matrix4x4.TRS(new Vector3(x, y, z), rq, new Vector3(sz * (0.9f + Veg.Hash(i, j, 30) * 0.5f), sz, sz));
                    // eigene Gesteinsfarbe: meist hellgrau mit Blaustich, einige fast weiß, einige dunkel, wenige bräunlich
                    float v = Veg.Hash(i, j, 31);
                    float lum = v > 0.86f ? 0.86f : v < 0.14f ? 0.34f + v : 0.52f + (v - 0.14f) * 0.4f;
                    float warm = Veg.Hash(i, j, 32) < 0.12f ? 0.05f : 0;
                    m.Add(mx, new Color(U.SrgbToLinear(lum + warm), U.SrgbToLinear(lum + warm * 0.3f), U.SrgbToLinear(Mathf.Min(1, lum * 1.03f + 0.015f - warm))));
                }
            }
            foreach (var m in lumps) m.Upload();
            foreach (var m in stones) m.Upload();
            // Radius anpassen: voll → auf den erreichten Abstand verkleinern, viel Platz → langsam wieder wachsen
            float Adapt(float eff, float max, float full, float used) =>
                full >= 0 ? Mathf.Max(4, Mathf.Sqrt(full) * 0.97f) : used < 0.7f ? Mathf.Min(max, eff * 1.15f + 0.3f) : eff;
            effL = Adapt(effL, R, fullL, lumps.Max(m => m.count) / (float)lumps[0].cap);
            effS = Adapt(effS, Rg, fullS, stones.Max(m => m.count) / (float)stones[0].cap);
            this.cx = cx; this.cz = cz;
            ver = T.version;
        }

        public void Update(float dt, Vector3 center)
        {
            timer -= dt; cool -= dt;
            bool moved = U.Hypot(center.x - cx, center.z - cz) > 2.5f;
            bool changed = false;
            if (!moved && cool <= 0 && T.version != ver)
            {
                changed = T.ChangedSince(ver, Mathf.FloorToInt(T.Gx(cx - R)), Mathf.FloorToInt(T.Gx(cz - R)), Mathf.CeilToInt(T.Gx(cx + R)), Mathf.CeilToInt(T.Gx(cz + R)));
                if (!changed) ver = T.version;
            }
            if (moved || changed || timer <= 0)
            {
                timer = 4; cool = 0.3f;
                Rebuild(center.x, center.z);
            }
        }

        public void Draw()
        {
            var b = new Bounds(new Vector3(-cx, T.Height(cx, cz), cz), new Vector3(R * 2 + 2, 60, R * 2 + 2));
            foreach (var m in lumps) m.Draw(b);
            foreach (var m in stones) m.Draw(b);
        }
    }
}
