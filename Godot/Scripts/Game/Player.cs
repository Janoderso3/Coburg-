using Godot;
using System;
using System.Collections.Generic;

namespace BauSandbox;

public enum HandTool { None, Shovel, Breaker, Saw, Plate, ColdMix }

/// <summary>
/// Bauarbeiter zu Fuß (Ego- oder Verfolgersicht): läuft zu den Maschinen, steigt ein und aus,
/// holt Handwerkzeug aus dem Sprinter (Schaufel, Abbruchhammer, Fugenschneider, Rüttelplatte, Kaltasphalt).
/// </summary>
public partial class Player : CharacterBody3D
{
    public static Player I;
    public float yaw, pitch;
    public HandTool tool = HandTool.None;
    public float shovelLoad; public SoilMat shovelMat = SoilMat.Soil;
    public bool firstPerson = true;
    public bool running;          // Motorwerkzeug läuft
    public string hint = "";      // Interaktionshinweis
    public VehicleBase nearVehicle;
    public Sprinter nearVan;
    Node3D visual, legL, legR, armL, armR, toolHolder, toolVis;
    MeshInstance3D shovelContent;
    EngineSynth toolEngine;
    float walkPhase, useT, dustT, shake;
    float vy;
    PhysicsRayQueryParameters3D aimQ;
    static readonly string[] ToolNames = { "keins", "Schaufel", "Abbruchhammer", "Fugenschneider", "Rüttelplatte", "Kaltasphalt" };
    public static string ToolName(HandTool t) => ToolNames[(int)t];

    public static Player Create(Node parent, Vector3 pos, float yaw)
    {
        var p = new Player { Name = "Bauarbeiter" };
        p.Build();
        parent.AddChild(p);
        p.GlobalPosition = pos;
        p.yaw = yaw;
        p.Rotation = new Vector3(0, yaw, 0);
        I = p;
        return p;
    }

    void Build()
    {
        CollisionLayer = Layers.Player;
        CollisionMask = Layers.Terrain | Layers.Vehicle | Layers.Building | Layers.Element;
        FloorMaxAngle = Mathf.DegToRad(50);
        FloorSnapLength = 0.35f;
        var cap = new CollisionShape3D { Shape = new CapsuleShape3D { Radius = 0.3f, Height = 1.8f }, Position = new Vector3(0, 0.9f, 0) };
        AddChild(cap);
        visual = new Node3D { Name = "Figur" }; AddChild(visual);
        var k = new MeshKit();
        // Rumpf: Warnjacke mit Reflexstreifen
        k.Box("workwear", new Vector3(0, 1.22f, 0), new Vector3(0.46f, 0.6f, 0.26f), 0.08f);
        k.Box("reflector", new Vector3(0, 1.08f, 0), new Vector3(0.47f, 0.05f, 0.27f));
        k.Box("reflector", new Vector3(0, 1.3f, 0), new Vector3(0.47f, 0.05f, 0.27f));
        k.Box("workwear", new Vector3(0, 0.88f, 0), new Vector3(0.4f, 0.16f, 0.24f), 0.05f);
        k.Sphere("skin", new Vector3(0, 1.66f, 0.01f), 0.12f, 12);
        k.Sphere("paint_white", new Vector3(0, 1.73f, 0), 0.145f, 12);
        k.Box("paint_white", new Vector3(0, 1.68f, 0.06f), new Vector3(0.3f, 0.02f, 0.32f), 0.01f);
        k.Build(visual, "Koerper");
        Node3D Limb(string name, Vector3 pivot, Vector3 size, string mat, string mat2)
        {
            var n = new Node3D { Name = name, Position = pivot }; visual.AddChild(n);
            var lk = new MeshKit();
            lk.Box(mat, new Vector3(0, -size.Y / 2, 0), size, 0.04f);
            lk.Box(mat2, new Vector3(0, -size.Y + 0.05f, 0.03f), new Vector3(size.X * 1.05f, 0.1f, size.Z * 1.4f), 0.02f);
            lk.Build(n, name);
            return n;
        }
        legL = Limb("BeinL", new Vector3(0.11f, 0.86f, 0), new Vector3(0.16f, 0.86f, 0.18f), "workwear", "black_plastic");
        legR = Limb("BeinR", new Vector3(-0.11f, 0.86f, 0), new Vector3(0.16f, 0.86f, 0.18f), "workwear", "black_plastic");
        armL = Limb("ArmL", new Vector3(0.29f, 1.46f, 0), new Vector3(0.11f, 0.62f, 0.12f), "workwear", "skin");
        armR = Limb("ArmR", new Vector3(-0.29f, 1.46f, 0), new Vector3(0.11f, 0.62f, 0.12f), "workwear", "skin");
        toolHolder = new Node3D { Name = "Werkzeug" }; AddChild(toolHolder);
        toolEngine = new EngineSynth { Name = "Werkzeugmotor", cylinders = 1, idleRpm = 2600, maxRpm = 6200, exhaustRes1 = 240f, exhaustRes2 = 1100f, volume = 0.5f, Position = new Vector3(0, 0.5f, 0.8f), on = false };
        AddChild(toolEngine);
        aimQ = new PhysicsRayQueryParameters3D { CollisionMask = Layers.Ground | Layers.Vehicle, Exclude = new Godot.Collections.Array<Rid> { GetRid() } };
    }

    // ---------------- Werkzeug ----------------
    public void SetTool(HandTool t)
    {
        tool = t; running = false; shovelLoad = 0;
        if (toolVis != null) { toolVis.QueueFree(); toolVis = null; shovelContent = null; }
        toolEngine.on = false;
        if (t == HandTool.None) return;
        toolVis = new Node3D { Name = ToolName(t) };
        toolHolder.AddChild(toolVis);
        var k = new MeshKit();
        switch (t)
        {
            case HandTool.Shovel:
                k.Cyl("timber", new Vector3(0, 0.55f, 0.1f), 0.018f, 0.018f, 1.1f, 8, Quaternion.FromEuler(new Vector3(0.9f, 0, 0)));
                k.Box("steel", new Vector3(0, 0.12f, 0.62f), new Vector3(0.24f, 0.02f, 0.3f), Quaternion.FromEuler(new Vector3(0.25f, 0, 0)), 0.005f);
                k.Box("black_plastic", new Vector3(0, 0.95f, -0.25f), new Vector3(0.14f, 0.03f, 0.03f));
                toolVis.Position = new Vector3(-0.22f, 0.65f, 0.2f);
                break;
            case HandTool.Breaker:
                k.Box("paint_red", new Vector3(0, 0.75f, 0), new Vector3(0.18f, 0.42f, 0.16f), 0.03f);
                k.Box("black_plastic", new Vector3(0, 1.02f, 0), new Vector3(0.5f, 0.05f, 0.05f), 0.01f);
                k.Cyl("steel", new Vector3(0, 0.3f, 0), 0.022f, 0.022f, 0.6f, 8, Quaternion.Identity);
                toolVis.Position = new Vector3(0, 0, 0.55f);
                break;
            case HandTool.Saw:
                k.Box("paint_red", new Vector3(0, 0.35f, 0), new Vector3(0.5f, 0.3f, 0.9f), 0.04f);
                k.Cyl("steel", new Vector3(-0.27f, 0.25f, 0.25f), 0.22f, 0.22f, 0.01f, 24, Quaternion.FromEuler(new Vector3(0, 0, MathF.PI / 2)));
                k.Box("dark_metal", new Vector3(0, 0.2f, 0), new Vector3(0.55f, 0.04f, 0.95f), 0.01f);
                k.Cyl("silo", new Vector3(0.1f, 0.6f, -0.1f), 0.14f, 0.14f, 0.25f, 12, Quaternion.Identity);
                k.Beam("dark_metal", new Vector3(0, 0.35f, -0.4f), new Vector3(0, 0.95f, -0.85f), 0.03f, 0.03f, Vector3.Up, 0);
                k.Box("black_plastic", new Vector3(0, 0.97f, -0.87f), new Vector3(0.5f, 0.04f, 0.04f));
                foreach (float sx in new[] { -0.22f, 0.22f }) foreach (float sz in new[] { -0.35f, 0.35f })
                        k.CylX("rubber", new Vector3(sx, 0.08f, sz), 0.08f, 0.05f, 10);
                toolVis.Position = new Vector3(0, 0, 0.95f);
                break;
            case HandTool.Plate:
                k.Box("dark_metal", new Vector3(0, 0.05f, 0), new Vector3(0.5f, 0.08f, 0.6f), 0.02f);
                k.Box("paint_yellow", new Vector3(0, 0.3f, 0), new Vector3(0.38f, 0.36f, 0.4f), 0.05f);
                k.Cyl("silo", new Vector3(0, 0.55f, 0.05f), 0.11f, 0.11f, 0.15f, 10, Quaternion.Identity);
                k.Beam("dark_metal", new Vector3(0, 0.3f, -0.2f), new Vector3(0, 0.95f, -0.75f), 0.03f, 0.03f, Vector3.Up, 0);
                k.Box("black_plastic", new Vector3(0, 0.97f, -0.77f), new Vector3(0.5f, 0.04f, 0.04f));
                toolVis.Position = new Vector3(0, 0, 0.95f);
                break;
            case HandTool.ColdMix:
                k.Cyl("black_plastic", new Vector3(0, 0.2f, 0), 0.15f, 0.13f, 0.38f, 14, Quaternion.Identity);
                k.Cyl("hotmix", new Vector3(0, 0.38f, 0), 0.14f, 0.14f, 0.02f, 14, Quaternion.Identity);
                k.Box("paint_white", new Vector3(0, 0.22f, 0.15f), new Vector3(0.16f, 0.12f, 0.005f));
                toolVis.Position = new Vector3(-0.3f, 0.55f, 0.3f);
                break;
        }
        k.Build(toolVis, "Werkzeug");
        if (t == HandTool.Shovel)
        {
            var c = new MeshKit();
            c.Sphere("soil_chunk", Vector3.Zero, 1f, 8);
            shovelContent = c.Build(toolVis, "Inhalt");
            shovelContent.Position = new Vector3(0, 0.16f, 0.62f);
            shovelContent.Scale = new Vector3(0.11f, 0.05f, 0.13f);
            shovelContent.Visible = false;
        }
        if (t is HandTool.Saw or HandTool.Plate) { toolEngine.on = true; toolEngine.rpm = 2600; }
        Hud.Toast("Werkzeug: " + ToolName(t), ToastKind.Info);
    }

    bool Aim(out Vector3 p, out Vector3 n, float maxD = 3.6f)
    {
        var cam = GetViewport().GetCamera3D();
        Vector3 from, dir;
        if (firstPerson && cam != null) { from = cam.GlobalPosition; dir = -cam.GlobalBasis.Z; }
        else { from = GlobalPosition + Vector3.Up * 1.6f; dir = (Forward * 0.9f + Vector3.Down * 0.6f).Normalized(); }
        aimQ.From = from; aimQ.To = from + dir * maxD;
        var r = GetWorld3D().DirectSpaceState.IntersectRay(aimQ);
        if (r.Count > 0) { p = (Vector3)r["position"]; n = (Vector3)r["normal"]; return true; }
        var f = GlobalPosition + Forward * 1.2f;
        p = new Vector3(f.X, SoilTerrain.I != null ? SoilTerrain.I.Height(f.X, f.Z) : f.Y, f.Z); n = Vector3.Up;
        return false;
    }

    public Vector3 Forward => new(MathF.Sin(yaw), 0, MathF.Cos(yaw));
    public Vector3 HeadPos => GlobalPosition + Vector3.Up * 1.66f + Forward * 0.08f + Vector3.Up * MathF.Sin(walkPhase * 2) * 0.025f * Velocity.Length() / 1.6f + U.RandSphere() * shake * 0.01f;

    // ---------------- Bewegung ----------------
    public void Tick(float dt, GameInput inp, bool controllable)
    {
        var st = controllable ? inp.state : ControlInput.None;
        if (controllable)
        {
            float sens = 0.0028f * (inp.touchMode ? 0.7f : 1f);
            yaw -= inp.look.X * sens;
            pitch = Math.Clamp(pitch - inp.look.Y * sens, -1.35f, 1.35f);
            // Gamepad/Touch: rechter Stick schaut
            yaw -= st.rx * 2.4f * dt;
            pitch = Math.Clamp(pitch + st.ry * 1.6f * dt, -1.35f, 1.35f);
        }
        Rotation = new Vector3(0, yaw, 0);
        visual.Visible = !firstPerson;
        float maxSp = inp.sprint ? 4.6f : 1.7f;
        if (tool == HandTool.Saw || tool == HandTool.Plate) maxSp = running ? 0.55f : 1.1f;
        var fwd = Forward; var right = new Vector3(-fwd.Z, 0, fwd.X);
        var want = (fwd * st.ly + right * st.lx).LimitLength(1f) * maxSp;
        var v = Velocity;
        bool floor = IsOnFloor();
        float acc = floor ? 14f : 3f;
        v.X = U.Approach(v.X, want.X, acc * dt);
        v.Z = U.Approach(v.Z, want.Z, acc * dt);
        if (floor) { vy = -0.5f; if (controllable && inp.jumpPressed && tool != HandTool.Plate && tool != HandTool.Saw) vy = 4.2f; }
        else vy -= 9.81f * dt;
        v.Y = vy;
        Velocity = v;
        MoveAndSlide();
        if (IsOnFloor() && vy > 0 && Velocity.Y <= 0) vy = -0.5f;
        // nicht unter den Boden fallen (Loch gegraben, Ränder)
        var soil = SoilTerrain.I;
        if (soil != null)
        {
            var p = GlobalPosition;
            if (soil.Inside(p.X, p.Z)) { float g = soil.Height(p.X, p.Z); if (p.Y < g - 0.6f) GlobalPosition = new Vector3(p.X, g + 0.05f, p.Z); }
            else if (p.Y < -1f) GlobalPosition = new Vector3(p.X, 0.2f, p.Z);
        }
        // Gehbewegung
        float sp = new Vector2(Velocity.X, Velocity.Z).Length();
        walkPhase += sp * dt * 3.2f;
        float sw = MathF.Sin(walkPhase) * Math.Clamp(sp / 1.7f, 0, 1.2f) * 0.55f;
        legL.Rotation = new Vector3(sw, 0, 0); legR.Rotation = new Vector3(-sw, 0, 0);
        bool twoHand = tool is HandTool.Saw or HandTool.Plate or HandTool.Breaker;
        armL.Rotation = new Vector3(twoHand ? -0.9f : -sw * 0.8f, 0, 0); armR.Rotation = new Vector3(twoHand ? -0.9f : sw * 0.8f, 0, 0);
        if (tool == HandTool.Shovel || tool == HandTool.ColdMix) armR.Rotation = new Vector3(-0.7f, 0, 0);
        shake = MathF.Max(0, shake - dt * 4f);
        // Werkzeug in Ego-Sicht vor der Kamera halten
        if (toolVis != null)
        {
            if (firstPerson && (tool == HandTool.Shovel || tool == HandTool.ColdMix || tool == HandTool.Breaker))
            {
                toolHolder.Position = new Vector3(0, 1.66f - 0.62f + pitch * 0.25f, 0.05f);
                toolHolder.Rotation = new Vector3(-pitch * 0.5f, 0, 0);
            }
            else { toolHolder.Position = Vector3.Zero; toolHolder.Rotation = Vector3.Zero; }
            if (tool is HandTool.Saw or HandTool.Plate)
            {
                // steht auf dem Boden: Höhe dem Gelände anpassen
                var tp = GlobalPosition + fwd * 0.95f;
                float gy = soil != null && soil.Inside(tp.X, tp.Z) ? soil.Height(tp.X, tp.Z) : tp.Y;
                toolHolder.Position = new Vector3(0, gy - GlobalPosition.Y + (running ? MathF.Sin(useT * 90f) * 0.008f : 0), 0);
            }
        }
        if (controllable) UseTool(dt, inp); else running = false;
        toolEngine.rpm = running ? 6000 : 2700;
        toolEngine.load = running ? 0.7f : 0.1f;
        toolEngine.volume = Settings.Volume * 0.55f;
        FindInteraction();
    }

    float touchHold; bool touchPress;
    /// <summary>Touch-Knopf „Benutzen": wirkt wie ein kurzer Klick bzw. 0,35 s Halten.</summary>
    public void TouchUse() { touchPress = true; touchHold = 0.35f; }

    void UseTool(float dt, GameInput inp)
    {
        var soil = SoilTerrain.I;
        if (soil == null) return;
        bool press = inp.usePressed || touchPress, held = inp.useHeld || touchHold > 0;
        touchPress = false; touchHold -= dt;
        if (inp.dropPressed && tool != HandTool.None) { Hud.Toast(ToolName(tool) + " abgelegt.", ToastKind.Info); SetTool(HandTool.None); return; }
        useT += dt;
        running = false;
        var fwd = Forward;
        switch (tool)
        {
            case HandTool.Shovel:
                if (press)
                {
                    if (shovelLoad < 0.001f)
                    {
                        Aim(out var p, out _);
                        if (GlobalPosition.DistanceTo(p) > 3.2f) break;
                        var side = new Vector3(-fwd.Z, 0, fwd.X) * 0.12f;
                        var r = soil.CutSegment(p - side, p + side, p.Y - 0.14f, 0.14f, 0.009f);
                        if (r.hard > 0.3f && r.vol < 0.001f) { SoundFX.I?.Play("clank", p, 0.5f); Hud.Toast("Intakte Asphaltdecke – erst mit Abbruchhammer oder Fugenschneider aufbrechen.", ToastKind.Warn); break; }
                        if (r.vol > 0) { shovelLoad = r.vol; shovelMat = r.mat; SoundFX.I?.Play("soil", p, 0.5f); SoilFX.I?.Dust(p, 1, SoilFX.DustColor(r.mat), 0.4f); }
                    }
                    else
                    {
                        // Wurf in Blickrichtung (landet z. B. in der Mulde oder im Fertiger-Kübel)
                        var cam = GetViewport().GetCamera3D();
                        var dir = firstPerson && cam != null ? -cam.GlobalBasis.Z : fwd;
                        var from = GlobalPosition + Vector3.Up * 1.1f + fwd * 0.7f;
                        int n = 3;
                        for (int i = 0; i < n; i++) SoilFX.I?.SpawnFalling(from + U.RandSphere() * 0.05f, dir * 3.6f + Vector3.Up * 1.8f + U.RandSphere() * 0.4f, shovelLoad / n, shovelMat);
                        shovelLoad = 0;
                        SoundFX.I?.Play("soil", from, 0.4f);
                    }
                }
                if (shovelContent != null)
                {
                    shovelContent.Visible = shovelLoad > 0.001f;
                    shovelContent.MaterialOverride = Mats.Get(SoilFX.MatKey(shovelMat));
                }
                break;
            case HandTool.ColdMix:
                if (press)
                {
                    Aim(out var p, out _);
                    if (GlobalPosition.DistanceTo(p) > 3.2f) break;
                    // 25-kg-Sack Kaltasphalt (verarbeitbar wie Mischgut, muss verdichtet werden)
                    // Großteil direkt an der Zielstelle, ein paar Brocken fallen sichtbar aus dem Sack
                    soil.Deposit(p.X, p.Z, 0.0105f, SoilMat.HotMix, 0.28f);
                    for (int i = 0; i < 3; i++) SoilFX.I?.SpawnFalling(p + Vector3.Up * 0.6f + U.RandSphere() * 0.08f, Vector3.Down * 0.5f + U.RandSphere() * 0.3f, 0.002f / 3f, SoilMat.HotMix, 0.06f);
                    SoundFX.I?.Play("pour", p, 0.4f);
                }
                break;
            case HandTool.Breaker:
                if (held)
                {
                    running = true;
                    var p = GlobalPosition + fwd * 0.55f;
                    p.Y = soil.Height(p.X, p.Z);
                    if (useT > 0.075f)
                    {
                        useT = 0;
                        shake = 1f;
                        float broken = soil.BreakPavement(p, 0.22f, 0.045f);
                        if (soil.PaveAt(p.X, p.Z) <= 0.005f && broken <= 0)
                        {
                            // ohne Decke: Boden lockern
                            var r = soil.CutSegment(p - fwd * 0.05f, p + fwd * 0.05f, p.Y - 0.05f, 0.12f, 0.0015f);
                            if (r.vol > 0) soil.Deposit(p.X + fwd.X * 0.2f, p.Z + fwd.Z * 0.2f, r.vol, r.mat, 0.2f);
                        }
                        SoundFX.I?.Play("clank", p, 0.28f, 0.06f);
                        if (U.Rand() < 0.5f) SoilFX.I?.Dust(p + Vector3.Up * 0.1f, 1, new Color(0.6f, 0.6f, 0.58f), 0.45f);
                        if (broken > 0) SoundFX.I?.Play("thud", p, 0.5f, 0.2f);
                    }
                }
                break;
            case HandTool.Saw:
                if (held)
                {
                    running = true;
                    shake = 0.4f;
                    var p = GlobalPosition + fwd * 0.75f + new Vector3(-fwd.Z, 0, fwd.X) * 0.27f;
                    if (soil.SawCut(p, 1f)) { }
                    dustT -= dt;
                    if (dustT <= 0) { dustT = 0.06f; SoilFX.I?.Dust(new Vector3(p.X, soil.Height(p.X, p.Z) + 0.15f, p.Z), 1, new Color(0.72f, 0.72f, 0.7f), 0.5f); }
                }
                break;
            case HandTool.Plate:
                if (held)
                {
                    running = true;
                    shake = 0.6f;
                    var p = GlobalPosition + fwd * 0.95f;
                    soil.Compact(p, 0.36f, 1.2f, dt, 1f);
                    dustT -= dt;
                    if (dustT <= 0) { dustT = 0.2f; SoilFX.I?.Dust(new Vector3(p.X, soil.Height(p.X, p.Z) + 0.1f, p.Z), 1, new Color(0.55f, 0.5f, 0.45f), 0.35f); }
                }
                break;
        }
    }

    void FindInteraction()
    {
        hint = "";
        nearVehicle = null; nearVan = null;
        var w = World.I;
        if (w == null) return;
        float best = 3.2f;
        var p = GlobalPosition;
        foreach (var v in w.vehicles)
        {
            if (!IsInstanceValid(v)) continue;
            var e = v.EntryPoint();
            float d = new Vector2(e.X - p.X, e.Z - p.Z).Length();
            if (MathF.Abs(e.Y - p.Y) > 6f) continue;
            if (d < best) { best = d; nearVehicle = v; }
        }
        foreach (var v in w.vehicles)
            if (v is Sprinter s && IsInstanceValid(s) && s.ShelfPoint().DistanceTo(p) < 2.0f) { nearVan = s; break; }
        if (nearVan != null) hint = "E: Werkzeug aus dem Sprinter (" + ToolName(NextTool()) + ")";
        else if (nearVehicle != null) hint = "E / F: Einsteigen – " + nearVehicle.displayName;
    }

    /// <summary>Beim Einsteigen ausblenden und aus der Physik nehmen, beim Aussteigen wieder aktivieren.</summary>
    public void SetDriving(bool d)
    {
        Visible = !d;
        CollisionLayer = d ? 0 : Layers.Player;
        CollisionMask = d ? 0 : Layers.Terrain | Layers.Vehicle | Layers.Building | Layers.Element;
        running = false;
        if (toolEngine != null) toolEngine.on = !d && (tool is HandTool.Saw or HandTool.Plate);
        hint = ""; nearVehicle = null; nearVan = null;
        vy = 0;
    }

    public HandTool NextTool() => tool == HandTool.ColdMix ? HandTool.None : (HandTool)((int)tool + 1);

    public void Interact()
    {
        if (nearVan != null) { SetTool(NextTool()); SoundFX.I?.Play("clank", GlobalPosition, 0.3f); }
    }

    public override void _ExitTree() { if (I == this) I = null; }
}
