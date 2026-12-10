// Einfaches Licht wie in der Browser-Fassung: Himmels-/Bodenlicht (Halbkugel) + Sonne mit Schatten, Tonwerte, Nebel.
// Vertexfarben und Instanzfarbe werden mit der Grundfarbe multipliziert. Farben sind lineare Vektoren
// (SetVector), damit Unity sie nicht noch einmal von sRGB umrechnet.
// _Std = 1: Metall/Rauheit wie MeshStandardMaterial (GGX), für Maschinen.
// _Loose > 0: Krümel- bzw. Kieseltextur für lose Ladung (Löffel, Mulde), wie looseMaterial() der Browser-Fassung.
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
        [Toggle] _Std ("Metall/Rauheit", Float) = 0
        _Rough ("Rauheit", Range(0,1)) = 0.6
        _Metal ("Metall", Range(0,1)) = 0.1
        _Opacity ("Deckkraft", Range(0,1)) = 1
        _Env ("Spiegelung", Float) = 1
        _Loose ("Lose Ladung", Float) = 0
        _RecvShadow ("Schatten empfangen", Float) = 1
        _Peb ("Kiesel statt Krümel", Float) = 0
        _Clod ("Krümel", 2D) = "grey" {}
        _Pebble ("Kiesel", 2D) = "grey" {}
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
        [Enum(UnityEngine.Rendering.BlendMode)] _SrcBlend ("Quelle", Float) = 1
        [Enum(UnityEngine.Rendering.BlendMode)] _DstBlend ("Ziel", Float) = 0
        _ZWrite ("Tiefe schreiben", Float) = 1
        _OffF ("Versatz Faktor", Float) = 0
        _OffU ("Versatz Einheiten", Float) = 0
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
            float _Std;
            float _Rough;
            float _Metal;
            float _Opacity;
            float _Env;
            float _Loose;
            float _RecvShadow;
            float _Peb;
            float _Cull;
            float _SrcBlend;
            float _DstBlend;
            float _ZWrite;
            float _OffF;
            float _OffU;
        CBUFFER_END
        TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
        TEXTURE2D(_Clod); SAMPLER(sampler_Clod);
        TEXTURE2D(_Pebble); SAMPLER(sampler_Pebble);
        UNITY_INSTANCING_BUFFER_START(Props)
            UNITY_DEFINE_INSTANCED_PROP(float4, _InstColor)
        UNITY_INSTANCING_BUFFER_END(Props)
        ENDHLSL

        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            Cull [_Cull]
            Blend [_SrcBlend] [_DstBlend]
            ZWrite [_ZWrite]
            Offset [_OffF], [_OffU]
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH

            struct A { float4 pos : POSITION; float3 n : NORMAL; float4 col : COLOR; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 pos : SV_POSITION; float3 wp : TEXCOORD0; float3 wn : TEXCOORD1; float4 col : TEXCOORD2; float2 uv : TEXCOORD3; float3 lp : TEXCOORD4; UNITY_VERTEX_INPUT_INSTANCE_ID };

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
                o.lp = a.pos.xyz;
                return o;
            }

            // Sonne + Halbkugellicht mit GGX-Glanz wie MeshStandardMaterial (three.js r128, ohne Umgebungsbild)
            float3 BauShadeStd(float3 alb, float3 n, float3 wp, float rough, float metal, out float envA)
            {
                float4 sc = TransformWorldToShadowCoord(wp);
                Light L = GetMainLight(sc);
                float3 v = normalize(GetCameraPositionWS() - wp);
                float3 dxy = max(abs(ddx(n)), abs(ddy(n)));
                float r = min(max(rough, 0.0525) + max(max(dxy.x, dxy.y), dxy.z), 1.0);
                float3 diff = alb * (1 - metal);
                float3 f0 = lerp(float3(0.04, 0.04, 0.04), alb, metal);
                float3 hemi = lerp(_BauGround.rgb, _BauSky.rgb, 0.5 * n.y + 0.5);
                float3 c = diff * hemi;
                float ndl = saturate(dot(n, L.direction));
                float a = r * r, a2 = a * a;
                float3 h = normalize(L.direction + v);
                float nv = saturate(dot(n, v)), nh = saturate(dot(n, h)), lh = saturate(dot(L.direction, h));
                float fr = exp2((-5.55473 * lh - 6.98316) * lh);
                float3 F = (1 - f0) * fr + f0;
                float gv = ndl * sqrt(a2 + (1 - a2) * nv * nv), gl = nv * sqrt(a2 + (1 - a2) * ndl * ndl);
                float G = 0.5 / max(gv + gl, 1e-6);
                float dd = nh * nh * (a2 - 1) + 1;
                float D = a2 / (PI * dd * dd);
                float3 irr = _BauSun.rgb * ndl * lerp(1.0, L.shadowAttenuation, _RecvShadow) * PI;
                c += irr * (diff / PI + F * (G * D));
                // Himmel und Boden spiegeln sich (Lack, Glas, Chrom)
                float3 env = BauEnvSpec(n, v, r, f0) * _Env;
                // matte Teile (Gummi, Kunststoff) spiegeln kaum: Abschattung durch Mikrostruktur und Umgebung
                env *= lerp(1.0, 0.3, saturate((r - 0.4) * 2.0));
                envA = saturate(dot(env, float3(0.3, 0.5, 0.2)) * 1.6);
                c += env;
                return c;
            }

            half4 frag(V i, bool front : SV_IsFrontFace) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                float3 n = normalize(i.wn) * (front ? 1 : -1);
                float4 tex = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv);
                float3 alb = i.col.rgb * tex.rgb;
                if (_Loose > 0.5)
                {
                    float3 cl = SAMPLE_TEXTURE2D(_Clod, sampler_Clod, i.lp.xz * 0.5 + i.lp.y * 0.13).rgb;
                    float3 pb = SAMPLE_TEXTURE2D(_Pebble, sampler_Pebble, i.lp.xz * 0.83 + i.lp.y * 0.21).rgb;
                    alb *= lerp(cl, pb, _Peb) * 2.0;
                }
                float envA = 0;
                float3 c = _Unlit > 0.5 ? alb : (_Std > 0.5 ? BauShadeStd(alb, n, i.wp, _Rough, _Metal, envA) : BauShadeR(alb, n, i.wp, _Spec, _Shine, _RecvShadow));
                c += _Emis.rgb;
                // durchsichtig (Glas): die Spiegelung deckt, der Rest bleibt durchscheinend
                float a = _Opacity * i.col.a * tex.a;
                a = a + (1 - a) * envA;
                return half4(BauFinish(c, i.wp), a);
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
