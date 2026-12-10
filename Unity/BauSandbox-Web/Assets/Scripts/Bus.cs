// Linienbus Crossway LE 12 m, Front ab Modelljahr 2024 (Port von bus.js): schwarze Maske unter der großen Scheibe,
// schmale LED-Scheinwerfer mit J-Lichtleiter, Grill-Band, Fensterlinie mit Keil, Kühlergitter hinten rechts,
// Sichel-Rückleuchten, Motorklappe. Low-Entry, Türen vorne und Mitte (rechts), Heckmotor.
// Koordinaten im Browser-Raum: z nach vorn, +x = links (Fahrerseite), Ursprung Mitte Bus auf Fahrbahnhöhe.
using System;
using System.Collections.Generic;
using System.Globalization;
#if UNITY_WEBGL && !UNITY_EDITOR
using System.Runtime.InteropServices;
#endif
using UnityEngine;

namespace Bau
{
    // Leinwand-Texturen: im Browser zeichnet window.BauTex (index.html) mit dem 2D-Canvas, im Editor bleibt der Ersatz
    public static class CanvasTex
    {
#if UNITY_WEBGL && !UNITY_EDITOR
        [DllImport("__Internal")] static extern int BauTex_Draw(int tex, string kind, string arg, int w, int h);
#endif
        public static Texture2D Make(string kind, string arg, int w, int h, Func<int, int, Color32> fallback)
        {
            var t = Mats.MakeTex(w, h, fallback, false, false);
            t.filterMode = FilterMode.Bilinear;
            t.anisoLevel = 4;
            Draw(t, kind, arg);
            return t;
        }
        public static bool Draw(Texture2D t, string kind, string arg)
        {
#if UNITY_WEBGL && !UNITY_EDITOR
            int id = (int)t.GetNativeTexturePtr();
            return id != 0 && BauTex_Draw(id, kind, arg, t.width, t.height) != 0;
#else
            return false;
#endif
        }
    }

    // Materialien des Busses (wie mats() in bus.js)
    static class BM
    {
        public static Material body, gloss, trim, seam, liner, glass, sideGlass, wind, lens, logo, chrome, projector, pict, tailLens, rearGlass,
            louvre, capChrome, rim, flap, seat, seatShell, floor, wall, ceil, pole, dash, dashDark, dashTop, dashTopDS, dashLow, btn, fabric,
            wheel, hub, redBtn, yellow, lcd, led, drl, brake, plate, cap, pictTex, nameTex;
        static bool init;

        static Material S(int hex, float r, float m, bool ds = false, int emis = -1)
        {
            var x = Mats.Std(hex, r, m);
            if (ds) x.SetFloat("_Cull", 0);
            if (emis >= 0) Mats.Emissive(x, U.Col(emis), 1);
            x.SetFloat("_RecvShadow", 0);
            return x;
        }
        static Material Tr(int hex, float r, float m, float op)
        {
            var x = Mats.Transparent(Mats.Std(hex, r, m), op);
            x.SetFloat("_ZWrite", 0);
            x.SetFloat("_Cull", 0);
            x.SetFloat("_RecvShadow", 0);
            return x;
        }
        public static Material Tex(Texture2D t, bool basic, float rough = 0.5f, float metal = 0, bool transparent = false)
        {
            var x = basic ? Mats.Basic(Color.white) : Mats.Std(Color.white, rough, metal);
            x.SetTexture("_MainTex", t);
            if (transparent) { Mats.Transparent(x, 1); x.SetFloat("_ZWrite", 0); }
            x.SetFloat("_RecvShadow", 0);
            return x;
        }
        static Color32 C(int hex, byte a = 255) => new Color32((byte)((hex >> 16) & 255), (byte)((hex >> 8) & 255), (byte)(hex & 255), a);

        public static void Init()
        {
            if (init) return;
            init = true;
            MATS.Init();
            body = S(0xf4f5f2, 0.3f, 0.1f, true);
            gloss = S(0x08090b, 0.14f, 0.55f, true);
            trim = S(0x1d1f22, 0.65f, 0.15f, true);
            seam = S(0x8e949a, 0.6f, 0.1f);
            liner = S(0x111214, 0.95f, 0, true);
            glass = Tr(0x0f161b, 0.05f, 0, 0.58f);
            sideGlass = Tr(0x111a20, 0.04f, 0, 0.6f);
            wind = Tr(0x1b2328, 0.03f, 0, 0.22f);
            lens = S(0xd3d9de, 0.14f, 0.3f);
            logo = S(0xc9cdd1, 0.3f, 0.35f);
            chrome = S(0xeef0f2, 0.22f, 0.35f);
            projector = S(0x8a939a, 0.12f, 0.75f);
            pict = S(0x1f63b8, 0.45f, 0.1f);
            tailLens = S(0x8a1010, 0.16f, 0.25f);
            rearGlass = Tr(0x161d22, 0.05f, 0, 0.7f);
            louvre = S(0xa9aeb3, 0.45f, 0.5f);
            capChrome = S(0xf2f4f6, 0.1f, 0.32f);
            rim = S(0x3a3d42, 0.5f, 0.4f);
            flap = S(0x16171a, 0.95f, 0);
            seat = S(0x2c3a58, 0.95f, 0, false, 0x0b1020);
            seatShell = S(0x3b3e44, 0.7f, 0.1f);
            floor = S(0x55595d, 0.9f, 0);
            wall = S(0xc6c9cc, 0.8f, 0, false, 0x2a2c2e);
            ceil = S(0xe2e4e5, 0.85f, 0, false, 0x6a6c6e);
            pole = S(0xe8b416, 0.4f, 0.3f);
            dash = S(0x41454b, 0.75f, 0.05f);
            dashDark = S(0x232529, 0.7f, 0.1f);
            dashTop = S(0x2a2d31, 0.72f, 0.08f);
            dashTopDS = S(0x2a2d31, 0.72f, 0.08f, true);
            dashLow = S(0x5a636d, 0.78f, 0.05f);
            btn = S(0x15171a, 0.5f, 0.1f);
            fabric = S(0x36393d, 0.97f, 0, false, 0x0c0d0e);
            wheel = S(0x1d1f22, 0.55f, 0.05f);
            hub = S(0x2e3034, 0.5f, 0.08f);
            redBtn = S(0xc8170f, 0.35f, 0.1f, false, 0x300000);
            yellow = S(0xe3b31a, 0.5f, 0.1f);
            lcd = S(0x2b6f7c, 0.3f, 0.1f, false, 0x0b3a44);
            led = Mats.Basic(U.Col(0xfff6e6));
            drl = Mats.Emissive(Mats.Std(Color.white, 0.2f, 0), U.Col(0xeaf4ff), 1.4f);
            drl.SetFloat("_RecvShadow", 0);
            brake = Mats.Emissive(Mats.Std(U.Col(0x5a0505), 0.3f, 0), U.Col(0xff1a10), 0.35f);
            brake.SetFloat("_RecvShadow", 0);
            // Spiegelstärke: Glas und Hochglanz zeigen den Himmel deutlich (unser Himmel ist dunkler als ein echter)
            foreach (var g in new[] { glass, sideGlass, rearGlass }) g.SetFloat("_Env", 3.2f);
            wind.SetFloat("_Env", 2.4f);
            gloss.SetFloat("_Env", 2.2f);
            body.SetFloat("_Env", 1.3f);
            foreach (var c in new[] { chrome, capChrome }) { c.SetFloat("_Metal", 0.9f); c.SetFloat("_Rough", 0.16f); c.SetFloat("_Env", 1.4f); }
            // Leinwand-Texturen, im Editor einfarbiger Ersatz
            plate = Tex(CanvasTex.Make("plate", "CO IV 925", 260, 56, (x, y) => C(0xf6f6f2)), false, 0.5f);
            cap = Tex(CanvasTex.Make("cap", "IVECO", 256, 256, (x, y) => C(0x1b1d21)), false, 0.45f, 0.2f);
            pictTex = Tex(CanvasTex.Make("pict", "", 384, 128, (x, y) => C(0, 0)), false, 0.4f, 0, true);
            nameTex = Tex(CanvasTex.Make("name", "CROSSWAY", 512, 52, (x, y) => C(0, 0)), false, 0.4f, 0.2f, true);
        }
        public static Texture2D DestTex(string line, string text, int w) =>
            CanvasTex.Make("dest", line + "|" + (text ?? ""), w, 64, (x, y) => (x % 4 < 2 && y % 4 < 2 && y > 14 && y < 50 && x > 12 && x < 60) ? C(0xffb21a) : C(0x050505));
    }

    // Gerundete Stirnfläche (Front oder Heck) als Parameterfläche.
    // u in [-3, 3]: |u|<=1 leicht gewölbte Stirn, 1..2 Eckradius, 2..3 kurzes gerades Stück der Seitenwand.
    class Shell
    {
        readonly int dir;
        readonly float zs, Rm, bulge;
        readonly float[][] dzTab, rTab;
        public struct Dims { public float hw, wf, B, r, a; }

        public Shell(int dir, float[][] dzTab, float[][] rTab, float bulge)
        {
            this.dir = dir;
            zs = dir > 0 ? CityBus.ZSF : CityBus.ZSR;
            Rm = Mathf.Abs((dir > 0 ? CityBus.ZF : CityBus.ZR) - zs);
            this.dzTab = dzTab; this.rTab = rTab; this.bulge = bulge;
        }
        static float Tab(float[][] t, float y)
        {
            if (y <= t[0][0]) return t[0][1];
            for (int i = 1; i < t.Length; i++)
                if (y <= t[i][0])
                {
                    float y0 = t[i - 1][0], v0 = t[i - 1][1], y1 = t[i][0], v1 = t[i][1];
                    return v0 + (v1 - v0) * (y - y0) / (y1 - y0);
                }
            return t[t.Length - 1][1];
        }
        public float Hw(float y)
        {
            const float yc = CityBus.ROOF - CityBus.RR, R = CityBus.RR;
            return y <= yc ? CityBus.HW : CityBus.HW - R + Mathf.Sqrt(Mathf.Max(0, R * R - (y - yc) * (y - yc)));
        }
        public Dims D(float y)
        {
            float hw = Hw(y), wf = Rm + Tab(dzTab, y);
            float B = Mathf.Min(bulge, wf * 0.4f);
            float r = Mathf.Max(0.004f, Mathf.Min(Tab(rTab, y), wf - B - 0.002f));
            return new Dims { hw = hw, wf = wf, B = B, r = r, a = hw - r };
        }
        public Vector3 Raw(float u, float y)
        {
            var d = D(y);
            float s = u < 0 ? -1 : 1, au = Mathf.Min(3, Mathf.Abs(u));
            float x, w;
            if (au <= 1) { x = au * d.a; w = d.wf - d.B * au * au; }
            else if (au <= 2) { float t = (au - 1) * Mathf.PI / 2; x = d.a + d.r * Mathf.Sin(t); w = d.wf - d.B - d.r + d.r * Mathf.Cos(t); }
            else { x = d.hw; w = (d.wf - d.B - d.r) * (3 - au); }
            return new Vector3(s * x, y, zs + dir * w);
        }
        public Vector3 Normal(float u, float y)
        {
            const float e = 0.003f;
            var du = Raw(u + e, y) - Raw(u - e, y);
            var dy = Raw(u, y + e) - Raw(u, y - e);
            var n = Vector3.Cross(du, dy).normalized;
            var c = Raw(u, y);
            if (n.x * c.x * 0.5f + n.z * dir < 0) n = -n;
            return n;
        }
        public Vector3 Point(float u, float y, float off = 0)
        {
            var p = Raw(u, y);
            if (off != 0) p += Normal(u, y) * off;
            return p;
        }
        // u-Wert zu einer Querposition x auf der Stirnfläche
        public float UAt(float x, float y) => U.Clamp(x / D(y).a, -1, 1);

        public static Func<float, float> K(float c) => _ => c;
        // Flächenstück mit festen Grenzen
        public Geo G(float u0, float u1, int nu, float y0, float y1, int ny, float off = 0) => Grid(K(u0), K(u1), nu, K(y0), K(y1), ny, off, false);
        // y-Grenzen hängen von u ab
        public Geo GY(float u0, float u1, int nu, Func<float, float> y0, Func<float, float> y1, int ny, float off = 0) => Grid(K(u0), K(u1), nu, y0, y1, ny, off, false);
        // u-Grenzen hängen von y ab
        public Geo GU(Func<float, float> u0, Func<float, float> u1, int nu, float y0, float y1, int ny, float off = 0) => Grid(u0, u1, nu, K(y0), K(y1), ny, off, true);

        public Geo Grid(Func<float, float> u0, Func<float, float> u1, int nu, Func<float, float> y0, Func<float, float> y1, int ny, float off, bool fnU)
        {
            var g = new Geo { idx = new List<int>() };
            float Y0 = y0(0), Y1 = y1(0);
            for (int i = 0; i <= nu; i++)
                for (int j = 0; j <= ny; j++)
                {
                    float u, y;
                    if (fnU)
                    {
                        y = Y0 + (Y1 - Y0) * j / ny;
                        float a = u0(y), b = u1(y);
                        u = a + (b - a) * i / nu;
                    }
                    else
                    {
                        float a0 = u0(0), b0 = u1(0);
                        u = a0 + (b0 - a0) * i / nu;
                        float a = y0(u), b = y1(u);
                        y = a + (b - a) * j / ny;
                    }
                    g.p.Add(Point(u, y, off));
                    g.uv.Add(new Vector2(dir > 0 ? i / (float)nu : 1 - i / (float)nu, j / (float)ny));
                }
            int N = ny + 1;
            for (int i = 0; i < nu; i++)
                for (int j = 0; j < ny; j++)
                {
                    int a = i * N + j, b = a + N;
                    if (dir > 0) { g.idx.Add(a); g.idx.Add(b); g.idx.Add(a + 1); g.idx.Add(b); g.idx.Add(b + 1); g.idx.Add(a + 1); }
                    else { g.idx.Add(a); g.idx.Add(a + 1); g.idx.Add(b); g.idx.Add(b); g.idx.Add(a + 1); g.idx.Add(b + 1); }
                }
            return g.ComputeNormals();
        }
        // Deckel (oben am Dach oder unten am Stoßfänger)
        public Geo Cap(float y, int nu = 40)
        {
            var g = new Geo { idx = new List<int>() };
            g.p.Add(new Vector3(0, y, zs - dir * 0.05f)); g.uv.Add(Vector2.zero);
            for (int i = 0; i <= nu; i++)
            {
                g.p.Add(Raw(-3 + 6f * i / nu, y)); g.uv.Add(Vector2.zero);
                if (i > 0) { g.idx.Add(0); g.idx.Add(i); g.idx.Add(i + 1); }
            }
            return g.ComputeNormals();
        }
    }

    // ---------------- Linienbus ----------------
    public class CityBus : Vehicle
    {
        public override bool SoundReverse => speed < -0.1f;
        public const float LEN = 12.06f, ZF = LEN / 2, ZR = -LEN / 2, HW = 1.275f;
        public const float AXF = ZF - 2.73f, AXR = AXF - 6.03f; // Überhang vorn 2,73 m, Radstand 6,03 m
        public const float WR = 0.478f; // 275/70 R22.5
        public const float SKIRT = 0.3f, SILL = 1.48f, WT = 2.76f, FRIT = 2.95f, ROOF = 3.08f, RR = 0.15f;
        public const float ZSF = ZF - 0.36f, ZSR = ZR + 0.36f;
        public const float FLOOR = 0.34f, FLOOR_R = 0.8f;
        static readonly (float z0, float z1)[] DOORS = { (-0.55f, 0.65f), (4.43f, ZSF - 0.015f) }; // Mitte, vorn (rechte Seite)
        static readonly float[] ARCHES = { AXR, AXF };
        const float ARCH_R = 0.6f;
        static readonly float[] GEARS = { 3.36f, 1.91f, 1.42f, 1.0f, 0.72f, 0.62f };
        const float AXLE = 5.4f, REV = 4.0f, IDLE = 560, RMAX = 2200;
        // Unterboden-Prüfpunkte [x, Bodenfreiheit, z]: Frontschürze, Heckschürze, Bauch zwischen den Achsen
        static readonly float[][] BELLY =
        {
            new[] { 0.95f, 0.31f, ZF - 0.12f }, new[] { -0.95f, 0.31f, ZF - 0.12f }, new[] { 0f, 0.33f, ZF - 0.04f },
            new[] { 0.95f, 0.37f, ZR + 0.12f }, new[] { -0.95f, 0.37f, ZR + 0.12f }, new[] { 0f, 0.39f, ZR + 0.04f },
            new[] { 0f, 0.25f, AXF - 1.3f }, new[] { 0.9f, 0.27f, (AXF + AXR) / 2 }, new[] { -0.9f, 0.27f, (AXF + AXR) / 2 }, new[] { 0f, 0.25f, AXR + 1.25f },
        };
        const float XWF = 1.08f, XWR = 0.92f; // Radaufstandspunkte vorn / hinten (Zwillingsrad-Mitte)

        int gear;
        float shiftT, engRpm = IDLE, doorT, dashT, kneel, ax, ay, muF = 0.8f, muR = 0.8f, rollRes, fc = 1, rc = 1, belly, spin, slide, stuckT, goodT;
        bool doorsOpen, parked = true;
        float bH, bVh, bR, bVr, bP, bVp; // Karosserie: Höhe, Wanken, Nicken
        readonly List<Vector3> goodPos = new List<Vector3>(); // x, z, yaw
        Vector3 bellyPt; bool hasBellyPt;
        float spinFxT, scrFxT, doorWarnT = -1e9f, bellyWarnT = -1e9f;
        Transform chassis, steerWheelG, axleG;
        Material brakeMat;
        Texture2D dashTex;
        string dashState;
        readonly List<(Transform g, float zc, float s, float half)> leaves = new List<(Transform, float, float, float)>();
        readonly List<(float x, bool front, int side)> wbase = new List<(float, bool, int)>();
        readonly List<Wheel> steerW = new List<Wheel>();

        public CityBus(float x, float z, float yaw) : base(new VOpt
        {
            name = "Linienbus IVECO Crossway LE 12 m", shortName = "Bus", kind = "wheeled", x = x, z = z, yaw = yaw,
            hl = 3.0f, hw = 1.0f, colHL = 6.05f, colHW = 1.3f, colOff = 0, maxSpeed = 22, revSpeed = 3, mass = 12.5f, height = 3.3f, wade = 0.35f,
            exhaust = new Vector3(0.95f, 0.28f, -6.15f),
            idle = 560, rmax = 2200, vol = 1.15f, deep = 1, turbo = 1.6f, sample = "cursor9",
        })
        {
            wheelbase = 6.03f;
            accel = 1.35f;
            steerRate = 1.15f;
            pivotZ = AXR; // Lenkdrehpunkt Hinterachse
            BM.Init();
            Build();
        }

        static float[] V(Vector3 p) => new[] { p.x, p.y, p.z };
        static float SS(float a, float b, float x) => U.Smoothstep(a, b, x);

        // ---------- IVECO-Schriftzug (Logo ab 2023): geometrische Buchstaben, Chrom mit Fase. Einheitshöhe 1 ----------
        static List<Vector2> ArcPts(List<Vector2> o, float cx, float cy, float r, float a0, float a1, int n = 6)
        {
            for (int i = 0; i <= n; i++) { float a = a0 + (a1 - a0) * i / n; o.Add(new Vector2(cx + r * Mathf.Cos(a), cy + r * Mathf.Sin(a))); }
            return o;
        }
        static List<Vector2> RrPts(float x0, float y0, float x1, float y1, float r)
        {
            var o = new List<Vector2>();
            const float H = Mathf.PI / 2;
            ArcPts(o, x1 - r, y0 + r, r, -H, 0);
            ArcPts(o, x1 - r, y1 - r, r, 0, H);
            ArcPts(o, x0 + r, y1 - r, r, H, 2 * H);
            ArcPts(o, x0 + r, y0 + r, r, 2 * H, 3 * H);
            return o;
        }
        static List<Vector2> Dedupe(List<Vector2> pts)
        {
            var o = new List<Vector2>();
            foreach (var q in pts)
                if (o.Count == 0 || Mathf.Abs(o[o.Count - 1].x - q.x) + Mathf.Abs(o[o.Count - 1].y - q.y) > 1e-6f) o.Add(q);
            if (o.Count > 2 && Mathf.Abs(o[o.Count - 1].x - o[0].x) + Mathf.Abs(o[o.Count - 1].y - o[0].y) < 1e-6f) o.RemoveAt(o.Count - 1);
            return o;
        }
        static (List<Vector2> outer, List<Vector2> hole, float adv) Letter(char ch)
        {
            const float H = Mathf.PI / 2, w = 0.2f;
            List<Vector2> L(params float[] v) { var l = new List<Vector2>(); for (int i = 0; i < v.Length; i += 2) l.Add(new Vector2(v[i], v[i + 1])); return l; }
            if (ch == 'I') return (L(0, 0, 0.22f, 0, 0.22f, 1, 0, 1), null, 0.22f);
            if (ch == 'V') return (L(0, 1, 0.25f, 1, 0.535f, 0.24f, 0.82f, 1, 1.07f, 1, 0.66f, 0, 0.41f, 0), null, 1.07f);
            if (ch == 'E')
            {
                var o = L(0.93f, 1, 0.3f, 1);
                ArcPts(o, 0.3f, 0.7f, 0.3f, H, 2 * H);
                ArcPts(o, 0.3f, 0.3f, 0.3f, 2 * H, 3 * H);
                o.AddRange(L(0.93f, 0, 0.93f, w, 0.3f, w));
                ArcPts(o, 0.3f, 0.3f, 0.1f, 3 * H, 2 * H, 4);
                o.AddRange(L(w, 0.4f, 0.84f, 0.4f, 0.84f, 0.6f, w, 0.6f));
                ArcPts(o, 0.3f, 0.7f, 0.1f, 2 * H, H, 4);
                o.Add(new Vector2(0.93f, 1 - w));
                return (Dedupe(o), null, 0.93f);
            }
            if (ch == 'C')
            {
                var o = L(1, 1);
                ArcPts(o, 0.3f, 0.7f, 0.3f, H, 2 * H);
                ArcPts(o, 0.3f, 0.3f, 0.3f, 2 * H, 3 * H);
                o.AddRange(L(1, 0, 1, w));
                ArcPts(o, 0.3f, 0.3f, 0.1f, 3 * H, 2 * H, 4);
                ArcPts(o, 0.3f, 0.7f, 0.1f, 2 * H, H, 4);
                o.Add(new Vector2(1, 1 - w));
                return (Dedupe(o), null, 1.0f);
            }
            var hp = Dedupe(RrPts(w, w, 1 - w, 1 - w, 0.1f));
            hp.Reverse();
            return (Dedupe(RrPts(0, 0, 1, 1, 0.3f)), hp, 1.0f);
        }
        static Geo Lettering(string text, float height, float depth, float sx = 1)
        {
            var list = new List<Geo>();
            float x = 0;
            const float gap = 0.17f;
            foreach (char ch in text)
            {
                var (outer, hole, adv) = Letter(ch);
                var g = Geo.ExtrudeShape(outer, hole != null ? new List<IList<Vector2>> { hole } : null, depth / height, 0.035f, 0.025f, 1);
                g.Translate(x, 0, 0);
                list.Add(g);
                x += adv + gap;
            }
            x -= gap;
            var m = Geo.Merge(list);
            m.Translate(-x / 2, -0.5f, 0);
            m.Scale(height * sx, height, height);
            return m;
        }

        // Bauteile auf einer gedrehten Platte: lokale Lage -> Fahrzeug
        static void Pan(PartBuilder pb, float cx, float cy, float cz, float rx, float ry, Material mat, float w, float h, float d, float lx, float ly, float lz, float rr)
        {
            var v = Th.Euler(rx, ry, 0) * new Vector3(lx, ly, lz);
            if (rr > 0) pb.RBox(mat, w, h, d, rr, cx + v.x, cy + v.y, cz + v.z, rx, ry, 0);
            else pb.Box(mat, w, h, d, cx + v.x, cy + v.y, cz + v.z, rx, ry, 0);
        }

        // Busrad 275/70 R22.5: Reifen mit runder Flanke, Stahlfelge, außen Chrom-Radkappe mit Lochkranz und Schriftzug-Mitte
        static Wheel BusWheel(float width, bool cap, int side)
        {
            var g = new GameObject("Rad").transform;
            var spin = new GameObject("Drehung").transform;
            spin.SetParent(g, false);
            const float R = WR, rb = 0.288f;
            float hw = width / 2;
            var pb = new PartBuilder();
            Vector2 P(float r, float y) => new Vector2(r, y);
            var prof = new List<Vector2> { P(rb, -hw * 0.8f), P(rb + 0.03f, -hw * 0.96f), P(R - 0.08f, -hw), P(R - 0.025f, -hw * 0.9f), P(R, -hw * 0.68f),
                P(R, hw * 0.68f), P(R - 0.025f, hw * 0.9f), P(R - 0.08f, hw), P(rb + 0.03f, hw * 0.96f), P(rb, hw * 0.8f) };
            pb.Add(Geo.Lathe(prof, 36).RotateZ(Mathf.PI / 2), MATS.rubber);
            pb.Add(Geo.Cylinder(rb, rb, width * 0.9f, 24).RotateZ(Mathf.PI / 2), BM.rim);
            pb.Add(Geo.Cylinder(0.09f, 0.11f, width * 1.05f, 12).RotateZ(Mathf.PI / 2), MATS.dark);
            if (cap)
            {
                var cg = new PartBuilder();
                float x0 = hw * 0.93f;
                cg.Add(Geo.Ring(0.232f, 0.298f, 40).RotateY(Mathf.PI / 2), BM.capChrome, x0 + 0.004f, 0, 0);
                var dome = Geo.Lathe(new List<Vector2> { P(0.238f, 0), P(0.215f, 0.02f), P(0.17f, 0.038f), P(0.11f, 0.05f), P(0.0f, 0.056f) }, 40);
                cg.Add(dome.RotateZ(-Mathf.PI / 2), BM.capChrome, x0, 0, 0);
                for (int i = 0; i < 22; i++)
                {
                    float a = i / 22f * Mathf.PI * 2, r = 0.203f;
                    cg.Box(MATS.dark, 0.008f, 0.042f, 0.017f, x0 + 0.03f, Mathf.Cos(a) * r, Mathf.Sin(a) * r, a, 0, 0);
                }
                cg.Add(Geo.Circle(0.094f, 32).RotateY(Mathf.PI / 2), BM.cap, x0 + 0.06f, 0, 0);
                var capG = new GameObject("Radkappe").transform;
                capG.SetParent(spin, false);
                if (side < 0) capG.SetRot(Th.Yaw(Mathf.PI));
                cg.Build(capG);
            }
            else
            {
                for (int i = 0; i < 10; i++)
                {
                    float a = i / 10f * Mathf.PI * 2;
                    foreach (int sx in new[] { -1, 1 })
                        pb.Add(Geo.Cylinder(0.014f, 0.014f, 0.03f, 6).RotateZ(Mathf.PI / 2), MATS.steel, sx * hw * 0.48f, Mathf.Cos(a) * 0.14f, Mathf.Sin(a) * 0.14f);
                }
            }
            pb.Build(spin);
            var tread = Geo.Cylinder(R + 0.003f, R + 0.003f, width * 1.32f, 36, 1, true).RotateZ(Mathf.PI / 2);
            Mats.Obj("Lauffläche", tread.ToMesh("Lauffläche"), MATS.tread, spin, true, false);
            return new Wheel { root = g, spin = spin };
        }

        static string SurfName(float mu, float sink) =>
            sink > 0.12f ? "Matsch" : mu >= 0.8f ? "Asphalt" : mu >= 0.62f ? "Schotter/Weg" : mu >= 0.5f ? "Wiese/Erde" : mu >= 0.34f ? "weicher Boden" : "rutschig";

        void Build()
        {
            var pb = new PartBuilder();
            Material B = BM.body, BK = BM.gloss, T = BM.trim;
            brakeMat = new Material(BM.brake);
            var BR = brakeMat;
            var ch = (chassis = Grp("Karosserie"));
            ch.SetParent(root, false);
            Vector3 p, n;
            float[][] A2(params float[] v) { var r = new float[v.Length / 2][]; for (int i = 0; i < r.Length; i++) r[i] = new[] { v[i * 2], v[i * 2 + 1] }; return r; }

            // =====================================================================
            // FRONT: gerundete Schale mit Farbzonen
            // =====================================================================
            var FS = new Shell(1,
                A2(0.27f, -0.06f, 0.31f, -0.015f, 0.38f, 0, 0.85f, 0, 0.95f, -0.006f, 1.24f, -0.03f, 2.3f, -0.085f, 2.82f, -0.11f, 2.92f, -0.14f, 2.99f, -0.18f, 3.04f, -0.23f, 3.08f, -0.33f),
                A2(0.27f, 0.2f, 0.6f, 0.24f, 2.9f, 0.21f, 3.08f, 0.1f), 0.05f);
            const float WB = 1.34f; // Unterkante Frontscheibe
            Func<float, float> ybk = (u) => 1.0f + 0.06f * SS(0.85f, 1.5f, Mathf.Abs(u)); // Unterkante Maske, außen etwas höher
            void TubeOn(Material mat, float r, float u0, float u1, Func<float, float> y, float off, int nn)
            {
                var pts = new float[nn + 1][];
                for (int i = 0; i <= nn; i++) { float u = u0 + (u1 - u0) * i / nn; pts[i] = V(FS.Point(u, y(u), off)); }
                pb.Tube(mat, r, pts, 6);
            }
            pb.Add(FS.GY(-3, 3, 72, Shell.K(0.27f), ybk, 12), B); // Gesicht + Stoßfänger
            pb.Add(FS.GY(-3, 3, 72, ybk, Shell.K(WB), 4), BK); // schwarze Maske
            pb.Add(FS.G(-2.55f, 2.55f, 48, WB, 2.3f, 6), BM.wind); // Panorama-Frontscheibe
            foreach (int s in new[] { -1, 1 }) pb.Add(FS.G(s < 0 ? -3 : 2.55f, s < 0 ? -2.55f : 3, 3, WB, 2.92f, 8), BK); // A-Säulen
            pb.Add(FS.G(-2.55f, 2.55f, 48, 2.3f, 2.92f, 4), BK); // Siebdruck oben mit Zielanzeige
            pb.Add(FS.G(-3, 3, 64, 2.92f, 3.08f, 6), B); // Dachkappe
            pb.Add(FS.Cap(3.08f), B);
            pb.Add(FS.Cap(0.27f), T);
            // Stufe in der Maske mit Lichtkante
            TubeOn(BK, 0.032f, -2.35f, 2.35f, Shell.K(1.165f), 0.022f, 48);
            TubeOn(BM.chrome, 0.004f, -1.4f, 1.4f, Shell.K(1.196f), 0.044f, 32);
            // Radarblende unten in der Mitte der Maske
            p = FS.Point(0, 1.07f);
            pb.RBox(BK, 0.48f, 0.165f, 0.05f, 0.02f, 0, 1.07f, p.z - 0.008f);
            pb.RBox(BM.chrome, 0.44f, 0.012f, 0.014f, 0.005f, 0, 1.142f, p.z + 0.012f);
            // Chromleiste an der Unterkante der Maske
            foreach (int s in new[] { -1, 1 })
                pb.Add(FS.GY(s < 0 ? -1.6f : 0.25f, s < 0 ? -0.25f : 1.6f, 24, (u) => ybk(u) - 0.028f, (u) => ybk(u) - 0.008f, 1, 0.004f), BM.chrome);
            // Fugen: Mittelteil gegen die Eckteile
            foreach (int s in new[] { -1, 1 })
            {
                Func<float, float> f = (y) => s * (0.84f + 0.1f * SS(0.72f, 1.06f, y));
                pb.Add(FS.GU((y) => f(y) - 0.004f, (y) => f(y) + 0.004f, 1, 0.27f, 1.06f, 10, 0.003f), BM.seam);
            }
            // Scheinwerfer: schmal, nach außen ansteigend, um die Ecke gezogen
            Func<float, float> hlBot = (u) => 0.47f + 0.16f * SS(0.56f, 1.7f, Mathf.Abs(u));
            Func<float, float> hlTop = (u) => 0.6f + 0.2f * SS(0.56f, 1.55f, Mathf.Abs(u));
            foreach (int s in new[] { -1, 1 })
            {
                (float, float) R(float a, float b) => s > 0 ? (a, b) : (-b, -a);
                Geo HL(float a, float b, int nu, Func<float, float> y0, Func<float, float> y1, int ny, float off) { var (u0, u1) = R(a, b); return FS.GY(u0, u1, nu, y0, y1, ny, off); }
                pb.Add(HL(0.56f, 1.78f, 30, hlBot, hlTop, 3, 0.007f), BK);
                pb.Add(HL(0.6f, 1.72f, 24, (u) => hlBot(u) + 0.012f, (u) => hlTop(u) - 0.012f, 2, 0.01f), BM.lens);
                // LED-Lichtleiter als J: an der Unterkante entlang und außen hoch
                pb.Add(HL(0.6f, 1.66f, 24, (u) => hlBot(u) + 0.008f, (u) => hlBot(u) + 0.026f, 1, 0.013f), BM.drl);
                pb.Add(HL(1.63f, 1.69f, 2, (u) => hlBot(u) + 0.01f, (u) => hlTop(u) - 0.018f, 3, 0.013f), BM.drl);
                pb.Add(HL(1.4f, 1.6f, 4, (u) => hlTop(u) - 0.05f, (u) => hlTop(u) - 0.024f, 1, 0.012f), MATS.beacon);
                // Projektionsmodule in schwarzen Ringen
                foreach (var (uu, rr) in new[] { (0.92f, 0.03f), (1.18f, 0.034f) })
                {
                    float yy = (hlBot(uu) + hlTop(uu)) / 2 + 0.006f;
                    p = FS.Point(s * uu, yy, 0.013f);
                    n = FS.Normal(s * uu, yy);
                    var mtx = Matrix4x4.TRS(p, Quaternion.LookRotation(-n, Vector3.up), Vector3.one);
                    pb.AddM(Geo.Cylinder(rr, rr, 0.02f, 16).RotateX(Mathf.PI / 2), BM.projector, mtx);
                    pb.AddM(Geo.Torus(rr + 0.006f, 0.007f, 6, 18), BM.chrome, mtx);
                }
                // Kante unter dem Scheinwerfer
                pb.Add(HL(0.62f, 2.2f, 24, (u) => hlBot(u) - 0.026f, (u) => hlBot(u) - 0.019f, 1, 0.004f), BM.seam);
            }
            // Grill-Band zwischen den Scheinwerfern (drei Felder)
            pb.Add(FS.G(-0.58f, 0.58f, 18, 0.474f, 0.6f, 2, 0.007f), BK);
            foreach (float x in new[] { -0.2f, 0.2f })
            {
                float u = FS.UAt(x, 0.54f);
                pb.Add(FS.G(u - 0.003f, u + 0.003f, 1, 0.477f, 0.598f, 1, 0.009f), BM.seam);
            }
            // Kennzeichen, Schriftzug
            p = FS.Point(0, 0.39f, 0.012f);
            pb.Box(BM.plate, 0.52f, 0.11f, 0.012f, 0, 0.39f, p.z);
            pb.Box(T, 0.55f, 0.13f, 0.012f, 0, 0.39f, p.z - 0.006f);
            p = FS.Point(0, 0.77f);
            pb.Add(Lettering("IVECO", 0.13f, 0.012f, 1.12f), BM.logo, 0, 0.77f, p.z - 0.002f);
            // Scheibenwischer in Parkstellung
            foreach (var (x0, x1) in new[] { (-0.95f, 0.05f), (0.12f, 0.98f) })
            {
                p = FS.Point(FS.UAt((x0 + x1) / 2, WB + 0.06f), WB + 0.06f, 0.025f);
                pb.Box(T, x1 - x0, 0.022f, 0.018f, (x0 + x1) / 2, WB + 0.06f, p.z, 0, 0, 0.04f);
                pb.Box(T, 0.28f, 0.035f, 0.03f, x0 + 0.14f, WB + 0.03f, p.z - 0.01f, 0, 0, 0.18f);
            }
            // Spiegel an gebogenen Armen vom Dach: Türseite weit ausgestellt, Fahrerseite dicht an der Scheibe
            foreach (int sx in new[] { -1, 1 })
            {
                float X = sx < 0 ? 1.66f : 1.48f;
                var arm = sx < 0
                    ? P3(-1.16f, 3.0f, ZF - 0.32f, -1.42f, 2.99f, ZF - 0.1f, -1.6f, 2.92f, ZF + 0.12f, -1.66f, 2.74f, ZF + 0.28f)
                    : P3(1.16f, 3.0f, ZF - 0.32f, 1.36f, 2.98f, ZF - 0.12f, 1.46f, 2.9f, ZF + 0.14f, 1.48f, 2.72f, ZF + 0.3f);
                pb.Tube(BK, 0.028f, arm, 8);
                pb.RBox(BK, 0.1f, 0.44f, 0.26f, 0.05f, sx * X, 2.45f, ZF + 0.32f);
                pb.Box(BM.glass, 0.02f, 0.38f, 0.21f, sx * X, 2.45f, ZF + 0.19f);
                pb.RBox(BK, 0.09f, 0.2f, 0.22f, 0.04f, sx * (X - 0.01f), 2.12f, ZF + 0.31f);
            }
            // Begrenzungsleuchten oben an den Ecken der Frontscheibe
            foreach (int sx in new[] { -1, 1 })
            {
                float u = FS.UAt(sx * 0.95f, 2.8f);
                p = FS.Point(u, 2.8f, 0.012f);
                pb.RBox(MATS.light, 0.07f, 0.026f, 0.02f, 0.008f, p.x, p.y, p.z);
            }

            // =====================================================================
            // HECK: Dachkappe mit hohen Bremsleuchten, große Heckscheibe, Logo-Band, Motorklappe mit Lüftungsgittern,
            // sichelförmige LED-Rückleuchten, Stoßfänger
            // =====================================================================
            var RS = new Shell(-1,
                A2(0.27f, -0.04f, 0.31f, -0.008f, 0.36f, 0.01f, 0.6f, 0.01f, 0.64f, 0, 1.8f, 0, 1.88f, 0.012f, 2.0f, 0.008f, 2.1f, -0.01f, 2.9f, -0.06f, 2.97f, -0.07f, 3.02f, -0.12f, 3.06f, -0.2f, 3.08f, -0.3f),
                A2(0.27f, 0.24f, 2.8f, 0.26f, 3.08f, 0.1f), 0.03f);
            // Querposition x -> Flächenparameter u (auch im Eckradius)
            float uX(Shell SH, float x, float y)
            {
                var d = SH.D(y);
                float a = d.a, r = d.r, axx = Mathf.Abs(x);
                float u = axx <= a ? axx / a : 1 + 2 / Mathf.PI * Mathf.Asin(Mathf.Min(1, (axx - a) / r));
                return Mathf.Sign(x) * u;
            }
            void Line(Shell SH, Material mat, float r, IList<Vector2> xy, float off, bool closed = false)
            {
                var pts = new List<float[]>();
                foreach (var q in xy) pts.Add(V(SH.Point(uX(SH, q.x, q.y), q.y, off)));
                if (closed) pts.Add(pts[0]);
                pb.Tube(mat, r, pts.ToArray(), 5);
            }
            List<Vector2> L2(params float[] v) { var l = new List<Vector2>(); for (int i = 0; i < v.Length; i += 2) l.Add(new Vector2(v[i], v[i + 1])); return l; }
            List<Vector2> RrXY(float x0, float y0, float x1, float y1, float r, int nn = 4)
            {
                var o = new List<Vector2>();
                foreach (var (cx, cy, a0) in new[] { (x1 - r, y0 + r, -Mathf.PI / 2), (x1 - r, y1 - r, 0f), (x0 + r, y1 - r, Mathf.PI / 2), (x0 + r, y0 + r, Mathf.PI) })
                    for (int i = 0; i <= nn; i++) { float t = a0 + i / (float)nn * (Mathf.PI / 2); o.Add(new Vector2(cx + r * Mathf.Cos(t), cy + r * Mathf.Sin(t))); }
                return o;
            }
            // Heckscheibe: unten 2,10 m, oben 2,92 m, Seiten fast senkrecht, Ecken unten r 0,2 / oben r 0,05
            const float WY0 = 2.1f, WY1 = 2.92f;
            float xW(float y)
            {
                float x = 0.97f + 0.04f * (y - WY0) / (WY1 - WY0);
                const float rb = 0.2f, rt = 0.05f;
                if (y < WY0 + rb) x -= rb - Mathf.Sqrt(Mathf.Max(0, rb * rb - (WY0 + rb - y) * (WY0 + rb - y)));
                if (y > WY1 - rt) x -= rt - Mathf.Sqrt(Mathf.Max(0, rt * rt - (y - (WY1 - rt)) * (y - (WY1 - rt))));
                return x;
            }
            float uW(float y) => uX(RS, xW(y), y);
            pb.Add(RS.G(-3, 3, 64, 0.27f, WY0, 18), B);
            pb.Add(RS.GU(Shell.K(-3), (y) => -uW(y), 10, WY0, WY1, 16), B);
            pb.Add(RS.GU(uW, Shell.K(3), 10, WY0, WY1, 16), B);
            pb.Add(RS.G(-3, 3, 64, WY1, 3.08f, 8), B);
            pb.Add(RS.GU((y) => -uW(y), uW, 24, WY0, WY1, 16, 0.002f), BM.rearGlass);
            pb.Add(RS.Cap(3.08f), B);
            pb.Add(RS.Cap(0.27f), T);
            // schwarzer Scheibenrahmen
            {
                var loop = new List<Vector2>();
                for (int i = 0; i <= 16; i++) { float y = WY0 + (WY1 - WY0) * i / 16; loop.Add(new Vector2(xW(y) + 0.008f, y)); }
                for (int i = 16; i >= 0; i--) { float y = WY0 + (WY1 - WY0) * i / 16; loop.Add(new Vector2(-xW(y) - 0.008f, y)); }
                Line(RS, BK, 0.01f, loop, 0.003f, true);
                // heller Scheibenrand unten (Fensterbank über dem Logo-Band)
                var sill = new List<Vector2>(loop.GetRange(28, loop.Count - 28));
                sill.AddRange(loop.GetRange(0, 6));
                Line(RS, BM.chrome, 0.006f, sill, 0.01f);
            }
            // Logo-Band unter der Scheibe mit geschwungener Fuge
            Line(RS, BM.seam, 0.004f, L2(-0.99f, 2.2f, -0.93f, 2.03f, -0.86f, 1.975f, 0.86f, 1.975f, 0.93f, 2.03f, 0.99f, 2.2f), 0.004f);
            p = RS.Point(0, 2.04f);
            pb.Add(Lettering("IVECO", 0.085f, 0.01f, 1.3f), BM.logo, 0, 2.04f, p.z + 0.004f, 0, Mathf.PI, 0);
            // hohe Bremsleuchten: flache Halbkuppeln auf den oberen Scheibenecken, rot mit weißer Mitte
            {
                List<Vector2> Dome(float w, float h)
                {
                    var sh = new List<Vector2> { new Vector2(-w / 2, 0) };
                    for (int i = 1; i < 16; i++) { float t = Mathf.PI - i / 16f * Mathf.PI; sh.Add(new Vector2(w / 2 * Mathf.Cos(t), h * Mathf.Pow(Mathf.Sin(t), 0.7f))); }
                    sh.Add(new Vector2(w / 2, 0));
                    return sh;
                }
                foreach (int s in new[] { -1, 1 })
                {
                    float x = s * 0.86f, y = WY1 - 0.012f;
                    p = RS.Point(uX(RS, x, y + 0.03f), y + 0.03f);
                    pb.Add(Geo.ExtrudeShape(Dome(0.24f, 0.062f), null, 0.02f, 0.008f, 0.006f, 2), BR, x, y, p.z - 0.004f, 0, Mathf.PI, 0);
                    pb.Add(Geo.ExtrudeShape(Dome(0.075f, 0.038f), null, 0.01f), MATS.light, x, y + 0.004f, p.z - 0.03f, 0, Mathf.PI, 0);
                }
            }
            // Motorklappe: Fugen, Schloss, vier Lüftungsgitter (gerippt, außen unten weit gerundet)
            Line(RS, BM.seam, 0.004f, L2(-1.06f, 1.25f, -1.06f, 1.83f, 1.06f, 1.83f, 1.06f, 1.25f), 0.003f);
            Line(RS, BM.seam, 0.004f, L2(-0.95f, 0.88f, 0.95f, 0.88f), 0.003f);
            p = RS.Point(uX(RS, -0.43f, 1.3f), 1.3f, 0.004f);
            pb.Cyl(BM.chrome, 0.02f, 0.02f, 0.012f, 14, -0.43f, 1.3f, p.z, Mathf.PI / 2, 0, 0);
            pb.Cyl(BK, 0.01f, 0.01f, 0.014f, 10, -0.43f, 1.3f, p.z - 0.002f, Mathf.PI / 2, 0, 0);
            {
                // Eckrundung: wie weit die Kante bei Höhe y nach innen rückt
                float Corner(float y, float yc, float r, bool up)
                {
                    float d = up ? y - (yc - r) : yc + r - y;
                    return d > 0 ? r - Mathf.Sqrt(Mathf.Max(0, r * r - d * d)) : 0;
                }
                // [y0, y1, Rippen, r innen-unten, r innen-oben, r außen-unten, r außen-oben]
                var LV = new[] { (1.43f, 1.58f, 3, 0.015f, 0.015f, 0.13f, 0.02f), (1.1f, 1.37f, 5, 0.02f, 0.11f, 0.16f, 0.02f) };
                const float XI = 0.56f, XO = 0.94f;
                foreach (int s in new[] { -1, 1 })
                    foreach (var (y0, y1, nr, rib, rit, rob, rot) in LV)
                    {
                        float xi(float y) => XI + Corner(y, y0, rib, false) + Corner(y, y1, rit, true);
                        float xo(float y) => XO - Corner(y, y0, rob, false) - Corner(y, y1, rot, true);
                        Func<float, float> ua = (y) => uX(RS, s * xi(y), y), ub = (y) => uX(RS, s * xo(y), y);
                        var lo = s > 0 ? ua : ub; var hi = s > 0 ? ub : ua;
                        pb.Add(RS.GU(lo, hi, 8, y0, y1, 12, 0.002f), BK);
                        for (int k = 0; k < nr; k++)
                        {
                            float ya = y0 + (y1 - y0) * (k + 0.12f) / nr, yb = y0 + (y1 - y0) * (k + 0.88f) / nr;
                            pb.Add(RS.GU(lo, hi, 8, ya, yb, 3, 0.004f), BM.louvre);
                        }
                        // Rand
                        var loop = new List<Vector2>();
                        for (int i = 0; i <= 10; i++) { float y = y0 + (y1 - y0) * i / 10; loop.Add(new Vector2(s * xo(y), y)); }
                        for (int i = 10; i >= 0; i--) { float y = y0 + (y1 - y0) * i / 10; loop.Add(new Vector2(s * xi(y), y)); }
                        Line(RS, BM.seam, 0.004f, loop, 0.004f, true);
                    }
            }
            // Rückleuchten: Sichel, oben schmal an der Ecke, unten breit nach innen gezogen
            float xIn(float y) => 1.13f - 0.25f * Mathf.Pow(U.Clamp(1 - (y - 0.62f) / 0.83f, 0, 1), 2.2f);
            foreach (int s in new[] { -1, 1 })
            {
                Geo RU(Func<float, float> fa, Func<float, float> fb, int nu, float y0, float y1, int ny, float off) =>
                    s > 0 ? RS.GU(fa, fb, nu, y0, y1, ny, off) : RS.GU((y) => -fb(y), (y) => -fa(y), nu, y0, y1, ny, off);
                Func<float, float> uIn(float dx) => (y) => uX(RS, xIn(y) + dx, y);
                pb.Add(RU(uIn(0), Shell.K(1.82f), 10, 0.62f, 1.45f, 18, 0.006f), BM.tailLens);
                pb.Add(RU(uIn(0.02f), uIn(0.042f), 1, 0.64f, 1.43f, 18, 0.009f), BR);
                pb.Add(RU(uIn(0.07f), uIn(0.088f), 1, 0.66f, 1.37f, 16, 0.009f), BR);
                pb.Add(RU(Shell.K(1.72f), Shell.K(1.8f), 2, 0.7f, 1.36f, 6, 0.009f), BM.lens);
                pb.Add(RU(uIn(0.12f), Shell.K(1.7f), 6, 0.645f, 0.7f, 1, 0.008f), BM.lens);
            }
            // Stoßfänger: Oberkante, schräge Fugen, Abschlepphaken-Deckel, Parksensoren
            pb.Add(RS.G(-3, 3, 64, 0.615f, 0.622f, 1, 0.003f), BM.seam);
            foreach (int s in new[] { -1, 1 }) Line(RS, BM.seam, 0.004f, L2(s * 0.95f, 0.615f, s * 1.0f, 0.3f), 0.003f);
            Line(RS, BM.seam, 0.004f, RrXY(-0.21f, 0.34f, 0.21f, 0.54f, 0.05f), 0.003f, true);
            foreach (float x in new[] { -0.75f, -0.32f, 0.32f, 0.75f })
            {
                p = RS.Point(uX(RS, x, 0.47f), 0.47f, 0.002f);
                pb.Cyl(T, 0.013f, 0.013f, 0.008f, 10, x, 0.47f, p.z, Mathf.PI / 2, 0, 0);
            }
            // Kennzeichen in flacher Mulde
            Line(RS, BM.seam, 0.004f, L2(-0.8f, 0.622f, -0.72f, 0.8f, 0.72f, 0.8f, 0.8f, 0.622f), 0.003f);
            p = RS.Point(0, 0.715f, 0.012f);
            pb.Box(BM.plate, 0.52f, 0.11f, 0.012f, 0, 0.715f, p.z, 0, Mathf.PI, 0);
            pb.Box(T, 0.55f, 0.13f, 0.012f, 0, 0.715f, p.z + 0.006f);
            // Auspuff links unter dem Stoßfänger
            pb.Cyl(MATS.steel, 0.055f, 0.055f, 0.3f, 12, 0.95f, 0.28f, ZR + 0.12f, Mathf.PI / 2, 0, 0);
            // Rückfahrkamera, rote Rückstrahler
            p = RS.Point(0, 2.99f);
            pb.RBox(BK, 0.09f, 0.05f, 0.07f, 0.02f, 0, 2.99f, p.z - 0.02f);
            pb.Cyl(BM.glass, 0.014f, 0.014f, 0.01f, 10, 0, 2.985f, p.z - 0.056f, Mathf.PI / 2, 0, 0);
            foreach (int sx in new[] { -1, 1 }) pb.Box(BM.tailLens, 0.008f, 0.05f, 0.09f, sx * (HW + 0.004f), 0.5f, ZR + 0.55f);
            // Liniennummer hinter der Heckscheibe
            pb.Box(T, 0.46f, 0.26f, 0.06f, -0.52f, 2.64f, ZR + 0.16f);

            // =====================================================================
            // SEITENWÄNDE
            // =====================================================================
            List<float[]> ArchPts(float c, int dirz)
            {
                var o = new List<float[]>();
                for (int i = 0; i <= 14; i++)
                {
                    float t = dirz > 0 ? Mathf.PI - Mathf.PI * i / 14 : Mathf.PI * i / 14;
                    o.Add(new[] { c + ARCH_R * Mathf.Cos(t), WR + ARCH_R * Mathf.Sin(t) });
                }
                return o;
            }
            // Unterkante einer Wandfläche von za nach zb mit Radausschnitten
            List<float[]> Bottom(float za, float zb)
            {
                var o = new List<float[]> { new[] { za, SKIRT } };
                foreach (float c in ARCHES)
                    if (c - ARCH_R > za && c + ARCH_R < zb)
                    {
                        o.Add(new[] { c - ARCH_R, SKIRT });
                        o.AddRange(ArchPts(c, 1));
                        o.Add(new[] { c + ARCH_R, SKIRT });
                    }
                o.Add(new[] { zb, SKIRT });
                return o;
            }
            float[][] Cat(List<float[]> a, params float[] rest) { var l = new List<float[]>(a); for (int i = 0; i < rest.Length; i += 2) l.Add(new[] { rest[i], rest[i + 1] }); return l.ToArray(); }
            const float ZK0 = 4.85f, ZK1 = 3.5f; // Keil unter dem Fahrerfenster
            foreach (char side in new[] { 'L', 'R' })
            {
                int sx = side == 'L' ? 1 : -1;
                float X0 = sx * (HW - 0.02f);
                if (side == 'L')
                {
                    pb.ProfileX(B, Cat(Bottom(ZSR, ZSF), ZSF, 1.0f, ZK0, 1.0f, ZK1, SILL, ZSR, SILL), 0.04f, X0);
                    pb.ProfileX(BK, A2(ZSF, 1.0f, ZK0, 1.0f, ZK1, SILL, ZSF, SILL), 0.025f, HW - 0.045f);
                }
                else
                {
                    foreach (var (za, zb) in new (float, float)[] { (ZSR, DOORS[0].z0), (DOORS[0].z1, DOORS[1].z0) })
                        pb.ProfileX(B, Cat(Bottom(za, zb), zb, SILL, za, SILL), 0.04f, X0);
                }
                // Radlauf-Gummilippe, Radlaufblende, Schmutzfänger, Radhausschale
                foreach (float c in ARCHES)
                {
                    var pts = new List<float[]> { new[] { sx * (HW + 0.004f), SKIRT, c + ARCH_R + 0.005f } };
                    for (int i = 0; i <= 16; i++)
                    {
                        float t = Mathf.PI * i / 16;
                        pts.Add(new[] { sx * (HW + 0.004f), WR + (ARCH_R + 0.005f) * Mathf.Sin(t), c + (ARCH_R + 0.005f) * Mathf.Cos(t) });
                    }
                    pts.Add(new[] { sx * (HW + 0.004f), SKIRT, c - ARCH_R - 0.005f });
                    pb.Tube(T, 0.018f, pts.ToArray(), 6);
                    var flare = Geo.Ring(ARCH_R + 0.004f, ARCH_R + 0.062f, 28, 1, 0, Mathf.PI).RotateY(sx > 0 ? Mathf.PI / 2 : -Mathf.PI / 2);
                    pb.Add(flare, BM.flap, sx * (HW + 0.007f), WR, c);
                    foreach (int e in new[] { -1, 1 }) pb.Box(BM.flap, 0.012f, WR - SKIRT + 0.01f, 0.058f, sx * (HW + 0.007f), (WR + SKIRT) / 2, c + e * (ARCH_R + 0.033f));
                    bool front = c == AXF;
                    pb.Box(BM.flap, front ? 0.3f : 0.62f, 0.34f, 0.015f, sx * (front ? 1.08f : 0.92f), SKIRT - 0.08f, c - ARCH_R + 0.02f);
                    float xi = front ? 0.9f : 0.58f, ll = HW - xi;
                    pb.Add(Geo.Cylinder(ARCH_R, ARCH_R, ll, 18, 1, true, 0, Mathf.PI), BM.liner, sx * (xi + ll / 2), WR, c, 0, 0, Mathf.PI / 2);
                    pb.Box(BM.liner, 0.03f, WR + ARCH_R - SKIRT, 2 * ARCH_R, sx * xi, (SKIRT + WR + ARCH_R) / 2, c);
                    foreach (int e in new[] { -1, 1 }) pb.Box(BM.liner, ll, WR - SKIRT + 0.02f, 0.03f, sx * (xi + ll / 2), (WR + SKIRT) / 2, c + e * ARCH_R);
                }
                // Fensterband: Scheiben, schwarze Säulen, Kippfenster
                float XG = sx * (HW - 0.008f);
                var panes = side == 'L'
                    ? new[] { (ZSR + 0.3f, -4.6f), (-4.6f, -3.4f), (-3.4f, -2.1f), (-2.1f, -0.85f), (-0.85f, 0.4f), (0.4f, 1.75f), (1.75f, 3.05f), (3.05f, 4.5f) }
                    : new[] { (ZSR + 0.3f, -4.6f), (-4.6f, -3.4f), (-3.4f, -2.1f), (-2.1f, DOORS[0].z0 - 0.03f), (DOORS[0].z1 + 0.03f, 1.95f), (1.95f, 3.2f), (3.2f, DOORS[1].z0 - 0.03f) };
                for (int i = 0; i < panes.Length; i++)
                {
                    var (a, b) = panes[i];
                    pb.Box(BM.sideGlass, 0.02f, WT - SILL - 0.02f, b - a - 0.04f, XG, (WT + SILL) / 2, (a + b) / 2);
                    pb.Box(BK, 0.03f, WT - SILL, 0.06f, sx * (HW - 0.012f), (WT + SILL) / 2, a);
                    pb.Box(BK, 0.03f, WT - SILL, 0.06f, sx * (HW - 0.012f), (WT + SILL) / 2, b);
                    if (i == 2 || i == 5)
                    {
                        // Kippfenster oben: schmaler Rahmen rundum, Griffleiste
                        float zc = (a + b) / 2, Lk = b - a - 0.16f;
                        pb.Box(BK, 0.03f, 0.03f, Lk, sx * (HW - 0.002f), 2.42f, zc);
                        pb.Box(BK, 0.03f, 0.022f, Lk, sx * (HW - 0.002f), WT - 0.04f, zc);
                        foreach (int e in new[] { -1, 1 }) pb.Box(BK, 0.03f, WT - 2.42f - 0.04f, 0.022f, sx * (HW - 0.002f), (WT + 2.42f) / 2 - 0.02f, zc + e * Lk / 2);
                        pb.Box(T, 0.03f, 0.018f, 0.16f, sx * (HW + 0.002f), 2.44f, zc);
                    }
                }
                // schwarze C-Säule hinten
                pb.Box(BK, 0.03f, WT - SILL, 0.3f, sx * (HW - 0.012f), (WT + SILL) / 2, ZSR + 0.15f);
                // Gummi unter dem Fensterband (nicht an den Türen)
                var sillSegs = side == 'L' ? new (float, float)[] { (ZSR, ZSF) } : new (float, float)[] { (ZSR, DOORS[0].z0), (DOORS[0].z1, DOORS[1].z0) };
                foreach (var (a, b) in sillSegs) pb.Box(BK, 0.035f, 0.035f, b - a, sx * (HW - 0.01f), SILL + 0.005f, (a + b) / 2);
                pb.Box(BK, 0.03f, FRIT - WT, ZSF - ZSR, sx * (HW - 0.012f), (FRIT + WT) / 2, (ZSF + ZSR) / 2);
                // Seitenmarkierungsleuchten unten, Seitenblinker hinter der Vorderachse
                var marks = side == 'L' ? new[] { 5.2f, 2.1f, 0.9f, -0.6f, -1.7f, -4.3f, -5.4f } : new[] { 2.1f, 1.2f, -1.7f, -4.3f, -5.45f };
                foreach (float zz in marks) pb.Box(MATS.beacon, 0.02f, 0.045f, 0.1f, sx * (HW + 0.006f), 0.4f, zz);
                pb.Box(MATS.beacon, 0.02f, 0.05f, 0.13f, sx * (HW + 0.006f), 1.05f, AXF - 0.95f);
                // Kamera-/Leuchtengehäuse über dem Vorderrad
                pb.RBox(BK, 0.05f, 0.1f, 0.28f, 0.03f, sx * (HW + 0.02f), WR + ARCH_R + 0.2f, AXF + 0.45f);
                if (sx < 0)
                {
                    // Türtaster (gelb mit dunkler Mitte) und Rollstuhltaster neben den Türen
                    foreach (var d in DOORS)
                    {
                        float zb = d.z0 - 0.12f;
                        pb.Cyl(BM.yellow, 0.04f, 0.04f, 0.02f, 14, -(HW + 0.01f), 1.2f, zb, 0, 0, Mathf.PI / 2);
                        pb.Cyl(T, 0.022f, 0.022f, 0.024f, 12, -(HW + 0.012f), 1.2f, zb, 0, 0, Mathf.PI / 2);
                    }
                    pb.Cyl(BM.pict, 0.03f, 0.03f, 0.02f, 12, -(HW + 0.01f), 1.0f, DOORS[0].z0 - 0.12f, 0, 0, Mathf.PI / 2);
                }
                // Klappenfugen der Seitenverkleidung
                var seams = side == 'L' ? new[] { 2.62f, 1.75f, 0.35f, -0.93f, -1.6f, -3.66f, -4.45f, -4.96f } : new[] { 2.62f, 1.75f, -1.6f, -1.05f };
                foreach (float zz in seams) pb.Box(BM.seam, 0.006f, SILL - SKIRT - 0.08f, 0.01f, sx * (HW + 0.002f), (SILL + SKIRT) / 2 - 0.02f, zz);
            }
            // Fahrerfenster links: tiefer gezogen, mit Schiebefenster
            pb.Box(BM.wind, 0.02f, WT - 1.05f, ZSF - 4.5f - 0.04f, HW - 0.008f, (WT + 1.05f) / 2, (ZSF + 4.5f) / 2);
            pb.Box(BK, 0.03f, 0.03f, 0.55f, HW - 0.004f, 1.92f, 4.5f + 0.275f);
            pb.Box(BK, 0.03f, WT - 1.92f, 0.03f, HW - 0.004f, (WT + 1.92f) / 2, 5.05f);
            // Kühlergitter hinten rechts (Lamellen)
            pb.RBox(T, 2.1f, 0.9f, 0.03f, 0.08f, -(HW + 0.004f), 0.88f, -4.48f, 0, Mathf.PI / 2, 0);
            for (int i = 0; i < 13; i++) pb.RBox(B, 2.02f, 0.054f, 0.034f, 0.024f, -(HW + 0.014f), 0.48f + i * 0.067f, -4.48f, 0, Mathf.PI / 2, 0);
            // kleiner Lufteinlass links hinten im Fensterband
            pb.Box(T, 0.02f, 0.16f, 0.26f, HW + 0.002f, 1.66f, -5.2f);
            for (int i = 0; i < 4; i++) pb.Box(BK, 0.025f, 0.018f, 0.24f, HW + 0.006f, 1.6f + i * 0.04f, -5.2f);

            // =====================================================================
            // DACH: gerundete Längskanten, Klimaanlage, Dachluken
            // =====================================================================
            pb.RBox(B, ZSF - ZSR + 0.04f, 0.34f, 2 * HW, RR, 0, ROOF - 0.17f, (ZSF + ZSR) / 2, 0, Mathf.PI / 2, 0);
            {
                const float ZA = 1.5f, LA = 3.7f;
                pb.RBox(B, LA, 0.24f, 1.9f, 0.11f, 0, ROOF + 0.11f, ZA, 0, Mathf.PI / 2, 0);
                pb.RBox(B, 1.9f, 0.24f, LA, 0.11f, 0, ROOF + 0.11f, ZA);
                foreach (float z in new[] { ZA - 1.1f, ZA, ZA + 1.1f })
                {
                    pb.Cyl(T, 0.25f, 0.25f, 0.02f, 24, 0, ROOF + 0.232f, z);
                    for (int k = 0; k < 6; k++) pb.Box(BM.seam, 0.48f, 0.012f, 0.014f, 0, ROOF + 0.244f, z - 0.19f + k * 0.076f);
                    pb.Cyl(BM.seam, 0.06f, 0.06f, 0.03f, 10, 0, ROOF + 0.246f, z);
                }
                foreach (int sx in new[] { -1, 1 })
                {
                    pb.Box(T, 0.02f, 0.1f, LA - 0.8f, sx * 0.952f, ROOF + 0.1f, ZA);
                    for (int k = 0; k < 18; k++) pb.Box(BM.seam, 0.024f, 0.08f, 0.012f, sx * 0.955f, ROOF + 0.1f, ZA - (LA - 0.9f) / 2 + k * ((LA - 0.9f) / 17));
                }
            }
            foreach (float z in new[] { 4.1f, -2.6f })
            {
                pb.RBox(BM.seam, 0.85f, 0.06f, 0.85f, 0.03f, 0, ROOF + 0.02f, z);
                pb.RBox(BM.glass, 0.6f, 0.02f, 0.6f, 0.01f, 0, ROOF + 0.055f, z);
            }
            pb.Cyl(BK, 0.015f, 0.02f, 0.12f, 6, 0.2f, ROOF + 0.06f, 5.1f); // Antenne
            // Unterboden zwischen den Rädern
            pb.Box(T, 1.1f, 0.06f, LEN - 0.6f, 0, 0.29f, 0);
            pb.Box(T, 2.2f, 0.06f, ZSF - AXF - 0.7f, 0, 0.29f, (ZSF + AXF + 0.7f) / 2);
            pb.Box(T, 2.2f, 0.06f, AXR - 0.7f - ZSR, 0, 0.29f, (AXR - 0.7f + ZSR) / 2);
            pb.Box(T, 2.2f, 0.06f, AXF - AXR - 1.4f, 0, 0.29f, (AXF + AXR) / 2);

            // =====================================================================
            // INNENRAUM
            // =====================================================================
            var F = BM.floor;
            void Slab(float z0, float z1, float y0, float y1)
            {
                float z = z0;
                foreach (float a in ARCHES)
                {
                    float c0 = a - 0.65f, c1 = a + 0.65f;
                    if (c1 < z0 || c0 > z1) continue;
                    if (c0 > z) pb.Box(F, 2.44f, y1 - y0, c0 - z, 0, (y0 + y1) / 2, (z + c0) / 2);
                    pb.Box(F, a == AXF ? 1.8f : 1.16f, y1 - y0, Mathf.Min(c1, z1) - Mathf.Max(c0, z), 0, (y0 + y1) / 2, (Mathf.Max(c0, z) + Mathf.Min(c1, z1)) / 2);
                    z = Mathf.Min(c1, z1);
                }
                if (z1 > z) pb.Box(F, 2.44f, y1 - y0, z1 - z, 0, (y0 + y1) / 2, (z + z1) / 2);
            }
            Slab(-1.0f, ZSF, FLOOR - 0.05f, FLOOR);
            Slab(ZSR, -1.45f, 0.3f, FLOOR_R);
            pb.Box(F, 2.44f, (FLOOR + FLOOR_R) / 2 - 0.3f, 0.45f, 0, ((FLOOR + FLOOR_R) / 2 + 0.3f) / 2, -1.225f); // Stufe
            pb.Box(BM.pole, 2.44f, 0.02f, 0.04f, 0, (FLOOR + FLOOR_R) / 2 + 0.03f, -1.06f);
            pb.Box(BM.pole, 2.44f, 0.02f, 0.04f, 0, FLOOR_R + 0.01f, -1.36f);
            // Innenverkleidung unter den Fenstern, Decke mit Lichtbändern
            foreach (char side in new[] { 'L', 'R' })
            {
                int sx = side == 'L' ? 1 : -1;
                var gaps = new List<(float z0, float z1)>();
                if (side == 'R') gaps.AddRange(DOORS);
                foreach (float a in ARCHES) gaps.Add((a - 0.65f, a + 0.65f));
                gaps.Sort((u, v) => u.z0.CompareTo(v.z0));
                gaps.Add((ZSF - 0.05f, ZSF));
                float z = ZSR;
                foreach (var d in gaps)
                {
                    if (d.z0 - z > 0.05f) pb.Box(BM.wall, 0.03f, SILL - FLOOR, d.z0 - z, sx * (HW - 0.07f), (SILL + FLOOR) / 2, (z + d.z0) / 2);
                    z = d.z1;
                }
                foreach (var (a, b) in side == 'L' ? new (float, float)[] { (ZSR, 4.45f) } : new (float, float)[] { (ZSR, DOORS[0].z0), (DOORS[0].z1, DOORS[1].z0) })
                    pb.Box(BM.wall, 0.12f, 0.04f, b - a, sx * (HW - 0.1f), SILL - 0.01f, (a + b) / 2); // Fensterbank
                pb.Box(BM.ceil, 0.45f, 0.03f, ZSF - ZSR, sx * (HW - 0.24f), 2.62f, (ZSF + ZSR) / 2, 0, 0, sx * 0.35f); // Voute
                pb.Box(BM.led, 0.1f, 0.012f, LEN - 1.4f, sx * 0.72f, 2.55f, -0.2f);
                pb.Tube(BM.pole, 0.018f, P3(sx * 0.62f, 2.1f, 4.3f, sx * 0.62f, 2.1f, -5.4f), 6);
            }
            pb.Box(BM.ceil, 1.9f, 0.03f, ZSF - ZSR, 0, 2.58f, (ZSF + ZSR) / 2);
            // Radkästen innen
            foreach (int sx in new[] { -1, 1 })
            {
                pb.RBox(BM.wall, 0.4f, 0.08f, 1.3f, 0.04f, sx * 1.07f, WR + ARCH_R + 0.04f, AXF);
                pb.RBox(BM.wall, 0.72f, 0.08f, 1.3f, 0.04f, sx * 0.91f, WR + ARCH_R + 0.04f, AXR);
            }
            // Sitze: 2+2, vorn niederflurig, hinten auf dem Podest, Rückbank
            void Seat(float x, float y, float z)
            {
                pb.Box(BM.seatShell, 0.44f, 0.06f, 0.44f, x, y + 0.42f, z);
                pb.Box(BM.seat, 0.42f, 0.08f, 0.4f, x, y + 0.48f, z + 0.01f);
                pb.Box(BM.seatShell, 0.44f, 0.62f, 0.05f, x, y + 0.78f, z - 0.22f, -0.1f, 0, 0);
                pb.Box(BM.seat, 0.4f, 0.52f, 0.04f, x, y + 0.79f, z - 0.19f, -0.1f, 0, 0);
                pb.Box(BM.seatShell, 0.08f, 0.4f, 0.08f, x, y + 0.2f, z);
                pb.Tube(MATS.steel, 0.014f, P3(x - 0.16f, y + 1.08f, z - 0.25f, x + 0.16f, y + 1.08f, z - 0.25f), 6);
            }
            void Pair(int sx, float y, float z) { Seat(sx * 0.95f, y, z); Seat(sx * 0.5f, y, z); }
            Pair(1, 0.7f, AXF);
            Pair(-1, 0.7f, AXF);
            foreach (float z in new[] { 2.4f, 1.6f, 0.8f }) Pair(1, FLOOR, z);
            foreach (float z in new[] { 2.4f, 1.6f }) Pair(-1, FLOOR, z);
            foreach (float z in new[] { -1.9f, -2.7f, -3.5f, -4.3f, -5.1f }) { Pair(1, FLOOR_R, z); Pair(-1, FLOOR_R, z); }
            foreach (float x in new[] { -0.95f, -0.5f, 0, 0.5f, 0.95f }) Seat(x, FLOOR_R + 0.05f, -5.6f);
            // Klappsitz und Anlehnplatte im Rollstuhlbereich gegenüber der Mitteltür
            pb.Box(BM.seatShell, 0.04f, 0.5f, 1.1f, HW - 0.1f, 1.0f, -0.1f);
            pb.Box(BM.seat, 0.05f, 0.3f, 0.9f, HW - 0.13f, 1.05f, -0.1f);
            // senkrechte Haltestangen mit Haltewunschtasten
            void Pole(float x, float y0, float z)
            {
                pb.Tube(BM.pole, 0.02f, P3(x, y0, z, x, 2.58f, z), 8);
                pb.Box(MATS.tail, 0.05f, 0.06f, 0.05f, x, 1.35f, z + 0.03f);
            }
            foreach (var (x, z) in new[] { (-0.3f, 4.2f), (-0.95f, 4.33f), (-0.95f, 0.75f), (-0.95f, -0.65f), (0.3f, 1.2f), (-0.3f, 2.0f), (0.3f, -0.9f), (-0.3f, -0.9f) }) Pole(x, FLOOR, z);
            foreach (float z in new[] { -2.3f, -3.9f }) { Pole(0.3f, FLOOR_R, z); Pole(-0.3f, FLOOR_R, z); }

            // ---------- Fahrerplatz: Armaturenbrett anthrazit/schiefergrau, Kombiinstrument, Seitenkonsole, Not-Aus ----------
            Material D1 = BM.dashTop, D2 = BM.dashLow, KB = BM.btn;
            // Podest mit Alu-Kantenschutz
            pb.Box(F, 1.0f, 0.24f, 1.3f, 0.72f, FLOOR + 0.12f, 5.1f);
            pb.Box(BM.chrome, 0.014f, 0.022f, 1.3f, 0.222f, FLOOR + 0.235f, 5.1f);
            pb.Box(BM.chrome, 1.0f, 0.022f, 0.014f, 0.72f, FLOOR + 0.235f, 4.452f);
            const float PT = FLOOR + 0.24f;
            // Fahrersitz: Stoff anthrazit, Luftfederung, hohe Lehne, rotes Gurtschloss
            pb.Cyl(KB, 0.07f, 0.11f, 0.26f, 10, 0.72f, PT + 0.13f, 4.95f);
            pb.RBox(KB, 0.44f, 0.06f, 0.44f, 0.02f, 0.72f, PT + 0.3f, 4.96f);
            pb.RBox(BM.fabric, 0.5f, 0.11f, 0.5f, 0.045f, 0.72f, PT + 0.39f, 4.98f);
            foreach (int sx in new[] { -1, 1 }) pb.RBox(BM.fabric, 0.07f, 0.05f, 0.46f, 0.02f, 0.72f + sx * 0.215f, PT + 0.46f, 4.98f);
            pb.RBox(BM.fabric, 0.5f, 0.72f, 0.13f, 0.05f, 0.72f, PT + 0.84f, 4.69f, -0.16f, 0, 0);
            foreach (int sx in new[] { -1, 1 }) pb.RBox(BM.fabric, 0.07f, 0.6f, 0.1f, 0.03f, 0.72f + sx * 0.215f, PT + 0.8f, 4.73f, -0.16f, 0, 0);
            pb.RBox(BM.fabric, 0.3f, 0.2f, 0.11f, 0.04f, 0.72f, PT + 1.33f, 4.61f, -0.16f, 0, 0);
            pb.Box(BM.redBtn, 0.035f, 0.02f, 0.05f, 0.43f, PT + 0.43f, 4.86f);
            // obere Ablage unter der Frontscheibe
            pb.RBox(D1, 2.3f, 0.07f, 0.4f, 0.03f, 0, 1.285f, 5.75f);
            // Türseite: Frontteil schiefergrau mit dunkler Leiste, Luftdüse und Handschuhfach-Fuge
            pb.RBox(D2, 1.3f, 0.9f, 0.24f, 0.05f, -0.5f, 0.8f, 5.83f);
            pb.Box(D1, 1.28f, 0.07f, 0.02f, -0.5f, 1.2f, 5.705f);
            pb.Box(KB, 0.24f, 0.07f, 0.02f, -0.2f, 1.11f, 5.705f);
            for (int i = 0; i < 5; i++) pb.Box(D1, 0.23f, 0.006f, 0.012f, -0.2f, 1.085f + i * 0.013f, 5.695f);
            pb.Box(BM.seam, 0.5f, 0.006f, 0.01f, -0.62f, 0.98f, 5.708f);
            pb.Box(BM.seam, 0.006f, 0.3f, 0.01f, -0.87f, 0.83f, 5.708f);
            pb.Box(BM.seam, 0.006f, 0.3f, 0.01f, -0.37f, 0.83f, 5.708f);
            // schräge Platte rechts neben dem Lenkrad: Luftdüse, Warnblinkschalter, Tasten
            {
                void P1(Material mat, float w, float h, float d, float lx, float ly, float lz, float rr = 0) => Pan(pb, 0.29f, 0.98f, 5.67f, 0, -0.5f, mat, w, h, d, lx, ly, lz, rr);
                P1(D1, 0.3f, 0.6f, 0.1f, 0, 0, 0, 0.03f);
                P1(KB, 0.17f, 0.08f, 0.02f, 0, 0.18f, -0.05f);
                for (int i = 0; i < 5; i++) P1(D1, 0.16f, 0.006f, 0.01f, 0, 0.155f + i * 0.012f, -0.058f);
                P1(KB, 0.08f, 0.2f, 0.02f, 0.06f, -0.06f, -0.05f);
                P1(BM.redBtn, 0.04f, 0.035f, 0.012f, 0.06f, 0.0f, -0.062f);
                for (int i = 0; i < 3; i++) P1(KB, 0.045f, 0.03f, 0.012f, 0.06f, -0.06f - i * 0.045f, -0.062f);
            }
            // Fahrerteil: Knieblende, Haube und Rahmen des Kombiinstruments
            pb.RBox(D2, 0.8f, 0.55f, 0.14f, 0.05f, 0.72f, PT + 0.3f, 5.67f);
            pb.RBox(D1, 0.82f, 0.18f, 0.32f, 0.05f, 0.72f, 1.2f, 5.72f);
            pb.Box(BM.gloss, 0.62f, 0.28f, 0.04f, 0.72f, 1.45f, 5.66f, 0.15f, 0, 0);
            {
                // gewölbte Haube über dem Kombiinstrument (überstehend, Seitenwangen)
                pb.Add(Geo.Cylinder(0.21f, 0.21f, 0.7f, 18, 1, true, -0.15f, 2.2f).RotateZ(Mathf.PI / 2), BM.dashTopDS, 0.72f, 1.4f, 5.69f);
                pb.Add(Geo.Cylinder(0.2f, 0.2f, 0.69f, 18, 1, true, -0.15f, 2.2f).RotateZ(Mathf.PI / 2), BM.dashTopDS, 0.72f, 1.4f, 5.69f);
                foreach (float x in new[] { 0.37f, 1.07f }) pb.Add(Geo.Circle(0.21f, 18, -0.15f, 2.2f).RotateY(-Mathf.PI / 2), BM.dashTopDS, x, 1.4f, 5.69f);
            }
            for (int i = 0; i < 8; i++)
            {
                pb.Box(KB, 0.036f, 0.02f, 0.016f, 0.57f + i * 0.043f, 1.32f, 5.585f);
                if (i % 3 == 1) pb.Box(MATS.light, 0.008f, 0.004f, 0.004f, 0.57f + i * 0.043f, 1.325f, 5.576f);
            }
            // Pedale (Bremse links, Fahrpedal rechts)
            pb.RBox(KB, 0.11f, 0.2f, 0.025f, 0.01f, 0.83f, PT + 0.14f, 5.5f, -0.75f, 0, 0);
            pb.RBox(KB, 0.08f, 0.24f, 0.025f, 0.01f, 0.6f, PT + 0.13f, 5.52f, -0.85f, 0, 0);
            // Seitenkonsole links
            pb.RBox(D2, 0.25f, 0.52f, 1.02f, 0.05f, 1.085f, PT + 0.26f, 5.22f);
            pb.RBox(D1, 0.28f, 0.05f, 1.02f, 0.02f, 1.08f, PT + 0.535f, 5.22f, -0.05f, 0, 0);
            pb.Box(KB, 0.2f, 0.2f, 0.02f, 1.08f, PT + 0.18f, 4.705f);
            // schräges Schalterfeld vorne auf der Konsole (3 Reihen), roter Kippschalter, Fahrstufen-Tasten D N R
            {
                void P2(Material mat, float w, float h, float d, float lx, float ly, float lz, float rr = 0) => Pan(pb, 1.075f, 1.17f, 5.5f, -0.32f, 0, mat, w, h, d, lx, ly, lz, rr);
                P2(D1, 0.27f, 0.1f, 0.38f, 0, 0, 0, 0.02f);
                for (int r = 0; r < 3; r++)
                    for (int k = 0; k < 4; k++)
                    {
                        float lx = -0.08f + r * 0.08f, lz = -0.11f + k * 0.05f;
                        P2(KB, 0.064f, 0.018f, 0.042f, lx, 0.055f, lz);
                        if ((r * 4 + k) % 4 == 1) P2(MATS.beacon, 0.012f, 0.004f, 0.006f, lx, 0.066f, lz - 0.012f);
                        else if ((r * 4 + k) % 3 == 0) P2(MATS.light, 0.012f, 0.004f, 0.006f, lx, 0.066f, lz - 0.012f);
                    }
                P2(BM.redBtn, 0.03f, 0.03f, 0.05f, -0.08f, 0.07f, -0.165f);
                var gearC = new[] { MATS.light, BM.lcd, MATS.beacon };
                for (int i = 0; i < 3; i++)
                {
                    P2(KB, 0.066f, 0.024f, 0.06f, -0.08f + i * 0.08f, 0.058f, 0.12f);
                    P2(gearC[i], 0.022f, 0.004f, 0.022f, -0.08f + i * 0.08f, 0.072f, 0.12f);
                }
            }
            // Tastenfeld, Feststellbremse mit Manschette, zwei Becherhalter
            for (int r = 0; r < 4; r++) for (int k = 0; k < 3; k++) pb.Box(KB, 0.026f, 0.012f, 0.026f, 1.04f + k * 0.032f, PT + 0.565f, 5.14f + r * 0.032f);
            pb.Box(BM.lcd, 0.09f, 0.006f, 0.04f, 1.075f, PT + 0.565f, 5.29f);
            pb.Cyl(KB, 0.045f, 0.03f, 0.06f, 10, 1.07f, PT + 0.585f, 5.02f);
            pb.Cyl(KB, 0.012f, 0.012f, 0.13f, 8, 1.07f, PT + 0.66f, 5.0f, -0.3f, 0, 0);
            pb.Cyl(KB, 0.022f, 0.018f, 0.05f, 10, 1.07f, PT + 0.73f, 4.98f, -0.3f, 0, 0);
            foreach (var (x, z) in new[] { (1.11f, 4.86f), (1.03f, 4.86f) })
            {
                pb.Cyl(BM.gloss, 0.036f, 0.036f, 0.012f, 14, x, PT + 0.56f, z);
                pb.Cyl(D1, 0.042f, 0.042f, 0.008f, 14, x, PT + 0.553f, z);
            }
            // Aufsatz vorne links an der A-Säule: Schalterfeld, Klima-/Lichtbedienung, Not-Aus (rot auf gelb), Luftdüse
            {
                void P3b(Material mat, float w, float h, float d, float lx, float ly, float lz, float rr = 0) => Pan(pb, 1.05f, 1.33f, 5.68f, 0, 0.45f, mat, w, h, d, lx, ly, lz, rr);
                P3b(D1, 0.3f, 0.4f, 0.12f, 0, 0, 0, 0.03f);
                for (int r = 0; r < 5; r++)
                    for (int k = 0; k < 4; k++)
                    {
                        P3b(KB, 0.05f, 0.032f, 0.014f, -0.09f + k * 0.06f, 0.16f - r * 0.042f, -0.065f);
                        if ((r + k) % 3 == 0) P3b(MATS.light, 0.012f, 0.005f, 0.004f, -0.09f + k * 0.06f, 0.165f - r * 0.042f, -0.073f);
                    }
                P3b(KB, 0.26f, 0.07f, 0.016f, 0, -0.08f, -0.066f);
                P3b(BM.lcd, 0.09f, 0.03f, 0.006f, 0.02f, -0.08f, -0.077f);
                P3b(KB, 0.26f, 0.05f, 0.016f, 0, -0.155f, -0.066f);
                P3b(D1, 0.05f, 0.27f, 0.05f, 0.17f, 0.05f, -0.02f);
                for (int i = 0; i < 5; i++) P3b(KB, 0.04f, 0.012f, 0.012f, 0.17f, -0.02f + i * 0.03f, -0.05f);
                P3b(BM.yellow, 0.07f, 0.02f, 0.07f, 0.09f, 0.21f, 0.0f);
            }
            {
                var v = Th.Euler(0, 0.45f, 0) * new Vector3(0.09f, 0.23f, 0);
                pb.Cyl(BM.redBtn, 0.028f, 0.03f, 0.035f, 14, 1.05f + v.x, 1.33f + v.y, 5.68f + v.z);
                // Drehschalter Licht
                var w = Th.Euler(0, 0.45f, 0) * new Vector3(-0.1f, -0.155f, -0.08f);
                pb.Cyl(KB, 0.022f, 0.022f, 0.03f, 14, 1.05f + w.x, 1.33f + w.y, 5.68f + w.z, Mathf.PI / 2, 0.45f, 0);
            }
            // Trennwand hinter dem Fahrer
            pb.Box(BK, 0.05f, 1.5f, 0.05f, 0.28f, 1.1f, 4.45f);
            pb.Box(BM.glass, 0.9f, 1.1f, 0.02f, 0.73f, 1.35f, 4.45f);
            pb.Box(BM.wall, 0.95f, 0.5f, 0.03f, 0.73f, 0.6f, 4.45f);
            // Sonnenrollo
            pb.Box(BM.trim, 2.1f, 0.08f, 0.08f, 0, 2.25f, ZF - 0.2f);
            // Lenksäule und Verkleidung
            pb.Cyl(BM.btn, 0.035f, 0.05f, 0.42f, 8, 0.72f, 1.115f, 5.42f, -0.57f, 0, 0);
            pb.Cyl(BM.dashTop, 0.06f, 0.075f, 0.16f, 10, 0.72f, 1.17f, 5.39f, -0.57f, 0, 0);

            // ---------- Anzeigen mit Leinwand-Texturen ----------
            pb.Add(FS.G(-0.78f, 0.78f, 16, 2.4f, 2.68f, 1, 0.004f), BM.Tex(BM.DestTex("1", "Coburg", 512), true));
            pb.Add(Geo.Plane(0.4f, 0.2f), BM.Tex(BM.DestTex("1", null, 160), true), -0.52f, 2.64f, ZR + 0.125f, 0, Mathf.PI, 0);
            {
                // Piktogramme (Person, Rollstuhl, Kinderwagen) auf der Türseite neben dem Logo
                float u = FS.UAt(-0.69f, 0.8f);
                p = FS.Point(u, 0.8f, 0.004f);
                n = FS.Normal(u, 0.8f);
                pb.AddM(Geo.Plane(0.42f, 0.14f), BM.pictTex, Matrix4x4.TRS(p, Quaternion.LookRotation(n, Vector3.up), Vector3.one));
            }
            // Modellname klein oben an den Seiten hinter der Front
            foreach (int sx in new[] { -1, 1 }) pb.Add(Geo.Plane(0.62f, 0.062f), BM.nameTex, sx * (HW + 0.006f), (WT + FRIT) / 2, ZF - 1.55f, 0, sx * Mathf.PI / 2, 0);
            // Fahrerdisplay
            dashTex = Mats.MakeTex(512, 208, (x, y) => new Color32(5, 6, 8, 255), false, false);
            dashTex.filterMode = FilterMode.Bilinear;
            pb.Add(Geo.Plane(0.56f, 0.23f), BM.Tex(dashTex, true), 0.72f, 1.45f, 5.636f, 0.15f, Mathf.PI, 0);
            pb.Build(ch);
            DrawDash(true);

            // ---------- Lenkrad (dreht mit): dicker Kranz, große Prallplatte mit Schriftzug, Bogen, Tastenfelder ----------
            var sw = (steerWheelG = Grp("Lenkrad"));
            sw.SetParent(ch, false);
            sw.SetPos(0.72f, 1.3f, 5.3f);
            sw.SetRot(Th.Euler(1.0f, 0, 0));
            {
                var wb = new PartBuilder();
                wb.Add(Geo.Torus(0.235f, 0.025f, 10, 44), BM.wheel);
                List<Vector2> RrShape(float w, float h, float r, int k = 5)
                {
                    var pts = new List<Vector2>();
                    foreach (var (cx, cy, a0) in new[] { (w / 2 - r, -h / 2 + r, -Mathf.PI / 2), (w / 2 - r, h / 2 - r, 0f), (-w / 2 + r, h / 2 - r, Mathf.PI / 2), (-w / 2 + r, -h / 2 + r, Mathf.PI) })
                        for (int i = 0; i <= k; i++) { float t = a0 + i / (float)k * (Mathf.PI / 2); pts.Add(new Vector2(cx + r * Mathf.Cos(t), cy + r * Mathf.Sin(t))); }
                    return pts;
                }
                var hub = Geo.ExtrudeShape(RrShape(0.2f, 0.15f, 0.05f), null, 0.04f, 0.014f, 0.012f, 2);
                hub.Translate(0, -0.012f, -0.07f);
                wb.Add(hub, BM.hub);
                var lg = Lettering("IVECO", 0.024f, 0.004f);
                lg.RotateY(Mathf.PI);
                wb.Add(lg, BM.logo, 0, 0.0f, -0.086f);
                // silberner U-Bogen um die Unterseite der Prallplatte
                var ub = new List<float[]> { new[] { -0.118f, 0.02f, -0.074f } };
                for (int i = 0; i <= 14; i++)
                {
                    float t = Mathf.PI + i / 14f * Mathf.PI;
                    ub.Add(new[] { Mathf.Cos(t) * 0.118f, -0.03f + Mathf.Sin(t) * 0.075f, -0.074f });
                }
                ub.Add(new[] { 0.118f, 0.02f, -0.074f });
                wb.Tube(BM.chrome, 0.006f, ub.ToArray(), 6);
                // Querspeichen mit Tastenfeldern
                foreach (int sx in new[] { -1, 1 })
                {
                    wb.Box(BM.wheel, 0.14f, 0.055f, 0.03f, sx * 0.165f, 0.0f, -0.03f);
                    wb.RBox(KB, 0.07f, 0.055f, 0.014f, 0.01f, sx * 0.16f, 0.004f, -0.05f);
                    foreach (var (bx, by) in new[] { (-0.016f, 0.014f), (0.016f, 0.014f), (-0.016f, -0.012f), (0.016f, -0.012f) })
                        wb.Box(BM.dashLow, 0.022f, 0.018f, 0.008f, sx * 0.16f + bx, 0.004f + by, -0.059f);
                    wb.Tube(BM.chrome, 0.003f, P3(sx * 0.122f, 0.034f, -0.058f, sx * 0.2f, 0.034f, -0.058f, sx * 0.2f, -0.026f, -0.058f, sx * 0.122f, -0.026f, -0.058f), 5);
                }
                // untere Speichen
                foreach (int sx in new[] { -1, 1 })
                {
                    float axs = sx * 0.07f, ays = -0.09f, bxs = sx * 0.1f, bys = -0.213f;
                    float len = U.Hypot(bxs - axs, bys - ays), rz = Mathf.Atan2(bys - ays, bxs - axs) - Mathf.PI / 2;
                    wb.Box(BM.wheel, 0.04f, len, 0.026f, (axs + bxs) / 2, (ays + bys) / 2, -0.03f, 0, 0, rz);
                }
                wb.Build(sw);
            }

            // ---------- Türen: je zwei Flügel (Schwenkschiebetüren), fast ganz verglast ----------
            const float XD = -HW + 0.012f;
            foreach (var d in DOORS)
            {
                float mid = (d.z0 + d.z1) / 2, half = (d.z1 - d.z0) / 2;
                foreach (int s in new[] { -1, 1 })
                {
                    var g = Grp("Türflügel");
                    float zc = mid + s * half / 2;
                    g.SetParent(ch, false);
                    g.SetPos(XD, 0, zc);
                    var lp = new PartBuilder();
                    float w = half - 0.01f;
                    const float yTop = WT - 0.08f, yMid = 1.08f, yLow = FLOOR + 0.2f;
                    lp.Box(BM.sideGlass, 0.016f, yTop - yMid - 0.05f, w - 0.08f, 0, (yTop + yMid + 0.05f) / 2, 0);
                    lp.Box(BM.sideGlass, 0.016f, yMid - 0.05f - yLow, w - 0.08f, 0, (yMid - 0.05f + yLow) / 2, 0);
                    lp.Box(BK, 0.045f, WT - FLOOR - 0.04f, 0.045f, 0, (WT + FLOOR) / 2, w / 2 - 0.022f);
                    lp.Box(BK, 0.045f, WT - FLOOR - 0.04f, 0.045f, 0, (WT + FLOOR) / 2, -(w / 2 - 0.022f));
                    lp.Box(BK, 0.045f, 0.07f, w, 0, WT - 0.05f, 0);
                    lp.Box(BK, 0.045f, 0.1f, w, 0, yMid, 0); // Querholm
                    lp.Box(BK, 0.045f, 0.18f, w, 0, FLOOR + 0.1f, 0); // Trittschutz
                    lp.Box(MATS.steel, 0.05f, 0.035f, w - 0.06f, 0.004f, FLOOR + 0.13f, 0); // Stoßleiste
                    // Gummidichtung an der Schließkante
                    lp.Box(MATS.rubber, 0.05f, WT - FLOOR - 0.1f, 0.03f, 0.002f, (WT + FLOOR) / 2, -s * (w / 2 + 0.004f));
                    foreach (float y in new[] { yTop, yMid + 0.05f, yMid - 0.05f, yLow }) lp.Box(MATS.rubber, 0.03f, 0.012f, w - 0.08f, 0.004f, y, 0);
                    // Haltegriffe innen + Notentriegelung außen
                    lp.Tube(MATS.steel, 0.016f, P3(0.06f, 0.85f, -s * (w / 2 - 0.1f), 0.06f, 1.95f, -s * (w / 2 - 0.1f)), 6);
                    lp.Box(MATS.steel, 0.012f, 0.05f, 0.12f, -0.03f, yMid, -s * (w / 2 - 0.12f));
                    lp.Build(g);
                    leaves.Add((g, zc, s, half));
                }
                var fr = new PartBuilder();
                fr.Box(BK, 0.05f, 0.08f, d.z1 - d.z0 + 0.06f, XD, WT - 0.02f, mid);
                fr.Box(BK, 0.05f, WT - FLOOR, 0.035f, XD, (WT + FLOOR) / 2, d.z0 - 0.017f);
                fr.Box(BK, 0.05f, WT - FLOOR, 0.035f, XD, (WT + FLOOR) / 2, d.z1 + 0.017f);
                fr.Box(MATS.steel, 0.3f, 0.02f, d.z1 - d.z0, -HW + 0.15f, FLOOR + 0.005f, mid);
                fr.Box(MATS.beacon, 0.02f, 0.03f, 0.3f, XD - 0.02f, WT + 0.04f, mid); // Türleuchte
                fr.Build(ch);
            }

            // ---------- Räder: vorn einzeln (gelenkt), hinten Zwillingsbereifung; am Achsrahmen, die Karosserie federt darüber ----------
            wheels.Clear();
            var axg = (axleG = Grp("Achsen"));
            axg.SetParent(root, false);
            foreach (int sx in new[] { -1, 1 })
            {
                var w = BusWheel(0.28f, true, sx);
                w.root.SetParent(axg, false);
                w.root.SetPos(sx * 1.08f, WR, AXF);
                wheels.Add(w); wbase.Add((sx * 1.08f, true, sx));
                steerW.Add(w);
                foreach (float x in new[] { 1.05f, 0.76f })
                {
                    var r = BusWheel(0.27f, x > 1, sx);
                    r.root.SetParent(axg, false);
                    r.root.SetPos(sx * x, WR, AXR);
                    wheels.Add(r); wbase.Add((sx * x, false, sx));
                }
            }
            wheelR = WR;
            cabEye = new Vector3(0.72f, 1.95f, 5.0f);
        }

        // Kombiinstrument: Rundtacho, Farbdisplay, Drehzahlmesser (gezeichnet von der Seite, nur bei Änderung)
        void DrawDash(bool force = false)
        {
            float kmh = Mathf.Abs(speed) * 3.6f;
            string g = speed < -0.05f ? "R" : parked ? "N" : "D";
            string st = Mathf.RoundToInt(kmh).ToString(IC) + "|" + (Mathf.Round(engRpm / 25) * 25).ToString(IC) + "|" + g + "|" + (gear + 1).ToString(IC) + "|" + (parked ? "1" : "0") + "|" + (doorT > 0.02f ? "1" : "0") + "|" + DateTime.Now.Minute;
            if (!force && st == dashState) return;
            dashState = st;
            CanvasTex.Draw(dashTex, "dash", st);
        }

        public override Controls GetControls()
        {
            var c = Ctl(new[] { "Gas", "Bremse/Rück", "Lenken L", "Lenken R" }, new[] { "", "", "", "" }, ("doors", doorsOpen ? "Türen zu" : "Türen auf", "Druckluft"));
            if (stuckT > 2.5f) c.buttons.Add(("free", "Befreien", "Abschleppen"));
            return c;
        }
        // Abschlepphilfe: setzt den festsitzenden Bus an die letzte Stelle zurück, an der er sauber stand
        void Free()
        {
            Vector3? q = null;
            for (int i = goodPos.Count - 1; i >= 0; i--)
                if (U.Hypot(goodPos[i].x - pos.x, goodPos[i].y - pos.z) > 8) { q = goodPos[i]; break; }
            var p = q ?? new Vector3(pos.x - Mathf.Sin(yaw) * 12, pos.z - Mathf.Cos(yaw) * 12, yaw);
            pos.x = p.x; pos.z = p.y; yaw = p.z;
            speed = 0; steer = 0; stuckT = 0; belly = 0;
            susp.init = false;
            goodPos.Clear();
            BauUI.Toast("Abgeschleppt – der Bus steht wieder auf festem Grund.", "info");
        }
        public override bool OnButton(string id)
        {
            if (id == "free") { Free(); return true; }
            if (id != "doors") return false;
            if (!doorsOpen && Mathf.Abs(speed) > 0.4f)
            {
                BauUI.Toast("Erst anhalten – die Türen öffnen nur im Stand.", "warn");
                return true;
            }
            doorsOpen = !doorsOpen;
            Fx.Shot("air", 1, 0.2f);
            if (!doorsOpen) Fx.Shot("chime", 1, 0.2f);
            return true;
        }

        static float Now => Time.realtimeSinceStartup * 1000;

        public override void Update(float dt, InputState? inp)
        {
            float thr = 0, st = 0;
            if (inp != null) { thr = inp.Value.ly; st = inp.Value.lx; }
            // Haltestellenbremse: mit offenen Türen fährt der Bus nicht
            if (doorT > 0.02f && thr > 0.2f)
            {
                thr = 0;
                if (Now - doorWarnT > 5000) { doorWarnT = Now; BauUI.Toast("Haltestellenbremse: erst die Türen schließen.", "warn"); }
            }
            shiftT = Mathf.Max(0, shiftT - dt);
            float prevSp = speed;
            BusDrive(dt, thr, st);
            UpdateGround(dt);
            UpdateBody(dt);
            // Getriebe 6-Gang: Motordrehzahl aus Geschwindigkeit (bei durchdrehenden Rädern höher), Wandler im 1. Gang
            float v = Mathf.Abs(speed) + spin * 4;
            float wheelRpm = v / (2 * Mathf.PI * WR) * 60 * AXLE;
            float tp = Mathf.Max(0, Mathf.Abs(thr));
            float r;
            if (speed < -0.05f) r = Mathf.Max(IDLE + 500 * tp, wheelRpm * REV);
            else
            {
                r = wheelRpm * GEARS[gear];
                // ZF EcoLife im Sparprogramm: früh hochschalten (wie in der Aufnahme bei ~1450 U/min), spät zurück
                float up = 1150 + 350 * tp, down = 620 + 180 * tp;
                if (r > up && gear < GEARS.Length - 1 && shiftT <= 0) { gear++; shiftT = 0.45f; }
                else if (r < down && gear > 0 && shiftT <= 0) { gear--; shiftT = 0.3f; }
                r = wheelRpm * GEARS[gear];
                // Wandler im 1. Gang: beim Anfahren ~1000 U/min, dann steigt die Drehzahl mit dem Tempo (wie in der Aufnahme)
                if (gear == 0) r = Mathf.Max(r, IDLE + 420 * tp) + 250 * tp * (1 - U.Clamp(r / 1500, 0, 1));
                if (shiftT > 0.15f && tp > 0.1f) r *= 0.92f;
            }
            engRpm = U.Clamp(r, IDLE, RMAX + 100);
            // Druckluft-Zischen beim Anhalten
            if (Mathf.Abs(prevSp) > 0.6f && v < 0.05f && !parked) Fx.Shot("airbrake", 0.6f, 1.5f);
            parked = v < 0.05f && tp < 0.05f;
            // Bremsleuchten: beim Bremsen und bei aktiver Haltestellenbremse
            bool brk = (inp != null && inp.Value.ly < -0.05f && speed > 0.2f) || doorT > 0.02f;
            Mats.Emissive(brakeMat, U.Col(0xff1a10), brk ? 1.8f : 0.35f);
            // Türen
            doorT = U.Approach(doorT, doorsOpen ? 1 : 0, dt / 1.6f);
            foreach (var L in leaves)
                L.g.SetPos(-HW + 0.012f - 0.17f * SS(0, 0.35f, doorT), 0, L.zc + L.s * (L.half - 0.02f) * SS(0.25f, 1, doorT));
            // Räder (Antrieb hinten dreht bei Schlupf schneller), Lenkrad
            float sg = thr != 0 ? Mathf.Sign(thr) : speed != 0 ? Mathf.Sign(speed) : 0;
            float vr = speed + sg * spin * 4;
            for (int i = 0; i < wheels.Count; i++)
            {
                var w = wheels[i];
                w.SetSpin(w.spinA + (wbase[i].front ? speed : vr) * dt / WR);
            }
            // Ackermann: das kurveninnere Rad schlägt stärker ein
            float t = Mathf.Tan(steer), wb = AXF - AXR;
            for (int i = 0; i < wheels.Count; i++)
                if (wbase[i].front) wheels[i].root.SetRot(Th.Yaw(Mathf.Atan(t / (1 - wbase[i].x * t / wb))));
            steerWheelG.SetRot(Th.Euler(1.0f, 0, -steer * 6));
            // Anzeige im Cockpit
            dashT -= dt;
            if (active && dashT <= 0) { dashT = 0.2f; DrawDash(); }
            load = U.Clamp(thr > 0 ? thr * (shiftT > 0 ? 0.3f : 1) : 0, 0, 1);
            UpdateCommon(dt, (engRpm - IDLE) / (RMAX - IDLE));
        }

        // Längs- und Querdynamik: Antrieb Hinterachse, Grip je Untergrund, ABS-Bremse, Haltestellenbremse,
        // Lenken nach dem Fahrradmodell um die Hinterachse.
        void BusDrive(float dt, float thr, float st)
        {
            float v = speed, av = Mathf.Abs(v);
            float sl = pitchSlope, cosS = 1 / Mathf.Sqrt(1 + sl * sl), sinS = sl * cosS;
            float mud = U.Clamp(sinkD / 0.35f, 0, 1);
            float water = WaterDrag();
            // Servolenkung: voller Einschlag nur bei Schritttempo
            float vs = Mathf.Max(0, av - 1.5f);
            float lim = 0.88f / (1 + vs * vs / 55);
            steer = U.Approach(steer, -st * lim, dt * steerRate);
            // Antrieb
            float shiftF = shiftT > 0 ? 0.3f : 1;
            float aDrive = 0, aBrake = 0;
            if (thr > 0.05f)
            {
                // Wandler + 1. Gang: am Berg mehr Zugkraft, sonst sanftes Anfahren; oben begrenzt die Leistung
                if (v < -0.15f) aBrake = 6.0f * thr;
                else if (v < maxSpeed) aDrive = thr * Mathf.Min(2.0f + Mathf.Max(0, G * sinS) * 0.9f, Mathf.Min(4.0f, 18 / Mathf.Max(av, 0.1f))) * shiftF;
            }
            else if (thr < -0.05f)
            {
                if (v > 0.15f) aBrake = 6.0f * -thr;
                else if (v > -revSpeed) aDrive = thr * 1.3f;
            }
            // Achslast hinten mit Gewichtsverlagerung
            float rearShare = U.Clamp(0.62f + 0.18f * (sinS + ax / G), 0.4f, 0.85f);
            float tract = muR * G * cosS * rearShare * rc;
            float sp = 0;
            if (Mathf.Abs(aDrive) > tract)
            {
                sp = (Mathf.Abs(aDrive) - tract) / Mathf.Abs(aDrive);
                aDrive = Mathf.Sign(aDrive) * tract;
            }
            // Bremsen mit ABS: nie mehr, als der Grip hergibt
            float brakeMax = G * cosS * (0.38f * muF * fc + 0.62f * muR * rc);
            if (Mathf.Abs(thr) < 0.05f) aBrake = av < 0.6f ? 9 : 0.55f; // Retarder beim Rollen, Bremse hält im Stand
            if (doorT > 0.02f) aBrake = 9; // Haltestellenbremse
            aBrake = Mathf.Min(aBrake, brakeMax);
            // Widerstände: Rollen, Luft, Wasser, Aufsetzen
            float res = (0.011f + rollRes + 0.3f * mud) * G * cosS + water * 3 + 0.00024f * v * v + aBrake + belly * 0.6f * G;
            float push = aDrive - G * sinS;
            float nv;
            if (av < 0.03f) nv = Mathf.Abs(push) <= res ? 0 : v + (push - Mathf.Sign(push) * res) * dt;
            else
            {
                nv = v + (push - Mathf.Sign(v) * res) * dt;
                if (Mathf.Sign(nv) != Mathf.Sign(v) && Mathf.Abs(push) <= res) nv = 0;
            }
            ax = U.Damp(ax, (nv - v) / dt, 10, dt);
            speed = nv;
            spin = U.Damp(spin, sp * (Mathf.Abs(thr) > 0.05f ? 1 : 0), 8, dt);
            // Gierrate um die Hinterachse; Seitenführung begrenzt (Untersteuern)
            float yawR = nv * Mathf.Tan(steer) / wheelbase;
            float ayMax = muF * G * 0.92f * (0.3f + 0.7f * fc);
            slide = 0;
            if (Mathf.Abs(nv * yawR) > ayMax)
            {
                slide = 1 - ayMax / Mathf.Abs(nv * yawR);
                yawR = Mathf.Sign(yawR) * ayMax / Mathf.Max(Mathf.Abs(nv), 0.1f);
            }
            yawR *= 0.15f + 0.85f * fc;
            ay = U.Damp(ay, nv * yawR, 8, dt);
            ApplyMove(dt, nv, yawR);
            GroundWork(dt, nv, yawR, thr * (1 + 2 * spin));
            // durchdrehende Räder schleudern Dreck, aufsetzender Unterboden kratzt
            if (spin > 0.15f && rc > 0.2f)
            {
                spinFxT -= dt;
                if (spinFxT <= 0)
                {
                    spinFxT = 0.08f;
                    float c = Mathf.Cos(yaw), s = Mathf.Sin(yaw), back = thr > 0 ? -1 : 1;
                    int colr = muR > 0.75f ? 0x9a9a98 : muR > 0.45f ? 0x7a6448 : 0x4a3626;
                    foreach (int sx in new[] { -1, 1 })
                    {
                        float lz = AXR + back * 0.7f, lx = sx * XWR;
                        W.effects.Dust(pos.x + s * lz + c * lx, pos.y + 0.3f, pos.z + c * lz - s * lx, 1, colr, 0.5f + spin * 0.8f);
                    }
                }
            }
            if (belly > 0.05f && av > 0.3f)
            {
                Fx.Shot("scrape", Mathf.Min(1, belly + av * 0.15f), 0.35f);
                scrFxT -= dt;
                if (scrFxT <= 0 && hasBellyPt)
                {
                    scrFxT = 0.1f;
                    W.effects.Dust(bellyPt.x, bellyPt.y + 0.1f, bellyPt.z, 1, 0x8a7a66, 0.7f);
                }
            }
            if (belly > 0.5f && av < 0.2f && Mathf.Abs(thr) > 0.3f && Now - bellyWarnT > 6000)
            {
                bellyWarnT = Now;
                if (active) BauUI.Toast("Der Bus sitzt auf – die Antriebsräder haben keinen Halt mehr.", "warn");
            }
            // festgefahren? Nach ein paar Sekunden gibt es die Abschlepphilfe
            bool stuck = Mathf.Abs(speed) < 0.3f && Mathf.Abs(thr) > 0.3f && (belly > 0.3f || spin > 0.5f || sinkD > 0.2f);
            stuckT = stuck ? stuckT + dt : Mathf.Max(0, stuckT - dt * 0.5f);
            goodT -= dt;
            if (goodT <= 0 && belly == 0 && fc > 0.9f && rc > 0.9f && spin < 0.1f && av > 0.5f && wadeD < 0.05f)
            {
                goodT = 0.5f;
                goodPos.Add(new Vector3(pos.x, pos.z, yaw));
                if (goodPos.Count > 60) goodPos.RemoveAt(0);
            }
        }

        // Bodenkontakt über die echten Radaufstandspunkte. Setzt Front, Heck oder Bauch auf, kippt der Rahmen
        // um die andere Achse: die Räder hängen in der Luft und verlieren Zugkraft.
        public override void UpdateGround(float dt)
        {
            float c = Mathf.Cos(yaw), s = Mathf.Sin(yaw);
            float maxY = pos.y + 0.8f;
            var T = W.terrain;
            float gAt(float lx, float lz) => GroundAt(pos.x + s * lz + c * lx, pos.z + c * lz - s * lx, maxY);
            float muAt(float lx, float lz, float g)
            {
                float x = pos.x + s * lz + c * lx, z = pos.z + c * lz - s * lx;
                return g > T.Height(x, z) + 0.05f ? 0.8f : T.GripAt(x, z);
            }
            float FL = gAt(XWF, AXF), FR = gAt(-XWF, AXF), RL = gAt(XWR, AXR), RRg = gAt(-XWR, AXR);
            muF = (muAt(XWF, AXF, FL) + muAt(-XWF, AXF, FR)) / 2;
            muR = (muAt(XWR, AXR, RL) + muAt(-XWR, AXR, RRg)) / 2;
            rollRes = Mathf.Max(0, 0.82f - (muF + muR) / 2) * 0.09f;
            const float wb = AXF - AXR;
            float sf = ((FL + FR) / 2 - (RL + RRg) / 2) / wb;
            float sl = ((FL - FR) / (2 * XWF) + (RL - RRg) / (2 * XWR)) / 2;
            float y0 = (RL + RRg) / 2 + sf * -AXR;
            // Aufsetzen: Unterboden darf nicht in den Boden
            float pen = 0, best = 0;
            for (int it = 0; it < 2; it++)
                foreach (var bp in BELLY)
                {
                    float bx = bp[0], cl = bp[1], bz = bp[2];
                    float g = gAt(bx, bz);
                    float d = g - (y0 + sf * bz + sl * bx + cl);
                    if (d <= 0.002f) continue;
                    if (it == 0)
                    {
                        pen += d;
                        if (d > best) { best = d; bellyPt = new Vector3(pos.x + s * bz + c * bx, g, pos.z + c * bz - s * bx); hasBellyPt = true; }
                    }
                    if (bz > AXF) { sf += d / (bz - AXR); y0 += d * -AXR / (bz - AXR); } // kippt um die Hinterachse
                    else if (bz < AXR) { sf -= d / (AXF - bz); y0 += d * AXF / (AXF - bz); } // kippt um die Vorderachse
                    else y0 += d; // Bauch: hebt den ganzen Bus an
                }
            sf = U.Clamp(sf, -0.9f, 0.9f);
            sl = U.Clamp(sl, -0.9f, 0.9f);
            ref var S = ref susp;
            if (!S.init) { S.y = y0; S.sf = sf; S.sl = sl; S.init = true; }
            const float k = 170, dd = 20;
            if (S.y < y0)
            {
                S.vy += (k * (y0 - S.y) - dd * S.vy) * dt;
                if (S.y < y0 - 0.2f) { S.y = y0 - 0.2f; S.vy = Mathf.Max(S.vy, 0); }
            }
            else
            {
                S.vy -= G * dt;
                S.vy += (k * (y0 - S.y) * 0.3f - dd * S.vy * 0.3f) * dt;
            }
            S.y += S.vy * dt;
            if (S.y < y0 - 0.02f && S.vy < 0) S.vy *= 0.5f;
            S.vsf += (k * 0.8f * (sf - S.sf) - dd * S.vsf) * dt;
            S.vsl += (k * 0.8f * (sl - S.sl) - dd * S.vsl) * dt;
            S.sf += S.vsf * dt;
            S.sl += S.vsl * dt;
            pos.y = S.y;
            // Räder folgen dem Boden (Federweg), hängende Räder verlieren Last
            float Sy = S.y, Ssf = S.sf, Ssl = S.sl;
            float hang(float g, float lx, float lz) => Sy + Ssf * lz + Ssl * lx - g;
            float hF0 = hang(FL, XWF, AXF), hF1 = hang(FR, -XWF, AXF), hR0 = hang(RL, XWR, AXR), hR1 = hang(RRg, -XWR, AXR);
            float con(float h) => U.Clamp(1 - (h - 0.02f) / 0.1f, 0, 1);
            fc = (con(hF0) + con(hF1)) / 2;
            rc = (con(hR0) + con(hR1)) / 2;
            for (int i = 0; i < wheels.Count; i++)
            {
                var b = wbase[i];
                float h = b.front ? (b.side > 0 ? hF0 : hF1) : (b.side > 0 ? hR0 : hR1);
                wheels[i].root.SetPos(b.x, WR - U.Clamp(h, -0.08f, 0.1f), b.front ? AXF : AXR);
            }
            // Last, die den Rädern fehlt, trägt der Unterboden (schleift)
            belly = pen > 0.002f ? U.Clamp(1 - (0.38f * fc + 0.62f * rc) + pen * 2, 0, 1) : 0;
            // Orientierung des Achsrahmens
            float fx = s, fz = c, lxv = c, lzv = -s;
            up = (Vector3.up - new Vector3(lxv, 0, lzv) * S.sl - new Vector3(fx, 0, fz) * S.sf).normalized;
            var f = new Vector3(fx, 0, fz);
            var left = Vector3.Cross(up, f).normalized;
            f = Vector3.Cross(left, up).normalized;
            fwd = f;
            root.SetRot(Quaternion.LookRotation(f, up));
            root.SetPos(pos);
            tilt = Mathf.Acos(U.Clamp(up.y, -1, 1));
            pitchSlope = S.sf;
        }

        // Luftfederung: Karosserie wankt in Kurven nach außen, nickt beim Bremsen/Anfahren, senkt sich an der
        // Haltestelle rechts ab (Kneeling). Feder-Dämpfer je Freiheitsgrad, Drehpunkt in Achsmitte.
        void UpdateBody(float dt)
        {
            float kneelT = doorsOpen && Mathf.Abs(speed) < 0.1f ? 1 : 0;
            float prevK = kneel;
            kneel = U.Approach(kneel, kneelT, dt / 1.8f);
            if (prevK == 0 && kneel > 0) Fx.Shot("airkneel", 0.6f, 0.5f);
            float kn = SS(0, 1, kneel);
            float rT = U.Clamp(ay * 0.013f, -0.06f, 0.06f) + kn * 0.032f;
            float pT = U.Clamp(-ax * 0.006f, -0.035f, 0.035f);
            float hT = -kn * 0.035f - belly * 0.02f;
            float Spring(float x, float vx, float tgt, float w, float z) => vx + (w * w * (tgt - x) - 2 * z * w * vx) * dt;
            bVr = Spring(bR, bVr, rT, 5.5f, 0.4f); bR += bVr * dt;
            bVp = Spring(bP, bVp, pT, 6.5f, 0.5f); bP += bVp * dt;
            // Stöße vom Achsrahmen schaukeln die Karosserie leicht nach
            bVh = Spring(bH, bVh, hT, 8, 0.35f) - susp.vy * 0.4f * dt * 8; bH += bVh * dt;
            bH = U.Clamp(bH, -0.09f, 0.07f);
            var q = Th.Euler(bP, 0, bR);
            chassis.SetRot(q);
            var pv = new Vector3(0, 0.6f, (AXF + AXR) / 2);
            var pv2 = q * pv;
            chassis.SetPos(pv.x - pv2.x, pv.y - pv2.y + bH, pv.z - pv2.z);
        }

        public override void Cabin(out Vector3 eye, out Vector3 look)
        {
            // Fahrersicht schaukelt mit der Karosserie
            eye = WP(chassis, cabEye);
            look = WD(chassis, new Vector3(0, -0.1f, 1));
        }

        public override List<(string, string, string, bool)> Hud()
        {
            string door = doorT > 0.98f ? "offen" : doorT > 0.02f ? "bewegen" : "zu";
            string doorSub = doorT > 0.02f ? (kneel > 0.5f ? "Haltestellenbremse, abgesenkt" : "Haltestellenbremse") : "";
            string ground = belly > 0.05f ? "aufgesetzt!" : spin > 0.2f ? "Räder drehen durch" : slide > 0.1f ? "schiebt über die Vorderräder" : $"Grip {Mathf.RoundToInt(muR * 100)} %";
            return new List<(string, string, string, bool)>
            {
                ("Tempo", $"{F(Mathf.Abs(speed) * 3.6f, 0)} km/h", speed < -0.1f ? "rückwärts" : parked ? "steht" : $"Gang {gear + 1}/6", false),
                ("Motor", $"{Mathf.RoundToInt(engRpm / 10) * 10} U/min", "Cursor 9, 360 PS", false),
                ("Türen", door, doorSub, false),
                ("Boden", SurfName(muR, sinkD), ground, belly > 0.05f),
            };
        }
    }
}
