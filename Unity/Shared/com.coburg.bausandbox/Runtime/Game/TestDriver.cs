using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace BauSandbox
{
    /// <summary>
    /// Automatischer Testlauf (nur per Befehlszeile: -bstest name -bsout ordner [-bsquality n]).
    /// Fährt Maschinen per Skript, protokolliert Messwerte und speichert Bildschirmfotos. Für Entwicklung und Abnahme.
    /// </summary>
    public class TestDriver : MonoBehaviour
    {
        public Game game;
        public string[] args;
        string testName = "menu", outDir = "test";
        int tick, stepTick, step;
        readonly List<Step> steps = new List<Step>();
        bool started;
        float frameTime; int frames;

        class Step
        {
            public string label;
            public int ticks;
            public ControlInput inp;
            public Action begin;
            public Func<ControlInput> auto;
            public Func<bool> until;
            public string shot;
        }

        World W => game.world;

        void Start()
        {
            for (int i = 0; i < args.Length - 1; i++)
            {
                if (args[i] == "-bstest") testName = args[i + 1];
                if (args[i] == "-bsout") outDir = args[i + 1];
                if (args[i] == "-bsquality") QualitySettings.SetQualityLevel(int.Parse(args[i + 1]), true);
            }
            Directory.CreateDirectory(outDir);
            Log($"Test '{testName}' startet, Grafik {QualitySettings.names[QualitySettings.GetQualityLevel()]}, {SystemInfo.graphicsDeviceName} ({SystemInfo.graphicsDeviceType})");
            Setup();
        }

        void Log(string s) => Debug.Log($"[TEST t={tick / 100f:0.00}s] {s}");

        void Add(string label, int ticks, ControlInput inp = default, Action begin = null, string shot = null, Func<ControlInput> auto = null, Func<bool> until = null)
            => steps.Add(new Step { label = label, ticks = ticks, inp = inp, begin = begin, shot = shot, auto = auto, until = until });

        static ControlInput In(float lx = 0, float ly = 0, float rx = 0, float ry = 0) => new ControlInput { lx = lx, ly = ly, rx = rx, ry = ry };

        static Mission M(string id) => Mission.All.Find(m => m.id == id);

        void Setup()
        {
            switch (testName)
            {
                case "menu":
                    game.ShowMenu();
                    Add("Menü", 300, shot: "menu");
                    break;
                case "dig":
                    game.StartMission(M("m1"));
                    Add("Setzen", 100, shot: "dig_start");
                    Add("Ausholen", 160, In(0, 1, 1, 1));
                    Add("Absenken", 220, In(0, 0, 0.3f, -1), until: () => W.excavator.tool.resist > 0.1f);
                    Add("Graben", 320, In(0, -1, -0.7f, -0.25f), shot: "dig_cut");
                    Add("Ankippen", 120, In(0, -0.3f, -1, 0.3f));
                    Add("Heben", 360, In(0, 0.2f, -0.2f, 1), shot: "dig_lift");
                    Add("Schwenken", 260, In(1, 0, 0, 0.2f));
                    Add("Auskippen", 200, In(0, 0.3f, 1, 0), shot: "dig_dump");
                    Add("Warten", 300, shot: "dig_after");
                    break;
                case "truck":
                    game.StartMission(M("m2"));
                    Add("Kipper wählen", 60, begin: () => game.Select(1), shot: "truck_start");
                    Add("Gas", 700, In(0, 1));
                    Add("Lenken", 300, In(1, 0.6f), shot: "truck_drive");
                    Add("Bremsen", 300, In(0, -1));
                    Add("Mulde", 400, In(0, 0, 0, 1), shot: "truck_bed");
                    break;
                case "crane":
                    game.StartMission(M("m6"));
                    CraneSteps();
                    break;
                case "wreck":
                    game.StartMission(M("m8"));
                    Add("Setzen", 60, shot: "wreck_start");
                    Add("Fahrmodus", 1, begin: () => W.wrecker.OnButton("mode"));
                    Add("Anfahren", 1500, In(0, 1), until: () => Flat(W.wrecker.transform.position - new Vector3(Layout.House.x, 0, Layout.House.y)).magnitude < 15f);
                    Add("Anhalten", 150, In(0, -0.3f));
                    Add("Arbeitsmodus", 1, begin: () => W.wrecker.OnButton("mode"));
                    Add("Ausleger ab", 120, In(0, 1, 0, 0));
                    Add("Aufschaukeln", 1800, auto: WreckPump, shot: "wreck_swing");
                    Add("Weiter", 1500, auto: WreckPump, shot: "wreck_end");
                    break;
                case "free":
                    game.StartMission(Mission.All[Mission.All.Count - 1]);
                    Add("Setzen", 150, shot: "free_bagger");
                    string[] names = { "radlader", "raupe", "kipper", "mischer", "kran", "birne" };
                    for (int i = 1; i < 7; i++) { int ii = i; Add("Wahl " + i, 120, begin: () => game.Select(ii), shot: "free_" + names[i - 1]); }
                    Add("Kabine", 80, begin: () => { game.Select(0); game.rig.Cycle(); }, shot: "free_cabin");
                    break;
            }
        }

        static Vector3 Flat(Vector3 v) { v.y = 0; return v; }

        // ---------------- Abrissbirne: Aufschaukeln ----------------
        float WreckErr()
        {
            var w = W.wrecker;
            float tgt = Mathf.Atan2(Layout.House.x - w.transform.position.x, Layout.House.y - w.transform.position.z) * Mathf.Rad2Deg;
            return Mathf.DeltaAngle(w.CameraYaw(), tgt);
        }
        ControlInput WreckPump()
        {
            var w = W.wrecker;
            var right = Quaternion.Euler(0, w.CameraYaw(), 0) * Vector3.right;
            float vLat = Vector3.Dot(w.ball.velocity, right);
            float err = WreckErr();
            float cmd = -Mathf.Sign(vLat);
            if (Mathf.Abs(err) > 25f) cmd = Mathf.Sign(err);
            return In(cmd);
        }

        // ---------------- Kran-Autopilot ----------------
        Element el;
        void CraneSteps()
        {
            Add("Warten", 4000, until: () => Buildings.I && Buildings.I.elements.Exists(e => e && e.state == "stored"));
            Add("Ansicht", 60, shot: "crane_start");
            Add("Teil wählen", 1, begin: () =>
            {
                el = Buildings.I.elements.Find(e => e && e.state == "stored" && e.def.tier == 0);
                Log(el ? $"Fertigteil {el.def.name} {U.Fmt(el.MassT)} t bei {el.transform.position}" : "kein Fertigteil!");
            });
            Add("Hinfahren", 4000, auto: () => CraneGo(el.LiftPointWorld, el.LiftPointWorld.y + 4f), until: () => CraneAt(el.LiftPointWorld, 0.5f));
            Add("Absenken", 3000, auto: () => CraneGo(el.LiftPointWorld, el.LiftPointWorld.y + 0.6f), until: () => W.crane.hook.position.y - el.LiftPointWorld.y < 0.9f && CraneAt(el.LiftPointWorld, 0.6f), shot: "crane_lower");
            Add("Einhängen", 30, begin: () => { W.crane.OnButton("hook"); Log("Last: " + (W.crane.load != null)); });
            Add("Anheben", 1500, auto: () => CraneGo(null, el.def.target.y + el.def.size.y + 4.5f, true), until: () => el.transform.position.y > el.def.target.y + 3.5f);
            Add("Zum Ziel", 6000, auto: () => CraneGo(el.def.target, el.def.target.y + el.def.size.y + 4.5f, true),
                until: () => CraneAt(el.def.target, 0.35f) && Flat(el.GetComponent<Rigidbody>().velocity).magnitude < 0.15f, shot: "crane_move");
            Add("Ablassen", 3000, auto: () => CraneGo(el.def.target, el.def.target.y + el.def.size.y + 0.25f, true), until: () => el.site.CanPlace(el), shot: "crane_set");
            Add("Ausklinken", 80, begin: () => { W.crane.OnButton("hook"); Log($"Montiert: {el.site.placed.Count}"); }, shot: "crane_done");
        }

        bool CraneAt(Vector3 p, float tol)
        {
            var t = W.crane.TrolleyWorld();
            return new Vector2(t.x - p.x, t.z - p.z).magnitude < tol;
        }

        /// <summary>Regelt Drehwerk, Katze und Hubwerk: Katze über p, Haken (bzw. Anschlagpunkt der Last) auf Höhe y.</summary>
        ControlInput CraneGo(Vector3? p, float y, bool withLoad = false)
        {
            var c = W.crane;
            var b = c.transform.position;
            var inp = new ControlInput();
            if (p.HasValue)
            {
                var q = p.Value;
                float ang = Mathf.Atan2(q.x - b.x, q.z - b.z);
                float rad = new Vector2(q.x - b.x, q.z - b.z).magnitude;
                float aErr = Mathf.DeltaAngle(c.slew * Mathf.Rad2Deg, ang * Mathf.Rad2Deg) * Mathf.Deg2Rad;
                float stopA = c.slewV * Mathf.Abs(c.slewV) / (2 * 0.045f);
                inp.lx = Mathf.Clamp((aErr - stopA) * 6f, -1, 1);
                float stopR = c.rV * Mathf.Abs(c.rV) / (2 * 0.6f);
                inp.ly = Mathf.Clamp((rad - c.r - stopR) * 1.5f, -1, 1);
            }
            float cur = withLoad && c.load ? c.load.LiftPointWorld.y : c.hook.position.y;
            float stopL = c.LV * Mathf.Abs(c.LV) / (2 * 1.5f);
            inp.ry = Mathf.Clamp((y - cur + stopL) * 0.8f, -1, 1);
            return inp;
        }

        void FixedUpdate()
        {
            if (game.state == Game.State.Loading) return;
            if (!started) { started = true; tick = 0; step = 0; stepTick = 0; if (steps.Count > 0) Begin(steps[0]); }
            tick++;
            if (step >= steps.Count) { if (tick > 2) Finish(); return; }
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

        void Update() { frameTime += Time.unscaledDeltaTime; frames++; }

        void Begin(Step s) { Log("→ " + s.label); s.begin?.Invoke(); }

        void Report()
        {
            var v = game.Active;
            string extra = "";
            if (W)
            {
                if (v is Excavator ex) extra = $"Löffel {U.Fmt(ex.tool.load, 2)} m³, Widerstand {U.Fmt(ex.tool.resist, 2)}";
                else if (v is DumpTruck dt) extra = $"Ladung {U.Fmt(dt.cargo, 2)} m³";
                else if (v is TowerCrane tc) extra = $"r {U.Fmt(tc.r)} slew {U.Fmt(tc.slew, 2)} L {U.Fmt(tc.L)} Haken {tc.hook.position} Last {(tc.load ? tc.load.transform.position.ToString() : "-")}";
                else if (v is WreckingCrane wc) extra = $"Birne {U.Fmt(wc.ball.velocity.magnitude)} m/s, Haus {W.oldHouse?.alive}/{W.oldHouse?.total}";
            }
            float fps = frames > 0 ? frames / Mathf.Max(1e-6f, frameTime) : 0;
            frames = 0; frameTime = 0;
            if (v) Log($"{v.shortName} pos {v.transform.position} v {U.Fmt(v.SpeedKmh)} km/h kipp {U.Fmt(v.stability, 2)} | {extra} | {fps:0.0} fps | {game.run?.status}");
        }

        void Shot(string n)
        {
            string path = Path.Combine(outDir, n + ".png");
            ScreenCapture.CaptureScreenshot(path);
            Log("Bild " + path);
        }

        void Finish()
        {
            Report();
            Log("Test fertig: " + (game.run != null ? $"{game.run.status}, Fortschritt {Mathf.RoundToInt(game.run.progress * 100)} %" : ""));
            enabled = false;
            Invoke(nameof(Quit), 1.5f);
        }

        void Quit() => Application.Quit();
    }
}
