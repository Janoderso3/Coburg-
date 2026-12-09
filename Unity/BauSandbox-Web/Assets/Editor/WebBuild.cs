// Einrichtung und Build der WebGL-Fassung (URP). Aufruf ohne Oberfläche:
//   Unity -batchmode -quit -projectPath Unity/BauSandbox-Web -executeMethod WebBuild.Build -logFile build.log
using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public static class WebBuild
{
    const string ScenePath = "Assets/Main.unity";
    const string RpDir = "Assets/Settings";

    [MenuItem("Bau-Sandbox/1 Einrichten")]
    public static void Setup()
    {
        Directory.CreateDirectory(RpDir);
        // Render-Pipeline: URP mit weichen Schatten in Kaskaden
        var rendererData = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(RpDir + "/Renderer.asset");
        if (rendererData == null)
        {
            rendererData = ScriptableObject.CreateInstance<UniversalRendererData>();
            AssetDatabase.CreateAsset(rendererData, RpDir + "/Renderer.asset");
        }
        rendererData.postProcessData = AssetDatabase.LoadAssetAtPath<PostProcessData>("Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset");
        EditorUtility.SetDirty(rendererData);
        var rp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(RpDir + "/URP.asset");
        if (rp == null)
        {
            rp = UniversalRenderPipelineAsset.Create(rendererData);
            AssetDatabase.CreateAsset(rp, RpDir + "/URP.asset");
        }
        rp.supportsHDR = false; // Tonwerte im Shader wie three.js
        rp.msaaSampleCount = 4;
        rp.renderScale = 1f;
        rp.shadowDistance = 140f;
        rp.shadowCascadeCount = 3;
        rp.cascade3Split = new Vector2(0.12f, 0.4f);
        rp.shadowDepthBias = 1.0f;
        rp.shadowNormalBias = 0.6f;
        rp.supportsCameraDepthTexture = true;
        rp.supportsCameraOpaqueTexture = false;
        var so = new SerializedObject(rp);
        SetProp(so, "m_MainLightShadowmapResolution", 2048);
        SetProp(so, "m_MainLightShadowsSupported", true);
        SetProp(so, "m_SoftShadowsSupported", true);
        SetProp(so, "m_AdditionalLightsRenderingMode", 0);
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(rp);
        GraphicsSettings.defaultRenderPipeline = rp;
        // Instanzen-Varianten behalten: die Materialien entstehen erst im Spiel (Bäume, Gras, Steine)
        var gs = new SerializedObject(GraphicsSettings.GetGraphicsSettings());
        SetProp(gs, "m_InstancingStripping", 2);
        gs.ApplyModifiedPropertiesWithoutUndo();
        for (int i = 0; i < QualitySettings.names.Length; i++)
        {
            QualitySettings.SetQualityLevel(i, false);
            QualitySettings.renderPipeline = rp;
        }

        // Spieler-Einstellungen für den Browser
        PlayerSettings.companyName = "Coburg";
        PlayerSettings.productName = "Bau-Sandbox";
        PlayerSettings.colorSpace = ColorSpace.Linear;
        PlayerSettings.WebGL.template = "PROJECT:Bau";
        PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Gzip;
        PlayerSettings.WebGL.decompressionFallback = true;
        PlayerSettings.WebGL.dataCaching = false;
        PlayerSettings.WebGL.exceptionSupport = WebGLExceptionSupport.ExplicitlyThrownExceptionsOnly; // URP fängt intern Ausnahmen ab
        PlayerSettings.WebGL.wasm2023 = true; // native WebAssembly-Ausnahmen und SIMD (schneller)
        SetWebCodeOptimization("RuntimeSpeed"); // auf Laufzeit optimieren (iPhone), nicht auf kurze Bauzeit
        PlayerSettings.WebGL.memorySize = 512;
        PlayerSettings.WebGL.nameFilesAsHashes = false;
        PlayerSettings.WebGL.showDiagnostics = false;
        PlayerSettings.SetManagedStrippingLevel(UnityEditor.Build.NamedBuildTarget.WebGL, ManagedStrippingLevel.Low);
        PlayerSettings.SplashScreen.show = false; // kein Unity-Vorspann, eigener Ladebalken
        PlayerSettings.SplashScreen.showUnityLogo = false;
        PlayerSettings.runInBackground = true;
        var gso = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/ProjectSettings.asset")[0]);
        SetProp(gso, "webGLMaximumMemorySize", 2048);
        SetProp(gso, "webGLInitialMemorySize", 512);
        gso.ApplyModifiedPropertiesWithoutUndo();

        // Szene: nur ein Startobjekt, alles andere entsteht im Spiel
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        var go = new GameObject("Spiel");
        go.AddComponent<Bau.Game>();
        EditorSceneManager.SaveScene(scene, ScenePath);
        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
        AssetDatabase.SaveAssets();
        Debug.Log("WebBuild: eingerichtet");
    }

    // UnityEditor.WebGL.UserBuildSettings.codeOptimization liegt im Web-Modul: über Reflexion setzen
    static void SetWebCodeOptimization(string value)
    {
        foreach (var asm in System.AppDomain.CurrentDomain.GetAssemblies())
        {
            var t = asm.GetType("UnityEditor.WebGL.UserBuildSettings");
            var prop = t?.GetProperty("codeOptimization", System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Static);
            if (prop == null) continue;
            var before = prop.GetValue(null);
            prop.SetValue(null, System.Enum.Parse(prop.PropertyType, value));
            Debug.Log($"WebBuild: Code-Optimierung {before} -> {prop.GetValue(null)}");
            return;
        }
        Debug.LogWarning("WebBuild: Einstellung für die Code-Optimierung nicht gefunden");
    }

    static void SetProp(SerializedObject so, string name, int v)
    {
        var p = so.FindProperty(name);
        if (p == null) { Debug.LogWarning("WebBuild: Eigenschaft fehlt: " + name); return; }
        p.intValue = v;
    }
    static void SetProp(SerializedObject so, string name, bool v)
    {
        var p = so.FindProperty(name);
        if (p == null) { Debug.LogWarning("WebBuild: Eigenschaft fehlt: " + name); return; }
        p.boolValue = v;
    }

    [MenuItem("Bau-Sandbox/2 WebGL bauen")]
    public static void Build()
    {
        Setup();
        string outDir = Path.GetFullPath(Path.Combine(Application.dataPath, "../Builds/WebGL"));
        if (Directory.Exists(outDir)) Directory.Delete(outDir, true);
        var opts = new BuildPlayerOptions
        {
            scenes = new[] { ScenePath },
            locationPathName = outDir,
            target = BuildTarget.WebGL,
            options = BuildOptions.None,
        };
        BuildReport r = BuildPipeline.BuildPlayer(opts);
        Debug.Log($"WebBuild: Ergebnis {r.summary.result}, {r.summary.totalSize / 1048576f:F1} MB, {r.summary.totalTime}");
        if (r.summary.result != BuildResult.Succeeded) { EditorApplication.Exit(1); return; }
        RenameForArtifact(outDir);
    }

    // Die Veröffentlichung nimmt nur bekannte Dateiendungen an. Der Unity-Lader erkennt die gzip-Packung
    // am Inhalt und lädt alle drei Dateien selbst, darum dürfen sie auf .wasm enden.
    static void RenameForArtifact(string outDir)
    {
        string build = Path.Combine(outDir, "Build");
        string page = Path.Combine(outDir, "index.html");
        string html = File.ReadAllText(page);
        foreach (var (from, to) in new[] { ("WebGL.data.unityweb", "WebGL.data.wasm"), ("WebGL.framework.js.unityweb", "WebGL.framework.wasm"), ("WebGL.wasm.unityweb", "WebGL.code.wasm") })
        {
            File.Move(Path.Combine(build, from), Path.Combine(build, to));
            html = html.Replace("Build/" + from, "Build/" + to);
        }
        File.WriteAllText(page, html);
        Debug.Log("WebBuild: Dateien für die Veröffentlichung umbenannt");
    }
}
