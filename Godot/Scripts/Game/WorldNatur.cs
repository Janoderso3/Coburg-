using Godot;
using System;
using System.Collections.Generic;

namespace BauSandbox;

/// <summary>Karte „Natur-Sandbox": Hügel, Wald, Teich, Feldweg und eine Lichtung mit allen Maschinen – ohne Vorgaben.</summary>
public partial class World
{
    public static readonly Vector2 NPond = new(22, -18);
    public const float NPondR = 13f, NWaterY = -0.55f;
    static readonly Rect2 NClearing = new(-58, 14, 108, 48);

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
        float Pad(float cx, float cz, float hx, float hz, float blend, float y)
        {
            float d = Box(x, z, cx, cz, hx, hz);
            h = Mathf.Lerp(h, y, 1 - U.Smooth(0, blend, d));
            return d;
        }
        if (Pad(-36f, 52.5f, 22f, 8.5f, 4f, 0.25f) < 0.01f) g.surf = 3;   // Mischanlagen
        if (Pad(-40f, 28f, 3.5f, 3.5f, 3f, 0.25f) < 0.01f) g.surf = 3;    // Kran
        if (Pad(-27f, 21f, 7f, 5f, 3f, 0.25f) < 0.01f) g.surf = 3;        // Lagerplatz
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
        // Mieten: Mutterboden und Schotter
        float Heap(float cx, float cz, float r, float hh, SoilMat m)
        {
            float d = MathF.Sqrt((x - cx) * (x - cx) + (z - cz) * (z - cz));
            if (d >= r) return 0;
            float f = hh * MathF.Pow(1 - d / r, 1.1f) * (0.92f + 0.08f * U.Fbm(x, z, 1));
            h += f; g.fill += f; g.fillMat = m;
            return f;
        }
        Heap(-4f, 38.5f, 5f, 2.2f, SoilMat.Soil);
        Heap(40f, 21f, 5f, 2.0f, SoilMat.Gravel);
        float e = MathF.Max(MathF.Abs(x), MathF.Abs(z));
        float b = U.Smooth(56f, 63f, e);
        g.h = Mathf.Lerp(h, 0, b);
        if (g.fill > 0) g.fill *= 1 - b;
        return g;
    }

    public void SceneryNatur()
    {
        OuterGround();
        var m = map ?? MapDef.Get("natur");
        // Wald im Baufeld (Stämme mit Kollision)
        var tk = new TreeKit(4711);
        var r = new Rng(4711);
        var cc = NClearing.GetCenter();
        int n = 0;
        for (float gz = -60; gz < 10; gz += 5.5f)
            for (float gx = -60; gx < 0; gx += 5.5f)
            {
                float x = gx + (r.Next() - 0.5f) * 4f, z = gz + (r.Next() - 0.5f) * 4f;
                if (!NForest(x, z) || MathF.Abs(x) > 60 || MathF.Abs(z) > 60) continue;
                if (Box(x, z, cc.X, cc.Y, NClearing.Size.X / 2, NClearing.Size.Y / 2) < 5f) continue;
                if (SegDist(x, z, new Vector2(8, 15), new Vector2(18, -3.5f)) < 3f) continue;
                if (r.Next() < 0.12f) continue;
                float y = soil.Height(x, z) - 0.1f, s = 0.85f + r.Next() * 0.45f;
                bool con = r.Next() < 0.55f;
                if (con) tk.Conifer(new Vector3(x, y, z), s); else tk.Deciduous(new Vector3(x, y, z), s);
                AddStatic(new Vector3(x, y + 3f, z), new Vector3(0.55f * s, 6f, 0.55f * s));
                n++;
            }
        // einzelne Bäume an Teich und Lichtung
        foreach (var (x, z) in new[] { (6f, -26f), (38f, -8f), (34f, -30f), (44f, 6f), (50f, 30f), (-14f, 30f), (12f, -36f) })
        {
            float y = soil.Height(x, z) - 0.1f;
            tk.Deciduous(new Vector3(x, y, z), 1.15f);
            AddStatic(new Vector3(x, y + 3f, z), new Vector3(0.6f, 6f, 0.6f));
        }
        tk.Build(scenery);
        // Findlinge
        var k = new MeshKit();
        foreach (var (x, z, rr) in new[] { (-12f, 12f, 0.9f), (30f, 6f, 0.7f), (8f, -8f, 1.1f), (46f, -20f, 0.8f), (-20f, -6f, 1.2f) })
        {
            float y = soil.Height(x, z);
            k.Sphere("rubble_chunk", new Vector3(x, y + rr * 0.3f, z), rr, 12);
            AddStatic(new Vector3(x, y + rr * 0.4f, z), new Vector3(rr * 1.5f, rr * 1.1f, rr * 1.5f));
        }
        // Anlagen, Lager, Bauwagen
        ConcretePlant(k, m.concretePlant);
        AsphaltPlant(k, m.asphaltPlant);
        var Y = m.yard;
        foreach (var c in new[] { Y.Position, new Vector2(Y.End.X, Y.Position.Y), new Vector2(Y.Position.X, Y.End.Y), Y.End })
        {
            float y = soil.Height(c.X, c.Y);
            k.Cyl("paint_red", new Vector3(c.X, y + 0.5f, c.Y), 0.08f, 0.08f, 1f, 8, Quaternion.Identity);
            k.Cyl("paint_white", new Vector3(c.X, y + 0.75f, c.Y), 0.081f, 0.081f, 0.2f, 8, Quaternion.Identity);
        }
        float wy = soil.Height(46, 52);
        k.Box("timber", new Vector3(46, wy + 1.45f, 52), new Vector3(2.4f, 2.1f, 5.5f), 0.05f);     // Bauwagen
        k.Box("roof_tile", new Vector3(46, wy + 2.6f, 52), new Vector3(2.6f, 0.2f, 5.8f), 0.05f);
        foreach (float wz in new[] { 50.5f, 53.5f }) foreach (float wx in new[] { 44.9f, 47.1f }) k.CylX("rubber", new Vector3(wx, wy + 0.4f, wz), 0.4f, 0.2f, 12);
        AddStatic(new Vector3(46, wy + 1.4f, 52), new Vector3(2.4f, 2.8f, 5.5f));
        // Steg am Teich
        float sy = NWaterY + 0.35f;
        k.Box("timber", new Vector3(NPond.X, sy, NPond.Y + NPondR - 2.5f), new Vector3(1.6f, 0.08f, 6f), 0.01f);
        for (int i = 0; i < 3; i++) foreach (float sx in new[] { -0.7f, 0.7f }) k.Box("timber", new Vector3(NPond.X + sx, sy - 0.5f, NPond.Y + NPondR - 5f + i * 2.4f), new Vector3(0.12f, 1.1f, 0.12f));
        k.Build(scenery, "Lichtung");
        // Wasser
        var water = new MeshInstance3D
        {
            Name = "Teich",
            Mesh = new PlaneMesh { Size = new Vector2(2 * NPondR + 10, 2 * NPondR + 10), SubdivideWidth = 8, SubdivideDepth = 8 },
            Position = new Vector3(NPond.X, NWaterY, NPond.Y),
            MaterialOverride = WaterMat(),
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
        scenery.AddChild(water);
        // Umland: dichter Mischwald, ferne Hügel und die Veste
        TreeRing(520, 68, 420, (x, z) => MathF.Abs(z - 41.5f) < 6 && x > 60, 31, 0.55f);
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
