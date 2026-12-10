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
    static bool warm;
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
        // das erste Bild nach dem Start kommt schwarz (Schatten/Licht noch nicht bereit): einmal vorab rendern
        if (!warm && RenderPipeline.SupportsRenderRequest(cam, req)) { RenderPipeline.SubmitRenderRequest(cam, req); warm = true; }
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

        if (s == "wall")
        {
            // Grubenwände: senkrecht ausgehobene Grube im Trockenen und im Nassen, dann zusehen
            var T = g.terrain;
            Vector3 dry = Vector3.zero, wet = Vector3.zero; bool fd = false, fw = false;
            for (float r = 10; r < 60 && !(fd && fw); r += 2)
                for (float a = 0; a < 6.28f && !(fd && fw); a += 0.2f)
                {
                    float x = ex.pos.x + Mathf.Cos(a) * r, z = ex.pos.z + Mathf.Sin(a) * r;
                    if (!T.Inside(x, z, 8)) continue;
                    float sl = Mathf.Abs(T.Height(x + 3, z) - T.Height(x - 3, z)) + Mathf.Abs(T.Height(x, z + 3) - T.Height(x, z - 3));
                    int k = T.KAt(x, z);
                    if (sl > 0.5f || T.rockD[k] < 3.2f) continue;
                    float m = 0, dep = 0;
                    for (int q = -2; q <= 2; q++) for (int p2 = -2; p2 <= 2; p2++)
                    {
                        int wi = T.water.Idx(x + q, z + p2);
                        if (wi < 0) { dep = 9; continue; }
                        m = Mathf.Max(m, T.water.moist[wi]); dep = Mathf.Max(dep, T.water.d[wi]);
                    }
                    int wc = T.water.Idx(x, z);
                    if (wc < 0 || T.water.d[wc] > 0.01f || (dep > 0.01f && m < 0.7f)) continue;
                    bool free = true;
                    foreach (var v in g.vehicles) if (new Vector2(v.pos.x - x, v.pos.z - z).magnitude < 9) free = false;
                    if (!free) continue;
                    if (!fd && m < 0.05f && (!fw || new Vector2(wet.x - x, wet.z - z).magnitude > 15)) { dry = new Vector3(x, T.Height(x, z), z); fd = true; }
                    if (!fw && m > 0.7f && (!fd || new Vector2(dry.x - x, dry.z - z).magnitude > 15)) { wet = new Vector3(x, T.Height(x, z), z); fw = true; }
                }
            Debug.Log($"SHOT Grube trocken {fd} {dry}, nass {fw} {wet}");
            int slumps = 0;
            var prev = T.onSlump;
            T.onSlump = sl => { slumps++; Debug.Log($"SHOT Abbruch {slumps}: {sl.vol:F2} m³ nass {sl.wet:F2} Maße {sl.width:F2}x{sl.height:F2}x{sl.thick:F2}"); prev(sl); };
            foreach (var c in new[] { dry, wet })
            {
                if (c == Vector3.zero) continue;
                int i0 = Mathf.RoundToInt(T.Gx(c.x - 1.6f)), i1 = Mathf.RoundToInt(T.Gx(c.x + 1.6f));
                int j0 = Mathf.RoundToInt(T.Gx(c.z - 2f)), j1 = Mathf.RoundToInt(T.Gx(c.z + 2f));
                for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) { int k = T.Idx(i, j); T.h[k] -= 2.2f + T.fill[k]; T.fill[k] = 0; }
                T.MarkDirty(i0 - 1, j0 - 1, i1 + 1, j1 + 1);
                T.MarkCollapse(i0 - 2, j0 - 2, i1 + 2, j1 + 2);
            }
            // Zeitraffer, und beim ersten Abbruch je Grube eine Bildfolge im Viertelsekundentakt
            float tNow = 0; int seqD = -1, seqW = -1;
            int lastSl = 0; Vector3 lastPos = Vector3.zero;
            var prev2 = T.onSlump;
            T.onSlump = sl => { lastPos = new Vector3(sl.x, sl.y, sl.z); prev2(sl); };
            void Shoot(Vector3 c, string tag) { Cam(c + new Vector3(4.5f, 4.2f, 4.5f), c + new Vector3(0, -1.2f, 0)); Save(tag); }
            Shoot(dry, "wall-trocken-00");
            if (fw) Shoot(wet, "wall-nass-00");
            while (tNow < 45)
            {
                Steps(8);
                tNow += 8 / 30f;
                if (slumps > lastSl)
                {
                    lastSl = slumps;
                    bool nearDry = (lastPos - dry).magnitude < (lastPos - wet).magnitude || !fw;
                    if (nearDry && seqD < 0) seqD = 0;
                    if (!nearDry && seqW < 0) seqW = 0;
                }
                if (seqD >= 0 && seqD < 5) Shoot(dry, $"wall-trocken-a{seqD++}");
                if (seqW >= 0 && seqW < 5) Shoot(wet, $"wall-nass-a{seqW++}");
                foreach (var tt in new[] { 8f, 20f, 44.9f })
                    if (tNow >= tt && tNow - 8 / 30f < tt)
                    {
                        float mt = 0; for (int k = 0; k < T.tens.Length; k++) mt = Mathf.Max(mt, T.tens[k]);
                        Debug.Log($"SHOT t={tNow:F1}s Abbrüche {slumps}, Brocken {g.clods.c.Count}, Riss max {mt:F2}");
                        Shoot(dry, $"wall-trocken-{tt:00}");
                        if (fw) Shoot(wet, $"wall-nass-{tt:00}");
                    }
            }
            return;
        }

        if (s == "bus")
        {
            // Bus aus mehreren Blickwinkeln (Leinwand-Texturen wie Ziel- und Kennzeichen fehlen im Editor)
            Bau.Vehicle bus = null;
            foreach (var v in g.vehicles) if (v is Bau.CityBus) bus = v;
            var f = Fwd(bus); var l = Side(bus); var up = Vector3.up; var p = bus.pos;
            Debug.Log($"SHOT Bus bei {p} Gier {bus.yaw:F2}");
            void V(string n, Vector3 cam, Vector3 at) { Cam(p + cam, p + at); Save("bus-" + n); }
            V("vorn-links", f * 10 + l * 5.5f + up * 2.2f, f * 2 + up * 1.4f);
            V("vorn-rechts", f * 10 - l * 5.5f + up * 2.2f, f * 2 + up * 1.4f);
            V("seite-rechts", -l * 13 + up * 1.8f, up * 1.5f);
            V("hinten-rechts", -f * 10 - l * 5.5f + up * 2.4f, -f * 2 + up * 1.5f);
            V("hinten-links", -f * 10 + l * 5.5f + up * 2.4f, -f * 2 + up * 1.5f);
            V("front-nah", f * 6.5f - l * 1.2f + up * 1.6f, f * 5.8f + up * 1.3f);
            V("rad-nah", f * 4.2f - l * 3.2f + up * 0.9f, f * 4.2f - l * 1.2f + up * 0.55f);
            V("oben", f * 7 - l * 8 + up * 9, up * 1);
            return;
        }

        if (s == "wall-lader")
        {
            // Grube direkt vor der abgesenkten Radladerschaufel: was passiert mit der Schaufel, wenn die Wand bricht?
            var T = g.terrain;
            var wl = (Bau.WheelLoader)g.vehicles[1];
            var tip = wl.bucket.tip;
            var f = new Vector3(Mathf.Sin(wl.yaw), 0, Mathf.Cos(wl.yaw));
            var c = tip + f * 2.2f;
            Debug.Log($"SHOT Lader {wl.pos} Schaufel {tip} Ladung {wl.bucket.load:F2}");
            int i0 = Mathf.RoundToInt(T.Gx(c.x - 1.6f)), i1 = Mathf.RoundToInt(T.Gx(c.x + 1.6f));
            int j0 = Mathf.RoundToInt(T.Gx(c.z - 1.6f)), j1 = Mathf.RoundToInt(T.Gx(c.z + 1.6f));
            for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) { int k = T.Idx(i, j); T.h[k] -= 2.2f + T.fill[k]; T.fill[k] = 0; }
            T.MarkDirty(i0 - 1, j0 - 1, i1 + 1, j1 + 1);
            T.MarkCollapse(i0 - 2, j0 - 2, i1 + 2, j1 + 2);
            for (int q = 0; q < 6; q++)
            {
                Steps(150);
                Debug.Log($"SHOT t={(q + 1) * 5}s Schaufel {wl.bucket.tip} Ladung {wl.bucket.load:F2} sichtbar {wl.bucket.contentVisible} Brocken {g.clods.c.Count}");
            }
            Cam(c + new Vector3(4.5f, 4.2f, 4.5f), c + new Vector3(0, -1.2f, 0));
            Save("wall-lader");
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
