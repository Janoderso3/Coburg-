// Fahrspuren (Port von tracks.js): Reifen- und Kettenabdrücke als Streifen mit Profil, die dem Gelände folgen.
// Auf Gras richten sich die Halme langsam wieder auf (Spur verblasst), in Erde und Sand bleiben sie.
// Wird an der Stelle gegraben oder etwas aufgeschüttet, verschwindet der Abdruck.
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Bau
{
    public class TrackMarks
    {
        const int MAXS = 6000;     // Segmente im Ringpuffer
        const float LIFT = 0.025f; // über dem Gelände (gegen Flimmern)
        const float STEP = 0.3f;   // Segmentlänge in m

        class Look { public Color c; public float a, life; }
        static Look Lk(float r, float g, float b, float a, float life) => new Look { c = U.Lin(r, g, b), a = a, life = life };
        static readonly Look GRASS = Lk(0.25f, 0.29f, 0.12f, 0.5f, 240), FOREST = Lk(0.2f, 0.15f, 0.09f, 0.6f, 600),
            SOIL = Lk(0.24f, 0.17f, 0.11f, 0.85f, 1e9f), DUG = Lk(0.22f, 0.16f, 0.1f, 0.75f, 1e9f), SAND = Lk(0.45f, 0.38f, 0.28f, 0.7f, 1e9f),
            GRAVEL = Lk(0.36f, 0.35f, 0.33f, 0.35f, 900), PATH = Lk(0.3f, 0.25f, 0.19f, 0.4f, 600);

        // Profil-Atlas: drei Spalten (Reifen, Kette, glatte Walze), in Fahrtrichtung kachelbar
        static Texture2D TreadTexture()
        {
            const int W = 192, H = 256;
            long seed = 7;
            float Rnd() { seed = seed * 16807 % 2147483647; return seed / 2147483647f; }
            var px = new Color32[W * H];
            for (int y = 0; y < H; y++)
                for (int x = 0; x < W; x++)
                {
                    int col = x / 64; float u = (x % 64) / 63f, v = (float)y / H;
                    float edge = Mathf.Min(1, Mathf.Min(u, 1 - u) / 0.14f);
                    float a, lum;
                    if (col == 0)
                    {
                        // Reifen: schräge Stollen, links und rechts versetzt
                        float side = u < 0.5f ? 0 : 0.5f;
                        float c = Mathf.Abs(u - 0.5f) * 2;
                        float ph = (v * 6 + c * 0.45f + side) % 1;
                        bool lug = ph < 0.4f;
                        bool mid = Mathf.Abs(u - 0.5f) < 0.04f;
                        a = (0.4f + 0.55f * (lug ? 1 : 0)) * edge * (mid ? 0.6f : 1);
                        lum = lug ? 0.55f : 1.0f;
                    }
                    else if (col == 1)
                    {
                        // Kette: Bodenplatten mit querem Greifersteg, dazwischen eine schmale Fuge
                        float ph = (v * 5) % 1;
                        bool bar = ph < 0.2f, gap = ph > 0.93f;
                        a = (0.6f + 0.35f * (bar ? 1 : 0) - 0.25f * (gap ? 1 : 0)) * edge;
                        lum = bar ? 0.5f : gap ? 0.85f : 0.9f;
                    }
                    else { a = 0.6f * edge; lum = 0.92f; }
                    float n = Rnd() * 0.18f;
                    byte l = (byte)Mathf.RoundToInt(255 * U.Clamp(lum - n * 0.4f, 0, 1));
                    px[y * W + x] = new Color32(l, l, l, (byte)Mathf.RoundToInt(255 * U.Clamp(a * (0.88f + n), 0, 1)));
                }
            var t = Mats.MakeTex(W, H, (x, y) => px[y * W + x], true, true);
            t.wrapModeU = TextureWrapMode.Clamp;
            t.wrapModeV = TextureWrapMode.Repeat;
            return t;
        }

        class Line
        {
            public Wheel wheel; public float a, b, w, rep; public int col;
            public bool started, has; public float x, z, v; public Vector2 pl, pr;
        }

        readonly Terrain T;
        float t;
        int head, count, rr;
        readonly Dictionary<Vehicle, List<Line>> lines = new Dictionary<Vehicle, List<Line>>();
        readonly Vector3[] P, N; readonly Vector2[] UV; readonly Color[] C;
        readonly float[] bas, born, life, y0;
        readonly Mesh mesh;
        readonly Material mat;
        int dMin = int.MaxValue, dMax = -1, nMin = int.MaxValue, nMax = -1;

        public TrackMarks(Terrain terrain)
        {
            T = terrain;
            P = new Vector3[MAXS * 4]; N = new Vector3[MAXS * 4]; UV = new Vector2[MAXS * 4]; C = new Color[MAXS * 4];
            bas = new float[MAXS]; born = new float[MAXS]; life = new float[MAXS]; y0 = new float[MAXS * 4];
            mesh = new Mesh { name = "Spuren" };
            mesh.MarkDynamic();
            mesh.SetVertexBufferParams(MAXS * 4,
                new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3, 0),
                new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.Float32, 3, 1),
                new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.Float32, 4, 2),
                new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 2, 3));
            // Ecken: 0 hinten links, 1 hinten rechts, 2 vorne links, 3 vorne rechts (Dreiecke für den gespiegelten Raum umgedreht)
            var idx = new ushort[MAXS * 6];
            for (int s = 0; s < MAXS; s++)
            {
                int i = s * 4, o = s * 6;
                idx[o] = (ushort)i; idx[o + 1] = (ushort)(i + 2); idx[o + 2] = (ushort)(i + 1);
                idx[o + 3] = (ushort)(i + 1); idx[o + 4] = (ushort)(i + 2); idx[o + 5] = (ushort)(i + 3);
            }
            const MeshUpdateFlags F = MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices | MeshUpdateFlags.DontNotifyMeshUsers;
            mesh.SetIndexBufferParams(MAXS * 6, IndexFormat.UInt16);
            mesh.SetIndexBufferData(idx, 0, 0, idx.Length, F);
            mesh.subMeshCount = 1;
            mesh.SetSubMesh(0, new SubMeshDescriptor(0, 0), F);
            mesh.bounds = FxCol.All;
            mat = Mats.Transparent(Mats.Lambert(Color.white, true, TreadTexture()), 1);
            mat.SetFloat("_ZWrite", 0);
            mat.SetFloat("_OffF", -4);
            mat.SetFloat("_OffU", -4);
            mat.SetFloat("_Cull", 0);
            mat.renderQueue = (int)RenderQueue.Transparent - 50;
        }

        // Kontaktlinien je Maschine: Räder der hintersten Achse, Kettenmitten
        List<Line> Spec(Vehicle v)
        {
            var L = new List<Line>();
            if (v.wheels.Count > 0)
            {
                float minZ = float.PositiveInfinity;
                foreach (var w in v.wheels) minZ = Mathf.Min(minZ, w.lz);
                foreach (var w in v.wheels) if (Mathf.Abs(w.lz - minZ) < 0.05f) L.Add(new Line { wheel = w, w = v.tireW > 0 ? v.tireW : 0.45f, col = 0, rep = 1.6f });
                return L;
            }
            if (v.kind == "tracked")
            {
                foreach (int sd in new[] { 1, -1 }) L.Add(new Line { a = 0, b = sd * v.hw, w = v.shoeW > 0 ? v.shoeW : 0.6f, col = 1, rep = 1.0f });
                return L;
            }
            foreach (int sd in new[] { 1, -1 }) L.Add(new Line { a = -v.hl, b = sd * v.hw, w = v.tireW > 0 ? v.tireW : 0.5f, col = 0, rep = 1.6f });
            return L;
        }

        // Untergrund an einer Stelle → Aussehen (null = kein Abdruck, z. B. Beton, Wasser)
        Look LookAt(float x, float z)
        {
            if (!T.Inside(x, z, 0.3f)) return null;
            var nat = Game.I.nature;
            if (nat != null)
            {
                var lv = nat.water.LevelAt(x, z);
                if (lv != null && T.Height(x, z) < lv.Value + 0.02f) return null;
            }
            int i = Mathf.Clamp(Mathf.RoundToInt(T.Gx(x)), 0, T.N), j = Mathf.Clamp(Mathf.RoundToInt(T.Gx(z)), 0, T.N);
            int k = j * T.V + i;
            float fl = T.fill[k];
            if (fl > 0.02f)
            {
                int m = T.fillMat[k];
                if (m == MAT.HOTMIX) return null;
                return m == MAT.SOIL || m == MAT.NATURAL ? SOIL : GRAVEL;
            }
            if (T.pave != null && T.pave[k] > 0.005f) return null;
            if (T.h0[k] - (T.h[k] - fl) > 0.04f) return DUG;
            int s = T.surf[k];
            if (s == MAT.CONCRETE) return null;
            if (s == MAT.GRAVEL) return GRAVEL;
            if (s == SURF.SAND || s == SURF.BED) return SAND;
            if (s == SURF.FOREST) return FOREST;
            if (s == SURF.PATH) return PATH;
            return GRASS;
        }

        public void Clear()
        {
            head = count = rr = 0;
            lines.Clear();
            mesh.SetSubMesh(0, new SubMeshDescriptor(0, 0), MeshUpdateFlags.DontRecalculateBounds);
        }

        public void Update(float dt, List<Vehicle> vehicles)
        {
            t += dt;
            foreach (var v in vehicles)
            {
                if (!lines.TryGetValue(v, out var L)) lines[v] = L = Spec(v);
                foreach (var l in L) StepLine(v, l);
            }
            Resync(Mathf.Min(count, 350));
            Flush();
        }

        void StepLine(Vehicle v, Line L)
        {
            float x, z, y;
            if (L.wheel != null)
            {
                var p = L.wheel.WorldPos();
                x = p.x; z = p.z; y = p.y - (v.wheelR > 0 ? v.wheelR : 0.5f);
            }
            else
            {
                float c = Mathf.Cos(v.yaw), s = Mathf.Sin(v.yaw);
                x = v.pos.x + s * L.a + c * L.b;
                z = v.pos.z + c * L.a - s * L.b;
                y = v.pos.y;
            }
            if (!T.Inside(x, z, 0.5f) || y > T.Height(x, z) + 0.3f) { L.started = false; return; }
            if (!L.started) { L.x = x; L.z = z; L.started = true; L.has = false; return; }
            float dx = x - L.x, dz = z - L.z, d = U.Hypot(dx, dz);
            if (d < STEP) return;
            if (d > 2.5f) { L.x = x; L.z = z; L.has = false; return; } // versetzt (z. B. geborgen)
            float lx = Mathf.Cos(v.yaw), lz = -Mathf.Sin(v.yaw), hw = L.w / 2;
            if (!L.has)
            {
                L.pl = new Vector2(L.x + lx * hw, L.z + lz * hw);
                L.pr = new Vector2(L.x - lx * hw, L.z - lz * hw);
                L.v = 0;
                L.has = true;
            }
            var cl = new Vector2(x + lx * hw, z + lz * hw);
            var cr = new Vector2(x - lx * hw, z - lz * hw);
            float v1 = L.v + d / L.rep;
            var look = LookAt((L.x + x) / 2, (L.z + z) / 2);
            if (look != null)
            {
                // hinteres Paar zuerst, damit die Fläche nach oben zeigt (auch beim Rückwärtsfahren)
                bool fwd = dx * Mathf.Sin(v.yaw) + dz * Mathf.Cos(v.yaw) >= 0;
                if (fwd) AddSeg(L.pl, L.pr, cl, cr, L.v, v1, L.col, look);
                else AddSeg(cl, cr, L.pl, L.pr, v1, L.v, L.col, look);
            }
            L.pl = cl; L.pr = cr;
            L.v = v1 - Mathf.Floor(v1);
            L.x = x; L.z = z;
        }

        void AddSeg(Vector2 rl, Vector2 rrr, Vector2 fl, Vector2 fr, float vr, float vf, int col, Look look)
        {
            int s = head;
            head = (head + 1) % MAXS;
            count = Mathf.Min(MAXS, count + 1);
            float u0 = col / 3f + 0.012f, u1 = (col + 1) / 3f - 0.012f;
            var pts = new[] { rl, rrr, fl, fr };
            for (int q = 0; q < 4; q++)
            {
                int i = s * 4 + q; var p = pts[q];
                float y = T.Height(p.x, p.y);
                P[i] = new Vector3(-p.x, y + LIFT, p.y);
                N[i] = Th.P(T.Normal(p.x, p.y));
                UV[i] = new Vector2(q % 2 == 1 ? u1 : u0, q < 2 ? vr : vf);
                C[i] = new Color(look.c.r, look.c.g, look.c.b, look.a);
                y0[i] = y;
            }
            bas[s] = look.a;
            born[s] = t;
            life[s] = look.life;
            nMin = Mathf.Min(nMin, s);
            nMax = Mathf.Max(nMax, s);
        }

        // Abdrücke dem Gelände nachführen; Gras erholt sich, umgegrabene Stellen verlieren die Spur
        void Resync(int n)
        {
            if (n == 0) return;
            for (int c = 0; c < n; c++)
            {
                int s = rr;
                rr = (rr + 1) % count;
                if (C[s * 4].a <= 0 && bas[s] <= 0) continue;
                float a = bas[s] * U.Clamp((life[s] - (t - born[s])) / 30, 0, 1);
                for (int q = 0; q < 4; q++)
                {
                    int i = s * 4 + q;
                    float y = T.Height(-P[i].x, P[i].z);
                    if (Mathf.Abs(y - y0[i]) > 0.2f) a = 0;
                    P[i].y = y + LIFT;
                }
                if (a <= 0) bas[s] = 0;
                for (int q = 0; q < 4; q++) C[s * 4 + q].a = a;
                dMin = Mathf.Min(dMin, s);
                dMax = Mathf.Max(dMax, s);
            }
        }

        void Flush()
        {
            const MeshUpdateFlags F = MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices | MeshUpdateFlags.DontNotifyMeshUsers;
            int lo = Mathf.Min(dMin, nMin), hi = Mathf.Max(dMax, nMax);
            if (hi >= lo && hi >= 0)
            {
                int a = lo * 4, n = (hi - lo + 1) * 4;
                mesh.SetVertexBufferData(P, a, a, n, 0, F);
                mesh.SetVertexBufferData(C, a, a, n, 2, F);
            }
            if (nMax >= nMin && nMax >= 0)
            {
                int a = nMin * 4, n = (nMax - nMin + 1) * 4;
                mesh.SetVertexBufferData(N, a, a, n, 1, F);
                mesh.SetVertexBufferData(UV, a, a, n, 3, F);
                mesh.SetSubMesh(0, new SubMeshDescriptor(0, count * 6), F);
            }
            dMin = nMin = int.MaxValue;
            dMax = nMax = -1;
        }

        public void Draw()
        {
            if (count == 0) return;
            var rp = new RenderParams(mat) { worldBounds = FxCol.All, shadowCastingMode = ShadowCastingMode.Off, receiveShadows = true };
            Graphics.RenderMesh(rp, mesh, 0, Matrix4x4.identity);
        }
    }
}
