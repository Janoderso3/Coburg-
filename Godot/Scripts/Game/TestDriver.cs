using Godot;
using System;
using System.Collections.Generic;

namespace BauSandbox;

/// <summary>
/// Automatischer Testlauf (nur mit Befehlszeile: -- --test=name --out=ordner). Fährt Maschinen per Skript,
/// protokolliert Messwerte und speichert Bildschirmfotos. Für Entwicklung und Abnahme.
/// </summary>
public partial class TestDriver : Node
{
    public Game game;
    public string[] args;
    string name = "menu", outDir = "user://test";
    int tick, stepTick, step;
    readonly List<Step> steps = new();
    bool started;
    double frameTimeAcc; int frames;

    class Step
    {
        public string label;
        public int ticks;
        public ControlInput inp;
        public Action begin;
        public Func<ControlInput> auto;   // Regler je Tick
        public Func<bool> until;          // vorzeitiges Ende
        public string shot;
    }

    public override void _Ready()
    {
        ProcessMode = ProcessModeEnum.Always;
        foreach (var a in args)
        {
            if (a.StartsWith("--test=")) name = a[7..];
            if (a.StartsWith("--out=")) outDir = a[6..];
        }
        DirAccess.MakeDirRecursiveAbsolute(outDir);
        Log($"Test '{name}' startet, Qualität {Settings.Quality}");
        Setup();
    }

    void Log(string s) => GD.Print($"[TEST t={tick / 100f:0.00}s] {s}");

    void Add(string label, int ticks, ControlInput inp = default, Action begin = null, string shot = null, Func<ControlInput> auto = null, Func<bool> until = null)
        => steps.Add(new Step { label = label, ticks = ticks, inp = inp, begin = begin, shot = shot, auto = auto, until = until });

    static ControlInput In(float lx = 0, float ly = 0, float rx = 0, float ry = 0) => new() { lx = lx, ly = ly, rx = rx, ry = ry };

    Mission M(string id) => Mission.All.Find(m => m.id == id);

    World W => game.world;

    void Setup()
    {
        switch (name)
        {
            case "menu":
                game.BuildWorld(Mission.Free(game.menuMap), true);
                Add("Menü", 250, shot: "menu");
                Add("Optionen", 40, begin: () => game.state = Game.State.Options, shot: "options");
                break;
            case "dig":
                game.StartMission(M("m1"));
                Add("Setzen", 80, shot: "dig_start");
                Add("Ausholen", 160, In(0, 1, 1, 1));
                Add("Absenken", 220, In(0, 0, 0.3f, -1), until: () => W.excavator.tool.resist > 0.1f);
                Add("Graben", 320, In(0, -1, -0.7f, -0.25f), shot: "dig_cut");
                Add("Ankippen", 120, In(0, -0.3f, -1, 0.3f));
                Add("Heben", 360, In(0, 0.2f, -0.2f, 1), shot: "dig_lift");
                Add("Schwenken", 260, In(1, 0, 0, 0.2f));
                Add("Auskippen", 160, In(0, 0.3f, 1, 0), shot: "dig_dump");
                Add("Zurück", 260, In(-1, 0, 0, 0));
                Add("Kabine", 60, begin: () => game.rig.Cycle(), shot: "dig_cabin");
                break;
            case "truck":
                game.StartMission(M("m2"));
                Add("Kipper wählen", 60, begin: () => game.Select(1), shot: "truck_start");
                Add("Gas", 700, In(0, 1));
                Add("Lenken", 300, In(1, 0.6f), shot: "truck_drive");
                Add("Bremsen", 300, In(0, -1));
                Add("Mulde", 400, In(0, 0, 0, 1), shot: "truck_bed");
                Add("Mulde ab", 300, In(0, 0, 0, -1));
                break;
            case "loader":
                game.StartMission(M("m3"));
                Add("Setzen", 60, shot: "loader_start");
                Add("Gas", 600, In(0, 1, 0, 0));
                Add("Lenken", 300, In(-1, 0.5f));
                Add("Heben", 300, In(0, 0, -1, 1), shot: "loader_lift");
                Add("Auskippen", 200, In(0, 0, 1, 0));
                Add("Rückwärts", 400, In(0.5f, -1));
                break;
            case "doze":
                game.StartMission(M("m4"));
                Add("Setzen", 60, shot: "doze_start");
                Add("Schild ab", 120, In(0, 0, 0, -1));
                Add("Schieben", 900, In(0, 0.8f), shot: "doze_push");
                Add("Schild auf", 120, In(0, 0, 0, 1));
                Add("Zurück", 600, In(0, -0.8f), shot: "doze_back");
                break;
            case "crane":
                game.StartMission(M("m6"));
                CraneSteps();
                break;
            case "wreck":
                game.StartMission(M("m8"));
                Add("Setzen", 60, shot: "wreck_start");
                Add("Fahrmodus", 1, begin: () => W.wrecker.OnButton("mode"));
                Add("Anfahren", 1500, In(0, 1), until: () => W.wrecker.GlobalPosition.DistanceTo(new Vector3(Layout.House.X, W.wrecker.GlobalPosition.Y, Layout.House.Y)) < 15f);
                Add("Anhalten", 150, In(0, -0.3f));
                Add("Arbeitsmodus", 1, begin: () => W.wrecker.OnButton("mode"));
                Add("Ausrichten", 600, auto: () => WreckAim(0), until: () => MathF.Abs(WreckErr()) < 0.05f);
                Add("Ausleger ab", 120, In(0, 1, 0, 0));
                Add("Aufschaukeln", 1800, auto: () => WreckPump(), shot: "wreck_swing");
                Add("Weiter", 1500, auto: () => WreckPump(), shot: "wreck_end");
                break;
            case "mixer":
                game.StartMission(M("m5"));
                Add("Setzen", 60, shot: "mixer_start");
                Add("Gas", 500, In(0, 1));
                Add("Schurre", 200, In(0, 0, 1, -1), shot: "mixer_chute");
                Add("Ablassen", 300, begin: () => W.mixer.OnButton("pour"), shot: "mixer_pour");
                break;
            case "free":
                game.StartMission(Mission.Free("baustelle"));
                Add("Setzen", 120, shot: "free_sprinter");
                foreach (var nm in new[] { "Bagger", "Radlader", "Raupe", "Kipper", "Mischer", "Kran", "Birne", "Hammer", "Fräse", "Fertiger", "Walze" })
                {
                    var n2 = nm;
                    Add("Wahl " + nm, 90, begin: () => game.EnterVehicle(W.ByName(n2)), shot: "free_" + n2.ToLower().Replace("ä", "ae"));
                }
                Add("Kabine", 60, begin: () => { game.EnterVehicle(W.excavator); game.rig.Cycle(); }, shot: "free_cabin");
                break;
            case "foot":
                game.StartMission(M("a2"));
                Add("Sprinter", 80, shot: "foot_van");
                Add("Fahren", 300, In(0, 0.6f));
                Add("Bremsen", 200, In(0, -1), shot: "foot_drive");
                Add("Türen", 120, begin: () => W.sprinter.OnButton("doors"));
                Add("Aussteigen", 60, begin: () => game.ExitVehicle(), shot: "foot_exit");
                Add("Gehen", 150, In(0, 1));
                Add("Umsehen", 80, In(0, 0, 1, 0));
                Add("Zum Heck", 60, begin: () =>
                {
                    var v = W.sprinter; var sp = v.ShelfPoint();
                    P.GlobalPosition = new Vector3(sp.X, W.soil.Height(sp.X, sp.Z) + 0.05f, sp.Z) - v.GlobalBasis.Z * 0.4f;
                    P.yaw = v.CameraYaw(); P.pitch = -0.2f;
                }, shot: "foot_shelf");
                Add("Werkzeug", 30, begin: () => { Log("Hinweis: " + P.hint); P.Interact(); Log("Werkzeug: " + Player.ToolName(P.tool)); });
                Add("Schulter", 60, begin: () => game.rig.Cycle(), shot: "foot_3p");
                Add("Ego", 10, begin: () => game.rig.Cycle());
                Add("Loch", 60, begin: () => { Stand(new Vector3(14f - 1.3f, 0, 6.1f), MathF.PI / 2, -0.88f); P.SetTool(HandTool.ColdMix); Log($"Loch vorher {U.Fmt(HoleD(2), 3)} m"); }, shot: "foot_hole");
                Add("Einfüllen", 420, auto: () => { if (stepTick % 30 == 1) P.TouchUse(); return In(); }, shot: "foot_fill", until: () => HoleD(2) < -0.012f);
                Add("Platte", 30, begin: () => { Stand(new Vector3(14f - 1.15f, 0, 6.1f), MathF.PI / 2, -0.3f); P.SetTool(HandTool.Plate); Log($"Loch gefüllt {U.Fmt(HoleD(2), 3)} m"); });
                Add("Verdichten", 900, auto: () => { P.TouchUse(); float t = stepTick / 100f; return In(0.35f * MathF.Sin(t * 1.3f), 0.35f * MathF.Sin(t * 2.1f)); }, shot: "foot_plate");
                Add("Ergebnis", 20, begin: () => Log($"Loch danach {U.Fmt(HoleD(2), 3)} m, Status {game.run?.status}"));
                break;
            case "mill":
                game.StartMission(M("a1"));
                Add("Setzen", 80, shot: "mill_start");
                Add("Walze an", 1, begin: () => W.mill.OnButton("drum"));
                Add("Absenken", 220, In(0, 0, 0, -1));
                Add("Fräsen", 800, In(0, 0.3f), shot: "mill_cut");
                Add("Kabine", 60, begin: () => game.rig.Cycle(), shot: "mill_cabin");
                Add("Frei", 60, begin: () => game.rig.Cycle(), shot: "mill_free");
                break;
            case "paver":
                game.StartMission(M("a3"));
                Add("Setzen", 60, begin: () => { game.EnterVehicle(W.paver); W.paver.hopper = 6f; }, shot: "paver_start");
                Add("Einbau", 1, begin: () => W.paver.OnButton("lay"));
                Add("Fahren", 1000, In(0, 1f), shot: "paver_lay");
                Add("Walze", 1, begin: () => { game.EnterVehicle(W.roller); W.roller.OnButton("vib"); });
                Add("Walzen", 1200, In(0, 0.35f), shot: "paver_roll", until: () => W.roller.GlobalPosition.X < W.paver.GlobalPosition.X + 5.8f);
                Add("Zurück", 600, In(0, -0.5f), shot: "paver_back", until: () => W.roller.GlobalPosition.X > 40f);
                Add("Walzen 2", 1200, In(0, 0.35f), until: () => W.roller.GlobalPosition.X < W.paver.GlobalPosition.X + 5.8f);
                Add("Zurück 2", 600, In(0, -0.5f), shot: "paver_done", until: () => W.roller.GlobalPosition.X > 40f);
                break;
            case "hammer":
                game.StartMission(Mission.Free("autobahn"));
                Add("Setzen", 30, begin: () =>
                {
                    var e = W.hammerEx; float y = W.soil.Height(0, 17.5f) + 0.6f;
                    e.GlobalTransform = new Transform3D(new Basis(Vector3.Up, MathF.PI), new Vector3(0, y, 17.5f));
                    e.LinearVelocity = Vector3.Zero; e.AngularVelocity = Vector3.Zero;
                    game.EnterVehicle(e);
                });
                Add("Ruhe", 120, shot: "hammer_start");
                Add("Ausleger ab", 260, In(0, 0, 0, -1), until: () => W.hammerEx.tool.resist > 0.05f);
                Add("Hammer an", 1, begin: () => W.hammerEx.OnButton("hammer"));
                Add("Meißeln", 500, In(0, 0, 0, -0.25f), shot: "hammer_hit");
                Add("Verschieben", 300, In(0, -0.4f, 0, -0.15f));
                Add("Meißeln 2", 400, In(0, 0, 0, -0.25f), shot: "hammer_end");
                Add("Aus", 1, begin: () => W.hammerEx.OnButton("hammer"));
                break;
            case "autobahn":
                game.StartMission(Mission.Free("autobahn"));
                Add("Sprinter", 120, shot: "ab_start");
                Add("Aussteigen", 60, begin: () => { game.ExitVehicle(); P.firstPerson = false; }, shot: "ab_3p");
                Add("Fahrbahn", 60, begin: () => Stand(new Vector3(-10, 0, 14.5f), -MathF.PI / 2 + 0.5f, -0.12f), shot: "ab_road");
                Add("Verkehr", 60, begin: () => Stand(new Vector3(20, 0, 3.2f), -MathF.PI / 2 - 0.9f, -0.05f), shot: "ab_traffic");
                Add("Anlage", 60, begin: () => Stand(new Vector3(-40, 0, 40), -0.6f, 0.12f), shot: "ab_plant");
                break;
            case "natur":
                game.StartMission(Mission.Free("natur"));
                Add("Sprinter", 120, shot: "natur_start");
                Add("Aussteigen", 60, begin: () => game.ExitVehicle(), shot: "natur_fp");
                Add("Schulter", 60, begin: () => { P.firstPerson = false; }, shot: "natur_3p");
                Add("Bagger", 90, begin: () => game.EnterVehicle(W.excavator), shot: "natur_bagger");
                Add("Teich", 60, begin: () => { game.ExitVehicle(); P.firstPerson = true; Stand(new Vector3(22, 0, 1), MathF.PI, -0.12f); }, shot: "natur_pond");
                Add("Wald", 60, begin: () => Stand(new Vector3(-6, 0, 12), MathF.PI + 0.7f, 0.05f), shot: "natur_forest");
                break;
            case "natur2":
                game.StartMission(Mission.Free("natur"));
                Add("Start", 200, shot: "n2_start", begin: () => Log($"Maschinen: {W.vehicles.Count} ({string.Join(", ", W.vehicles.ConvertAll(v => v.shortName))}), Bäume: {NatureTree.All.Count}"));
                Add("Überblick", 80, begin: () => { game.ExitVehicle(); P.firstPerson = true; StandLook(new Vector3(44, 0, -40), new Vector3(20, 0, -18), -0.18f); }, shot: "n2_overview");
                Add("Fluss", 80, begin: () => StandLook(new Vector3(40.5f, 0, 0.3f), new Vector3(52, 0, -2), -0.2f), shot: "n2_river");
                Add("Fluss2", 80, begin: () => StandLook(new Vector3(-6, 0, -26), new Vector3(-16, 0, -46), -0.15f), shot: "n2_river2");
                Add("Bach", 80, begin: () => StandLook(new Vector3(-19, 0, -25.5f), new Vector3(-30, 0, -24), -0.2f), shot: "n2_creek");
                Add("Rand", 80, begin: () => StandLook(new Vector3(56, 0, 16), new Vector3(75, 0, 6), -0.12f), shot: "n2_edge");
                // Erdturm: Säule 1 x 1 m freigraben (2 m tief), danach muss sie zerbröseln
                Add("Turm", 2, begin: () =>
                {
                    towerTop0 = W.soil.Height(TowerC.X, TowerC.Z);
                    DigRing(TowerC, 0.5f, 3.2f, 2.0f);
                    Log($"Turm frei: Kopf {U.Fmt(W.soil.Height(TowerC.X, TowerC.Z) - W.soil.Height(TowerC.X + 2, TowerC.Z), 2)} m über Grubensohle");
                    StandLook(TowerC + new Vector3(6, 0, 4), TowerC, -0.35f);
                }, shot: "n2_tower0");
                Add("Turm bröselt", 400, shot: "n2_tower1");
                Add("Turm Ergebnis", 1, begin: () =>
                {
                    float top = W.soil.Height(TowerC.X, TowerC.Z), floor = W.soil.Height(TowerC.X + 2, TowerC.Z);
                    Log($"Turm danach: Kopf {U.Fmt(top - floor, 2)} m über Sohle (vorher {U.Fmt(towerTop0 - floor, 2)} m), Brocken {W.fx.ClodCount}");
                });
                // hohe Wand: 3 m tiefe Grube, Wände brechen nach
                Add("Grube", 2, begin: () =>
                {
                    DigBox(PitC, 3f, 3f, 3f);
                    StandLook(PitC + new Vector3(0, 0, 9), PitC, -0.3f);
                    Log($"Grube: Wandneigung {U.Fmt(WallSlope(), 2)}");
                }, shot: "n2_pit0");
                Add("Grube bricht", 600, shot: "n2_pit1");
                Add("Grube Ergebnis", 1, begin: () => Log($"Grube danach: Wandneigung {U.Fmt(WallSlope(), 2)}, Sohle {U.Fmt(W.soil.Height(PitC.X, PitC.Z) - W.soil.Height(PitC.X, PitC.Z + 6), 2)} m"));
                // Baum mit dem Radlader umschieben
                Add("Radlader", 2, begin: () =>
                {
                    pushTree = Nearest(new Vector2(50, 30));
                    var tp = pushTree.GlobalPosition;
                    Teleport(W.loader, tp + new Vector3(-6.5f, 0, 0), MathF.PI / 2);
                    game.EnterVehicle(W.loader);
                    Log($"Baum bei {tp}, gefällt bisher {NatureTree.Felled}");
                });
                Add("Schieben", 900, In(0, 0.8f), until: () => pushTree.IsDown, shot: "n2_push");
                Add("Fällt", 250, In(0, 0), shot: "n2_felled", begin: () => Log($"Baum umgeschoben: {pushTree.IsDown}, gefällt {NatureTree.Felled}"));
                // Baum untergraben
                Add("Untergraben", 2, begin: () =>
                {
                    digTree = Nearest(new Vector2(-14, 30));
                    var tp = digTree.GlobalPosition;
                    game.ExitVehicle(); P.firstPerson = true;
                    StandLook(tp + new Vector3(7, 0, 5), tp + Vector3.Up * 2, -0.05f);
                    for (int i = 0; i < 6; i++) { float a = i * MathF.Tau / 6; var c = tp + new Vector3(MathF.Cos(a) * 1.1f, 0, MathF.Sin(a) * 1.1f); W.soil.CutSegment(c, c, W.soil.Height(c.X, c.Z) - 1.0f, 0.7f, 5f); }
                });
                Add("Kippt", 300, shot: "n2_undermined", begin: () => { });
                Add("Ergebnis", 1, begin: () => Log($"Untergraben gefallen: {digTree.IsDown}, gesamt gefällt {NatureTree.Felled}, Status: {game.run?.status}"));
                break;
        }
    }

    static readonly Vector3 TowerC = new(-24, 0, 44), PitC = new(-40, 0, 34);
    float towerTop0;
    NatureTree pushTree, digTree;

    void StandLook(Vector3 p, Vector3 target, float pitch) => Stand(p, MathF.Atan2(target.X - p.X, target.Z - p.Z), pitch);

    void DigRing(Vector3 c, float inner, float outer, float depth)
    {
        var T = W.soil;
        float y = T.Height(c.X, c.Z) - depth;
        for (float x = -outer; x <= outer; x += SoilTerrain.Cell)
            for (float z = -outer; z <= outer; z += SoilTerrain.Cell)
            {
                if (MathF.Abs(x) <= inner && MathF.Abs(z) <= inner) continue;
                var p = new Vector3(c.X + x, 0, c.Z + z);
                T.CutSegment(p, p, y, SoilTerrain.Cell * 0.55f, 10f);
            }
    }

    void DigBox(Vector3 c, float hx, float hz, float depth)
    {
        var T = W.soil;
        float y = T.Height(c.X, c.Z) - depth;
        for (float x = -hx; x <= hx; x += SoilTerrain.Cell)
            for (float z = -hz; z <= hz; z += SoilTerrain.Cell)
            {
                var p = new Vector3(c.X + x, 0, c.Z + z);
                T.CutSegment(p, p, y, SoilTerrain.Cell * 0.55f, 10f);
            }
    }

    /// <summary>mittlere Neigung (tan) der Grubenwand an der Südseite über 1 m.</summary>
    float WallSlope()
    {
        var T = W.soil;
        float worst = 0;
        for (float z = PitC.Z + 1.5f; z < PitC.Z + 6f; z += 0.25f)
            worst = MathF.Max(worst, (T.Height(PitC.X, z + 0.5f) - T.Height(PitC.X, z - 0.5f)));
        return worst;
    }

    NatureTree Nearest(Vector2 p)
    {
        NatureTree best = null; float bd = float.MaxValue;
        foreach (var t in NatureTree.All)
        {
            if (t.IsDown) continue;
            float d = new Vector2(t.GlobalPosition.X, t.GlobalPosition.Z).DistanceTo(p);
            if (d < bd) { bd = d; best = t; }
        }
        return best;
    }

    void Teleport(VehicleBase v, Vector3 p, float yaw)
    {
        v.GlobalTransform = new Transform3D(new Basis(Vector3.Up, yaw), new Vector3(p.X, W.soil.Height(p.X, p.Z) + 0.8f, p.Z));
        v.LinearVelocity = Vector3.Zero; v.AngularVelocity = Vector3.Zero;
    }

    Player P => game.Player;

    void Stand(Vector3 p, float yaw, float pitch)
    {
        P.GlobalPosition = new Vector3(p.X, W.soil.Height(p.X, p.Z) + 0.05f, p.Z);
        P.Velocity = Vector3.Zero;
        P.yaw = yaw; P.pitch = pitch;
    }

    float HoleD(int i) { var h = World.AbHoles[i]; return W.soil.HoleDepth(new Vector3(h.X, 0, h.Y), h.Z, out _); }

    // ---------------- Abrissbirne ----------------
    float WreckErr()
    {
        var w = W.wrecker;
        float tgt = MathF.Atan2(Layout.House.X - w.GlobalPosition.X, Layout.House.Y - w.GlobalPosition.Z);
        return Mathf.AngleDifference(w.CameraYaw(), tgt);
    }
    ControlInput WreckAim(float off) => In(-Math.Clamp((WreckErr() + off) * 3f, -1, 1));
    ControlInput WreckPump()
    {
        var w = W.wrecker;
        var lat = w.ball.GlobalTransform.Origin - w.BoomTip();
        var side = new Vector3(MathF.Cos(w.CameraYaw()), 0, -MathF.Sin(w.CameraYaw()));
        float vLat = w.ball.LinearVelocity.Dot(side);
        float err = WreckErr();
        float cmd = -MathF.Sign(vLat);
        if (MathF.Abs(err) > 0.45f) cmd = MathF.Sign(err);
        return In(-cmd);
    }

    // ---------------- Kran-Autopilot ----------------
    Element el; float lTarget;
    void CraneSteps()
    {
        Add("Warten", 4000, until: () => Buildings.I.elements.Exists(e => e.state == "stored"));
        Add("Ansicht", 60, shot: "crane_start");
        Add("Teil wählen", 1, begin: () =>
        {
            el = null;
            foreach (var e in Buildings.I.elements) if (e.state == "stored" && e.def.tier == 0) { el = e; break; }
            Log(el != null ? $"Fertigteil {el.def.name} {U.Fmt(el.MassT)} t bei {el.GlobalPosition}" : "kein Fertigteil!");
        });
        Add("Hinfahren", 4000, auto: () => CraneGo(el.LiftPointWorld, el.LiftPointWorld.Y + 4f), until: () => CraneAt(el.LiftPointWorld, 0.5f));
        Add("Absenken", 3000, auto: () => CraneGo(el.LiftPointWorld, el.LiftPointWorld.Y + 0.6f), until: () => game.world.crane.hook.GlobalPosition.Y - el.LiftPointWorld.Y < 0.9f && CraneAt(el.LiftPointWorld, 0.5f), shot: "crane_lower");
        Add("Einhängen", 30, begin: () => { game.world.crane.OnButton("hook"); Log("Last: " + (game.world.crane.load != null)); });
        Add("Anheben", 1500, auto: () => CraneGo(null, el.LiftPointWorld.Y + 0f, liftTo: el.def.target.Y + el.def.size.Y + 4.5f), until: () => el.GlobalPosition.Y > el.def.target.Y + 3.5f);
        Add("Zum Ziel", 6000, auto: () => CraneGo(el.def.target + Vector3.Up * (el.def.size.Y + 0.1f), 0, liftTo: el.def.target.Y + el.def.size.Y + 4.5f), until: () => CraneAt(el.def.target + Vector3.Up * (el.def.size.Y + 0.1f), 0.35f) && U.Flat(el.LinearVelocity).Length() < 0.15f, shot: "crane_move");
        Add("Ablassen", 3000, auto: () => CraneGo(el.def.target + Vector3.Up * (el.def.size.Y + 0.1f), 0, liftTo: el.def.target.Y + el.def.size.Y + 0.25f), until: () => el.site.CanPlace(el), shot: "crane_set");
        Add("Ausklinken", 60, begin: () => { game.world.crane.OnButton("hook"); Log($"Montiert: {el.site.placed.Count}"); }, shot: "crane_done");
    }

    bool CraneAt(Vector3 p, float tol)
    {
        var c = game.world.crane;
        var t = c.TrolleyWorld();
        return new Vector2(t.X - p.X, t.Z - p.Z).Length() < tol;
    }

    /// <summary>Regelt Drehwerk, Katze und Hubwerk auf einen Punkt (Katze über p) und eine Hakenhöhe.</summary>
    ControlInput CraneGo(Vector3? p, float hookY, float liftTo = float.NaN)
    {
        var c = game.world.crane;
        var b = c.GlobalPosition;
        var inp = new ControlInput();
        if (p.HasValue)
        {
            var q = p.Value;
            float ang = MathF.Atan2(q.X - b.X, q.Z - b.Z);
            float rad = new Vector2(q.X - b.X, q.Z - b.Z).Length();
            float aErr = Mathf.AngleDifference(c.slew, ang);
            // Drehwerk: Bremsweg berücksichtigen (v² / 2a)
            float stopA = c.slewV * MathF.Abs(c.slewV) / (2 * 0.045f);
            inp.lx = -Math.Clamp((aErr - stopA) * 6f, -1, 1);
            float stopR = c.rV * MathF.Abs(c.rV) / (2 * 0.6f);
            inp.ly = Math.Clamp((rad - c.r - stopR) * 1.5f, -1, 1);
        }
        var hook = c.hook.GlobalPosition;
        float anchorY = c.TrolleyWorld().Y;
        float Lt;
        if (!float.IsNaN(liftTo)) Lt = anchorY - liftTo - 0.1f;        // Last: Anschlagpunkt auf liftTo
        else Lt = anchorY - 0.7f - hookY;
        if (c.load != null && !float.IsNaN(liftTo)) Lt = anchorY - liftTo;
        float stopL = c.LV * MathF.Abs(c.LV) / (2 * 1.5f);
        inp.ry = -Math.Clamp((Lt - c.L - stopL) * 0.8f, -1, 1);
        return inp;
    }

    public override void _PhysicsProcess(double delta)
    {
        if (game.state == Game.State.Loading) return;
        if (!started) { started = true; tick = 0; step = 0; stepTick = 0; if (steps.Count > 0) Begin(steps[0]); }
        tick++;
        if (step >= steps.Count)
        {
            if (tick > 2) Finish();
            return;
        }
        var s = steps[step];
        game.forcedInput = s.auto != null ? s.auto() : s.inp;
        stepTick++;
        if (tick % 100 == 0) Report();
        bool early = s.until != null && stepTick > 5 && s.until();
        if (stepTick >= s.ticks || early)
        {
            if (s.until != null) Log($"Schritt '{s.label}' {(early ? "erreicht" : "ZEITÜBERSCHREITUNG")} nach {stepTick} Ticks");
            if (s.shot != null) Shot(s.shot);
            step++;
            stepTick = 0;
            if (step < steps.Count) Begin(steps[step]);
        }
    }

    public override void _Process(double delta) { frameTimeAcc += delta; frames++; }

    void Begin(Step s)
    {
        Log($"→ {s.label}");
        s.begin?.Invoke();
    }

    void Report()
    {
        var v = game.Active;
        string extra = "";
        if (W != null)
        {
            if (v is Excavator ex) extra = $"Löffel {U.Fmt(ex.tool.load, 2)} m³, Widerstand {U.Fmt(ex.tool.resist, 2)}, Aushub Zone {U.Fmt(W.soil.ExcavatedRect(new Vector3(7, 0, 6), 3, 2, 0, 3), 2)}";
            if (v is WheelLoader wl) extra = $"Schaufel {U.Fmt(wl.tool.load, 2)} m³";
            if (v is DumpTruck dt) extra = $"Ladung {U.Fmt(dt.cargo, 2)} m³";
            if (v is TowerCrane tc) extra = $"r {U.Fmt(tc.r)} slew {U.Fmt(tc.slew, 2)} L {U.Fmt(tc.L)} Haken {tc.hook.GlobalPosition} Last {(tc.load != null ? tc.load.GlobalPosition.ToString() : "-")}";
            if (v is ColdMill cm) extra = $"Fräsfläche {U.Fmt(W.soil.MilledArea(new Vector3(0, 0, 9), 52, 5.8f), 1)} m², Band {U.Fmt(cm.buffer, 2)} m³, Kipper {U.Fmt(W.truck.cargo, 2)} m³";
            if (v is Paver pv) { W.soil.PaveStats(new Vector3(0, 0, 9), 52, 5.8f, out _, out _, out float fr, out _); extra = $"Kübel {U.Fmt(pv.hopper, 2)} m³, eingebaut {U.Fmt(pv.laidArea, 1)} m², verdichtet neu {U.Fmt(fr * SoilTerrain.Area, 1)} m²"; }
            if (v is Roller) { W.soil.PaveStats(new Vector3(0, 0, 9), 52, 5.8f, out _, out _, out float fr, out _); extra = $"verdichtet neu {U.Fmt(fr * SoilTerrain.Area, 1)} m²"; }
            if (v is Excavator hx && hx.hammer) { W.soil.PaveStats(new Vector3(0, 0, 9), 52, 5.8f, out _, out float brk, out _, out _); extra += $", aufgebrochen {U.Fmt(brk * SoilTerrain.Area, 1)} m²"; }
            if (v is WreckingCrane wc) extra = $"Birne v {U.Fmt(wc.ball.LinearVelocity.Length())} m/s, Haus {W.oldHouse?.alive}/{W.oldHouse?.total}";
        }
        double fps = frames > 0 ? frames / Math.Max(1e-6, frameTimeAcc) : 0;
        frames = 0; frameTimeAcc = 0;
        if (v == null && P != null) Log($"Zu Fuß pos {P.GlobalPosition.ToString("0.00")} yaw {U.Fmt(P.yaw, 2)} Werkzeug {Player.ToolName(P.tool)} Hinweis '{P.hint}' | {fps:0.0} fps | {game.run?.status}");
        if (v != null) Log($"{v.shortName} pos {v.GlobalPosition.ToString("0.0")} v {U.Fmt(v.SpeedKmh)} km/h kipp {U.Fmt(v.stability, 2)} rpm {Mathf.RoundToInt(v.rpm)} | {extra} | {fps:0.0} fps | {game.run?.status}");
    }

    void Shot(string n)
    {
        var path = outDir.PathJoin(n + ".png");
        game.Screenshot(path);
        Log("Bild " + path);
    }

    void Finish()
    {
        Report();
        Log("Test fertig: " + (game.run != null ? $"{game.run.status}, Fortschritt {U.Fmt(game.run.progress * 100, 0)} %" : ""));
        GetTree().Quit();
    }
}
