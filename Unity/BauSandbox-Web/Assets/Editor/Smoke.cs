// Schnelltest ohne Browser: Welt aufbauen, ein paar Sekunden laufen lassen, losgehen.
//   Unity -batchmode -quit -projectPath . -executeMethod Smoke.Run -logFile smoke.log
using System;
using UnityEditor;
using UnityEngine;

public static class Smoke
{
    public static void Run()
    {
        int code = 0;
        try
        {
            var go = new GameObject("Spiel");
            var g = go.AddComponent<Bau.Game>();
            g.Init();
            Bau.BauUI.manual = true;
            for (int i = 0; i < 40; i++) g.Step(1 / 30f);
            Bau.BauUI.testEvents.Enqueue("start");
            for (int i = 0; i < 10; i++) g.Step(1 / 30f);
            // Bagger: Löffel runter, vor, ran, hoch (einfache Steuerung)
            var ex = (Bau.Excavator)g.vehicles[0];
            Bau.BauUI.inp = new Bau.InputState { ry = -1 };
            for (int i = 0; i < 60; i++) g.Step(1 / 30f);
            Bau.BauUI.inp = new Bau.InputState { ly = -1, ry = -0.4f };
            for (int i = 0; i < 60; i++) g.Step(1 / 30f);
            Bau.BauUI.inp = new Bau.InputState { rx = -1, ry = 0.6f };
            for (int i = 0; i < 60; i++) g.Step(1 / 30f);
            Debug.Log($"SMOKE Bagger: Löffel {ex.bucket.load:F2} m³, Spitze ({ex.bucket.tip.x:F1}, {ex.bucket.tip.y:F1}, {ex.bucket.tip.z:F1}), Boden {g.terrain.Height(ex.bucket.tip.x, ex.bucket.tip.z):F2}");
            // Radlader fahren und Schaufel heben
            Bau.BauUI.testEvents.Enqueue("sel:1");
            Bau.BauUI.inp = new Bau.InputState { ly = 1, lx = 0.3f, ry = 0.5f };
            for (int i = 0; i < 90; i++) g.Step(1 / 30f);
            var wl = g.vehicles[1];
            Debug.Log($"SMOKE Radlader: ({wl.pos.x:F1}, {wl.pos.y:F1}, {wl.pos.z:F1}) Tempo {wl.speed:F2} Neigung {wl.tilt:F2}");
            // Kipper: fahren, Mulde heben
            Bau.BauUI.testEvents.Enqueue("key:Digit3");
            Bau.BauUI.inp = new Bau.InputState { ly = 0.8f };
            for (int i = 0; i < 60; i++) g.Step(1 / 30f);
            Bau.BauUI.inp = new Bau.InputState { ry = 1 };
            for (int i = 0; i < 90; i++) g.Step(1 / 30f);
            var dt = (Bau.DumpTruck)g.vehicles[2];
            Debug.Log($"SMOKE Kipper: ({dt.pos.x:F1}, {dt.pos.y:F1}, {dt.pos.z:F1}) Mulde {dt.bedA:F2} Tempo {dt.speed:F2}");
            // Dumper, dann Aussteigen, laufen, wieder einsteigen
            Bau.BauUI.testEvents.Enqueue("sel:3");
            Bau.BauUI.inp = new Bau.InputState { ly = 1, lx = -0.4f };
            for (int i = 0; i < 60; i++) g.Step(1 / 30f);
            Bau.BauUI.inp = default;
            for (int i = 0; i < 30; i++) g.Step(1 / 30f);
            Bau.BauUI.testEvents.Enqueue("key:KeyF");
            for (int i = 0; i < 10; i++) g.Step(1 / 30f);
            Bau.BauUI.inp = new Bau.InputState { ly = 0.5f };
            for (int i = 0; i < 30; i++) g.Step(1 / 30f);
            Bau.BauUI.inp = default;
            Bau.BauUI.testEvents.Enqueue("key:KeyF");
            for (int i = 0; i < 10; i++) g.Step(1 / 30f);
            var w = g.walker;
            var ad = g.vehicles[3];
            Debug.Log($"SMOKE Dumper: ({ad.pos.x:F1}, {ad.pos.y:F1}, {ad.pos.z:F1}), aktiv {ad.active}; Fußgänger aktiv {w.active} bei ({w.pos.x:F1}, {w.pos.z:F1})");
            // Bus: auf der Straße anfahren, anhalten, Türen auf (Kneeling), wieder zu
            var bus = (Bau.CityBus)g.vehicles[4];
            var b0 = bus.pos;
            Bau.BauUI.testEvents.Enqueue("sel:4");
            Bau.BauUI.inp = new Bau.InputState { ly = 0.7f };
            for (int i = 0; i < 150; i++) g.Step(1 / 30f);
            Debug.Log($"SMOKE Bus fährt: Weg {Vector3.Distance(b0, bus.pos):F1} m, Tempo {bus.speed * 3.6f:F1} km/h, Höhe {bus.pos.y:F2}, Neigung {bus.tilt:F2}");
            Bau.BauUI.inp = new Bau.InputState { ly = -1 };
            for (int i = 0; i < 90 && bus.speed > 0.3f; i++) g.Step(1 / 30f);
            Bau.BauUI.inp = default;
            for (int i = 0; i < 60; i++) g.Step(1 / 30f);
            Bau.BauUI.testEvents.Enqueue("btn:doors");
            for (int i = 0; i < 90; i++) g.Step(1 / 30f);
            foreach (var r in bus.Hud()) Debug.Log($"SMOKE Bus-Anzeige {r.Item1}: {r.Item2} ({r.Item3})");
            Bau.BauUI.testEvents.Enqueue("btn:doors");
            for (int i = 0; i < 60; i++) g.Step(1 / 30f);
            // Spielstand: schreiben, Gelände und Maschine verändern, laden und vergleichen
            var sw = System.Diagnostics.Stopwatch.StartNew();
            string save = Bau.SaveGame.Write(g);
            long tW = sw.ElapsedMilliseconds;
            var hBefore = (float[])g.terrain.h.Clone();
            var v1 = g.vehicles[1];
            var p1 = v1.pos;
            int felled = g.nature.felled;
            int kMid = g.terrain.h.Length / 2;
            g.terrain.h[kMid] += 1.5f;
            v1.pos.x += 6;
            sw.Restart();
            g.LoadSave(save);
            long tR = sw.ElapsedMilliseconds;
            float maxD = 0;
            for (int k = 0; k < hBefore.Length; k++) maxD = Mathf.Max(maxD, Mathf.Abs(g.terrain.h[k] - hBefore[k]));
            Debug.Log($"SMOKE Spielstand: {save.Length / 1024} KB, schreiben {tW} ms, laden {tR} ms, Gelände max. Abweichung {maxD * 1000:F1} mm, Maschine {Vector2.Distance(new Vector2(p1.x, p1.z), new Vector2(v1.pos.x, v1.pos.z)):F2} m daneben, Bäume {felled}→{g.nature.felled}");
            if (maxD > 0.002f) throw new Exception("Spielstand stellt das Gelände nicht her");
            if (Bau.SaveGame.Read(g, "kaputt")) throw new Exception("kaputter Spielstand angenommen");
            for (int i = 0; i < 30; i++) g.Step(1 / 30f);
            Debug.Log($"SMOKE ok: Brocken {g.clods.c.Count}");
        }
        catch (Exception e)
        {
            Debug.LogError("SMOKE Fehler: " + e);
            code = 1;
        }
        EditorApplication.Exit(code);
    }
}
