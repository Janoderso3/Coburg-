using Godot;
using System;
using System.Collections.Generic;

namespace BauSandbox;

/// <summary>
/// Orangefarbener Service-Transporter (Hochdach, langer Radstand) der Straßenmeisterei:
/// Rundumleuchten, rot-weiße Warnmarkierung, Hecktüren mit Regalen für das Asphalt-Handwerkzeug.
/// Am Heck nimmt der Bauarbeiter Schaufel, Abbruchhammer, Fugenschneider, Rüttelplatte und Kaltasphalt.
/// </summary>
public partial class Sprinter : VehicleBase
{
    WheelSim ws;
    Node3D doorL, doorR;
    float doorPos = 1f, doorTarget = 1f;
    const float Len = 7.0f, Wd = 1.98f, Roof = 2.65f, Floor = 0.55f;
    bool wasMoving;

    public static Sprinter Create(Node parent, Vector3 pos, float yaw)
    {
        var s = new Sprinter { Name = "Sprinter" };
        s.Build();
        parent.AddChild(s);
        s.GlobalTransform = new Transform3D(new Basis(Vector3.Up, yaw), pos);
        s.spawn = s.GlobalTransform;
        s.ws.Init(s);
        return s;
    }

    public Vector3 ShelfPoint()
    {
        var p = GlobalTransform * new Vector3(0, 0, -Len / 2 - 0.9f);
        float y = SoilTerrain.I != null && SoilTerrain.I.Inside(p.X, p.Z) ? SoilTerrain.I.Height(p.X, p.Z) : GlobalPosition.Y - 0.4f;
        return new Vector3(p.X, y, p.Z);
    }

    void Build()
    {
        displayName = "Service-Transporter (Sprinter)"; shortName = "Sprinter"; camDistance = 9.5f; camHeight = 1.6f;
        SetupBody(3500f, new Vector3(0, 0.85f, 0.2f), BoxInertia(3500f, 2f, 2.4f, 7f));
        SetupEngine(4, 750, 4200, 110f, 420f, 0.7f);
        var k = new MeshKit();
        // ---------- Karosserie (Seitenprofil z,y) ----------
        var prof = new[]
        {
            new Vector2(3.5f, 0.42f), new Vector2(3.53f, 0.82f), new Vector2(3.42f, 1.02f), new Vector2(2.72f, 1.24f),
            new Vector2(1.92f, 2.14f), new Vector2(1.62f, 2.6f), new Vector2(1.3f, Roof), new Vector2(-3.42f, Roof),
            new Vector2(-3.5f, 2.58f), new Vector2(-3.5f, 0.45f),
        };
        k.ProfileX("orange_van", prof, Wd);
        // Stoßfänger, Radläufe, Schweller
        k.Box("black_plastic", new Vector3(0, 0.52f, 3.52f), new Vector3(2.02f, 0.3f, 0.16f), 0.05f);
        k.Box("black_plastic", new Vector3(0, 0.5f, -3.55f), new Vector3(2.02f, 0.22f, 0.14f), 0.04f);
        foreach (float sx in new[] { -1f, 1f })
        {
            k.Box("black_plastic", new Vector3(sx * 0.995f, 0.55f, 0.2f), new Vector3(0.04f, 0.16f, 3.0f), 0.01f);
            foreach (float z in new[] { 2.4f, -1.9f })
                k.Box("black_plastic", new Vector3(sx * 0.995f, 0.72f, z), new Vector3(0.05f, 0.22f, 1.0f), 0.02f);
            // Seitenstreifen (retroreflektierend, rot-weiß)
            for (int i = 0; i < 18; i++)
                k.Box(i % 2 == 0 ? "warn_red" : "reflector", new Vector3(sx * 1.0f, 0.95f, -3.2f + i * 0.32f), new Vector3(0.01f, 0.12f, 0.32f));
            // Spiegel
            k.Box("black_plastic", new Vector3(sx * 1.18f, 1.75f, 1.95f), new Vector3(0.2f, 0.32f, 0.08f), 0.02f);
            k.Box("dark_metal", new Vector3(sx * 1.05f, 1.72f, 1.97f), new Vector3(0.14f, 0.04f, 0.04f));
        }
        // Kühlergrill, Kennzeichen
        k.Box("dark_metal", new Vector3(0, 0.88f, 3.5f), new Vector3(1.1f, 0.26f, 0.05f), 0.02f);
        for (int i = 0; i < 4; i++) k.Box("chrome", new Vector3(0, 0.79f + i * 0.06f, 3.53f), new Vector3(1.0f, 0.015f, 0.01f));
        k.Box("paint_white", new Vector3(0, 0.5f, 3.61f), new Vector3(0.52f, 0.12f, 0.01f));
        k.Box("paint_white", new Vector3(0, 0.75f, -3.63f), new Vector3(0.52f, 0.12f, 0.01f));
        // Dachträger + Warnbalken
        k.Box("aluminium", new Vector3(0, Roof + 0.04f, -0.8f), new Vector3(1.8f, 0.04f, 4.6f), 0.01f);
        k.Box("black_plastic", new Vector3(0, Roof + 0.1f, 1.35f), new Vector3(1.5f, 0.1f, 0.3f), 0.03f);
        k.Box("dark_metal", new Vector3(0, Roof + 0.55f, -3.3f), new Vector3(1.6f, 0.9f, 0.06f), 0.02f);   // Heck-Warntafel
        k.Build(this, "Karosserie");
        // Warntafel: gelbe Leuchtpfeile
        var arrow = new MeshKit();
        for (int i = 0; i < 5; i++) arrow.Box("beacon", new Vector3(-0.5f + i * 0.25f, Roof + 0.55f, -3.34f), new Vector3(0.12f, 0.12f, 0.01f));
        arrow.Build(this, "Pfeiltafel", false);
        // Rot-weiße Heckmarkierung (Schrägstreifen) auf den Türen
        var g = new MeshKit();
        g.Box("glass", new Vector3(0, 1.75f, 2.32f), new Vector3(1.9f, 0.72f, 0.04f), Quaternion.FromEuler(new Vector3(-0.83f, 0, 0)));
        foreach (float sx in new[] { -1f, 1f }) g.Box("glass", new Vector3(sx * 0.995f, 1.72f, 1.55f), new Vector3(0.02f, 0.62f, 0.75f));
        g.Build(this, "Scheiben", false);
        var l = new MeshKit();
        foreach (float sx in new[] { -0.72f, 0.72f })
        {
            l.Box("headlight", new Vector3(sx, 1.02f, 3.43f), new Vector3(0.38f, 0.16f, 0.06f), Quaternion.FromEuler(new Vector3(-0.3f, 0, 0)), 0.02f);
            l.Box("taillight", new Vector3(sx * 1.36f, 1.4f, -3.52f), new Vector3(0.12f, 0.6f, 0.04f), 0.01f);
        }
        l.Build(this, "Leuchten", false);
        Excavator.Beacon(this, new Vector3(0.62f, Roof + 0.15f, 1.35f), this);
        Excavator.Beacon(this, new Vector3(-0.62f, Roof + 0.15f, 1.35f), this);
        Excavator.Beacon(this, new Vector3(0.7f, Roof + 1.0f, -3.3f), this);
        Excavator.Beacon(this, new Vector3(-0.7f, Roof + 1.0f, -3.3f), this);
        // ---------- Laderaum mit Regalen ----------
        var r = new MeshKit();
        r.Box("dark_metal", new Vector3(0, Floor, -1.2f), new Vector3(1.86f, 0.04f, 4.5f));
        r.Box("paint_white", new Vector3(0, 1.6f, -1.2f), new Vector3(1.9f, 2.1f, 4.4f));   // Innenverkleidung (von innen sichtbar)
        foreach (float sx in new[] { -1f, 1f })
        {
            float x = sx * 0.7f;
            foreach (float z in new[] { -3.3f, -2.25f, -1.2f }) r.Box("aluminium", new Vector3(sx * 0.48f, 1.5f, z), new Vector3(0.04f, 1.9f, 0.04f));
            foreach (float y in new[] { 0.95f, 1.45f, 1.95f, 2.4f })
                r.Box("aluminium", new Vector3(x, y, -2.25f), new Vector3(0.46f, 0.03f, 2.2f));
            // Werkzeugkoffer, Eimer, Säcke, Kanister
            var rnd = new Rng(sx > 0 ? 3 : 7);
            foreach (float y in new[] { 0.97f, 1.47f, 1.97f })
                for (float z = -3.2f; z < -1.3f; z += 0.42f)
                {
                    float v = rnd.Next();
                    if (v < 0.3f) r.Box(v < 0.15f ? "paint_red" : "black_plastic", new Vector3(x, y + 0.12f, z), new Vector3(0.36f, 0.22f, 0.34f), 0.02f);
                    else if (v < 0.55f) r.Cyl(v < 0.42f ? "paint_white" : "paint_orange", new Vector3(x, y + 0.16f, z), 0.13f, 0.11f, 0.3f, 12, Quaternion.Identity);
                    else if (v < 0.8f) r.Box("black_plastic", new Vector3(x, y + 0.07f, z), new Vector3(0.38f, 0.12f, 0.3f), 0.03f);   // Kaltasphalt-Säcke
                    else r.Box("paint_yellow", new Vector3(x, y + 0.14f, z), new Vector3(0.2f, 0.26f, 0.3f), 0.03f);
                }
        }
        // am Boden: Rüttelplatte, Fugenschneider, Abbruchhammer, Schaufeln
        r.Box("dark_metal", new Vector3(0.2f, Floor + 0.06f, -3.05f), new Vector3(0.5f, 0.08f, 0.6f), 0.02f);
        r.Box("paint_yellow", new Vector3(0.2f, Floor + 0.3f, -3.05f), new Vector3(0.38f, 0.36f, 0.4f), 0.04f);
        r.Box("paint_red", new Vector3(-0.25f, Floor + 0.3f, -2.4f), new Vector3(0.45f, 0.3f, 0.85f), 0.04f);
        r.Cyl("steel", new Vector3(-0.5f, Floor + 0.25f, -2.15f), 0.22f, 0.22f, 0.01f, 24, Quaternion.FromEuler(new Vector3(0, 0, MathF.PI / 2)));
        r.Box("paint_red", new Vector3(0.3f, Floor + 0.55f, -2.2f), new Vector3(0.18f, 0.42f, 0.16f), 0.03f);
        r.Cyl("steel", new Vector3(0.3f, Floor + 0.2f, -2.2f), 0.022f, 0.022f, 0.5f, 8, Quaternion.Identity);
        for (int i = 0; i < 3; i++) r.Beam("timber", new Vector3(-0.3f + i * 0.12f, Floor + 0.05f, -1.4f), new Vector3(-0.3f + i * 0.12f, 2.0f, -1.15f), 0.035f, 0.035f, Vector3.Forward, 0);
        r.Build(this, "Laderaum");
        AddChild(new OmniLight3D { Position = new Vector3(0, 2.3f, -2.4f), OmniRange = 3.6f, LightEnergy = 0.9f, LightColor = new Color(1f, 0.96f, 0.88f), ShadowEnabled = false });
        // ---------- Hecktüren ----------
        doorL = Door(+1f); doorR = Door(-1f);
        cabEye = Marker(this, "Fahrerauge", new Vector3(0.48f, 1.78f, 1.55f));
        exhaust = Marker(this, "Auspuff", new Vector3(-0.6f, 0.32f, -3.4f));
        AddBox(new Vector3(0, 1.55f, 0), new Vector3(Wd, 2.2f, Len));
        AddBox(new Vector3(0, 0.75f, 2.9f), new Vector3(Wd, 0.6f, 1.2f));
        // ---------- Fahrwerk ----------
        ws = new WheelSim { maxTorque = 420f, finalDrive = 3.9f, speedLimit = 25f, idle = 750, maxRpm = 4200, shiftUp = 3200, shiftDown = 1500, maxSteerDeg = 36f, gears = new[] { 4.4f, 2.6f, 1.6f, 1.2f, 1.0f, 0.82f }, reverseGear = 4.0f, brakeForce = 9000f };
        float wr = 0.37f;
        foreach (float z in new[] { 2.42f, -1.9f })
            foreach (float sx in new[] { -1f, 1f })
            {
                var vis = WheelLoader.Wheel(this, wr, 0.24f, "steel");
                ws.Add(new Vector3(sx * 0.86f, wr + 0.18f, z), wr, 0.18f, 3500f / 4f, z > 0, z < 0, vis);
            }
    }

    Node3D Door(float side)
    {
        // Scharnier an der Heckkante, Tür reicht im geschlossenen Zustand zur Mitte
        var d = new Node3D { Name = side > 0 ? "TuerL" : "TuerR", Position = new Vector3(side * Wd / 2, 0, -Len / 2) };
        AddChild(d);
        var k = new MeshKit();
        float w = Wd / 2 - 0.01f;
        k.Box("orange_van", new Vector3(-side * w / 2, 1.5f, 0.02f), new Vector3(w, 2.0f, 0.05f), 0.01f);
        k.Box("glass", new Vector3(-side * w / 2, 2.15f, -0.01f), new Vector3(w * 0.75f, 0.5f, 0.02f));
        // Schrägstreifen rot/weiß (DIN 30710) auf der Außenseite
        var rect = new[] { new Vector2(-side * 0.04f, 0.55f), new Vector2(-side * (w - 0.04f), 0.55f), new Vector2(-side * (w - 0.04f), 1.85f), new Vector2(-side * 0.04f, 1.85f) };
        for (int i = -10; i < 14; i++)
        {
            float o = i * 0.2f;
            // Band zwischen den Geraden y = x*s + o und y = x*s + o + 0.1 (45°, zur Mitte fallend)
            var band = ClipBand(rect, side, o, o + 0.1414f);
            if (band.Count < 3) continue;
            var pts = new Vector3[band.Count];
            for (int q = 0; q < band.Count; q++) pts[q] = new Vector3(band[q].X, band[q].Y, -0.012f);
            k.Poly(i % 2 == 0 ? "warn_red" : "reflector", pts, new Vector3(-side * w / 2, 1.2f, 0.5f));
        }
        k.Box("chrome", new Vector3(-side * (w - 0.1f), 1.3f, -0.02f), new Vector3(0.04f, 0.2f, 0.03f));
        k.Build(d, "Tuer");
        return d;
    }

    /// <summary>Schneidet das Rechteck mit dem Streifen o0 &lt; y - s*x &lt; o1 (Sutherland-Hodgman).</summary>
    public static List<Vector2> ClipBand(Vector2[] poly, float side, float o0, float o1)
    {
        float s = side;
        var list = new List<Vector2>(poly);
        list = Clip(list, p => (p.Y - s * p.X) - o0);
        list = Clip(list, p => o1 - (p.Y - s * p.X));
        return list;
    }

    static List<Vector2> Clip(List<Vector2> pts, Func<Vector2, float> f)
    {
        var o = new List<Vector2>();
        for (int i = 0; i < pts.Count; i++)
        {
            var a = pts[i]; var b = pts[(i + 1) % pts.Count];
            float fa = f(a), fb = f(b);
            if (fa >= 0) o.Add(a);
            if ((fa >= 0) != (fb >= 0)) o.Add(a + (b - a) * (fa / (fa - fb)));
        }
        return o;
    }

    public override ControlsInfo Controls()
    {
        var c = new ControlsInfo { lUp = "Gas", lDown = "Bremse/Rückwärts", lLeft = "Links", lRight = "Rechts" };
        c.buttons.Add(("doors", doorTarget > 0.5f ? "Türen zu" : "Türen auf", "Hecktüren"));
        return c;
    }

    public override bool OnButton(string id)
    {
        if (id != "doors") return false;
        doorTarget = doorTarget > 0.5f ? 0f : 1f;
        SoundFX.I?.Play("clank", GlobalTransform * new Vector3(0, 1.2f, -Len / 2), 0.4f);
        return true;
    }

    public override void _PhysicsProcess(double delta)
    {
        float dt = (float)delta;
        var inp = isActive ? input : ControlInput.None;
        ws.Step(inp.ly, inp.lx, dt);
        bool moving = MathF.Abs(SpeedKmh) > 1f;
        if (moving && doorTarget > 0.5f && MathF.Abs(SpeedKmh) > 8f) { doorTarget = 0; Hud.Toast("Hecktüren beim Losfahren geschlossen.", ToastKind.Info); }
        wasMoving = moving;
        UpdateEngine(MathF.Max(ws.throttleOut, 0.05f), ws.throttleOut * 0.6f, dt);
        if (engine != null) { engine.rpm = ws.rpm; engine.beeper = false; }
        ComputeStability(3f, 0.9f);
    }

    public override void _Process(double delta)
    {
        base._Process(delta);
        doorPos = U.Approach(doorPos, doorTarget, (float)delta * 1.6f);
        float a = U.Smooth(0, 1, doorPos) * Mathf.DegToRad(100f);
        doorL.Rotation = new Vector3(0, -a, 0);
        doorR.Rotation = new Vector3(0, a, 0);
    }

    public override List<(string, string, string)> HudLines() => new()
    {
        ("Tempo", U.Fmt(MathF.Abs(SpeedKmh), 0) + " km/h", ws.gear == -1 ? "Rückwärts" : $"Gang {ws.gear}"),
        ("Laderaum", doorTarget > 0.5f ? "Türen offen" : "Türen zu", "Werkzeug am Heck holen (zu Fuß, E)"),
    };
}
