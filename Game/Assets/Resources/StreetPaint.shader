Shader "Panos/StreetPaint" {
 Properties {
  _MainTex("Image",2D)="white"{}
  _Tint("Tint",Color)=(1,1,1,1)
  _Style("Style",Float)=0
  _Soft("Soft",Float)=0.2
  _FloorTileMetres("Floor sample diameter in metres (0 = stretch)",Float)=0
  _FloorOrigin("Floor sample anchor",Vector)=(0,0,0,0)
 }
 SubShader {
  Tags {"RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent"}
  Pass {
   Blend SrcAlpha OneMinusSrcAlpha
   ZWrite Off
   Cull Off
   Offset -1,-1
   HLSLPROGRAM
   #pragma target 3.0
   #pragma vertex vert
   #pragma fragment frag
   #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
   TEXTURE2D(_MainTex);
   SAMPLER(sampler_MainTex);
   CBUFFER_START(UnityPerMaterial)
   float4 _Tint;
   float _Style, _Soft, _FloorTileMetres;
   float4 _FloorOrigin;
   CBUFFER_END
   struct V {float4 pos:SV_POSITION;float2 uv:TEXCOORD0;float2 floorUv:TEXCOORD1;};
   V vert(float3 p:POSITION,float2 uv:TEXCOORD0) {
    V o;o.pos=TransformObjectToHClip(p);o.uv=uv;o.floorUv=uv;
    if(_FloorTileMetres>0 && _Style>=5.5) {
     // Projection uses the actual rotated/mirrored quad axes but never its scale.
     // Neighbouring stamps from one sample therefore share a material phase.
     float3 q=TransformObjectToWorld(p)-_FloorOrigin.xyz;
     float3 right=TransformObjectToWorldDir(float3(1,0,0));
     float3 up=TransformObjectToWorldDir(float3(0,1,0));
     o.floorUv=float2(dot(q,right),dot(q,up))/max(_FloorTileMetres,.001)+.5;
    }
    return o;
   }
   float noise(float2 p){return frac(sin(dot(floor(p),float2(12.9898,78.233)))*43758.5453);}
   half4 frag(V i):SV_Target {
    float2 p=i.uv*2-1;
    float n=noise(p*67);
    float r=length(p);
    float mask=1-smoothstep(1-max(_Soft,.001),1,r);
    float4 c=_Tint;
    if(_Style>=5.5) {
     // Mask always stays in stamp UV; only the image repeats at its captured size.
     float d=_Style<6.5 ? r : (_Style<7.5 ? max(abs(p.x),abs(p.y)) : abs(p.x)+abs(p.y));
     if(_FloorTileMetres>0) {
      // Mirrored repeat works on existing clamp textures and avoids opposite-edge jumps.
      // Explicit unwrapped gradients retain correct mip density across the folds.
      float2 t=1-abs(frac(i.floorUv*.5)*2-1);
      c*=SAMPLE_TEXTURE2D_GRAD(_MainTex,sampler_MainTex,t,ddx(i.floorUv),ddy(i.floorUv));
     } else c*=SAMPLE_TEXTURE2D(_MainTex,sampler_MainTex,i.uv);
     c.a*=1-smoothstep(1-max(_Soft,.001),1,d);
    }
    else if(_Style<.5)c*=SAMPLE_TEXTURE2D(_MainTex,sampler_MainTex,i.uv);
    else if(_Style<1.5)c.a*=mask*(.55+.45*n);
    else if(_Style<2.5)c.a*=mask*(1-smoothstep(.02,.05,abs(p.x-.18*sin(9*p.y)-.06*sin(28*p.y)-.02*sin(81*p.y))));
    else if(_Style<3.5)c.a*=(1-smoothstep(.08,.1,abs(abs(p.x)-.55)))*step(.26,frac(p.y*18+abs(p.x)*4))*(.5+.5*n);
    else if(_Style<4.5)c.a*=step(abs(p.x),p.y>.1?.52*(1-p.y):.1);
    else c.a*=mask*(.5+.5*step(.06,min(frac(i.uv.x*10),frac(i.uv.y*10))));
    return c;
   }
   ENDHLSL
  }
 }
}
