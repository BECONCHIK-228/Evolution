Shader "Panos/Sky" {
SubShader {
Tags {"Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox"}
Cull Off ZWrite Off
Pass {
HLSLPROGRAM
#pragma vertex vert
#pragma fragment frag
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
float4 _Horizon, _Weather;
float3 _SunDir;
float _Breeze;
struct V {float4 pos:SV_POSITION;float3 dir:TEXCOORD0;};
V vert(float4 p:POSITION){
    V o;o.pos=TransformObjectToHClip(p.xyz);o.pos.z=UNITY_RAW_FAR_CLIP_VALUE*o.pos.w;o.dir=p.xyz;return o;
}
float hash(float2 p){float3 a=frac(p.xyx*.1031);a+=dot(a,a.yzx+33.33);return frac((a.x+a.y)*a.z);}
float noise(float2 p){
    float2 g=floor(p),u=frac(p);u=u*u*(3-2*u);
    return lerp(lerp(hash(g),hash(g+float2(1,0)),u.x),lerp(hash(g+float2(0,1)),hash(g+1),u.x),u.y);
}
half4 frag(V i):SV_Target {
    float3 d=normalize(i.dir);
    float h=max(.0,d.y);
    float3 zenith=lerp(float3(.21,.49,.79),float3(.025,.042,.105),_Weather.x);
    float3 col=lerp(_Horizon.rgb,zenith,saturate(h*1.68));
    float glow=saturate(dot(d,_SunDir));
    col+=float3(1,.77,.48)*(pow(glow,65)*.4+smoothstep(.99965,.99979,glow))*(1-_Weather.w)*(1-_Weather.x);
    float2 p=d.xz/(h+.08)*1.8+float2(.009,.002)*_Breeze;
    float f=.52*noise(p)+.28*noise(p*2.15)+.14*noise(p*4.4)+.06*noise(p*9);
    col=lerp(col,lerp(float3(1,.98,.92),float3(.48,.54,.6)+f*.27,_Weather.w)*(1-.84*_Weather.x),
             smoothstep(.5,.76,f+.32*_Weather.w)*smoothstep(0,.15,h));
    col=lerp(col,_Horizon.rgb,_Weather.z*.86);
    #ifndef UNITY_COLORSPACE_GAMMA
        col=SRGBToLinear(col);
    #endif
    return half4(col,1);
}
ENDHLSL
}
}
}
