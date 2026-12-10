// Bau-Sandbox (Unity/WebGL): Startpunkt. Baut Kamera, Licht und Welt auf und führt die Spielschleife.
using System;
using System.Collections.Generic;
using System.IO;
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
            // Grafikstufe von der Seite (Touch-Geräte: „mittel“), sonst aus der Adresse (?q=mittel)
            var url = Application.absoluteURL ?? "";
            foreach (var qn in new[] { "hoch", "mittel", "niedrig" }) if (url.Contains("q=" + qn)) quality = qn;
            var pq = BauUI.Quality();
            if (pq == "hoch" || pq == "mittel" || pq == "niedrig") quality = pq;
            SetupRendering();
            ApplyQuality();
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
            // Spiegelungen: derselbe Verlauf wie der Himmel, etwas dunkler; Boden grünbraun (w = Stärke)
            const float env = 0.6f;
            var et = U.Col(0x5f93d3) * env; et.a = 1;
            Shader.SetGlobalVector("_BauEnvTop", (Vector4)et);
            Shader.SetGlobalVector("_BauEnvMid", (Vector4)(U.Col(0xa9c8ea) * env));
            Shader.SetGlobalVector("_BauEnvBot", (Vector4)(U.Col(0xdfe6e8) * env));
            Shader.SetGlobalVector("_BauEnvGround", (Vector4)(U.Col(0x5b5a3c) * env * 0.55f));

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

        // Grafikstufe: Kantenglättung, Schatten und Auflösung. Touch-Geräte (iPhone) starten auf „mittel“,
        // „niedrig“ schaltet Schatten und Bewuchs ab (wie in der Browser-Fassung).
        void ApplyQuality()
        {
            var rp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            resMax = 1; resMin = quality == "hoch" ? 0.85f : quality == "mittel" ? 0.7f : 0.6f;
            resScale = resMax;
            if (rp == null || Application.isEditor) return; // die Projektdatei nicht verändern
            rp.renderScale = resScale;
            if (quality == "mittel")
            {
                rp.msaaSampleCount = 2;
                rp.mainLightShadowmapResolution = 1024;
                rp.shadowDistance = 100;
                rp.shadowCascadeCount = 2;
                rp.cascade2Split = 0.3f;
                sunLight.shadows = LightShadows.Hard;
            }
            else if (quality == "niedrig")
            {
                rp.msaaSampleCount = 1;
                rp.mainLightShadowmapResolution = 1024;
                rp.shadowDistance = 60;
                rp.shadowCascadeCount = 2;
                rp.cascade2Split = 0.3f;
                sunLight.shadows = LightShadows.None;
            }
        }

        // Auflösung nach der Bildrate nachführen: dauerhaft unter etwa 40 Bildern/s eine Stufe kleiner,
        // läuft es länger flüssig, wieder größer (wenig Wechsel, weil jeder Wechsel kurz ruckelt)
        float resScale = 1, resMin = 0.7f, resMax = 1, frameAvg = 1 / 60f, slowT, fastT;
        bool lowHint;
        void AdaptResolution()
        {
            if (Application.isEditor) return;
            float raw = Time.unscaledDeltaTime;
            if (raw <= 0 || raw > 0.5f) return; // Tab im Hintergrund, Ladepausen
            frameAvg += (raw - frameAvg) * 0.05f;
            if (frameAvg > 1 / 40f) { slowT += raw; fastT = 0; }
            else if (frameAvg < 1 / 54f) { fastT += raw; slowT = 0; }
            else { slowT = 0; fastT = 0; }
            float next = resScale;
            // schon kleinste Auflösung und weiter langsam: einmal auf „niedrig“ hinweisen
            if (slowT > 10 && resScale <= resMin + 0.01f && quality != "niedrig" && !lowHint && started)
            {
                lowHint = true;
                BauUI.Toast("Ruckelt es? Im Menü die Grafik auf „niedrig“ stellen.");
            }
            if (slowT > 2 && resScale > resMin + 0.01f) next = Mathf.Max(resMin, resScale - 0.1f);
            else if (fastT > 6 && resScale < resMax - 0.01f) next = Mathf.Min(resMax, resScale + 0.05f);
            if (next == resScale) return;
            resScale = next; slowT = 0; fastT = 0;
            if (GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset rp) rp.renderScale = resScale;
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
        // Einstellungen aus dem Menü der Seite
        public static bool ISO = false, DIG_SIMPLE = true;
        // Maschinen, Auffänger (Mulden), Erdkrümel, Brocken, Staub/Abgas, Reifen- und Kettenspuren
        public readonly List<Vehicle> vehicles = new List<Vehicle>();
        public readonly List<ICatcher> catchers = new List<ICatcher>();
        public SoilParticles soil;
        public Clods clods;
        public readonly MudFlows mud = new MudFlows();
        public Effects effects;
        public TrackMarks tracks;
        int activeIdx;
        readonly HashSet<string> shownHelp = new HashSet<string>();
        static readonly Dictionary<string, float> DEF_DIST = new Dictionary<string, float>
        {
            ["Zu Fuß"] = 5.5f, ["Bagger"] = 13, ["Radlader"] = 13, ["Raupe"] = 12, ["Kipper"] = 15, ["Dumper"] = 16, ["Mischer"] = 15, ["Bus"] = 22,
        };
        static readonly Dictionary<string, string> HELP_NAT = new Dictionary<string, string>
        {
            ["Bagger"] = "Bagger: Mit dem Löffel gegen einen Stamm drücken – je höher, desto mehr Hebel. Oder die Wurzeln freigraben, dann kippt der Baum von selbst. Ufer und Flussbett lassen sich abgraben.",
            ["Radlader"] = "Radlader: Gegen einen Baum fahren und dagegen drücken, bis er umkippt. Liegende Stämme und Findlinge schiebst du einfach weg.",
            ["Kipper"] = "Kipper: Neben den Bagger oder Radlader stellen und beladen lassen, dann Mulde hoch und abkippen – z. B. Kies in den Bach für eine Furt. Voll beladen sinkt er im Matsch ein.",
            ["Bus"] = "Linienbus Crossway LE: Links = Gas/Bremse und Lenken, Automatik schaltet selbst. „Türen auf/zu“ nur im Stand – mit offenen Türen hält die Haltestellenbremse den Bus. Kamera „Kabine“ = Fahrerplatz.",
            ["Dumper"] = "Dumper: Knicklenker mit sechs großen Geländereifen – kommt durch Matsch und Furten, wo der Kipper stecken bleibt. 15 m³ Mulde, rechts hoch/runter zum Kippen.",
        };
        const string HELP_FOOT = "Zu Fuß (Ego-Sicht): Linker Stick laufen und seitwärts gehen (ganz nach vorn = rennen), rechter Stick oder Wischen = umschauen. „Springen“ und an einer Maschine „Einsteigen“.";

        // Natur-Karte: 256 × 256 m Gelände mit Bergen, Straße, Flüssen und Wald
        void SetupNatur()
        {
            float t0 = Time.realtimeSinceStartup;
            terrain = new Terrain(256, 0.25f);
            terrain.Generate(NaturGen.Gen);
            terrain.SnapshotGen(); // Bezug für den Spielstand
            Debug.Log($"Natur-Gelände erzeugt in {(Time.realtimeSinceStartup - t0):F2} s");
            SetupEffects();
            NaturScenery.Build(transform);
            t0 = Time.realtimeSinceStartup;
            water = new Water(terrain, transform);
            Debug.Log($"Wasser vorberechnet in {(Time.realtimeSinceStartup - t0):F2} s");
            t0 = Time.realtimeSinceStartup;
            nature = new Nature(terrain, water);
            Debug.Log($"{nature.trees.Count} Bäume, {nature.rocks.Count} Findlinge in {(Time.realtimeSinceStartup - t0):F2} s");
            walker = new Walker(this);
            walker.onEnter = EnterNearest;
            // Maschinen an den Startplätzen: Bagger, Radlader, Kipper, Dumper, dazu der Bus an der Straße
            var S = NaturGen.STARTS;
            float X(int i) => (float)S[i][0]; float Z(int i) => (float)S[i][1]; float Yaw(int i) => (float)S[i][2];
            vehicles.Add(new Excavator(X(0), Z(0), Yaw(0)));
            vehicles.Add(new WheelLoader(X(1), Z(1), Yaw(1)));
            vehicles.Add(new DumpTruck(X(2), Z(2), Yaw(2)));
            vehicles.Add(new ArticulatedDumper(X(3), Z(3), Yaw(3)));
            // Bus unten an der Serpentinenstraße, in Fahrtrichtung bergauf
            var RP = NaturGen.ROAD.pts;
            int i0 = Mathf.Min(RP.Count - 1, 4), i1 = Mathf.Min(RP.Count - 1, i0 + 3);
            vehicles.Add(new CityBus((float)RP[i0][0], (float)RP[i0][1], Mathf.Atan2((float)(RP[i1][0] - RP[i0][0]), (float)(RP[i1][1] - RP[i0][1]))));
            foreach (var v in vehicles) { v.UpdateGround(0); v.Update(0.016f, null); }
            tracks = new TrackMarks(terrain);
            SetupGround();
            PlaceIntro(0);
        }

        // Staub, Abgas, Erdkrümel und Brocken; Rückmeldungen des Geländes daran anschließen
        void SetupEffects()
        {
            effects = new Effects();
            soil = new SoilParticles();
            clods = new Clods();
            Fx.dust = (x, y, z, n, hex, size) => effects.Dust(x, y, z, n, hex, size);
            Fx.clods = (x, y, z, vol, mat, dx, dz, sp) => clods.Burst(x, y, z, vol, mat, dx, dz, sp);
            Fx.toast = (text, kind) => BauUI.Toast(text, kind);
            // Einschläge, Druckluft, Aufsetzen …: die Seite spielt sie mit Web Audio (wie audio.js)
            Fx.shot = (name, vol, gap) => { if (started) BauUI.Send("shot", name + "|" + Vehicle.F(vol, 2) + "|" + Vehicle.F(gap, 2)); };
            // angespannte Wand rieselt an der Kante: Krümel und etwas Staub als Vorwarnung
            terrain.onCrumble = (x, y, z, dx, dz) =>
            {
                float l = U.Hypot(dx, dz); if (l == 0) l = 1;
                soil.Spawn(x + dx / l * 0.1f, y + 0.02f, z + dz / l * 0.1f, dx / l * 0.4f, 0.3f, dz / l * 0.4f, 0, MAT.SOIL, 0.05f);
                if (U.Rand() < 0.4f) effects.Dust(x, y, z, 1, 0x8a7458, 0.4f);
            };
            // Böschungsbruch: trockene Wand kippt als Scholle in die Grube und zerspringt, der Rest bröckelt nach;
            // eine nasse Wand zerfließt als Matschzunge
            terrain.onSlump = sl =>
            {
                if (sl.wet > 0.5f)
                {
                    mud.Start(sl.x + sl.dx * (sl.thick * 0.5f + 0.3f), sl.z + sl.dz * (sl.thick * 0.5f + 0.3f), sl.dx, sl.dz, sl.vol * 0.85f);
                    clods.Burst(sl.x, sl.y, sl.z, sl.vol * 0.15f, MAT.SOIL, sl.dx, sl.dz, 0.6f);
                    return;
                }
                float slab = sl.vol > 0.12f ? 0.6f : 0;
                if (slab > 0) clods.Slab(sl.x + sl.dx * 0.15f, sl.y, sl.z + sl.dz * 0.15f, sl.vol * slab, MAT.SOIL, sl.dx, sl.dz, sl.width, sl.height, sl.thick);
                clods.Burst(sl.x, sl.y, sl.z, sl.vol * (1 - slab), MAT.SOIL, sl.dx, sl.dz, 1.2f);
                effects.Dust(sl.x, sl.y, sl.z, Mathf.Min(3, 1 + Mathf.RoundToInt(sl.vol * 1.5f)), 0x8a7458, 0.8f);
                Fx.Shot("soil", Mathf.Min(0.9f, 0.35f + sl.vol * 0.4f), 0.2f);
            };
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

        // OBB-Überlappung (2D)
        static bool Obb(Box2 a, Box2 b)
        {
            float acx = Mathf.Cos(a.yaw), acz = -Mathf.Sin(a.yaw), afx = Mathf.Sin(a.yaw), afz = Mathf.Cos(a.yaw);
            float bcx = Mathf.Cos(b.yaw), bcz = -Mathf.Sin(b.yaw), bfx = Mathf.Sin(b.yaw), bfz = Mathf.Cos(b.yaw);
            float dx = b.x - a.x, dz = b.z - a.z;
            bool Sep(float ux, float uz)
            {
                float ra = Mathf.Abs(acx * ux + acz * uz) * a.hw + Mathf.Abs(afx * ux + afz * uz) * a.hl;
                float rb = Mathf.Abs(bcx * ux + bcz * uz) * b.hw + Mathf.Abs(bfx * ux + bfz * uz) * b.hl;
                return Mathf.Abs(dx * ux + dz * uz) > ra + rb;
            }
            return !(Sep(acx, acz) || Sep(afx, afz) || Sep(bcx, bcz) || Sep(bfx, bfz));
        }
        static Box2 B2(float x, float z, float hw, float hl, float yaw) => new Box2 { x = x, z = z, hw = hw, hl = hl, yaw = yaw };

        // Maschine gegen Kartenrand, andere Maschinen, Fußgänger, Bäume und Steine
        public bool VehicleBlocked(Vehicle v, float nx, float nz, float nyaw)
        {
            float off = v.colOff;
            float cx = nx + Mathf.Sin(nyaw) * off, cz = nz + Mathf.Cos(nyaw) * off;
            var me = B2(cx, cz, v.colHW, v.colHL, nyaw);
            float E = terrain.half - 1.2f;
            float ext = Mathf.Max(v.colHW, v.colHL) * 0.6f;
            var cur = v.Footprint();
            if (Mathf.Abs(cx) > E - ext || Mathf.Abs(cz) > E - ext)
            {
                // nur Bewegung blockieren, die nach außen führt
                if (Mathf.Abs(cx) > Mathf.Abs(cur.x) && Mathf.Abs(cx) > E - ext) return true;
                if (Mathf.Abs(cz) > Mathf.Abs(cur.z) && Mathf.Abs(cz) > E - ext) return true;
            }
            foreach (var o in vehicles)
            {
                if (o == v) continue;
                var f = o.Footprint();
                if (Obb(me, f) && !Obb(cur, f)) return true;
            }
            // Fußgänger: Maschinen halten an
            if (walker != null && walker.active)
            {
                var w = B2(walker.pos.x, walker.pos.z, walker.r, walker.r, 0);
                if (Obb(me, w) && !Obb(cur, w)) return true;
            }
            // Natur: stehende Bäume halten die Maschine auf (und werden umgedrückt), Stämme und Steine werden geschoben
            if (nature != null && nature.VehicleContact(v.mass + v.PayloadMass(), Mathf.Abs(v.speed), me, cur)) return true;
            return false;
        }

        // Fußgänger gegen Maschinen, Bäume, Steine und den Kartenrand
        public bool WalkerBlocked(float x, float z, float r, float y)
        {
            if (!terrain.Inside(x, z, 1.0f)) return true;
            var me = B2(x, z, r, r, 0);
            foreach (var o in vehicles) if (Obb(me, o.Footprint())) return true;
            if (nature != null && nature.WalkerBlocked(x, z, r)) return true;
            return false;
        }

        // Abstand eines Punkts zur Grundfläche einer Maschine
        static float DistToVehicle(float x, float z, Vehicle v)
        {
            var f = v.Footprint();
            float c = Mathf.Cos(v.yaw), s = Mathf.Sin(v.yaw);
            float dx = x - f.x, dz = z - f.z;
            float lx = dx * c - dz * s, lz = dx * s + dz * c;
            return U.Hypot(Mathf.Max(0, Mathf.Abs(lx) - f.hw), Mathf.Max(0, Mathf.Abs(lz) - f.hl));
        }

        // ---------- Spielablauf ----------
        void StartGame()
        {
            if (started) return;
            started = true;
            var sb = new System.Text.StringBuilder("[");
            for (int i = 0; i < vehicles.Count; i++) sb.Append(i > 0 ? "," : "").Append('[').Append(BauUI.Q(vehicles[i].shortName)).Append(',').Append(BauUI.Q(vehicles[i].name)).Append(']');
            BauUI.Send("vehicles", sb.Append(']').ToString());
            BauUI.Send("started");
            Select(activeIdx);
        }

        Vehicle ActiveVehicle => onFoot || vehicles.Count == 0 ? null : vehicles[activeIdx];

        // Maschine wählen (Leiste, Zifferntaste, Einsteigen)
        void Select(int i)
        {
            if (i < 0 || i >= vehicles.Count) return;
            if (onFoot)
            {
                onFoot = false;
                walker.active = false;
                walker.root.SetActive(false);
                cs.mode = cs.prevMode ?? "follow";
            }
            vehicles[activeIdx].active = false;
            activeIdx = i;
            var v = vehicles[i];
            v.active = true;
            cs.dist = DEF_DIST.TryGetValue(v.shortName, out var dd) ? dd : 14;
            cs.pitch = 0.42f;
            cs.yawOff = 0;
            cs.lookYaw = cs.lookPitch = 0;
            cs.init = false;
            BauUI.Send("active", i.ToString());
            SendFoot();
            if (shownHelp.Add(v.shortName) && HELP_NAT.TryGetValue(v.shortName, out var h)) BauUI.Toast(h, "info");
        }

        // Aussteigen: freien Platz neben der Maschine suchen (zuerst Fahrerseite links, dann rechts, hinten, vorne)
        void ExitVehicle()
        {
            if (onFoot) return;
            var v = vehicles[activeIdx];
            var f = v.Footprint();
            float c = Mathf.Cos(v.yaw), s = Mathf.Sin(v.yaw);
            float refY = v.pos.y;
            bool found = false; float px = 0, pz = 0;
            foreach (float e in new[] { 0.6f, 1.3f, 2.3f, 3.5f })
            {
                foreach (var (lx, lz) in new[] { (f.hw + e, f.hl * 0.25f), (f.hw + e, -f.hl * 0.4f), (-(f.hw + e), 0f), (0f, -(f.hl + e)), (0f, f.hl + e), (f.hw + e, f.hl * 0.8f), (-(f.hw + e), -f.hl * 0.7f) })
                {
                    float x = f.x + c * lx + s * lz, z = f.z - s * lx + c * lz;
                    if (walker.CanStand(x, z, refY)) { px = x; pz = z; found = true; break; }
                }
                if (found) break;
            }
            if (!found) { BauUI.Toast("Hier ist kein Platz zum Aussteigen.", "warn"); return; }
            v.active = false;
            onFoot = true;
            walker.active = true;
            walker.Place(px, pz, v.yaw, refY);
            walker.vx = walker.vz = 0;
            // zu Fuß immer aus den eigenen Augen
            cs.prevMode = cs.mode;
            cs.mode = "cab";
            walker.root.SetActive(false);
            cs.dist = DEF_DIST["Zu Fuß"];
            cs.pitch = 0.3f;
            cs.yawOff = 0;
            cs.lookYaw = cs.lookPitch = 0;
            cs.init = false;
            BauUI.Send("active", "-1");
            SendFoot();
            if (shownHelp.Add("Zu Fuß")) BauUI.Toast(HELP_FOOT, "info");
        }

        int NearestVehicle(out float bd)
        {
            int best = -1; bd = float.PositiveInfinity;
            for (int i = 0; i < vehicles.Count; i++)
            {
                float d = DistToVehicle(walker.pos.x, walker.pos.z, vehicles[i]);
                if (d < bd) { bd = d; best = i; }
            }
            return best;
        }

        void EnterNearest()
        {
            int n = NearestVehicle(out float d);
            if (n < 0 || d > Walker.ENTER_D) { BauUI.Toast("Geh näher an eine Maschine heran, um einzusteigen.", "warn"); return; }
            Select(n);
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
                    case "sel": if (started && int.TryParse(arg, out int si)) Select(si); break;
                    case "set":
                    {
                        var p = arg.Split(',');
                        if (p.Length >= 2) { DIG_SIMPLE = p[0] != "0"; ISO = p[1] == "1"; }
                        break;
                    }
                    case "cam":
                        if (onFoot) { BauUI.Toast("Zu Fuß siehst du immer aus deinen eigenen Augen. Steig ein, um die Kamera zu wechseln."); break; }
                        cs.mode = cs.mode == "follow" ? "cab" : cs.mode == "cab" ? "free" : "follow";
                        cs.lookYaw = cs.lookPitch = 0;
                        if (cs.mode == "free") cs.yaw = cs.yawCur;
                        BauUI.Toast(cs.mode == "follow" ? "Kamera: Verfolgen" : cs.mode == "cab" ? "Kamera: Fahrerkabine" : "Kamera: Frei (Wischen zum Drehen)", "info");
                        SendFoot();
                        break;
                    case "key": OnKey(arg); break;
                    case "camo": SetCamOverride(arg); break;
                }
            }
        }

        void OnKey(string code)
        {
            if (!started) return;
            if (code.Length == 6 && code.StartsWith("Digit") && code[5] >= '1' && code[5] <= '9') Select(code[5] - '1');
            if (code == "KeyF") ToggleFoot();
            int bi = code == "Space" || code == "KeyE" ? 0 : code == "KeyQ" ? 1 : -1;
            if (bi >= 0)
            {
                var ctl = onFoot ? walker.GetControls() : CtlOf(ActiveVehicle);
                if (bi < ctl.buttons.Count) PressButton(ctl.buttons[bi].id);
            }
            if (code == "KeyC") BauUI.Send("click", "btnCam");
        }

        void PressButton(string id)
        {
            if (onFoot) { walker.OnButton(id); return; }
            var v = ActiveVehicle;
            if (v == null) return;
            if (id == "tow")
            {
                if (!v.TowOut()) BauUI.Toast("Kein trockener, freier Platz in der Nähe gefunden.", "warn");
                return;
            }
            v.OnButton(id);
        }

        // abgesoffener Motor: nur noch Abschleppen
        static Controls CtlOf(Vehicle v)
        {
            if (!v.drowned) return v.GetControls();
            var c = new Controls { left = new string[4], right = new string[4] };
            c.buttons.Add(("tow", "Abschleppen", "Motor abgesoffen"));
            return c;
        }

        void ToggleFoot()
        {
            if (!started) return;
            if (onFoot) EnterNearest();
            else ExitVehicle();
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
            public string mode = "follow", prevMode;
            public float yawOff, pitch = 0.42f, dist = 14, yaw, yawCur, idle, lookYaw, lookPitch;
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
                return;
            }
            var v = ActiveVehicle;
            if (v == null) return;
            if (cs.mode == "cab")
            {
                cs.lookYaw -= o.dx * 0.004f;
                cs.lookPitch = U.Clamp(cs.lookPitch - o.dy * 0.004f, -1.2f, 1.0f);
                v.Cabin(out var eye, out var look);
                cs.tgt = v.CameraTarget();
                float yaw = Mathf.Atan2(look.x, look.z) + cs.lookYaw;
                float pitch = Mathf.Asin(U.Clamp(look.y, -1, 1)) + cs.lookPitch;
                var t = new Vector3(Mathf.Sin(yaw) * Mathf.Cos(pitch), Mathf.Sin(pitch), Mathf.Cos(yaw) * Mathf.Cos(pitch)) + eye;
                cam.nearClipPlane = 0.05f;
                LookAt(eye, t);
                return;
            }
            cam.nearClipPlane = 0.1f;
            var tg = v.CameraTarget();
            if (!cs.init)
            {
                cs.tgt = tg;
                cs.yawCur = v.CameraYaw() + Mathf.PI;
                cs.init = true;
            }
            cs.tgt.x = U.Damp(cs.tgt.x, tg.x, 6, dt);
            cs.tgt.y = U.Damp(cs.tgt.y, tg.y, 4, dt);
            cs.tgt.z = U.Damp(cs.tgt.z, tg.z, 6, dt);
            cs.dist = U.Clamp(cs.dist * o.zoom, 4, 60);
            cs.pitch = U.Clamp(cs.pitch + o.dy * 0.004f, 0.02f, 1.45f);
            if (cs.mode == "free")
            {
                cs.yaw -= o.dx * 0.005f;
                cs.yawCur = cs.yaw;
            }
            else
            {
                cs.yawOff -= o.dx * 0.005f;
                // Kamera schwenkt beim Fahren von selbst wieder hinter die Maschine (nach kurzer Pause ohne Wischen)
                cs.idle = Mathf.Abs(o.dx) > 0.5f ? 0 : cs.idle + dt;
                if (Mathf.Abs(v.speed) > 1.2f && cs.idle > 2)
                {
                    cs.yawOff = Mathf.Atan2(Mathf.Sin(cs.yawOff), Mathf.Cos(cs.yawOff));
                    cs.yawOff = U.Damp(cs.yawOff, 0, 0.9f, dt);
                }
                cs.yawCur = U.DampAngle(cs.yawCur, v.CameraYaw() + Mathf.PI + cs.yawOff, 2.5f, dt);
            }
            float cy = cs.yawCur, d = cs.dist, cp = cs.pitch;
            var p = new Vector3(Mathf.Sin(cy) * Mathf.Cos(cp) * d, Mathf.Sin(cp) * d, Mathf.Cos(cy) * Mathf.Cos(cp) * d) + cs.tgt;
            float gy = terrain.Inside(p.x, p.z) ? terrain.Height(p.x, p.z) : 0;
            if (p.y < gy + 0.8f) p.y = gy + 0.8f;
            LookAt(p, cs.tgt);
        }

        // ---------- Spielstand (die Seite ruft beides direkt per SendMessage auf „Spiel“ auf) ----------
        public void SaveExtra(BinaryWriter w) { w.Write(taskNext); }
        public Action LoadExtra(BinaryReader r)
        {
            int tn = r.ReadInt32();
            return () => { taskNext = tn; };
        }
        // arg „manual“: Speichern aus dem Menü (die Seite meldet dann Erfolg oder Fehler)
        public void SaveNow(string arg)
        {
            if (terrain == null) return;
            string data;
            try { data = SaveGame.Write(this); }
            catch (Exception e) { Debug.LogWarning("Speichern fehlgeschlagen: " + e.Message); return; }
            BauUI.Send("save", (arg == "manual" ? "1|" : "0|") + data);
        }
        public void LoadSave(string data)
        {
            bool ok = terrain != null && SaveGame.Read(this, data);
            if (ok)
            {
                soil.Clear();
                clods.Clear();
                mud.Clear();
                water.Refresh();
                // Maschinen auf den Boden setzen und ihre Teile auffrischen; steckt dabei ein Löffel im Boden,
                // darf das den geladenen Boden nicht verändern – deshalb danach den Boden genau zurücksetzen
                byte[] ground;
                using (var ms = new MemoryStream()) { using (var w = new BinaryWriter(ms)) terrain.Save(w); ground = ms.ToArray(); }
                foreach (var v in vehicles) { v.UpdateGround(0); v.Update(0.016f, null); }
                using (var r = new BinaryReader(new MemoryStream(ground))) terrain.Load(r)();
                if (onFoot) walker.pos.y = terrain.Height(walker.pos.x, walker.pos.z);
            }
            BauUI.Send("loaded", ok ? "1" : "0");
        }

        // Motorklang der gewählten Maschine an die Seite (20-mal je Sekunde reicht, die Seite glättet);
        // zu Fuß läuft der Motor der abgestellten Maschine leiser mit dem Abstand weiter
        float sndT;
        void UpdateSound(float dt)
        {
            sndT -= dt;
            if (sndT > 0 || !started || vehicles.Count == 0) return;
            sndT = 0.05f;
            var v = vehicles[activeIdx];
            var o = v.snd;
            float vol = o.vol;
            bool rev = v.SoundReverse;
            if (onFoot)
            {
                float d = Mathf.Max(0, DistToVehicle(walker.pos.x, walker.pos.z, v));
                vol *= U.Clamp(1 - d / 45, 0.05f, 1) * 0.6f;
                rev = false;
            }
            string F2(float x) => Vehicle.F(x, 2);
            BauUI.SendIfChanged("snd", string.Join("|", v.engineOn ? "1" : "0", F2(v.rpm), F2(v.load), F2(v.hyd), rev ? "1" : "0",
                F2(v.SoundTrack), F2(o.idle), F2(o.rmax), o.cyl.ToString(), F2(vol), F2(o.deep), F2(o.turbo), o.sample));
        }

        // Natur-Aufgaben (wie NaturTasks der Browser-Fassung): Hinweise beim Bäumefällen und die Statuskarte
        int taskNext;
        float taskT;
        static readonly (int n, string msg)[] TASK_MSG =
        {
            (1, "Der erste Baum liegt! Liegende Stämme und Findlinge kannst du mit dem Radlader wegschieben."),
            (5, "Fünf Bäume umgelegt. Tipp: Gräbst du die Wurzeln frei, kippt ein Baum von selbst."),
            (15, "15 Bäume – das wird ein Kahlschlag!"),
        };
        void UpdateTask(float dt)
        {
            if (nature == null) return;
            int n = nature.felled;
            if (taskNext < TASK_MSG.Length && n >= TASK_MSG[taskNext].n) { BauUI.Toast(TASK_MSG[taskNext].msg, "ok"); taskNext++; }
            taskT -= dt;
            if (taskT > 0) return;
            taskT = 0.5f;
            int total = Mathf.Max(1, nature.trees.Count);
            BauUI.SendIfChanged("task", "{\"title\":" + BauUI.Q("Natur · Freies Spiel") + ",\"detail\":" +
                BauUI.Q($"Bäume umgelegt: {n} von {total} · Erde bewegt: {Mathf.RoundToInt(terrain.moved)} m³") + ",\"prog\":" + Vehicle.F((float)n / total, 3) + "}");
        }

        void UpdateUI(float dt)
        {
            if (!started) return;
            UpdateSound(dt);
            UpdateTask(dt);
            uiT -= dt;
            if (onFoot)
            {
                BauUI.SendIfChanged("controls", walker.GetControls().Json());
                if (uiT <= 0) { uiT = 0.15f; BauUI.SendIfChanged("hud", Hud.Json(walker.HudRows())); }
            }
            else if (ActiveVehicle != null)
            {
                var v = ActiveVehicle;
                BauUI.SendIfChanged("controls", CtlOf(v).Json());
                if (uiT <= 0)
                {
                    uiT = 0.15f;
                    var rows = v.Hud();
                    int tilt = Mathf.RoundToInt(v.tilt * 180 / Mathf.PI);
                    rows.Add(("Neigung", tilt + "°", tilt > 22 ? "Kippgefahr!" : "stabil", tilt > 22));
                    if (v.drowned || v.wadeD > 0.05f)
                    {
                        bool hi = v.drowned || v.wadeD > v.wade * 0.72f;
                        rows.Add(("Wasser", v.wadeD.ToString("F2", Vehicle.IC).Replace('.', ',') + " m",
                            v.drowned ? "Motor abgesoffen" : "max. " + v.wade.ToString("F2", Vehicle.IC).Replace('.', ',') + " m", hi));
                    }
                    BauUI.SendIfChanged("hud", Hud.Json(rows));
                }
            }
            SendFoot();
        }
        float uiT;

        void Update()
        {
            Step(Mathf.Min(Time.deltaTime, 0.1f));
            AdaptResolution();
        }

        public void Step(float dt)
        {
            BauUI.Poll();
            HandleEvents();
            // Bei niedriger Bildrate in Teilschritten simulieren (Echtzeit bleibt erhalten)
            int steps = Mathf.Min(3, Mathf.CeilToInt(dt / 0.034f));
            float h = dt / steps;
            var active = started ? ActiveVehicle : null;
            for (int s = 0; s < steps; s++)
            {
                foreach (var v in vehicles)
                {
                    v.WadeUpdate(h);
                    // abgesoffener Motor: keine Fahr- und Hydraulikbefehle mehr
                    v.Update(h, v == active && !v.drowned ? BauUI.inp : (InputState?)null);
                }
                if (started && onFoot) walker.Update(h, BauUI.inp);
                soil.Update(h);
                clods.Update(h);
                mud.Update(h);
                terrain.Relax(s == steps - 1 ? 2 : 1);
            }
            effects.Update(dt);
            tracks.Update(dt, vehicles);
            if (started && onFoot)
            {
                int n = NearestVehicle(out float nd);
                walker.near = n < 0 ? ((string, float)?)null : (vehicles[n].shortName, nd);
            }
            // Maschinen und der Fußgänger drücken Gras und Pflanzen flach
            Veg.Feet.Clear();
            if (onFoot) Veg.Feet.Add(walker.Footprint());
            foreach (var v in vehicles) { var f = v.Footprint(); Veg.Feet.Add(new Foot { x = f.x, z = f.z, hw = f.hw, hl = f.hl, yaw = f.yaw }); }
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
            if (nature != null) nature.UpdateLod(c3);
            if (grass != null) grass.Update(dt, center);
            if (plants != null) plants.Update(dt, center);
            if (rubble != null) rubble.Update(dt, center);
            if (!skipDraw)
            {
                if (nature != null) nature.Draw();
                if (grass != null) grass.Draw();
                if (plants != null) plants.Draw();
                if (rubble != null) rubble.Draw();
                soil.Draw();
                clods.Draw();
                tracks.Draw();
                foreach (var v in vehicles) v.Draw();
                effects.Draw(cam);
            }
            UpdateUI(dt);
        }

        // Testbilder: viele Schritte ohne Bild dazwischen. Die Zeichenaufträge der Instanzen würden sich sonst bis
        // zum nächsten Bild aufstauen und als Spur (z. B. ein "Turm" unter dem hochfahrenden Löffel) erscheinen.
        public static bool skipDraw;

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
