Shader "Panos/Rain" {
SubShader {
Tags {"Queue"="Transparent"}
Pass {
Cull Off ZWrite Off Blend SrcAlpha OneMinusSrcAlpha
HLSLPROGRAM
#pragma vertex vert
#pragma fragment frag
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
float4 _Weather;
float _Breeze;
struct V {float4 p:SV_POSITION;float opacity:TEXCOORD0;};
V vert(float3 p:POSITION,float2 uv:TEXCOORD0){
    V o;
    float3 w=TransformObjectToWorld(p);
    w.y=frac((w.y-14*_Breeze)/16)*16-.8;
    w.x+=sin(p.z*4.6+_Breeze)*.68-w.y*.14;
    w+=float3(-.052,.38,.01)*uv.y+UNITY_MATRIX_V[0].xyz*.012*uv.x;
    o.p=TransformWorldToHClip(w);
    o.opacity=smoothstep(.35,2,distance(w,_WorldSpaceCameraPos))*_Weather.y*.37;
    return o;
}
half4 frag(V i):SV_Target{return half4(.56,.71,.83,i.opacity);}
ENDHLSL
}
}
}
