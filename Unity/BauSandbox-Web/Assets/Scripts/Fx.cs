// Effekte, Geräusche und Hinweise: gemeinsame Anlaufstelle für alle Systeme.
// Staub, Klumpen, Sound und Hinweise werden später an die portierten Systeme angeschlossen.
using System;
using UnityEngine;

namespace Bau
{
    public static class Fx
    {
        public static Action<float, float, float, int, int, float> dust;            // x, y, z, Anzahl, Farbe (hex), Größe
        public static Action<string, float, float> shot;                           // Geräusch, Lautstärke, Streuung
        public static Action<string, string> toast;                                // Text, Art
        public static Action<float, float, float, float, int, float, float, float> clods; // x, y, z, Volumen, Material, dx, dz, Tempo

        public static void Dust(float x, float y, float z, int n, int hex, float size) => dust?.Invoke(x, y, z, n, hex, size);
        public static void Shot(string name, float vol, float spread) => shot?.Invoke(name, vol, spread);
        public static void Toast(string text, string kind = "info") => toast?.Invoke(text, kind);
        public static void Clods(float x, float y, float z, float vol, int mat, float dx, float dz, float speed) => clods?.Invoke(x, y, z, vol, mat, dx, dz, speed);
    }
}
