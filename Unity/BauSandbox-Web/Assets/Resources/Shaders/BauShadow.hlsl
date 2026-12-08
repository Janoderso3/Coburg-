#ifndef BAU_SHADOW
#define BAU_SHADOW
// Schatten- und Tiefen-Durchgang für Shader ohne Vertex-Verformung
float3 _LightDirection;

struct SA { float4 pos : POSITION; float3 n : NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };

float4 BauShadowPos(float3 wp, float3 wn)
{
    float4 p = TransformWorldToHClip(ApplyShadowBias(wp, wn, _LightDirection));
    #if UNITY_REVERSED_Z
    p.z = min(p.z, UNITY_NEAR_CLIP_VALUE);
    #else
    p.z = max(p.z, UNITY_NEAR_CLIP_VALUE);
    #endif
    return p;
}

#ifndef BAU_CUSTOM_SHADOW_VERT
float4 vertS(SA a) : SV_POSITION
{
    UNITY_SETUP_INSTANCE_ID(a);
    return BauShadowPos(TransformObjectToWorld(a.pos.xyz), TransformObjectToWorldNormal(a.n));
}
float4 vertD(SA a) : SV_POSITION
{
    UNITY_SETUP_INSTANCE_ID(a);
    return TransformObjectToHClip(a.pos.xyz);
}
#endif
half4 fragS() : SV_Target { return 0; }
half4 fragD() : SV_Target { return 0; }
#endif
