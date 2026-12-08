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
            Bau.BauUI.inp = new Bau.InputState { ly = 1 };
            for (int i = 0; i < 150; i++) g.Step(1 / 30f);
            Bau.BauUI.inp = new Bau.InputState { rx = 0.6f, ly = 0.5f };
            Bau.BauUI.testEvents.Enqueue("key:Space");
            for (int i = 0; i < 90; i++) g.Step(1 / 30f);
            var w = g.walker;
            Debug.Log($"SMOKE ok: Fußgänger bei ({w.pos.x:F1}, {w.pos.y:F1}, {w.pos.z:F1}), Tempo {w.moveSp:F2}");
        }
        catch (Exception e)
        {
            Debug.LogError("SMOKE Fehler: " + e);
            code = 1;
        }
        EditorApplication.Exit(code);
    }
}
