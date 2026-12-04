using Godot;
using System;
using System.Collections.Generic;

namespace BauSandbox;

/// <summary>
/// Karte „Autobahn-Baustelle": Die Richtungsfahrbahn A (z &gt; 0) ist gesperrt und wird grundhaft erneuert,
/// der Verkehr läuft in 4+0-Führung mit gelben Markierungen über die Gegenfahrbahn B.
/// </summary>
public partial class World
{
    public const float AbRoadY = 0.34f;   // Fahrbahnoberkante am Mittelstreifen
    public const float AbPave = 0.30f;    // gebundene Asphaltdecke (Deck-, Binder-, Tragschicht)
    /// <summary>Arbeitsbereich Fahrbahn A (Missionen).</summary>
    public static readonly Rect2 AbZone = new(-52, 3.2f, 104, 11.6f);
    /// <summary>Schlaglöcher: (x, z, Radius, Tiefe).</summary>
    public static readonly Vector4[] AbHoles = { new(-20, 9.1f, 0.55f, 0.075f), new(-5, 10.6f, 0.45f, 0.06f), new(14, 6.1f, 0.6f, 0.08f), new(30, 9.6f, 0.5f, 0.065f) };
    static readonly float[] RutPaths = { 4.75f, 6.5f, 8.5f, 10.25f };

    static float AbCross(float az) => AbRoadY - 0.012f * (az - 3f);

    /// <summary>Regelquerschnitt ohne Unebenheiten: Höhe in Abhängigkeit von z.</summary>
    public static float AbProfile(float z)
    {
        float az = MathF.Abs(z);
        if (az < 3f) return Mathf.Lerp(0.17f, AbRoadY - 0.05f, U.Smooth(1.0f, 3f, az));   // Mittelstreifen (Rasen)
        if (az <= 15f) return AbCross(az);                                                 // Fahrbahn mit 1,2 % Querneigung
        float edge = AbCross(15f);
        if (z > 0) return Mathf.Lerp(edge - 0.02f, 0.14f, U.Smooth(15f, 17.5f, az));     // Bankett, Baustraße
        float ditch = -0.6f * MathF.Exp(-(az - 19.5f) * (az - 19.5f) / 1.4f);             // Mulde/Graben
        return Mathf.Lerp(edge - 0.03f, 0.08f, U.Smooth(16.5f, 18f, az)) + ditch;
    }

    static bool Dash(float x, float on, float period) => ((x % period) + period) % period < on;

    public static SoilGen GenAutobahn(float x, float z)
    {
        var g = new SoilGen();
        float az = MathF.Abs(z);
        float h = AbProfile(z);
        if (az >= 3f && az <= 15f)
        {
            g.surf = 5; g.pave = AbPave;
            if (z > 0)
            {
                // alte, ausgefahrene Decke: Netzrisse, Spurrinnen (rechter Fahrstreifen = Lkw-Spur tiefer), Schlaglöcher
                float c = 0.1f + 0.6f * U.Smooth(-0.05f, 0.55f, U.Fbm(x / 11f + 3.3f, z / 6f - 1.7f, 3));
                float rut = 0;
                foreach (float wz in RutPaths) { float d = z - wz; rut += MathF.Exp(-d * d / 0.16f); }
                rut *= (z > 7.5f ? 0.02f : 0.011f) * (0.75f + 0.25f * U.Noise(x / 17f, 2.1f));
                h -= rut;
                foreach (var p in AbHoles)
                {
                    float dx = x - p.X, dz = z - p.Y, d = MathF.Sqrt(dx * dx + dz * dz);
                    if (d > p.Z * 3f) continue;
                    float R = p.Z * (1 + 0.18f * U.Noise(MathF.Atan2(dz, dx) * 1.7f + p.X, 0.5f));
                    if (d < R) { float dep = p.W * (1 - MathF.Pow(d / R, 4)); h -= dep; g.pave -= dep; }
                    c = MathF.Max(c, 1 - U.Smooth(R, R * 2.4f, d));
                    if (d < R * 0.8f) { g.fill = 0.012f; g.fillMat = SoilMat.Asphalt; h += g.fill; }
                }
                g.crack = c;
                if (MathF.Abs(z - 3.75f) < 0.13f || MathF.Abs(z - 11.25f) < 0.13f || (MathF.Abs(z - 7.5f) < 0.13f && Dash(x, 6, 18))) g.mark = 1;
            }
            else
            {
                g.crack = 0.03f + 0.08f * U.Smooth(0.2f, 0.7f, U.Fbm(x / 13f - 5, z / 9f, 2));
                // gelbe Baustellenmarkierung: 2+2 Fahrstreifen mit Mittellinie
                if (MathF.Abs(z + 3.75f) < 0.13f || MathF.Abs(z + 14.25f) < 0.13f || MathF.Abs(z + 9f) < 0.13f
                    || ((MathF.Abs(z + 6.5f) < 0.13f || MathF.Abs(z + 11.5f) < 0.13f) && Dash(x, 3, 9))) g.mark = 2;
            }
        }
        else if (z > 15f)
        {
            float surfY = h;
            if (z < 21f) g.surf = 3;                                       // Bankett und Baustraße
            else if (z < 44f) { g.surf = 3; h = surfY + 0.025f * U.Fbm(x / 7f, z / 7f, 2); }   // Lagerfläche
            else
            {
                h = 0.14f + 0.28f * U.Fbm(x / 16f + 2, z / 16f - 4, 3);   // Wiese
                float Pad(float cx, float cz, float hx, float hz, float blend, float y)
                {
                    float d = Box(x, z, cx, cz, hx, hz);
                    h = Mathf.Lerp(h, y, 1 - U.Smooth(0, blend, d));
                    return d;
                }
                if (Pad(-38f, 52.5f, 22f, 8.5f, 4f, 0.14f) < 0.01f) g.surf = 3;   // Mischanlagen
                if (Pad(34f, 50f, 3.5f, 3.5f, 3f, 0.14f) < 0.01f) g.surf = 3;     // Kran
                if (Pad(54f, 54f, 3f, 5f, 2f, 0.14f) < 0.01f) g.surf = 3;         // Container
                h = Mathf.Lerp(h, 0.14f, 1 - U.Smooth(44f, 48f, z));
            }
            // Deponie (Mulde zum Abkippen)
            var D = DepAutobahn; var dc = D.GetCenter();
            float dd = Box(x, z, dc.X, dc.Y, D.Size.X / 2, D.Size.Y / 2);
            float din = MathF.Min(MathF.Min(x - D.Position.X, D.End.X - x), MathF.Min(z - D.Position.Y, D.End.Y - z));
            if (dd < 3) h = Mathf.Lerp(h, 0.14f, 1 - U.Smooth(0, 3, dd));
            if (din > 0) { h -= 1.6f * U.Smooth(0, 3.5f, din); if (din > 1.2f) g.zone = 1; g.surf = 3; }
            // Mieten: Mutterboden und Frostschutz-Schotter
            float Heap(float cx, float cz, float r, float hh, SoilMat m)
            {
                float d = MathF.Sqrt((x - cx) * (x - cx) + (z - cz) * (z - cz));
                if (d >= r) return 0;
                float f = hh * MathF.Pow(1 - d / r, 1.1f) * (0.92f + 0.08f * U.Fbm(x, z, 1));
                h += f; g.fill += f; g.fillMat = m;
                return f;
            }
            Heap(14f, 54f, 6.5f, 2.6f, SoilMat.Soil);
            Heap(-6f, 56.5f, 5f, 2.0f, SoilMat.Gravel);
        }
        else
        {
            if (az < 16.5f) g.surf = 3;
            h += 0.7f * U.Smooth(21f, 34f, az) + 0.22f * U.Fbm(x / 14f, z / 14f, 2) * U.Smooth(20f, 24f, az);
        }
        float b = MathF.Max(U.Smooth(58f, 63f, MathF.Abs(x)) * U.Smooth(16f, 19f, az), U.Smooth(58f, 63f, az));
        g.h = Mathf.Lerp(h, 0, b);
        if (g.fill > 0) g.fill *= 1 - b;
        return g;
    }

    public static readonly Rect2 DepAutobahn = new(-56, 24, 13, 13);

    // ---------------- Kulisse ----------------
    public void SceneryAutobahn()
    {
        OuterGround();
        const float L = 1500f, X0 = 63.9f;
        var k = new MeshKit();
        // Querschnitt außerhalb des verformbaren Bodens fortsetzen
        float[] zs = { -17f, -16.5f, -15f, -3f, -1.5f, 1.5f, 3f, 15f, 16.5f, 17.5f };
        for (int side = -1; side <= 1; side += 2)
        {
            float xa = side * X0, xb = side * L, xm = (xa + xb) / 2;
            for (int i = 0; i + 1 < zs.Length; i++)
            {
                float za = zs[i], zb = zs[i + 1], azm = MathF.Abs((za + zb) / 2);
                string mat = azm >= 3f && azm <= 15f ? "asphalt" : azm < 3f ? "outer_grass" : "gravel_chunk";
                float ya = AbProfile(za), yb = AbProfile(zb);
                k.Poly(mat, new[] { new Vector3(xa, ya, za), new Vector3(xb, ya, za), new Vector3(xb, yb, zb), new Vector3(xa, yb, zb) }, new Vector3(xm, -5, (za + zb) / 2));
            }
            foreach (float ze in new[] { zs[0], zs[^1] })
            {
                float ye = AbProfile(ze);
                k.Poly("gravel_chunk", new[] { new Vector3(xa, ye, ze), new Vector3(xb, ye, ze), new Vector3(xb, -0.05f, ze), new Vector3(xa, -0.05f, ze) }, new Vector3(xm, 0, 0));
            }
            // Markierungen
            float x0 = MathF.Min(xa, xb), x1 = MathF.Max(xa, xb);
            void Line(string mat, float z, float w) => k.Box(mat, new Vector3(xm, AbProfile(z) + 0.004f, z), new Vector3(x1 - x0, 0.008f, w));
            void Dashes(string mat, float z, float on, float period)
            {
                for (float x = MathF.Floor(x0 / period) * period; x < x1; x += period)
                {
                    if (x < x0) continue;
                    k.Box(mat, new Vector3(x + on / 2, AbProfile(z) + 0.004f, z), new Vector3(on, 0.008f, 0.15f));
                }
            }
            Line("lane_white", 3.75f, 0.3f); Line("lane_white", 11.25f, 0.3f); Dashes("lane_white", 7.5f, 6, 18);
            Line("lane_yellow", -3.75f, 0.15f); Line("lane_yellow", -14.25f, 0.15f); Line("lane_yellow", -9f, 0.15f);
            Dashes("lane_yellow", -6.5f, 3, 9); Dashes("lane_yellow", -11.5f, 3, 9);
            // Mittelstreifen: Betonschutzwand mit Blendschutz (Seite A), Schutzplanke (Seite B)
            float yb2 = AbProfile(2.45f);
            k.Box("concrete", new Vector3(xm, yb2 + 0.13f, 2.45f), new Vector3(x1 - x0, 0.26f, 0.62f));
            k.Box("concrete", new Vector3(xm, yb2 + 0.55f, 2.45f), new Vector3(x1 - x0, 0.6f, 0.26f));
            k.Box("glare_green", new Vector3(xm, yb2 + 1.35f, 2.45f), new Vector3(x1 - x0, 0.95f, 0.04f));
            float yg = AbProfile(-2.3f);
            k.Box("guardrail", new Vector3(xm, yg + 0.62f, -2.3f), new Vector3(x1 - x0, 0.31f, 0.08f));
            k.Box("guardrail", new Vector3(xm, yg + 0.62f, -15.9f), new Vector3(x1 - x0, 0.31f, 0.08f));
            for (float x = x0 + 1; x < MathF.Min(x1, x0 + 600); x += 4)
            {
                float px = side > 0 ? x : x1 - (x - x0);
                k.Box("steel", new Vector3(px, yg + 0.35f, -2.36f), new Vector3(0.1f, 0.7f, 0.06f));
                k.Box("steel", new Vector3(px, AbProfile(-15.9f) + 0.35f, -15.84f), new Vector3(0.1f, 0.7f, 0.06f));
            }
        }
        // Schutzplanken im Baufeld (Seite B, unerreichbar, daher ohne Kollision)
        for (float x = -63; x < 64; x += 2)
        {
            k.Box("steel", new Vector3(x, AbProfile(-2.3f) + 0.35f, -2.36f), new Vector3(0.1f, 0.7f, 0.06f));
            k.Box("steel", new Vector3(x, AbProfile(-15.9f) + 0.35f, -15.84f), new Vector3(0.1f, 0.7f, 0.06f));
        }
        k.Box("guardrail", new Vector3(0, AbProfile(-2.3f) + 0.62f, -2.3f), new Vector3(127.8f, 0.31f, 0.08f));
        k.Box("guardrail", new Vector3(0, AbProfile(-15.9f) + 0.62f, -15.9f), new Vector3(127.8f, 0.31f, 0.08f));
        k.Build(scenery, "Autobahn");

        // Betonschutzwand mit Blendschutzzaun zwischen Baufeld und Verkehr (mit Kollision)
        var w = new MeshKit();
        for (float x = -63.9f; x < 63.9f; x += 4f)
        {
            float cx = x + 2f, y = soil.Height(cx, 2.45f);
            Barrier(w, new Vector3(cx, y, 2.45f), 4f, false);
        }
        // Absperrung an beiden Enden des Baufelds
        for (int side = -1; side <= 1; side += 2)
        {
            float bx = side * 62.6f;
            for (float z = 2.8f; z < 17.6f; z += 2f)
            {
                float cz = z + 1f, y = soil.Height(bx, cz);
                Barrier(w, new Vector3(bx, y, cz), 2f, true);
            }
            // fahrbare Absperrtafel vor dem Baufeld (Blick des Verkehrs)
            ClosureBoard(w, new Vector3(side * 78f, AbProfile(9f), 9.4f), side);
            ClosureBoard(w, new Vector3(side * 74f, AbProfile(5.6f), 5.6f), side);
            for (int i = 0; i < 9; i++)
            {
                float lx = side * (66f + i * 9f), lz = 3.4f + i * 1.15f;
                Beacon(w, new Vector3(lx, AbProfile(lz), lz));
            }
        }
        w.Build(scenery, "Absperrung");

        // Bauzaun um Baustraße und Lager
        var f = new MeshKit();
        for (float t = -63.2f; t < 63.2f - 0.1f; t += 3.5f) FencePanel(f, new Vector3(t + 1.75f, 0, 63.3f), true);
        for (int side = -1; side <= 1; side += 2)
            for (float t = 17.6f; t < 63.2f - 0.1f; t += 3.5f) FencePanel(f, new Vector3(side * 63.3f, 0, t + 1.75f), false);
        f.Build(scenery, "Bauzaun");

        // Lärmschutzwand jenseits von Fahrbahn B
        var lw = new MeshKit();
        lw.Box("noise_wall", new Vector3(0, 1.6f, -24.5f), new Vector3(2 * L, 4.2f, 0.18f));
        for (float x = -600; x < 600; x += 2.5f) lw.Box("noise_wall", new Vector3(x, 1.6f, -24.4f), new Vector3(0.06f, 4.0f, 0.04f));
        for (float x = -400; x < 400; x += 5) lw.Box("steel", new Vector3(x, 1.8f, -24.38f), new Vector3(0.2f, 4.6f, 0.14f));
        lw.Build(scenery, "Laermschutzwand");

        Overpass(95f);
        SiteFacilitiesAutobahn();
        TreeRing(320, 70, 400, (x, z) => MathF.Abs(z) < 32 || (MathF.Abs(x - 95) < 14 && MathF.Abs(z) < 95), 77, 0.35f);
        WindTurbines();
        var traffic = new AbTraffic { Name = "Verkehr" };
        scenery.AddChild(traffic);
        traffic.Setup();
    }

    /// <summary>Transportable Betonschutzwand (Segment) mit Blendschutzlamellen und Kollision.</summary>
    void Barrier(MeshKit k, Vector3 c, float len, bool alongZ)
    {
        var rot = alongZ ? new Quaternion(Vector3.Up, MathF.PI / 2) : Quaternion.Identity;
        k.Box("concrete", c + new Vector3(0, 0.13f, 0), new Vector3(len - 0.02f, 0.26f, 0.62f), rot, 0.02f);
        k.Box("concrete", c + new Vector3(0, 0.55f, 0), new Vector3(len - 0.02f, 0.6f, 0.26f), rot, 0.02f);
        k.Box("reflector", c + rot * new Vector3(0, 0.62f, 0.135f), new Vector3(0.18f, 0.08f, 0.01f), rot);
        if (!alongZ)
            for (float u = -len / 2 + 0.15f; u < len / 2; u += 0.3f)
                k.Box("glare_green", c + rot * new Vector3(u, 1.35f, 0), new Vector3(0.1f, 0.95f, 0.012f), rot * new Quaternion(Vector3.Up, 1.0f));
        else
            for (float u = -len / 2 + 0.2f; u < len / 2; u += 0.5f)
            {
                k.Box("fence", c + rot * new Vector3(u, 1.3f, 0), new Vector3(0.04f, 0.9f, 0.04f), rot);
            }
        if (!alongZ) k.Box("steel", c + new Vector3(0, 1.86f, 0), new Vector3(len, 0.04f, 0.05f));
        AddStatic(c + new Vector3(0, 1.0f, 0), alongZ ? new Vector3(0.62f, 2.0f, len) : new Vector3(len, 2.0f, 0.62f));
    }

    /// <summary>Bauzaunfeld 3,5 m mit Betonfuß.</summary>
    public void FencePanel(MeshKit k, Vector3 p, bool alongX)
    {
        p.Y = soil.Height(p.X, p.Z);
        var rot = alongX ? Quaternion.Identity : new Quaternion(Vector3.Up, MathF.PI / 2);
        k.Box("concrete", p + new Vector3(0, 0.08f, 0) + rot * new Vector3(-1.72f, 0, 0), new Vector3(0.7f, 0.16f, 0.22f), rot, 0.02f);
        k.Box("fence", p + rot * new Vector3(-1.72f, 1.1f, 0), new Vector3(0.05f, 2.0f, 0.05f), rot);
        k.Box("fence", p + rot * new Vector3(0, 2.07f, 0), new Vector3(3.45f, 0.05f, 0.05f), rot);
        k.Box("fence", p + rot * new Vector3(0, 0.25f, 0), new Vector3(3.45f, 0.05f, 0.05f), rot);
        for (float u = -1.6f; u < 1.65f; u += 0.25f) k.Box("fence", p + rot * new Vector3(u, 1.16f, 0), new Vector3(0.012f, 1.8f, 0.012f), rot);
        for (float v = 0.45f; v < 2.0f; v += 0.3f) k.Box("fence", p + rot * new Vector3(0, v, 0), new Vector3(3.4f, 0.012f, 0.012f), rot);
        AddStatic(p + new Vector3(0, 1.1f, 0), alongX ? new Vector3(3.5f, 2.2f, 0.3f) : new Vector3(0.3f, 2.2f, 3.5f));
    }

    /// <summary>Leitbake (rot-weiß) auf Fußplatte.</summary>
    void Beacon(MeshKit k, Vector3 p)
    {
        k.Box("black_plastic", p + new Vector3(0, 0.03f, 0), new Vector3(0.7f, 0.06f, 0.4f));
        for (int i = 0; i < 4; i++)
            k.Box(i % 2 == 0 ? "warn_red" : "reflector", p + new Vector3(0, 0.28f + i * 0.22f, 0), new Vector3(0.05f, 0.22f, 0.25f));
        k.Sphere("beacon", p + new Vector3(0, 1.3f, 0), 0.08f, 8);
    }

    /// <summary>Fahrbare Absperrtafel (Anhänger) mit Schrägstreifen und Blitzleuchten, Blickrichtung zum Verkehr.</summary>
    void ClosureBoard(MeshKit k, Vector3 p, int side)
    {
        float face = p.X + side * 0.06f;
        k.Box("orange_van", p + new Vector3(0, 0.55f, 0), new Vector3(1.6f, 0.4f, 2.0f), 0.04f);
        k.CylX("rubber", p + new Vector3(-0.3f, 0.33f, -1.05f), 0.33f, 0.2f);
        k.CylX("rubber", p + new Vector3(-0.3f, 0.33f, 1.05f), 0.33f, 0.2f);
        k.Box("dark_metal", p + new Vector3(0, 2.3f, 0), new Vector3(0.1f, 2.6f, 3.4f));
        // Schrägstreifen (rot/weiß) auf der Tafel, im Querschnitt z-y
        var rect = new[] { new Vector2(-1.6f, 1.1f), new Vector2(1.6f, 1.1f), new Vector2(1.6f, 3.5f), new Vector2(-1.6f, 3.5f) };
        for (int i = -12; i < 14; i++)
        {
            var band = Sprinter.ClipBand(rect, 1f, i * 0.4f, i * 0.4f + 0.2828f);
            if (band.Count < 3) continue;
            var pts = new Vector3[band.Count];
            for (int q = 0; q < band.Count; q++) pts[q] = new Vector3(face, p.Y + band[q].Y, p.Z + band[q].X);
            k.Poly(i % 2 == 0 ? "warn_red" : "reflector", pts, new Vector3(p.X - side, p.Y + 2.3f, p.Z));
        }
        foreach (var (lz, ly) in new[] { (-1.3f, 3.75f), (1.3f, 3.75f), (-1.3f, 0.85f), (1.3f, 0.85f) })
            k.CylX("beacon", new Vector3(face + side * 0.05f, p.Y + ly, p.Z + lz), 0.13f, 0.06f, 12);
        k.Box("reflector", new Vector3(face + side * 0.01f, p.Y + 2.3f, p.Z), new Vector3(0.01f, 0.6f, 0.6f));
    }

    /// <summary>Überführung eines Wirtschaftswegs über die Autobahn.</summary>
    void Overpass(float bx)
    {
        var k = new MeshKit();
        float top = 7.2f, half = 4.5f, zEnd = 26f;
        k.Box("concrete", new Vector3(bx, top - 0.6f, 0), new Vector3(2 * half, 1.2f, 2 * zEnd), 0.05f);
        k.Box("asphalt", new Vector3(bx, top + 0.02f, 0), new Vector3(2 * half - 1.2f, 0.04f, 2 * zEnd));
        k.Box("concrete", new Vector3(bx, 3.0f, 0), new Vector3(1.4f, 6.0f, 3.6f), 0.05f);           // Mittelpfeiler
        for (int s = -1; s <= 1; s += 2)
        {
            k.Box("concrete", new Vector3(bx, 3.3f, s * (zEnd - 2f)), new Vector3(2 * half + 1, 6.6f, 4f), 0.05f); // Widerlager
            k.Box("concrete", new Vector3(bx + s * (half - 0.2f), top + 0.35f, 0), new Vector3(0.4f, 0.7f, 2 * zEnd));
            k.Box("steel", new Vector3(bx + s * (half - 0.2f), top + 1.05f, 0), new Vector3(0.08f, 0.08f, 2 * zEnd));
            for (float z = -zEnd; z <= zEnd; z += 2f) k.Box("steel", new Vector3(bx + s * (half - 0.2f), top + 0.85f, z), new Vector3(0.06f, 0.5f, 0.06f));
            // Rampen (Dämme) zu beiden Seiten
            float z0 = s * zEnd, z1 = s * 95f;
            var a = new Vector3(bx - half - 0.5f, top, z0); var b = new Vector3(bx + half + 0.5f, top, z0);
            var c = new Vector3(bx + half + 6f, -0.05f, z1); var d = new Vector3(bx - half - 6f, -0.05f, z1);
            k.Poly("outer_grass", new[] { a, b, c, d }, new Vector3(bx, -10, (z0 + z1) / 2));
            k.Poly("outer_grass", new[] { a, d, new Vector3(bx - half - 9f, -0.05f, z0) }, new Vector3(bx, 0, (z0 + z1) / 2));
            k.Poly("outer_grass", new[] { b, c, new Vector3(bx + half + 9f, -0.05f, z0) }, new Vector3(bx, 0, (z0 + z1) / 2));
            k.Box("asphalt", new Vector3(bx, top / 2 + 0.03f, (z0 + z1) / 2), new Vector3(2 * half - 1.2f, 0.04f, MathF.Sqrt(top * top + (z1 - z0) * (z1 - z0))),
                new Quaternion(Vector3.Right, s * MathF.Atan2(top, MathF.Abs(z1 - z0))));
        }
        k.Build(scenery, "Ueberfuehrung");
    }

    void SiteFacilitiesAutobahn()
    {
        var k = new MeshKit();
        var T = soil;
        // Baucontainer (zweistöckig) und Toilette
        float cx = 54, cz = 54, cy = T.Height(cx, cz);
        k.Box("paint_white", new Vector3(cx, cy + 1.3f, cz), new Vector3(2.45f, 2.6f, 6f), 0.06f);
        k.Box("container_blue", new Vector3(cx, cy + 3.92f, cz), new Vector3(2.45f, 2.6f, 6f), 0.06f);
        k.Box("glass", new Vector3(cx - 1.24f, cy + 1.6f, cz - 1), new Vector3(0.05f, 0.9f, 1.4f));
        k.Box("glass", new Vector3(cx - 1.24f, cy + 4.2f, cz - 1), new Vector3(0.05f, 0.9f, 1.4f));
        k.Box("container_blue", new Vector3(cx, T.Height(cx, cz + 5.5f) + 1.15f, cz + 5.5f), new Vector3(1.15f, 2.3f, 1.15f), 0.05f);
        AddStatic(new Vector3(cx, cy + 2.6f, cz), new Vector3(2.5f, 5.2f, 6f));
        AddStatic(new Vector3(cx, cy + 1.15f, cz + 5.5f), new Vector3(1.2f, 2.3f, 1.2f));
        var m = map ?? MapDef.Get("autobahn");
        ConcretePlant(k, m.concretePlant);
        AsphaltPlant(k, m.asphaltPlant);
        // Deponie-Begrenzung
        var D = DepAutobahn;
        for (float z = D.Position.Y + 1; z < D.End.Y; z += 1.65f) { float y = T.Height(D.Position.X - 1, z); k.Box("concrete", new Vector3(D.Position.X - 1, y + 0.4f, z), new Vector3(0.8f, 0.8f, 1.6f), 0.04f); AddStatic(new Vector3(D.Position.X - 1, y + 0.4f, z), new Vector3(0.8f, 0.8f, 1.6f)); }
        Sign(k, new Vector3(D.End.X + 1.5f, 0, D.Position.Y - 1.5f), "paint_red");
        Sign(k, new Vector3(m.asphaltPlant.X + 4, 0, m.asphaltPlant.Y - 7), "paint_orange");
        // Lagerplatz-Begrenzung (Kran)
        var Y = m.yard;
        foreach (var c in new[] { Y.Position, new Vector2(Y.End.X, Y.Position.Y), new Vector2(Y.Position.X, Y.End.Y), Y.End })
        {
            float y = T.Height(c.X, c.Y);
            k.Cyl("paint_red", new Vector3(c.X, y + 0.5f, c.Y), 0.08f, 0.08f, 1f, 8, Quaternion.Identity);
            k.Cyl("paint_white", new Vector3(c.X, y + 0.75f, c.Y), 0.081f, 0.081f, 0.2f, 8, Quaternion.Identity);
        }
        // Paletten mit Randsteinen und Leitbaken-Vorrat
        for (int i = 0; i < 5; i++)
        {
            float x = 20 + i * 1.6f, z = 40.5f; float y = T.Height(x, z);
            k.Box("timber", new Vector3(x, y + 0.07f, z), new Vector3(1.2f, 0.14f, 0.8f), 0.01f);
            k.Box("concrete", new Vector3(x, y + 0.45f, z), new Vector3(1.0f, 0.6f, 0.7f), 0.03f);
            AddStatic(new Vector3(x, y + 0.4f, z), new Vector3(1.2f, 0.8f, 0.8f));
        }
        for (int i = 0; i < 6; i++) Beacon(k, new Vector3(30 + i * 0.8f, T.Height(30 + i * 0.8f, 42), 42));
        // Leitkegel auf dem Bankett
        for (float x = -50; x <= 50; x += 10)
        {
            float z = 15.4f, y = T.Height(x, z);
            k.Cyl("paint_orange", new Vector3(x, y + 0.38f, z), 0.04f, 0.17f, 0.75f, 12, Quaternion.Identity);
            k.Cyl("reflector", new Vector3(x, y + 0.5f, z), 0.075f, 0.1f, 0.12f, 12, Quaternion.Identity);
            k.Box("black_plastic", new Vector3(x, y + 0.02f, z), new Vector3(0.38f, 0.04f, 0.38f));
        }
        // Verkehrszeichen für den Verkehr auf B (Tempo 60) – runde Schilder
        foreach (var (sx, sz) in new[] { (-90f, -16.8f), (90f, -1.2f), (-160f, -16.8f), (160f, -1.2f) })
        {
            float y = AbProfile(sz);
            k.Cyl("steel", new Vector3(sx, y + 1.2f, sz), 0.04f, 0.04f, 2.4f, 8, Quaternion.Identity);
            k.CylX("warn_red", new Vector3(sx, y + 2.6f, sz), 0.42f, 0.03f, 20);
            k.CylX("paint_white", new Vector3(sx + MathF.Sign(sx) * 0.02f, y + 2.6f, sz), 0.33f, 0.03f, 20);
        }
        k.Build(scenery, "Baustelleneinrichtung");
    }

    void WindTurbines()
    {
        var spin = new List<(Node3D, float)>();
        foreach (var (x, z, ph) in new[] { (420f, -520f, 0.3f), (560f, -470f, 1.4f), (300f, -640f, 2.2f), (-480f, 560f, 0.9f) })
        {
            var k = new MeshKit();
            k.Cyl("paint_white", new Vector3(x, 45, z), 1.4f, 2.6f, 90, 20, Quaternion.Identity, true);
            k.Box("paint_white", new Vector3(x, 91, z + 2), new Vector3(3, 3, 8), 0.6f);
            k.Build(scenery, "Windrad");
            var hub = new Node3D { Name = "Rotor", Position = new Vector3(x, 91, z + 6.3f) };
            scenery.AddChild(hub);
            var r = new MeshKit();
            r.Sphere("paint_white", Vector3.Zero, 1.6f, 12);
            for (int b = 0; b < 3; b++)
            {
                float a = b * MathF.Tau / 3;
                var dir = new Vector3(MathF.Cos(a), MathF.Sin(a), 0);
                r.Beam("paint_white", dir * 1.4f, dir * 46f, 2.2f, 0.5f, Vector3.Back, 0.1f);
            }
            r.Build(hub, "Blaetter", false);
            hub.Rotation = new Vector3(0, 0, ph);
            spin.Add((hub, 1.4f));
        }
        var s = new Spinner { Name = "Windraeder" };
        s.items.AddRange(spin);
        scenery.AddChild(s);
    }
}

/// <summary>Dreht Knoten um ihre Z-Achse (Windräder).</summary>
public partial class Spinner : Node
{
    public readonly List<(Node3D n, float speed)> items = new();
    public override void _Process(double delta)
    {
        foreach (var (n, sp) in items) n.RotateObjectLocal(Vector3.Back, sp * (float)delta * 0.6f);
    }
}

/// <summary>Fließender Verkehr auf Fahrbahn B (nur Darstellung): 2+2 Fahrstreifen, je Streifen gleiche Geschwindigkeit.</summary>
public partial class AbTraffic : Node3D
{
    struct Car { public Node3D n; public float x, speed, z, y; public int dir; }
    readonly List<Car> cars = new();
    const float Span = 650f;
    static readonly Dictionary<string, ArrayMesh> meshes = new();

    static ArrayMesh Mesh(string type, string paint)
    {
        string key = type + "/" + paint;
        if (meshes.TryGetValue(key, out var m)) return m;
        var k = new MeshKit();
        if (type == "car")
        {
            k.Box(paint, new Vector3(0, 0.62f, 0), new Vector3(1.8f, 0.62f, 4.5f), 0.12f);
            k.Box(paint, new Vector3(0, 1.2f, -0.25f), new Vector3(1.62f, 0.55f, 2.3f), 0.15f);
            k.Box("glass", new Vector3(0, 1.2f, -0.25f), new Vector3(1.64f, 0.42f, 2.2f), 0.1f);
            foreach (float wz in new[] { -1.4f, 1.4f }) foreach (float wx in new[] { -0.82f, 0.82f }) k.CylX("rubber", new Vector3(wx, 0.32f, wz), 0.32f, 0.22f, 14);
            k.Box("headlight", new Vector3(0.6f, 0.72f, 2.24f), new Vector3(0.35f, 0.12f, 0.04f)); k.Box("headlight", new Vector3(-0.6f, 0.72f, 2.24f), new Vector3(0.35f, 0.12f, 0.04f));
            k.Box("taillight", new Vector3(0.65f, 0.8f, -2.24f), new Vector3(0.3f, 0.12f, 0.04f)); k.Box("taillight", new Vector3(-0.65f, 0.8f, -2.24f), new Vector3(0.3f, 0.12f, 0.04f));
        }
        else if (type == "van")
        {
            k.Box(paint, new Vector3(0, 1.35f, -0.3f), new Vector3(2.0f, 2.1f, 5.0f), 0.1f);
            k.Box(paint, new Vector3(0, 0.9f, 2.55f), new Vector3(1.95f, 1.0f, 1.1f), 0.15f);
            k.Box("glass", new Vector3(0, 1.75f, 2.0f), new Vector3(1.9f, 0.7f, 0.5f), 0.05f);
            foreach (float wz in new[] { -2.0f, 2.1f }) foreach (float wx in new[] { -0.88f, 0.88f }) k.CylX("rubber", new Vector3(wx, 0.36f, wz), 0.36f, 0.24f, 14);
            k.Box("headlight", new Vector3(0.65f, 0.9f, 3.1f), new Vector3(0.3f, 0.15f, 0.04f)); k.Box("headlight", new Vector3(-0.65f, 0.9f, 3.1f), new Vector3(0.3f, 0.15f, 0.04f));
        }
        else // Sattelzug
        {
            k.Box(paint, new Vector3(0, 2.0f, 6.6f), new Vector3(2.5f, 2.9f, 2.3f), 0.12f);
            k.Box("glass", new Vector3(0, 2.6f, 7.76f), new Vector3(2.3f, 1.0f, 0.04f));
            k.Box("dark_metal", new Vector3(0, 0.75f, 4.6f), new Vector3(2.3f, 0.5f, 6.2f));
            k.Box(paint == "paint_white" || paint == "paint_yellow" ? "container_blue" : "paint_white", new Vector3(0, 2.35f, -1.6f), new Vector3(2.55f, 2.9f, 13.6f), 0.05f);
            k.Box("dark_metal", new Vector3(0, 0.75f, -1.6f), new Vector3(2.3f, 0.3f, 13.2f));
            foreach (float wz in new[] { 6.9f, 3.6f, 2.3f, -5.4f, -6.7f, -8.0f })
                foreach (float wx in new[] { -1.05f, 1.05f }) k.CylX("rubber", new Vector3(wx, 0.5f, wz), 0.5f, 0.5f, 16);
            k.Box("headlight", new Vector3(0.9f, 1.0f, 7.77f), new Vector3(0.35f, 0.15f, 0.04f)); k.Box("headlight", new Vector3(-0.9f, 1.0f, 7.77f), new Vector3(0.35f, 0.15f, 0.04f));
            k.Box("taillight", new Vector3(0.95f, 1.0f, -8.42f), new Vector3(0.3f, 0.15f, 0.04f)); k.Box("taillight", new Vector3(-0.95f, 1.0f, -8.42f), new Vector3(0.3f, 0.15f, 0.04f));
        }
        m = k.BuildMesh();
        meshes[key] = m;
        return m;
    }

    public void Setup()
    {
        var r = new Rng(2024);
        string[] carPaints = { "paint_white", "dark_metal", "steel", "paint_blue", "paint_red", "black_plastic", "container_blue", "steel" };
        string[] truckPaints = { "paint_white", "paint_red", "container_blue", "paint_blue", "paint_yellow", "orange_van" };
        // (z, Richtung, Geschwindigkeit, Lkw-Anteil)
        var lanes = new[] { (-5.1f, 1, 21.5f, 0.45f), (-7.75f, 1, 23.5f, 0.05f), (-10.25f, -1, 23f, 0.05f), (-12.9f, -1, 21f, 0.45f) };
        foreach (var (z, dir, speed, truckShare) in lanes)
        {
            float x = -Span + r.Next() * 40;
            while (x < Span)
            {
                float t = r.Next();
                string type = t < truckShare ? "truck" : t < truckShare + 0.15f ? "van" : "car";
                string paint = type == "truck" ? truckPaints[(int)(r.Next() * truckPaints.Length)] : carPaints[(int)(r.Next() * carPaints.Length)];
                var mi = new MeshInstance3D { Mesh = Mesh(type, paint), CastShadow = GeometryInstance3D.ShadowCastingSetting.On };
                mi.Rotation = new Vector3(0, dir > 0 ? MathF.PI / 2 : -MathF.PI / 2, 0);
                AddChild(mi);
                cars.Add(new Car { n = mi, x = x, speed = speed, z = z, y = World.AbProfile(z), dir = dir });
                x += (type == "truck" ? 18f : 6f) + 25f + r.Next() * 90f;
            }
        }
        foreach (var c in cars) c.n.Position = new Vector3(c.x, c.y, c.z);
    }

    public override void _Process(double delta)
    {
        float dt = (float)delta;
        for (int i = 0; i < cars.Count; i++)
        {
            var c = cars[i];
            c.x += c.dir * c.speed * dt;
            if (c.x > Span) c.x -= 2 * Span; else if (c.x < -Span) c.x += 2 * Span;
            c.n.Position = new Vector3(c.x, c.y, c.z);
            cars[i] = c;
        }
    }
}
