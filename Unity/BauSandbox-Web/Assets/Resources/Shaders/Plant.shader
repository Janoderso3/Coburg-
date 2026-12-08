// Gras, Blumen, Farne, Schilf und Sträucher (Instanzen) wie in grass.js / plants.js:
// wiegen sich im Wind und legen sich unter Maschinen flach. Licht wie MeshLambertMaterial;
// beidseitige Pflanzen werden immer wie die Vorderseite beleuchtet (sonst wären abgewandte Halme schwarz).
// Verformung im Browser-Raum: Objekt-x ist im Unity-Netz gespiegelt, Instanzlage über ToThree.
Shader "Bau/Plant"
{
    Properties
    {
        _SwayX ("Wiegen x", Float) = 0.16
        _SwayZ ("Wiegen z", Float) = 0.096
        _Freq ("Frequenzen (a, b)", Vector) = (1.7, 2.9, 0, 0)
        _Crush ("Flach unter Maschinen", Float) = 0.1
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        #include "BauCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float _SwayX, _SwayZ, _Crush, _Cull;
            float4 _Freq;
        CBUFFER_END
        UNITY_INSTANCING_BUFFER_START(Props)
            UNITY_DEFINE_INSTANCED_PROP(float4, _InstColor)
        UNITY_INSTANCING_BUFFER_END(Props)
        float _BauTime;
        float4 _BauVeh[6]; // Browser-Raum: x, z, Länge*10 + Breite/10 (gepackt), Gierwinkel

        float3 PlantSway(float3 p)
        {
            float3 o = mul(UNITY_MATRIX_M, float4(0, 0, 0, 1)).xyz;
            float2 ip = float2(-o.x, o.z);
            float flat_ = 1.0;
            [unroll] for (int q = 0; q < 6; q++)
            {
                float2 dd = ip - _BauVeh[q].xy;
                float c = cos(_BauVeh[q].w), s = sin(_BauVeh[q].w);
                float2 l = float2(dd.x * c - dd.y * s, dd.x * s + dd.y * c);
                float2 hb = float2(frac(_BauVeh[q].z) * 10.0, floor(_BauVeh[q].z) * 0.1);
                if (abs(l.x) < hb.x && abs(l.y) < hb.y) flat_ = _Crush;
            }
            float sway = sin(_BauTime * _Freq.x + ip.x * 0.55 + ip.y * 0.37) + 0.5 * sin(_BauTime * _Freq.y + ip.x * 1.3 - ip.y * 0.9);
            float hgt = p.y;
            p.y *= flat_;
            p.x -= sway * _SwayX * hgt * flat_; // gespiegelt: Browser +x = Unity-Objekt −x
            p.z += sway * _SwayZ * hgt * flat_;
            return p;
        }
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

            struct A { float4 pos : POSITION; float3 n : NORMAL; float4 col : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 pos : SV_POSITION; float3 wp : TEXCOORD0; float3 wn : TEXCOORD1; float3 col : TEXCOORD2; };

            V vert(A a)
            {
                V o; UNITY_SETUP_INSTANCE_ID(a);
                o.wp = TransformObjectToWorld(PlantSway(a.pos.xyz));
                o.wn = TransformObjectToWorldNormal(a.n);
                o.pos = TransformWorldToHClip(o.wp);
                float4 ic = UNITY_ACCESS_INSTANCED_PROP(Props, _InstColor);
                #if !defined(UNITY_INSTANCING_ENABLED)
                ic = float4(1,1,1,1);
                #endif
                o.col = a.col.rgb * ic.rgb;
                return o;
            }
            half4 frag(V i) : SV_Target
            {
                float3 c = BauShade(i.col, normalize(i.wn), i.wp, 0, 32);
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
            #define BAU_CUSTOM_SHADOW_VERT
            #include "BauShadow.hlsl"
            float4 vertS(SA a) : SV_POSITION
            {
                UNITY_SETUP_INSTANCE_ID(a);
                return BauShadowPos(TransformObjectToWorld(PlantSway(a.pos.xyz)), TransformObjectToWorldNormal(a.n));
            }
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
            #define BAU_CUSTOM_SHADOW_VERT
            #include "BauShadow.hlsl"
            float4 vertD(SA a) : SV_POSITION
            {
                UNITY_SETUP_INSTANCE_ID(a);
                return TransformObjectToHClip(PlantSway(a.pos.xyz));
            }
            ENDHLSL
        }
    }
}
