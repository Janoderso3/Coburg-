// Gelände wie in der Browser-Fassung (soiltex.js DETAIL_FS, terrain.js _roadShader):
// Grundfarbe aus Vertexfarbe × Rauschtextur, Krümel/Kiesel auf losem Boden, Fels an Bergflanken,
// Halmstruktur auf Wiesen, nasser Boden dunkler, auf der Autobahn Fahrbahn mit Markierungen.
// Alle Texturkoordinaten werden in Browser-Weltkoordinaten (x gespiegelt) gerechnet.
Shader "Bau/Terrain"
{
    Properties
    {
        _MainTex ("Rauschen", 2D) = "white" {}
        _Clod ("Krümel", 2D) = "gray" {}
        _Pebble ("Kiesel", 2D) = "gray" {}
        _Grass ("Gras", 2D) = "gray" {}
        _Rock ("Fels", 2D) = "gray" {}
        _Wet ("Nässe", 2D) = "black" {}
        _Wall ("Wandfarbe (linear)", Vector) = (0.3,0.2,0.1,1)
        _WetMap ("Nässe-Karte", Vector) = (0,1,1,0)
        _Half ("Halbe Kartengröße", Float) = 0
        _Line0 ("Linie 0", Vector) = (10000,0,0,1)
        _Line1 ("Linie 1", Vector) = (10000,0,0,1)
        _Line2 ("Linie 2", Vector) = (10000,0,0,1)
        _Line3 ("Linie 3", Vector) = (10000,0,0,1)
        _DashOff ("Strich-Versatz", Float) = 0
        _Rect ("Schadstelle", Vector) = (0,0,0,0)
        _LanesA ("Fahrstreifen 1-4", Vector) = (10000,10000,10000,10000)
        _LanesB ("Fahrstreifen 5-6", Vector) = (10000,10000,0,0)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        #include "BauCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _MainTex_ST;
            float4 _Wall;
            float4 _WetMap;
            float _Half;
            float4 _Line0, _Line1, _Line2, _Line3;
            float _DashOff;
            float4 _Rect;
            float4 _LanesA, _LanesB;
        CBUFFER_END
        TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
        TEXTURE2D(_Clod); SAMPLER(sampler_Clod);
        TEXTURE2D(_Pebble); SAMPLER(sampler_Pebble);
        TEXTURE2D(_Grass); SAMPLER(sampler_Grass);
        TEXTURE2D(_Rock); SAMPLER(sampler_Rock);
        TEXTURE2D(_Wet); SAMPLER(sampler_Wet);
        ENDHLSL

        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            Cull Back
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_local _ BAU_ROAD

            struct A
            {
                float3 pos : POSITION;
                float3 n : NORMAL;
                float4 col : COLOR;
                float4 loose : TEXCOORD0;
                #ifdef BAU_ROAD
                float4 road : TEXCOORD1;
                float4 paint : TEXCOORD2;
                #endif
            };
            struct V
            {
                float4 pos : SV_POSITION;
                float3 wp : TEXCOORD0;
                float3 wn : TEXCOORD1;
                float3 col : TEXCOORD2;
                float3 loose : TEXCOORD3;
                #ifdef BAU_ROAD
                float3 road : TEXCOORD4;
                float2 paint : TEXCOORD5;
                #endif
            };

            V vert(A a)
            {
                V o;
                o.wp = TransformObjectToWorld(a.pos);
                o.wn = TransformObjectToWorldNormal(a.n);
                o.pos = TransformWorldToHClip(o.wp);
                o.col = a.col.rgb;
                o.loose = a.loose.xyz;
                #ifdef BAU_ROAD
                o.road = a.road.xyz;
                o.paint = a.paint.xy;
                #endif
                return o;
            }

            float rh12(float2 p)
            {
                float3 p3 = frac(float3(p.xyx) * 0.1031);
                p3 += dot(p3, p3.yzx + 33.33);
                return frac((p3.x + p3.y) * p3.z);
            }
            float gmod(float x, float y) { return x - y * floor(x / y); }

            #define TEX(t, uv) SAMPLE_TEXTURE2D(t, sampler##t, uv).rgb

            half4 frag(V i) : SV_Target
            {
                float3 P = ToThree(i.wp);
                float3 camP = ToThree(GetCameraPositionWS());
                float3 vColor = i.col;
                float3 texel = TEX(_MainTex, (P.xz + _Half) / 3.0);
                float3 dc = vColor * texel;

                #ifdef BAU_ROAD
                {
                    float2 Q = P.xz;
                    float camD = distance(camP, P);
                    float n1 = 1.0 - smoothstep(3.0, 14.0, camD);
                    float n2 = 1.0 - smoothstep(8.0, 45.0, camD);
                    float asph = saturate(i.road.x + i.road.y + i.road.z);
                    float g1 = rh12(floor(Q * 48.0));
                    float g2 = rh12(floor(Q * 13.0) + 17.0);
                    float grain = (g1 - 0.5) * 0.24 * n1 * (1.0 - 0.5 * i.road.z) + (g2 - 0.5) * 0.1 * n2;
                    dc *= 1.0 + asph * grain;
                    dc += 0.05 * step(0.94, g1) * n1 * (i.road.x + i.road.y);
                    float lanes[6] = { _LanesA.x, _LanesA.y, _LanesA.z, _LanesA.w, _LanesB.x, _LanesB.y };
                    float wp = 0.0;
                    [unroll] for (int k = 0; k < 6; k++)
                    {
                        float dz = abs(abs(Q.y - lanes[k]) - 0.95);
                        wp = max(wp, 1.0 - smoothstep(0.12, 0.42, dz));
                    }
                    dc *= 1.0 - 0.13 * wp * i.road.x;
                    float gr = smoothstep(0.25, 0.95, 0.5 + 0.5 * sin(Q.y * 104.7 + sin(Q.x * 0.9) * 0.6));
                    float tooth = smoothstep(0.6, 1.0, 0.5 + 0.5 * sin((Q.x + Q.y * 0.6) * 42.0));
                    dc *= 1.0 - i.road.y * (0.3 * gr + 0.08 * tooth) * n1 - i.road.y * 0.06 * n2;
                    float aa = 0.008 + camD * 0.0018;
                    float wm = 0.0;
                    float4 Ls[4] = { _Line0, _Line1, _Line2, _Line3 };
                    [unroll] for (int m = 0; m < 4; m++)
                    {
                        float4 L = Ls[m];
                        float mm = 1.0 - smoothstep(-aa, aa, abs(Q.y - L.x) - L.y);
                        if (L.z > 0.0)
                        {
                            float t = gmod(Q.x + _DashOff, L.w);
                            mm *= smoothstep(0.0, 2.0 * aa, t) * (1.0 - smoothstep(L.z - 2.0 * aa, L.z, t));
                        }
                        wm = max(wm, mm);
                    }
                    wm *= smoothstep(0.05, 0.3, i.paint.x) * (0.86 + 0.14 * g2);
                    float2 rc = (_Rect.xy + _Rect.zw) * 0.5, rhs = (_Rect.zw - _Rect.xy) * 0.5;
                    float2 q = abs(Q - rc) - rhs;
                    float sd = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
                    float wob = sin(Q.x * 7.3 + Q.y * 3.1) * 0.012 + sin(Q.y * 11.7 - Q.x * 2.3) * 0.008;
                    float ym = (1.0 - smoothstep(0.05 - aa, 0.05 + aa + 0.015, abs(sd + 0.07 + wob))) * smoothstep(0.05, 0.3, i.paint.y);
                    float3 paintW = float3(0.68, 0.68, 0.63) * (0.9 + 0.2 * g1 * n1);
                    float3 paintY = float3(0.86, 0.47, 0.02) * (0.85 + 0.3 * g1 * n1);
                    dc = lerp(dc, paintW, wm * 0.96);
                    dc = lerp(dc, paintY, ym * 0.9);
                }
                #endif

                float3 an = abs(normalize(i.wn));
                // gewachsener Hang (z >= 1): Farbe bleibt wie berechnet, z - 1 = Anteil Fels
                float natural = step(0.5, i.loose.z);
                float rockW = saturate(i.loose.z - 1.0);
                // steile Grubenwand: Grasfarbe der Oberkante nicht die Wand hinunterziehen
                float steep = smoothstep(0.8, 0.5, an.y) * (1.0 - natural);
                float wallW = max(i.loose.x, steep * 0.7);
                if (steep > 0.0)
                {
                    float green = saturate((vColor.g - vColor.r) * 20.0);
                    dc = lerp(dc, _Wall.rgb * texel, steep * green);
                }
                if (wallW > 0.01)
                {
                    float3 wt = an * an; wt *= wt;
                    wt /= (wt.x + wt.y + wt.z);
                    float3 cl = TEX(_Clod, P.xz * 0.5) * wt.y;
                    float3 pb = TEX(_Pebble, P.xz * 0.83) * wt.y;
                    if (wt.y < 0.97)
                    {
                        cl += TEX(_Clod, float2(P.x, -P.y) * 0.5) * wt.z + TEX(_Clod, float2(P.z, -P.y) * 0.5) * wt.x;
                        pb += TEX(_Pebble, float2(P.x, -P.y) * 0.83) * wt.z + TEX(_Pebble, float2(P.z, -P.y) * 0.83) * wt.x;
                    }
                    // zweite, gröbere Lage gegen sichtbare Wiederholung
                    float big = SAMPLE_TEXTURE2D(_Clod, sampler_Clod, P.xz * 0.137 + float2(0.31, 0.77)).g;
                    float3 det = lerp(cl, pb, i.loose.y) * 2.0 * (0.82 + 0.36 * big);
                    dc *= lerp(1.0, det, wallW);
                }
                // Fels an steilen Bergflanken: seitlich projizierte Gesteinsstruktur
                if (rockW > 0.01)
                {
                    float3 wt = an * an; wt *= wt;
                    wt /= (wt.x + wt.y + wt.z);
                    float3 rk = TEX(_Rock, P.xz * 0.13) * wt.y
                        + TEX(_Rock, float2(P.x, -P.y) * 0.16) * wt.z
                        + TEX(_Rock, float2(P.z, -P.y) * 0.16 + 0.37) * wt.x;
                    float camR = length(camP - P);
                    float fade = 1.0 - smoothstep(60.0, 140.0, camR) * 0.6;
                    dc *= lerp(1.0, rk * 2.0, rockW * fade);
                }
                // Wiese: Halmstruktur (nur auf grünem, unberührtem Boden), in der Ferne ausgeblendet
                {
                    float gw = saturate((vColor.g - vColor.r) * 14.0 - 0.15) * (1.0 - wallW) * (1.0 - steep);
                    float camD = length(camP - P);
                    gw *= 1.0 - smoothstep(30.0, 70.0, camD) * 0.75;
                    if (gw > 0.01)
                    {
                        float3 g1 = TEX(_Grass, P.xz * 0.83);
                        float3 g2 = TEX(_Grass, P.xz * 0.29 + float2(0.37, 0.11));
                        float patchy = SAMPLE_TEXTURE2D(_Clod, sampler_Clod, P.xz * 0.061).g;
                        float3 det = lerp(g1, g2, 0.35) * 2.0 * (0.86 + 0.28 * patchy);
                        dc *= lerp(1.0, det, gw);
                    }
                }
                // nasser Boden ist dunkler (Ufer, Matsch, überflutete Wiese)
                if (_WetMap.w > 0.5)
                {
                    float2 wuv = ((P.xz + _WetMap.x) * _WetMap.y + 0.5) / _WetMap.z;
                    float wet = SAMPLE_TEXTURE2D(_Wet, sampler_Wet, wuv).r;
                    float gr = saturate((vColor.g - vColor.r) * 20.0);
                    dc *= 1.0 - wet * lerp(0.42, 0.18, gr);
                }

                float3 c = BauShade(dc, normalize(i.wn), i.wp, 0, 1);
                return half4(BauFinish(c, i.wp), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ZWrite On ZTest LEqual ColorMask 0
            Cull Back
            HLSLPROGRAM
            #pragma vertex vertS
            #pragma fragment fragS
            #include "BauShadow.hlsl"
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ZWrite On ColorMask R
            Cull Back
            HLSLPROGRAM
            #pragma vertex vertD
            #pragma fragment fragD
            #include "BauShadow.hlsl"
            ENDHLSL
        }
    }
}
