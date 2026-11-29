using System.Collections.Generic;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;
using UnityEditor.Rendering.HighDefinition;
using BauSandbox;
using BauSandbox.EditorTools;

/// <summary>
/// PC-Variante (HDRP, höchste Grafik): richtet drei Grafikstufen, Materialien, Gras, physikalischen Himmel,
/// Volumenwolken, volumetrischen Nebel, Schatten (PCSS), SSGI, Spiegelungen und Nachbearbeitung ein und baut das Spiel.
/// Menü: Bau-Sandbox → 1 Alles einrichten / 2 Windows-Spiel bauen.
/// Kommandozeile: Unity -batchmode -projectPath . -executeMethod PcSetup.BuildWindows -logFile build.log
/// </summary>
public static class PcSetup
{
    const string Dir = "Assets/BauSandbox/Settings";
    static readonly string[] TierNames = { "Mittel", "Hoch", "Ultra" };

    [MenuItem("Bau-Sandbox/1  Alles einrichten (PC, HDRP)", priority = 1)]
    public static void SetupAll()
    {
        AssetFactory.EnsureDir(Dir);
        var assets = EnsurePipeline();
        var lit = Shader.Find("HDRP/Lit");
        AssetFactory.CreateMaterials(lit, 1024, Finalize);
        AssetFactory.CreateTerrainLayers(2048);
        var terrainMat = AssetFactory.CreateSimpleMaterial("terrain", Shader.Find("HDRP/TerrainLit"));
        // Höhenbasiertes Überblenden der Bodenschichten (Steine/Krümel ragen aus der Erde)
        if (terrainMat.HasProperty("_EnableHeightBlend")) { terrainMat.SetFloat("_EnableHeightBlend", 1); terrainMat.EnableKeyword("_TERRAIN_BLEND_HEIGHT"); }
        if (terrainMat.HasProperty("_HeightTransition")) terrainMat.SetFloat("_HeightTransition", 0.15f);
        if (terrainMat.HasProperty("_EnableInstancedPerPixelNormal")) terrainMat.SetFloat("_EnableInstancedPerPixelNormal", 1);
        HDMaterial.ValidateMaterial(terrainMat);
        Safe("Gras", () => AssetFactory.CreateGrass(lit, m => HDMaterial.ValidateMaterial(m)));
        var dust = AssetFactory.CreateSimpleMaterial("dust", Shader.Find("HDRP/Unlit"));
        dust.SetTexture("_UnlitColorMap", AssetFactory.DustTexture());
        dust.SetColor("_UnlitColor", Color.white);
        dust.SetFloat("_SurfaceType", 1);
        dust.SetFloat("_BlendMode", 0);
        dust.SetFloat("_EnableFogOnTransparent", 1);
        HDMaterial.ValidateMaterial(dust);
        CreateScene();
        BuildCommon.PlayerBasics("Bau-Sandbox");
        PlayerSettings.SetGraphicsAPIs(BuildTarget.StandaloneWindows64, new[] { GraphicsDeviceType.Direct3D12, GraphicsDeviceType.Direct3D11 });
        PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.StandaloneLinux64, false);
        PlayerSettings.SetGraphicsAPIs(BuildTarget.StandaloneLinux64, new[] { GraphicsDeviceType.Vulkan });
        PlayerSettings.colorSpace = ColorSpace.Linear;
        PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow;
        PlayerSettings.runInBackground = true;
        AssetDatabase.SaveAssets();
        Debug.Log("[Bau-Sandbox] PC-Projekt eingerichtet: " + string.Join(", ", TierNames) + " (Standard: Ultra).");
    }

    /// <summary>Ein optionaler Schritt darf den Build nicht verhindern: Fehler werden protokolliert, es geht weiter.</summary>
    static void Safe(string what, System.Action a)
    {
        try { a(); }
        catch (System.Exception e) { Debug.LogWarning($"[Bau-Sandbox] Schritt '{what}' übersprungen: {e}"); }
    }

    [MenuItem("Bau-Sandbox/2  Windows-Spiel bauen", priority = 2)]
    public static void BuildWindows()
    {
        SetupAll();
        bool ok = BuildCommon.Build(BuildTarget.StandaloneWindows64, BuildTargetGroup.Standalone, "Builds/Windows/Bau-Sandbox.exe");
        BuildCommon.ExitIfBatch(ok);
    }

    /// <summary>Linux-Build (nur zum Testen in der Cloud: gleiche Szene, gleiche Shader).</summary>
    public static void BuildLinux()
    {
        SetupAll();
        bool ok = BuildCommon.Build(BuildTarget.StandaloneLinux64, BuildTargetGroup.Standalone, "Builds/Linux/Bau-Sandbox.x86_64");
        BuildCommon.ExitIfBatch(ok);
    }

    static void Finalize(Material m, MatDef d)
    {
        if (d.transparent)
        {
            m.SetFloat("_SurfaceType", 1);
            m.SetFloat("_BlendMode", 0);
            m.SetFloat("_EnableBlendModePreserveSpecularLighting", 1);
            m.SetFloat("_TransparentWritingMotionVec", 0);
            m.SetColor("_BaseColor", d.color);
        }
        if (d.emissionIntensity > 0)
        {
            m.SetColor("_EmissiveColorLDR", d.emission);
            m.SetFloat("_UseEmissiveIntensity", 1);
            m.SetFloat("_EmissiveIntensityUnit", 0);
            m.SetFloat("_EmissiveIntensity", d.emissionIntensity);
            m.SetColor("_EmissiveColor", d.emission * d.emissionIntensity);
        }
        // spiegelnde Glanzlichter auf Lack und Glas realistischer (Fresnel über Mikroschatten)
        if (m.HasProperty("_SpecularOcclusionMode")) m.SetFloat("_SpecularOcclusionMode", 2);
        HDMaterial.ValidateMaterial(m);
    }

    // ---------------- Render-Pipeline und Grafikstufen ----------------
    static HDRenderPipelineAsset[] EnsurePipeline()
    {
        var res = new HDRenderPipelineAsset[3];
        for (int t = 0; t < 3; t++)
        {
            string path = $"{Dir}/HDRP {TierNames[t]}.asset";
            var a = AssetDatabase.LoadAssetAtPath<HDRenderPipelineAsset>(path);
            if (!a)
            {
                a = ScriptableObject.CreateInstance<HDRenderPipelineAsset>();
                AssetDatabase.CreateAsset(a, path);
            }
            Configure(a, t);
            EditorUtility.SetDirty(a);
            res[t] = a;
        }
        GraphicsSettings.defaultRenderPipeline = res[2];
        Safe("Grafikstufen", () => SetQualityLevels(res));
        // HDRP-Globaleinstellungen sicherstellen (sonst fehlen im Batch-Build Standard-Ressourcen)
        // Klasse ist in HDRP 17 nicht öffentlich: per Reflexion über den Typnamen
        var gsType = typeof(HDRenderPipelineAsset).Assembly.GetType("UnityEngine.Rendering.HighDefinition.HDRenderPipelineGlobalSettings");
        var ensure = gsType?.GetMethod("Ensure", BindingFlags.NonPublic | BindingFlags.Static);
        try { ensure?.Invoke(null, new object[] { true }); } catch (System.Exception e) { Debug.LogWarning("[Bau-Sandbox] HDRP-Globaleinstellungen: " + e.Message); }
        AssetDatabase.SaveAssets();
        return res;
    }

    /// <summary>tier 0 = Mittel, 1 = Hoch, 2 = Ultra.</summary>
    static void Configure(HDRenderPipelineAsset a, int tier)
    {
        var s = a.currentPlatformRenderPipelineSettings;
        s.colorBufferFormat = tier == 2 ? RenderPipelineSettings.ColorBufferFormat.R16G16B16A16 : RenderPipelineSettings.ColorBufferFormat.R11G11B10;
        s.supportedLitShaderMode = RenderPipelineSettings.SupportedLitShaderMode.DeferredOnly;
        s.supportSSAO = true;
        s.supportSSR = tier >= 1;
        s.supportSSRTransparent = tier >= 2;
        s.supportSSGI = tier >= 2;
        s.supportVolumetrics = true;
        s.supportVolumetricClouds = tier >= 1;
        s.supportMotionVectors = true;
        s.supportDecals = true;
        s.supportShadowMask = false;
        s.supportSubsurfaceScattering = false;
        s.supportDistortion = false;
        s.supportTransparentBackface = false;
        s.supportRayTracing = false;
        s.supportWater = false;
        s.supportDataDrivenLensFlare = true;
        s.supportScreenSpaceLensFlare = tier >= 1;
        s.msaaSampleCount = MSAASamples.None;
        // Schatten: Ultra mit großer Kaskadenauflösung und weichen Kontakt-Halbschatten (PCSS)
        var sh = s.hdShadowInitParams;
        sh.maxDirectionalShadowMapResolution = tier == 2 ? 4096 : 2048;
        sh.directionalShadowsDepthBits = DepthBits.Depth32;
        sh.directionalShadowFilteringQuality = tier == 0 ? HDShadowFilteringQuality.Medium : HDShadowFilteringQuality.High;
        sh.punctualShadowFilteringQuality = tier == 0 ? HDShadowFilteringQuality.Medium : HDShadowFilteringQuality.High;
        sh.supportScreenSpaceShadows = tier >= 2;
        sh.maxScreenSpaceShadowSlots = 4;
        sh.maxShadowRequests = 128;
        s.hdShadowInitParams = sh;
        // Hochskalierung: Mittel/Hoch mit DLSS (NVIDIA) oder FSR2 (alle Karten), Ultra in voller Auflösung
        var dr = s.dynamicResolutionSettings;
        dr.enabled = tier < 2;
        dr.dynResType = DynamicResolutionType.Hardware;
        dr.advancedUpscalersByPriority = new List<AdvancedUpscalers> { AdvancedUpscalers.DLSS, AdvancedUpscalers.FSR2 };
        dr.DLSSUseOptimalSettings = true;
        dr.DLSSPerfQualitySetting = tier == 0 ? 1u : 2u;     // Balanced / Maximum Quality
        dr.FSR2UseOptimalSettings = true;
        dr.FSR2QualitySetting = tier == 0 ? 1u : 0u;         // Balanced / Quality
        dr.minPercentage = tier == 0 ? 58f : 67f;
        dr.maxPercentage = 100f;
        dr.forceResolution = false;
        s.dynamicResolutionSettings = dr;
        a.currentPlatformRenderPipelineSettings = s;
    }

    static void SetQualityLevels(HDRenderPipelineAsset[] assets)
    {
        var qsAsset = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/QualitySettings.asset");
        if (qsAsset == null || qsAsset.Length == 0) { Debug.LogWarning("[Bau-Sandbox] QualitySettings nicht gefunden."); return; }
        var so = new SerializedObject(qsAsset[0]);
        var arr = so.FindProperty("m_QualitySettings");
        arr.arraySize = 3;
        for (int i = 0; i < 3; i++)
        {
            var e = arr.GetArrayElementAtIndex(i);
            e.FindPropertyRelative("name").stringValue = TierNames[i];
            var rp = e.FindPropertyRelative("customRenderPipeline");
            if (rp != null) rp.objectReferenceValue = assets[i];
            var vs = e.FindPropertyRelative("vSyncCount");
            if (vs != null) vs.intValue = 1;
            var lod = e.FindPropertyRelative("lodBias");
            if (lod != null) lod.floatValue = i == 2 ? 2.5f : i == 1 ? 1.5f : 1f;
            var aniso = e.FindPropertyRelative("anisotropicTextures");
            if (aniso != null) aniso.intValue = 2; // überall erzwingen
            var tq = e.FindPropertyRelative("globalTextureMipmapLimit");
            if (tq != null) tq.intValue = 0;
            var tmq = e.FindPropertyRelative("textureQuality");
            if (tmq != null) tmq.intValue = 0;
        }
        so.FindProperty("m_CurrentQuality").intValue = 2;
        var def = so.FindProperty("m_PerPlatformDefaultQuality");
        if (def != null)
            for (int i = 0; i < def.arraySize; i++)
            {
                var p = def.GetArrayElementAtIndex(i);
                var v = p.FindPropertyRelative("second");
                if (v != null) v.intValue = 2;
            }
        so.ApplyModifiedPropertiesWithoutUndo();
        QualitySettings.SetQualityLevel(2, true);
    }

    // ---------------- Himmel, Licht, Nachbearbeitung ----------------
    static VolumeProfile CreateProfile()
    {
        string path = Dir + "/Himmel und Nachbearbeitung.asset";
        var old = AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
        if (old) AssetDatabase.DeleteAsset(path);
        var p = ScriptableObject.CreateInstance<VolumeProfile>();
        AssetDatabase.CreateAsset(p, path);
        var ve = p.Add<VisualEnvironment>(true);
        ve.skyType.Override((int)SkyType.PhysicallyBased);
        ve.cloudType.Override(0);
        ve.skyAmbientMode.Override(SkyAmbientMode.Dynamic);
        var sky = p.Add<PhysicallyBasedSky>(true);
        sky.groundTint.Override(new Color(0.42f, 0.45f, 0.32f));
        var exp = p.Add<Exposure>(true);
        exp.mode.Override(ExposureMode.AutomaticHistogram);
        exp.limitMin.Override(9f);
        exp.limitMax.Override(15f);
        exp.compensation.Override(0.35f);
        exp.adaptationSpeedDarkToLight.Override(1.2f);
        exp.adaptationSpeedLightToDark.Override(1.8f);
        // Dunst über der Landschaft + volumetrisches Licht (Staub in der Luft)
        var fog = p.Add<Fog>(true);
        fog.enabled.Override(true);
        fog.meanFreePath.Override(900f);
        fog.baseHeight.Override(0f);
        fog.maximumHeight.Override(120f);
        fog.enableVolumetricFog.Override(true);
        fog.albedo.Override(new Color(0.92f, 0.9f, 0.86f));
        fog.anisotropy.Override(0.55f);
        fog.depthExtent.Override(140f);
        fog.quality.Override(2);
        var clouds = p.Add<VolumetricClouds>(true);
        clouds.enable.Override(true);
        clouds.cloudPreset = VolumetricClouds.CloudPresets.Sparse;
        // Umgebungsverdeckung, indirektes Licht (SSGI), Spiegelungen, Kontakt- und Mikroschatten
        var ao = p.Add<ScreenSpaceAmbientOcclusion>(true);
        ao.intensity.Override(1.25f);
        ao.radius.Override(1.6f);
        ao.quality.Override(2);
        var gi = p.Add<GlobalIllumination>(true);
        gi.enable.Override(true);
        gi.quality.Override(2);
        var ssr = p.Add<ScreenSpaceReflection>(true);
        ssr.enabled.Override(true);
        ssr.quality.Override(2);
        var cs = p.Add<ContactShadows>(true);
        cs.enable.Override(true);
        cs.length.Override(0.35f);
        cs.opacity.Override(0.9f);
        var ms = p.Add<MicroShadowing>(true);
        ms.enable.Override(true);
        ms.opacity.Override(0.85f);
        var sh = p.Add<HDShadowSettings>(true);
        sh.maxShadowDistance.Override(220f);
        sh.cascadeShadowSplitCount.Override(4);
        // Kamera-Look: filmisches Tonemapping, leichte Farbkorrektur, dezentes Bloom und Bewegungsunschärfe
        var tm = p.Add<Tonemapping>(true);
        tm.mode.Override(TonemappingMode.ACES);
        var ca = p.Add<ColorAdjustments>(true);
        ca.contrast.Override(8f);
        ca.saturation.Override(6f);
        var wb = p.Add<WhiteBalance>(true);
        wb.temperature.Override(4f);
        var bloom = p.Add<Bloom>(true);
        bloom.intensity.Override(0.1f);
        bloom.scatter.Override(0.65f);
        bloom.quality.Override(2);
        var vig = p.Add<Vignette>(true);
        vig.intensity.Override(0.16f);
        vig.smoothness.Override(0.45f);
        var chr = p.Add<ChromaticAberration>(true);
        chr.intensity.Override(0.04f);
        var mb = p.Add<MotionBlur>(true);
        mb.intensity.Override(0.25f);
        var grain = p.Add<FilmGrain>(true);
        grain.type.Override(FilmGrainLookup.Thin1);
        grain.intensity.Override(0.08f);
        foreach (var c in p.components) { c.hideFlags = HideFlags.HideInInspector | HideFlags.HideInHierarchy; AssetDatabase.AddObjectToAsset(c, p); }
        EditorUtility.SetDirty(p);
        AssetDatabase.SaveAssets();
        return p;
    }

    static void CreateScene()
    {
        AssetFactory.EnsureDir("Assets/Scenes");
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        // Kamera: TAA in hoher Qualität mit Nachschärfen, DLSS/FSR2 erlaubt (greift in Stufe Mittel/Hoch)
        var cgo = new GameObject("Main Camera") { tag = "MainCamera" };
        var cam = cgo.AddComponent<Camera>();
        cam.farClipPlane = 3000f;
        cam.nearClipPlane = 0.08f;
        cgo.AddComponent<AudioListener>();
        var hdc = cgo.AddComponent<HDAdditionalCameraData>();
        hdc.antialiasing = HDAdditionalCameraData.AntialiasingMode.TemporalAntialiasing;
        hdc.TAAQuality = HDAdditionalCameraData.TAAQualityLevel.High;
        hdc.taaSharpenMode = HDAdditionalCameraData.TAASharpenMode.ContrastAdaptiveSharpening;
        hdc.taaSharpenStrength = 0.55f;
        hdc.allowDynamicResolution = true;
        hdc.allowDeepLearningSuperSampling = true;
        hdc.deepLearningSuperSamplingUseOptimalSettings = true;
        hdc.allowFidelityFX2SuperResolution = true;
        // Sonne: 100 000 lx, Winkeldurchmesser wie die echte Sonne (weiche Halbschatten), volumetrisch
        var sgo = new GameObject("Sonne");
        var hdl = sgo.AddHDLight(LightType.Directional);
        var light = sgo.GetComponent<Light>();
        light.intensity = 100000f;
        light.colorTemperature = 5600f;
        light.useColorTemperature = true;
        light.shadows = LightShadows.Soft;
        hdl.SetShadowResolution(4096);
        hdl.angularDiameter = 0.53f;
        hdl.useContactShadow.useOverride = true;
        hdl.useContactShadow.@override = true;
        hdl.affectsVolumetric = true;
        hdl.volumetricDimmer = 1f;
        hdl.shadowUpdateMode = ShadowUpdateMode.EveryFrame;
        sgo.transform.rotation = Quaternion.Euler(40, -35, 0);
        // Himmel, Nebel, Wolken, Licht und Nachbearbeitung
        var vgo = new GameObject("Himmel und Licht");
        var vol = vgo.AddComponent<Volume>();
        vol.isGlobal = true;
        vol.sharedProfile = CreateProfile();
        // Spiel
        new GameObject("Bau-Sandbox").AddComponent<Game>();
        EditorSceneManager.SaveScene(scene, BuildCommon.ScenePath);
    }
}
