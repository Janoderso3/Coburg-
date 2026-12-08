// Einfaches Licht wie in der Browser-Fassung: Himmels-/Bodenlicht (Halbkugel) + Sonne mit Schatten, Tonwerte, Nebel.
// Vertexfarben und Instanzfarbe werden mit der Grundfarbe multipliziert. Farben sind lineare Vektoren
// (SetVector), damit Unity sie nicht noch einmal von sRGB umrechnet.
Shader "Bau/Lit"
{
    Properties
    {
        _BaseColor ("Farbe (linear)", Vector) = (1,1,1,1)
        _MainTex ("Textur", 2D) = "white" {}
        _Spec ("Glanz", Range(0,1)) = 0
        _Shine ("Glanzschärfe", Range(2,256)) = 32
        _Emis ("Leuchten (linear)", Vector) = (0,0,0,0)
        [Toggle] _UseVC ("Vertexfarben", Float) = 1
        [Toggle] _Unlit ("Ohne Licht", Float) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        #include "BauCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _BaseColor;
            float4 _MainTex_ST;
            float _Spec;
            float _Shine;
            float4 _Emis;
            float _UseVC;
            float _Unlit;
            float _Cull;
        CBUFFER_END
        TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
        UNITY_INSTANCING_BUFFER_START(Props)
            UNITY_DEFINE_INSTANCED_PROP(float4, _InstColor)
        UNITY_INSTANCING_BUFFER_END(Props)
        ENDHLSL

        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH

            struct A { float4 pos : POSITION; float3 n : NORMAL; float4 col : COLOR; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 pos : SV_POSITION; float3 wp : TEXCOORD0; float3 wn : TEXCOORD1; float4 col : TEXCOORD2; float2 uv : TEXCOORD3; UNITY_VERTEX_INPUT_INSTANCE_ID };

            V vert(A a)
            {
                V o; UNITY_SETUP_INSTANCE_ID(a); UNITY_TRANSFER_INSTANCE_ID(a, o);
                o.wp = TransformObjectToWorld(a.pos.xyz);
                o.wn = TransformObjectToWorldNormal(a.n);
                o.pos = TransformWorldToHClip(o.wp);
                float4 ic = UNITY_ACCESS_INSTANCED_PROP(Props, _InstColor);
                #if !defined(UNITY_INSTANCING_ENABLED)
                ic = float4(1,1,1,1);
                #endif
                o.col = lerp(float4(1,1,1,1), a.col, _UseVC) * _BaseColor * ic;
                o.uv = TRANSFORM_TEX(a.uv, _MainTex);
                return o;
            }
            half4 frag(V i, bool front : SV_IsFrontFace) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                float3 n = normalize(i.wn) * (front ? 1 : -1);
                float3 alb = i.col.rgb * SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).rgb;
                float3 c = (_Unlit > 0.5 ? alb : BauShade(alb, n, i.wp, _Spec, _Shine)) + _Emis.rgb;
                return half4(BauFinish(c, i.wp), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ZWrite On ZTest LEqual ColorMask 0
            Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex vertS
            #pragma fragment fragS
            #pragma multi_compile_instancing
            #include "BauShadow.hlsl"
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ZWrite On ColorMask R
            Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex vertD
            #pragma fragment fragD
            #pragma multi_compile_instancing
            #include "BauShadow.hlsl"
            ENDHLSL
        }
    }
}
