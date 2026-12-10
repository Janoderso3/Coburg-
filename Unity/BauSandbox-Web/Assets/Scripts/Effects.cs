// Partikel (Port von effects.js): fallendes Material (trägt echtes Volumen), Staub und Abgas, Erdbrocken.
// Gerechnet wird im Browser-Raum; gezeichnet über Instanzen (InstSet) bzw. ein zur Kamera gedrehtes Netz.
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Bau
{
    // fallendes Material: Krümel und Brocken (Auffangbehälter wie die Kippermulde prüfen beide)
    public class Falling { public float x, y, z, vx, vy, vz, vol; public int mat; public bool inW; }
    public interface ICatcher { bool TryCatch(Falling o); }

    public static class FxCol
    {
        static readonly Dictionary<int, Color> cache = new Dictionary<int, Color>();
        public static Color Lin(int hex)
        {
            if (!cache.TryGetValue(hex, out var c)) cache[hex] = c = U.Col(hex);
            return c;
        }
        public static readonly Bounds All = new Bounds(Vector3.zero, Vector3.one * 1e5f);
    }

    public class SoilParticles
    {
        static readonly Dictionary<int, int[]> MAT_COLOR = new Dictionary<int, int[]>
        {
            [MAT.SOIL] = new[] { 0x834f3c, 0x925a45, 0x724433, 0x9c6550 },
            [MAT.RUBBLE] = new[] { 0x8f8a84, 0xa09890, 0x7a6058, 0x9a5a44 },
            [MAT.GRAVEL] = new[] { 0xb4b7ba, 0x9a9da2, 0xcfd0d0, 0x84878c },
            [MAT.CONCRETE] = new[] { 0x9c9c98, 0xa8a8a2 },
            [MAT.ASPHALT] = new[] { 0x4a4845, 0x5a5853, 0x3d3b39 },
            [MAT.MILLINGS] = new[] { 0x3a3836, 0x46433f, 0x2f2d2b },
            [MAT.HOTMIX] = new[] { 0x1a1918, 0x232120, 0x141312 },
        };
        public class Crumb : Falling { public float sz, rx, ry, life; public int col; }
        readonly List<Crumb> p = new List<Crumb>();
        readonly int max;
        readonly InstSet set;

        public SoilParticles(int max = 900)
        {
            this.max = max;
            var mat = Mats.Instanced(Mats.Lambert(Color.white));
            mat.SetFloat("_RecvShadow", 0);
            set = new InstSet(Geo.Icosahedron(1, 0).ToMesh("Krümel"), mat, max, false) { receive = false };
        }

        // vol = echtes Volumen in m³, das bei der Landung abgelegt wird
        public void Spawn(float x, float y, float z, float vx, float vy, float vz, float vol, int mat, float size = 0)
        {
            // reine Schau-Klumpen (ohne Volumen) verdrängen keine echten Krümel
            if (vol <= 0 && p.Count >= max - 60) return;
            if (p.Count >= max)
            {
                // ältestes Teilchen sofort ablegen
                var o0 = p[0];
                p.RemoveAt(0);
                Land(o0);
            }
            float sz = size > 0 ? size : Mathf.Max(0.06f, Mathf.Min(0.22f, Mathf.Pow(Mathf.Max(vol, 0.0002f), 1f / 3) * 0.6f));
            if (!MAT_COLOR.TryGetValue(mat, out var cols)) cols = MAT_COLOR[MAT.SOIL];
            p.Add(new Crumb { x = x, y = y, z = z, vx = vx, vy = vy, vz = vz, vol = vol, mat = mat, sz = sz, rx = U.Rand() * 6, ry = U.Rand() * 6, col = cols[(int)(U.Rand() * cols.Length) % cols.Length] });
        }

        void Land(Crumb o)
        {
            if (o.vol <= 0) return;
            var T = Game.I.terrain;
            // ins Wasser gekippt: feine Erde trübt das Wasser und treibt mit, der Rest sinkt zu Boden
            var sim = T.water;
            if (sim != null && (o.mat == MAT.SOIL || o.mat == MAT.RUBBLE))
            {
                int k = sim.Idx(o.x, o.z);
                if (k >= 0 && sim.d[k] > 0.08f)
                {
                    float f = o.mat == MAT.SOIL ? 0.35f : 0.12f;
                    sim.sed[k] += o.vol * f / (sim.c * sim.c);
                    T.Deposit(o.x, o.z, o.vol * (1 - f), o.mat, 0.45f);
                    return;
                }
            }
            T.Deposit(o.x, o.z, o.vol, o.mat, 0.32f);
        }

        public void Update(float dt)
        {
            var W = Game.I;
            var terrain = W.terrain;
            var catchers = W.catchers;
            int n = 0;
            for (int i = 0; i < p.Count; i++)
            {
                var o = p[i];
                o.vy -= 9.81f * dt;
                o.vx *= 0.995f; o.vz *= 0.995f;
                o.x += o.vx * dt; o.y += o.vy * dt; o.z += o.vz * dt;
                o.life += dt;
                o.rx += dt * 5; o.ry += dt * 3;
                bool gone = false;
                // Auffangbehälter (Kippermulde, ...)
                if (o.vy < 0)
                    for (int c = 0; c < catchers.Count; c++) if (catchers[c].TryCatch(o)) { gone = true; break; }
                if (!gone && terrain.water != null && o.vy < 0)
                {
                    // Eintauchen: Wasser bremst, kleiner Spritzer
                    var sim = terrain.water;
                    int k = sim.Idx(o.x, o.z);
                    if (k >= 0 && sim.d[k] > 0.08f && o.y < sim.b[k] + sim.d[k])
                    {
                        if (!o.inW)
                        {
                            o.inW = true;
                            if (U.Rand() < 0.25f) W.effects.Dust(o.x, sim.b[k] + sim.d[k] + 0.05f, o.z, 1, 0xdfe8ec, 0.35f + Mathf.Min(0.5f, -o.vy * 0.08f));
                        }
                        float dr = Mathf.Exp(-dt * 6);
                        o.vx *= dr; o.vz *= dr;
                        o.vy = Mathf.Max(o.vy, -1.2f);
                        o.vx += sim.vx[k] * dt * 4; o.vz += sim.vz[k] * dt * 4;
                    }
                }
                if (!gone)
                {
                    float g = terrain.Height(o.x, o.z);
                    if (o.y <= g || o.life > 6 || !terrain.Inside(o.x, o.z, 0.6f))
                    {
                        if (terrain.Inside(o.x, o.z, 0.6f)) Land(o);
                        gone = true;
                        if (o.vol > 0.01f && U.Rand() < 0.3f) W.effects.Dust(o.x, g + 0.1f, o.z, 1, o.mat == MAT.SOIL ? 0x93684f : 0xb0aeaa);
                    }
                }
                if (!gone) p[n++] = o;
            }
            p.RemoveRange(n, p.Count - n);
            set.Clear();
            for (int i = 0; i < n; i++)
            {
                var o = p[i];
                set.Add(Matrix4x4.TRS(new Vector3(o.x, o.y, o.z), Th.Euler(o.rx, o.ry, 0), new Vector3(o.sz, o.sz * 0.8f, o.sz)), FxCol.Lin(o.col));
            }
            set.Upload();
        }

        public void Draw() { if (set.count > 0) set.Draw(FxCol.All); }
        public void Clear() => p.Clear();
        public int Count => p.Count;
    }

    // Staub & Rauch als weiche, zur Kamera gedrehte Flecken (in three.js Punkt-Sprites)
    public class Puffs
    {
        struct P { public float x, y, z, vx, vy, vz, s, grow, life, t, a; public Color c; }
        readonly List<P> p = new List<P>();
        readonly int max;
        readonly Mesh mesh;
        readonly Material mat;
        readonly Vector3[] pos;
        readonly Color[] col;
        readonly Vector2[] uv;
        readonly int[] idx;

        public Puffs(int max = 900)
        {
            this.max = max;
            mesh = new Mesh { name = "Staub" };
            mesh.MarkDynamic();
            pos = new Vector3[max * 4]; col = new Color[max * 4]; uv = new Vector2[max * 4]; idx = new int[max * 6];
            for (int i = 0; i < max; i++)
            {
                uv[i * 4] = new Vector2(0, 0); uv[i * 4 + 1] = new Vector2(1, 0); uv[i * 4 + 2] = new Vector2(0, 1); uv[i * 4 + 3] = new Vector2(1, 1);
                int v = i * 4, o = i * 6;
                idx[o] = v; idx[o + 1] = v + 2; idx[o + 2] = v + 1; idx[o + 3] = v + 1; idx[o + 4] = v + 2; idx[o + 5] = v + 3;
            }
            mat = new Material(Resources.Load<Shader>("Shaders/Puff"));
            mat.SetTexture("_MainTex", Mats.SoftDot());
            mat.renderQueue = (int)RenderQueue.Transparent;
        }

        public void Emit(float x, float y, float z, float vx, float vy, float vz, float size, float grow, float life, int color, float alpha = 0.5f)
        {
            if (p.Count >= max) p.RemoveAt(0);
            // Farbe wie der Ausgabewert in three.js (ShaderMaterial ohne Umrechnung)
            p.Add(new P { x = x, y = y, z = z, vx = vx, vy = vy, vz = vz, s = size, grow = grow, life = life, c = FxCol.Lin(color), a = alpha });
        }

        public void Update(float dt)
        {
            int n = 0;
            for (int i = 0; i < p.Count; i++)
            {
                var o = p[i];
                o.t += dt;
                if (o.t >= o.life) continue;
                o.x += o.vx * dt; o.y += o.vy * dt; o.z += o.vz * dt;
                o.vx *= 0.97f; o.vz *= 0.97f; o.vy = o.vy * 0.97f + 0.05f * dt;
                // leichter Wind
                o.x += 0.35f * dt; o.z += 0.12f * dt;
                o.s += o.grow * dt;
                p[n++] = o;
            }
            p.RemoveRange(n, p.Count - n);
        }

        // Ecken zur Kamera ausrichten (Kantenlänge = Größe in m wie gl_PointSize · Abstand)
        public void Draw(Camera cam)
        {
            int n = p.Count;
            if (n == 0) return;
            var r = cam.transform.right * 0.5f;
            var u = cam.transform.up * 0.5f;
            for (int i = 0; i < n; i++)
            {
                var o = p[i];
                var c = Th.P(o.x, o.y, o.z);
                var rs = r * o.s; var us = u * o.s;
                int v = i * 4;
                pos[v] = c - rs - us; pos[v + 1] = c + rs - us; pos[v + 2] = c - rs + us; pos[v + 3] = c + rs + us;
                float f = o.t / o.life;
                var cc = o.c;
                cc.a = o.a * Mathf.Min(1, o.t * 6) * (1 - f) * (1 - f);
                col[v] = col[v + 1] = col[v + 2] = col[v + 3] = cc;
            }
            mesh.Clear(true);
            mesh.SetVertices(pos, 0, n * 4);
            mesh.SetColors(col, 0, n * 4);
            mesh.SetUVs(0, uv, 0, n * 4);
            mesh.SetIndices(idx, 0, n * 6, MeshTopology.Triangles, 0, false);
            mesh.bounds = FxCol.All;
            var rp = new RenderParams(mat) { worldBounds = FxCol.All, shadowCastingMode = ShadowCastingMode.Off, receiveShadows = false };
            Graphics.RenderMesh(rp, mesh, 0, Matrix4x4.identity);
        }
    }

    public class Effects
    {
        public readonly Puffs puffs = new Puffs();
        public void Dust(float x, float y, float z, int n = 3, int color = 0x9b8a70, float size = 0.9f)
        {
            for (int i = 0; i < n; i++)
                puffs.Emit(x + (U.Rand() - 0.5f) * 0.8f, y + U.Rand() * 0.3f, z + (U.Rand() - 0.5f) * 0.8f,
                    (U.Rand() - 0.5f) * 0.8f, 0.3f + U.Rand() * 0.6f, (U.Rand() - 0.5f) * 0.8f,
                    size * (0.6f + U.Rand() * 0.6f), 1.2f, 2 + U.Rand() * 1.8f, color, 0.45f);
        }
        public void Smoke(float x, float y, float z, float density = 0.3f, float dark = 0.3f)
        {
            int g = Mathf.FloorToInt(90 - dark * 60);
            g = Mathf.Clamp(g, 0, 255);
            int c = (g << 16) | (g << 8) | g;
            puffs.Emit(x, y, z, (U.Rand() - 0.5f) * 0.2f, 1.2f + U.Rand() * 0.5f, (U.Rand() - 0.5f) * 0.2f, 0.25f, 0.9f, 1.5f + density * 1.5f, c, 0.18f + density * 0.4f);
        }
        public void Update(float dt) => puffs.Update(dt);
        public void Draw(Camera cam) => puffs.Draw(cam);
    }

    // ---------------- Erdbrocken ----------------
    // Abgebrochene Brocken (Böschungsbruch, Löffel, Mulde): fallen, prallen ab, rollen den Hang hinunter
    // und zerfallen dann zu losem Boden – oder zerspringen beim harten Aufprall.
    public class Clod : Falling
    {
        public float r, wx, wy, wz, sx, sy, sz, rest, life, hold;
        public Quaternion q;
        public bool ground, slab;
        public int shape, col;
    }

    public class Clods
    {
        public static readonly Dictionary<int, int[]> CLOD_COLOR = new Dictionary<int, int[]>
        {
            [MAT.SOIL] = new[] { 0x834f3c, 0x76463a, 0x925a45, 0x663b2c, 0x9c6550 },
            [MAT.RUBBLE] = new[] { 0x8f8a84, 0xa09890, 0x9a5a44 },
            [MAT.GRAVEL] = new[] { 0xb4b7ba, 0x9a9da2, 0xcfd0d0 },
            [MAT.CONCRETE] = new[] { 0x9c9c98 },
            [MAT.ASPHALT] = new[] { 0x4a4845, 0x55524e, 0x3f3d3a },
            [MAT.MILLINGS] = new[] { 0x3a3836, 0x302e2c },
            [MAT.HOTMIX] = new[] { 0x1a1918 },
        };
        public static int PickCol(int mat)
        {
            if (!CLOD_COLOR.TryGetValue(mat, out var c)) c = CLOD_COLOR[MAT.SOIL];
            return c[(int)(U.Rand() * c.Length) % c.Length];
        }

        // unregelmäßiger Stein (wie rockGeometry in effects.js)
        public static Geo RockGeometry(int seed)
        {
            var g = Geo.Icosahedron(1, 1);
            var r = new Rng(seed);
            var seen = new Dictionary<(long, long, long), float>();
            for (int i = 0; i < g.p.Count; i++)
            {
                var pp = g.p[i];
                var key = ((long)System.Math.Round(pp.x * 1000.0), (long)System.Math.Round(pp.y * 1000.0), (long)System.Math.Round(pp.z * 1000.0));
                if (!seen.TryGetValue(key, out var f)) { f = 0.72f + (float)r.NextD() * 0.5f; seen[key] = f; }
                g.p[i] = new Vector3(pp.x * f, pp.y * f * 0.85f, pp.z * f);
            }
            return g.ComputeNormals();
        }
        static Mesh chunkMesh;
        public static Mesh ChunkMesh() => chunkMesh != null ? chunkMesh : (chunkMesh = RockGeometry(97).ToMesh("Brocken"));

        public readonly List<Clod> c = new List<Clod>();
        readonly int max;
        readonly InstSet[] sets = new InstSet[3];
        float crushT;
        public int crumbled;

        public Clods(int max = 120)
        {
            this.max = max;
            var mat = Mats.Instanced(Mats.Lambert(Color.white));
            // drei Formen für Abwechslung
            for (int m = 0; m < 3; m++) sets[m] = new InstSet(RockGeometry(7 + m * 31).ToMesh("Brocken"), mat, max, true);
        }

        public void Spawn(float x, float y, float z, float vx, float vy, float vz, float vol, int mat = MAT.SOIL)
        {
            var W = Game.I;
            if (vol < 0.006f) { W.soil.Spawn(x, y, z, vx, vy, vz, vol, mat); return; }
            if (c.Count >= max) { var o0 = c[0]; c.RemoveAt(0); Crumble(o0, false); }
            float r = Mathf.Pow(vol * 3 / (4 * Mathf.PI), 1f / 3) * 1.08f;
            c.Add(new Clod
            {
                x = x, y = y, z = z, vx = vx, vy = vy, vz = vz, vol = vol, mat = mat, r = r,
                q = Th.Euler(U.Rand() * 6, U.Rand() * 6, U.Rand() * 6),
                wx = (U.Rand() - 0.5f) * 4, wy = (U.Rand() - 0.5f) * 4, wz = (U.Rand() - 0.5f) * 4,
                sx = 0.85f + U.Rand() * 0.35f, sy = 0.75f + U.Rand() * 0.3f, sz = 0.85f + U.Rand() * 0.35f,
                shape = (int)(U.Rand() * 3) % 3, col = PickCol(mat), hold = 1.6f + U.Rand() * 2.5f,
            });
        }

        // abgebrochene Wandscholle: aufrechte Platte, die nach vorn in die Grube kippt und beim Aufschlag zerspringt
        public void Slab(float x, float y, float z, float vol, int mat, float dx, float dz, float w, float hgt, float t)
        {
            if (vol < 0.03f) { Spawn(x, y, z, dx * 0.5f, 0, dz * 0.5f, vol, mat); return; }
            if (c.Count >= max) { var o0 = c[0]; c.RemoveAt(0); Crumble(o0, false); }
            float r = Mathf.Pow(vol * 3 / (4 * Mathf.PI), 1f / 3) * 1.08f;
            w = Mathf.Max(0.4f, w); hgt = Mathf.Max(0.4f, hgt); t = Mathf.Max(0.25f, t);
            // Maße so strecken, dass das Netz (Radius ~1) etwa das Volumen zeigt
            float f = Mathf.Pow(8 * vol / (2.6f * w * hgt * t), 1f / 3);
            var dir = new Vector3(dx, 0, dz);
            if (dir.sqrMagnitude < 1e-6f) dir = Vector3.forward; else dir.Normalize();
            var axis = Vector3.Cross(Vector3.up, dir);
            float spin = 1.8f + U.Rand() * 1.2f;
            c.Add(new Clod
            {
                x = x, y = y, z = z, vx = dir.x * 0.5f, vy = 0, vz = dir.z * 0.5f, vol = vol, mat = mat, r = r,
                q = Quaternion.LookRotation(dir, Vector3.up),
                wx = axis.x * spin, wy = 0, wz = axis.z * spin,
                sx = w * 0.5f * f / r, sy = hgt * 0.5f * f / r, sz = t * 0.5f * f / r,
                shape = (int)(U.Rand() * 3) % 3, col = PickCol(mat), hold = 2 + U.Rand() * 2, slab = true,
            });
        }

        // Volumen auf mehrere Brocken verteilen (z. B. Böschungsbruch)
        public void Burst(float x, float y, float z, float vol, int mat, float dirX = 0, float dirZ = 0, float speed = 1)
        {
            var W = Game.I;
            // ein Viertel zerfällt sofort zu Krümeln
            float crumbs = vol * 0.25f;
            float rest = vol - crumbs;
            int n = Mathf.Clamp(Mathf.RoundToInt(rest / 0.07f), 1, 9);
            for (int i = 0; i < n; i++)
            {
                float v = i == n - 1 ? rest : rest * (0.4f + U.Rand() * 1.2f) / (n - i);
                rest -= v;
                float a = U.Rand() * Mathf.PI * 2;
                float sp = (0.4f + U.Rand()) * speed;
                Spawn(x + Mathf.Cos(a) * 0.3f, y + U.Rand() * 0.3f, z + Mathf.Sin(a) * 0.3f,
                    dirX * sp + Mathf.Cos(a) * 0.4f, 0.2f + U.Rand() * 0.6f, dirZ * sp + Mathf.Sin(a) * 0.4f, Mathf.Max(0, v), mat);
            }
            int k = Mathf.Min(14, Mathf.Max(3, Mathf.RoundToInt(crumbs / 0.02f)));
            for (int i = 0; i < k; i++)
                W.soil.Spawn(x + (U.Rand() - 0.5f) * 0.8f, y + U.Rand() * 0.4f, z + (U.Rand() - 0.5f) * 0.8f,
                    dirX * speed * 0.8f + (U.Rand() - 0.5f), U.Rand() * 0.5f, dirZ * speed * 0.8f + (U.Rand() - 0.5f), crumbs / k, mat);
        }

        // Brocken zerfällt: Volumen wird zu losem Boden (sichtbar als Krümel)
        public void Crumble(Clod o, bool visible = true)
        {
            var W = Game.I;
            crumbled++;
            var T = W.terrain;
            if (!visible || o.vol < 0.03f)
            {
                if (T.Inside(o.x, o.z, 0.6f)) T.Deposit(o.x, o.z, o.vol, o.mat, Mathf.Max(0.3f, o.r * 1.3f));
                return;
            }
            int n = Mathf.Min(8, 3 + Mathf.RoundToInt(o.vol / 0.04f));
            for (int i = 0; i < n; i++)
                W.soil.Spawn(o.x + (U.Rand() - 0.5f) * o.r * 1.4f, o.y + U.Rand() * o.r * 0.5f, o.z + (U.Rand() - 0.5f) * o.r * 1.4f,
                    o.vx * 0.3f + (U.Rand() - 0.5f) * 0.7f, U.Rand() * 0.4f, o.vz * 0.3f + (U.Rand() - 0.5f) * 0.7f, o.vol / n, o.mat);
            if (o.vol > 0.05f && U.Rand() < 0.5f) W.effects.Dust(o.x, o.y, o.z, 1, o.mat == MAT.SOIL ? 0x93684f : 0xb0aeaa, 0.8f);
        }

        // harter Aufprall: Brocken zerspringt in kleinere
        void Shatter(Clod o, float impact)
        {
            var W = Game.I;
            int parts = o.slab ? 3 + Mathf.Min(4, Mathf.RoundToInt(o.vol / 0.15f)) : 2 + (int)(U.Rand() * 3) % 3;
            float crumb = o.vol * 0.3f;
            float rest = o.vol - crumb;
            for (int i = 0; i < parts; i++)
            {
                float v = i == parts - 1 ? rest : rest * (0.5f + U.Rand()) / (parts - i);
                rest -= v;
                float a = U.Rand() * Mathf.PI * 2, sp = 0.3f + impact * 0.15f * U.Rand();
                Spawn(o.x, o.y + o.r * 0.3f, o.z, o.vx * 0.4f + Mathf.Cos(a) * sp, Mathf.Abs(o.vy) * 0.15f + 0.3f, o.vz * 0.4f + Mathf.Sin(a) * sp, v, o.mat);
            }
            for (int i = 0; i < 5; i++)
                W.soil.Spawn(o.x, o.y, o.z, (U.Rand() - 0.5f) * 2, U.Rand() * 1.2f, (U.Rand() - 0.5f) * 2, crumb / 5, o.mat);
            if (!o.slab || U.Rand() < 0.5f) W.effects.Dust(o.x, o.y, o.z, 1, o.mat == MAT.SOIL ? 0x93684f : 0xb0aeaa, 0.8f);
            Fx.Shot("soil", Mathf.Min(1, impact / 6), 0.1f);
        }

        // Löffel/Schaufel nimmt Brocken auf
        public float Scoop(Vector3 ctr, float r, float room, System.Action<Clod> onTake)
        {
            float got = 0;
            for (int i = 0; i < c.Count && got < room; i++)
            {
                var o = c[i];
                float dx = o.x - ctr.x, dy = o.y - ctr.y, dz = o.z - ctr.z;
                float rr = r + o.r;
                if (dx * dx + dy * dy + dz * dz > rr * rr) continue;
                if (o.vol > room * 1.5f) continue;
                got += o.vol;
                onTake?.Invoke(o);
                c.RemoveAt(i);
                i--;
            }
            return got;
        }

        public void Update(float dt)
        {
            var W = Game.I;
            var T = W.terrain;
            int n = 0;
            crushT -= dt;
            bool checkCrush = crushT <= 0;
            if (checkCrush) crushT = 0.2f;
            for (int i = 0; i < c.Count; i++)
            {
                var o = c[i];
                o.life += dt;
                o.vy -= 9.81f * dt;
                o.x += o.vx * dt; o.y += o.vy * dt; o.z += o.vz * dt;
                bool gone = !T.Inside(o.x, o.z, 0.8f);
                // Wasser: Auftrieb und Widerstand (Brocken sinkt langsam), Strömung trägt ihn mit, Erde löst sich auf
                var sim = T.water;
                if (!gone && sim != null)
                {
                    int k = sim.Idx(o.x, o.z);
                    float? lv = k >= 0 && sim.d[k] > 0.08f ? sim.b[k] + sim.d[k] : (float?)null;
                    if (lv != null && o.y < lv.Value)
                    {
                        if (!o.inW)
                        {
                            o.inW = true;
                            float imp = Mathf.Max(0, -o.vy);
                            W.effects.Dust(o.x, lv.Value + 0.05f, o.z, Mathf.Min(4, 1 + Mathf.RoundToInt(o.vol * 20)), 0xdfe8ec, 0.5f + Mathf.Min(1.2f, imp * 0.15f + o.r));
                            if (imp > 1) Fx.Shot("soil", Mathf.Min(0.6f, imp / 10 + o.vol * 2), 0.3f);
                            if (sim.d[k] > 0.15f) sim.Push(o.x, o.z, o.r + 0.3f, o.r + 0.3f, 0, o.vx, o.vz, 0.6f);
                        }
                        float sub = U.Clamp((lv.Value - (o.y - o.r)) / (2 * o.r), 0, 1);
                        // Dichte Erde ~1,8 t/m³: netto sinkt er mit ~45 % g, Widerstand begrenzt auf ~0,5 m/s
                        o.vy += 9.81f * dt * 0.55f * sub;
                        float dr = Mathf.Exp(-dt * 4 * sub);
                        o.vx = sim.vx[k] + (o.vx - sim.vx[k]) * dr;
                        o.vz = sim.vz[k] + (o.vz - sim.vz[k]) * dr;
                        o.vy *= dr;
                        o.wx *= dr; o.wy *= dr; o.wz *= dr;
                        // weiche Erde zerfällt im Wasser, die feinen Teile trüben es
                        if (o.mat == MAT.SOIL)
                        {
                            float dv = Mathf.Min(o.vol, dt * sub * (0.006f + 0.012f * U.Hypot(sim.vx[k], sim.vz[k])) * o.r);
                            o.vol -= dv;
                            sim.sed[k] += dv / (sim.c * sim.c);
                            o.r = Mathf.Pow(Mathf.Max(0, o.vol) * 3 / (4 * Mathf.PI), 1f / 3) * 1.08f;
                            if (o.vol < 0.004f) gone = true;
                        }
                    }
                    else o.inW = false;
                }
                // Auffangbehälter (Kippermulde)
                if (!gone && o.vy < 0)
                    for (int ci = 0; ci < W.catchers.Count; ci++) if (W.catchers[ci].TryCatch(o)) { gone = true; break; }
                if (!gone)
                {
                    float g = W.GroundHeight(o.x, o.z, o.y + o.r);
                    float bottom = o.y - o.r * o.sy * 0.75f;
                    o.ground = false;
                    if (bottom <= g)
                    {
                        o.ground = true;
                        var cn = T.Normal(o.x, o.z);
                        if (g > T.Height(o.x, o.z) + 0.05f) cn = Vector3.up; // auf Trümmern/Gebäuden
                        o.y += g - bottom;
                        float vn = o.vx * cn.x + o.vy * cn.y + o.vz * cn.z;
                        // Scholle: kippt erst, dann zerbricht sie beim Aufschlag in Brocken
                        if (o.slab && o.life > 0.3f && (-vn > 1.0f || o.life > 0.9f)) { Shatter(o, Mathf.Max(3, -vn)); gone = true; }
                        else if (vn < 0)
                        {
                            float imp = -vn;
                            if (imp > 5.5f && o.vol > 0.025f) { Shatter(o, imp); gone = true; }
                            else
                            {
                                float e = imp > 1.5f ? 0.25f : 0.05f;
                                o.vx -= (1 + e) * vn * cn.x; o.vy -= (1 + e) * vn * cn.y; o.vz -= (1 + e) * vn * cn.z;
                                if (imp > 2.2f && U.Rand() < 0.5f) Fx.Shot("soil", Mathf.Min(0.8f, imp / 8), 0.12f);
                                if (imp > 2.5f && U.Rand() < 0.4f) W.effects.Dust(o.x, g, o.z, 1, o.mat == MAT.SOIL ? 0x93684f : 0xb0aeaa, 0.6f);
                            }
                        }
                        if (!gone && !o.slab)
                        {
                            // Rollreibung: auf flachem Boden schnell zur Ruhe, an steilen Hängen rollen sie weiter
                            bool steep = cn.y < 0.83f;
                            float fr = steep ? 1.2f : 5.5f;
                            float sp = U.Hypot(o.vx, o.vz);
                            if (sp > 1e-4f)
                            {
                                float kk = Mathf.Max(0, 1 - fr * dt / sp);
                                o.vx *= kk; o.vz *= kk;
                            }
                            // Drehung passend zum Rollen
                            var w = Vector3.Cross(cn, new Vector3(o.vx, o.vy, o.vz)) / Mathf.Max(0.05f, o.r);
                            o.wx = w.x; o.wy = w.y; o.wz = w.z;
                            float speed = U.Hypot(o.vx, o.vy, o.vz);
                            if (speed < 0.3f) o.rest += dt; else o.rest = 0;
                            if (o.rest > o.hold || o.life > 20) { Crumble(o); gone = true; }
                        }
                    }
                }
                // Maschinen überfahren Brocken und zerdrücken sie
                if (!gone && checkCrush && o.ground)
                {
                    foreach (var v in W.vehicles)
                    {
                        var f = v.Footprint();
                        float cc = Mathf.Cos(v.yaw), s = Mathf.Sin(v.yaw);
                        float dx = o.x - f.x, dz = o.z - f.z;
                        float lx = dx * cc - dz * s, lz = dx * s + dz * cc;
                        if (Mathf.Abs(lx) < f.hw && Mathf.Abs(lz) < f.hl && o.y < v.pos.y + 1.2f) { Crumble(o, false); gone = true; break; }
                    }
                }
                if (gone) continue;
                // Drehung integrieren
                float wl = U.Hypot(o.wx, o.wy, o.wz);
                if (wl > 1e-4f) o.q = Th.AxisAngle(new Vector3(o.wx / wl, o.wy / wl, o.wz / wl), wl * dt) * o.q;
                c[n++] = o;
            }
            c.RemoveRange(n, c.Count - n);
            foreach (var s in sets) s.Clear();
            foreach (var o in c)
                sets[o.shape].Add(Matrix4x4.TRS(new Vector3(o.x, o.y, o.z), o.q, new Vector3(o.r * o.sx, o.r * o.sy, o.r * o.sz)), FxCol.Lin(o.col));
            foreach (var s in sets) s.Upload();
        }

        public void Draw() { foreach (var s in sets) if (s.count > 0) s.Draw(FxCol.All); }
        public void Clear() => c.Clear();
    }

    // Matsch: eine nasse Wand bricht nicht in Schollen, sondern zerfließt als Zunge in die Grube
    public class MudFlows
    {
        class F { public float x, z, dx, dz, vol, left, v, t; }
        readonly List<F> f = new List<F>();

        public void Start(float x, float z, float dx, float dz, float vol)
        {
            if (vol <= 0) return;
            f.Add(new F { x = x, z = z, dx = dx, dz = dz, vol = vol, left = vol, v = 1.6f + U.Rand() * 0.6f });
            Fx.Shot("soil", Mathf.Min(0.5f, 0.2f + vol * 0.3f), 0.25f);
        }

        public void Update(float dt)
        {
            if (f.Count == 0) return;
            var W = Game.I;
            var T = W.terrain;
            for (int i = f.Count - 1; i >= 0; i--)
            {
                var o = f[i];
                o.t += dt;
                // läuft rasch an und kommt nach 2–3 s zum Stehen; legt unterwegs ab, das meiste vorn an der Zunge
                float dep = Mathf.Min(o.left, o.vol * dt * (o.t < 0.4f ? 0.25f : 0.45f));
                if (o.v < 0.25f) dep = o.left;
                if (T.Inside(o.x, o.z, 1)) T.Deposit(o.x, o.z, dep, MAT.SOIL, 0.55f + Mathf.Min(0.4f, o.vol * 0.3f));
                o.left -= dep;
                // ein paar nasse Klumpen gleiten mit (nur fürs Auge)
                if (U.Rand() < dt * 25)
                {
                    float y = T.Height(o.x, o.z) + 0.08f;
                    W.soil.Spawn(o.x + (U.Rand() - 0.5f) * 0.5f, y, o.z + (U.Rand() - 0.5f) * 0.5f,
                        o.dx * o.v * 0.8f + (U.Rand() - 0.5f) * 0.3f, 0.2f, o.dz * o.v * 0.8f + (U.Rand() - 0.5f) * 0.3f, 0, MAT.SOIL, 0.06f + U.Rand() * 0.08f);
                }
                o.x += o.dx * o.v * dt; o.z += o.dz * o.v * dt;
                o.v -= dt * 0.7f;
                if (o.left <= 1e-5f) f.RemoveAt(i);
            }
        }

        public void Clear() => f.Clear();
    }
}
