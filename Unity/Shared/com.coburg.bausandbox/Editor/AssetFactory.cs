using System;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace BauSandbox.EditorTools
{
    /// <summary>
    /// Erzeugt alle Material-, Textur- und Terrain-Assets aus den Laufzeit-Definitionen (Mats.All, TerrainLayers.Full).
    /// Die Render-Pipeline-spezifischen Feinheiten (Transparenz, Emission) erledigt ein Rückruf des jeweiligen Projekts.
    /// </summary>
    public static class AssetFactory
    {
        public const string Root = "Assets/BauSandbox/Generated";
        public const string TexDir = Root + "/Textures";
        public const string MatDir = "Assets/Resources/BauSandbox/Materials";
        public const string LayerDir = "Assets/Resources/BauSandbox/TerrainLayers";

        public static void EnsureDir(string path)
        {
            var parts = path.Split('/');
            string cur = parts[0];
            for (int i = 1; i < parts.Length; i++)
            {
                string next = cur + "/" + parts[i];
                if (!AssetDatabase.IsValidFolder(next)) AssetDatabase.CreateFolder(cur, parts[i]);
                cur = next;
            }
        }

        public static Texture2D SaveTex(Color[] px, int size, string name, bool normal, bool linear)
        {
            EnsureDir(TexDir);
            string path = $"{TexDir}/{name}.png";
            var t = new Texture2D(size, size, TextureFormat.RGBA32, false, linear);
            t.SetPixels(px);
            t.Apply();
            File.WriteAllBytes(path, t.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(t);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            var imp = (TextureImporter)AssetImporter.GetAtPath(path);
            imp.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
            imp.sRGBTexture = !linear && !normal;
            imp.mipmapEnabled = true;
            imp.anisoLevel = 8;
            imp.wrapMode = TextureWrapMode.Repeat;
            imp.filterMode = FilterMode.Trilinear;
            imp.maxTextureSize = Mathf.Max(256, size);
            imp.textureCompression = TextureImporterCompression.CompressedHQ;
            imp.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        /// <summary>Alle Fahrzeug-, Gebäude- und Umgebungsmaterialien.</summary>
        public static void CreateMaterials(Shader lit, int texSize, Action<Material, MatDef> finalize)
        {
            EnsureDir(MatDir);
            bool hdrp = lit.name.StartsWith("HDRP");
            foreach (var d in Mats.All)
            {
                Texture2D alb = null, nrm = null, mask = null;
                if (d.tex != TexKind.None && d.tex != TexKind.Glass)
                {
                    var r = ProcTex.Make(d.tex, Color.white, texSize);
                    alb = SaveTex(r.albedo, texSize, d.key + "_albedo", false, false);
                    nrm = SaveTex(ProcTex.NormalFromHeight(r.height, texSize, d.normalStrength * texSize / 256f), texSize, d.key + "_normal", true, true);
                    mask = SaveTex(ProcTex.MaskMap(r, d.metallic), texSize, d.key + "_mask", false, true);
                }
                string path = $"{MatDir}/{d.key}.mat";
                var m = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (!m) { m = new Material(lit); AssetDatabase.CreateAsset(m, path); }
                m.shader = lit;
                m.enableInstancing = true;
                Set(m, "_BaseColor", d.color);
                Set(m, "_Color", d.color);
                SetF(m, "_Metallic", d.metallic);
                SetF(m, "_Smoothness", d.smooth);
                if (alb)
                {
                    SetT(m, hdrp ? "_BaseColorMap" : "_BaseMap", alb);
                    SetT(m, hdrp ? "_NormalMap" : "_BumpMap", nrm);
                    m.EnableKeyword("_NORMALMAP");
                    SetF(m, hdrp ? "_NormalScale" : "_BumpScale", 1f);
                    if (hdrp)
                    {
                        SetT(m, "_MaskMap", mask);
                        m.EnableKeyword("_MASKMAP");
                        SetF(m, "_MetallicRemapMax", d.metallic);
                        SetF(m, "_SmoothnessRemapMin", 0f);
                        SetF(m, "_SmoothnessRemapMax", Mathf.Clamp01(d.smooth * 1.5f));
                        SetF(m, "_AORemapMin", 0.35f);
                    }
                    m.mainTextureScale = new Vector2(1f / d.tile, 1f / d.tile);
                    if (m.HasProperty("_BaseColorMap")) m.SetTextureScale("_BaseColorMap", m.mainTextureScale);
                    if (m.HasProperty("_BaseMap")) m.SetTextureScale("_BaseMap", m.mainTextureScale);
                }
                finalize?.Invoke(m, d);
                EditorUtility.SetDirty(m);
            }
            AssetDatabase.SaveAssets();
        }

        /// <summary>Terrain-Schichten mit großen Texturen (Albedo, Normal, Maske).</summary>
        public static void CreateTerrainLayers(int texSize)
        {
            EnsureDir(LayerDir);
            foreach (var d in TerrainLayers.Full)
            {
                var r = ProcTex.Make(d.tex, d.color, texSize);
                var alb = SaveTex(r.albedo, texSize, "terrain_" + d.key + "_albedo", false, false);
                var nrm = SaveTex(ProcTex.NormalFromHeight(r.height, texSize, 5f * texSize / 256f), texSize, "terrain_" + d.key + "_normal", true, true);
                var mask = SaveTex(ProcTex.MaskMap(r, 0f), texSize, "terrain_" + d.key + "_mask", false, true);
                string path = $"{LayerDir}/{d.key}.terrainlayer";
                var l = AssetDatabase.LoadAssetAtPath<TerrainLayer>(path);
                if (!l) { l = new TerrainLayer(); AssetDatabase.CreateAsset(l, path); }
                l.diffuseTexture = alb;
                l.normalMapTexture = nrm;
                l.maskMapTexture = mask;
                l.tileSize = new Vector2(d.tile, d.tile);
                l.smoothness = d.smooth;
                l.normalScale = 1f;
                l.maskMapRemapMax = new Vector4(0, 1, 1, Mathf.Clamp01(d.smooth * 2f));
                EditorUtility.SetDirty(l);
            }
            AssetDatabase.SaveAssets();
        }

        public static Material CreateSimpleMaterial(string key, Shader sh)
        {
            EnsureDir(MatDir);
            string path = $"{MatDir}/{key}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!m) { m = new Material(sh); AssetDatabase.CreateAsset(m, path); }
            m.shader = sh;
            EditorUtility.SetDirty(m);
            return m;
        }

        /// <summary>
        /// Grasbüschel für das Terrain: Halm-Textur mit Alpha, Mesh aus drei gekreuzten, leicht gebogenen Flächen,
        /// Material mit Alpha-Clipping (beidseitig). Wird als Prefab unter Resources abgelegt.
        /// </summary>
        public static GameObject CreateGrass(Shader lit, Action<Material> finalize)
        {
            EnsureDir("Assets/Resources/BauSandbox");
            EnsureDir(Root);
            // --- Textur: Halme ---
            const int S = 256;
            var px = new Color[S * S];
            for (int i = 0; i < px.Length; i++) px[i] = new Color(0.25f, 0.35f, 0.12f, 0f);
            var rnd = new System.Random(5);
            for (int b = 0; b < 90; b++)
            {
                float bx = (float)rnd.NextDouble() * S;
                float height = (0.45f + 0.55f * (float)rnd.NextDouble()) * (S - 2);
                float w0 = 2.5f + 3.5f * (float)rnd.NextDouble();
                float bend = ((float)rnd.NextDouble() - 0.5f) * 40f;
                float hue = (float)rnd.NextDouble();
                var baseC = Color.Lerp(new Color(0.16f, 0.27f, 0.07f), new Color(0.24f, 0.33f, 0.1f), hue);
                var tipC = Color.Lerp(new Color(0.5f, 0.6f, 0.22f), new Color(0.66f, 0.64f, 0.34f), hue * hue);
                for (int y = 0; y < (int)height; y++)
                {
                    float t = y / height;
                    float cx = bx + bend * t * t;
                    float hw = w0 * (1f - t) * 0.5f + 0.4f;
                    for (int x = (int)(cx - hw - 1); x <= (int)(cx + hw + 1); x++)
                    {
                        int xx = ((x % S) + S) % S;
                        float d = Mathf.Abs(x + 0.5f - cx);
                        float a = Mathf.Clamp01(hw + 0.5f - d);
                        if (a <= 0) continue;
                        int k = y * S + xx;
                        var c = Color.Lerp(baseC, tipC, t) * (0.85f + 0.3f * (1f - d / (hw + 0.5f)));
                        c.a = Mathf.Max(px[k].a, a);
                        px[k] = c;
                    }
                }
            }
            var tex = SaveTex(px, S, "grass_blades", false, false);
            string tp = AssetDatabase.GetAssetPath(tex);
            var imp = (TextureImporter)AssetImporter.GetAtPath(tp);
            imp.alphaIsTransparency = true;
            imp.wrapMode = TextureWrapMode.Clamp;
            imp.mipMapsPreserveCoverage = true;
            imp.alphaTestReferenceValue = 0.45f;
            imp.SaveAndReimport();
            tex = AssetDatabase.LoadAssetAtPath<Texture2D>(tp);
            // --- Mesh: drei gekreuzte Flächen, Normalen nach oben (weiches Licht wie bei Wiesen) ---
            var verts = new System.Collections.Generic.List<Vector3>();
            var uvs = new System.Collections.Generic.List<Vector2>();
            var nrm = new System.Collections.Generic.List<Vector3>();
            var tris = new System.Collections.Generic.List<int>();
            const float W = 0.55f, H = 0.42f;
            for (int q = 0; q < 3; q++)
            {
                float a = q * Mathf.PI / 3f + 0.3f;
                var dir = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
                var lean = new Vector3(-dir.z, 0, dir.x) * 0.06f * (q - 1);
                int b0 = verts.Count;
                for (int r = 0; r <= 2; r++)
                {
                    float t = r / 2f;
                    var off = lean * t * t + Vector3.up * H * t;
                    verts.Add(-dir * W * 0.5f + off); uvs.Add(new Vector2(0, t));
                    verts.Add(dir * W * 0.5f + off); uvs.Add(new Vector2(1, t));
                    nrm.Add(Vector3.up); nrm.Add(Vector3.up);
                }
                for (int r = 0; r < 2; r++)
                {
                    int i0 = b0 + r * 2;
                    tris.AddRange(new[] { i0, i0 + 2, i0 + 1, i0 + 1, i0 + 2, i0 + 3 });
                }
            }
            string meshPath = Root + "/grass_mesh.asset";
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(meshPath);
            if (!mesh) { mesh = new Mesh(); AssetDatabase.CreateAsset(mesh, meshPath); }
            mesh.Clear();
            mesh.SetVertices(verts); mesh.SetUVs(0, uvs); mesh.SetNormals(nrm); mesh.SetTriangles(tris, 0);
            mesh.RecalculateBounds();
            mesh.RecalculateTangents();
            EditorUtility.SetDirty(mesh);
            // --- Material ---
            var m = CreateSimpleMaterial("grass", lit);
            m.enableInstancing = true;
            bool hdrp = lit.name.StartsWith("HDRP");
            SetT(m, hdrp ? "_BaseColorMap" : "_BaseMap", tex);
            Set(m, "_BaseColor", Color.white);
            SetF(m, "_Smoothness", 0.15f);
            SetF(m, "_AlphaCutoffEnable", 1f);
            SetF(m, "_AlphaClip", 1f);
            SetF(m, "_AlphaCutoff", 0.45f);
            SetF(m, "_Cutoff", 0.45f);
            SetF(m, "_DoubleSidedEnable", 1f);
            SetF(m, "_DoubleSidedNormalMode", 2f);
            SetF(m, "_Cull", 0f);
            SetF(m, "_CullMode", 0f);
            m.EnableKeyword("_ALPHATEST_ON");
            m.EnableKeyword("_DOUBLESIDED_ON");
            finalize?.Invoke(m);
            EditorUtility.SetDirty(m);
            // --- Prefab ---
            var go = new GameObject("Grass");
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = m;
            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            mr.receiveShadows = true;
            var prefab = PrefabUtility.SaveAsPrefabAsset(go, "Assets/Resources/BauSandbox/Grass.prefab");
            UnityEngine.Object.DestroyImmediate(go);
            AssetDatabase.SaveAssets();
            return prefab;
        }

        public static Texture2D DustTexture()
        {
            var t = SoilFX.SoftDot();
            var px = t.GetPixels();
            return SaveTex(px, t.width, "dust_softdot", false, false);
        }

        static void Set(Material m, string p, Color c) { if (m.HasProperty(p)) m.SetColor(p, c); }
        static void SetF(Material m, string p, float v) { if (m.HasProperty(p)) m.SetFloat(p, v); }
        static void SetT(Material m, string p, Texture t) { if (t && m.HasProperty(p)) m.SetTexture(p, t); }
    }

    /// <summary>Gemeinsame Build-Schritte.</summary>
    public static class BuildCommon
    {
        public const string ScenePath = "Assets/Scenes/Main.unity";

        public static void PlayerBasics(string product)
        {
            PlayerSettings.companyName = "Coburg";
            PlayerSettings.productName = product;
            PlayerSettings.bundleVersion = "1.0.0";
            PlayerSettings.colorSpace = ColorSpace.Linear;
            // Altes Eingabesystem aktivieren (beide)
            var ps = Unsupported.GetSerializedAssetInterfaceSingleton("PlayerSettings");
            var so = new SerializedObject(ps);
            var p = so.FindProperty("activeInputHandler");
            if (p != null) { p.intValue = 2; so.ApplyModifiedProperties(); }
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
        }

        public static bool Build(BuildTarget target, BuildTargetGroup group, string outPath)
        {
            if (EditorUserBuildSettings.activeBuildTarget != target) EditorUserBuildSettings.SwitchActiveBuildTarget(group, target);
            var opts = new BuildPlayerOptions { scenes = new[] { ScenePath }, locationPathName = outPath, target = target, options = BuildOptions.None };
            var report = BuildPipeline.BuildPlayer(opts);
            bool ok = report.summary.result == UnityEditor.Build.Reporting.BuildResult.Succeeded;
            Debug.Log($"[Bau-Sandbox] Build {target}: {report.summary.result}, {report.summary.totalErrors} Fehler, Größe {report.summary.totalSize / 1048576} MB -> {outPath}");
            return ok;
        }

        public static void ExitIfBatch(bool ok)
        {
            if (Application.isBatchMode) EditorApplication.Exit(ok ? 0 : 1);
        }
    }
}
