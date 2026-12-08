// Bau-Sandbox (Unity/WebGL): Startpunkt. Baut Kamera, Licht und Welt auf und führt die Spielschleife.
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Bau
{
    public class Game : MonoBehaviour
    {
        public static Game I;
        public Camera cam;
        public Light sunLight;
        public static readonly Vector3 SunDir = new Vector3(0.45f, 0.6f, 0.35f).normalized; // Browser-Raum

        void Awake() => Init();

        public void Init()
        {
            I = this;
            Application.targetFrameRate = -1;
            // Grafikstufe aus der Adresse (?q=mittel), gesetzt von der Seite
            var url = Application.absoluteURL ?? "";
            foreach (var qn in new[] { "hoch", "mittel", "niedrig" }) if (url.Contains("q=" + qn)) quality = qn;
            SetupRendering();
            SetupNatur();
        }

        void SetupRendering()
        {
            var cgo = new GameObject("Kamera");
            cam = cgo.AddComponent<Camera>();
            cam.fieldOfView = 55;
            cam.nearClipPlane = 0.1f;
            cam.farClipPlane = 1600;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = U.Srgb(0xa9c8ea);
            var cd = cgo.AddComponent<UniversalAdditionalCameraData>();
            cd.renderPostProcessing = false; // Tonwerte und Nebel rechnen die eigenen Shader
            cam.allowHDR = false;
            cd.antialiasing = AntialiasingMode.None;

            var lgo = new GameObject("Sonne");
            sunLight = lgo.AddComponent<Light>();
            sunLight.type = LightType.Directional;
            sunLight.shadows = LightShadows.Soft;
            sunLight.shadowStrength = 1;
            sunLight.intensity = 1;
            lgo.transform.rotation = Quaternion.LookRotation(-Th.P(SunDir));
            RenderSettings.sun = sunLight;
            RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = Color.black;
            RenderSettings.fog = false; // Nebel rechnen die eigenen Shader (wie three.js nach den Tonwerten)
            // Licht wie in der Browser-Fassung (lineare Farbe × Stärke)
            Shader.SetGlobalVector("_BauSky", (Vector4)(U.Col(0xcfe3ff) * 0.62f));
            Shader.SetGlobalVector("_BauGround", (Vector4)(U.Col(0x6b5a40) * 0.62f));
            Shader.SetGlobalVector("_BauSun", (Vector4)(U.Col(0xfff0d8) * 1.25f));

            SetFog(70, 290);
            Shader.SetGlobalVector("_BauSunDir", SunDir);

            // Himmel: Kugel um die Kamera, im Shader ans Ende des Tiefenbereichs gelegt
            var skyMesh = Geo.Sphere(1, 24, 12).ToMesh("Himmel");
            skyMesh.bounds = new Bounds(Vector3.zero, Vector3.one * 1e5f); // nie wegschneiden
            var skyMat = new Material(Resources.Load<Shader>("Shaders/Sky"));
            skyMat.SetVector("_Top", (Vector4)U.Srgb(0x5f93d3));
            skyMat.SetVector("_Mid", (Vector4)U.Srgb(0xa9c8ea));
            skyMat.SetVector("_Bot", (Vector4)U.Srgb(0xdfe6e8));
            Mats.Obj("Himmel", skyMesh, skyMat, transform, false, false);
        }

        // Nebel wie three.js: Farbe col(0xd3dde3) wird dort als Ausgabewert benutzt, Verlauf smoothstep(Anfang, Ende)
        public static void SetFog(float near, float far)
        {
            var fc = U.Col(0xd3dde3);
            Shader.SetGlobalVector("_BauFogColor", new Vector4(fc.r, fc.g, fc.b, 1));
            Shader.SetGlobalVector("_BauFogRange", new Vector4(near, far, 1.05f, 1));
        }

        public Terrain terrain;
        public Water water;
        public Nature nature;
        public GrassField grass;
        public PlantField plants;
        public RubbleField rubble;
        public Walker walker;
        float introT, clock;
        bool started, onFoot;
        string quality = "hoch";

        // Natur-Karte: 256 × 256 m Gelände mit Bergen, Straße, Flüssen und Wald
        void SetupNatur()
        {
            float t0 = Time.realtimeSinceStartup;
            terrain = new Terrain(256, 0.25f);
            terrain.Generate(NaturGen.Gen);
            Debug.Log($"Natur-Gelände erzeugt in {(Time.realtimeSinceStartup - t0):F2} s");
            NaturScenery.Build(transform);
            t0 = Time.realtimeSinceStartup;
            water = new Water(terrain, transform);
            Debug.Log($"Wasser vorberechnet in {(Time.realtimeSinceStartup - t0):F2} s");
            t0 = Time.realtimeSinceStartup;
            nature = new Nature(terrain, water);
            Debug.Log($"{nature.trees.Count} Bäume, {nature.rocks.Count} Findlinge in {(Time.realtimeSinceStartup - t0):F2} s");
            walker = new Walker(this);
            SetupGround();
            PlaceIntro(0);
        }

        // Gras, Pflanzen und loses Material rund um die Kamera (Grafikstufe wie in der Browser-Fassung)
        void SetupGround()
        {
            if (quality == "niedrig") return;
            bool hi = quality == "hoch";
            grass = hi ? new GrassField(terrain, water) : new GrassField(terrain, water, 17, 0.5f, 0.62f, 3600);
            plants = new PlantField(terrain, water, nature, hi ? 1 : 0.7f);
            rubble = hi ? new RubbleField(terrain, water) : new RubbleField(terrain, water, 13, 3300, 3000);
        }

        // ---------- Welt-Abfragen ----------
        public float GroundHeight(float x, float z, float maxY = 1e9f) => terrain.Height(x, z);

        // Fußgänger gegen Bäume, Steine und den Kartenrand
        public bool WalkerBlocked(float x, float z, float r, float y)
        {
            if (!terrain.Inside(x, z, 1.0f)) return true;
            if (nature != null && nature.WalkerBlocked(x, z, r)) return true;
            return false;
        }

        // ---------- Spielablauf ----------
        void StartGame()
        {
            if (started) return;
            started = true;
            // ohne Maschinen (kommen als Nächstes): zu Fuß neben dem Startplatz beginnen
            var a = NaturGen.STARTS[0];
            float sx = (float)a[0], sz = (float)a[1];
            float bx = sx + 3.2f, bz = sz - 2.5f;
            foreach (var (ox, oz) in new[] { (3.2f, -2.5f), (4.5f, 0f), (0f, 4.5f), (-4.5f, 0f), (0f, -4.5f), (6f, 6f) })
                if (walker.CanStand(sx + ox, sz + oz)) { bx = sx + ox; bz = sz + oz; break; }
            walker.Place(bx, bz, Mathf.Atan2(6 - bx, 2 - bz));
            walker.active = true;
            onFoot = true;
            cs.mode = "cab";
            cs.dist = 5.5f; cs.pitch = 0.3f; cs.yawOff = 0; cs.lookYaw = cs.lookPitch = 0; cs.init = false;
            BauUI.Send("started");
            SendFoot();
            BauUI.Toast("Zu Fuß (Ego-Sicht): Linker Stick laufen und seitwärts gehen (ganz nach vorn = rennen), rechter Stick oder Wischen = umschauen. „Springen“ und an einer Maschine „Einsteigen“.");
        }

        void SendFoot()
        {
            bool near = onFoot && walker.near != null && walker.near.Value.d < Walker.ENTER_D;
            BauUI.SendIfChanged("foot", "{\"label\":" + BauUI.Q(onFoot ? "Einsteigen" : "Aussteigen") + ",\"off\":" + (onFoot && !near ? "true" : "false") + ",\"hl\":" + (near ? "true" : "false") + "}");
            BauUI.SendIfChanged("camlabel", onFoot ? "Ego" : cs.mode == "follow" ? "Verfolgen" : cs.mode == "cab" ? "Kabine" : "Frei");
        }

        void HandleEvents()
        {
            foreach (var e in BauUI.Events())
            {
                int c = e.IndexOf(':');
                string k = c < 0 ? e : e.Substring(0, c), arg = c < 0 ? "" : e.Substring(c + 1);
                switch (k)
                {
                    case "start": StartGame(); break;
                    case "btn": PressButton(arg); break;
                    case "foot": ToggleFoot(); break;
                    case "cam":
                        if (onFoot) BauUI.Toast("Zu Fuß siehst du immer aus deinen eigenen Augen. Steig ein, um die Kamera zu wechseln.");
                        break;
                    case "key": OnKey(arg); break;
                    case "camo": SetCamOverride(arg); break;
                }
            }
        }

        void OnKey(string code)
        {
            if (!started) return;
            if (code == "KeyF") ToggleFoot();
            int bi = code == "Space" || code == "KeyE" ? 0 : code == "KeyQ" ? 1 : -1;
            if (bi >= 0 && onFoot)
            {
                var ctl = walker.GetControls();
                if (bi < ctl.buttons.Count) PressButton(ctl.buttons[bi].id);
            }
            if (code == "KeyC") BauUI.Send("click", "btnCam");
        }

        void PressButton(string id)
        {
            if (onFoot) walker.OnButton(id);
        }

        void ToggleFoot()
        {
            if (!started) return;
            if (onFoot) BauUI.Toast("Geh näher an eine Maschine heran, um einzusteigen.", "warn");
        }

        // Testansicht: feste Kamera (Browser-Raum) wie window.__camOverride in der Browser-Fassung
        bool camOverride;
        Vector3 coP, coL;
        void SetCamOverride(string arg)
        {
            var v = arg.Split(',');
            if (v.Length < 6) { camOverride = false; return; }
            float F(int i) => float.Parse(v[i], System.Globalization.CultureInfo.InvariantCulture);
            coP = new Vector3(F(0), F(1), F(2)); coL = new Vector3(F(3), F(4), F(5));
            camOverride = true;
        }

        // ---------- Kamera (Port von updateCamera) ----------
        class CamState
        {
            public string mode = "follow";
            public float yawOff, pitch = 0.42f, dist = 14, yawCur, idle, lookYaw, lookPitch;
            public Vector3 tgt;
            public bool init;
        }
        readonly CamState cs = new CamState();

        void LookAt(Vector3 p3, Vector3 t3)
        {
            cam.transform.position = Th.P(p3);
            var d = Th.P(t3) - cam.transform.position;
            if (d.sqrMagnitude > 1e-8f) cam.transform.rotation = Quaternion.LookRotation(d);
        }

        // Vorspann: langsame Kamerafahrt über die Karte (wie die Browser-Fassung)
        void PlaceIntro(float dt)
        {
            introT += dt;
            float a = introT * 0.05f + 3.6f;
            LookAt(new Vector3(6 + Mathf.Sin(a) * 62, 30, 2 + Mathf.Cos(a) * 62), new Vector3(6, 0, 2));
        }

        void UpdateCamera(float dt)
        {
            var o = BauUI.orbit;
            var inp = BauUI.inp;
            if (onFoot)
            {
                // Ego-Sicht: Umdrehen dreht den Körper mit, so geht „vor“ immer in Blickrichtung
                walker.yaw -= inp.rx * 2.6f * dt;
                cs.lookYaw = 0;
                cs.lookPitch = U.Clamp(cs.lookPitch + inp.ry * 1.7f * dt, -1.25f, 1.1f);
                walker.root.SetActive(camOverride);
            }
            if (camOverride) { cam.nearClipPlane = 0.1f; LookAt(coP, coL); return; }
            if (!started) { PlaceIntro(dt); return; }
            if (onFoot)
            {
                walker.yaw -= o.dx * 0.0045f;
                cs.lookPitch = U.Clamp(cs.lookPitch - o.dy * 0.004f, -1.2f, 1.0f);
                walker.Cabin(out var eye, out var look);
                cs.tgt = walker.CameraTarget(); // Gras, Brocken und Schatten folgen auch in der Ego-Sicht
                float yaw = Mathf.Atan2(look.x, look.z) + cs.lookYaw;
                float pitch = Mathf.Asin(U.Clamp(look.y, -1, 1)) + cs.lookPitch;
                var t = new Vector3(Mathf.Sin(yaw) * Mathf.Cos(pitch), Mathf.Sin(pitch), Mathf.Cos(yaw) * Mathf.Cos(pitch)) + eye;
                cam.nearClipPlane = 0.05f;
                LookAt(eye, t);
            }
        }

        void UpdateUI(float dt)
        {
            if (!started) return;
            uiT -= dt;
            if (onFoot)
            {
                BauUI.SendIfChanged("controls", walker.GetControls().Json());
                if (uiT <= 0) { uiT = 0.15f; BauUI.SendIfChanged("hud", Hud.Json(walker.HudRows())); }
            }
            SendFoot();
        }
        float uiT;

        void Update() => Step(Mathf.Min(Time.deltaTime, 0.1f));

        public void Step(float dt)
        {
            BauUI.Poll();
            HandleEvents();
            int steps = Mathf.Min(3, Mathf.CeilToInt(dt / 0.034f));
            for (int s = 0; s < steps; s++) terrain.Relax(s == steps - 1 ? 2 : 1);
            if (started && onFoot) walker.Update(dt, BauUI.inp);
            // Maschinen und der Fußgänger drücken Gras und Pflanzen flach
            Veg.Feet.Clear();
            if (onFoot) Veg.Feet.Add(walker.Footprint());
            var cam3 = cam.transform.GetPos();
            clock += dt;
            Shader.SetGlobalFloat("_BauTime", clock);
            if (water != null) water.Update(dt, cam3);
            if (nature != null) nature.Update(dt);
            terrain.UpdateCollapse(dt);
            terrain.ProcessZones(dt);
            terrain.Flush();
            UpdateCamera(dt);
            var c3 = cam.transform.GetPos();
            // Bewuchs um den Spieler, im Vorspann um die Kamera
            var center = started && !camOverride ? cs.tgt : c3;
            terrain.UpdateLod(c3);
            if (nature != null) { nature.UpdateLod(c3); nature.Draw(); }
            if (grass != null) { grass.Update(dt, center); grass.Draw(); }
            if (plants != null) { plants.Update(dt, center); plants.Draw(); }
            if (rubble != null) { rubble.Update(dt, center); rubble.Draw(); }
            UpdateUI(dt);
        }

        void Start()
        {
            // Tastatur nicht von Unity abfangen lassen: die Seite verarbeitet sie (wie die Browser-Fassung)
#if UNITY_WEBGL && !UNITY_EDITOR
            WebGLInput.captureAllKeyboardInput = false;
#endif
            BauUI.Send("ready");
        }
    }
}
