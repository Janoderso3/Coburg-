// Wasseroberfläche wie in der Browser-Fassung (natur.js WATER_FS): Wellen, die mit der Strömung ziehen,
// Himmelsspiegelung (Fresnel), Sonnenglanz und Glitzern, Farbe nach Tiefe, Trübung durch Schwebstoff,
// Lichtnetz im flachen Wasser, Schaum am Ufer und in schneller Strömung.
// Eckpunkt: Lage (y = Wasserspiegel), uv0 = (Strömung x, Strömung z, Tiefe, Schwebstoff), alles im Browser-Raum.
Shader "Bau/Water"
{
    Properties
    {
        _Deep ("Tief (linear)", Vector) = (0.011,0.034,0.034,1)
        _Shallow ("Flach (linear)", Vector) = (0.107,0.216,0.162,1)
        _SkyTop ("Himmel oben (linear)", Vector) = (0.147,0.332,0.672,1)
        _SkyHor ("Himmel Horizont (linear)", Vector) = (0.584,0.686,0.761,1)
        _Foam ("Schaum (linear)", Vector) = (0.791,0.846,0.807,1)
        _Mud ("Schlamm (linear)", Vector) = (0.195,0.102,0.042,1)
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+1" "IgnoreProjector"="True" }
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
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "BauCommon.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float4 _Deep, _Shallow, _SkyTop, _SkyHor, _Foam, _Mud;
            CBUFFER_END
            float _BauTime;
            float4 _BauSunDir;

            struct A { float3 pos : POSITION; float4 w : TEXCOORD0; };
            struct V { float4 pos : SV_POSITION; float3 wp : TEXCOORD0; float4 w : TEXCOORD1; };

            V vert(A a)
            {
                V o;
                o.wp = TransformObjectToWorld(a.pos);
                o.pos = TransformWorldToHClip(o.wp);
                o.w = a.w;
                return o;
            }

            float hash(float2 p) { p = frac(p * float2(123.34, 456.21)); p += dot(p, p + 45.32); return frac(p.x * p.y); }
            float vn(float2 p)
            {
                float2 i = floor(p), f = frac(p);
                float2 u = f * f * (3.0 - 2.0 * f);
                return lerp(lerp(hash(i), hash(i + float2(1.0, 0.0)), u.x), lerp(hash(i + float2(0.0, 1.0)), hash(i + float2(1.0, 1.0)), u.x), u.y);
            }
            float wav(float2 p) { return vn(p * 1.1) * 0.5 + vn(p * 2.7 + 5.2) * 0.3 + vn(p * 6.3 - 2.7) * 0.2; }
            float2 wgrad(float2 p)
            {
                float c = wav(p);
                return float2(wav(p + float2(0.06, 0.0)) - c, wav(p + float2(0.0, 0.06)) - c) / 0.06;
            }

            half4 frag(V i) : SV_Target
            {
                float depth = i.w.z;
                clip(depth - 0.004);
                float2 fl = i.w.xy;
                float uTime = _BauTime;
                float3 P3 = ToThree(i.wp);
                float3 uSun = _BauSunDir.xyz;
                // Strömung: zwei versetzte Phasen, damit das Muster nicht verzerrt
                const float C = 2.4;
                float ph0 = frac(uTime / C), ph1 = frac(uTime / C + 0.5);
                float w0 = 1.0 - abs(1.0 - 2.0 * ph0);
                float2 p = P3.xz;
                float2 g = wgrad(p * 0.9 - fl * ph0 * C * 0.9) * w0 + wgrad(p * 0.9 - fl * ph1 * C * 0.9 + 3.7) * (1.0 - w0);
                g += wgrad(p * 2.3 + float2(uTime * 0.13, uTime * 0.07)) * 0.35;
                float spd = length(fl);
                float amp = 0.07 + 0.12 * saturate(spd);
                float3 n = normalize(float3(-g.x * amp, 1.0, -g.y * amp));
                float3 Vd = normalize(ToThree(GetCameraPositionWS()) - P3);
                float F = 0.02 + 0.98 * pow(1.0 - max(dot(n, Vd), 0.0), 5.0);
                float3 R = reflect(-Vd, n);
                float3 sky = lerp(_SkyHor.rgb, _SkyTop.rgb, pow(saturate(R.y), 0.6));
                float spec = pow(max(dot(R, uSun), 0.0), 220.0) * 3.0;
                // Licht wird mit der Tiefe geschluckt: flach klar und grünlich, tief dunkel
                float3 body = lerp(_Shallow.rgb, _Deep.rgb, 1.0 - exp(-depth * 1.5));
                float mud = clamp(i.w.w * 75.0, 0.0, 0.85);
                body = lerp(body, _Mud.rgb, mud);
                body *= 0.75 + 0.35 * max(dot(n, uSun), 0.0);
                // Lichtnetz (Kaustik) auf dem Grund im flachen, klaren Wasser
                float2 cp = p * 1.7 + g * 0.35;
                float ca = abs(vn(cp + float2(uTime * 0.31, uTime * 0.17)) - vn(cp * 1.3 - float2(uTime * 0.23, -uTime * 0.27) + 4.1));
                float caus = pow(1.0 - saturate(ca * 2.2), 5.0);
                float shallowW = smoothstep(0.03, 0.12, depth) * (1.0 - smoothstep(0.35, 1.1, depth)) * (1.0 - mud);
                body += float3(0.55, 0.62, 0.5) * caus * shallowW * 0.6;
                // Glitzern: kleine Wellenflächen werfen die Sonne zurück
                float glint = pow(max(dot(R, uSun), 0.0), 40.0) * step(0.86, vn(p * 14.0 + g * 3.0 + uTime * 1.3));
                float3 c = lerp(body, sky, F * 0.85) + float3(1.0, 0.95, 0.85) * (spec + glint * 1.6);
                float a = lerp(0.3, 0.9, smoothstep(0.03, 1.0, depth));
                a = max(a, mud);
                a = max(a, F * 0.9);
                a = max(a, caus * shallowW * 0.5);
                // Schaum: schmaler Saum an der Uferlinie und in schneller Strömung
                float fn = vn(p * 3.2 - fl * ph0 * C * 3.2) * w0 + vn(p * 3.2 - fl * ph1 * C * 3.2 + 1.3) * (1.0 - w0);
                float shore = 1.0 - smoothstep(0.015, 0.07, depth);
                float foam = smoothstep(0.6, 0.85, fn) * (shore * 0.8 + saturate(spd - 0.45) * 0.8);
                c = lerp(c, _Foam.rgb, foam * 0.8);
                a = max(a, foam * 0.85);
                a *= smoothstep(0.004, 0.05, depth);
                return half4(BauFinish(c, i.wp), saturate(a));
            }
            ENDHLSL
        }
    }
}
