using Godot;
using System;
using System.Collections.Generic;

namespace BauSandbox;

/// <summary>Spielablauf: Hauptmenü, Missionen, Fahrzeugwechsel, Kamera, Pause, Grafik.</summary>
public partial class Game : Node3D
{
    public enum State { Menu, Loading, Playing, Paused, Result, Options }
    public State state = State.Loading;
    public static Game I;
    public World world;
    public GameInput input;
    public CameraRig rig;
    public GameUI ui;
    public MissionRun run;
    public readonly List<VehicleBase> Selectable = new();
    public VehicleBase driving;          // Maschine, in der der Bauarbeiter gerade sitzt (null = zu Fuß)
    public string menuMap = "baustelle";
    public bool testing;
    float checkT;
    bool resultShown;
    int buildToken;
    Camera3D cam;
    DirectionalLight3D sun;
    WorldEnvironment we;
    Godot.Environment env;
    public ControlInput? forcedInput;   // für automatische Tests
    public VehicleBase Active => driving != null && IsInstanceValid(driving) ? driving : null;
    public Player Player => world != null && world.player != null && IsInstanceValid(world.player) ? world.player : null;

    public override void _Ready()
    {
        I = this;
        ProcessMode = ProcessModeEnum.Always;
        Settings.Iso = Save.GetInt("iso") == 1;
        Settings.Volume = Save.GetFloat("volume", 0.85f);
        Settings.Quality = Save.GetInt("quality", 2);
        var args = OS.GetCmdlineUserArgs();
        foreach (var a in args) if (a.StartsWith("--quality=")) Settings.Quality = int.Parse(a[10..]);
        SoilTerrain.LowLayerCount = OS.HasFeature("mobile");
        input = new GameInput { Name = "Eingabe" };
        AddChild(input);
        cam = new Camera3D { Name = "Kamera", Far = 3000f, Near = 0.1f, Fov = 55f, Current = true };
        AddChild(cam);
        rig = new CameraRig { Name = "Kameraführung", cam = cam, ProcessMode = ProcessModeEnum.Always };
        AddChild(rig);
        var sfx = new SoundFX { Name = "Geraeusche" };
        AddChild(sfx);
        BuildEnvironment();
        var layer = new CanvasLayer { Name = "Oberflaeche", Layer = 10 };
        AddChild(layer);
        ui = new GameUI { Name = "UI", game = this };
        layer.AddChild(ui);
        input.overUI = p => ui.OverUI(p);
        input.uiPress = p => ui.Press(p);
        input.uiRelease = p => ui.Release(p);
        input.uiMove = p => ui.Move(p);
        ApplyVolume();
        ApplyQuality(Settings.Quality);
        if (Save.GetInt("fullscreen") == 1 && !OS.HasFeature("mobile")) SetFullscreen(true);
        Engine.MaxFps = 0;
        menuMap = MapDef.All[Math.Clamp(Save.GetInt("map"), 0, MapDef.All.Count - 1)].id;
        foreach (var a in args)
            if (a.StartsWith("--test"))
            {
                testing = true;
                AddChild(new TestDriver { Name = "Test", game = this, args = args });
                return;
            }
        BuildWorld(Mission.Free(menuMap), true);
    }

    // ---------------- Grafik ----------------
    void BuildEnvironment()
    {
        var sky = new ShaderMaterial { Shader = new Shader { Code = SkyShader } };
        env = new Godot.Environment
        {
            BackgroundMode = Godot.Environment.BGMode.Sky,
            Sky = new Sky { SkyMaterial = sky, ProcessMode = Sky.ProcessModeEnum.Automatic, RadianceSize = Sky.RadianceSizeEnum.Size256 },
            AmbientLightSource = Godot.Environment.AmbientSource.Sky,
            AmbientLightSkyContribution = 1f,
            AmbientLightEnergy = 1f,
            ReflectedLightSource = Godot.Environment.ReflectionSource.Sky,
            TonemapMode = Godot.Environment.ToneMapper.Aces,
            TonemapExposure = 1.0f,
            TonemapWhite = 6f,
            SsaoRadius = 1.4f,
            SsaoIntensity = 2.2f,
            SsaoPower = 1.4f,
            SsaoDetail = 0.6f,
            SsaoLightAffect = 0.15f,
            SsilRadius = 4f,
            SsilIntensity = 0.8f,
            GlowIntensity = 0.35f,
            GlowBloom = 0.04f,
            GlowHdrThreshold = 1.2f,
            GlowBlendMode = Godot.Environment.GlowBlendModeEnum.Softlight,
            FogEnabled = true,
            FogMode = Godot.Environment.FogModeEnum.Exponential,
            FogLightColor = new Color(0.72f, 0.78f, 0.86f),
            FogDensity = 0.0009f,
            FogAerialPerspective = 0.6f,
            FogSunScatter = 0.15f,
            FogSkyAffect = 0.35f,
            VolumetricFogDensity = 0.0012f,
            VolumetricFogAlbedo = new Color(0.9f, 0.9f, 0.9f),
            VolumetricFogLength = 120f,
            VolumetricFogAnisotropy = 0.5f,
            VolumetricFogSkyAffect = 0.0f,
            SsrMaxSteps = 48,
            AdjustmentEnabled = true,
            AdjustmentBrightness = 1.0f,
            AdjustmentContrast = 1.06f,
            AdjustmentSaturation = 1.08f,
        };
        we = new WorldEnvironment { Name = "Umgebung", Environment = env };
        AddChild(we);
        sun = new DirectionalLight3D
        {
            Name = "Sonne",
            LightColor = new Color(1f, 0.95f, 0.87f),
            LightEnergy = 1.35f,
            ShadowEnabled = true,
            DirectionalShadowMode = DirectionalLight3D.ShadowMode.Parallel4Splits,
            DirectionalShadowMaxDistance = 260f,
            DirectionalShadowSplit1 = 0.06f,
            DirectionalShadowSplit2 = 0.18f,
            DirectionalShadowSplit3 = 0.45f,
            DirectionalShadowBlendSplits = true,
            ShadowBias = 0.03f,
            ShadowNormalBias = 1.2f,
            LightAngularDistance = 0.6f,
        };
        sun.RotationDegrees = new Vector3(-46, 150, 0);
        AddChild(sun);
    }

    /// <summary>Himmel: Verlauf, Sonne mit Halo und prozedurale Haufen-/Schleierwolken (statisch, damit die Reflexionen nicht ständig neu berechnet werden).</summary>
    const string SkyShader = @"shader_type sky;
uniform vec3 top_color : source_color = vec3(0.19, 0.39, 0.75);
uniform vec3 horizon_color : source_color = vec3(0.68, 0.76, 0.86);
uniform vec3 ground_color : source_color = vec3(0.22, 0.23, 0.2);
uniform float cloud_cover = 0.46;
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vnoise(vec2 p) {
    vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
float fbm(vec2 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 6; i++) { s += a * vnoise(p); p = p * 2.03 + vec2(1.7, 9.2); a *= 0.5; } return s; }
void sky() {
    vec3 d = normalize(EYEDIR);
    float h = d.y;
    vec3 col = mix(horizon_color, top_color, pow(clamp(h, 0.0, 1.0), 0.5));
    if (h < 0.0) col = mix(horizon_color * 0.92, ground_color, clamp(-h * 5.0, 0.0, 1.0));
    vec3 sd = LIGHT0_DIRECTION;
    float sdot = max(dot(d, sd), 0.0);
    vec3 sunc = LIGHT0_ENABLED ? LIGHT0_COLOR * LIGHT0_ENERGY : vec3(1.0);
    col += sunc * (pow(sdot, 8.0) * 0.18 + pow(sdot, 64.0) * 0.35);
    if (!AT_CUBEMAP_PASS) col += sunc * smoothstep(0.99955, 0.99975, sdot) * 22.0;
    if (h > 0.0) {
        vec2 uv = d.xz / (h + 0.06) * 1.4;
        vec2 q = uv * 0.85 + vec2(3.0, 1.0);
        float c = fbm(q);
        float cov = smoothstep(1.0 - cloud_cover, 1.0 - cloud_cover + 0.28, c);
        float dens = smoothstep(1.0 - cloud_cover, 1.0, c);
        float lit = clamp(1.0 - (fbm(q + sd.xz * 0.12) - c) * 6.0, 0.0, 1.0);
        vec3 ccol = mix(vec3(0.56, 0.6, 0.67), vec3(1.0, 0.99, 0.97), lit * (1.0 - dens * 0.5));
        ccol = ccol * (0.75 + 0.35 * sunc) + sunc * pow(sdot, 5.0) * 0.35 * (1.0 - dens);
        float cirrus = smoothstep(0.55, 0.85, fbm(vec2(uv.x * 0.25, uv.y * 2.2) + 7.0)) * 0.25;
        float fade = smoothstep(0.0, 0.16, h);
        col = mix(col, ccol, clamp(cov * 0.95 + cirrus, 0.0, 1.0) * fade);
    }
    COLOR = col;
}
";

    public void ApplyQuality(int q)
    {
        q = Math.Clamp(q, 0, 3);
        Settings.Quality = q;
        var vp = GetViewport();
        env.SsaoEnabled = q >= 1;
        env.SsilEnabled = q >= 2;
        env.GlowEnabled = q >= 1;
        env.SsrEnabled = q >= 3;
        env.SdfgiEnabled = q >= 3 && !OS.HasFeature("mobile");
        env.SdfgiUseOcclusion = true;
        env.SdfgiCascades = 4;
        env.SdfgiMinCellSize = 0.4f;
        env.SdfgiEnergy = 0.8f;
        env.VolumetricFogEnabled = q >= 3;
        sun.DirectionalShadowMaxDistance = q == 0 ? 120 : q == 1 ? 200 : 300;
        sun.LightAngularDistance = q >= 2 ? 0.6f : 0f;
        RenderingServer.DirectionalShadowAtlasSetSize(q == 0 ? 2048 : q == 1 ? 4096 : 8192, true);
        RenderingServer.DirectionalSoftShadowFilterSetQuality(q switch { 0 => RenderingServer.ShadowQuality.Hard, 1 => RenderingServer.ShadowQuality.SoftLow, 2 => RenderingServer.ShadowQuality.SoftHigh, _ => RenderingServer.ShadowQuality.SoftUltra });
        RenderingServer.EnvironmentSetSsaoQuality(q >= 3 ? RenderingServer.EnvironmentSsaoQuality.Ultra : q == 2 ? RenderingServer.EnvironmentSsaoQuality.High : RenderingServer.EnvironmentSsaoQuality.Medium, true, 0.5f, 2, 50, 300);
        RenderingServer.EnvironmentSetSsilQuality(q >= 3 ? RenderingServer.EnvironmentSsilQuality.High : RenderingServer.EnvironmentSsilQuality.Medium, true, 0.5f, 4, 50, 300);
        vp.Msaa3D = q >= 3 ? Viewport.Msaa.Msaa4X : q == 2 ? Viewport.Msaa.Msaa2X : Viewport.Msaa.Disabled;
        vp.UseTaa = q >= 2;
        vp.ScreenSpaceAA = q == 1 ? Viewport.ScreenSpaceAAEnum.Fxaa : Viewport.ScreenSpaceAAEnum.Disabled;
        vp.Scaling3DScale = q == 0 ? 0.75f : 1f;
        vp.MeshLodThreshold = q >= 2 ? 0.5f : 1f;
        vp.AnisotropicFilteringLevel = q >= 2 ? Viewport.AnisotropicFiltering.Anisotropy16X : Viewport.AnisotropicFiltering.Anisotropy4X;
    }

    public void ApplyVolume()
    {
        AudioServer.SetBusVolumeDb(0, Mathf.LinearToDb(MathF.Max(0.0001f, Settings.Volume)));
        AudioServer.SetBusMute(0, Settings.Volume <= 0.001f);
    }

    public void SetFullscreen(bool on)
    {
        DisplayServer.WindowSetMode(on ? DisplayServer.WindowMode.Fullscreen : DisplayServer.WindowMode.Maximized);
        Save.Set("fullscreen", on ? 1 : 0); Save.Flush();
    }

    public void SaveSettings()
    {
        Save.Set("iso", Settings.Iso ? 1 : 0);
        Save.Set("volume", Settings.Volume);
        Save.Set("quality", Settings.Quality);
        Save.Flush();
    }

    // ---------------- Ablauf ----------------
    public async void BuildWorld(Mission m, bool menu)
    {
        int token = ++buildToken;
        state = State.Loading;
        GetTree().Paused = false;
        if (Active != null) { Active.isActive = false; }
        driving = null;
        rig.SetTarget(null);
        rig.player = null;
        rig.menuOrbit = true;
        Selectable.Clear();
        await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
        if (world != null) { world.QueueFree(); world = null; }
        await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
        await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
        if (token != buildToken) return;
        world = new World();
        AddChild(world);
        var map = MapDef.Get(m.map);
        world.Build(map, m.house, m.garage);
        rig.menuCam = map.menuCam;
        if (menu)
        {
            run = null;
            rig.menuOrbit = true;
            world.player.SetDriving(true);
            state = State.Menu;
            return;
        }
        run = new MissionRun { m = m };
        m.setup(world, run);
        foreach (var name in m.vehicles)
            foreach (var v in world.vehicles)
                if (v.shortName == name && !Selectable.Contains(v)) Selectable.Add(v);
        rig.menuOrbit = false;
        rig.player = world.player;
        resultShown = false;
        checkT = 0.3f;
        Select(0);
        state = State.Playing;
        Hud.Toast(m.brief, ToastKind.Info);
    }

    public void StartMission(Mission m) => BuildWorld(m, false);
    public void ToMenu() => BuildWorld(Mission.Free(menuMap), true);

    /// <summary>Karte im Hauptmenü wählen (Hintergrund wird neu aufgebaut).</summary>
    public void SetMenuMap(string id)
    {
        if (id == menuMap && world != null) return;
        menuMap = id;
        Save.Set("map", Math.Max(0, MapDef.All.FindIndex(m => m.id == id))); Save.Flush();
        BuildWorld(Mission.Free(id), true);
    }

    public void Pause()
    {
        if (state != State.Playing) return;
        state = State.Paused;
        GetTree().Paused = true;
    }

    public void Resume() { state = State.Playing; GetTree().Paused = false; }
    public void ContinueAfterResult() { state = State.Playing; GetTree().Paused = false; }

    /// <summary>Direkt in eine Maschine der Mission setzen (Missionsstart, Tests).</summary>
    public void Select(int i)
    {
        if (Selectable.Count == 0) return;
        EnterVehicle(Selectable[Math.Clamp(i, 0, Selectable.Count - 1)]);
    }

    public void EnterVehicle(VehicleBase v)
    {
        if (v == null || !IsInstanceValid(v)) return;
        if (Active != null) { Active.isActive = false; Active.input = ControlInput.None; }
        driving = v;
        v.isActive = true;
        var p = Player;
        if (p != null) { p.SetDriving(true); p.GlobalPosition = v.EntryPoint(); }
        rig.SetTarget(v);
        SoundFX.I?.Play("clank", v.EntryPoint(), 0.25f);
    }

    public void ExitVehicle()
    {
        var v = Active; var p = Player;
        if (v == null || p == null) return;
        var ep = v.ExitPoint();
        v.isActive = false; v.input = ControlInput.None;
        driving = null;
        p.GlobalPosition = ep;
        p.Velocity = Vector3.Zero;
        p.yaw = v.CameraYaw(); p.pitch = -0.08f;
        p.SetDriving(false);
        rig.SetTarget(null);
        rig.player = p;
        SoundFX.I?.Play("clank", ep, 0.25f);
    }

    void UpdateMouseCapture()
    {
        bool want = state == State.Playing && Active == null && Player != null && !input.touchMode && !testing && DisplayServer.WindowIsFocused();
        var mode = want ? Input.MouseModeEnum.Captured : Input.MouseModeEnum.Visible;
        if (Input.MouseMode != mode) Input.MouseMode = mode;
    }

    public override void _Input(InputEvent e)
    {
        if (e is not InputEventKey k || !k.Pressed || k.Echo) return;
        if (k.Keycode == Key.F11 && !OS.HasFeature("mobile")) { SetFullscreen(DisplayServer.WindowGetMode() != DisplayServer.WindowMode.Fullscreen); return; }
        if (k.Keycode == Key.F12) { Screenshot(); return; }
        if (state == State.Playing || state == State.Result)
        {
            if (k.Keycode == Key.C) rig.Cycle();
            else if (k.Keycode == Key.Escape) { if (state == State.Result) ContinueAfterResult(); else Pause(); }
            else if (k.Keycode == Key.F1) ui.showHelp = !ui.showHelp;
            else if (k.Keycode == Key.R && Active != null && Active.tipped) Active.Recover();
        }
        else if (k.Keycode == Key.Escape)
        {
            if (state == State.Paused) Resume();
            else if (state == State.Options) state = State.Menu;
        }
    }

    public void Screenshot(string path = null)
    {
        var img = GetViewport().GetTexture().GetImage();
        if (path == null)
        {
            DirAccess.MakeDirRecursiveAbsolute("user://Bildschirmfotos");
            path = $"user://Bildschirmfotos/bau-sandbox-{DateTime.Now:yyyyMMdd-HHmmss}.png";
            Hud.Toast("Bildschirmfoto gespeichert: " + ProjectSettings.GlobalizePath(path), ToastKind.Ok);
        }
        img.SavePng(path);
    }

    public override void _Process(double delta)
    {
        float dt = (float)delta;
        input.Poll(dt);
        if (forcedInput != null) input.state = forcedInput.Value;
        if (state == State.Playing || state == State.Result)
        {
            var v = Active;
            var pl = Player;
            if (v != null)
            {
                v.input = input.state;
                var c = v.Controls();
                if (input.actionPressed && c.buttons.Count > 0) v.OnButton(c.buttons[0].id);
                if (input.action2Pressed && c.buttons.Count > 1) v.OnButton(c.buttons[1].id);
                if (input.exitPressed && state == State.Playing) ExitVehicle();
            }
            else if (pl != null)
            {
                pl.Tick(dt, input, state == State.Playing);
                if (state == State.Playing)
                {
                    if (input.exitPressed) { if (pl.nearVehicle != null) EnterVehicle(pl.nearVehicle); else if (pl.nearVan != null) pl.Interact(); }
                    else if (input.interactPressed) { if (pl.nearVan != null) pl.Interact(); else if (pl.nearVehicle != null) EnterVehicle(pl.nearVehicle); }
                }
            }
            if (run != null && state == State.Playing)
            {
                if (!run.done) run.time += dt;
                checkT -= dt;
                if (checkT <= 0)
                {
                    checkT = 0.5f;
                    foreach (var veh in world.vehicles)
                        if (IsInstanceValid(veh) && veh.tipped && !run.m.sandbox && !run.penaltyNotes.Contains(veh.shortName + " umgekippt")) run.Penalty(veh.shortName + " umgekippt");
                    run.m.check(world, run);
                    if (run.done && !resultShown && !run.m.sandbox)
                    {
                        resultShown = true;
                        run.stars = run.m.Stars(run);
                        run.m.SaveResult(run);
                        SoundFX.I?.PlayUI("success", 0.8f);
                        state = State.Result;
                    }
                }
            }
        }
        UpdateMouseCapture();
        rig.Tick(dt, state == State.Playing || state == State.Result ? input : null);
    }
}
