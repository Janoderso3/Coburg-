// Verbindung zur Bedienoberfläche der Webseite (HTML über dem Spielbild, siehe WebGLTemplates/Bau):
// Eingaben (zwei Sticks, Wischen, Zoom) und Ereignisse (Knöpfe, Tasten) abholen, Anzeigen und Meldungen senden.
using System.Collections.Generic;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Text;
using UnityEngine;

namespace Bau
{
    public struct InputState { public float lx, ly, rx, ry; }
    public struct Orbit { public float dx, dy, zoom; }

    public static class BauUI
    {
#if UNITY_WEBGL && !UNITY_EDITOR
        [DllImport("__Internal")] static extern int BauUI_Input(float[] buf, int n);
        [DllImport("__Internal")] static extern string BauUI_Events();
        [DllImport("__Internal")] static extern void BauUI_Send(string cmd, string arg);
        [DllImport("__Internal")] static extern string BauUI_Quality();
#else
        static string BauUI_Quality() => null;
        static int BauUI_Input(float[] buf, int n) => 0;
        static string BauUI_Events() => null;
        static void BauUI_Send(string cmd, string arg) { }
#endif
        static readonly float[] buf = new float[8];
        public static InputState inp;
        public static Orbit orbit = new Orbit { zoom = 1 };
        static readonly Dictionary<string, string> last = new Dictionary<string, string>();

        // einmal je Bild: Stick-Stellungen und die seit dem letzten Bild gesammelte Wisch-Bewegung
        public static bool manual; // Test ohne Webseite: Eingaben werden von außen gesetzt
        public static readonly Queue<string> testEvents = new Queue<string>();
        public static void Poll()
        {
            if (BauUI_Input(buf, buf.Length) == 0) { if (!manual) { inp = default; orbit = new Orbit { zoom = 1 }; } return; }
            inp = new InputState { lx = buf[0], ly = buf[1], rx = buf[2], ry = buf[3] };
            orbit = new Orbit { dx = buf[4], dy = buf[5], zoom = buf[6] > 0 ? buf[6] : 1 };
        }

        public static IEnumerable<string> Events()
        {
            while (testEvents.Count > 0) yield return testEvents.Dequeue();
            var e = BauUI_Events();
            if (string.IsNullOrEmpty(e)) yield break;
            foreach (var line in e.Split('\n')) if (line.Length > 0) yield return line;
        }

        // Grafikstufe aus dem Menü der Seite (null ohne Seite)
        public static string Quality() { var q = BauUI_Quality(); return string.IsNullOrEmpty(q) ? null : q; }

        public static void Send(string cmd, string arg = "") => BauUI_Send(cmd, arg ?? "");
        // nur senden, wenn sich etwas geändert hat
        public static void SendIfChanged(string cmd, string arg)
        {
            if (last.TryGetValue(cmd, out var o) && o == arg) return;
            last[cmd] = arg;
            Send(cmd, arg);
        }
        public static void Toast(string msg, string kind = "info") => Send("toast", kind + "|" + msg);

        // ---------- kleines JSON ----------
        public static string Q(string s)
        {
            var sb = new StringBuilder("\"");
            foreach (char c in s ?? "")
            {
                if (c == '"' || c == '\\') sb.Append('\\').Append(c);
                else if (c == '\n') sb.Append("\\n");
                else if (c < 32) sb.Append(' ');
                else sb.Append(c);
            }
            return sb.Append('"').ToString();
        }
        public static string F(float v, int dec = 1) => v.ToString("F" + dec, CultureInfo.GetCultureInfo("de-DE"));
    }

    // Knöpfe und Stick-Beschriftung einer Maschine oder des Fußgängers (wie controls() in der Browser-Fassung)
    public class Controls
    {
        public string[] left = new string[4], right = new string[4]; // oben, unten, links, rechts
        public List<(string id, string label, string hint)> buttons = new List<(string, string, string)>();

        public string Json()
        {
            string Side(string[] s) => "{\"up\":" + BauUI.Q(s[0]) + ",\"down\":" + BauUI.Q(s[1]) + ",\"left\":" + BauUI.Q(s[2]) + ",\"right\":" + BauUI.Q(s[3]) + "}";
            var sb = new StringBuilder("{\"left\":").Append(Side(left)).Append(",\"right\":").Append(Side(right)).Append(",\"buttons\":[");
            for (int i = 0; i < buttons.Count; i++)
            {
                if (i > 0) sb.Append(',');
                sb.Append("{\"id\":").Append(BauUI.Q(buttons[i].id)).Append(",\"label\":").Append(BauUI.Q(buttons[i].label)).Append(",\"hint\":").Append(BauUI.Q(buttons[i].hint)).Append('}');
            }
            return sb.Append("]}").ToString();
        }
    }

    // Messwerte unten in der Mitte: Zeilen aus Titel, Wert, Zusatz
    public static class Hud
    {
        public static string Json(IList<(string k, string b, string s, bool warn)> rows)
        {
            var sb = new StringBuilder("[");
            for (int i = 0; i < rows.Count; i++)
            {
                if (i > 0) sb.Append(',');
                var r = rows[i];
                sb.Append('[').Append(BauUI.Q(r.k)).Append(',').Append(BauUI.Q(r.b)).Append(',').Append(BauUI.Q(r.s)).Append(',').Append(r.warn ? "1" : "0").Append(']');
            }
            return sb.Append(']').ToString();
        }
    }
}
