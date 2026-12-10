// Verformbares Gelände (Port von js/terrain.js): Höhenfeld mit Bodenschichten, losem Material und Böschungswinkel.
// Rechnet in Browser-Koordinaten; nur die Netze werden beim Hochladen nach Unity gespiegelt.
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.Rendering;

namespace Bau
{
    public static class MAT
    {
        public const int NATURAL = 0, SOIL = 1, RUBBLE = 2, GRAVEL = 3, CONCRETE = 4, ASPHALT = 5, MILLINGS = 6, HOTMIX = 7;
        public static readonly string[] Name = { "", "Erde", "Bauschutt", "Schotter", "Beton", "Asphaltschollen", "Fräsgut", "Heißasphalt" };
        public static readonly float[] Density = { 1.6f, 1.6f, 1.45f, 1.75f, 2.3f, 1.6f, 1.5f, 2.0f };
        public static readonly int[] Hex = { 0x834f3c, 0x834f3c, 0x8d8780, 0xa4a7ab, 0x9a9a96, 0x56544f, 0x3b3936, 0x1c1b1a };
    }
    // Zusätzliche Oberflächen der Natur-Karte (Feld surf)
    public static class SURF { public const int SAND = 8, BED = 9, FOREST = 10, PATH = 11; }

    public struct GenResult
    {
        public double h; public int surf; public double fill; public int fillMat; public int zone;
        public double rock; public bool hasRock; public double pave; public int mark; public double crack;
    }

    public class CutResult { public float vol; public int mat = MAT.SOIL; public bool hard; }

    [StructLayout(LayoutKind.Sequential)]
    struct TV
    {
        public float px, py, pz;
        public ushort nx, ny, nz, nw;
        public ushort cr, cg, cb, ca;
        public ushort lx, ly, lz, lw;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct TR { public ushort r0, r1, r2, r3, p0, p1, p2, p3; }

    public class Terrain
    {
        // Schüttwinkel je Material (trocken, Grad) und wie stark Nässe ihn senkt
        static readonly float[,] REPOSE = { { 37, 0.42f }, { 37, 0.42f }, { 40, 0.15f }, { 33, 0.08f }, { 39, 0.1f }, { 38, 0.1f }, { 35, 0.12f }, { 31, 0 } };
        static readonly float[] TAN_REP = new float[8], WET_REP = new float[8];
        static Terrain()
        {
            for (int m = 0; m < 8; m++) { TAN_REP[m] = Mathf.Tan(REPOSE[m, 0] * Mathf.PI / 180f); WET_REP[m] = REPOSE[m, 1]; }
        }

        // Farben (linear)
        public static class C
        {
            public static readonly Color grass1 = U.Lin(0.33f, 0.45f, 0.19f), grass2 = U.Lin(0.42f, 0.50f, 0.22f), grassDry = U.Lin(0.52f, 0.52f, 0.30f);
            public static readonly Color mud = U.Lin(0.40f, 0.26f, 0.19f), topsoil = U.Lin(0.45f, 0.28f, 0.21f), clay = U.Lin(0.58f, 0.36f, 0.26f), sand = U.Lin(0.74f, 0.64f, 0.46f);
            public static readonly Color shore = U.Lin(0.70f, 0.62f, 0.47f), shoreWet = U.Lin(0.50f, 0.44f, 0.34f), bed = U.Lin(0.36f, 0.33f, 0.27f), pebble = U.Lin(0.62f, 0.62f, 0.63f);
            public static readonly Color forest = U.Lin(0.30f, 0.24f, 0.16f), path = U.Lin(0.51f, 0.37f, 0.27f), pathDark = U.Lin(0.39f, 0.28f, 0.21f), needles = U.Lin(0.42f, 0.30f, 0.18f);
            public static readonly Color moss = U.Lin(0.27f, 0.34f, 0.15f), deep = U.Lin(0.62f, 0.58f, 0.50f), soil = U.Lin(0.51f, 0.32f, 0.24f), rubble = U.Lin(0.58f, 0.55f, 0.52f);
            public static readonly Color gravel = U.Lin(0.54f, 0.55f, 0.58f), concrete = U.Lin(0.66f, 0.66f, 0.64f), asphOld = U.Lin(0.40f, 0.40f, 0.39f), asphWorn = U.Lin(0.33f, 0.33f, 0.33f);
            public static readonly Color asphCrack = U.Lin(0.17f, 0.17f, 0.17f), asphFresh = U.Lin(0.15f, 0.15f, 0.155f), milled = U.Lin(0.47f, 0.465f, 0.45f), milledGroove = U.Lin(0.43f, 0.425f, 0.415f);
            public static readonly Color @base = U.Lin(0.56f, 0.54f, 0.50f), white = U.Lin(0.93f, 0.93f, 0.9f), yellow = U.Lin(0.96f, 0.74f, 0.1f), chunks = U.Lin(0.36f, 0.355f, 0.345f);
            public static readonly Color millings = U.Lin(0.25f, 0.245f, 0.24f), hot = U.Lin(0.07f, 0.07f, 0.07f), rock = U.Lin(0.56f, 0.55f, 0.52f), rockDark = U.Lin(0.42f, 0.41f, 0.39f);
            public static readonly Color scree = U.Lin(0.50f, 0.47f, 0.42f), alpine = U.Lin(0.46f, 0.50f, 0.30f);
        }

        public readonly float size, cell, half, area;
        public readonly int N, V;
        public float[] h, h0, fill, wear, rockD, stress, crit, rough;
        public byte[] fillMat, surf, zone, dens;
        public float tanLoose, tanNatural, bulking, tanWet;
        public HashSet<int> cand = new HashSet<int>();
        float collapseT;
        // Böschungsbruch: Lage, Volumen, Fallrichtung, Nässe und Maße der abgebrochenen Scholle
        public struct Slump { public float x, y, z, vol, dx, dz, wet, width, height, thick; }
        public Action<Slump> onSlump;
        // Zugriss hinter einer überlasteten Wandkante (0..1), kündigt den Abbruch an
        public float[] tens;
        public Action<float, float, float, float, float> onCrumble;       // (x, y, z, dirX, dirZ)
        List<int[]> dirty = new List<int[]>();
        List<int[]> relaxBoxes = new List<int[]>();
        public float[] disposed = new float[8];
        public float moved;
        // Asphalt (nur Autobahn)
        public float[] pave, pave0, crack, comp;
        public byte[] milled, fresh, mark;
        public float pavedArea;
        public RoadFx roadFx;
        public WaterSim water; // Natur: nasse Erde zerfließt flacher
        public int[] zoneBox;
        public int version;
        readonly List<int[]> chgLog = new List<int[]>();

        public Terrain(float size = 64, float cell = 0.25f)
        {
            this.size = size; this.cell = cell;
            N = Mathf.RoundToInt(size / cell);
            V = N + 1;
            half = size / 2;
            area = cell * cell;
            int n = V * V;
            h = new float[n]; h0 = new float[n]; fill = new float[n]; fillMat = new byte[n]; surf = new byte[n];
            wear = new float[n]; zone = new byte[n]; dens = new byte[n]; rockD = new float[n];
            tanLoose = Mathf.Tan(34 * Mathf.PI / 180);
            tanNatural = Mathf.Tan(78 * Mathf.PI / 180);
            bulking = 1.25f;
            tanWet = Mathf.Tan(26 * Mathf.PI / 180);
            stress = new float[n];
            tens = new float[n];
            crit = new float[n];
            for (int k = 0; k < n; k++) crit[k] = Mathf.Tan((58 + U.Rand() * 22) * Mathf.PI / 180);
            rough = new float[n];
            for (int k = 0; k < n; k++)
            {
                float x = (k % V) * cell, z = (k / V) * cell;
                rough[k] = 1 + 0.14f * Noise.N2f(x * 1.4f + 3.1f, z * 1.4f - 7.7f) + 0.1f * (U.Rand() * 2 - 1);
            }
        }

        public void EnablePavement(RoadFx fx)
        {
            int n = V * V;
            roadFx = fx;
            pave = new float[n]; pave0 = new float[n]; crack = new float[n]; milled = new byte[n];
            fresh = new byte[n]; mark = new byte[n]; comp = new float[n];
        }

        public int Idx(int i, int j) => j * V + i;
        public float Gx(float x) => (x + half) / cell;
        public float Wx(int i) => i * cell - half;

        public void Generate(Func<double, double, GenResult> fn)
        {
            for (int j = 0; j < V; j++)
            {
                for (int i = 0; i < V; i++)
                {
                    int k = j * V + i;
                    var r = fn(Wx(i), Wx(j));
                    h[k] = h0[k] = (float)r.h;
                    surf[k] = (byte)r.surf;
                    fill[k] = (float)r.fill;
                    fillMat[k] = (byte)r.fillMat;
                    zone[k] = (byte)r.zone;
                    rockD[k] = r.hasRock ? (float)r.rock : (float)(4.2 + 0.9 * Noise.N2(Wx(i) * 0.07 + 5.3, Wx(j) * 0.07 - 2.1));
                    if (pave != null)
                    {
                        pave[k] = pave0[k] = (float)r.pave;
                        mark[k] = (byte)r.mark;
                        crack[k] = (float)r.crack;
                    }
                    if (r.fill > 0) h0[k] = (float)(r.h - r.fill);
                }
            }
            BuildMesh();
        }

        // ---------- Darstellung: Kacheln je 64×64 Zellen ----------
        public class Chunk
        {
            public int i0, j0, w, h, r0 = int.MaxValue, r1 = -1, level;
            public Mesh mesh;
            internal TV[] v;
            internal TR[] road;
            public ushort[][] lod;
            public float cx, cz, ext;
            public GameObject go;
        }
        public List<Chunk> chunks;
        public int CH, nc;
        public Material material;
        public GameObject root;

        static ushort Hf(float f) => Mathf.FloatToHalf(f);

        void BuildMesh()
        {
            CH = Math.Min(64, N);
            nc = (N + CH - 1) / CH;
            var sh = Resources.Load<Shader>("Shaders/Terrain");
            material = new Material(sh);
            material.SetTexture("_MainTex", Resources.Load<Texture2D>("Textures/terrainNoise"));
            material.SetTexture("_Clod", Resources.Load<Texture2D>("Textures/clod"));
            material.SetTexture("_Pebble", Resources.Load<Texture2D>("Textures/pebble"));
            material.SetTexture("_Grass", Resources.Load<Texture2D>("Textures/grass"));
            material.SetTexture("_Rock", Resources.Load<Texture2D>("Textures/rock"));
            material.SetVector("_Wall", (Vector4)C.topsoil);
            material.SetFloat("_Half", half);
            material.SetVector("_WetMap", new Vector4(0, 1, 1, 0));
            if (roadFx != null) roadFx.Apply(material);
            root = new GameObject("Gelände");
            chunks = new List<Chunk>();
            var layout = new List<VertexAttributeDescriptor>
            {
                new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3, 0),
                new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.Float16, 4, 0),
                new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.Float16, 4, 0),
                new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float16, 4, 0),
            };
            if (roadFx != null)
            {
                layout.Add(new VertexAttributeDescriptor(VertexAttribute.TexCoord1, VertexAttributeFormat.Float16, 4, 1));
                layout.Add(new VertexAttributeDescriptor(VertexAttribute.TexCoord2, VertexAttributeFormat.Float16, 4, 1));
            }
            var layoutArr = layout.ToArray();
            for (int cj = 0; cj < nc; cj++)
            {
                for (int ci = 0; ci < nc; ci++)
                {
                    int i0 = ci * CH, j0 = cj * CH, w = Math.Min(CH, N - i0) + 1, hgt = Math.Min(CH, N - j0) + 1;
                    int m = w * hgt;
                    var ch = new Chunk { i0 = i0, j0 = j0, w = w, h = hgt };
                    ch.v = new TV[m];
                    for (int j = 0; j < hgt; j++)
                        for (int i = 0; i < w; i++)
                        {
                            int q = j * w + i;
                            ch.v[q].px = -((i0 + i) * cell - half);
                            ch.v[q].pz = (j0 + j) * cell - half;
                        }
                    if (roadFx != null) ch.road = new TR[m];
                    // Dreiecke (gespiegelt: b und c getauscht gegenüber der Browser-Fassung)
                    var index = new ushort[(w - 1) * (hgt - 1) * 6];
                    int p = 0;
                    for (int j = 0; j < hgt - 1; j++)
                    {
                        for (int i = 0; i < w - 1; i++)
                        {
                            int a = j * w + i, b = a + 1, c = a + w, d = c + 1;
                            if (((i0 + i + j0 + j) & 1) != 0)
                            {
                                index[p++] = (ushort)a; index[p++] = (ushort)b; index[p++] = (ushort)c;
                                index[p++] = (ushort)b; index[p++] = (ushort)d; index[p++] = (ushort)c;
                            }
                            else
                            {
                                index[p++] = (ushort)a; index[p++] = (ushort)d; index[p++] = (ushort)c;
                                index[p++] = (ushort)a; index[p++] = (ushort)b; index[p++] = (ushort)d;
                            }
                        }
                    }
                    ch.lod = new[] { index, LodIndex(ch, 2), LodIndex(ch, 4) };
                    var mesh = new Mesh { name = $"Gelände {ci},{cj}" };
                    mesh.MarkDynamic();
                    mesh.SetVertexBufferParams(m, layoutArr);
                    mesh.SetIndexBufferParams(index.Length, IndexFormat.UInt16);
                    mesh.SetIndexBufferData(index, 0, 0, index.Length, MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices);
                    mesh.subMeshCount = 1;
                    mesh.SetSubMesh(0, new SubMeshDescriptor(0, index.Length), MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices);
                    ch.mesh = mesh;
                    ch.cx = (i0 + (w - 1) / 2f) * cell - half;
                    ch.cz = (j0 + (hgt - 1) / 2f) * cell - half;
                    ch.ext = (Math.Max(w, hgt) - 1) * cell / 2;
                    var go = new GameObject(mesh.name);
                    go.transform.SetParent(root.transform, false);
                    go.AddComponent<MeshFilter>().sharedMesh = mesh;
                    var mr = go.AddComponent<MeshRenderer>();
                    mr.sharedMaterial = material;
                    mr.shadowCastingMode = ShadowCastingMode.On; // Berge werfen Schatten
                    mr.receiveShadows = true;
                    ch.go = go;
                    chunks.Add(ch);
                }
            }
            UpdateRegion(0, 0, N, N);
            // Hülle aus den tatsächlichen Höhen (Gruben und Haufen ändern sie: großzügiger Rand)
            foreach (var ch in chunks)
            {
                float mn = 1e9f, mx = -1e9f;
                for (int j = 0; j < ch.h; j++)
                    for (int i = 0; i < ch.w; i++)
                    {
                        float hh = h[(ch.j0 + j) * V + ch.i0 + i];
                        if (hh < mn) mn = hh;
                        if (hh > mx) mx = hh;
                    }
                mn -= 12; mx += 14;
                ch.mesh.bounds = new Bounds(new Vector3(-ch.cx, (mn + mx) / 2, ch.cz), new Vector3(ch.ext * 2 + 0.5f, mx - mn, ch.ext * 2 + 0.5f));
            }
        }

        ushort[] LodIndex(Chunk ch, int s)
        {
            int w = ch.w, hh = ch.h, cw = w - 1, chh = hh - 1;
            if (cw % s != 0 || chh % s != 0) return null;
            var outL = new List<ushort>();
            int Vx(int i, int j) => j * w + i;
            float PX(int a) => (ch.i0 + a % w) * cell; // Browser-x (ohne Verschiebung, nur Differenzen zählen)
            float PZ(int a) => (ch.j0 + a / w) * cell;
            void Tri(int a, int b, int c)
            {
                float ax = PX(a), az = PZ(a);
                float cr = (PZ(b) - az) * (PX(c) - ax) - (PX(b) - ax) * (PZ(c) - az);
                // Browser: cr > 0 → (a, b, c); hier gespiegelt
                if (cr > 0) { outL.Add((ushort)a); outL.Add((ushort)c); outL.Add((ushort)b); }
                else { outL.Add((ushort)a); outL.Add((ushort)b); outL.Add((ushort)c); }
            }
            var per = new List<int>();
            for (int j = 0; j < chh; j += s)
            {
                for (int i = 0; i < cw; i += s)
                {
                    bool top = j == 0, right = i + s == cw, bot = j + s == chh, left = i == 0;
                    if (!top && !right && !bot && !left)
                    {
                        Tri(Vx(i, j), Vx(i, j + s), Vx(i + s, j));
                        Tri(Vx(i + s, j), Vx(i, j + s), Vx(i + s, j + s));
                        continue;
                    }
                    per.Clear();
                    if (top) for (int q = 0; q < s; q++) per.Add(Vx(i + q, j)); else per.Add(Vx(i, j));
                    if (right) for (int q = 0; q < s; q++) per.Add(Vx(i + s, j + q)); else per.Add(Vx(i + s, j));
                    if (bot) for (int q = 0; q < s; q++) per.Add(Vx(i + s - q, j + s)); else per.Add(Vx(i + s, j + s));
                    if (left) for (int q = 0; q < s; q++) per.Add(Vx(i, j + s - q)); else per.Add(Vx(i, j + s));
                    int mid = Vx(i + s / 2, j + s / 2);
                    for (int q = 0; q < per.Count; q++) Tri(mid, per[q], per[(q + 1) % per.Count]);
                }
            }
            return outL.ToArray();
        }

        // dargestellte Bodenfarbe an einem Gitterpunkt (für Grasbüschel)
        public Color VertexColor(int i, int j)
        {
            var ch = chunks[Math.Min(nc - 1, j / CH) * nc + Math.Min(nc - 1, i / CH)];
            var v = ch.v[(j - ch.j0) * ch.w + (i - ch.i0)];
            return new Color(Mathf.HalfToFloat(v.cr), Mathf.HalfToFloat(v.cg), Mathf.HalfToFloat(v.cb));
        }

        // Detailstufe je Kachel nach Abstand zur Kamera (Browser-Koordinaten)
        public void UpdateLod(Vector3 cam)
        {
            if (chunks == null || chunks.Count < 20) return;
            foreach (var ch in chunks)
            {
                float d = Mathf.Max(0, U.Hypot(cam.x - ch.cx, cam.z - ch.cz) - ch.ext * 1.2f) + Mathf.Max(0, cam.y - 10) * 0.5f;
                int lv = d < 22 ? 0 : d < 52 ? 1 : 2;
                if (lv != ch.level && ch.lod[lv] != null)
                {
                    ch.level = lv;
                    var idx = ch.lod[lv];
                    var b = ch.mesh.bounds;
                    ch.mesh.SetIndexBufferParams(idx.Length, IndexFormat.UInt16);
                    ch.mesh.SetIndexBufferData(idx, 0, 0, idx.Length, MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices);
                    ch.mesh.SetSubMesh(0, new SubMeshDescriptor(0, idx.Length), MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices);
                    ch.mesh.bounds = b;
                }
            }
        }

        // ---------- Abfragen ----------
        public float HeightGrid(int i, int j)
        {
            i = Math.Clamp(i, 0, N); j = Math.Clamp(j, 0, N);
            return h[j * V + i];
        }
        public float Height(float x, float z)
        {
            float fx = U.Clamp(Gx(x), 0, N - 0.0001f);
            float fz = U.Clamp(Gx(z), 0, N - 0.0001f);
            int i = (int)fx, j = (int)fz;
            float u = fx - i, v = fz - j;
            int k = j * V + i;
            return U.Lerp(U.Lerp(h[k], h[k + 1], u), U.Lerp(h[k + V], h[k + V + 1], u), v);
        }
        public Vector3 Normal(float x, float z)
        {
            float e = cell;
            float hx = Height(x - e, z) - Height(x + e, z);
            float hz = Height(x, z - e) - Height(x, z + e);
            return new Vector3(hx, 2 * e, hz).normalized;
        }
        public float PaveAt(float x, float z)
        {
            if (pave == null) return 0;
            int i = Math.Clamp(Mathf.RoundToInt(Gx(x)), 0, N), j = Math.Clamp(Mathf.RoundToInt(Gx(z)), 0, N);
            return pave[j * V + i];
        }
        public bool Inside(float x, float z, float m = 0) => Mathf.Abs(x) < half - m && Mathf.Abs(z) < half - m;
        public int KAt(float x, float z)
        {
            int i = Math.Clamp(Mathf.RoundToInt(Gx(x)), 0, N), j = Math.Clamp(Mathf.RoundToInt(Gx(z)), 0, N);
            return j * V + i;
        }

        public struct RectStats { public float mean, min, max; public int count; }
        public RectStats StatsRect(float cx, float cz, float hw, float hd, float yaw = 0)
        {
            float c = Mathf.Cos(yaw), s = Mathf.Sin(yaw);
            float r = Mathf.Sqrt(hw * hw + hd * hd);
            int i0 = Math.Max(1, Mathf.FloorToInt(Gx(cx - r))), i1 = Math.Min(N - 1, Mathf.CeilToInt(Gx(cx + r)));
            int j0 = Math.Max(1, Mathf.FloorToInt(Gx(cz - r))), j1 = Math.Min(N - 1, Mathf.CeilToInt(Gx(cz + r)));
            float sum = 0, mn = float.PositiveInfinity, mx = float.NegativeInfinity; int cnt = 0;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float dx = Wx(i) - cx, dz = Wx(j) - cz;
                    float lx = dx * c - dz * s, lz = dx * s + dz * c;
                    if (Mathf.Abs(lx) > hw || Mathf.Abs(lz) > hd) continue;
                    float hh = h[j * V + i];
                    sum += hh; cnt++;
                    if (hh < mn) mn = hh;
                    if (hh > mx) mx = hh;
                }
            return new RectStats { mean = cnt > 0 ? sum / cnt : 0, min = mn, max = mx, count = cnt };
        }

        // ---------- Verformung ----------
        void Range(float cx, float cz, float r, out int i0, out int i1, out int j0, out int j1)
        {
            const int m = 2;
            i0 = Math.Max(m, Mathf.FloorToInt(Gx(cx - r)));
            i1 = Math.Min(N - m, Mathf.CeilToInt(Gx(cx + r)));
            j0 = Math.Max(m, Mathf.FloorToInt(Gx(cz - r)));
            j1 = Math.Min(N - m, Mathf.CeilToInt(Gx(cz + r)));
        }

        readonly List<int> _cutK = new List<int>();
        readonly List<float> _cutD = new List<float>();
        readonly float[] _mv = new float[8];

        // Schneidet Boden entlang einer Strecke (Schneidkante) bis auf Höhe y ab.
        public CutResult CutSegment(float ax, float az, float bx, float bz, float y, float halfThick, float maxVol, float frac = 1)
        {
            var o = new CutResult();
            if (maxVol <= 0) return o;
            float r = Mathf.Max(Mathf.Abs(bx - ax), Mathf.Abs(bz - az)) * 0.5f + halfThick + cell;
            float cx = (ax + bx) / 2, cz = (az + bz) / 2;
            Range(cx, cz, r, out int i0, out int i1, out int j0, out int j1);
            float dx = bx - ax, dz = bz - az;
            float l2 = dx * dx + dz * dz; if (l2 == 0) l2 = 1e-6f;
            _cutK.Clear(); _cutD.Clear();
            float avail = 0;
            for (int j = j0; j <= j1; j++)
            {
                for (int i = i0; i <= i1; i++)
                {
                    float px = Wx(i), pz = Wx(j);
                    float t = U.Clamp(((px - ax) * dx + (pz - az) * dz) / l2, 0, 1);
                    float qx = ax + dx * t - px, qz = az + dz * t - pz;
                    if (qx * qx + qz * qz > halfThick * halfThick) continue;
                    int k = j * V + i;
                    float d = h[k] - y - U.Rand() * 0.04f;
                    if (pave != null && pave[k] > 0.005f && d > fill[k] + 0.001f)
                    {
                        o.hard = true;
                        d = fill[k];
                    }
                    if (d > 0.001f)
                    {
                        _cutK.Add(k); _cutD.Add(d);
                        float fl = Mathf.Min(fill[k], d);
                        avail += fl + (d - fl) * bulking;
                    }
                }
            }
            if (_cutK.Count == 0) return o;
            float f = Mathf.Min(1, maxVol / (avail * area)) * frac;
            Array.Clear(_mv, 0, 8);
            for (int q = 0; q < _cutK.Count; q++) Remove(_cutK[q], _cutD[q] * f, _mv);
            int best = 1; float bv = -1;
            for (int m = 1; m < 8; m++) if (_mv[m] > bv) { bv = _mv[m]; best = m; }
            o.vol = avail * f * area;
            o.mat = best;
            moved += o.vol;
            MarkDirty(i0, j0, i1, j1);
            MarkRelax(i0, j0, i1, j1);
            MarkCollapse(i0 - 2, j0 - 2, i1 + 2, j1 + 2);
            return o;
        }

        void Remove(int k, float d, float[] mv)
        {
            float fl = fill[k];
            float fromFill = Mathf.Min(fl, d);
            if (fromFill > 0)
            {
                mv[fillMat[k] != 0 ? fillMat[k] : 1] += fromFill;
                fill[k] = fl - fromFill;
            }
            float nat = d - fromFill;
            float bas = pave != null ? pave0[k] : 0;
            if (nat > 0)
            {
                // was unter der Felsoberkante liegt, bricht als Schotter (Bruchstein)
                float bottom = h0[k] - (h[k] - fl - nat), rockPart = U.Clamp(bottom - rockD[k], 0, nat);
                if (rockPart > 0) mv[MAT.GRAVEL] += rockPart * 1.45f;
                if (nat > rockPart) mv[surf[k] == MAT.GRAVEL && h0[k] - (h[k] - fl) < 0.3f + bas ? MAT.GRAVEL : MAT.SOIL] += (nat - rockPart) * bulking;
            }
            h[k] -= d;
            wear[k] = 1;
            if (fill[k] < 0.001f) { fillMat[k] = 0; dens[k] = 0; }
        }

        // Ausgehobenes Volumen (gewachsener Boden unter der Ursprungshöhe) in einem Rechteck
        public float ExcavatedRect(float cx, float cz, float hw, float hd, float yaw = 0, float maxDepth = 99)
        {
            float c = Mathf.Cos(yaw), s = Mathf.Sin(yaw);
            float r = Mathf.Sqrt(hw * hw + hd * hd);
            int i0 = Math.Max(1, Mathf.FloorToInt(Gx(cx - r))), i1 = Math.Min(N - 1, Mathf.CeilToInt(Gx(cx + r)));
            int j0 = Math.Max(1, Mathf.FloorToInt(Gx(cz - r))), j1 = Math.Min(N - 1, Mathf.CeilToInt(Gx(cz + r)));
            float v = 0;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float dx = Wx(i) - cx, dz = Wx(j) - cz;
                    float lx = dx * c - dz * s, lz = dx * s + dz * c;
                    if (Mathf.Abs(lx) > hw || Mathf.Abs(lz) > hd) continue;
                    int k = j * V + i;
                    v += U.Clamp(h0[k] - h[k], 0, maxDepth);
                }
            return v * area;
        }

        // Verdichtung: schwere Maschinen drücken loses Material zusammen (Spurrillen)
        public void Compact(float x, float z, float r, float pressure, float dt, float vib = 0)
        {
            Range(x, z, r, out int i0, out int i1, out int j0, out int j1);
            bool any = false;
            for (int j = j0; j <= j1; j++)
            {
                for (int i = i0; i <= i1; i++)
                {
                    float dx = Wx(i) - x, dz = Wx(j) - z;
                    if (dx * dx + dz * dz > r * r) continue;
                    int k = j * V + i;
                    if (wear[k] < 1) { wear[k] = Mathf.Min(1, wear[k] + pressure * dt * 0.06f); any = true; }
                    float fl = fill[k];
                    if (pave != null && fillMat[k] == MAT.HOTMIX && fl > 0.004f)
                    {
                        comp[k] = Mathf.Min(1, comp[k] + (vib > 0 ? vib * dt * 1.3f : pressure * dt * 0.02f));
                        if (comp[k] >= 0.999f)
                        {
                            float thick = fl / 1.2f;
                            h[k] -= fl - thick;
                            pave[k] += thick;
                            fresh[k] = 1; milled[k] = 0; crack[k] = 0; mark[k] = 0;
                            fill[k] = 0; fillMat[k] = 0; comp[k] = 0;
                            pavedArea += area;
                            any = true;
                        }
                        continue;
                    }
                    float d0 = dens[k] / 255f;
                    if (d0 >= 0.996f) continue;
                    float dd = Mathf.Min(1 - d0, (pressure * 0.05f + vib * 1.4f) * dt);
                    if (dd < 0.002f) continue;
                    dens[k] = (byte)Math.Min(255, Mathf.RoundToInt((d0 + dd) * 255));
                    if (fl < 0.02f) continue;
                    float cmp = fl * 0.13f * dd;
                    fill[k] -= cmp; h[k] -= cmp; any = true;
                }
            }
            if (any) { MarkDirty(i0, j0, i1, j1); MarkRelax(i0, j0, i1, j1); }
        }

        // Nässe 0..1 (Natur: aus der Wassersimulation)
        public float WetAt(int k)
        {
            var W = water;
            if (W == null || W.moist == null) return 0;
            int st = W.stride, i = k % V, j = k / V;
            return W.moist[Mathf.RoundToInt((float)j / st) * W.n + Mathf.RoundToInt((float)i / st)];
        }

        // Wie weich ist der Boden? 0 = trägt, ~1 = lose Erde, ~2 = Matsch
        public float SoftAt(int k)
        {
            float fl = fill[k];
            float s, wetF = 1;
            if (fl > 0.03f)
            {
                int m = fillMat[k];
                if (m == MAT.HOTMIX) return 0;
                if (m == MAT.SOIL) s = 0.9f;
                else if (m == MAT.GRAVEL) { s = 0.16f; wetF = 0.12f; }
                else if (m == MAT.MILLINGS) { s = 0.25f; wetF = 0.3f; }
                else { s = 0.35f; wetF = 0.5f; }
            }
            else
            {
                if (pave != null && pave[k] > 0.005f) return 0;
                int sf = surf[k];
                if (sf == MAT.GRAVEL || sf == MAT.CONCRETE) { s = 0; wetF = 0.1f; }
                else if (sf == SURF.PATH) { s = 0.02f; wetF = 0.2f; }
                else if (sf == SURF.SAND) s = 0.3f;
                else if (sf == SURF.BED) { s = 0.15f; wetF = 0.45f; }
                else s = h0[k] - (h[k] - fl) > 0.04f ? 0.3f : 0.03f;
            }
            return (s + WetAt(k) * 1.4f * wetF) * (1 - 0.7f * (dens[k] / 255f));
        }

        // Wie schwer lässt sich hier graben? (Löffelspitze auf Höhe y)
        public float HardAt(float x, float z, float y)
        {
            int k = KAt(x, z);
            float fl = fill[k];
            if (h[k] - y <= fl + 0.03f && fl > 0.03f) return 0.35f * (1 + 0.6f * (dens[k] / 255f));
            float depth = h0[k] - y;
            int s = surf[k];
            float hd;
            if (depth > rockD[k]) hd = 4;
            else if (s == SURF.SAND || s == SURF.BED) hd = 0.5f;
            else if ((s == MAT.GRAVEL || s == MAT.CONCRETE) && depth < 0.4f) hd = 1.3f;
            else if (depth < 0.35f) hd = 0.6f;
            else hd = 1.0f + 0.3f * U.Clamp((depth - 0.35f) / 1.5f, 0, 1);
            if (hd < 4) hd *= 1 - 0.3f * Mathf.Min(1, WetAt(k)) + 0.3f * (dens[k] / 255f);
            return hd;
        }

        // Haftreibung Reifen/Boden (µ)
        public float GripAt(float x, float z)
        {
            int k = KAt(x, z);
            float fl = fill[k];
            float mu, wetF = 1;
            if (fl > 0.03f)
            {
                int m = fillMat[k];
                if (m == MAT.SOIL) mu = 0.5f;
                else if (m == MAT.GRAVEL) { mu = 0.6f; wetF = 0.25f; }
                else if (m == MAT.HOTMIX) { mu = 0.7f; wetF = 0.2f; }
                else if (m == MAT.MILLINGS) { mu = 0.66f; wetF = 0.3f; }
                else { mu = 0.55f; wetF = 0.5f; }
            }
            else if (pave != null && pave[k] > 0.005f) { mu = 0.85f; wetF = 0.3f; }
            else
            {
                int sf = surf[k];
                if (sf == MAT.CONCRETE) { mu = 0.8f; wetF = 0.3f; }
                else if (sf == MAT.GRAVEL) { mu = 0.68f; wetF = 0.25f; }
                else if (sf == SURF.PATH) { mu = 0.64f; wetF = 0.6f; }
                else if (sf == SURF.SAND) mu = 0.42f;
                else if (sf == SURF.BED) { mu = 0.4f; wetF = 0.8f; }
                else mu = h0[k] - (h[k] - fl) > 0.04f ? 0.48f : 0.58f;
            }
            mu += (0.7f - mu) * 0.35f * (dens[k] / 255f) * (mu < 0.7f ? 1 : 0);
            return U.Clamp(mu * (1 - 0.62f * Mathf.Min(1, WetAt(k) * 1.3f) * wetF), 0.14f, 0.9f);
        }

        readonly List<int> _sinkIn = new List<int>(), _sinkSide = new List<int>();
        // Reifen oder Kettenabschnitt drückt eine Spurrille in weichen Boden; Rückgabe: mittlere Rillentiefe
        public float Sink(float x, float z, float r, float load, float dt, float fx, float fz, bool moving)
        {
            float R = r + 0.4f;
            Range(x, z, R, out int i0, out int i1, out int j0, out int j1);
            var inner = _sinkIn; var side = _sinkSide;
            inner.Clear(); side.Clear();
            float rim = 0;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float dx = Wx(i) - x, dz = Wx(j) - z;
                    float lon = dx * fx + dz * fz, lat = dx * fz - dz * fx;
                    if (Mathf.Abs(lon) > R) continue;
                    float al = Mathf.Abs(lat);
                    int k = j * V + i;
                    if (al <= r && Mathf.Abs(lon) <= r + 0.05f) inner.Add(k);
                    else if (al > r && al <= R) { side.Add(k); rim += h[k]; }
                }
            if (inner.Count == 0 || side.Count == 0) return 0;
            rim /= side.Count;
            float depthSum = 0, push = 0; int mat = MAT.SOIL;
            float rate = moving ? 0.9f : 0.08f;
            foreach (int k in inner)
            {
                float cur = rim - h[k];
                depthSum += Mathf.Max(0, cur);
                float soft = SoftAt(k);
                if (soft < 0.05f) continue;
                float maxD = soft * load * 0.22f;
                if (cur >= maxD) continue;
                float fl = fill[k];
                float floor = h0[k] - 0.15f - WetAt(k) * 0.45f;
                float dz = Mathf.Min(Mathf.Min(maxD - cur, soft * load * rate * dt), h[k] - Mathf.Min(floor, h[k] - fl));
                if (dz <= 0.0004f) continue;
                float fromFill = Mathf.Min(fl, dz);
                if (fromFill > 0 && fl > 0.03f) mat = fillMat[k] != 0 ? fillMat[k] : MAT.SOIL;
                fill[k] = fl - fromFill;
                if (fill[k] < 0.001f) { fill[k] = 0; fillMat[k] = 0; }
                h[k] -= dz;
                dens[k] = (byte)Math.Min(255, dens[k] + Mathf.RoundToInt(dz * 900));
                push += dz * (0.5f + 0.35f * Mathf.Min(1, WetAt(k)));
            }
            if (push > 0)
            {
                float add = push / side.Count;
                foreach (int k in side) Add(k, add, mat);
                MarkDirty(i0, j0, i1, j1);
                MarkRelax(i0, j0, i1, j1);
            }
            return depthSum / inner.Count;
        }

        // Auflast an der Grubenkante beschleunigt den Böschungsbruch
        public void Surcharge(float x, float z, float r, float amount)
        {
            Range(x, z, r, out int i0, out int i1, out int j0, out int j1);
            for (int j = j0; j <= j1; j += 2)
                for (int i = i0; i <= i1; i += 2)
                {
                    int k = j * V + i;
                    if (h0[k] - (h[k] - fill[k]) < -0.05f) continue;
                    stress[k] += amount;
                    cand.Add(k);
                }
        }

        readonly List<int> _depK = new List<int>();
        readonly List<float> _depW = new List<float>();
        // Material ablegen, verteilt als flacher Hügel (Gaußglocke)
        public void Deposit(float x, float z, float vol, int mat = MAT.SOIL, float radius = 0.5f)
        {
            if (vol <= 0) return;
            Range(x, z, radius * 1.6f, out int i0, out int i1, out int j0, out int j1);
            _depK.Clear(); _depW.Clear();
            float wsum = 0;
            float s2 = radius * radius;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float dx = Wx(i) - x, dz = Wx(j) - z;
                    float d2 = dx * dx + dz * dz;
                    if (d2 > s2 * 2.56f) continue;
                    float w = Mathf.Exp(-d2 / s2) * (0.55f + 0.9f * U.Rand());
                    _depK.Add(j * V + i); _depW.Add(w);
                    wsum += w;
                }
            if (wsum <= 0) return;
            float dhTot = vol / area;
            for (int q = 0; q < _depK.Count; q++) Add(_depK[q], dhTot * _depW[q] / wsum, mat);
            MarkDirty(i0, j0, i1, j1);
            MarkRelax(i0, j0, i1, j1);
        }

        public void Add(int k, float dh, int mat)
        {
            if (zone[k] == 1) { disposed[mat] += dh * area; return; }
            if (fillMat[k] == 0 || (mat != fillMat[k] && dh > 0.2f * fill[k])) fillMat[k] = (byte)mat;
            if (dh > 0) dens[k] = (byte)Mathf.RoundToInt(dens[k] * fill[k] / (fill[k] + dh));
            fill[k] += dh;
            h[k] += dh;
        }

        // Grasnarbe abnutzen (Fahrspuren)
        public void AddWear(float x, float z, float r, float amount)
        {
            Range(x, z, r, out int i0, out int i1, out int j0, out int j1);
            bool changed = false;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float dx = Wx(i) - x, dz = Wx(j) - z;
                    if (dx * dx + dz * dz > r * r) continue;
                    int k = j * V + i;
                    if (wear[k] < 1) { wear[k] = Mathf.Min(1, wear[k] + amount); changed = true; }
                }
            if (changed) MarkDirty(i0, j0, i1, j1);
        }

        // Gelände in einem Rechteck exakt auf Höhe y bringen
        public float LevelRect(float cx, float cz, float hw, float hd, float yaw, float y, int surface = MAT.GRAVEL)
        {
            float c = Mathf.Cos(yaw), s = Mathf.Sin(yaw);
            float r = Mathf.Sqrt(hw * hw + hd * hd);
            Range(cx, cz, r, out int i0, out int i1, out int j0, out int j1);
            float removed = 0;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float dx = Wx(i) - cx, dz = Wx(j) - cz;
                    float lx = dx * c - dz * s, lz = dx * s + dz * c;
                    if (Mathf.Abs(lx) > hw || Mathf.Abs(lz) > hd) continue;
                    int k = j * V + i;
                    removed += h[k] - y;
                    h[k] = y; h0[k] = y; fill[k] = 0; surf[k] = (byte)surface; wear[k] = 0;
                }
            MarkDirty(i0, j0, i1, j1);
            MarkRelax(i0 - 2, j0 - 2, i1 + 2, j1 + 2);
            return removed * area;
        }

        // ---------- Asphalt ----------
        public CutResult MillSegment(float ax, float az, float bx, float bz, float y, float halfThick)
        {
            var o = new CutResult { mat = MAT.MILLINGS };
            float r = Mathf.Max(Mathf.Abs(bx - ax), Mathf.Abs(bz - az)) * 0.5f + halfThick + cell;
            Range((ax + bx) / 2, (az + bz) / 2, r, out int i0, out int i1, out int j0, out int j1);
            float dx = bx - ax, dz = bz - az;
            float l2 = dx * dx + dz * dz; if (l2 == 0) l2 = 1e-6f;
            float asph = 0, grav = 0, loose = 0;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float px = Wx(i), pz = Wx(j);
                    float t = U.Clamp(((px - ax) * dx + (pz - az) * dz) / l2, 0, 1);
                    float qx = ax + dx * t - px, qz = az + dz * t - pz;
                    if (qx * qx + qz * qz > halfThick * halfThick) continue;
                    int k = j * V + i;
                    float d = h[k] - y;
                    if (d <= 0.002f) continue;
                    float fl = Mathf.Min(fill[k], d);
                    if (fl > 0) { loose += fl; fill[k] -= fl; if (fill[k] < 0.001f) fillMat[k] = 0; }
                    float rest = d - fl;
                    float pv = pave != null ? pave[k] : 0;
                    float pc = Mathf.Min(pv, rest);
                    if (pc > 0) { asph += pc * 1.25f; pave[k] = pv - pc; rest -= pc; }
                    if (rest > 0) grav += rest * bulking;
                    h[k] -= d;
                    if (pave != null)
                    {
                        mark[k] = 0; fresh[k] = 0; crack[k] *= 0.3f;
                        milled[k] = (byte)(pave[k] > 0.005f ? 1 : 0);
                    }
                }
            o.vol = (asph + grav + loose) * area;
            o.mat = grav > asph + loose ? MAT.GRAVEL : MAT.MILLINGS;
            if (o.vol > 0) { MarkDirty(i0, j0, i1, j1); MarkRelax(i0, j0, i1, j1); }
            return o;
        }

        public float BreakPave(float x, float z, float r, float energy)
        {
            if (pave == null) return 0;
            Range(x, z, r, out int i0, out int i1, out int j0, out int j1);
            float broken = 0; bool any = false;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float dx = Wx(i) - x, dz = Wx(j) - z;
                    float d2 = dx * dx + dz * dz;
                    if (d2 > r * r) continue;
                    int k = j * V + i;
                    float pv = pave[k];
                    if (pv <= 0.005f) continue;
                    crack[k] += energy * (0.35f + 1 - Mathf.Sqrt(d2) / r);
                    any = true;
                    if (crack[k] < 1) continue;
                    float add = pv * 1.4f;
                    pave[k] = 0; fresh[k] = 0; milled[k] = 0; mark[k] = 0;
                    h[k] += add - pv;
                    if (fill[k] < add * 0.8f || fillMat[k] == 0) fillMat[k] = MAT.ASPHALT;
                    fill[k] += add;
                    broken += add;
                }
            if (any) MarkDirty(i0, j0, i1, j1);
            if (broken > 0) MarkRelax(i0, j0, i1, j1);
            return broken * area;
        }

        public struct LayResult { public float vol, area; }
        public LayResult LayHotMix(float ax, float az, float bx, float bz, float yTop, float halfThick, float maxVol)
        {
            var o = new LayResult();
            if (pave == null || maxVol <= 0) return o;
            float r = Mathf.Max(Mathf.Abs(bx - ax), Mathf.Abs(bz - az)) * 0.5f + halfThick + cell;
            Range((ax + bx) / 2, (az + bz) / 2, r, out int i0, out int i1, out int j0, out int j1);
            float dx = bx - ax, dz = bz - az;
            float l2 = dx * dx + dz * dz; if (l2 == 0) l2 = 1e-6f;
            _cutK.Clear(); _cutD.Clear();
            float need = 0;
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    float px = Wx(i), pz = Wx(j);
                    float t = U.Clamp(((px - ax) * dx + (pz - az) * dz) / l2, 0, 1);
                    float qx = ax + dx * t - px, qz = az + dz * t - pz;
                    if (qx * qx + qz * qz > halfThick * halfThick) continue;
                    int k = j * V + i;
                    float add = yTop - h[k];
                    if (add < 0.004f) continue;
                    _cutK.Add(k); _cutD.Add(add);
                    need += add;
                }
            if (_cutK.Count == 0) return o;
            float f = Mathf.Min(1, maxVol / (need * area));
            for (int q = 0; q < _cutK.Count; q++)
            {
                int k = _cutK[q]; float add = _cutD[q] * f;
                if (fill[k] < 0.004f) o.area += area;
                fillMat[k] = MAT.HOTMIX;
                fill[k] += add;
                h[k] += add;
                comp[k] = 0;
            }
            o.vol = need * f * area;
            MarkDirty(i0, j0, i1, j1);
            return o;
        }

        public struct PaveStats { public float milled, broken, fresh, hot, total; }
        public PaveStats PaveStatsRect(float x0, float z0, float x1, float z1)
        {
            var o = new PaveStats();
            if (pave == null) return o;
            int i0 = Math.Max(1, Mathf.CeilToInt(Gx(x0))), i1 = Math.Min(N - 1, Mathf.FloorToInt(Gx(x1)));
            int j0 = Math.Max(1, Mathf.CeilToInt(Gx(z0))), j1 = Math.Min(N - 1, Mathf.FloorToInt(Gx(z1)));
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    int k = j * V + i;
                    if (pave0[k] < 0.02f) continue;
                    o.total++;
                    float pv = pave[k];
                    if (fresh[k] != 0 && pv > 0.02f) o.fresh++;
                    else if (fill[k] > 0.004f && fillMat[k] == MAT.HOTMIX) o.hot++;
                    else if (pv <= 0.005f && crack[k] >= 1) o.broken++;
                    else if (milled[k] != 0 || pave0[k] - pv > 0.03f) o.milled++;
                }
            o.milled *= area; o.broken *= area; o.fresh *= area; o.hot *= area; o.total *= area;
            return o;
        }

        // ---------- Änderungsbereiche ----------
        static int BoxArea(int[] b) => (b[2] - b[0] + 1) * (b[3] - b[1] + 1);
        void AddBox(List<int[]> list, int i0, int j0, int i1, int j1, int gap, int cap = 24)
        {
            int[] b = { i0, j0, i1, j1 };
            for (bool again = true; again;)
            {
                again = false;
                for (int q = list.Count - 1; q >= 0; q--)
                {
                    var d = list[q];
                    if (d[0] - gap > b[2] || b[0] - gap > d[2] || d[1] - gap > b[3] || b[1] - gap > d[3]) continue;
                    int[] u = { Math.Min(d[0], b[0]), Math.Min(d[1], b[1]), Math.Max(d[2], b[2]), Math.Max(d[3], b[3]) };
                    if (BoxArea(u) > 1.3f * (BoxArea(d) + BoxArea(b))) continue;
                    b = u;
                    list.RemoveAt(q);
                    again = true;
                }
            }
            if (list.Count >= cap)
            {
                int best = 0; float bc = float.PositiveInfinity;
                for (int q = 0; q < list.Count; q++)
                {
                    var d = list[q];
                    float c = (Math.Max(d[2], b[2]) - Math.Min(d[0], b[0]) + 1) * (Math.Max(d[3], b[3]) - Math.Min(d[1], b[1]) + 1) - BoxArea(d);
                    if (c < bc) { bc = c; best = q; }
                }
                var dd = list[best];
                list.RemoveAt(best);
                b = new[] { Math.Min(dd[0], b[0]), Math.Min(dd[1], b[1]), Math.Max(dd[2], b[2]), Math.Max(dd[3], b[3]) };
            }
            list.Add(b);
        }
        // ---------- Spielstand ----------
        // Der erzeugte Stand ist der Bezug: gespeichert wird nur die Abweichung davon (meist Nullen, packt gut)
        float[] genH0, genFill;
        byte[] genFm, genSf;
        public void SnapshotGen()
        {
            genH0 = (float[])h0.Clone(); genFill = (float[])fill.Clone();
            genFm = (byte[])fillMat.Clone(); genSf = (byte[])surf.Clone();
        }
        static short Mm(float v) => (short)Math.Clamp(Mathf.RoundToInt(v * 1000), short.MinValue, short.MaxValue);
        public void Save(BinaryWriter w)
        {
            int n = V * V;
            var a = new short[n];
            var bt = new byte[n];
            for (int k = 0; k < n; k++) a[k] = Mm(h[k] - h0[k]);
            SaveIO.Shorts(w, a);
            for (int k = 0; k < n; k++) a[k] = Mm(h0[k] - genH0[k]);
            SaveIO.Shorts(w, a);
            for (int k = 0; k < n; k++) a[k] = Mm(fill[k] - genFill[k]);
            SaveIO.Shorts(w, a);
            for (int k = 0; k < n; k++) bt[k] = (byte)(fillMat[k] ^ genFm[k]);
            w.Write(bt);
            for (int k = 0; k < n; k++) bt[k] = (byte)Mathf.RoundToInt(U.Clamp(wear[k], 0, 1) * 255);
            w.Write(bt);
            for (int k = 0; k < n; k++) bt[k] = (byte)(surf[k] ^ genSf[k]);
            w.Write(bt);
            w.Write(dens);
            w.Write(disposed.Length);
            foreach (var x in disposed) w.Write(x);
            w.Write(moved);
        }
        // liest den Stand und gibt zurück, was ihn übernimmt (erst nach dem Lesen aller Teile ausgeführt)
        public Action Load(BinaryReader r)
        {
            int n = V * V;
            var dh = SaveIO.ReadShorts(r, n);
            var d0 = SaveIO.ReadShorts(r, n);
            var fl = SaveIO.ReadShorts(r, n);
            var fm = SaveIO.ReadBytes(r, n);
            var wr = SaveIO.ReadBytes(r, n);
            var sf = SaveIO.ReadBytes(r, n);
            var dn = SaveIO.ReadBytes(r, n);
            int nd = r.ReadInt32();
            if (nd < 0 || nd > 64) throw new InvalidDataException("Abraum");
            var disp = new float[nd];
            for (int i = 0; i < nd; i++) disp[i] = r.ReadSingle();
            float mv = r.ReadSingle();
            return () =>
            {
                for (int k = 0; k < n; k++)
                {
                    h0[k] = genH0[k] + d0[k] / 1000f;
                    h[k] = h0[k] + dh[k] / 1000f;
                    fill[k] = Mathf.Max(0, genFill[k] + fl[k] / 1000f);
                    fillMat[k] = (byte)(fm[k] ^ genFm[k]);
                    wear[k] = wr[k] / 255f;
                    surf[k] = (byte)(sf[k] ^ genSf[k]);
                }
                Buffer.BlockCopy(dn, 0, dens, 0, n);
                Array.Clear(disposed, 0, disposed.Length);
                Array.Copy(disp, disposed, Math.Min(disp.Length, disposed.Length));
                moved = mv;
                Array.Clear(stress, 0, stress.Length);
                cand.Clear();
                relaxBoxes.Clear();
                dirty.Clear();
                MarkDirty(0, 0, N, N);
            };
        }

        public void MarkDirty(int i0, int j0, int i1, int j1)
        {
            AddBox(dirty, i0, j0, i1, j1, 2);
            version++;
            chgLog.Add(new[] { version, i0, j0, i1, j1 });
            if (chgLog.Count > 64) chgLog.RemoveAt(0);
        }
        // Wurde seit Version v im Rechteck (Gitterindizes) etwas verändert?
        public bool ChangedSince(int v, int i0, int j0, int i1, int j1)
        {
            for (int q = chgLog.Count - 1; q >= 0; q--)
            {
                var e = chgLog[q];
                if (e[0] <= v) break;
                if (e[1] <= i1 && e[3] >= i0 && e[2] <= j1 && e[4] >= j0) return true;
            }
            return false;
        }
        public void MarkRelax(int i0, int j0, int i1, int j1)
        {
            i0 = Math.Max(1, i0 - 1); j0 = Math.Max(1, j0 - 1);
            i1 = Math.Min(N - 1, i1 + 1); j1 = Math.Min(N - 1, j1 + 1);
            AddBox(relaxBoxes, i0, j0, i1, j1, 2);
        }
        public void MarkCollapse(int i0, int j0, int i1, int j1)
        {
            i0 = Math.Max(3, i0); j0 = Math.Max(3, j0); i1 = Math.Min(N - 3, i1); j1 = Math.Min(N - 3, j1);
            for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) cand.Add(j * V + i);
        }

        // Böschungsrutschung: loses Material rutscht, bis der Schüttwinkel erreicht ist
        public void Relax(int iterations = 2)
        {
            if (relaxBoxes.Count == 0) return;
            var boxes = relaxBoxes;
            relaxBoxes = new List<int[]>();
            foreach (var b in boxes)
            {
                var r = RelaxBox(b, iterations);
                if (r != null) AddBox(relaxBoxes, r[0], r[1], r[2], r[3], 2);
            }
        }
        static readonly int[] NB = { 1, 0, -1, 0, 0, 1, 0, -1, 1, 1, -1, -1, 1, -1, -1, 1 };
        int[] RelaxBox(int[] box, int iterations)
        {
            float diagD = cell * Mathf.Sqrt(2);
            var W = water; int wst = W != null ? W.stride : 1, wn = W != null ? W.n : 0;
            for (int it = 0; it < iterations && box != null; it++)
            {
                int i0 = box[0], j0 = box[1], i1 = box[2], j1 = box[3];
                int ni0 = int.MaxValue, nj0 = int.MaxValue, ni1 = -1, nj1 = -1;
                bool odd = (it & 1) != 0;
                for (int jj = j0; jj <= j1; jj++)
                {
                    int j = odd ? j1 - (jj - j0) : jj;
                    for (int ii = i0; ii <= i1; ii++)
                    {
                        int i = odd ? i1 - (ii - i0) : ii;
                        int k = j * V + i;
                        int mk = fill[k] > 0.01f ? (fillMat[k] != 0 ? fillMat[k] : 1) : 1;
                        float tk = TAN_REP[mk];
                        float tNat = tanNatural;
                        if (W != null)
                        {
                            int wi = Mathf.RoundToInt((float)j / wst) * wn + Mathf.RoundToInt((float)i / wst);
                            float wt = W.moist != null ? Mathf.Min(1, W.moist[wi]) : 0;
                            tk *= 1 - WET_REP[mk] * wt;
                            if (fill[k] > 0.01f && mk != MAT.GRAVEL && W.d[wi] > 0.05f) tk = Mathf.Min(tk, tanWet);
                            if (wt > 0.3f) tNat = Mathf.Min(tNat, U.Lerp(tanNatural, 1.0f, (wt - 0.3f) / 0.7f));
                        }
                        tk *= (1 + 0.22f * (dens[k] / 255f)) * rough[k];
                        float limK = tk * cell, limKd = tk * diagD;
                        for (int q = 0; q < 16; q += 2)
                        {
                            int ni = i + NB[q], nj = j + NB[q + 1];
                            if (ni < 1 || nj < 1 || ni >= N || nj >= N) continue;
                            int n = nj * V + ni;
                            float diff = h[k] - h[n];
                            bool diag = q >= 8;
                            float lim = diag ? limKd : limK;
                            if (diff <= lim) continue;
                            float amt = (diff - lim) * 0.3f;
                            float limNat = tNat * (diag ? diagD : cell);
                            float movable = fill[k];
                            if (diff > limNat) movable += (diff - limNat) * 0.35f;
                            if (amt > movable) amt = movable;
                            if (amt < 0.0004f) continue;
                            int mt = fillMat[k] != 0 ? fillMat[k] : 1;
                            float fromFill = Mathf.Min(fill[k], amt);
                            fill[k] -= fromFill;
                            h[k] -= amt;
                            if (fill[k] < 0.001f) fillMat[k] = 0;
                            Add(n, fromFill + (amt - fromFill) * bulking, mt);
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
                    box = new[] { Math.Max(1, ni0 - 2), Math.Max(1, nj0 - 2), Math.Min(N - 1, ni1 + 2), Math.Min(N - 1, nj1 + 2) };
                    MarkDirty(box[0], box[1], box[2], box[3]);
                }
            }
            return box;
        }

        // Böschungsbruch: steile Wände aus gewachsenem Boden bauen Spannung auf und brechen in Brocken ab
        static readonly int[] NB4 = { 1, 0, -1, 0, 0, 1, 0, -1 };
        readonly List<int> _candList = new List<int>();
        public void UpdateCollapse(float dt)
        {
            collapseT += dt;
            if (collapseT < 0.2f) return;
            float step = collapseT;
            collapseT = 0;
            if (cand.Count == 0) return;
            _candList.Clear();
            _candList.AddRange(cand);
            cand.Clear();
            int events = 0;
            foreach (int k in _candList)
            {
                int i = k % V, j = k / V;
                if (i < 3 || j < 3 || i > N - 3 || j > N - 3) continue;
                float natTop = h[k] - fill[k];
                if (h0[k] - natTop > rockD[k] + 0.05f) { stress[k] = 0; continue; }
                float worst = 0; int wn = -1, wq = 0;
                for (int q = 0; q < 8; q += 2)
                {
                    int n = (j + NB4[q + 1]) * V + (i + NB4[q]);
                    float d = natTop - h[n];
                    if (d > worst) { worst = d; wn = n; wq = q; }
                }
                float slope = worst / cell;
                if (slope < 1.2f) { stress[k] = Mathf.Max(0, stress[k] - step); continue; }
                float wall = worst;
                for (int s2 = 2; s2 <= 4; s2++)
                {
                    int ii = i + NB4[wq] * s2, jj = j + NB4[wq + 1] * s2;
                    if (ii < 1 || jj < 1 || ii >= N || jj >= N) break;
                    wall = Mathf.Max(wall, natTop - h[jj * V + ii]);
                }
                float wet = water != null ? Mathf.Min(1, WetAt(k)) : 0;
                float over = slope / (crit[k] * (1 - 0.32f * wet));
                float drop = Mathf.Max(worst, wall * 0.7f);
                float hf = Mathf.Min(wall, 4) / 1.5f;
                stress[k] += step * (Mathf.Max(0, over - 0.8f) * 0.045f * hf * hf * (1 + wet) + (over > 1 ? 0.004f : 0));
                if (stress[k] > 0.45f && U.Rand() < step * 0.3f * stress[k])
                {
                    int n = wn;
                    float crumb = Mathf.Min(0.008f, Mathf.Max(0, natTop - h[n]) * 0.04f);
                    if (crumb > 0.002f)
                    {
                        h[k] -= crumb;
                        Add(n, crumb * bulking, MAT.SOIL);
                        MarkDirty(i - 1, j - 1, i + 1, j + 1);
                        MarkRelax(i - 2, j - 2, i + 2, j + 2);
                    }
                    onCrumble?.Invoke(Wx(i), h[k], Wx(j), Wx(n % V) - Wx(i), Wx(n / V) - Wx(j));
                }
                // angespannte Kante: Zugriss dort, wo die Scholle später abreißt
                if (stress[k] > 0.4f && wall > 0.6f) OpenCrack(i, j, wn, drop, U.Clamp((stress[k] - 0.4f) / 0.6f, 0, 1));
                if (stress[k] < 1 || events > 5) { cand.Add(k); continue; }
                stress[k] = 0;
                events++;
                Failure(i, j, wn, drop);
            }
        }

        void Failure(int i, int j, int lowN, float drop)
        {
            int ni = lowN % V, nj = lowN / V;
            int di = i - ni, dj = j - nj;
            float targetSlope = ScarpTan(j * V + i);
            int depthCells = Math.Clamp(Mathf.CeilToInt(drop / (targetSlope * cell)), 1, 8);
            int widthCells = 1 + (int)(U.Rand() * 3);
            float baseH = h[lowN];
            float vol = 0, cx = 0, cy = 0, cz = 0; int cnt = 0;
            for (int s = 0; s < depthCells; s++)
                for (int w = -widthCells; w <= widthCells; w++)
                {
                    int ci = i + di * s + (dj != 0 ? w : 0);
                    int cj = j + dj * s + (di != 0 ? w : 0);
                    if (ci < 3 || cj < 3 || ci > N - 3 || cj > N - 3) continue;
                    int k = cj * V + ci;
                    float allowed = baseH + targetSlope * cell * (s + 1);
                    float natTop = h[k] - fill[k];
                    if (natTop <= allowed) continue;
                    float cut = natTop - allowed;
                    float total = cut + fill[k];
                    vol += cut * bulking + fill[k];
                    h[k] -= total;
                    fill[k] = 0; fillMat[k] = 0;
                    tens[k] = 0;
                    cx += Wx(ci); cy += h[k] + total * 0.5f; cz += Wx(cj); cnt++;
                }
            if (vol <= 0 || cnt == 0) return;
            vol *= area;
            cx /= cnt; cy /= cnt; cz /= cnt;
            MarkDirty(i - 10, j - 10, i + 10, j + 10);
            MarkRelax(i - 10, j - 10, i + 10, j + 10);
            MarkCollapse(i - 10, j - 10, i + 10, j + 10);
            float dl = U.Hypot(di, dj); if (dl == 0) dl = 1;
            // die neue Kante dahinter ist vorgespannt: steht sie noch zu steil, bricht bald die nächste Scholle
            for (int w = -widthCells; w <= widthCells; w++)
            {
                int ci = i + di * depthCells + (dj != 0 ? w : 0), cj = j + dj * depthCells + (di != 0 ? w : 0);
                if (ci < 3 || cj < 3 || ci > N - 3 || cj > N - 3) continue;
                int k = cj * V + ci;
                stress[k] = Mathf.Max(stress[k], 0.25f + 0.3f * U.Rand());
            }
            float wetF = water != null ? Mathf.Min(1, WetAt(j * V + i)) : 0;
            if (onSlump != null)
                onSlump(new Slump
                {
                    x = cx, y = cy, z = cz, vol = vol, dx = -di / dl, dz = -dj / dl, wet = wetF,
                    width = (2 * widthCells + 1) * cell, height = drop, thick = depthCells * cell * 0.6f,
                });
            else Deposit(Wx(ni), Wx(nj), vol, MAT.SOIL, 0.5f);
        }

        // Neigung der Abrisswand je Zelle (fest, damit Zugriss und Abbruch zusammenpassen)
        float ScarpTan(int k) => Mathf.Tan((48 + 12 * Hsh(k, V)) * Mathf.PI / 180);

        // Zugriss: schmale Rinne hinter der Kante, so weit zurück, wie die Scholle später dick wird
        void OpenCrack(int i, int j, int lowN, float drop, float amount)
        {
            int ni = lowN % V, nj = lowN / V;
            int di = i - ni, dj = j - nj;
            int d = Math.Clamp(Mathf.CeilToInt(drop / (ScarpTan(j * V + i) * cell)), 1, 8);
            int ci = i + di * d, cj = j + dj * d;
            if (ci < 3 || cj < 3 || ci > N - 3 || cj > N - 3) return;
            int kc = cj * V + ci;
            if (amount <= tens[kc] + 0.05f) return;
            // höchstens 6 cm tief; das Volumen geht in den leicht aufgewölbten Rand (vernachlässigbar)
            h[kc] -= (amount - tens[kc]) * 0.06f;
            tens[kc] = amount;
            MarkDirty(ci - 1, cj - 1, ci + 1, cj + 1);
        }

        // Deponie: loses Material in der Zone wird abtransportiert
        public void ProcessZones(float dt)
        {
            if (zoneBox == null) return;
            int i0 = zoneBox[0], j0 = zoneBox[1], i1 = zoneBox[2], j1 = zoneBox[3];
            bool any = false;
            float rate = Mathf.Min(1, dt * 0.25f);
            for (int j = j0; j <= j1; j++)
                for (int i = i0; i <= i1; i++)
                {
                    int k = j * V + i;
                    if (zone[k] != 1 || fill[k] < 0.002f) continue;
                    float d = fill[k] * rate + 0.0005f;
                    float take = Mathf.Min(fill[k], d);
                    int mt = fillMat[k] != 0 ? fillMat[k] : 1;
                    disposed[mt] += take * area;
                    fill[k] -= take;
                    h[k] -= take;
                    any = true;
                }
            if (any) MarkDirty(i0, j0, i1, j1);
        }

        public void SetZoneRect(float x0, float z0, float x1, float z1)
        {
            int i0 = Mathf.FloorToInt(Gx(x0)), i1 = Mathf.CeilToInt(Gx(x1));
            int j0 = Mathf.FloorToInt(Gx(z0)), j1 = Mathf.CeilToInt(Gx(z1));
            for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) zone[j * V + i] = 1;
            zoneBox = new[] { i0, j0, i1, j1 };
        }

        // ---------- Farben ----------
        static float Hsh(int k, int V)
        {
            double hsh = Math.Sin((k % V) * 12.9898 + (k / V) * 78.233) * 43758.5453;
            return (float)(hsh - Math.Floor(hsh));
        }
        static Color L3(Color a, Color b, float t) => new Color(a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t);

        Color Road(int k)
        {
            float pv = pave[k];
            int i = k % V, j = k / V;
            float nv = Noise.N2f(i * 0.31f, j * 0.31f) * 0.5f + 0.5f;
            Color c;
            if (pv > 0.005f)
            {
                if (fresh[k] != 0) { float t = nv * 0.25f; return C.asphFresh * (1 + t); }
                if (milled[k] != 0) c = roadFx != null ? C.milled : ((j & 1) != 0 ? C.milled : C.milledGroove);
                else
                {
                    float w = Noise.N2f(i * 0.05f + 3, j * 0.9f) * 0.5f + 0.5f;
                    float t = 0.3f + nv * 0.5f;
                    var o = L3(C.asphWorn, C.asphOld, t * w + 0.2f);
                    int m = mark[k];
                    if (m != 0 && roadFx == null) o = m == 2 ? C.yellow : C.white;
                    float ck = Mathf.Min(1, crack[k]);
                    if (ck > 0.05f) o = L3(o, C.asphCrack, ck * 0.85f);
                    return o;
                }
                return c * (0.92f + nv * 0.16f);
            }
            return C.@base * (0.9f + nv * 0.2f);
        }

        Color ColorAt(int k)
        {
            float fl = fill[k];
            float natTop = h[k] - fl;
            float depth = h0[k] - natTop;
            float r, g, b;
            if (pave != null && pave0[k] > 0 && depth < pave0[k] + 0.4f)
            {
                var c = Road(k); r = c.r; g = c.g; b = c.b;
            }
            else if (depth > 0.04f)
            {
                Color c1, c2; float t;
                if (depth < 0.35f) { c1 = C.topsoil; c2 = C.topsoil; t = 0; }
                else if (depth < 0.6f) { c1 = C.topsoil; c2 = C.clay; t = (depth - 0.35f) / 0.25f; }
                else if (depth < 2.3f) { c1 = C.clay; c2 = C.clay; t = 0; }
                else if (depth < 2.7f) { c1 = C.clay; c2 = C.sand; t = (depth - 2.3f) / 0.4f; }
                else if (depth < 5.5f) { c1 = C.sand; c2 = C.sand; t = 0; }
                else { c1 = C.sand; c2 = C.deep; t = Mathf.Min(1, (depth - 5.5f) / 1.0f); }
                r = U.Lerp(c1.r, c2.r, t); g = U.Lerp(c1.g, c2.g, t); b = U.Lerp(c1.b, c2.b, t);
                int sf = surf[k];
                if (sf == MAT.GRAVEL && depth < 0.3f) { r = C.gravel.r * 0.9f; g = C.gravel.g * 0.9f; b = C.gravel.b * 0.9f; }
                float rd = rockD[k];
                if (depth > rd - 0.15f)
                {
                    float tr = U.Clamp((depth - rd + 0.15f) / 0.3f, 0, 1);
                    float nv = Noise.N2f((k % V) * 0.4f, (k / V) * 0.4f) * 0.5f + 0.5f;
                    var rc = L3(C.rockDark, C.rock, nv);
                    r = U.Lerp(r, rc.r, tr); g = U.Lerp(g, rc.g, tr); b = U.Lerp(b, rc.b, tr);
                }
            }
            else
            {
                int sf = surf[k];
                if (sf == MAT.GRAVEL) { r = C.gravel.r; g = C.gravel.g; b = C.gravel.b; }
                else if (sf == MAT.CONCRETE) { r = C.concrete.r; g = C.concrete.g; b = C.concrete.b; }
                else
                {
                    float x = (k % V) * 0.11f, z = (k / V) * 0.11f;
                    float nv = Noise.N2f(x * 0.35f, z * 0.35f) * 0.5f + 0.5f;
                    Color o;
                    if (sf == SURF.SAND || sf == SURF.BED)
                    {
                        float pb = Hsh(k, V);
                        Color c1 = sf == SURF.BED ? C.bed : C.shore, c2 = sf == SURF.BED ? C.pebble : C.shoreWet;
                        float t = sf == SURF.BED ? (pb > 0.72f ? 0.7f : 0.15f * nv) : 0.25f + 0.35f * nv;
                        o = L3(c1, c2, t);
                    }
                    else if (sf == SURF.PATH)
                    {
                        float pb = Hsh(k, V);
                        float t = 0.3f * nv + (pb > 0.8f ? 0.25f : 0);
                        o = L3(C.path, C.pathDark, t);
                        if (pb > 0.93f) o = C.pebble;
                    }
                    else if (sf == SURF.FOREST)
                    {
                        float m = Mathf.Max(0, Noise.N2f(x * 0.5f + 4, z * 0.5f - 2));
                        o = L3(C.forest, C.needles, nv * 0.6f);
                        o = L3(o, C.moss, m);
                    }
                    else
                    {
                        float dry = Mathf.Max(0, Noise.N2f(x * 0.08f + 9, z * 0.08f)) * 0.8f;
                        o = L3(C.grass1, C.grass2, nv);
                        o = L3(o, C.grassDry, dry);
                    }
                    // Berge: Berggras, Erosionsrinnen, Geröll und Fels
                    float rd = rockD[k];
                    if (rd < 2.6f && sf != SURF.SAND && sf != SURF.BED && sf != SURF.PATH)
                    {
                        float sl = NatSlope(k);
                        if (sf == SURF.FOREST)
                        {
                            float gt = U.Smoothstep(0.45f, 0.8f, sl);
                            o = L3(o, L3(C.grass1, C.alpine, nv), gt);
                        }
                        else
                        {
                            float alt = U.Clamp((h0[k] - 4) / 12, 0, 0.7f);
                            o = L3(o, C.alpine, alt);
                        }
                        float ero = U.Smoothstep(0.45f, 0.85f, sl) * U.Clamp((2.2f - rd) / 1.5f, 0, 1) * Mathf.Max(0, Noise.N2f(x * 0.9f + 3, z * 0.25f - 1)) * 1.5f;
                        if (ero > 0) o = L3(o, C.scree, Mathf.Min(0.75f, ero));
                        float rk = Natural(k) ? RockAt(k) : 0;
                        if (rk > 0)
                        {
                            float rv = Noise.N2f(x * 0.6f + 1.3f, z * 0.6f + 8.1f) * 0.5f + 0.5f;
                            o = L3(o, L3(C.rockDark, C.rock, rv), Mathf.Min(1, rk * 1.4f));
                        }
                    }
                    float wr = wear[k];
                    if (wr > 0) o = L3(o, C.mud, wr);
                    r = o.r; g = o.g; b = o.b;
                }
                if (depth > 0.0f)
                {
                    float t = depth / 0.04f;
                    r = U.Lerp(r, C.topsoil.r, t); g = U.Lerp(g, C.topsoil.g, t); b = U.Lerp(b, C.topsoil.b, t);
                }
            }
            // Loses Material obenauf
            if (fl > 0.002f)
            {
                int m = fillMat[k];
                Color c = m == MAT.RUBBLE ? C.rubble : m == MAT.GRAVEL ? C.gravel : m == MAT.CONCRETE ? C.concrete
                    : m == MAT.ASPHALT ? C.chunks : m == MAT.MILLINGS ? C.millings : m == MAT.HOTMIX ? C.hot : C.soil;
                float t = Mathf.Min(1, fl / (m == MAT.HOTMIX ? 0.012f : 0.05f));
                float f = 1;
                if (m == MAT.GRAVEL)
                {
                    float p = Hsh(k, V);
                    f = p > 0.8f ? 1.28f : p < 0.25f ? 0.68f : 0.88f + 0.28f * p;
                }
                else if (m == MAT.ASPHALT || m == MAT.MILLINGS) f = 0.6f + 0.8f * Hsh(k, V);
                r = U.Lerp(r, c.r * f, t); g = U.Lerp(g, c.g * f, t); b = U.Lerp(b, c.b * f, t);
            }
            // Zugriss: dunkle Fuge
            float tn = tens[k];
            if (tn > 0) { float f = 1 - 0.55f * tn; r *= f; g *= f; b *= f; }
            return new Color(r, g, b);
        }

        // Fahrbahnzustand je Gitterpunkt für den Shader
        void RoadAttr(int k, ref TR o)
        {
            float old = 0, mil = 0, frs = 0, wh = 0, ye = 0;
            float depth = h0[k] - (h[k] - fill[k]);
            if (pave0[k] > 0 && depth < pave0[k] + 0.4f && pave[k] > 0.005f)
            {
                float fl = fill[k];
                float cov = fl > 0.002f ? 1 - Mathf.Min(1, fl / (fillMat[k] == MAT.HOTMIX ? 0.012f : 0.05f)) : 1;
                if (fresh[k] != 0) frs = cov;
                else if (milled[k] != 0) mil = cov;
                else
                {
                    old = cov;
                    int m = mark[k];
                    if (m != 0)
                    {
                        float v = cov * (1 - Mathf.Min(1, crack[k]) * 0.85f);
                        if (m == 2) ye = v; else wh = v;
                    }
                }
            }
            o.r0 = Hf(old); o.r1 = Hf(mil); o.r2 = Hf(frs); o.r3 = 0;
            o.p0 = Hf(wh); o.p1 = Hf(ye); o.p2 = 0; o.p3 = 0;
        }

        // Detailstärke für den Shader: x Stärke, y Kiesel-Anteil, z gewachsener Boden (1 + Fels) oder 0
        Vector3 LooseAttr(int k)
        {
            float fl = fill[k];
            float w = 0, peb = 0;
            float depth = h0[k] - (h[k] - fl);
            bool paved = pave != null && pave0[k] > 0 && depth < pave0[k] + 0.4f;
            if (!paved)
            {
                int sf = surf[k];
                if (depth > 0.04f) w = 0.6f;
                else if (sf == SURF.BED) { w = 0.75f; peb = 1; }
                else if (sf == SURF.SAND) { w = 0.3f; peb = 1; }
                else if (sf == SURF.PATH) { w = 0.45f + wear[k] * 0.3f; peb = 0.55f; }
                else if (sf == MAT.GRAVEL) { w = 0.6f; peb = 1; }
                else if (wear[k] > 0) w = wear[k] * 0.55f;
            }
            if (fl > 0.002f)
            {
                int m = fillMat[k];
                float t = Mathf.Min(1, fl / 0.04f);
                float mw = m == MAT.HOTMIX ? 0 : m == MAT.SOIL ? 1 : m == MAT.GRAVEL ? 1 : m == MAT.MILLINGS ? 0.8f : 0.7f;
                float mp = m == MAT.GRAVEL || m == MAT.MILLINGS ? 1 : m == MAT.RUBBLE || m == MAT.CONCRETE ? 0.45f : m == MAT.ASPHALT ? 0.3f : 0;
                w = U.Lerp(w, mw * (1 - 0.55f * (dens[k] / 255f)), t);
                peb = U.Lerp(peb, mp, t);
            }
            return new Vector3(w, peb, Natural(k) ? 1 + RockAt(k) : 0);
        }

        // unberührter gewachsener Boden (auch keine gegrabene Stelle direkt daneben)
        public bool Natural(int k)
        {
            if (fill[k] > 0.002f || h0[k] - h[k] > 0.04f) return false;
            if (pave != null && pave0[k] > 0) return false;
            int i = k % V, j = k / V;
            int a = i > 0 ? k - 1 : k, b = i < N ? k + 1 : k, c = j > 0 ? k - V : k, d = j < N ? k + V : k;
            if (h0[a] - (h[a] - fill[a]) > 0.04f) return false;
            if (h0[b] - (h[b] - fill[b]) > 0.04f) return false;
            if (h0[c] - (h[c] - fill[c]) > 0.04f) return false;
            if (h0[d] - (h[d] - fill[d]) > 0.04f) return false;
            return true;
        }
        // Steigung des gewachsenen Geländes (tan)
        public float NatSlope(int k)
        {
            int i = k % V, j = k / V;
            float dx = h0[j * V + Math.Min(N, i + 1)] - h0[j * V + Math.Max(0, i - 1)];
            float dz = h0[Math.Min(N, j + 1) * V + i] - h0[Math.Max(0, j - 1) * V + i];
            return U.Hypot(dx, dz) / (2 * cell);
        }
        // Fels tritt zutage: steil und dünne Bodendecke über dem Fels
        public float RockAt(int k)
        {
            float rd = rockD[k];
            if (rd > 2.6f) return 0;
            float s = NatSlope(k);
            if (s < 0.25f) return 0;
            float thin = U.Clamp((1.5f - rd) / 1.15f, 0, 1);
            float x = (k % V) * cell, z = (k / V) * cell;
            float n = Noise.N2f(x * 0.16f + 7.7f, z * 0.16f - 3.1f);
            float zn = Noise.N2f(x * 0.035f - 2.2f, z * 0.035f + 5.4f) * 0.5f + 0.5f;
            float band = U.Smoothstep(0.85f, 1.15f, s + n * 0.3f + (zn - 0.5f) * 0.4f);
            float knob = U.Smoothstep(0.45f, 0.75f, n) * U.Smoothstep(0.35f, 0.65f, s) * U.Smoothstep(0.45f, 0.8f, zn);
            float a = (band + knob * 0.85f) * thin + U.Smoothstep(1.1f, 1.5f, s) * 0.6f;
            return U.Clamp(a, 0, 1);
        }

        // Darstellung eines Bereichs neu berechnen und in die Kacheln schreiben
        public void UpdateRegion(int i0, int j0, int i1, int j1)
        {
            WriteRegion(i0, j0, i1, j1);
            Commit();
        }
        void WriteRegion(int i0, int j0, int i1, int j1)
        {
            i0 = Math.Clamp(i0 - 1, 0, N); j0 = Math.Clamp(j0 - 1, 0, N);
            i1 = Math.Clamp(i1 + 1, 0, N); j1 = Math.Clamp(j1 + 1, 0, N);
            int ci0 = Math.Max(0, (i0 - 1) / CH), ci1 = Math.Min(nc - 1, i1 / CH);
            int cj0 = Math.Max(0, (j0 - 1) / CH), cj1 = Math.Min(nc - 1, j1 / CH);
            if (i0 - 1 < 0) ci0 = 0;
            if (j0 - 1 < 0) cj0 = 0;
            for (int cj = cj0; cj <= cj1; cj++)
            {
                for (int ci = ci0; ci <= ci1; ci++)
                {
                    var ch = chunks[cj * nc + ci];
                    int a0 = Math.Max(i0, ch.i0), a1 = Math.Min(i1, ch.i0 + ch.w - 1);
                    int b0 = Math.Max(j0, ch.j0), b1 = Math.Min(j1, ch.j0 + ch.h - 1);
                    if (a0 > a1 || b0 > b1) continue;
                    var vv = ch.v;
                    for (int j = b0; j <= b1; j++)
                    {
                        for (int i = a0; i <= a1; i++)
                        {
                            int k = j * V + i, q = (j - ch.j0) * ch.w + (i - ch.i0);
                            vv[q].py = h[k];
                            float hl = h[j * V + Math.Max(0, i - 1)], hr = h[j * V + Math.Min(N, i + 1)];
                            float hd = h[Math.Max(0, j - 1) * V + i], hu = h[Math.Min(N, j + 1) * V + i];
                            float nx = hl - hr, ny = 2 * cell, nz = hd - hu;
                            float l = Mathf.Sqrt(nx * nx + ny * ny + nz * nz);
                            vv[q].nx = Hf(-nx / l); vv[q].ny = Hf(ny / l); vv[q].nz = Hf(nz / l);
                            var c = ColorAt(k);
                            vv[q].cr = Hf(c.r); vv[q].cg = Hf(c.g); vv[q].cb = Hf(c.b); vv[q].ca = Hf(1);
                            var lo = LooseAttr(k);
                            vv[q].lx = Hf(lo.x); vv[q].ly = Hf(lo.y); vv[q].lz = Hf(lo.z);
                            if (ch.road != null) RoadAttr(k, ref ch.road[q]);
                        }
                    }
                    int r0 = b0 - ch.j0, r1 = b1 - ch.j0;
                    if (r0 < ch.r0) ch.r0 = r0;
                    if (r1 > ch.r1) ch.r1 = r1;
                }
            }
        }
        void Commit()
        {
            const MeshUpdateFlags F = MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices | MeshUpdateFlags.DontNotifyMeshUsers;
            foreach (var ch in chunks)
            {
                if (ch.r1 < 0) continue;
                int off = ch.r0 * ch.w, cnt = (ch.r1 - ch.r0 + 1) * ch.w;
                ch.mesh.SetVertexBufferData(ch.v, off, off, cnt, 0, F);
                if (ch.road != null) ch.mesh.SetVertexBufferData(ch.road, off, off, cnt, 1, F);
                ch.r0 = int.MaxValue;
                ch.r1 = -1;
            }
        }

        public void Flush()
        {
            if (dirty.Count == 0) return;
            var list = dirty;
            dirty = new List<int[]>();
            foreach (var d in list) WriteRegion(d[0], d[1], d[2], d[3]);
            Commit();
        }
    }

    // Fahrbahndarstellung im Gelände-Shader (Autobahn): Markierungen, Reifenspuren
    public class RoadFx
    {
        public Vector4[] lines = new Vector4[0];
        public float dashOff;
        public Vector4 rect;
        public float[] lanes = new float[6];
        public void Apply(Material m)
        {
            m.EnableKeyword("BAU_ROAD");
            for (int i = 0; i < 4; i++) m.SetVector("_Line" + i, i < lines.Length ? lines[i] : new Vector4(1e4f, 0, 0, 1));
            m.SetFloat("_DashOff", dashOff);
            m.SetVector("_Rect", rect);
            float L(int i) => i < lanes.Length ? lanes[i] : 1e4f;
            m.SetVector("_LanesA", new Vector4(L(0), L(1), L(2), L(3)));
            m.SetVector("_LanesB", new Vector4(L(4), L(5), 0, 0));
        }
    }
}
