// Geometrie-Baukasten wie three.js r128 (BoxGeometry, CylinderGeometry, ConeGeometry, SphereGeometry,
// IcosahedronGeometry, PlaneGeometry): gleiche Eckpunkte, Normalen, UVs und Dreiecksreihenfolge.
// Gebaut wird in Browser-Koordinaten; erst ToMesh() spiegelt nach Unity (x negiert, Dreiecke umgedreht).
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Bau
{
    public class Geo
    {
        public List<Vector3> p = new List<Vector3>();
        public List<Vector3> n = new List<Vector3>();
        public List<Vector2> uv = new List<Vector2>();
        public List<Color> c; // optional: Vertexfarben (linear)
        public List<int> idx; // null = jedes Dreieck hat eigene Eckpunkte
        public List<int> groups; // optional: Start-Index je Material (wie geometry.groups), Länge = Anzahl Gruppen

        public int Count => p.Count;

        // ---------- Grundformen ----------
        public static Geo Box(float w, float h, float d, int ws = 1, int hs = 1, int ds = 1)
        {
            var g = new Geo { idx = new List<int>(), groups = new List<int>() };
            void Plane(int u, int v, int wAx, float udir, float vdir, float width, float height, float depth, int gx, int gy)
            {
                float sw = width / gx, sh = height / gy;
                float wh = width / 2, hh = height / 2, dh = depth / 2;
                int gx1 = gx + 1;
                int start = g.p.Count;
                g.groups.Add(g.idx.Count);
                for (int iy = 0; iy <= gy; iy++)
                {
                    float y = iy * sh - hh;
                    for (int ix = 0; ix <= gx; ix++)
                    {
                        float x = ix * sw - wh;
                        var vec = new Vector3();
                        vec[u] = x * udir; vec[v] = y * vdir; vec[wAx] = dh;
                        g.p.Add(vec);
                        var nn = new Vector3();
                        nn[wAx] = depth > 0 ? 1 : -1;
                        g.n.Add(nn);
                        g.uv.Add(new Vector2((float)ix / gx, 1 - (float)iy / gy));
                    }
                }
                for (int iy = 0; iy < gy; iy++)
                    for (int ix = 0; ix < gx; ix++)
                    {
                        int a = start + ix + gx1 * iy, b = start + ix + gx1 * (iy + 1), c = start + ix + 1 + gx1 * (iy + 1), dd = start + ix + 1 + gx1 * iy;
                        g.idx.Add(a); g.idx.Add(b); g.idx.Add(dd);
                        g.idx.Add(b); g.idx.Add(c); g.idx.Add(dd);
                    }
            }
            Plane(2, 1, 0, -1, -1, d, h, w, ds, hs);  // px
            Plane(2, 1, 0, 1, -1, d, h, -w, ds, hs);  // nx
            Plane(0, 2, 1, 1, 1, w, d, h, ws, ds);    // py
            Plane(0, 2, 1, 1, -1, w, d, -h, ws, ds);  // ny
            Plane(0, 1, 2, 1, -1, w, h, d, ws, hs);   // pz
            Plane(0, 1, 2, -1, -1, w, h, -d, ws, hs); // nz
            return g;
        }

        public static Geo Cylinder(float rTop, float rBot, float height, int radial = 8, int hseg = 1, bool open = false, float th0 = 0, float thLen = Mathf.PI * 2)
        {
            var g = new Geo { idx = new List<int>(), groups = new List<int>() };
            float hh = height / 2;
            var grid = new int[hseg + 1][];
            float slope = (rBot - rTop) / height;
            g.groups.Add(0);
            for (int y = 0; y <= hseg; y++)
            {
                grid[y] = new int[radial + 1];
                float v = (float)y / hseg;
                float r = v * (rBot - rTop) + rTop;
                for (int x = 0; x <= radial; x++)
                {
                    float u = (float)x / radial;
                    float th = u * thLen + th0;
                    float s = Mathf.Sin(th), co = Mathf.Cos(th);
                    g.p.Add(new Vector3(r * s, -v * height + hh, r * co));
                    g.n.Add(new Vector3(s, slope, co).normalized);
                    g.uv.Add(new Vector2(u, 1 - v));
                    grid[y][x] = g.p.Count - 1;
                }
            }
            for (int x = 0; x < radial; x++)
                for (int y = 0; y < hseg; y++)
                {
                    int a = grid[y][x], b = grid[y + 1][x], c = grid[y + 1][x + 1], d = grid[y][x + 1];
                    g.idx.Add(a); g.idx.Add(b); g.idx.Add(d);
                    g.idx.Add(b); g.idx.Add(c); g.idx.Add(d);
                }
            void Cap(bool top)
            {
                g.groups.Add(g.idx.Count);
                float r = top ? rTop : rBot, sign = top ? 1 : -1;
                int cs = g.p.Count;
                for (int x = 1; x <= radial; x++)
                {
                    g.p.Add(new Vector3(0, hh * sign, 0));
                    g.n.Add(new Vector3(0, sign, 0));
                    g.uv.Add(new Vector2(0.5f, 0.5f));
                }
                int ce = g.p.Count;
                for (int x = 0; x <= radial; x++)
                {
                    float u = (float)x / radial;
                    float th = u * thLen + th0;
                    float co = Mathf.Cos(th), s = Mathf.Sin(th);
                    g.p.Add(new Vector3(r * s, hh * sign, r * co));
                    g.n.Add(new Vector3(0, sign, 0));
                    g.uv.Add(new Vector2(co * 0.5f + 0.5f, s * 0.5f * sign + 0.5f));
                }
                for (int x = 0; x < radial; x++)
                {
                    int c = cs + x, i = ce + x;
                    if (top) { g.idx.Add(i); g.idx.Add(i + 1); g.idx.Add(c); }
                    else { g.idx.Add(i + 1); g.idx.Add(i); g.idx.Add(c); }
                }
            }
            if (!open)
            {
                if (rTop > 0) Cap(true);
                if (rBot > 0) Cap(false);
            }
            return g;
        }

        public static Geo Cone(float r, float h, int radial = 8, int hseg = 1, bool open = false, float th0 = 0, float thLen = Mathf.PI * 2)
            => Cylinder(0, r, h, radial, hseg, open, th0, thLen);

        public static Geo Sphere(float r = 1, int ws = 8, int hs = 6, float ph0 = 0, float phLen = Mathf.PI * 2, float th0 = 0, float thLen = Mathf.PI)
        {
            ws = Math.Max(3, ws); hs = Math.Max(2, hs);
            float thEnd = Mathf.Min(th0 + thLen, Mathf.PI);
            var g = new Geo { idx = new List<int>() };
            var grid = new int[hs + 1][];
            for (int iy = 0; iy <= hs; iy++)
            {
                grid[iy] = new int[ws + 1];
                float v = (float)iy / hs;
                float uOff = 0;
                if (iy == 0 && th0 == 0) uOff = 0.5f / ws;
                else if (iy == hs && thEnd == Mathf.PI) uOff = -0.5f / ws;
                for (int ix = 0; ix <= ws; ix++)
                {
                    float u = (float)ix / ws;
                    var vt = new Vector3(
                        -r * Mathf.Cos(ph0 + u * phLen) * Mathf.Sin(th0 + v * thLen),
                        r * Mathf.Cos(th0 + v * thLen),
                        r * Mathf.Sin(ph0 + u * phLen) * Mathf.Sin(th0 + v * thLen));
                    g.p.Add(vt);
                    g.n.Add(vt.normalized);
                    g.uv.Add(new Vector2(u + uOff, 1 - v));
                    grid[iy][ix] = g.p.Count - 1;
                }
            }
            for (int iy = 0; iy < hs; iy++)
                for (int ix = 0; ix < ws; ix++)
                {
                    int a = grid[iy][ix + 1], b = grid[iy][ix], c = grid[iy + 1][ix], d = grid[iy + 1][ix + 1];
                    if (iy != 0 || th0 > 0) { g.idx.Add(a); g.idx.Add(b); g.idx.Add(d); }
                    if (iy != hs - 1 || thEnd < Mathf.PI) { g.idx.Add(b); g.idx.Add(c); g.idx.Add(d); }
                }
            return g;
        }

        // Polyeder (nur Detailstufe 0 und 1): flache Normalen bei 0, glatte bei > 0 – wie three.js
        static Geo Polyhedron(float[] verts, int[] ind, float radius, int detail)
        {
            var g = new Geo();
            var V = new List<Vector3>();
            for (int i = 0; i < verts.Length; i += 3) V.Add(new Vector3(verts[i], verts[i + 1], verts[i + 2]));
            for (int f = 0; f < ind.Length; f += 3)
            {
                Vector3 a = V[ind[f]], b = V[ind[f + 1]], c = V[ind[f + 2]];
                int cols = detail + 1;
                var v = new List<Vector3>[cols + 1];
                for (int i = 0; i <= cols; i++)
                {
                    v[i] = new List<Vector3>();
                    var aj = Vector3.Lerp(a, c, (float)i / cols);
                    var bj = Vector3.Lerp(b, c, (float)i / cols);
                    int rows = cols - i;
                    for (int j = 0; j <= rows; j++)
                    {
                        if (j == 0 && i == cols) v[i].Add(aj);
                        else v[i].Add(Vector3.Lerp(aj, bj, (float)j / rows));
                    }
                }
                for (int i = 0; i < cols; i++)
                    for (int j = 0; j < 2 * (cols - i) - 1; j++)
                    {
                        int k = j / 2;
                        if (j % 2 == 0) { g.p.Add(v[i][k + 1]); g.p.Add(v[i + 1][k]); g.p.Add(v[i][k]); }
                        else { g.p.Add(v[i][k + 1]); g.p.Add(v[i + 1][k + 1]); g.p.Add(v[i + 1][k]); }
                    }
            }
            for (int i = 0; i < g.p.Count; i++)
            {
                g.p[i] = g.p[i].normalized * radius;
                g.uv.Add(Vector2.zero);
            }
            if (detail == 0) g.ComputeNormals();
            else foreach (var q in g.p) g.n.Add(q.normalized);
            return g;
        }
        public static Geo Icosahedron(float radius = 1, int detail = 0)
        {
            float t = (1 + Mathf.Sqrt(5)) / 2;
            var vt = new float[] { -1, t, 0, 1, t, 0, -1, -t, 0, 1, -t, 0, 0, -1, t, 0, 1, t, 0, -1, -t, 0, 1, -t, t, 0, -1, t, 0, 1, -t, 0, -1, -t, 0, 1 };
            var ix = new[] { 0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11, 1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8, 3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9, 4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1 };
            return Polyhedron(vt, ix, radius, detail);
        }
        public static Geo Dodecahedron(float radius = 1, int detail = 0)
        {
            float t = (1 + Mathf.Sqrt(5)) / 2, r = 1 / t;
            var vt = new float[] { -1, -1, -1, -1, -1, 1, -1, 1, -1, -1, 1, 1, 1, -1, -1, 1, -1, 1, 1, 1, -1, 1, 1, 1,
                0, -r, -t, 0, -r, t, 0, r, -t, 0, r, t, -r, -t, 0, -r, t, 0, r, -t, 0, r, t, 0, -t, 0, -r, t, 0, -r, -t, 0, r, t, 0, r };
            var ix = new[] { 3, 11, 7, 3, 7, 15, 3, 15, 13, 7, 19, 17, 7, 17, 6, 7, 6, 15, 17, 4, 8, 17, 8, 10, 17, 10, 6, 8, 0, 16, 8, 16, 2, 8, 2, 10,
                0, 12, 1, 0, 1, 18, 0, 18, 16, 6, 10, 2, 6, 2, 13, 6, 13, 15, 2, 16, 18, 2, 18, 3, 2, 3, 13, 18, 1, 9, 18, 9, 11, 18, 11, 3,
                4, 14, 12, 4, 12, 0, 4, 0, 8, 11, 9, 5, 11, 5, 19, 11, 19, 7, 19, 5, 14, 19, 14, 4, 19, 4, 17, 1, 12, 14, 1, 14, 5, 1, 5, 9 };
            return Polyhedron(vt, ix, radius, detail);
        }

        public static Geo Octahedron(float radius = 1, int detail = 0)
        {
            var vt = new float[] { 1, 0, 0, -1, 0, 0, 0, 1, 0, 0, -1, 0, 0, 0, 1, 0, 0, -1 };
            var ix = new[] { 0, 2, 4, 0, 4, 3, 0, 3, 5, 0, 5, 2, 1, 2, 5, 1, 5, 3, 1, 3, 4, 1, 4, 2 };
            return Polyhedron(vt, ix, radius, detail);
        }

        public static Geo Plane(float w, float h, int ws = 1, int hs = 1)
        {
            var g = new Geo { idx = new List<int>() };
            float wh = w / 2, hh = h / 2, sw = w / ws, sh = h / hs;
            for (int iy = 0; iy <= hs; iy++)
            {
                float y = iy * sh - hh;
                for (int ix = 0; ix <= ws; ix++)
                {
                    g.p.Add(new Vector3(ix * sw - wh, -y, 0));
                    g.n.Add(new Vector3(0, 0, 1));
                    g.uv.Add(new Vector2((float)ix / ws, 1 - (float)iy / hs));
                }
            }
            for (int iy = 0; iy < hs; iy++)
                for (int ix = 0; ix < ws; ix++)
                {
                    int a = ix + (ws + 1) * iy, b = ix + (ws + 1) * (iy + 1), c = ix + 1 + (ws + 1) * (iy + 1), d = ix + 1 + (ws + 1) * iy;
                    g.idx.Add(a); g.idx.Add(b); g.idx.Add(d);
                    g.idx.Add(b); g.idx.Add(c); g.idx.Add(d);
                }
            return g;
        }

        // ---------- Umformen (wie BufferGeometry.applyMatrix4) ----------
        public Geo Apply(Matrix4x4 m)
        {
            var nm = m.inverse.transpose;
            for (int i = 0; i < p.Count; i++)
            {
                p[i] = m.MultiplyPoint3x4(p[i]);
                if (i < n.Count) n[i] = nm.MultiplyVector(n[i]).normalized;
            }
            return this;
        }
        public Geo Translate(float x, float y, float z) { for (int i = 0; i < p.Count; i++) p[i] += new Vector3(x, y, z); return this; }
        public Geo Scale(float x, float y, float z) => Apply(Matrix4x4.Scale(new Vector3(x, y, z)));
        public Geo RotateX(float a) => Apply(Matrix4x4.Rotate(Th.AxisAngle(Vector3.right, a)));
        public Geo RotateY(float a) => Apply(Matrix4x4.Rotate(Th.AxisAngle(Vector3.up, a)));
        public Geo RotateZ(float a) => Apply(Matrix4x4.Rotate(Th.AxisAngle(Vector3.forward, a)));
        // Zusammensetzen wie Matrix4.compose (Position, Drehung, Größe) im Browser-Raum
        public static Matrix4x4 Compose(Vector3 pos, Quaternion q, Vector3 s) => Matrix4x4.TRS(pos, q, s);

        public Geo Clone()
        {
            var g = new Geo { p = new List<Vector3>(p), n = new List<Vector3>(n), uv = new List<Vector2>(uv) };
            if (c != null) g.c = new List<Color>(c);
            if (idx != null) g.idx = new List<int>(idx);
            if (groups != null) g.groups = new List<int>(groups);
            return g;
        }
        // Alle Eckpunkte in einer Farbe (für zusammengefasste Netze mit Vertexfarben)
        public Geo Paint(Color col)
        {
            c = new List<Color>(p.Count);
            for (int i = 0; i < p.Count; i++) c.Add(col);
            return this;
        }
        // Indizes auflösen (wie toNonIndexed)
        public Geo NonIndexed()
        {
            if (idx == null) return this;
            var g = new Geo();
            if (c != null) g.c = new List<Color>();
            foreach (int i in idx)
            {
                g.p.Add(p[i]); g.n.Add(n[i]); g.uv.Add(i < uv.Count ? uv[i] : Vector2.zero);
                if (c != null) g.c.Add(c[i]);
            }
            return g;
        }

        // Normalen wie computeVertexNormals: mit Index flächengewichtet gemittelt, ohne Index flach
        public Geo ComputeNormals()
        {
            n = new List<Vector3>(new Vector3[p.Count]);
            int tri = idx != null ? idx.Count : p.Count;
            for (int t = 0; t < tri; t += 3)
            {
                int a = idx != null ? idx[t] : t, b = idx != null ? idx[t + 1] : t + 1, cc = idx != null ? idx[t + 2] : t + 2;
                var fn = Vector3.Cross(p[cc] - p[b], p[a] - p[b]);
                n[a] += fn; n[b] += fn; n[cc] += fn;
            }
            for (int i = 0; i < n.Count; i++) n[i] = n[i].normalized;
            return this;
        }

        // Mehrere Formen zu einer (wie mergeGeometries in models.js): fehlende Vertexfarben werden weiß
        public static Geo Merge(IList<Geo> list)
        {
            var g = new Geo { idx = new List<int>() };
            bool col = false;
            foreach (var s in list) if (s.c != null) col = true;
            if (col) g.c = new List<Color>();
            foreach (var s in list)
            {
                int o = g.p.Count;
                g.p.AddRange(s.p);
                g.n.AddRange(s.n);
                for (int i = 0; i < s.p.Count; i++) g.uv.Add(i < s.uv.Count ? s.uv[i] : Vector2.zero);
                if (col)
                {
                    if (s.c != null) g.c.AddRange(s.c);
                    else for (int i = 0; i < s.p.Count; i++) g.c.Add(Color.white);
                }
                if (s.idx != null) foreach (int i in s.idx) g.idx.Add(o + i);
                else for (int i = 0; i < s.p.Count; i++) g.idx.Add(o + i);
            }
            return g;
        }

        // Eckpunkte mit gleicher Lage (auf 1 mm) erkennen: Schlüssel wie toFixed(3) in der Browser-Fassung
        public static long PosKey(Vector3 v)
        {
            long X = (long)Math.Round(v.x * 1000.0), Y = (long)Math.Round(v.y * 1000.0), Z = (long)Math.Round(v.z * 1000.0);
            return (X * 73856093L) ^ (Y * 19349663L) ^ (Z * 83492791L);
        }

        // Unity-Netz: x gespiegelt, Dreiecke umgedreht, damit Vorderseiten und Licht stimmen
        public Mesh ToMesh(string name = "Form", bool split = false)
        {
            var m = new Mesh { name = name };
            int cnt = p.Count;
            if (cnt > 65535) m.indexFormat = IndexFormat.UInt32;
            var P = new Vector3[cnt]; var N = new Vector3[cnt];
            for (int i = 0; i < cnt; i++)
            {
                P[i] = new Vector3(-p[i].x, p[i].y, p[i].z);
                var q = i < n.Count ? n[i] : Vector3.up;
                N[i] = new Vector3(-q.x, q.y, q.z);
            }
            m.vertices = P;
            m.normals = N;
            if (uv.Count == cnt) m.uv = uv.ToArray();
            if (c != null && c.Count == cnt) m.colors = c.ToArray();
            int[] I;
            if (idx != null) I = idx.ToArray();
            else { I = new int[cnt]; for (int i = 0; i < cnt; i++) I[i] = i; }
            for (int t = 0; t + 2 < I.Length; t += 3) { int s = I[t + 1]; I[t + 1] = I[t + 2]; I[t + 2] = s; }
            if (split && groups != null && groups.Count > 1)
            {
                m.subMeshCount = groups.Count;
                for (int gi = 0; gi < groups.Count; gi++)
                {
                    int s0 = groups[gi], s1 = gi + 1 < groups.Count ? groups[gi + 1] : I.Length;
                    var sub = new int[s1 - s0];
                    Array.Copy(I, s0, sub, 0, sub.Length);
                    m.SetTriangles(sub, gi, false);
                }
            }
            else m.triangles = I;
            m.RecalculateBounds();
            return m;
        }
    }
}
