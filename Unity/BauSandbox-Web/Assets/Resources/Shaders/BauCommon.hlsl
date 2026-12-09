#ifndef BAU_COMMON
#define BAU_COMMON
// Gemeinsame Beleuchtung: Halbkugellicht (Himmel/Boden) + Sonne mit Schatten.
// Werte kommen als globale Shader-Variablen aus Game.cs (lineare Farben × Stärke).
// Abschluss wie in der Browser-Fassung: ACES-Tonwerte im Shader, Umrechnung nach sRGB,
// danach der Nebel (im sRGB-Raum, wie three.js), zuletzt zurück nach linear für den sRGB-Puffer.
float4 _BauSky;
float4 _BauGround;
float4 _BauSun;
float4 _BauFogColor; // Ausgabewerte (sRGB) des Nebels
float4 _BauFogRange; // Anfang, Ende, Belichtung, Nebel an (1) / aus (0)

// Welt-Koordinaten der Browser-Fassung (rechtshändig): x gespiegelt
float3 ToThree(float3 p) { return float3(-p.x, p.y, p.z); }

float3 BauToSrgb(float3 c)
{
    c = max(c, 0.0);
    return lerp(pow(c, 0.41666) * 1.055 - 0.055, c * 12.92, step(c, 0.0031308));
}
float3 BauToLin(float3 c)
{
    return lerp(pow(c * 0.9478672986 + 0.0521327014, 2.4), c * 0.0773993808, step(c, 0.04045));
}

// ACES-Näherung (wie three.js ACESFilmicToneMapping)
float3 BauTone(float3 c)
{
    c *= _BauFogRange.z / 0.6;
    float3 a = float3(
        0.59719 * c.x + 0.35458 * c.y + 0.04823 * c.z,
        0.07600 * c.x + 0.90834 * c.y + 0.01566 * c.z,
        0.02840 * c.x + 0.13383 * c.y + 0.83777 * c.z);
    float3 n = a * (a + 0.0245786) - 0.000090537;
    float3 d = a * (0.983729 * a + 0.4329510) + 0.238081;
    a = n / d;
    return saturate(float3(
        1.60475 * a.x - 0.53108 * a.y - 0.07367 * a.z,
        -0.10208 * a.x + 1.10813 * a.y - 0.00605 * a.z,
        -0.00327 * a.x - 0.07276 * a.y + 1.07602 * a.z));
}

// Tonwerte + Nebel, Ergebnis linear für den sRGB-Bildpuffer
float3 BauFinish(float3 c, float3 wp)
{
    float3 s = BauToSrgb(BauTone(c));
    float d = -TransformWorldToView(wp).z;
    float f = smoothstep(_BauFogRange.x, _BauFogRange.y, d) * _BauFogRange.w;
    s = lerp(s, _BauFogColor.rgb, f);
    return BauToLin(s);
}

float BauShadow(float3 wp)
{
    float4 sc = TransformWorldToShadowCoord(wp);
    Light L = GetMainLight(sc);
    return L.shadowAttenuation;
}

// recv = 0: wirft Schatten, empfängt aber keine (receiveShadow: false in der Browser-Fassung)
float3 BauShadeR(float3 alb, float3 n, float3 wp, float spec, float shine, float recv)
{
    float4 sc = TransformWorldToShadowCoord(wp);
    Light L = GetMainLight(sc);
    float ndl = saturate(dot(n, L.direction));
    float sh = lerp(1.0, L.shadowAttenuation, recv);
    float3 hemi = lerp(_BauGround.rgb, _BauSky.rgb, 0.5 * n.y + 0.5);
    float3 c = alb * (hemi + _BauSun.rgb * ndl * sh);
    if (spec > 0)
    {
        float3 v = normalize(GetCameraPositionWS() - wp);
        float3 h = normalize(L.direction + v);
        c += _BauSun.rgb * spec * pow(saturate(dot(n, h)), shine) * sh * step(0.0, dot(n, L.direction));
    }
    return c;
}
float3 BauShade(float3 alb, float3 n, float3 wp, float spec, float shine) { return BauShadeR(alb, n, wp, spec, shine, 1.0); }
#endif
