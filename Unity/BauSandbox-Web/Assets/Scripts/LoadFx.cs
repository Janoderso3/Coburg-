// Lade-Darstellung (Port von loadfx.js): Brocken rollen beim Graben in Löffel/Schaufel, liegen dort als Haufen
// und bleiben in der Mulde als Haufen dort liegen, wo sie hineinfallen.
// Lokale Werte im Browser-Raum des Elternobjekts; gezeichnet mit Elternmatrix × Th.M(lokal).
using System.Collections.Generic;
using UnityEngine;

namespace Bau
{
    static class LoadFxUtil
    {
        static Material mat;
        public static InstSet Make(int max)
        {
            if (mat == null)
            {
                mat = Mats.Instanced(Mats.Lambert(Color.white));
                mat.SetFloat("_RecvShadow", 0);
            }
            return new InstSet(Clods.ChunkMesh(), mat, max, true) { receive = false };
        }
        public static Quaternion RandQuat() => Th.Euler(U.Rand() * 6.3f, U.Rand() * 6.3f, U.Rand() * 6.3f);
        // Weltpunkt (Browser) -> lokal (Browser) eines Transforms
        public static Vector3 ToLocal(Transform t, Vector3 w) => Th.P(t.InverseTransformPoint(Th.P(w)));
    }

    // ---------------- Löffel / Schaufel ----------------
    public class BucketFx
    {
        class Slot { public Vector3 d; public float k, sz, c; public Quaternion q; }
        class Fly { public Vector3 s, ax; public float t, dur, r; public int slot, col; public Quaternion q; }
        readonly Bucket b;
        readonly float chunkR;
        readonly int slotN, max;
        readonly List<Slot> slots = new List<Slot>();
        readonly List<Fly> fly = new List<Fly>();
        float flyAcc;
        public int mat = MAT.SOIL;
        readonly InstSet set;
        readonly List<Matrix4x4> lm = new List<Matrix4x4>();
        readonly List<Color> lc = new List<Color>();

        public BucketFx(Bucket bucket, float chunkR, int slots = 34)
        {
            b = bucket;
            this.chunkR = chunkR;
            slotN = slots;
            max = slotN + 40;
            set = LoadFxUtil.Make(max);
            // Liegeplätze der Brocken auf der sichtbaren (offenen) Seite des Haufens
            var open = bucket.openL;
            while (this.slots.Count < slotN)
            {
                var v = new Vector3(U.Rand() * 2 - 1, U.Rand() * 2 - 1, U.Rand() * 2 - 1);
                float l = v.magnitude;
                if (l > 1 || l < 0.2f) continue;
                v /= l;
                if (Vector3.Dot(v, open) < -0.15f) continue;
                this.slots.Add(new Slot { d = v, k = 0.8f + U.Rand() * 0.25f, sz = 0.6f + U.Rand() * 0.55f, q = LoadFxUtil.RandQuat(), c = U.Rand() });
            }
        }

        // Punkt auf dem aktuellen Haufen (lokal) für Liegeplatz i
        Vector3 SlotPos(int i)
        {
            var sl = slots[i]; var sc = b.contentScale;
            return new Vector3(sl.d.x * sc.x * sl.k, sl.d.y * sc.y * sl.k, sl.d.z * sc.z * sl.k) + b.contentPos;
        }

        // Brocken vom Boden vor der Schneide (Weltkoordinaten) rollt in den Löffel
        public void Launch(float wx, float wy, float wz, float r, int colHex, Quaternion? q = null)
        {
            if (fly.Count >= max - slotN) return;
            var start = LoadFxUtil.ToLocal(b.group, new Vector3(wx, wy, wz));
            fly.Add(new Fly
            {
                s = start, t = 0, dur = 0.32f + U.Rand() * 0.3f, slot = (int)(U.Rand() * slotN) % slotN, r = r,
                col = colHex, q = q ?? LoadFxUtil.RandQuat(), ax = new Vector3(U.Rand() - 0.5f, U.Rand() - 0.5f, U.Rand() - 0.5f).normalized,
            });
        }

        // beim Schneiden: Material vor der Schneide wird sichtbar mitgerissen
        public void OnCut(float vol, int m)
        {
            mat = m;
            flyAcc += vol;
            float step = b.cap * 0.022f;
            int n = 0;
            var T = Game.I.terrain;
            while (flyAcc > step && n < 3)
            {
                flyAcc -= step;
                n++;
                float t = (U.Rand() - 0.5f) * b.width * 0.85f;
                float ahead = 0.12f + U.Rand() * 0.4f;
                float x = b.tip.x + b.side.x * t + b.tipDir.x * ahead;
                float z = b.tip.z + b.side.z * t + b.tipDir.z * ahead;
                float r = chunkR * (0.55f + U.Rand() * 0.6f);
                float y = Mathf.Max(b.tip.y, T.Height(x, z)) + r * 0.4f;
                Launch(x, y, z, r, Clods.PickCol(m));
            }
            if (flyAcc > step * 4) flyAcc = step * 4;
        }

        public void Update(float dt)
        {
            lm.Clear(); lc.Clear();
            // Haufen im Löffel
            float f = U.Clamp(b.load / b.cap, 0, 1.15f);
            int vis = b.contentVisible ? Mathf.Min(slotN, Mathf.RoundToInt(slotN * Mathf.Min(1, f * 1.25f + 0.1f))) : 0;
            if (!Clods.CLOD_COLOR.TryGetValue(b.mat, out var cols)) cols = Clods.CLOD_COLOR[MAT.SOIL];
            float s0 = Mathf.Pow(Mathf.Max(0.05f, f), 1f / 3);
            for (int i = 0; i < vis; i++)
            {
                var sl = slots[i];
                float r = chunkR * sl.sz * (0.7f + 0.3f * s0);
                lm.Add(Matrix4x4.TRS(SlotPos(i), sl.q, new Vector3(r, r * 0.85f, r)));
                lc.Add(FxCol.Lin(cols[(int)(sl.c * cols.Length) % cols.Length]));
            }
            // fliegende Brocken: über die Schneide in den Löffel
            int k = 0;
            for (int i = 0; i < fly.Count; i++)
            {
                var o = fly[i];
                o.t += dt / o.dur;
                if (o.t >= 1) continue;
                fly[k++] = o;
                float t = o.t, u = 1 - t;
                var bp = SlotPos(o.slot);
                // Bezier: Start -> über die Schneide -> Liegeplatz
                var a = b.tipL + b.openL * (0.12f + o.r);
                var p = o.s * (u * u) + a * (2 * u * t) + bp * (t * t);
                o.q = Th.AxisAngle(o.ax, dt * 9) * o.q;
                float r = o.r * (1 - 0.25f * t);
                if (lm.Count < max)
                {
                    lm.Add(Matrix4x4.TRS(p, o.q, new Vector3(r, r * 0.85f, r)));
                    lc.Add(FxCol.Lin(o.col));
                }
            }
            fly.RemoveRange(k, fly.Count - k);
        }

        public void Draw()
        {
            if (lm.Count == 0) return;
            var pm = b.group.localToWorldMatrix;
            set.Clear();
            for (int i = 0; i < lm.Count; i++) set.AddU(pm * Th.M(lm[i]), lc[i]);
            set.Upload();
            set.Draw(FxCol.All);
        }
    }

    // ---------------- Mulde ----------------
    // Höhenfeld im Muldenkoordinatensystem (x quer, z längs, Heck bei z0) und liegende Brocken obenauf.
    public class BedHeap
    {
        class Chunk { public float x, z, r, born; public int col; public Quaternion q; }
        public readonly float W, L, z0, fy;
        readonly int nx, nz;
        readonly float cw, cl, area;
        readonly float[] h;
        public float total;
        bool dirty = true;
        public int mat = MAT.SOIL;
        readonly Transform parent;
        readonly Mesh mesh;
        readonly GameObject surf;
        readonly Material smat;
        readonly Vector3[] verts;
        readonly int maxChunks;
        readonly List<Chunk> chunks = new List<Chunk>();
        readonly InstSet cset;
        float time;
        readonly List<float> ws = new List<float>();
        float[] wt;
        readonly float[] rough;

        public BedHeap(Transform parent, float W, float L, float z0, float floorY, int nx = 8, int nz = 0, int maxChunks = 90)
        {
            this.parent = parent;
            this.W = W; this.L = L; this.z0 = z0; fy = floorY;
            this.nx = nx;
            this.nz = nz > 0 ? nz : Mathf.Max(8, Mathf.RoundToInt(L / 0.3f));
            cw = W / this.nx; cl = L / this.nz;
            area = cw * cl;
            h = new float[this.nx * this.nz];
            // Oberfläche (Unity-Raum: x gespiegelt, Dreiecke umgedreht)
            int NX = this.nx + 1, NZ = this.nz + 1;
            verts = new Vector3[NX * NZ];
            for (int k = 0; k < NZ; k++) for (int i = 0; i < NX; i++) verts[k * NX + i] = new Vector3(-(-W / 2 + i * cw), fy, z0 + k * cl);
            var idx = new List<int>();
            for (int k = 0; k < this.nz; k++) for (int i = 0; i < this.nx; i++)
                {
                    int a = k * NX + i, b = a + 1, c = a + NX, d = c + 1;
                    idx.AddRange(new[] { a, b, c, b, d, c });
                }
            // feste Unebenheit je Ecke: Ladung wirkt klumpig statt glatt
            rough = new float[NX * NZ];
            for (int j = 0; j < rough.Length; j++) rough[j] = (U.Rand() - 0.5f) * 2;
            mesh = new Mesh { name = "Ladung" };
            mesh.MarkDynamic();
            mesh.vertices = verts;
            mesh.SetIndices(idx, MeshTopology.Triangles, 0);
            mesh.RecalculateNormals();
            smat = Mats.Loose(0x5a4030);
            surf = Mats.Obj("Ladung", mesh, smat, parent, true, true);
            surf.SetActive(false);
            this.maxChunks = maxChunks;
            cset = LoadFxUtil.Make(maxChunks);
        }

        // Höhe der Oberfläche über dem Boden (bilinear über Zellmitten)
        public float HeightAt(float x, float z)
        {
            float fx = U.Clamp((x + W / 2) / cw - 0.5f, 0, nx - 1), fz = U.Clamp((z - z0) / cl - 0.5f, 0, nz - 1);
            int i = Mathf.Min(nx - 2, Mathf.FloorToInt(fx)), k = Mathf.Min(nz - 2, Mathf.FloorToInt(fz));
            float tx = fx - i, tz = fz - k;
            float a = h[k * nx + i], b = h[k * nx + i + 1], c = h[(k + 1) * nx + i], d = h[(k + 1) * nx + i + 1];
            return (a * (1 - tx) + b * tx) * (1 - tz) + (c * (1 - tx) + d * tx) * tz;
        }

        // Material landet bei (x, z)
        public void AddAt(float x, float z, float vol, int m)
        {
            mat = m;
            float fx = (x + W / 2) / cw - 0.5f, fz = (z - z0) / cl - 0.5f;
            int ci = Mathf.RoundToInt(fx), ck = Mathf.RoundToInt(fz);
            float wsum = 0;
            ws.Clear();
            for (int dk = -1; dk <= 1; dk++) for (int di = -1; di <= 1; di++)
                {
                    int i = ci + di, k = ck + dk;
                    if (i < 0 || k < 0 || i >= nx || k >= nz) continue;
                    float d2 = (i - fx) * (i - fx) + (k - fz) * (k - fz);
                    float w = Mathf.Exp(-d2 * 1.2f);
                    ws.Add(k * nx + i); ws.Add(w);
                    wsum += w;
                }
            for (int j = 0; j < ws.Count; j += 2) h[(int)ws[j]] += vol * ws[j + 1] / wsum / area;
            total += vol;
            dirty = true;
            // neue Ladung verschüttet Brocken, die dort schon liegen
            for (int j = chunks.Count - 1; j >= 0; j--)
            {
                var c = chunks[j];
                if (time - c.born < 0.6f) continue;
                float dx = c.x - x, dz = c.z - z;
                if (dx * dx + dz * dz < 0.12f && U.Rand() < vol / 0.04f) chunks.RemoveAt(j);
            }
        }

        // Brocken bleibt obenauf liegen
        public void AddChunk(float x, float z, float r, int colHex, Quaternion? q = null)
        {
            if (chunks.Count >= maxChunks) chunks.RemoveAt(0);
            float hw = W / 2 - r * 0.6f;
            chunks.Add(new Chunk { x = U.Clamp(x, -hw, hw), z = U.Clamp(z, z0 + r * 0.6f, z0 + L - r * 0.6f), r = r, col = colHex, q = q ?? LoadFxUtil.RandQuat(), born = time });
        }

        // gleichmäßig aus der Mitte (Verladesilo, Spielstand)
        public void AddSpread(float vol, int m)
        {
            float wsum = 0;
            int N = nx * nz;
            if (wt == null) wt = new float[N];
            for (int k = 0; k < nz; k++) for (int i = 0; i < nx; i++)
                {
                    float u = ((i + 0.5f) / nx - 0.5f) * 2, w = ((k + 0.5f) / nz - 0.5f) * 2;
                    float v = Mathf.Max(0.05f, (1 - u * u * 0.7f) * (1 - w * w * 0.6f));
                    wt[k * nx + i] = v; wsum += v;
                }
            for (int j = 0; j < N; j++) h[j] += vol * wt[j] / wsum / area;
            total += vol;
            mat = m;
            dirty = true;
        }

        // Abkippen: Material verlässt die Mulde am Heck
        public void RemoveRear(float vol)
        {
            float need = vol / area;
            for (int k = 0; k < nz && need > 1e-6f; k++)
                for (int pass = 0; pass < 2 && need > 1e-6f; pass++)
                    for (int i = 0; i < nx && need > 1e-6f; i++)
                    {
                        int j = k * nx + i;
                        float take = Mathf.Min(h[j], pass == 0 ? need / (nx - i) : need);
                        h[j] -= take;
                        need -= take;
                    }
            float got = vol - need * area;
            total = Mathf.Max(0, total - got);
            if (need > 1e-6f) Clear();
            dirty = true;
        }

        public void Clear()
        {
            System.Array.Clear(h, 0, h.Length);
            total = 0;
            chunks.Clear();
            dirty = true;
        }

        // Schüttwinkel: zu steile Stufen rutschen ab (in geneigter Mulde Richtung Heck)
        float Relax(float tilt)
        {
            float ca = Mathf.Cos(tilt), sa = Mathf.Sin(tilt);
            float mx = 0.72f * cw, mz = 0.72f * cl;
            float moved = 0;
            for (int k = 0; k < nz; k++) for (int i = 0; i < nx; i++)
                {
                    int j = k * nx + i;
                    if (i + 1 < nx)
                    {
                        float d = (h[j] - h[j + 1]) * ca;
                        if (Mathf.Abs(d) > mx)
                        {
                            float m = (Mathf.Abs(d) - mx) / ca * 0.35f * Mathf.Sign(d);
                            float t = m > 0 ? Mathf.Min(m, h[j]) : -Mathf.Min(-m, h[j + 1]);
                            h[j] -= t; h[j + 1] += t; moved += Mathf.Abs(t);
                        }
                    }
                    if (k + 1 < nz)
                    {
                        float d = (h[j] - h[j + nx]) * ca - cl * sa;
                        if (Mathf.Abs(d) > mz)
                        {
                            float m = (Mathf.Abs(d) - mz) / ca * 0.35f * Mathf.Sign(d);
                            float t = m > 0 ? Mathf.Min(m, h[j]) : -Mathf.Min(-m, h[j + nx]);
                            h[j] -= t; h[j + nx] += t; moved += Mathf.Abs(t);
                        }
                    }
                }
            return moved;
        }

        // je Bild: an die tatsächliche Ladung angleichen, abrutschen lassen, Darstellung
        public void Update(float dt, float cargo, int m, float tilt, bool dumping)
        {
            time += dt;
            float d = cargo - total;
            if (d > 1e-4f) AddSpread(d, m);
            else if (d < -1e-4f) RemoveRear(-d);
            if (cargo < 0.005f && total > 0) Clear();
            mat = m;
            if (dirty || tilt > 0.05f)
                for (int it = 0; it < 3; it++) if (Relax(tilt) > 1e-5f) dirty = true;
            // Brocken rutschen beim Kippen mit zum Heck
            if (chunks.Count > 0)
            {
                int k = 0;
                for (int j = 0; j < chunks.Count; j++)
                {
                    var c = chunks[j];
                    if (dumping && tilt > 0.3f) c.z -= (tilt - 0.25f) * 2.4f * dt * (0.7f + c.r * 2);
                    if (c.z < z0 + 0.05f || HeightAt(c.x, c.z) < c.r * 0.4f) continue;
                    chunks[k++] = c;
                }
                if (k != chunks.Count) dirty = true;
                chunks.RemoveRange(k, chunks.Count - k);
                if (dumping) dirty = true;
            }
            bool vis = total > 0.01f;
            if (surf.activeSelf != vis) surf.SetActive(vis);
            if (!dirty) return;
            dirty = false;
            // Oberfläche aus Zellhöhen (Ecken = Mittel der angrenzenden Zellen)
            int NX = nx + 1;
            for (int k = 0; k <= nz; k++) for (int i = 0; i <= nx; i++)
                {
                    float s = 0; int c = 0;
                    for (int dk = -1; dk <= 0; dk++) for (int di = -1; di <= 0; di++)
                        {
                            int ii = i + di, kk = k + dk;
                            if (ii < 0 || kk < 0 || ii >= nx || kk >= nz) continue;
                            s += h[kk * nx + ii]; c++;
                        }
                    float hv = s / c;
                    verts[k * NX + i].y = fy + (hv > 0.004f ? hv + rough[k * NX + i] * Mathf.Min(hv * 0.35f, 0.07f) : -0.03f);
                }
            mesh.vertices = verts;
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            Mats.SetColor(smat, U.Col(m >= 0 && m < MAT.Hex.Length ? MAT.Hex[m] : 0x5a4030));
            Mats.SetLooseKind(smat, m == MAT.GRAVEL || m == MAT.MILLINGS);
        }

        // Brocken auf der Oberfläche (je Bild, folgen der Mulde)
        public void Draw()
        {
            if (chunks.Count == 0) return;
            var pm = parent.localToWorldMatrix;
            cset.Clear();
            foreach (var c in chunks)
            {
                var p = new Vector3(c.x, fy + HeightAt(c.x, c.z) + c.r * 0.3f, c.z);
                cset.AddU(pm * Th.M(Matrix4x4.TRS(p, c.q, new Vector3(c.r, c.r * 0.82f, c.r))), FxCol.Lin(c.col));
            }
            cset.Upload();
            cset.Draw(FxCol.All);
        }
    }

    // ---------------- Erdstrom beim Ausschütten ----------------
    // Band aus losem Material: an der Kante werden Scheiben ausgegeben, die frei fallen; das Netz verbindet sie
    // zu einem Strom mit rautenförmigem Querschnitt, der beim Fallen schneller und damit dünner wird.
    public class PourStream
    {
        class Sl { public Vector3 p, v, s; public float w, th, age, land, tear, dtE; public bool cut, landed; }
        const int MAX = 64;
        readonly List<Sl> sl = new List<Sl>();
        readonly Mesh mesh;
        readonly GameObject go;
        readonly Material mat;
        readonly Vector3[] vv = new Vector3[MAX * 4], nn = new Vector3[MAX * 4];
        readonly int[] tri = new int[(MAX - 1) * 24];
        readonly float[] tap = new float[MAX];
        readonly object owner;
        bool on, wasOn;
        Vector3 eC, eS, eV; float eW, eTh, ph;
        int curMat = -1;

        public PourStream(object owner)
        {
            this.owner = owner;
            mat = Mats.Loose(0x5a4030);
            mat.SetFloat("_Cull", 0);
            mesh = new Mesh { name = "Erdstrom" };
            mesh.MarkDynamic();
            mesh.vertices = vv;
            mesh.normals = nn;
            mesh.triangles = tri;
            go = Mats.Obj("Erdstrom", mesh, mat, null, true, true);
            go.SetActive(false);
        }

        // je Bild beim Ausschütten: Kantenmitte, halbe Kante (Vektor), Startgeschwindigkeit, Volumenstrom (m³/s) und Bezugswert
        public void Emit(Vector3 c, Vector3 halfSide, Vector3 v0, float flow, float flowRef, float thick, int m)
        {
            if (flow <= 0) return;
            float f = Mathf.Sqrt(U.Clamp(flow / flowRef, 0, 1.5f));
            // bloßes Rieseln: nur Krümel, kein zusammenhängender Strom
            if (f < 0.15f) return;
            on = true;
            eC = c; eS = halfSide; eV = v0;
            eW = U.Clamp(f, 0.15f, 1.1f);
            eTh = thick * U.Clamp(f, 0.2f, 1.2f);
            if (m != curMat)
            {
                curMat = m;
                Mats.SetColor(mat, U.Col(m >= 0 && m < MAT.Hex.Length ? MAT.Hex[m] : 0x5a4030));
                Mats.SetLooseKind(mat, m == MAT.GRAVEL || m == MAT.MILLINGS);
            }
        }

        // Landepunkt: Mulde eines Kippers (nicht der eigenen) oder Gelände
        bool Lands(Vector3 p, out float y)
        {
            var W = Game.I;
            foreach (var c in W.catchers)
                if (c != owner && c is DumpTruck d && d.BedTop(p, out y)) return true;
            y = W.terrain.Height(p.x, p.z);
            return p.y <= y;
        }

        public void Update(float dt)
        {
            if (on)
            {
                if (sl.Count >= MAX) { sl.RemoveAt(0); if (sl.Count > 0) sl[0].cut = true; }
                // weiche Schwankung von Breite, Dicke und Lage (keine Zufallssprünge von Scheibe zu Scheibe)
                ph += dt;
                float jw = 1 + 0.12f * Mathf.Sin(ph * 6.3f) + 0.07f * Mathf.Sin(ph * 14.1f + 1.3f);
                float jt = 1 + 0.18f * Mathf.Sin(ph * 8.7f + 0.4f) + 0.1f * Mathf.Sin(ph * 19.3f);
                float js = 0.06f * Mathf.Sin(ph * 5.1f + 2.0f);
                // so lange hält der Strom zusammen, bevor er von unten her in Klumpen zerreißt (dicker Strom länger)
                float tear = (0.1f + 0.24f * eW) * (0.8f + 0.2f * Mathf.Sin(ph * 3.7f) + 0.12f * Mathf.Sin(ph * 9.1f + 1)) + U.Rand() * 0.03f;
                sl.Add(new Sl { p = eC + eS * js, v = eV, s = eS, w = eW * jw, th = eTh * jt, cut = !wasOn, tear = tear, dtE = Mathf.Max(dt, 1e-3f) });
            }
            wasOn = on;
            on = false;
            int n = 0;
            bool cutNext = false;
            for (int i = 0; i < sl.Count; i++)
            {
                var o = sl[i];
                o.age += dt;
                if (o.landed) o.land += dt;
                else
                {
                    o.v.y -= 9.81f * dt;
                    o.p += o.v * dt;
                    if (Lands(o.p, out float gy)) { o.landed = true; o.p.y = gy + 0.02f; }
                }
                if (o.age > 3 || o.land > 0.12f) { cutNext = true; continue; }
                if (cutNext) { o.cut = true; cutNext = false; }
                // nur das untere Ende eines Stromstücks reißt ab und fällt als Klumpen weiter
                if (o.cut && (o.age > o.tear || o.landed))
                {
                    if (!o.landed) Clumps(o);
                    cutNext = true;
                    continue;
                }
                sl[n++] = o;
            }
            sl.RemoveRange(n, sl.Count - n);
            bool vis = sl.Count >= 2;
            if (go.activeSelf != vis) go.SetActive(vis);
            if (!vis) return;
            // Enden laufen spitz zu (unten Abriss, oben Ende des Gusses) statt glatt abgeschnitten
            int rk = 0;
            for (int i = 0; i < n; i++) { rk = sl[i].cut ? 0 : rk + 1; tap[i] = Tap(rk); }
            rk = wasOn ? 9 : 0;
            for (int i = n - 1; i >= 0; i--)
            {
                if (i < n - 1) rk = sl[i + 1].cut ? 0 : rk + 1;
                tap[i] = Mathf.Min(tap[i], Tap(rk));
            }
            // Querschnitt: Raute aus Kantenrichtung und Dicke quer zur Fallrichtung
            for (int i = 0; i < n; i++)
            {
                var o = sl[i];
                float sp = o.v.magnitude, v0 = eV.magnitude + 0.8f;
                float k = U.Clamp(v0 / (sp + 0.8f), 0.35f, 1);
                var dir = sp > 0.01f ? o.v / sp : Vector3.down;
                // unten schmaler: der Strom zieht sich beim Fallen zusammen
                float fall = 1 - 0.35f * U.Clamp((o.age - 0.1f) / 0.4f, 0, 1);
                var side = o.s * (o.w * fall * tap[i] * (0.7f + 0.3f * Mathf.Sqrt(k)));
                var nrm = Vector3.Cross(side, dir);
                float nl = nrm.magnitude;
                nrm = nl > 1e-5f ? nrm / nl : Vector3.forward;
                var th = nrm * (o.th * Mathf.Max(0.45f, k) * (0.4f + 0.6f * tap[i]));
                int b = i * 4;
                vv[b] = Th.P(o.p + side); vv[b + 1] = Th.P(o.p + th); vv[b + 2] = Th.P(o.p - side); vv[b + 3] = Th.P(o.p - th);
                var sn = side.sqrMagnitude > 1e-8f ? side.normalized : Vector3.right;
                nn[b] = Th.P(sn); nn[b + 1] = Th.P(nrm); nn[b + 2] = Th.P(-sn); nn[b + 3] = Th.P(-nrm);
            }
            for (int i = n * 4; i < vv.Length; i++) { vv[i] = vv[0]; nn[i] = Vector3.up; }
            int t = 0;
            for (int i = 0; i + 1 < n; i++)
            {
                if (sl[i + 1].cut) continue;
                int a0 = i * 4, a1 = a0 + 4;
                for (int q = 0; q < 4; q++)
                {
                    int a = a0 + q, b = a0 + (q + 1) % 4, c = a1 + q, d = a1 + (q + 1) % 4;
                    tri[t++] = a; tri[t++] = c; tri[t++] = b;
                    tri[t++] = b; tri[t++] = c; tri[t++] = d;
                }
            }
            for (int i = t; i < tri.Length; i++) tri[i] = 0;
            mesh.vertices = vv;
            mesh.normals = nn;
            mesh.triangles = tri;
            mesh.RecalculateBounds();
        }

        static float Tap(int r) => r == 0 ? 0.15f : r == 1 ? 0.5f : r == 2 ? 0.8f : 1;

        // abgerissenes Stück: einige Klumpen (nur fürs Auge, das Volumen tragen die Krümel) fliegen mit dem Strom weiter
        void Clumps(Sl o)
        {
            var W = Game.I;
            if (W.soil == null) return;
            float want = o.dtE * 75 * U.Clamp(o.w, 0.2f, 1.2f);
            int cnt = (int)want + (U.Rand() < want - (int)want ? 1 : 0);
            float sp = o.v.magnitude;
            var dir = sp > 0.01f ? o.v / sp : Vector3.down;
            var sd = o.s.sqrMagnitude > 1e-8f ? o.s.normalized : Vector3.right;
            var nrm = Vector3.Cross(sd, dir);
            if (nrm.sqrMagnitude < 1e-6f) nrm = Vector3.forward; else nrm.Normalize();
            float sz0 = 0.07f + 0.1f * Mathf.Sqrt(U.Clamp(o.w, 0, 1.2f));
            for (int c = 0; c < cnt; c++)
            {
                float a = U.Rand() * 2 - 1, b = U.Rand() * 2 - 1;
                var p = o.p + o.s * (o.w * 0.85f * a) + nrm * (o.th * 0.5f * b);
                var v = o.v + sd * (a * 0.35f + (U.Rand() - 0.5f) * 0.4f) + nrm * ((U.Rand() - 0.5f) * 0.5f) + Vector3.up * ((U.Rand() - 0.5f) * 0.5f);
                W.soil.Spawn(p.x, p.y, p.z, v.x, v.y, v.z, 0, curMat < 0 ? MAT.SOIL : curMat, sz0 * (0.55f + U.Rand() * 0.9f));
            }
        }
    }
}
