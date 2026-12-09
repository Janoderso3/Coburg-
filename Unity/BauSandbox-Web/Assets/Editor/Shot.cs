// Testbilder ohne Browser: Szene aufbauen, Maschinen bewegen, Kamera fest setzen und als PNG speichern.
//   xvfb-run -a Unity -batchmode -projectPath . -executeMethod Shot.Run -logFile shot.log   (ohne -nographics)
//   Ausgabeordner: Umgebungsvariable SHOT_DIR (Standard: Temp/Shots)
using System;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public static class Shot
{
    static string dir;
    static Bau.Game g;

    public static void Run()
    {
        int code = 0;
        try
        {
            dir = Environment.GetEnvironmentVariable("SHOT_DIR");
            if (string.IsNullOrEmpty(dir)) dir = "Temp/Shots";
            Directory.CreateDirectory(dir);
            var go = new GameObject("Spiel");
            g = go.AddComponent<Bau.Game>();
            g.Init();
            Bau.BauUI.manual = true;
            Steps(40);
            Bau.BauUI.testEvents.Enqueue("start");
            Steps(10);
            Scenario(Environment.GetEnvironmentVariable("SHOT_SCENE") ?? "dig");
            Debug.Log("SHOT ok");
        }
        catch (Exception e)
        {
            Debug.LogError("SHOT Fehler: " + e);
            code = 1;
        }
        EditorApplication.Exit(code);
    }

    static void Steps(int n, Bau.InputState inp = default)
    {
        Bau.BauUI.inp = inp;
        Bau.Game.skipDraw = true;
        for (int i = 0; i < n; i++) g.Step(1 / 30f);
        Bau.Game.skipDraw = false;
        Bau.BauUI.inp = default;
    }

    // Kamera im Browser-Raum (x, y, z wie im Spiel), Blick auf Punkt
    static void Cam(Vector3 p, Vector3 look) =>
        Bau.BauUI.testEvents.Enqueue("camo:" + string.Join(",", Array.ConvertAll(new[] { p.x, p.y, p.z, look.x, look.y, look.z }, f => f.ToString(System.Globalization.CultureInfo.InvariantCulture))));

    static Vector3 Fwd(Bau.Vehicle v) => new Vector3(Mathf.Sin(v.yaw), 0, Mathf.Cos(v.yaw));
    static Vector3 Side(Bau.Vehicle v) => new Vector3(Mathf.Cos(v.yaw), 0, -Mathf.Sin(v.yaw));

    public static void Save(string name, int w = 960, int h = 540)
    {
        g.Step(1 / 60f);
        var cam = g.cam;
        var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32);
        var req = new UniversalRenderPipeline.SingleCameraRequest { destination = rt };
        if (RenderPipeline.SupportsRenderRequest(cam, req)) RenderPipeline.SubmitRenderRequest(cam, req);
        else { cam.targetTexture = rt; cam.Render(); Debug.Log("SHOT ohne Render-Request"); }
        RenderTexture.active = rt;
        var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
        tex.Apply();
        File.WriteAllBytes(Path.Combine(dir, name + ".png"), tex.EncodeToPNG());
        var px = tex.GetPixels32();
        long sum = 0;
        for (int i = 0; i < px.Length; i += 97) sum += px[i].r + px[i].g + px[i].b;
        Debug.Log($"SHOT Helligkeit {name}: {sum / (px.Length / 97) / 3}");
        cam.targetTexture = null;
        RenderTexture.active = null;
        UnityEngine.Object.DestroyImmediate(rt);
        UnityEngine.Object.DestroyImmediate(tex);
        Debug.Log("SHOT Bild " + name);
    }

    // Kamera seitlich vom Arm auf Punkt t (Abstand dist, Höhe up)
    static void SideCam(Vector3 from, Vector3 t, float dist, float up, float back = 0)
    {
        var d = new Vector3(t.x - from.x, 0, t.z - from.z).normalized;
        var p = new Vector3(d.z, 0, -d.x);
        Cam(t + p * dist + Vector3.up * up - d * back, t);
    }

    static void Scenario(string s)
    {
        var ex = (Bau.Excavator)g.vehicles[0];
        if (s == "load")
        {
            Steps(60, new Bau.InputState { ry = -1 });
            Steps(60, new Bau.InputState { ly = -1, ry = -0.4f });
            Steps(50, new Bau.InputState { rx = -1, ry = 0.6f });
            Steps(40, new Bau.InputState { ry = 1 });
            var b = ex.bucket;
            Debug.Log($"SHOT Löffel {b.load:F2} m³, Spitze {b.tip}, offen {b.openN}");
            SideCam(ex.pos, b.tip, 3.2f, 0.9f);
            Save("load-loeffel-seite");
            if (Environment.GetEnvironmentVariable("SHOT_QUICK") == "1") return;
            SideCam(ex.pos, b.tip, 1.2f, 2.4f, -1.5f);
            Save("load-loeffel-oben");
            // Löffel auskippen: Erdstrom über die Schneide
            Steps(8, new Bau.InputState { rx = 1 });
            SideCam(ex.pos, b.tip, 4.5f, 0.6f, 0.5f);
            Save("load-ausschuetten1");
            Steps(6, new Bau.InputState { rx = 1 });
            Save("load-ausschuetten2");
            Steps(30);
            // Kipper: Ladung in der Mulde, dann abkippen
            var dt = (Bau.DumpTruck)g.vehicles[2];
            dt.cargo = 7.5f;
            Steps(10);
            var back = dt.pos - Fwd(dt) * 5.5f;
            Cam(back + new Vector3(0, 5.5f, 0) - Fwd(dt) * 3 + Side(dt) * 2.5f, dt.pos - Fwd(dt) * 1.5f + Vector3.up * 1.5f);
            Save("load-mulde");
            Bau.BauUI.testEvents.Enqueue("sel:2");
            Steps(5);
            Steps(75, new Bau.InputState { ry = 1 });
            Cam(dt.pos - Fwd(dt) * 9 + Side(dt) * 11 + Vector3.up * 4.5f, dt.pos - Fwd(dt) * 5.5f + Vector3.up * 1);
            Save("load-kippen1");
            Steps(60, new Bau.InputState { ry = 1 });
            Save("load-kippen2");
            Steps(120);
            Cam(dt.pos - Fwd(dt) * 12 + Side(dt) * 9 + Vector3.up * 5f, dt.pos - Fwd(dt) * 6.5f);
            Save("load-haufen");
            Debug.Log($"SHOT Mulde Rest {dt.cargo:F2} m³");
            return;
        }

        if (s == "dig")
        {
            // Löffel runter, vor, ran, hoch: Inhalt und Grube ansehen
            Steps(60, new Bau.InputState { ry = -1 });
            Steps(60, new Bau.InputState { ly = -1, ry = -0.4f });
            Steps(50, new Bau.InputState { rx = -1, ry = 0.6f });
            var b = ex.bucket;
            Debug.Log($"SHOT Löffel {b.load:F2} m³ von {b.cap:F2}");
            var t = b.tip;
            Cam(t + new Vector3(2.2f, 1.6f, 2.2f), t);
            Save("dig-loeffel");
            Cam(ex.pos + new Vector3(9, 6, 9), ex.pos + new Vector3(0, 0.5f, 0));
            Save("dig-uebersicht");
            // Grube von nahem (Löffel weg drehen)
            Steps(45, new Bau.InputState { lx = 1 });
            Cam(t + new Vector3(3.5f, 3, 0.5f), t + new Vector3(0, -0.8f, 0));
            Save("dig-grube");
        }
    }
}
