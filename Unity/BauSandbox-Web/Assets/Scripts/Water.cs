// Wasseroberfläche der Natur-Karte (Port der Klasse Water in js/natur.js): Simulation aus WaterSim,
// Darstellung in Kacheln (32×32 Zellen), die nur gezeichnet werden, wo Wasser ist.
// Dazu die Fortsetzung der Flüsse bis zum Horizont und die Nässe-Textur für das Gelände.
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.Rendering;

namespace Bau
{
    [StructLayout(LayoutKind.Sequential)]
    struct WV { public float px, py, pz, vx, vz, d, s; }

    public class Water
    {
        static readonly int[] NB8 = { 1, 0, -1, 0, 0, 1, 0, -1, 1, 1, -1, -1, 1, -1, -1, 1 };
        static readonly double[] ALONG = { 0, 2, 5, 10, 20, 45, 90, 180, 350, 700, 1100 };
        static readonly VertexAttributeDescriptor[] LAYOUT =
        {
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 4),
        };

        public readonly WaterSim sim;
        readonly Terrain T;
        public Material mat;
        class Tile { public int i0, j0, w, h; public Mesh mesh; public GameObject go; public WV[] v; public bool vis; }
        readonly List<Tile> tiles = new List<Tile>();
        readonly int TS, tn;
        float syncT, t, wetT;
        int syncN;
        Texture2D wetTex;
        byte[] wetData;
        public Vector3 camPos; // Browser-Raum
        bool haveCam;

        public Water(Terrain terrain, Transform parent)
        {
            T = terrain;
            // Simulation: Startspiegel aus Fluss-, Teich- und Bachprofil
            sim = new WaterSim(T, (x, z) =>
            {
                var w = NaturGen.WaterAt(x, z, 8);
                return w.y < w.lv - 0.004 ? (float?)(float)w.lv : null;
            });
            T.water = sim;
            int n = sim.n;
            mat = new Material(Resources.Load<Shader>("Shaders/Water"));
            void SetC(string k, int hex) { var c = U.Col(hex); mat.SetVector(k, new Vector4(c.r, c.g, c.b, 1)); }
            SetC("_Deep", 0x1c3434); SetC("_Shallow", 0x5c8070); SetC("_SkyTop", 0x6d9bd6);
            SetC("_SkyHor", 0xc9d8e2); SetC("_Foam", 0xe6ede8); SetC("_Mud", 0x7a5a3a);
            var root = new GameObject("Wasser").transform;
            root.SetParent(parent, false);

            // Oberfläche in Kacheln: nur Kacheln mit Wasser werden berechnet, hochgeladen und gezeichnet
            TS = 32; tn = (n - 1 + TS - 1) / TS;
            var idxCache = new Dictionary<int, ushort[]>();
            for (int tj = 0; tj < tn; tj++)
            {
                for (int ti = 0; ti < tn; ti++)
                {
                    int i0 = ti * TS, j0 = tj * TS, w = Math.Min(TS, n - 1 - i0) + 1, h = Math.Min(TS, n - 1 - j0) + 1;
                    var tile = new Tile { i0 = i0, j0 = j0, w = w, h = h, v = new WV[w * h] };
                    for (int j = 0; j < h; j++)
                        for (int i = 0; i < w; i++)
                        {
                            int q = j * w + i;
                            tile.v[q].px = -sim.X(i0 + i);
                            tile.v[q].pz = sim.X(j0 + j);
                        }
                    int key = w * 1000 + h;
                    if (!idxCache.TryGetValue(key, out var idx)) idxCache[key] = idx = GridIndex(h, w);
                    var m = new Mesh { name = "Wasser" };
                    m.MarkDynamic();
                    m.SetVertexBufferParams(w * h, LAYOUT);
                    m.SetVertexBufferData(tile.v, 0, 0, tile.v.Length, 0, MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices);
                    m.SetIndexBufferParams(idx.Length, IndexFormat.UInt16);
                    m.SetIndexBufferData(idx, 0, 0, idx.Length, MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices);
                    m.subMeshCount = 1;
                    m.SetSubMesh(0, new SubMeshDescriptor(0, idx.Length), MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices);
                    float cx = sim.X(i0) + (w - 1) * sim.c / 2, cz = sim.X(j0) + (h - 1) * sim.c / 2, ext = (Math.Max(w, h) - 1) * sim.c / 2;
                    m.bounds = new Bounds(new Vector3(-cx, 0, cz), new Vector3(ext * 2, 80, ext * 2));
                    tile.mesh = m;
                    tile.go = Mats.Obj("Wasser", m, mat, root, false, false);
                    tile.go.SetActive(false);
                    tiles.Add(tile);
                }
            }

            // Fortsetzung außerhalb: gerade Strecken bis zum Horizont (fester Spiegel wie am Rand)
            var pos = new List<Vector3>(); var flow = new List<Vector4>(); var ind = new List<int>();
            foreach (var e in NaturGen.EXITS)
            {
                var rv = e.rv;
                int cols = 9; double halfW = rv.w + 0.2;
                double sx = -e.dz, sz = e.dx;
                int bse = pos.Count;
                foreach (var a in ALONG)
                {
                    for (int c = 0; c < cols; c++)
                    {
                        double d = -halfW + (2 * halfW * c) / (cols - 1);
                        pos.Add(new Vector3((float)-(e.x + e.dx * a + sx * d), (float)e.lv, (float)(e.z + e.dz * a + sz * d)));
                        double sp = rv.speed * (1 - 0.5 * U.Clamp(Math.Abs(d) / rv.w, 0, 1)) * e.flow;
                        flow.Add(new Vector4((float)(e.dx * sp), (float)(e.dz * sp), (float)(e.lv - Math.Min(-0.03, rv.Profile(Math.Abs(d), e.lv))), 0));
                    }
                }
                foreach (var k in GridIndex(ALONG.Length, cols)) ind.Add(bse + k);
            }
            var em = new Mesh { name = "Wasser außen" };
            em.SetVertices(pos);
            em.SetUVs(0, flow);
            em.SetTriangles(ind, 0);
            em.bounds = new Bounds(Vector3.zero, Vector3.one * 4000);
            Mats.Obj("Wasser außen", em, mat, root, false, false);
            syncT = 0; t = 0;
            SyncMesh(true);

            // Nässe des Bodens als Textur für das Gelände (dunkle, nasse Ufer)
            wetData = new byte[n * n];
            wetTex = new Texture2D(n, n, TextureFormat.R8, false, true) { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp, name = "Nässe" };
            T.material.SetTexture("_Wet", wetTex);
            T.material.SetVector("_WetMap", new Vector4(sim.half, 1 / sim.c, n, 1));
            wetT = 0;
            SyncWet();
        }

        static ushort[] GridIndex(int rows, int cols)
        {
            var idx = new ushort[(rows - 1) * (cols - 1) * 6];
            int p = 0;
            for (int r = 0; r < rows - 1; r++)
                for (int c = 0; c < cols - 1; c++)
                {
                    int a = r * cols + c, b = a + 1, d = a + cols, e = d + 1;
                    idx[p++] = (ushort)a; idx[p++] = (ushort)b; idx[p++] = (ushort)d;
                    idx[p++] = (ushort)b; idx[p++] = (ushort)e; idx[p++] = (ushort)d;
                }
            return idx;
        }

        void SyncWet()
        {
            var m = sim.moist;
            for (int k = 0; k < wetData.Length; k++) wetData[k] = (byte)Math.Min(255, m[k] * 255);
            wetTex.SetPixelData(wetData, 0);
            wetTex.Apply(false);
        }

        // Wasserspiegel an einer Stelle (null = trocken)
        public float? LevelAt(float x, float z) => sim.LevelAt(x, z);

        void SyncMesh(bool full)
        {
            int n = sim.n;
            var b = sim.b; var d = sim.d; var vx = sim.vx; var vz = sim.vz; var sed = sim.sed;
            syncN++;
            for (int ti = 0; ti < tiles.Count; ti++)
            {
                var tl = tiles[ti];
                // große Karte: ferne Kacheln seltener nachführen, ganz ferne (im Dunst) nicht zeichnen
                float dist = 0;
                if (haveCam) dist = U.Hypot(sim.X(tl.i0) + tl.w / 2f * sim.c - camPos.x, sim.X(tl.j0) + tl.h / 2f * sim.c - camPos.z);
                if (!full && dist > 175) { Show(tl, false); continue; }
                if (!full && dist > 45 && (ti + syncN) % 8 != 0 && tl.vis) continue;
                // Kachel ohne Wasser (samt Rand): ausblenden, nichts rechnen
                bool any = false;
                int ia = Math.Max(0, tl.i0 - 1), ib = Math.Min(n - 1, tl.i0 + tl.w), ja = Math.Max(0, tl.j0 - 1), jb = Math.Min(n - 1, tl.j0 + tl.h);
                for (int j = sim.AnyWet(ia, ja, ib, jb) ? ja : jb + 1; j <= jb && !any; j++)
                {
                    int row = j * n;
                    for (int i = ia; i <= ib; i++) if (d[row + i] > 0.004f) { any = true; break; }
                }
                Show(tl, any);
                if (!any) continue;
                var W = tl.v;
                for (int jj = 0, q = 0; jj < tl.h; jj++)
                {
                    int j = tl.j0 + jj;
                    for (int ii = 0; ii < tl.w; ii++, q++)
                    {
                        int i = tl.i0 + ii, k = j * n + i;
                        float dk = d[k];
                        bool wet = dk > 0.004f;
                        float y = b[k] + dk;
                        if (!wet)
                        {
                            // Trockener Randpunkt: Wasserfläche flach ins Ufer verlängern, das Gelände schneidet sie ab
                            float lv = -1e9f;
                            for (int e = 0; e < 8; e++)
                            {
                                int ni = i + NB8[e * 2], nj = j + NB8[e * 2 + 1];
                                if (ni < 0 || nj < 0 || ni >= n || nj >= n) continue;
                                int m = nj * n + ni;
                                if (d[m] > 0.004f && b[m] + d[m] > lv) lv = b[m] + d[m];
                            }
                            y = lv > -1e8f ? Math.Min(b[k] - 0.12f, lv - 0.03f) : b[k] - 0.12f;
                        }
                        W[q].py = y;
                        W[q].vx = vx[k];
                        W[q].vz = vz[k];
                        W[q].d = wet ? dk : 0;
                        W[q].s = sed[k];
                    }
                }
                tl.mesh.SetVertexBufferData(W, 0, 0, W.Length, 0, MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices);
            }
        }

        static void Show(Tile tl, bool on)
        {
            if (tl.vis == on) return;
            tl.vis = on;
            tl.go.SetActive(on);
        }

        // nach dem Laden eines Spielstands: Oberfläche und nasse Erde vollständig neu
        public void Refresh() { SyncMesh(true); SyncWet(); }

        public void Update(float dt, Vector3 cam3)
        {
            camPos = cam3; haveCam = true;
            t += dt;
            Shader.SetGlobalFloat("_BauTime", t);
            // Oberfläche mit höchstens 20 Hz nachführen (spart Rechenzeit und Uploads)
            syncT -= dt;
            if (sim.Update(dt) && syncT <= 0) { syncT = 0.05f; SyncMesh(false); }
            wetT -= dt;
            if (wetT <= 0) { wetT = 0.3f; SyncWet(); }
        }
    }
}
