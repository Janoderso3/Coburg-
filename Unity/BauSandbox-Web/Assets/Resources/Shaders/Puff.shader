// Staub und Abgas: weiche runde Flecken, zur Kamera gedreht (Ecken im Netz schon fertig gerechnet).
// Wie das Punkt-Material der Browser-Fassung ohne Licht, Tonwerte und Nebel: Farbe kommt direkt aus der Ecke.
Shader "Bau/Puff"
{
    Properties
    {
        _MainTex ("Fleck", 2D) = "white" {}
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "IgnoreProjector"="True" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            struct A { float4 pos : POSITION; float4 col : COLOR; float2 uv : TEXCOORD0; };
            struct V { float4 pos : SV_POSITION; float4 col : TEXCOORD0; float2 uv : TEXCOORD1; };
            V vert(A a)
            {
                V o;
                o.pos = TransformWorldToHClip(a.pos.xyz);
                o.col = a.col;
                o.uv = a.uv;
                return o;
            }
            half4 frag(V i) : SV_Target
            {
                float a = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).a * i.col.a;
                clip(a - 0.01);
                return half4(i.col.rgb, a);
            }
            ENDHLSL
        }
    }
}
