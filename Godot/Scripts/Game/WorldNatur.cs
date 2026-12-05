using Godot;
using System;
using System.Collections.Generic;

namespace BauSandbox;

/// <summary>Fluss: geglättete Mittellinie mit Wasserspiegel, Bettprofil und Ufer.</summary>
public class River
{
    public struct Sample { public float x, z, lvl, s, dx, dz; }
    public readonly List<Sample> pts = new();
    public float w, depth, bankW, bankH, speed;
    public float minX, maxX, minZ, maxZ;

    /// <summary>ctrl: (x, z, Wasserspiegel). Catmull-Rom alle 0,5 m.</summary>
    public River(Vector3[] ctrl, float w, float depth, float bankW, float bankH, float speed)
    {
        this.w = w; this.depth = depth; this.bankW = bankW; this.bankH = bankH; this.speed = speed;
        float s = 0; float px = 0, pz = 0; bool first = true;
        for (int i = 0; i < ctrl.Length - 1; i++)
        {
            var p0 = ctrl[Math.Max(0, i - 1)]; var p1 = ctrl[i]; var p2 = ctrl[i + 1]; var p3 = ctrl[Math.Min(ctrl.Length - 1, i + 2)];
            float len = new Vector2(p2.X - p1.X, p2.Y - p1.Y).Length();
            int n = Math.Max(2, (int)(len / 0.5f));
            for (int k = 0; k < n; k++)
            {
                float t = k / (float)n, t2 = t * t, t3 = t2 * t;
                float x = 0.5f * (2 * p1.X + (-p0.X + p2.X) * t + (2 * p0.X - 5 * p1.X + 4 * p2.X - p3.X) * t2 + (-p0.X + 3 * p1.X - 3 * p2.X + p3.X) * t3);
                float z = 0.5f * (2 * p1.Y + (-p0.Y + p2.Y) * t + (2 * p0.Y - 5 * p1.Y + 4 * p2.Y - p3.Y) * t2 + (-p0.Y + 3 * p1.Y - 3 * p2.Y + p3.Y) * t3);
                if (!first) s += MathF.Sqrt((x - px) * (x - px) + (z - pz) * (z - pz));
                first = false;
                pts.Add(new Sample { x = x, z = z, lvl = Mathf.Lerp(p1.Z, p2.Z, t), s = s });
                px = x; pz = z;
            }
        }
        var last = ctrl[^1];
        s += MathF.Sqrt((last.X - px) * (last.X - px) + (last.Y - pz) * (last.Y - pz));
        pts.Add(new Sample { x = last.X, z = last.Y, lvl = last.Z, s = s });
        minX = minZ = float.MaxValue; maxX = maxZ = float.MinValue;
        for (int i = 0; i < pts.Count; i++)
        {
            var a = pts[Math.Max(0, i - 1)]; var b = pts[Math.Min(pts.Count - 1, i + 1)];
            var d = new Vector2(b.x - a.x, b.z - a.z).Normalized();
            var p = pts[i]; p.dx = d.X; p.dz = d.Y; pts[i] = p;
            minX = MathF.Min(minX, p.x); maxX = MathF.Max(maxX, p.x); minZ = MathF.Min(minZ, p.z); maxZ = MathF.Max(maxZ, p.z);
        }
    }

    /// <summary>Abstand zur Mittellinie und Wasserspiegel an dieser Stelle.</summary>
    public float Dist(float x, float z, out float lvl, float maxD = 30f)
    {
        lvl = 0;
        if (x < minX - maxD || x > maxX + maxD || z < minZ - maxD || z > maxZ + maxD) return 1e9f;
        float best = float.MaxValue; int bi = 0;
        for (int i = 0; i < pts.Count; i += 4)
        {
            float dx = pts[i].x - x, dz = pts[i].z - z, d2 = dx * dx + dz * dz;
            if (d2 < best) { best = d2; bi = i; }
        }
        int i0 = Math.Max(0, bi - 5), i1 = Math.Min(pts.Count - 2, bi + 5);
        best = float.MaxValue;
        for (int i = i0; i <= i1; i++)
        {
            var a = pts[i]; var b = pts[i + 1];
            float ex = b.x - a.x, ez = b.z - a.z, l2 = ex * ex + ez * ez;
            float t = l2 > 1e-8f ? Math.Clamp(((x - a.x) * ex + (z - a.z) * ez) / l2, 0, 1) : 0;
            float qx = a.x + ex * t - x, qz = a.z + ez * t - z, d2 = qx * qx + qz * qz;
            if (d2 < best) { best = d2; lvl = Mathf.Lerp(a.lvl, b.lvl, t); }
        }
        return MathF.Sqrt(best);
    }

    /// <summary>Querprofil: Bett bis zur Wasserlinie (d = w), Ufer, dann Talhang.</summary>
    public float Profile(float d, float lvl)
    {
        if (d < w) { float u = d / w; return lvl - depth * (1 - u * u) - 0.05f; }
        if (d < w + bankW) return lvl - 0.05f + (bankH + 0.05f) * (d - w) / bankW;
        return lvl + bankH + (d - w - bankW) * 0.32f;
    }
}

/// <summary>Karte „Natur-Sandbox": Hügel, Wald, Flüsse, Teich – nur Bagger und Radlader, alles zerstörbar.</summary>
public partial class World
{
    public static readonly Vector2 NPond = new(22, -18);
    public const float NPondR = 13f, NWaterY = -0.55f;
    static readonly Rect2 NClearing = new(-58, 14, 108, 48);

    /// <summary>Fluss (vom Nordrand durch den Teich zum Ostrand) und Bach (vom Westrand, mündet in den Fluss).</summary>
    public static readonly River[] NRivers =
    {
        new River(new[]
        {
            new Vector3(-26, -72, -0.24f), new Vector3(-26, -60, -0.26f), new Vector3(-21, -49, -0.3f), new Vector3(-11, -41, -0.36f),
            new Vector3(-1, -33, -0.43f), new Vector3(9, -25, -0.5f), new Vector3(22, -18, -0.55f), new Vector3(35, -12, -0.6f),
            new Vector3(45, -5, -0.68f), new Vector3(54, 4, -0.77f), new Vector3(60, 8, -0.82f), new Vector3(72, 8, -0.86f),
        }, 3.0f, 1.3f, 1.6f, 0.4f, 0.8f),
        new River(new[]
        {
            new Vector3(-72, -6, -0.12f), new Vector3(-60, -6, -0.14f), new Vector3(-49, -11, -0.2f), new Vector3(-38, -19, -0.27f),
            new Vector3(-26, -26, -0.33f), new Vector3(-15, -32, -0.38f), new Vector3(-6, -36.5f, -0.41f),
        }, 1.15f, 0.55f, 0.9f, 0.3f, 0.6f),
    };

    /// <summary>Abstand zum nächsten Fluss minus dessen Breite (0 = Wasserlinie).</summary>
    public static float RiverClear(float x, float z)
    {
        float best = 1e9f;
        foreach (var r in NRivers) best = MathF.Min(best, r.Dist(x, z, out _) - r.w);
        return best;
    }

    static float NaturBase(float x, float z)
    {
        float h = 2.4f * U.Fbm(x / 48f + 7.7f, z / 48f - 3.1f, 4) + 0.45f * U.Fbm(x / 13f + 1, z / 13f + 9, 2);
        h += 7.5f * MathF.Exp(-((x + 40) * (x + 40) + (z + 38) * (z + 38)) / 380f);   // Waldhügel
        h += 3.0f * MathF.Exp(-((x - 44) * (x - 44) + (z + 46) * (z + 46)) / 220f);   // Kuppe
        return h;
    }

    static bool NForest(float x, float z) => x + 5f * U.Noise(z / 12f, 1.7f) < -8f && z + 5f * U.Noise(x / 12f, 3.3f) < 8f;

    static float SegDist(float x, float z, Vector2 a, Vector2 b)
    {
        var p = new Vector2(x, z); var ab = b - a;
        float t = Math.Clamp((p - a).Dot(ab) / ab.LengthSquared(), 0, 1);
        return (a + ab * t).DistanceTo(p);
    }

    public static SoilGen GenNatur(float x, float z)
    {
        var g = new SoilGen();
        float h = NaturBase(x, z);
        // Lichtung
        var cc = NClearing.GetCenter();
        float dc = Box(x, z, cc.X, cc.Y, NClearing.Size.X / 2, NClearing.Size.Y / 2);
        h = Mathf.Lerp(h, 0.25f + 0.12f * U.Fbm(x / 9f, z / 9f, 2), 1 - U.Smooth(0, 9, dc));
        // Feldweg von Osten und Pfad zum Teich
        float dt = MathF.Min(SegDist(x, z, new Vector2(40, 41.5f), new Vector2(66, 41.5f)), SegDist(x, z, new Vector2(30, 41.5f), new Vector2(40, 41.5f)));
        if (dt < 4f) { h = Mathf.Lerp(h, 0.22f, 1 - U.Smooth(2.2f, 4f, dt)); if (dt < 2.1f) g.surf = 3; }
        float dpth = SegDist(x, z, new Vector2(8, 15), new Vector2(18, -3.5f));
        if (dpth < 1.1f) g.surf = 3;
        // Teich mit Sandufer
        float dx = x - NPond.X, dz = z - NPond.Y;
        float dp = MathF.Sqrt(dx * dx + dz * dz);
        float R = NPondR * (1 + 0.16f * U.Noise(MathF.Atan2(dz, dx) * 1.3f + 4, 2.2f));
        if (dp < R + 8f)
        {
            h = MathF.Max(Mathf.Lerp(NWaterY + 0.25f, h, U.Smooth(R, R + 8f, dp)), NWaterY + 0.15f);
            if (dp < R) h = NWaterY + 0.18f - 1.7f * (1 - (dp / R) * (dp / R));
            if (dp < R + 3.5f) g.surf = 7;
        }
        if (g.surf == 0 && NForest(x, z) && dc > 3f) g.surf = 6;
        // Erdhaufen auf der Lichtung (Mutterboden)
        {
            float cx = -4f, cz = 38.5f, r = 5f, hh = 2.2f;
            float d = MathF.Sqrt((x - cx) * (x - cx) + (z - cz) * (z - cz));
            if (d < r)
            {
                float f = hh * MathF.Pow(1 - d / r, 1.1f) * (0.92f + 0.08f * U.Fbm(x, z, 1));
                h += f; g.fill += f; g.fillMat = SoilMat.Soil;
            }
        }
        float e = MathF.Max(MathF.Abs(x), MathF.Abs(z));
        float b = U.Smooth(56f, 63f, e);
        h = Mathf.Lerp(h, 0, b);
        if (g.fill > 0) g.fill *= 1 - b;
        // Flüsse: erst Ufer anheben (kein Überlaufen), dann Bett und Tal einschneiden
        bool pond = dp < NPondR * 1.2f + 6f;
        Span<float> dd = stackalloc float[2]; Span<float> ll = stackalloc float[2];
        for (int i = 0; i < NRivers.Length; i++) dd[i] = NRivers[i].Dist(x, z, out ll[i]);
        for (int i = 0; i < NRivers.Length; i++)
        {
            var r = NRivers[i];
            if (!pond && dd[i] >= r.w && dd[i] < r.w + r.bankW + 0.6f) h = MathF.Max(h, r.Profile(dd[i], ll[i]));
        }
        for (int i = 0; i < NRivers.Length; i++)
        {
            var r = NRivers[i];
            if (dd[i] > r.w + r.bankW + 25f) continue;
            float prof = r.Profile(dd[i], ll[i]);
            if (prof < h)
            {
                if (g.fill > 0) g.fill = MathF.Max(0, g.fill - (h - prof));
                h = prof;
            }
            if (dd[i] < r.w + 0.7f) { g.surf = 7; }
            else if (dd[i] < r.w + r.bankW + 1.2f && g.surf == 6) g.surf = 0;
        }
        g.h = h;
        if (g.fill <= 0) { g.fill = 0; g.fillMat = SoilMat.None; }
        return g;
    }

    public void SceneryNatur()
    {
        NatureTree.All.Clear();
        NatureTree.Felled = 0;
        // Umland mit Durchlass für Fluss und Bach
        var exits = new List<(int side, float pos, River r, bool start)>
        {
            (0, NRivers[0].pts[0].x, NRivers[0], true),
            (3, NRivers[0].pts[^1].z, NRivers[0], false),
            (2, NRivers[1].pts[0].z, NRivers[1], true),
        };
        OuterGroundRivers(exits);
        var cc = NClearing.GetCenter();
        var r = new Rng(4711);
        // Wald (jeder Baum einzeln: lässt sich umschieben, umdrücken oder untergraben)
        int n = 0;
        for (float gz = -60; gz < 10; gz += 5.5f)
            for (float gx = -60; gx < 0; gx += 5.5f)
            {
                float x = gx + (r.Next() - 0.5f) * 4f, z = gz + (r.Next() - 0.5f) * 4f;
                float s = 0.85f + r.Next() * 0.45f;
                bool con = r.Next() < 0.55f;
                float skip = r.Next();
                if (!NForest(x, z) || MathF.Abs(x) > 60 || MathF.Abs(z) > 60) continue;
                if (Box(x, z, cc.X, cc.Y, NClearing.Size.X / 2, NClearing.Size.Y / 2) < 5f) continue;
                if (SegDist(x, z, new Vector2(8, 15), new Vector2(18, -3.5f)) < 3f) continue;
                if (RiverClear(x, z) < 3.2f) continue;
                if (skip < 0.12f) continue;
                NatureTree.Create(scenery, new Vector3(x, soil.Height(x, z) - 0.1f, z), s, con, 4711 + n * 13);
                n++;
            }
        // einzelne Bäume an Teich, Lichtung und Ufern (Weiden/Erlen)
        var singles = new List<Vector2> { new(6, -26), new(38, -8), new(34, -30), new(44, 6), new(50, 30), new(-14, 30), new(12, -36) };
        foreach (var rv in NRivers)
            for (int i = 20; i < rv.pts.Count - 20; i += 23)
            {
                var p = rv.pts[i];
                float side = (i / 23) % 2 == 0 ? 1 : -1;
                float off = rv.w + rv.bankW + 1.5f + r.Next() * 2f;
                singles.Add(new Vector2(p.x - p.dz * off * side, p.z + p.dx * off * side));
            }
        int si = 0;
        foreach (var p in singles)
        {
            if (MathF.Abs(p.X) > 59 || MathF.Abs(p.Y) > 59) continue;
            if (RiverClear(p.X, p.Y) < 2.2f) continue;
            float dpond = p.DistanceTo(NPond);
            if (dpond < NPondR + 1f) continue;
            if (Box(p.X, p.Y, cc.X, cc.Y, NClearing.Size.X / 2, NClearing.Size.Y / 2) < 2f && p.Y > 20) continue;
            NatureTree.Create(scenery, new Vector3(p.X, soil.Height(p.X, p.Y) - 0.1f, p.Y), 0.95f + r.Next() * 0.35f, r.Next() < 0.2f, 911 + si * 7);
            si++;
        }
        // Findlinge (schwer, aber schiebbar)
        int bi = 0;
        foreach (var (x, z, rr) in new[] { (-12f, 12f, 0.75f), (30f, 6f, 0.6f), (8f, -8f, 0.85f), (46f, -20f, 0.65f), (-20f, -6f, 0.9f), (24f, 24f, 0.55f), (-30f, 34f, 0.7f) })
        {
            if (RiverClear(x, z) < 1.5f) continue;
            Boulder.Create(scenery, new Vector3(x, soil.Height(x, z), z), rr, 3 + bi++);
        }
        // Steg am Teich
        var k = new MeshKit();
        float sy = NWaterY + 0.35f;
        k.Box("timber", new Vector3(NPond.X, sy, NPond.Y + NPondR - 2.5f), new Vector3(1.6f, 0.08f, 6f), 0.01f);
        for (int i = 0; i < 3; i++) foreach (float sx in new[] { -0.7f, 0.7f }) k.Box("timber", new Vector3(NPond.X + sx, sy - 0.5f, NPond.Y + NPondR - 5f + i * 2.4f), new Vector3(0.12f, 1.1f, 0.12f));
        k.Build(scenery, "Steg");
        // Wasser: Teich und Flüsse
        var water = new MeshInstance3D
        {
            Name = "Teich",
            Mesh = new PlaneMesh { Size = new Vector2(2 * NPondR + 10, 2 * NPondR + 10), SubdivideWidth = 8, SubdivideDepth = 8 },
            Position = new Vector3(NPond.X, NWaterY, NPond.Y),
            MaterialOverride = WaterMat(),
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
        scenery.AddChild(water);
        for (int i = 0; i < NRivers.Length; i++) RiverWater(NRivers[i], i == 0 ? "Fluss" : "Bach");
        // Umland: dichter Mischwald, ferne Hügel und die Veste
        TreeRing(520, 68, 420, (x, z) => (MathF.Abs(z - 41.5f) < 6 && x > 60) || MathF.Abs(x + 26) < 12 && z < -60 || MathF.Abs(z - 8) < 12 && x > 60 || MathF.Abs(z + 6) < 10 && x < -60, 31, 0.55f);
        var hk = new MeshKit();
        hk.Sphere("outer_grass", new Vector3(-520, -330, -900), 400, 32);
        hk.Box("plaster_white", new Vector3(-520, 78, -900), new Vector3(80, 18, 40), 0.5f);
        hk.Box("plaster_white", new Vector3(-550, 88, -900), new Vector3(14, 36, 14), 0.3f);
        hk.Box("plaster_white", new Vector3(-485, 84, -892), new Vector3(18, 26, 18), 0.3f);
        hk.Box("roof_tile", new Vector3(-512, 90, -900), new Vector3(26, 7, 40), 0.3f);
        hk.Sphere("outer_grass", new Vector3(700, -560, 300), 620, 32);
        hk.Sphere("outer_grass", new Vector3(-300, -700, 900), 760, 32);
        hk.Build(scenery, "Fernsicht", false);
        // Feldweg außerhalb: Schotterband
        var ok = new MeshKit();
        ok.Box("gravel_chunk", new Vector3(400, -0.02f, 41.5f), new Vector3(672, 0.04f, 4f));
        ok.Build(scenery, "Feldweg", false);
    }

    /// <summary>Wasserband entlang des Flusses (fließt sichtbar, Schaum an flachen Stellen).</summary>
    void RiverWater(River rv, string name)
    {
        var st = new SurfaceTool();
        st.Begin(Mesh.PrimitiveType.Triangles);
        float hw = rv.w + 1.3f;
        int seg = 0;
        var prevL = Vector3.Zero; var prevR = Vector3.Zero; var prevC = new Color(); float prevS = 0; bool havePrev = false;
        for (int i = 0; i < rv.pts.Count; i += 2)
        {
            var p = rv.pts[i];
            // im Teich übernimmt die Teichfläche
            bool inPond = new Vector2(p.x, p.z).DistanceTo(NPond) < NPondR - 1.5f;
            var c = new Color(p.dx * 0.5f + 0.5f, p.dz * 0.5f + 0.5f, 0, 1);
            var L = new Vector3(p.x - p.dz * hw, p.lvl, p.z + p.dx * hw);
            var Rr = new Vector3(p.x + p.dz * hw, p.lvl, p.z - p.dx * hw);
            if (havePrev && !inPond)
            {
                void V(Vector3 q, Color col, float u, float v) { st.SetColor(col); st.SetNormal(Vector3.Up); st.SetUV(new Vector2(u, v)); st.AddVertex(q); }
                V(prevL, prevC, prevS, 0); V(Rr, c, p.s, 1); V(prevR, prevC, prevS, 1);
                V(prevL, prevC, prevS, 0); V(L, c, p.s, 0); V(Rr, c, p.s, 1);
                seg++;
            }
            havePrev = !inPond;
            prevL = L; prevR = Rr; prevC = c; prevS = p.s;
        }
        // außerhalb der Karte geradeaus bis zum Horizont
        foreach (bool start in new[] { true, false })
        {
            var p = start ? rv.pts[0] : rv.pts[^1];
            float sgn = start ? -1 : 1;
            var d = new Vector3(p.dx, 0, p.dz) * sgn;
            var side = new Vector3(p.dz, 0, -p.dx);
            var a = new Vector3(p.x, p.lvl, p.z); var b = a + d * 1300f;
            var c = new Color(p.dx * 0.5f + 0.5f, p.dz * 0.5f + 0.5f, 0, 1);
            void V(Vector3 q) { st.SetColor(c); st.SetNormal(Vector3.Up); st.SetUV(Vector2.Zero); st.AddVertex(q); }
            var A1 = a + side * hw; var A2 = a - side * hw; var B1 = b + side * hw; var B2 = b - side * hw;
            V(A1); V(B2); V(A2); V(A1); V(B1); V(B2);
        }
        var mi = new MeshInstance3D
        {
            Name = name,
            Mesh = st.Commit(),
            MaterialOverride = RiverMat(rv.speed),
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
        scenery.AddChild(mi);
    }

    /// <summary>Umland (Wiese) mit Flussdurchlässen: Ufer und Bett laufen geradeaus weiter.</summary>
    void OuterGroundRivers(List<(int side, float pos, River r, bool start)> exits)
    {
        var ok = new MeshKit();
        float R = 1400f, inner = 63.5f, gy = -0.03f;
        var dn = new Vector3(0, -10, 0);
        // side: 0 = Rand z = -inner (Streifen x über ganze Breite), 1 = z = +inner, 2 = x = -inner, 3 = x = +inner
        for (int side = 0; side < 4; side++)
        {
            bool zSide = side < 2;
            float a0 = zSide ? -R : -inner, a1 = zSide ? R : inner;           // entlang des Randes
            float b0 = side == 0 || side == 2 ? -R : inner, b1 = side == 0 || side == 2 ? -inner : R; // nach außen
            var gaps = new List<(float lo, float hi, River r, float lvl)>();
            foreach (var ex in exits)
                if (ex.side == side)
                {
                    var p = ex.start ? ex.r.pts[0] : ex.r.pts[^1];
                    float g = ex.r.w + ex.r.bankW + 0.2f;
                    gaps.Add((ex.pos - g, ex.pos + g, ex.r, p.lvl));
                }
            gaps.Sort((u, v) => u.lo.CompareTo(v.lo));
            float cur = a0;
            void Rect(float u0, float u1)
            {
                if (u1 - u0 < 0.01f) return;
                Vector3 P(float u, float v) => zSide ? new Vector3(u, gy, v) : new Vector3(v, gy, u);
                ok.Poly("outer_grass", new[] { P(u0, b0), P(u1, b0), P(u1, b1), P(u0, b1) }, dn);
            }
            foreach (var gp in gaps)
            {
                Rect(cur, gp.lo);
                cur = gp.hi;
                // Querprofil des Flusses nach außen fortsetzen
                var rv = gp.r;
                float mid = (gp.lo + gp.hi) * 0.5f, half = (gp.hi - gp.lo) * 0.5f;
                const int N = 14;
                for (int q = 0; q < N; q++)
                {
                    float u0 = -half + 2 * half * q / N, u1 = -half + 2 * half * (q + 1) / N;
                    float y0 = MathF.Min(gy, rv.Profile(MathF.Abs(u0), gp.lvl)), y1 = MathF.Min(gy, rv.Profile(MathF.Abs(u1), gp.lvl));
                    Vector3 P(float u, float v, float y) => zSide ? new Vector3(mid + u, y, v) : new Vector3(v, y, mid + u);
                    string mat = MathF.Abs((u0 + u1) * 0.5f) < rv.w ? "gravel_chunk" : "outer_grass";
                    ok.Poly(mat, new[] { P(u0, b0, y0), P(u1, b0, y1), P(u1, b1, y1), P(u0, b1, y0) }, new Vector3(0, -50, 0) + (zSide ? new Vector3(mid, 0, (b0 + b1) * 0.5f) : new Vector3((b0 + b1) * 0.5f, 0, mid)));
                }
            }
            Rect(cur, a1);
        }
        ok.Build(scenery, "Wiese", false);
        var floor = new CollisionShape3D { Shape = new WorldBoundaryShape3D { Plane = new Plane(Vector3.Up, -0.03f) } };
        var outerBody = new StaticBody3D { Name = "Umland", CollisionLayer = Layers.Terrain, CollisionMask = 0 };
        outerBody.AddChild(floor);
        scenery.AddChild(outerBody);
    }

    static ShaderMaterial RiverMat(float speed)
    {
        var sh = new Shader
        {
            Code = @"shader_type spatial;
render_mode blend_mix, depth_draw_always, cull_disabled, specular_schlick_ggx;
uniform vec3 shallow : source_color = vec3(0.22, 0.31, 0.24);
uniform vec3 deep : source_color = vec3(0.04, 0.12, 0.10);
uniform float speed = 0.8;
uniform sampler2D depth_tex : hint_depth_texture, filter_linear;
varying vec3 wpos;
varying vec2 fdir;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; fdir = COLOR.rg * 2.0 - 1.0; }
float h21(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vnoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y); }
void fragment() {
    float t = TIME;
    vec2 d = fdir; if (dot(d, d) < 1e-4) d = vec2(1.0, 0.0); d = normalize(d);
    vec2 pr = vec2(-d.y, d.x);
    vec2 q = vec2(dot(wpos.xz, d), dot(wpos.xz, pr));
    vec2 f = q - vec2(t * speed, 0.0);
    // Wellen und Strudel, die mit der Strömung wandern
    float n1 = vnoise(f * vec2(1.1, 1.6)) - 0.5, n2 = vnoise(f * vec2(2.7, 3.3) + 7.0) - 0.5, n3 = vnoise((q - vec2(t * speed * 1.4, 0.0)) * 5.5) - 0.5;
    float ga = 0.10 * sin(f.x * 2.2 + n1 * 3.0) + 0.06 * n2 + 0.03 * n3;
    float gc = 0.07 * cos(f.y * 1.7 + f.x * 0.6 + n2 * 2.0) + 0.05 * n1;
    vec2 g = d * ga + pr * gc;
    vec3 n = normalize(vec3(g.x, 1.0, g.y));
    NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
    float dz = texture(depth_tex, SCREEN_UV).r;
    vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, dz, 1.0);
    v.xyz /= v.w;
    float thick = clamp((VERTEX.z - v.z) / 0.9, 0.0, 1.0);
    // Schaumstreifen an flachen Stellen und Strömungskanten
    float foam = smoothstep(0.62, 0.9, vnoise(f * vec2(0.8, 4.0) + 3.0)) * (1.0 - smoothstep(0.05, 0.45, thick)) + smoothstep(0.0, 0.08, 0.08 - thick) * 0.6;
    ALBEDO = mix(mix(shallow, deep, thick), vec3(0.82, 0.84, 0.8), clamp(foam, 0.0, 0.8));
    ALPHA = clamp(mix(0.3, 0.92, thick) + foam * 0.4, 0.0, 0.96);
    ROUGHNESS = 0.06 + foam * 0.5;
    SPECULAR = 0.55;
}
"
        };
        var m = new ShaderMaterial { Shader = sh };
        m.SetShaderParameter("speed", speed);
        return m;
    }

    static ShaderMaterial waterMat;
    static ShaderMaterial WaterMat()
    {
        if (waterMat != null) return waterMat;
        var sh = new Shader
        {
            Code = @"shader_type spatial;
render_mode blend_mix, depth_draw_always, cull_back, specular_schlick_ggx;
uniform vec3 shallow : source_color = vec3(0.16, 0.27, 0.22);
uniform vec3 deep : source_color = vec3(0.03, 0.10, 0.09);
uniform sampler2D depth_tex : hint_depth_texture, filter_linear;
varying vec3 wpos;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
    float t = TIME;
    vec2 p = wpos.xz;
    vec3 n = vec3(0.0, 1.0, 0.0);
    n.x += 0.06 * sin(p.x * 1.3 + p.y * 0.4 + t * 1.1) + 0.035 * sin(p.x * 3.1 - p.y * 2.3 + t * 1.9) + 0.02 * sin(p.y * 6.3 + t * 2.7);
    n.z += 0.06 * cos(p.y * 1.1 - p.x * 0.5 + t * 0.9) + 0.035 * sin(p.y * 2.9 + p.x * 2.1 - t * 1.7) + 0.02 * cos(p.x * 5.7 - t * 2.3);
    NORMAL = normalize((VIEW_MATRIX * vec4(normalize(n), 0.0)).xyz);
    float d = texture(depth_tex, SCREEN_UV).r;
    vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d, 1.0);
    v.xyz /= v.w;
    float thick = clamp((VERTEX.z - v.z) / 1.1, 0.0, 1.0);
    ALBEDO = mix(shallow, deep, thick);
    ALPHA = mix(0.35, 0.93, thick);
    ROUGHNESS = 0.05;
    SPECULAR = 0.55;
}
"
        };
        waterMat = new ShaderMaterial { Shader = sh };
        return waterMat;
    }
}
