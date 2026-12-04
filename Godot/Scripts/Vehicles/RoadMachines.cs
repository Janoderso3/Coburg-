using Godot;
using System;
using System.Collections.Generic;

namespace BauSandbox;

/// <summary>
/// Kaltfräse (Großfräse, 2 m Fräsbreite) auf vier Kettenlaufwerken.
/// Fräswalze mit Tiefenregelung über Tastski, Fräsgut über das schwenkbare Verladeband in den Lkw.
/// </summary>
public partial class ColdMill : VehicleBase
{
    TrackDrive tracks;
    HydJoint depthJ, slewJ;
    public bool drumOn;
    public float buffer;              // Fräsgut auf dem Band (m³)
    public float milledArea, milledVol;
    Node3D conveyor, drumVis, belt;
    StandardMaterial3D trackMatL, trackMatR, beltMat;
    float spillAcc, drumSpin, cutLoad, beltT;
    const float DrumW = 2.0f, DrumZ = -0.4f, DrumR = 0.55f;
    readonly Queue<(float t, float v)> beltQ = new();
    float time;

    public static ColdMill Create(Node parent, Vector3 pos, float yaw)
    {
        var m = new ColdMill { Name = "Kaltfraese" };
        m.Build();
        parent.AddChild(m);
        m.GlobalTransform = new Transform3D(new Basis(Vector3.Up, yaw), pos);
        m.spawn = m.GlobalTransform;
        m.tracks.Init(m, 2.3f, 5.6f, 0f, 1.5f, 6);
        m.tracks.mu = 0.85f;
        return m;
    }

    void Build()
    {
        displayName = "Kaltfräse 2 m"; shortName = "Fräse"; camDistance = 15f; camHeight = 2.4f;
        SetupBody(28000f, new Vector3(0, 1.1f, 0), BoxInertia(28000f, 2.6f, 3f, 7f) * 1.3f);
        SetupEngine(6, 750, 1900, 70f, 280f, 1.1f);
        depthJ = new HydJoint(-0.05f, -0.15f, 0.32f, 0.05f, 0.3f);
        slewJ = new HydJoint(0, -0.65f, 0.65f, 0.3f, 1.2f);
        var k = new MeshKit();
        // Fahrwerk: vier Kettenlaufwerke an Hubsäulen
        foreach (float sx in new[] { 1.15f, -1.15f })
            foreach (float sz in new[] { 2.2f, -2.4f })
            {
                k.Box("dark_metal", new Vector3(sx, 0.45f, sz), new Vector3(0.35f, 0.4f, 1.6f), 0.04f);
                k.Cyl("chrome", new Vector3(sx, 1.05f, sz), 0.12f, 0.12f, 0.9f, 12, Quaternion.Identity);
                k.Cyl("paint_white", new Vector3(sx, 1.55f, sz), 0.2f, 0.2f, 0.4f, 12, Quaternion.Identity);
            }
        k.Build(this, "Hubsaeulen");
        trackMatL = Mats.Copy("track"); trackMatR = Mats.Copy("track");
        foreach (float sx in new[] { 1.15f, -1.15f })
            foreach (float sz in new[] { 2.2f, -2.4f })
            {
                var tk = new MeshKit();
                tk.TrackBelt("track", sx, 0.33f, 1.9f, 0.32f, 0.36f, 8);
                var mi = tk.Build(this, "Kette");
                mi.Position = new Vector3(0, 0, sz);
                mi.MaterialOverride = sx > 0 ? trackMatL : trackMatR;
            }
        // Maschinenrahmen, Fräsaggregat, Fahrstand
        k.Box("paint_white", new Vector3(0, 1.95f, 0), new Vector3(2.55f, 0.9f, 6.6f), 0.08f);
        k.Box("dark_metal", new Vector3(0, 1.35f, DrumZ), new Vector3(2.3f, 0.9f, 1.6f), 0.06f);   // Walzengehäuse
        k.Box("paint_yellow", new Vector3(1.17f, 1.25f, DrumZ), new Vector3(0.06f, 0.8f, 1.7f), 0.02f); // Seitenschild
        k.Box("paint_yellow", new Vector3(-1.17f, 1.25f, DrumZ), new Vector3(0.06f, 0.8f, 1.7f), 0.02f);
        k.Box("paint_white", new Vector3(0, 2.75f, -2.2f), new Vector3(2.4f, 0.8f, 2.0f), 0.08f);       // Motorhaube
        for (int i = 0; i < 7; i++) k.Box("dark_metal", new Vector3(0, 3.16f, -2.9f + i * 0.22f), new Vector3(2.0f, 0.03f, 0.08f));
        k.Box("dark_metal", new Vector3(0, 2.45f, 1.0f), new Vector3(2.4f, 0.1f, 2.0f), 0.02f);        // Fahrstand-Boden
        k.Box("black_plastic", new Vector3(0.6f, 3.0f, 1.5f), new Vector3(0.5f, 0.9f, 0.5f), 0.05f);   // Bedienpult
        k.Box("seat", new Vector3(0.6f, 2.8f, 0.9f), new Vector3(0.5f, 0.4f, 0.5f), 0.05f);
        k.Box("seat", new Vector3(0.6f, 3.1f, 0.65f), new Vector3(0.5f, 0.6f, 0.1f), 0.04f);
        foreach (var (x, z) in new[] { (1.1f, 1.9f), (-1.1f, 1.9f), (1.1f, 0.1f), (-1.1f, 0.1f) })
            k.Box("dark_metal", new Vector3(x, 3.5f, z), new Vector3(0.06f, 2.0f, 0.06f));
        k.Box("paint_white", new Vector3(0, 4.52f, 1.0f), new Vector3(2.5f, 0.08f, 2.2f), 0.03f);       // Dach
        for (int i = 0; i < 2; i++) k.Box("steel", new Vector3(i == 0 ? 1.25f : -1.25f, 2.85f, 1.0f), new Vector3(0.04f, 0.04f, 2.0f));
        k.Box("dark_metal", new Vector3(0, 1.9f, 3.35f), new Vector3(1.0f, 0.6f, 0.3f), 0.03f);         // Aufnahme Band
        k.Build(this, "Rahmen");
        var g = new MeshKit();
        g.Box("glass", new Vector3(0, 3.2f, 1.95f), new Vector3(2.2f, 1.3f, 0.03f));
        g.Build(this, "Windschild", false);
        Excavator.Beacon(this, new Vector3(1.0f, 4.6f, 0.2f), this);
        // Fräswalze (sichtbar zwischen den Seitenschilden)
        drumVis = new Node3D { Name = "Walze", Position = new Vector3(0, DrumR + 0.05f, DrumZ) }; AddChild(drumVis);
        var d = new MeshKit();
        d.CylX("dark_metal", Vector3.Zero, DrumR, DrumW, 20);
        for (int i = 0; i < 24; i++)
        {
            float a = i / 24f * MathF.PI * 2f, x = -DrumW / 2 + (i * 0.37f % DrumW);
            d.Box("steel", new Vector3(x, MathF.Sin(a) * DrumR, MathF.Cos(a) * DrumR), new Vector3(0.05f, 0.08f, 0.05f), Quaternion.FromEuler(new Vector3(-a, 0, 0)));
        }
        d.Build(drumVis, "Walze");
        // Verladeband (schwenkbar, ansteigend)
        conveyor = new Node3D { Name = "Verladeband", Position = new Vector3(0, 1.9f, 3.4f) }; AddChild(conveyor);
        var c = new MeshKit();
        var dir = new Vector3(0, MathF.Sin(0.4f), MathF.Cos(0.4f));
        float L = 7.6f;
        c.Beam("paint_white", Vector3.Zero, dir * L, 0.9f, 0.35f, Vector3.Up, 0.03f);
        c.Beam("dark_metal", new Vector3(0.48f, 0.2f, 0), dir * L + new Vector3(0.48f, 0.2f, 0), 0.04f, 0.3f, Vector3.Up, 0);
        c.Beam("dark_metal", new Vector3(-0.48f, 0.2f, 0), dir * L + new Vector3(-0.48f, 0.2f, 0), 0.04f, 0.3f, Vector3.Up, 0);
        c.Box("dark_metal", dir * L + new Vector3(0, -0.1f, 0.2f), new Vector3(0.9f, 0.5f, 0.4f), 0.03f);
        c.Build(conveyor, "Band");
        belt = new Node3D { Name = "Gurt" }; conveyor.AddChild(belt);
        var bk = new MeshKit();
        bk.Beam("track", new Vector3(0, 0.2f, 0), dir * L + new Vector3(0, 0.2f, 0), 0.75f, 0.03f, Vector3.Up, 0);
        beltMat = Mats.Copy("rubber");
        bk.Build(belt, "Gurt").MaterialOverride = beltMat;
        cabEye = Marker(this, "Fahrerauge", new Vector3(0.6f, 3.75f, 0.95f));
        exhaust = Marker(this, "Auspuff", new Vector3(-0.8f, 3.5f, -2.6f));
        AddBox(new Vector3(0, 1.9f, 0), new Vector3(2.6f, 1.2f, 6.6f));
        AddBox(new Vector3(0, 2.75f, -2.2f), new Vector3(2.4f, 0.8f, 2.0f));
        AddBox(new Vector3(1.15f, 0.55f, 2.2f), new Vector3(0.4f, 0.6f, 1.6f));
        AddBox(new Vector3(-1.15f, 0.55f, 2.2f), new Vector3(0.4f, 0.6f, 1.6f));
        AddBox(new Vector3(1.15f, 0.55f, -2.4f), new Vector3(0.4f, 0.6f, 1.6f));
        AddBox(new Vector3(-1.15f, 0.55f, -2.4f), new Vector3(0.4f, 0.6f, 1.6f));
        tracks = new TrackDrive();
    }

    public Vector3 DischargePoint()
    {
        var dir = new Vector3(0, MathF.Sin(0.4f), MathF.Cos(0.4f));
        return conveyor.GlobalTransform * (dir * 7.9f + new Vector3(0, 0.1f, 0));
    }

    public override ControlsInfo Controls()
    {
        var c = new ControlsInfo { lUp = "Vor", lDown = "Zurück", lLeft = "Links", lRight = "Rechts", rUp = "Walze heben", rDown = "Walze senken (Frästiefe)", rLeft = "Band links", rRight = "Band rechts" };
        c.buttons.Add(("drum", drumOn ? "Walze aus" : "Walze an", "Fräswalze"));
        return c;
    }

    public override bool OnButton(string id)
    {
        if (id != "drum") return false;
        drumOn = !drumOn;
        Hud.Toast(drumOn ? "Fräswalze läuft – Walze absenken (K) und langsam vorwärts fahren. Lkw unter das Band stellen." : "Fräswalze aus.", ToastKind.Info);
        return true;
    }

    public override void _PhysicsProcess(double delta)
    {
        float dt = (float)delta;
        time += dt;
        var inp = isActive ? input : ControlInput.None;
        depthJ.Step(-inp.ry, 1f, dt);
        slewJ.Step(-inp.rx, 1f, dt);
        conveyor.Rotation = new Vector3(0, slewJ.pos, 0);
        var soil = SoilTerrain.I;
        cutLoad = 0;
        if (drumOn) drumSpin += dt * 11f;
        drumVis.Rotation = new Vector3(drumSpin, 0, 0);
        // Walze: Lage zum Rahmen, Tiefe über Tastski vor der Walze geregelt
        var gt = GlobalTransform;
        var a = gt * new Vector3(DrumW / 2, 0, DrumZ); var b = gt * new Vector3(-DrumW / 2, 0, DrumZ);
        drumVis.Position = new Vector3(0, DrumR + 0.05f - MathF.Max(0, depthJ.pos) * 0.9f, DrumZ);
        if (soil != null && drumOn && depthJ.pos > 0.003f)
        {
            var sa = gt * new Vector3(DrumW / 2 - 0.1f, 0, DrumZ + 1.3f); var sb = gt * new Vector3(-DrumW / 2 + 0.1f, 0, DrumZ + 1.3f);
            float refY = MathF.Min(soil.Height(sa.X, sa.Z), soil.Height(sb.X, sb.Z));
            // Seite, an der schon gefräst wurde: Bezug bleibt die Oberkante daneben
            float y = refY - depthJ.pos;
            float speed = MathF.Abs(tracks.Speed);
            float maxV = (0.06f + speed * DrumW * 0.33f * 1.4f) * dt;
            var r = soil.CutSegment(a, b, y, 0.3f, maxV, true);
            if (r.vol > 0)
            {
                buffer += r.vol;
                beltQ.Enqueue((time + 1.6f, r.vol));
                cutLoad = Math.Clamp(r.vol / dt / 0.4f, 0f, 1f);
                milledVol += r.vol;
                if (U.Rand() < 0.35f) SoilFX.I?.Dust((a + b) * 0.5f + Vector3.Up * 0.3f, 1, new Color(0.55f, 0.55f, 0.55f), 1.1f);
            }
        }
        // Band: Fräsgut kommt nach 1,6 s am Abwurf an
        while (beltQ.Count > 0 && beltQ.Peek().t <= time)
        {
            var (_, v) = beltQ.Dequeue();
            spillAcc += v; buffer -= v;
        }
        const float chunk = 0.04f;
        var dp = DischargePoint();
        var fwd = conveyor.GlobalBasis.Z;
        while (spillAcc > chunk)
        {
            spillAcc -= chunk;
            SoilFX.I?.SpawnFalling(dp + U.RandSphere() * 0.15f, fwd * 2.4f + Vector3.Up * 0.4f + U.RandSphere() * 0.25f + LinearVelocity, chunk, SoilMat.Millings, 0.07f);
        }
        if (drumOn) { beltT += dt; beltMat.Uv1Offset = new Vector3(0, -beltT * 2.5f, 0); }
        float power = 1f - cutLoad * 0.55f;
        tracks.Step(inp.ly, inp.lx * 0.7f, dt, power);
        hydFlow = U.Clamp01(MathF.Abs(depthJ.vel) * 8f + MathF.Abs(slewJ.vel) * 2f);
        UpdateEngine(0.15f + (drumOn ? 0.55f : 0f) + MathF.Abs(tracks.Speed) * 0.3f, cutLoad * 0.9f + (drumOn ? 0.25f : 0f), dt);
        if (engine != null) engine.trackSpeed = MathF.Abs(tracks.Speed);
        ComputeStability(3f, 1.2f);
    }

    public override void _Process(double delta)
    {
        base._Process(delta);
        trackMatL.Uv1Offset = new Vector3(tracks.distL / 0.22f, 0, 0);
        trackMatR.Uv1Offset = new Vector3(tracks.distR / 0.22f, 0, 0);
    }

    public override List<(string, string, string)> HudLines() => new()
    {
        ("Frästiefe", depthJ.pos > 0 ? $"{(int)(depthJ.pos * 100)} cm" : "angehoben", drumOn ? "Walze läuft" : "Walze aus"),
        ("Vorschub", U.Fmt(MathF.Abs(tracks.Speed) * 60f, 1) + " m/min", cutLoad > 0.7f ? "volle Last" : ""),
        ("Fräsgut", U.Fmt(milledVol, 1) + " m³", "Band " + (int)Mathf.RadToDeg(slewJ.pos) + "°"),
    };
}

/// <summary>
/// Asphaltfertiger (Raupe): Mischgut-Kübel vorn (Lkw kippt hinein), Kratzerbänder und Verteilerschnecke,
/// ausziehbare Einbaubohle hinten (2,5–4,75 m), Schichtdicke 3–12 cm. Das Mischgut muss danach gewalzt werden.
/// </summary>
public partial class Paver : VehicleBase, ISoilCatcher, ISoilReceiver
{
    TrackDrive tracks;
    HydJoint widthJ, thickJ;
    public bool laying;
    public float hopper, hopperCap = 6.5f, laidArea;
    Node3D screedL, screedR, auger;
    MeshInstance3D hopperHeap;
    StandardMaterial3D trackMatL, trackMatR;
    float augerSpin, warnT;
    const float ScreedZ = -3.1f;

    public static Paver Create(Node parent, Vector3 pos, float yaw)
    {
        var p = new Paver { Name = "Fertiger" };
        p.Build();
        parent.AddChild(p);
        p.GlobalTransform = new Transform3D(new Basis(Vector3.Up, yaw), pos);
        p.spawn = p.GlobalTransform;
        p.tracks.Init(p, 2.0f, 3.2f, 0f, 1.2f, 6);
        SoilFX.Catchers.Add(p);
        return p;
    }

    void Build()
    {
        displayName = "Asphaltfertiger"; shortName = "Fertiger"; camDistance = 13f; camHeight = 2.2f;
        SetupBody(19000f, new Vector3(0, 1.0f, -0.4f), BoxInertia(19000f, 2.5f, 2.5f, 6f) * 1.3f);
        SetupEngine(6, 800, 2000, 85f, 300f, 0.9f);
        widthJ = new HydJoint(3.0f, 2.5f, 4.75f, 0.35f, 1.5f);
        thickJ = new HydJoint(0.08f, 0.03f, 0.12f, 0.02f, 0.2f);
        var k = new MeshKit();
        // Raupenfahrwerk
        foreach (float sx in new[] { 1.0f, -1.0f })
        {
            k.Box("dark_metal", new Vector3(sx, 0.4f, -0.3f), new Vector3(0.36f, 0.42f, 3.0f), 0.04f);
            k.CylX("dark_metal", new Vector3(sx, 0.36f, 1.25f), 0.33f, 0.4f, 14);
            k.CylX("dark_metal", new Vector3(sx, 0.36f, -1.85f), 0.33f, 0.4f, 14);
        }
        k.Build(this, "Fahrwerk");
        trackMatL = Mats.Copy("track"); trackMatR = Mats.Copy("track");
        foreach (float sx in new[] { 1.0f, -1.0f })
        {
            var tk = new MeshKit();
            tk.TrackBelt("track", sx, 0.36f, 3.5f, 0.36f, 0.42f, 10);
            var mi = tk.Build(this, "Kette");
            mi.Position = new Vector3(0, 0, -0.3f);
            mi.MaterialOverride = sx > 0 ? trackMatL : trackMatR;
        }
        // Traktor, Motorhaube, Fahrstand mit Dach
        k.Box("paint_yellow", new Vector3(0, 1.25f, -0.5f), new Vector3(2.5f, 1.1f, 3.4f), 0.08f);
        k.Box("paint_yellow", new Vector3(0, 2.15f, -0.1f), new Vector3(2.3f, 0.7f, 1.4f), 0.08f);
        for (int i = 0; i < 6; i++) k.Box("dark_metal", new Vector3(0, 2.51f, -0.6f + i * 0.2f), new Vector3(1.9f, 0.03f, 0.08f));
        k.Box("dark_metal", new Vector3(0, 1.85f, -2.0f), new Vector3(2.6f, 0.08f, 1.4f), 0.02f);      // Fahrstand
        foreach (float sx in new[] { 0.85f, -0.85f })
        {
            k.Box("black_plastic", new Vector3(sx, 2.3f, -1.75f), new Vector3(0.5f, 0.8f, 0.4f), 0.05f);  // Pulte
            k.Box("seat", new Vector3(sx, 2.15f, -2.25f), new Vector3(0.45f, 0.4f, 0.45f), 0.05f);
        }
        foreach (var (x, z) in new[] { (1.2f, -1.4f), (-1.2f, -1.4f), (1.2f, -2.6f), (-1.2f, -2.6f) }) k.Box("dark_metal", new Vector3(x, 3.0f, z), new Vector3(0.06f, 2.3f, 0.06f));
        k.Box("paint_yellow", new Vector3(0, 4.15f, -2.0f), new Vector3(2.7f, 0.08f, 1.6f), 0.03f);
        k.Cyl("dark_metal", new Vector3(-0.9f, 3.0f, 0.2f), 0.08f, 0.08f, 1.2f, 10, Quaternion.Identity);
        // Kübel vorn (Seitenwände schräg)
        var hop = new Vector2[] { new(1.4f, 0.55f), new(3.4f, 0.55f), new(3.4f, 1.6f), new(1.4f, 1.6f) };
        k.Box("dark_metal", new Vector3(0, 0.6f, 2.4f), new Vector3(1.2f, 0.12f, 2.0f), 0.02f);
        foreach (float sx in new[] { 1f, -1f })
        {
            k.Poly("paint_yellow", new[] { new Vector3(sx * 0.6f, 0.6f, 1.4f), new Vector3(sx * 0.6f, 0.6f, 3.4f), new Vector3(sx * 1.5f, 1.6f, 3.4f), new Vector3(sx * 1.5f, 1.6f, 1.4f) }, new Vector3(0, 2.5f, 2.4f));
            k.Poly("paint_yellow", new[] { new Vector3(sx * 0.6f, 0.6f, 1.4f), new Vector3(sx * 1.5f, 1.6f, 1.4f), new Vector3(sx * 1.5f, 1.6f, 3.4f), new Vector3(sx * 0.6f, 0.6f, 3.4f) }, new Vector3(sx * 3, 0, 2.4f));
        }
        k.Box("paint_yellow", new Vector3(0, 1.0f, 3.45f), new Vector3(3.0f, 0.9f, 0.08f), 0.02f);
        k.CylX("dark_metal", new Vector3(0, 0.5f, 3.55f), 0.12f, 2.4f, 10);   // Schubrollen
        k.Build(this, "Fertiger");
        var hk = new MeshKit();
        hk.Box("hotmix", Vector3.Zero, new Vector3(2.6f, 1f, 1.9f), 0.2f);
        hopperHeap = hk.Build(this, "Kuebelinhalt");
        hopperHeap.Position = new Vector3(0, 0.7f, 2.4f);
        hopperHeap.Visible = false;
        // Verteilerschnecke und Bohle
        auger = new Node3D { Name = "Schnecke", Position = new Vector3(0, 0.25f, -2.6f) }; AddChild(auger);
        var ak = new MeshKit();
        ak.CylX("steel", Vector3.Zero, 0.06f, 2.5f, 8);
        for (int i = 0; i < 20; i++) ak.Box("steel", new Vector3(-1.2f + i * 0.125f, 0, 0), new Vector3(0.02f, 0.34f, 0.08f), Quaternion.FromEuler(new Vector3(i * 0.6f, 0, 0)));
        ak.Build(auger, "Schnecke");
        var sk = new MeshKit();
        sk.Box("paint_yellow", new Vector3(0, 0.55f, ScreedZ), new Vector3(2.5f, 0.9f, 0.7f), 0.04f);
        sk.Box("dark_metal", new Vector3(0, 0.08f, ScreedZ), new Vector3(2.5f, 0.12f, 0.7f), 0.01f);
        sk.Box("dark_metal", new Vector3(0, 1.1f, ScreedZ - 0.2f), new Vector3(2.4f, 0.1f, 0.4f), 0.02f);   // Laufsteg
        sk.Build(this, "Bohle");
        screedL = Extension(+1); screedR = Extension(-1);
        Excavator.Beacon(this, new Vector3(1.2f, 4.25f, -2.0f), this);
        Excavator.Beacon(this, new Vector3(-1.2f, 4.25f, -2.0f), this);
        cabEye = Marker(this, "Fahrerauge", new Vector3(0.85f, 3.1f, -2.2f));
        exhaust = Marker(this, "Auspuff", new Vector3(-0.9f, 3.65f, 0.2f));
        AddBox(new Vector3(0, 1.25f, -0.5f), new Vector3(2.5f, 1.4f, 3.4f));
        AddBox(new Vector3(0, 0.55f, ScreedZ), new Vector3(2.5f, 0.9f, 0.7f));
        AddBox(new Vector3(0.95f, 1.0f, 2.4f), new Vector3(0.12f, 1.0f, 2.0f), new Basis(Vector3.Forward, -0.8f));
        AddBox(new Vector3(-0.95f, 1.0f, 2.4f), new Vector3(0.12f, 1.0f, 2.0f), new Basis(Vector3.Forward, 0.8f));
        tracks = new TrackDrive();
    }

    Node3D Extension(float side)
    {
        var n = new Node3D { Name = side > 0 ? "AusschubL" : "AusschubR" }; AddChild(n);
        var k = new MeshKit();
        k.Box("paint_yellow", new Vector3(side * 0.62f, 0.5f, ScreedZ - 0.55f), new Vector3(1.25f, 0.8f, 0.55f), 0.03f);
        k.Box("dark_metal", new Vector3(side * 0.62f, 0.08f, ScreedZ - 0.55f), new Vector3(1.25f, 0.12f, 0.55f), 0.01f);
        k.Box("paint_red", new Vector3(side * 1.25f, 0.6f, ScreedZ - 0.55f), new Vector3(0.04f, 0.6f, 0.56f));
        k.Build(n, "Ausschub");
        return n;
    }

    public bool TryCatch(Vector3 p, Vector3 v, float vol, SoilMat mat)
    {
        var lp = GlobalTransform.AffineInverse() * p;
        if (lp.Z < 1.3f || lp.Z > 3.6f || MathF.Abs(lp.X) > 1.55f || lp.Y < 0.3f || lp.Y > 2.6f) return false;
        if (hopper >= hopperCap) return false;
        if (mat != SoilMat.HotMix)
        {
            warnT -= 0.02f;
            if (warnT <= 0) { warnT = 3f; Hud.Toast("Fertiger: Nur heißes Asphalt-Mischgut einfüllen!", ToastKind.Warn); }
            return false;
        }
        hopper += vol;
        return true;
    }

    public void Receive(float vol, SoilMat mat) { if (mat == SoilMat.HotMix) hopper = MathF.Min(hopperCap * 1.1f, hopper + vol); }

    public override ControlsInfo Controls()
    {
        var c = new ControlsInfo { lUp = "Vor", lDown = "Zurück", lLeft = "Links", lRight = "Rechts", rUp = "Schicht dicker", rDown = "Schicht dünner", rLeft = "Bohle schmaler", rRight = "Bohle breiter" };
        c.buttons.Add(("lay", laying ? "Einbau stopp" : "Einbau start", "Bohle/Schnecke"));
        return c;
    }

    public override bool OnButton(string id)
    {
        if (id != "lay") return false;
        laying = !laying;
        if (laying && hopper < 0.05f) Hud.Toast("Kübel leer – Lkw mit Mischgut von der Mischanlage holen und in den Kübel kippen.", ToastKind.Warn);
        else Hud.Toast(laying ? "Einbau läuft: langsam vorwärts fahren, danach walzen (Vibration)." : "Einbau gestoppt.", ToastKind.Info);
        return true;
    }

    public override void _PhysicsProcess(double delta)
    {
        float dt = (float)delta;
        var inp = isActive ? input : ControlInput.None;
        widthJ.Step(-inp.rx, 1f, dt);
        thickJ.Step(inp.ry, 1f, dt);
        float ext = (widthJ.pos - 2.5f) / 2f;
        screedL.Position = new Vector3(ext * 1.0f, 0, 0);
        screedR.Position = new Vector3(-ext * 1.0f, 0, 0);
        var soil = SoilTerrain.I;
        float speed = tracks.Speed;
        bool working = laying && hopper > 0.01f && speed > 0.02f;
        if (working && soil != null)
        {
            var gt = GlobalTransform;
            float w = widthJ.pos;
            var a = gt * new Vector3(w / 2 - 0.05f, 0, ScreedZ - 0.4f); var b = gt * new Vector3(-w / 2 + 0.05f, 0, ScreedZ - 0.4f);
            // Bohle schwimmt auf: Bezugshöhe = Unterlage am Bohlenrand
            float used = soil.LayHotMix(a, b, thickJ.pos, MathF.Min(hopper, (0.15f + speed * w * thickJ.pos * 1.4f) * dt * 2f));
            hopper -= used;
            laidArea += used / (thickJ.pos * 1.2f);
            if (U.Rand() < 0.2f) SoilFX.I?.Smoke(gt * new Vector3(U.Rand(-w / 2, w / 2), 0.5f, ScreedZ - 0.6f), Vector3.Up * 0.3f, 0.2f, 0f);
            augerSpin += dt * 6f;
        }
        auger.Rotation = new Vector3(augerSpin, 0, 0);
        tracks.Step(inp.ly, inp.lx * 0.6f, dt, laying ? 0.5f : 1f);
        float loadKg = hopper * 2000f;
        Mass = 19000f + loadKg;
        hydFlow = U.Clamp01(MathF.Abs(widthJ.vel) * 2f + (working ? 0.4f : 0f));
        UpdateEngine(0.2f + (laying ? 0.3f : 0f) + MathF.Abs(speed) * 0.4f, working ? 0.5f : 0.1f, dt);
        if (engine != null) engine.trackSpeed = MathF.Abs(speed);
        ComputeStability(2.5f, 1.2f);
    }

    public override void _Process(double delta)
    {
        base._Process(delta);
        trackMatL.Uv1Offset = new Vector3(tracks.distL / 0.22f, 0, 0);
        trackMatR.Uv1Offset = new Vector3(tracks.distR / 0.22f, 0, 0);
        float f = hopper / hopperCap;
        hopperHeap.Visible = f > 0.01f;
        if (hopperHeap.Visible) { hopperHeap.Scale = new Vector3(0.6f + f * 0.4f, MathF.Max(0.05f, f * 0.9f), 1f); hopperHeap.Position = new Vector3(0, 0.62f + f * 0.45f, 2.4f); }
    }

    public override List<(string, string, string)> HudLines() => new()
    {
        ("Kübel", $"{U.Fmt(hopper * 2f, 1)} t", hopper < 0.3f ? "Mischgut nachladen!" : "Heißasphalt"),
        ("Bohle", $"{U.Fmt(widthJ.pos, 2)} m · {(int)MathF.Round(thickJ.pos * 100)} cm", laying ? "Einbau läuft" : "Einbau aus"),
        ("Eingebaut", U.Fmt(laidArea, 0) + " m²", U.Fmt(MathF.Abs(tracks.Speed) * 60f, 1) + " m/min"),
    };

    public override void _ExitTree() => SoilFX.Catchers.Remove(this);
}

/// <summary>Tandemwalze (Knicklenkung, zwei Glattmantelbandagen, zuschaltbare Vibration).</summary>
public partial class Roller : VehicleBase
{
    WheelSim ws;
    public bool vib;
    Node3D frontFrame, drumF, drumR;
    float compactT, vibPhase;
    const float DrumRad = 0.6f, DrumWidth = 1.7f, AxF = 1.7f, AxR = -1.7f;

    public static Roller Create(Node parent, Vector3 pos, float yaw)
    {
        var r = new Roller { Name = "Tandemwalze" };
        r.Build();
        parent.AddChild(r);
        r.GlobalTransform = new Transform3D(new Basis(Vector3.Up, yaw), pos);
        r.spawn = r.GlobalTransform;
        r.ws.Init(r);
        return r;
    }

    void Build()
    {
        displayName = "Tandemwalze 10 t"; shortName = "Walze"; camDistance = 10f; camHeight = 2f;
        SetupBody(10000f, new Vector3(0, 0.95f, 0), BoxInertia(10000f, 1.9f, 2.5f, 4.6f));
        SetupEngine(4, 850, 2300, 95f, 380f, 0.8f);
        var k = new MeshKit();
        k.Box("paint_yellow", new Vector3(0, 1.45f, AxR + 0.4f), new Vector3(1.75f, 1.0f, 1.9f), 0.12f);      // Motorhinterwagen
        for (int i = 0; i < 5; i++) k.Box("dark_metal", new Vector3(0, 1.96f, AxR + 0.0f + i * 0.2f), new Vector3(1.4f, 0.03f, 0.08f));
        k.Box("paint_yellow", new Vector3(0, 1.3f, 0.1f), new Vector3(1.2f, 0.7f, 1.2f), 0.08f);              // Knickgelenk/Fahrstand
        k.Box("dark_metal", new Vector3(0, 1.68f, 0.15f), new Vector3(1.7f, 0.06f, 1.5f), 0.02f);
        k.Box("seat", new Vector3(0, 1.95f, 0.0f), new Vector3(0.5f, 0.45f, 0.5f), 0.05f);
        k.Box("seat", new Vector3(0, 2.3f, -0.25f), new Vector3(0.5f, 0.6f, 0.1f), 0.04f);
        k.Box("black_plastic", new Vector3(0, 2.05f, 0.6f), new Vector3(0.7f, 0.6f, 0.2f), 0.04f);
        foreach (var (x, z) in new[] { (0.78f, 0.8f), (-0.78f, 0.8f), (0.78f, -0.55f), (-0.78f, -0.55f) }) k.Box("dark_metal", new Vector3(x, 2.5f, z), new Vector3(0.06f, 1.6f, 0.06f));
        k.Box("paint_yellow", new Vector3(0, 3.33f, 0.12f), new Vector3(1.75f, 0.08f, 1.6f), 0.03f);
        // hinterer Bandagenrahmen
        foreach (float sx in new[] { 0.92f, -0.92f }) k.Box("paint_yellow", new Vector3(sx, 0.9f, AxR), new Vector3(0.12f, 0.9f, 1.4f), 0.03f);
        k.Box("dark_metal", new Vector3(0, 0.62f, AxR - 0.85f), new Vector3(1.85f, 0.25f, 0.12f), 0.02f);   // Abstreifer
        k.Build(this, "Walze");
        frontFrame = new Node3D { Name = "Vorderwagen", Position = new Vector3(0, 0, 0.7f) }; AddChild(frontFrame);
        var f = new MeshKit();
        foreach (float sx in new[] { 0.92f, -0.92f }) f.Box("paint_yellow", new Vector3(sx, 0.9f, AxF - 0.7f), new Vector3(0.12f, 0.9f, 1.4f), 0.03f);
        f.Box("paint_yellow", new Vector3(0, 1.35f, AxF - 0.7f), new Vector3(1.85f, 0.25f, 1.3f), 0.06f);
        f.Box("silo", new Vector3(0, 1.62f, AxF - 0.7f), new Vector3(1.5f, 0.3f, 0.9f), 0.08f);   // Wassertank
        f.Box("dark_metal", new Vector3(0, 0.62f, AxF + 0.15f), new Vector3(1.85f, 0.25f, 0.12f), 0.02f);
        f.Build(frontFrame, "Vorderwagen");
        drumF = Drum(); drumR = Drum();
        Excavator.Beacon(this, new Vector3(0.7f, 3.43f, 0.12f), this);
        cabEye = Marker(this, "Fahrerauge", new Vector3(0, 2.75f, 0.1f));
        exhaust = Marker(this, "Auspuff", new Vector3(0.6f, 2.2f, AxR - 0.3f));
        AddBox(new Vector3(0, 1.45f, AxR + 0.4f), new Vector3(1.75f, 1.0f, 1.9f));
        AddBox(new Vector3(0, 1.3f, AxF - 0.1f), new Vector3(1.85f, 0.5f, 1.4f));
        ws = new WheelSim { hydrostatic = true, maxTorque = 900f, finalDrive = 8f, speedLimit = 3.2f, idle = 850, maxRpm = 2300, shiftUp = 99999f, shiftDown = 0f, maxSteerDeg = 18f, gears = new[] { 3.0f }, reverseGear = 3.0f, brakeForce = 30000f, mu = 0.75f };
        foreach (float z in new[] { AxF, AxR })
            foreach (float sx in new[] { -0.6f, 0.6f })
            {
                var w = ws.Add(new Vector3(sx, DrumRad + 0.15f, z), DrumRad, 0.15f, 10000f / 4f, true, true, null);
                if (z < 0) w.steerSign = -1f;
            }
    }

    Node3D Drum()
    {
        var n = new Node3D { Name = "Bandage" }; AddChild(n);
        var k = new MeshKit();
        k.CylX("steel", Vector3.Zero, DrumRad, DrumWidth, 28);
        k.CylX("dark_metal", Vector3.Zero, DrumRad * 0.55f, DrumWidth + 0.04f, 16);
        k.Build(n, "Bandage");
        return n;
    }

    public override ControlsInfo Controls()
    {
        var c = new ControlsInfo { lUp = "Vor", lDown = "Zurück", lLeft = "Links", lRight = "Rechts" };
        c.buttons.Add(("vib", vib ? "Vibration aus" : "Vibration an", "Verdichten"));
        return c;
    }

    public override bool OnButton(string id)
    {
        if (id != "vib") return false;
        vib = !vib;
        Hud.Toast(vib ? "Vibration an: Mischgut in mehreren Übergängen verdichten." : "Vibration aus (statisch walzen).", ToastKind.Info);
        return true;
    }

    public override void _PhysicsProcess(double delta)
    {
        float dt = (float)delta;
        var inp = isActive ? input : ControlInput.None;
        ws.Step(inp.ly, inp.lx, dt);
        float ang = Mathf.DegToRad(ws.steerAngle);
        frontFrame.Rotation = new Vector3(0, ang, 0);
        float spin = ws.wheels[0].spin;
        drumF.Position = new Vector3(0, DrumRad + ws.wheels[0].comp - 0.0f, AxF);
        drumF.Rotation = new Vector3(spin, ang, 0);
        drumR.Position = new Vector3(0, DrumRad + ws.wheels[2].comp - 0.0f, AxR);
        drumR.Rotation = new Vector3(ws.wheels[2].spin, -ang, 0);
        var soil = SoilTerrain.I;
        compactT += dt;
        bool moving = MathF.Abs(SpeedKmh) > 0.3f;
        if (soil != null && compactT > 0.05f)
        {
            float cdt = compactT; compactT = 0;
            var gt = GlobalTransform;
            foreach (var (z, a) in new[] { (AxF, ang), (AxR, -ang) })
            {
                var c = gt * new Vector3(0, 0, z);
                var side = gt.Basis.X.Rotated(gt.Basis.Y, a);
                for (int i = 0; i < 5; i++)
                {
                    var p = c + side * (-0.7f + i * 0.35f);
                    soil.Compact(p, 0.3f, 2.5f, cdt, vib && moving ? 1f : vib ? 0.5f : 0f);
                }
            }
        }
        if (vib) { vibPhase += dt * 50f; AngularVelocity += new Vector3(MathF.Sin(vibPhase) * 0.002f, 0, 0); }
        UpdateEngine(MathF.Max(ws.throttleOut, 0.1f) + (vib ? 0.35f : 0f), ws.throttleOut * 0.5f + (vib ? 0.4f : 0f), dt);
        if (engine != null) { engine.beeper = ws.reversing; engine.relief = vib ? 0.15f : 0f; }
        ComputeStability(2f, 0.9f);
    }

    public override List<(string, string, string)> HudLines() => new()
    {
        ("Tempo", U.Fmt(MathF.Abs(SpeedKmh), 1) + " km/h", ws.gear == -1 ? "Rückwärts" : "Vorwärts"),
        ("Vibration", vib ? "an" : "aus", vib ? "verdichtet Mischgut" : "statisch"),
        ("Neuer Asphalt", U.Fmt(SoilTerrain.I?.pavedArea ?? 0, 0) + " m²", "fertig verdichtet"),
    };
}
