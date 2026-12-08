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

        void Awake()
        {
            I = this;
            Application.targetFrameRate = -1;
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
        float introT;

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
            PlaceCamera(0);
        }

        // Vorspann: langsame Kamerafahrt über die Karte (wie die Browser-Fassung)
        void PlaceCamera(float dt)
        {
            introT += dt;
            float a = introT * 0.05f + 3.6f;
            var p = new Vector3(6 + Mathf.Sin(a) * 62, 30, 2 + Mathf.Cos(a) * 62);
            cam.transform.position = Th.P(p);
            cam.transform.rotation = Quaternion.LookRotation(Th.P(new Vector3(6, 0, 2)) - cam.transform.position);
        }

        void Update()
        {
            float dt = Mathf.Min(Time.deltaTime, 0.1f);
            int steps = Mathf.Min(3, Mathf.CeilToInt(dt / 0.034f));
            for (int s = 0; s < steps; s++) terrain.Relax(s == steps - 1 ? 2 : 1);
            var cam3 = cam.transform.GetPos();
            if (water != null) water.Update(dt, cam3);
            if (nature != null) nature.Update(dt);
            terrain.UpdateCollapse(dt);
            terrain.ProcessZones(dt);
            terrain.Flush();
            PlaceCamera(dt);
            var c3 = cam.transform.GetPos();
            terrain.UpdateLod(c3);
            if (nature != null) { nature.UpdateLod(c3); nature.Draw(); }
        }
    }
}
