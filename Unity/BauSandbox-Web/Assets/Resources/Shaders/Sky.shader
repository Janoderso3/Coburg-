// Himmel wie in der Browser-Fassung: Verlauf Horizont–Zenit, Sonnenscheibe mit Hof.
// Die Farben sind Ausgabewerte (sRGB) ohne Tonwerte und Nebel, genau wie dort.
Shader "Bau/Sky"
{
    Properties
    {
        _Top ("Zenit", Vector) = (0.373,0.576,0.827,1)
        _Mid ("Mitte", Vector) = (0.663,0.784,0.918,1)
        _Bot ("Horizont", Vector) = (0.875,0.902,0.910,1)
    }
    SubShader
    {
        Tags { "RenderType"="Background" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry+400" "PreviewType"="Skybox" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            Cull Front ZWrite Off ZTest LEqual
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "BauCommon.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float4 _Top, _Mid, _Bot;
            CBUFFER_END
            float4 _BauSunDir; // Browser-Raum

            struct A { float3 pos : POSITION; };
            struct V { float4 pos : SV_POSITION; float3 d : TEXCOORD0; };

            V vert(A a)
            {
                V o;
                float3 wp = GetCameraPositionWS() + a.pos * 1000.0;
                o.pos = TransformWorldToHClip(wp);
                #if UNITY_REVERSED_Z
                o.pos.z = o.pos.w * 1e-6;
                #else
                o.pos.z = o.pos.w * (1.0 - 1e-6);
                #endif
                o.d = ToThree(a.pos);
                return o;
            }
            half4 frag(V i) : SV_Target
            {
                float3 d = normalize(i.d);
                float h = d.y;
                float3 c = h > 0.0 ? lerp(_Mid.rgb, _Top.rgb, pow(saturate(h), 0.55)) : _Bot.rgb;
                c = lerp(_Bot.rgb, c, smoothstep(-0.02, 0.12, h));
                float s = max(0.0, dot(d, _BauSunDir.xyz));
                c += float3(1.0, 0.93, 0.8) * (pow(s, 600.0) * 1.5 + pow(s, 12.0) * 0.18);
                return half4(BauToLin(saturate(c)), 1);
            }
            ENDHLSL
        }
    }
}
