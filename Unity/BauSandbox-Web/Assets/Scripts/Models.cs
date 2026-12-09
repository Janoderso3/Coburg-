// Prozedurale Modellbausteine (Port von models.js): zusammengeführte Formen je Material, Ketten, Räder,
// Hydraulikzylinder, Rundumleuchte. Gebaut wird im Browser-Raum; Transform-Werte setzen Th.SetPos/SetRot.
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Bau
{
    public class PartBuilder
    {
        readonly List<Material> order = new List<Material>();
        readonly Dictionary<Material, List<Geo>> map = new Dictionary<Material, List<Geo>>();
        static readonly Vector3 UP = Vector3.up;

        public PartBuilder AddM(Geo g, Material mat, Matrix4x4 m)
        {
            g.Apply(m);
            if (!map.TryGetValue(mat, out var l)) { map[mat] = l = new List<Geo>(); order.Add(mat); }
            l.Add(g);
            return this;
        }
        public PartBuilder Add(Geo g, Material mat, float x = 0, float y = 0, float z = 0, float rx = 0, float ry = 0, float rz = 0)
            => AddM(g, mat, Matrix4x4.TRS(new Vector3(x, y, z), Th.Euler(rx, ry, rz), Vector3.one));

        public PartBuilder Box(Material mat, float w, float h, float d, float x = 0, float y = 0, float z = 0, float rx = 0, float ry = 0, float rz = 0)
            => Add(Geo.Box(w, h, d), mat, x, y, z, rx, ry, rz);

        // Quader mit abgerundeten Längskanten (Rundung in der YZ-Ebene, Länge w entlang X)
        public PartBuilder RBox(Material mat, float w, float h, float d, float r, float x, float y, float z, float rx = 0, float ry = 0, float rz = 0)
        {
            r = Mathf.Min(r, h / 2 - 0.001f, d / 2 - 0.001f);
            float hz = d / 2, hy = h / 2;
            var sh = new Geo.Shape(3).MoveTo(-hz + r, -hy).LineTo(hz - r, -hy).QuadTo(hz, -hy, hz, -hy + r).LineTo(hz, hy - r).QuadTo(hz, hy, hz - r, hy)
                .LineTo(-hz + r, hy).QuadTo(-hz, hy, -hz, hy - r).LineTo(-hz, -hy + r).QuadTo(-hz, -hy, -hz + r, -hy);
            var g = Geo.Extrude(sh.pts, w).RotateY(-Mathf.PI / 2).Translate(w / 2, 0, 0);
            return Add(g, mat, x, y, z, rx, ry, rz);
        }

        // Rohr/Schlauch/Geländer als Kette von Zylindern durch die Punkte
        public PartBuilder Tube(Material mat, float r, float[][] pts, int seg = 6)
        {
            for (int i = 1; i < pts.Length; i++)
            {
                var a = pts[i - 1]; var b = pts[i];
                var d = new Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
                float len = d.magnitude;
                if (len < 1e-4f) continue;
                var q = Th.FromUnitVectors(UP, d / len);
                AddM(Geo.Cylinder(r, r, len + r * 0.9f, seg, 1), mat, Matrix4x4.TRS(new Vector3((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2), q, Vector3.one));
            }
            return this;
        }

        public PartBuilder Slats(Material mat, int n, float w, float h, float d, float x0, float x1, float y, float z, float rx = 0, float ry = 0, float rz = 0)
        {
            for (int i = 0; i < n; i++) Box(mat, w, h, d, x0 + (x1 - x0) * (i + 0.5f) / n, y, z, rx, ry, rz);
            return this;
        }

        public PartBuilder Cyl(Material mat, float rt, float rb, float h, int seg, float x = 0, float y = 0, float z = 0, float rx = 0, float ry = 0, float rz = 0)
            => Add(Geo.Cylinder(rt, rb, h, seg), mat, x, y, z, rx, ry, rz);

        // Zylinder entlang X-Achse (Achsen, Räder)
        public PartBuilder CylX(Material mat, float r, float len, int seg, float x, float y, float z)
            => Add(Geo.Cylinder(r, r, len, seg), mat, x, y, z, 0, 0, Mathf.PI / 2);

        // Balken zwischen zwei Punkten in der YZ-Ebene (Ausleger etc.)
        public PartBuilder BeamYZ(Material mat, float w, float h, float y0, float z0, float y1, float z1, float x = 0)
        {
            float dy = y1 - y0, dz = z1 - z0;
            float len = Mathf.Sqrt(dy * dy + dz * dz);
            float ang = Mathf.Atan2(dy, dz);
            return Add(Geo.Box(w, h, len), mat, x, (y0 + y1) / 2, (z0 + z1) / 2, -ang, 0, 0);
        }

        // Extrudiertes Profil (Punkte als (z, y)) mit Breite in X
        public PartBuilder ProfileX(Material mat, float[][] pts, float width, float x = 0)
        {
            var sh = new List<Vector2>();
            foreach (var p in pts) sh.Add(new Vector2(p[0], p[1]));
            var g = Geo.Extrude(sh, width).RotateY(-Mathf.PI / 2).Translate(x + width / 2, 0, 0);
            return Add(g, mat);
        }

        public List<MeshRenderer> Build(Transform parent, bool cast = true, bool receive = false)
        {
            var res = new List<MeshRenderer>();
            foreach (var mat in order)
            {
                var g = Geo.Merge(map[mat]);
                var go = Mats.Obj(mat.name.Length > 0 ? mat.name : "Teil", g.ToMesh("Teile"), mat, parent, cast && !Mats.IsTransparent(mat), receive);
                res.Add(go.GetComponent<MeshRenderer>());
            }
            map.Clear();
            order.Clear();
            return res;
        }
    }

    // Kettenlaufwerk einer Seite: umlaufendes Band, Textur läuft beim Fahren mit
    public class Track
    {
        public Material mat;
        public float offset;
        public void Move(float ds) { offset += ds; mat.SetTextureOffset("_MainTex", new Vector2(offset, 0)); }
    }

    public class Wheel
    {
        public Transform root, spin;
        public float spinA, steerK = float.NaN;
        public float lz => root.GetPos().z; // Längsposition im Elternobjekt (Browser-Raum)
        public void SetSpin(float a) { spinA = a; spin.SetRot(Th.Euler(a, 0, 0)); }
        public Vector3 WorldPos() => Th.P(root.position);
    }

    public static class Models
    {
        static Texture2D trackTex;

        // Kettenband als Stadionform; uv.x läuft entlang des Bandes
        public static Geo TrackGeometry(float len, float rad, float width, float pitch = 0.22f)
        {
            var pts = new List<float[]>();
            float half = len / 2 - rad;
            int segs = 10;
            pts.Add(new[] { -half, -rad, 0, -1f });
            pts.Add(new[] { half, -rad, 0, -1f });
            for (int i = 1; i < segs; i++)
            {
                float a = -Mathf.PI / 2 + Mathf.PI * i / segs;
                pts.Add(new[] { half + Mathf.Cos(a) * rad, Mathf.Sin(a) * rad, Mathf.Cos(a), Mathf.Sin(a) });
            }
            pts.Add(new[] { half, rad, 0, 1f });
            pts.Add(new[] { -half, rad, 0, 1f });
            for (int i = 1; i < segs; i++)
            {
                float a = Mathf.PI / 2 + Mathf.PI * i / segs;
                pts.Add(new[] { -half + Mathf.Cos(a) * rad, Mathf.Sin(a) * rad, Mathf.Cos(a), Mathf.Sin(a) });
            }
            pts.Add(new[] { -half, -rad, 0, -1f });
            var g = new Geo { idx = new List<int>() };
            float s = 0;
            for (int i = 0; i < pts.Count; i++)
            {
                if (i > 0) { float dx = pts[i][0] - pts[i - 1][0], dy = pts[i][1] - pts[i - 1][1]; s += Mathf.Sqrt(dx * dx + dy * dy); }
                float z = pts[i][0], y = pts[i][1], nz = pts[i][2], ny = pts[i][3];
                foreach (float x in new[] { -width / 2, width / 2 })
                {
                    g.p.Add(new Vector3(x, y, z));
                    g.n.Add(new Vector3(0, ny, nz));
                    g.uv.Add(new Vector2(s / pitch, x > 0 ? 1 : 0));
                }
            }
            for (int i = 0; i < pts.Count - 1; i++)
            {
                int a = i * 2, b = a + 1, c = a + 2, d = a + 3;
                g.idx.AddRange(new[] { a, c, b, b, c, d });
            }
            return g;
        }

        public static Track MakeTrack(Transform parent, float x, float y, float len, float rad, float width)
        {
            if (trackTex == null) trackTex = Mats.TrackTex();
            var mat = Mats.Std(Color.white, 0.9f, 0.3f);
            mat.SetTexture("_MainTex", trackTex);
            mat.SetFloat("_Cull", 0);
            mat.SetFloat("_RecvShadow", 0);
            var go = Mats.Obj("Kette", TrackGeometry(len, rad, width).ToMesh("Kette"), mat, parent, true, false);
            go.transform.SetPos(x, y, 0);
            return new Track { mat = mat };
        }

        // Rad mit Reifen und Felge; dreht sich um X
        public static Wheel MakeWheel(float radius, float width, Material rimMat = null, float rimR = 0.55f, int lugs = 0)
        {
            MATS.Init();
            rimMat = rimMat ?? MATS.yellow;
            var g = new GameObject("Rad").transform;
            var spin = new GameObject("Drehung").transform;
            spin.SetParent(g, false);
            float lugH = lugs > 0 ? radius * 0.075f : 0;
            float rc = radius - lugH;
            var rubber = new List<Geo>(); var rim = new List<Geo>(); var steel = new List<Geo>(); var dark = new List<Geo>();
            void Put(List<Geo> l, Geo geo, float rx, float ry, float rz, float x = 0, float y = 0, float z = 0)
            {
                geo.Apply(Matrix4x4.TRS(new Vector3(x, y, z), Th.Euler(rx, ry, rz), Vector3.one));
                l.Add(geo);
            }
            var tire = Geo.Cylinder(rc, rc, width * 0.96f, 26, 1, true).Apply(Matrix4x4.Rotate(Th.Euler(0, 0, Mathf.PI / 2)));
            Put(rubber, Geo.Cylinder(rc * 0.97f, rc * 0.97f, width * 0.9f, 26), 0, 0, Mathf.PI / 2);
            foreach (int sx in new[] { -1, 1 }) Put(rubber, Geo.Torus(rc - width * 0.09f, width * 0.1f, 6, 26), 0, Mathf.PI / 2, 0, sx * width * 0.4f);
            Put(rim, Geo.Cylinder(radius * rimR, radius * rimR, width * 0.96f, 16), 0, 0, Mathf.PI / 2);
            foreach (int sx in new[] { -1, 1 }) Put(rim, Geo.Torus(radius * rimR, radius * 0.025f, 5, 18), 0, Mathf.PI / 2, 0, sx * width * 0.48f);
            Put(dark, Geo.Cylinder(radius * 0.2f, radius * 0.24f, width * 1.1f, 10), 0, 0, Mathf.PI / 2);
            for (int i = 0; i < 8; i++)
            {
                float a = i / 8f * Mathf.PI * 2;
                foreach (int sx in new[] { -1, 1 }) Put(steel, Geo.Cylinder(radius * 0.035f, radius * 0.035f, width * 0.06f, 6), 0, 0, Mathf.PI / 2, sx * width * 0.5f, Mathf.Cos(a) * radius * 0.3f, Mathf.Sin(a) * radius * 0.3f);
            }
            if (lugs > 0)
            {
                int N = lugs;
                float th = 2 * Mathf.PI * radius / N * 0.42f;
                float rr = rc + lugH / 2 - lugH * 0.3f;
                for (int i = 0; i < N; i++)
                    foreach (int sx in new[] { -1, 1 })
                    {
                        float a = (i + (sx > 0 ? 0.5f : 0)) / N * Mathf.PI * 2;
                        Put(rubber, Geo.Box(width * 0.5f, lugH * 1.6f, th), a, sx * 0.5f, 0, sx * width * 0.25f, Mathf.Cos(a) * rr, Mathf.Sin(a) * rr);
                    }
            }
            Mats.Obj("Reifen", tire.ToMesh("Reifen"), MATS.tread, spin, true, false);
            Mats.Obj("Gummi", Geo.Merge(rubber).ToMesh("Gummi"), MATS.rubber, spin, true, false);
            Mats.Obj("Felge", Geo.Merge(rim).ToMesh("Felge"), rimMat, spin, true, false);
            Mats.Obj("Nabe", Geo.Merge(dark).ToMesh("Nabe"), MATS.dark, spin, true, false);
            Mats.Obj("Muttern", Geo.Merge(steel).ToMesh("Muttern"), MATS.steel, spin, true, false);
            return new Wheel { root = g, spin = spin };
        }

        // Rundumkennleuchte; liefert das Material der Haube (Leuchtstärke)
        public static Material MakeBeacon(Transform parent, float x, float y, float z)
        {
            MATS.Init();
            var b = Mats.Obj("Leuchte", Geo.Cylinder(0.09f, 0.1f, 0.05f, 10).ToMesh(), MATS.black, parent, true, false);
            b.transform.SetPos(x, y, z);
            var m = new Material(MATS.beacon);
            var d = Mats.Obj("Haube", Geo.Cylinder(0.07f, 0.085f, 0.14f, 10).ToMesh(), m, parent, false, false);
            d.transform.SetPos(x, y + 0.09f, z);
            return m;
        }
        public static void SetBeacon(Material m, float intensity) => m.SetVector("_Emis", (Vector4)(U.Col(0xff7a00) * intensity));
    }

    // Hydraulikzylinder zwischen zwei Punkten (Welt, Browser-Raum)
    public class HydCylinder
    {
        readonly Transform g, barrel, rod;
        readonly float len;
        public HydCylinder(float rBarrel = 0.09f, float rRod = 0.05f, float barrelLen = 1.0f, Material mat = null)
        {
            MATS.Init();
            g = new GameObject("Zylinder").transform;
            barrel = Mats.Obj("Rohr", Geo.Cylinder(rBarrel, rBarrel, 1, 10).ToMesh(), mat ?? MATS.yellow, g, true, false).transform;
            rod = Mats.Obj("Stange", Geo.Cylinder(rRod, rRod, 1, 8).ToMesh(), MATS.chrome, g, true, false).transform;
            len = barrelLen;
        }
        public void Update(Vector3 a, Vector3 b)
        {
            var d = b - a;
            float L = d.magnitude;
            d /= L > 0 ? L : 1;
            g.SetPos(a);
            g.SetRot(Th.FromUnitVectors(Vector3.up, d));
            float bl = Mathf.Min(len, L * 0.95f);
            barrel.localScale = new Vector3(1, bl, 1);
            barrel.SetPos(0, bl / 2, 0);
            float rl = Mathf.Max(0.05f, L - bl * 0.85f);
            rod.localScale = new Vector3(1, rl, 1);
            rod.SetPos(0, L - rl / 2, 0);
        }
        public void SetVisible(bool v) { if (g.gameObject.activeSelf != v) g.gameObject.SetActive(v); }
    }
}
