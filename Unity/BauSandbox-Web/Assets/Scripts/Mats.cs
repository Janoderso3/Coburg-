// Materialien und Objekte: Lambert-ähnliche Materialien (Bau/Lit) wie MeshLambertMaterial der Browser-Fassung.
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
    }
}
