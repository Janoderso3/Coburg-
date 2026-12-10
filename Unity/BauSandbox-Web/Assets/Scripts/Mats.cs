// Materialien und Objekte: Lambert-ähnliche Materialien (Bau/Lit) wie MeshLambertMaterial der Browser-Fassung,
// dazu Metall/Rauheit wie MeshStandardMaterial für die Maschinen (MATS in models.js).
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Bau
{
    public static class Mats
    {
        static Shader lit;
        public static Shader Lit => lit != null ? lit : (lit = Resources.Load<Shader>("Shaders/BauLit"));
        static readonly Dictionary<string, Texture2D> texCache = new Dictionary<string, Texture2D>();

        public static Texture2D Tex(string name)
        {
            if (!texCache.TryGetValue(name, out var t)) texCache[name] = t = Resources.Load<Texture2D>("Textures/" + name);
            return t;
        }

        // Farbe als lineare Werte (wie col() in util.js)
        public static Material Lambert(Color linear, bool vertexColors = false, Texture tex = null, Vector2? repeat = null)
        {
            var m = new Material(Lit);
            m.SetVector("_BaseColor", (Vector4)linear);
            m.SetFloat("_UseVC", vertexColors ? 1 : 0);
            if (tex != null)
            {
                m.SetTexture("_MainTex", tex);
                var r = repeat ?? Vector2.one;
                m.SetTextureScale("_MainTex", r);
            }
            return m;
        }
        // für Graphics.RenderMeshInstanced: Instanzfarbe (_InstColor) je Exemplar
        public static Material Instanced(Material m) { m.enableInstancing = true; return m; }
        public static Material Lambert(int hex, bool vertexColors = false, Texture tex = null) => Lambert(U.Col(hex), vertexColors, tex);

        // ohne Licht (MeshBasicMaterial), aber mit Tonwerten und Nebel
        public static Material Basic(Color linear, bool vertexColors = false)
        {
            var m = Lambert(linear, vertexColors);
            m.SetFloat("_Unlit", 1);
            return m;
        }

        // Metall/Rauheit (MeshStandardMaterial); Farbe als lineare Werte
        public static Material Std(Color linear, float rough = 1, float metal = 0)
        {
            var m = Lambert(linear);
            m.SetFloat("_Std", 1);
            m.SetFloat("_Rough", rough);
            m.SetFloat("_Metal", metal);
            return m;
        }
        public static Material Std(int hex, float rough = 0.6f, float metal = 0.1f) => Std(U.Col(hex), rough, metal);

        // durchsichtig (transparent: true, depthWrite bleibt an wie in three.js)
        public static Material Transparent(Material m, float opacity)
        {
            m.SetFloat("_Opacity", opacity);
            m.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
            m.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
            m.SetFloat("_ZWrite", 1);
            m.renderQueue = (int)RenderQueue.Transparent;
            m.SetOverrideTag("RenderType", "Transparent");
            return m;
        }
        public static bool IsTransparent(Material m) => m.renderQueue >= (int)RenderQueue.Transparent;

        public static Material Emissive(Material m, Color linear, float intensity)
        {
            m.SetVector("_Emis", (Vector4)(linear * intensity));
            return m;
        }

        // lose Ladung (Löffel, Schaufel, Mulde): Krümel bzw. Kiesel wie am Boden
        public static Material Loose(int hex)
        {
            var m = Lambert(U.Col(hex));
            m.SetFloat("_Loose", 1);
            m.SetTexture("_Clod", Tex("clod"));
            m.SetTexture("_Pebble", Tex("pebble"));
            return m;
        }
        public static void SetLooseKind(Material m, bool pebble) => m.SetFloat("_Peb", pebble ? 1 : 0);
        public static void SetColor(Material m, Color linear) => m.SetVector("_BaseColor", (Vector4)linear);

        public static GameObject Obj(string name, Mesh mesh, Material mat, Transform parent = null, bool cast = false, bool receive = true)
        {
            var go = new GameObject(name);
            if (parent != null) go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = mat;
            mr.shadowCastingMode = cast ? ShadowCastingMode.On : ShadowCastingMode.Off;
            mr.receiveShadows = receive;
            return go;
        }

        // ---------- Texturen aus Pixeln (wie die Canvas-Texturen der Browser-Fassung, lineare Werte) ----------
        public static Texture2D MakeTex(int w, int h, System.Func<int, int, Color32> px, bool repeat = true, bool mips = true)
        {
            var t = new Texture2D(w, h, TextureFormat.RGBA32, mips, true);
            var a = new Color32[w * h];
            // Zeile 0 der Leinwand ist oben (three.js dreht beim Hochladen um), Unity-Zeile 0 ist unten
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) a[(h - 1 - y) * w + x] = px(x, y);
            t.SetPixels32(a);
            t.Apply(mips);
            t.wrapMode = repeat ? TextureWrapMode.Repeat : TextureWrapMode.Clamp;
            t.filterMode = FilterMode.Trilinear;
            t.anisoLevel = 4;
            return t;
        }
        static Color32 Hex(int hex, byte a = 255) => new Color32((byte)((hex >> 16) & 255), (byte)((hex >> 8) & 255), (byte)(hex & 255), a);

        // Kettenglieder: in u-Richtung (entlang des Bandes) Platte, Steg, Fuge
        public static Texture2D TrackTex() => MakeTex(64, 64, (x, y) => x >= 60 ? Hex(0x111111) : x < 18 ? Hex(0x4a4a48) : x < 24 ? Hex(0x3a3a38) : Hex(0x2a2a2a));

        // Reifenprofil: schräge Stollen im Fischgrätmuster
        static Texture2D tread;
        public static Texture2D TreadTex()
        {
            if (tread != null) return tread;
            bool InQuad(float px, float py, Vector2 a, Vector2 b, Vector2 c, Vector2 d)
            {
                float S(Vector2 p, Vector2 q) => (q.x - p.x) * (py - p.y) - (q.y - p.y) * (px - p.x);
                float s1 = S(a, b), s2 = S(b, c), s3 = S(c, d), s4 = S(d, a);
                return (s1 >= 0 && s2 >= 0 && s3 >= 0 && s4 >= 0) || (s1 <= 0 && s2 <= 0 && s3 <= 0 && s4 <= 0);
            }
            return tread = MakeTex(64, 64, (x, y) =>
            {
                float px = x + 0.5f, py = y + 0.5f;
                for (int i = 0; i < 4; i++)
                {
                    if (InQuad(px, py, new Vector2(i * 16, 0), new Vector2(i * 16 + 8, 0), new Vector2(i * 16 + 16, 32), new Vector2(i * 16 + 8, 32))) return Hex(0x0c0c0c);
                    if (InQuad(px, py, new Vector2(i * 16 + 16, 32), new Vector2(i * 16 + 8, 32), new Vector2(i * 16, 64), new Vector2(i * 16 + 8, 64))) return Hex(0x0c0c0c);
                }
                return Hex(0x1e1e1e);
            });
        }

        // weicher runder Fleck (Staub, Rauch)
        static Texture2D softDot;
        public static Texture2D SoftDot()
        {
            if (softDot != null) return softDot;
            return softDot = MakeTex(64, 64, (x, y) =>
            {
                float d = Mathf.Sqrt((x + 0.5f - 32) * (x + 0.5f - 32) + (y + 0.5f - 32) * (y + 0.5f - 32)) / 32;
                // weich bis ganz auf null auslaufend: viele übereinanderliegende Flecken zeigen sonst einen harten Kreisrand
                float q = Mathf.Clamp01(1 - d * d), a = q * q;
                return new Color32(255, 255, 255, (byte)Mathf.RoundToInt(a * 255));
            }, false);
        }
    }

    // Maschinen-Materialien (wie MATS in models.js)
    public static class MATS
    {
        public static Material yellow, yellowDirty, orange, white, red, blue, dark, black, steel, chrome, rubber, glass, light, tail, beacon,
            bucketWear, concrete, drum, wood, green, tread;
        static bool init;
        public static void Init()
        {
            if (init) return;
            init = true;
            yellow = Mats.Std(0xe3a614, 0.5f, 0.15f);
            yellowDirty = Mats.Std(0xc79a2a, 0.75f, 0.1f);
            orange = Mats.Std(0xe2711d, 0.5f, 0.15f);
            white = Mats.Std(0xe9e9e4, 0.5f, 0.1f);
            red = Mats.Std(0xb3261e, 0.5f, 0.15f);
            blue = Mats.Std(0x2a5a9c, 0.5f, 0.2f);
            dark = Mats.Std(0x2d2d2d, 0.7f, 0.3f);
            black = Mats.Std(0x161616, 0.85f, 0.1f);
            steel = Mats.Std(0x8d8f91, 0.4f, 0.7f);
            chrome = Mats.Std(0xd0d4d8, 0.2f, 0.95f);
            rubber = Mats.Std(0x1b1b1b, 0.95f, 0);
            glass = Mats.Transparent(Mats.Std(0x1d2a33, 0.05f, 0), 0.45f);
            light = Mats.Emissive(Mats.Std(Color.white, 0.3f, 0), U.Col(0xfff1c8), 0.8f);
            tail = Mats.Emissive(Mats.Std(U.Col(0x550000), 1, 0), U.Col(0xff2010), 0.4f);
            beacon = Mats.Transparent(Mats.Emissive(Mats.Std(U.Col(0xff8a00), 1, 0), U.Col(0xff7a00), 0.3f), 0.9f);
            bucketWear = Mats.Std(0x5a5650, 0.6f, 0.5f);
            concrete = Mats.Std(0x9e9d98, 0.9f, 0);
            drum = Mats.Std(0xe8e8e2, 0.45f, 0.2f);
            wood = Mats.Std(0x9a7448, 0.9f, 0);
            green = Mats.Std(0x3c6e3a, 0.8f, 0);
            tread = Mats.Std(Color.white, 0.95f, 0);
            tread.SetTexture("_MainTex", Mats.TreadTex());
            tread.SetTextureScale("_MainTex", new Vector2(6, 1));
            // Maschinenteile werfen Schatten, empfangen aber keine (wie in der Browser-Fassung)
            foreach (var m in new[] { yellow, yellowDirty, orange, white, red, blue, dark, black, steel, chrome, rubber, glass, light, tail, beacon, bucketWear, concrete, drum, wood, green, tread })
                m.SetFloat("_RecvShadow", 0);
            glass.SetFloat("_Env", 3.2f);
            chrome.SetFloat("_Env", 1.4f);
            yellow.name = "Gelb"; dark.name = "Dunkel"; black.name = "Schwarz"; steel.name = "Stahl"; glass.name = "Glas";
        }
    }
}
