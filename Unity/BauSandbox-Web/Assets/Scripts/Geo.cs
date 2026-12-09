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

        // Ring (wie TorusGeometry): in der xy-Ebene um die z-Achse
        public static Geo Torus(float radius, float tube, int radialSeg, int tubularSeg, float arc = Mathf.PI * 2)
        {
            var g = new Geo { idx = new List<int>() };
            for (int j = 0; j <= radialSeg; j++)
                for (int i = 0; i <= tubularSeg; i++)
                {
                    float u = (float)i / tubularSeg * arc, v = (float)j / radialSeg * Mathf.PI * 2;
                    var p = new Vector3((radius + tube * Mathf.Cos(v)) * Mathf.Cos(u), (radius + tube * Mathf.Cos(v)) * Mathf.Sin(u), tube * Mathf.Sin(v));
                    var c = new Vector3(radius * Mathf.Cos(u), radius * Mathf.Sin(u), 0);
                    g.p.Add(p);
                    g.n.Add((p - c).normalized);
                    g.uv.Add(new Vector2((float)i / tubularSeg, (float)j / radialSeg));
                }
            for (int j = 1; j <= radialSeg; j++)
                for (int i = 1; i <= tubularSeg; i++)
                {
                    int a = (tubularSeg + 1) * j + i - 1, b = (tubularSeg + 1) * (j - 1) + i - 1, c = (tubularSeg + 1) * (j - 1) + i, d = (tubularSeg + 1) * j + i;
                    g.idx.Add(a); g.idx.Add(b); g.idx.Add(d);
                    g.idx.Add(b); g.idx.Add(c); g.idx.Add(d);
                }
            return g;
        }

        // Umriss in der xy-Ebene (wie THREE.Shape): Geraden und quadratische Kurven
        public class Shape
        {
            public readonly List<Vector2> pts = new List<Vector2>();
            readonly int div;
            public Shape(int curveSegments = 12) { div = curveSegments; }
            public Shape MoveTo(float x, float y) { pts.Add(new Vector2(x, y)); return this; }
            public Shape LineTo(float x, float y) { pts.Add(new Vector2(x, y)); return this; }
            public Shape QuadTo(float cx, float cy, float x, float y)
            {
                var p0 = pts[pts.Count - 1];
                for (int i = 1; i <= div; i++)
                {
                    float t = (float)i / div, u = 1 - t;
                    pts.Add(new Vector2(u * u * p0.x + 2 * u * t * cx + t * t * x, u * u * p0.y + 2 * u * t * cy + t * t * y));
                }
                return this;
            }
        }

        // Profil entlang z von 0 bis depth extrudieren (wie ExtrudeGeometry ohne Fase), flach schattiert
        public static Geo Extrude(IList<Vector2> shape, float depth)
        {
            var pts = new List<Vector2>(shape);
            if (pts.Count > 2 && (pts[0] - pts[pts.Count - 1]).sqrMagnitude < 1e-10f) pts.RemoveAt(pts.Count - 1);
            // gleiche aufeinanderfolgende Punkte entfernen
            for (int i = pts.Count - 1; i > 0; i--) if ((pts[i] - pts[i - 1]).sqrMagnitude < 1e-12f) pts.RemoveAt(i);
            float area = 0;
            for (int i = 0; i < pts.Count; i++) { var a = pts[i]; var b = pts[(i + 1) % pts.Count]; area += a.x * b.y - b.x * a.y; }
            if (area < 0) pts.Reverse(); // gegen den Uhrzeigersinn
            var tris = Triangulate(pts);
            var g = new Geo();
            void Tri(Vector3 a, Vector3 b, Vector3 c) { g.p.Add(a); g.p.Add(b); g.p.Add(c); g.uv.Add(Vector2.zero); g.uv.Add(Vector2.zero); g.uv.Add(Vector2.zero); }
            Vector3 P(Vector2 v, float z) => new Vector3(v.x, v.y, z);
            for (int t = 0; t < tris.Count; t += 3)
            {
                var a = pts[tris[t]]; var b = pts[tris[t + 1]]; var c = pts[tris[t + 2]];
                Tri(P(c, 0), P(b, 0), P(a, 0));          // Boden (z = 0), nach -z
                Tri(P(a, depth), P(b, depth), P(c, depth)); // Deckel (z = depth), nach +z
            }
            for (int i = 0; i < pts.Count; i++)
            {
                var a = pts[i]; var b = pts[(i + 1) % pts.Count];
                Tri(P(a, 0), P(b, 0), P(b, depth));
                Tri(P(a, 0), P(b, depth), P(a, depth));
            }
            return g.ComputeNormals();
        }

        // Ohrenschneiden für ein einfaches Vieleck (gegen den Uhrzeigersinn), Dreiecke ebenfalls gegen den Uhrzeigersinn
        static List<int> Triangulate(List<Vector2> pts)
        {
            var res = new List<int>();
            var V = new List<int>();
            for (int i = 0; i < pts.Count; i++) V.Add(i);
            float Cross(Vector2 o, Vector2 a, Vector2 b) => (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
            bool Inside(Vector2 p, Vector2 a, Vector2 b, Vector2 c) => Cross(a, b, p) >= 0 && Cross(b, c, p) >= 0 && Cross(c, a, p) >= 0;
            int guard = 0;
            while (V.Count > 3 && guard++ < 10000)
            {
                bool cut = false;
                for (int k = 0; k < V.Count; k++)
                {
                    int i0 = V[(k + V.Count - 1) % V.Count], i1 = V[k], i2 = V[(k + 1) % V.Count];
                    var a = pts[i0]; var b = pts[i1]; var c = pts[i2];
                    if (Cross(a, b, c) <= 1e-9f) continue; // nach innen gerichtete Ecke
                    bool ear = true;
                    foreach (int j in V)
                    {
                        if (j == i0 || j == i1 || j == i2) continue;
                        var pj = pts[j];
                        // doppelte Punkte (Brücken zu Löchern) liegen auf den Ecken und zählen nicht
                        if ((pj - a).sqrMagnitude < 1e-12f || (pj - b).sqrMagnitude < 1e-12f || (pj - c).sqrMagnitude < 1e-12f) continue;
                        if (Inside(pj, a, b, c)) { ear = false; break; }
                    }
                    if (!ear) continue;
                    res.Add(i0); res.Add(i1); res.Add(i2);
                    V.RemoveAt(k);
                    cut = true;
                    break;
                }
                if (!cut) { V.RemoveAt(0); } // entartet: Punkt überspringen
            }
            if (V.Count == 3) { res.Add(V[0]); res.Add(V[1]); res.Add(V[2]); }
            return res;
        }

        // Drehkörper um die y-Achse (wie LatheGeometry): Profilpunkte (Radius, Höhe)
        public static Geo Lathe(IList<Vector2> pts, int segments = 12, float phi0 = 0, float phiLen = Mathf.PI * 2)
        {
            var g = new Geo { idx = new List<int>() };
            int np = pts.Count;
            for (int i = 0; i <= segments; i++)
            {
                float phi = phi0 + i / (float)segments * phiLen, s = Mathf.Sin(phi), c = Mathf.Cos(phi);
                for (int j = 0; j < np; j++)
                {
                    g.p.Add(new Vector3(pts[j].x * s, pts[j].y, pts[j].x * c));
                    g.uv.Add(new Vector2(i / (float)segments, j / (float)(np - 1)));
                }
            }
            for (int i = 0; i < segments; i++)
                for (int j = 0; j < np - 1; j++)
                {
                    int b = j + i * np, a = b, bb = b + np, c = b + np + 1, d = b + 1;
                    g.idx.Add(a); g.idx.Add(bb); g.idx.Add(d);
                    g.idx.Add(c); g.idx.Add(d); g.idx.Add(bb);
                }
            return g.ComputeNormals();
        }

        // Kreisring in der xy-Ebene, Vorderseite nach +z (wie RingGeometry)
        public static Geo Ring(float inner, float outer, int thetaSeg = 32, int phiSeg = 1, float th0 = 0, float thLen = Mathf.PI * 2)
        {
            var g = new Geo { idx = new List<int>() };
            for (int j = 0; j <= phiSeg; j++)
            {
                float r = inner + j * (outer - inner) / phiSeg;
                for (int i = 0; i <= thetaSeg; i++)
                {
                    float a = th0 + i / (float)thetaSeg * thLen;
                    g.p.Add(new Vector3(r * Mathf.Cos(a), r * Mathf.Sin(a), 0));
                    g.n.Add(new Vector3(0, 0, 1));
                    g.uv.Add(new Vector2((r * Mathf.Cos(a) / outer + 1) / 2, (r * Mathf.Sin(a) / outer + 1) / 2));
                }
            }
            for (int j = 0; j < phiSeg; j++)
            {
                int lv = j * (thetaSeg + 1);
                for (int i = 0; i < thetaSeg; i++)
                {
                    int s = i + lv, a = s, b = s + thetaSeg + 1, c = s + thetaSeg + 2, d = s + 1;
                    g.idx.Add(a); g.idx.Add(b); g.idx.Add(d);
                    g.idx.Add(b); g.idx.Add(c); g.idx.Add(d);
                }
            }
            return g;
        }

        // Kreisscheibe in der xy-Ebene, Vorderseite nach +z (wie CircleGeometry)
        public static Geo Circle(float r, int segments = 32, float th0 = 0, float thLen = Mathf.PI * 2)
        {
            var g = new Geo { idx = new List<int>() };
            g.p.Add(Vector3.zero); g.n.Add(new Vector3(0, 0, 1)); g.uv.Add(new Vector2(0.5f, 0.5f));
            for (int s = 0; s <= segments; s++)
            {
                float a = th0 + s / (float)segments * thLen;
                g.p.Add(new Vector3(r * Mathf.Cos(a), r * Mathf.Sin(a), 0));
                g.n.Add(new Vector3(0, 0, 1));
                g.uv.Add(new Vector2((Mathf.Cos(a) + 1) / 2, (Mathf.Sin(a) + 1) / 2));
            }
            for (int i = 1; i <= segments; i++) { g.idx.Add(i); g.idx.Add(i + 1); g.idx.Add(0); }
            return g;
        }

        // Umriss mit Löchern extrudieren, mit Fase wie ExtrudeGeometry (bevelThickness/bevelSize/bevelSegments).
        // Tiefe von -bt bis depth + bt, flach schattiert.
        public static Geo ExtrudeShape(IList<Vector2> outer, IList<IList<Vector2>> holes, float depth, float bt = 0, float bs = 0, int bseg = 0)
        {
            List<Vector2> Clean(IList<Vector2> src, bool ccw)
            {
                var l = new List<Vector2>(src);
                if (l.Count > 2 && (l[0] - l[l.Count - 1]).sqrMagnitude < 1e-12f) l.RemoveAt(l.Count - 1);
                for (int i = l.Count - 1; i > 0; i--) if ((l[i] - l[i - 1]).sqrMagnitude < 1e-12f) l.RemoveAt(i);
                float area = 0;
                for (int i = 0; i < l.Count; i++) { var a = l[i]; var b = l[(i + 1) % l.Count]; area += a.x * b.y - b.x * a.y; }
                if ((area > 0) != ccw) l.Reverse();
                return l;
            }
            var contours = new List<List<Vector2>> { Clean(outer, true) };
            if (holes != null) foreach (var h in holes) contours.Add(Clean(h, false));
            // Versatzrichtung je Eckpunkt (nach außen bzw. ins Loch hinein)
            var offs = new List<Vector2[]>();
            foreach (var c in contours)
            {
                int n = c.Count;
                var o = new Vector2[n];
                for (int i = 0; i < n; i++)
                {
                    var p0 = c[(i + n - 1) % n]; var p1 = c[i]; var p2 = c[(i + 1) % n];
                    var e0 = (p1 - p0).normalized; var e1 = (p2 - p1).normalized;
                    var n0 = new Vector2(e0.y, -e0.x); var n1 = new Vector2(e1.y, -e1.x);
                    var m = (n0 + n1);
                    float ml = m.magnitude;
                    if (ml < 1e-5f) { o[i] = n0; continue; }
                    m /= ml;
                    float cs = Mathf.Max(0.35f, Vector2.Dot(m, n0));
                    o[i] = m / cs;
                }
                offs.Add(o);
            }
            // Lagen: (z, Versatz)
            var layers = new List<Vector2>();
            if (bseg > 0 && (bt > 0 || bs > 0))
            {
                for (int b = 0; b <= bseg; b++) { float t = b / (float)bseg; layers.Add(new Vector2(-bt * Mathf.Cos(t * Mathf.PI / 2), bs * Mathf.Sin(t * Mathf.PI / 2))); }
                for (int b = bseg; b >= 0; b--) { float t = b / (float)bseg; layers.Add(new Vector2(depth + bt * Mathf.Cos(t * Mathf.PI / 2), bs * Mathf.Sin(t * Mathf.PI / 2))); }
            }
            else { layers.Add(new Vector2(0, 0)); layers.Add(new Vector2(depth, 0)); }
            var g = new Geo();
            void Tri(Vector3 a, Vector3 b, Vector3 c) { g.p.Add(a); g.p.Add(b); g.p.Add(c); g.uv.Add(Vector2.zero); g.uv.Add(Vector2.zero); g.uv.Add(Vector2.zero); }
            // Deckel: Löcher über Brücken in den Umriss einhängen, dann Ohrenschneiden
            var merged = MergeHoles(contours);
            var tris = Triangulate(merged);
            float zf = layers[0].x, zb = layers[layers.Count - 1].x;
            for (int t = 0; t < tris.Count; t += 3)
            {
                var a = merged[tris[t]]; var b = merged[tris[t + 1]]; var c = merged[tris[t + 2]];
                Tri(new Vector3(c.x, c.y, zf), new Vector3(b.x, b.y, zf), new Vector3(a.x, a.y, zf));
                Tri(new Vector3(a.x, a.y, zb), new Vector3(b.x, b.y, zb), new Vector3(c.x, c.y, zb));
            }
            // Seitenwände zwischen den Lagen
            for (int k = 0; k < contours.Count; k++)
            {
                var c = contours[k]; var o = offs[k]; int n = c.Count;
                for (int L = 0; L + 1 < layers.Count; L++)
                {
                    var l0 = layers[L]; var l1 = layers[L + 1];
                    for (int i = 0; i < n; i++)
                    {
                        int j = (i + 1) % n;
                        Vector3 A0 = V3(c[i] + o[i] * l0.y, l0.x), B0 = V3(c[j] + o[j] * l0.y, l0.x);
                        Vector3 A1 = V3(c[i] + o[i] * l1.y, l1.x), B1 = V3(c[j] + o[j] * l1.y, l1.x);
                        Tri(A0, B0, B1);
                        Tri(A0, B1, A1);
                    }
                }
            }
            return g.ComputeNormals();
        }
        static Vector3 V3(Vector2 v, float z) => new Vector3(v.x, v.y, z);

        // Löcher (im Uhrzeigersinn) über eine Brücke zum nächsten sichtbaren Umrisspunkt einhängen
        static List<Vector2> MergeHoles(List<List<Vector2>> contours)
        {
            var poly = new List<Vector2>(contours[0]);
            var holes = contours.GetRange(1, contours.Count - 1);
            holes.Sort((a, b) => MaxX(b).CompareTo(MaxX(a)));
            foreach (var h in holes)
            {
                int hi = 0;
                for (int i = 1; i < h.Count; i++) if (h[i].x > h[hi].x) hi = i;
                var M = h[hi];
                int best = -1; float bd = float.MaxValue;
                for (int i = 0; i < poly.Count; i++)
                {
                    float d = (poly[i] - M).sqrMagnitude;
                    if (d >= bd) continue;
                    if (!Visible(poly, h, M, poly[i])) continue;
                    bd = d; best = i;
                }
                if (best < 0) best = 0;
                var res = new List<Vector2>();
                for (int i = 0; i <= best; i++) res.Add(poly[i]);
                for (int k = 0; k <= h.Count; k++) res.Add(h[(hi + k) % h.Count]);
                res.Add(poly[best]);
                for (int i = best + 1; i < poly.Count; i++) res.Add(poly[i]);
                poly = res;
            }
            return poly;
        }
        static float MaxX(List<Vector2> l) { float m = float.MinValue; foreach (var v in l) m = Mathf.Max(m, v.x); return m; }
        static bool Visible(List<Vector2> poly, List<Vector2> hole, Vector2 a, Vector2 b)
        {
            bool Cross(List<Vector2> l)
            {
                for (int i = 0; i < l.Count; i++)
                {
                    var p = l[i]; var q = l[(i + 1) % l.Count];
                    if ((p - a).sqrMagnitude < 1e-12f || (q - a).sqrMagnitude < 1e-12f || (p - b).sqrMagnitude < 1e-12f || (q - b).sqrMagnitude < 1e-12f) continue;
                    if (SegHit(a, b, p, q)) return true;
                }
                return false;
            }
            return !Cross(poly) && !Cross(hole);
        }
        static bool SegHit(Vector2 a, Vector2 b, Vector2 c, Vector2 d)
        {
            float O(Vector2 p, Vector2 q, Vector2 r) => (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x);
            float o1 = O(a, b, c), o2 = O(a, b, d), o3 = O(c, d, a), o4 = O(c, d, b);
            return o1 * o2 < 0 && o3 * o4 < 0;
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
