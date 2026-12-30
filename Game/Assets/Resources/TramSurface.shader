Shader "Panos/TramSurface"
{
    Properties
    {
        [NoScaleOffset] _BedDetail("Concrete / ballast mineral detail (linear)",2D)="gray" {}
        [NoScaleOffset] _GrassDetail("Mown turf detail",2D)="white" {}
        [NoScaleOffset] _AsphaltDetail("Embedded road asphalt",2D)="white" {}
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _SHADOWS_SOFT
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            TEXTURE2D(_BedDetail); SAMPLER(sampler_BedDetail);
            TEXTURE2D(_GrassDetail); SAMPLER(sampler_GrassDetail);
            TEXTURE2D(_AsphaltDetail); SAMPLER(sampler_AsphaltDetail);
            struct Vertex { float4 positionOS : POSITION; float3 normalOS : NORMAL; half4 color : COLOR0; float2 cover : TEXCOORD0; };
            struct Fragment { float4 clipPos : SV_POSITION; float3 world : TEXCOORD0; float3 normal : TEXCOORD1; half4 color : COLOR0; float fog : TEXCOORD2; float2 cover : TEXCOORD3; };
            Fragment Vert(Vertex v)
            {
                Fragment o;
                o.world=TransformObjectToWorld(v.positionOS.xyz);
                o.clipPos=TransformWorldToHClip(o.world);
                o.normal=TransformObjectToWorldNormal(v.normalOS);
                o.color=v.color;o.cover=v.cover;
                o.fog=ComputeFogFactor(o.clipPos.z);
                return o;
            }
            half4 Frag(Fragment i) : SV_Target
            {
                InputData input=(InputData)0;
                input.positionWS=i.world;
                input.normalWS=normalize(i.normal);
                // Native curve geometry and split-crossing gradients stay intact. One periodic
                // world projection across both rails/mesh tiles and both LODs, 800 texels/metre.
                float2 uv=i.world.xz/2.56;
                float2 ux=ddx(uv), uy=ddy(uv);
                half2 cover=saturate(i.cover);
                half gravel=saturate(i.color.a);
                half cement=max(0,1.0h-gravel-cover.x-cover.y);
                half3 modifier=0; half tone=0; float height=0;
                // The visually constant interior of a style takes only one texture fetch.
                // Two are blended at the already authored transition points; use explicit
                // gradients to keep anisotropic mips correct in branches and across tiles.
                if (cement+gravel>0.0001h)
                {
                    half3 mineral=SAMPLE_TEXTURE2D_GRAD(_BedDetail,sampler_BedDetail,uv,ux,uy).rgb;
                    half c=mineral.r-.5h; half g=mineral.g-.5h;
                    modifier+=cement*(1.0h+1.05h*c)+gravel*(1.0h+1.18h*g);
                    tone+=cement*c+gravel*g;
                    height+=cement*c*.0028h+gravel*(mineral.b-.5h)*.017h;
                }
                if (cover.x>0.0001h)
                {
                    half3 turf=SAMPLE_TEXTURE2D_GRAD(_GrassDetail,sampler_GrassDetail,uv,ux,uy).rgb;
                    half v=dot(turf,half3(.25,.55,.20));
                    modifier+=cover.x*(.72h+turf*.68h);
                    tone+=cover.x*(v-.55h);
                    height+=cover.x*(v-.55h)*.0085h;
                }
                if (cover.y>0.0001h)
                {
                    // Same shared 2K map as generated roads (one 5 m physical repeat).
                    half3 asphalt=SAMPLE_TEXTURE2D_GRAD(_AsphaltDetail,sampler_AsphaltDetail,uv*.512,ux*.512,uy*.512).rgb;
                    half v=dot(asphalt,half3(.25,.55,.20));
                    modifier+=cover.y*(.60h+.68h*asphalt);
                    tone+=cover.y*(v-.55h);
                    height+=cover.y*(v-.55h)*.003h;
                }
                // Surface-gradient bump: no tangent channel or extra texture samples. Derivatives
                // are based on the mip-filtered field and fade naturally with viewing distance.
                float3 n=input.normalWS,dpdx=ddx(i.world),dpdy=ddy(i.world);
                float3 r1=cross(dpdy,n),r2=cross(n,dpdx);
                float det=dot(dpdx,r1);
                float3 slope=(ddx(height)*r1+ddy(height)*r2)*sign(det)/max(abs(det),1e-8);
                input.normalWS=normalize(n-clamp(slope,-.55,.55));
                input.viewDirectionWS=GetWorldSpaceNormalizeViewDir(i.world);
                input.shadowCoord=TransformWorldToShadowCoord(i.world);
                input.bakedGI=SampleSH(input.normalWS);
                input.normalizedScreenSpaceUV=GetNormalizedScreenSpaceUV(i.clipPos);
                input.shadowMask=1;
                SurfaceData surface=(SurfaceData)0;
                half3 tint=i.color.rgb;
                #ifndef UNITY_COLORSPACE_GAMMA
                    tint=SRGBToLinear(tint);
                #endif
                surface.albedo=tint*max(.35h,modifier);
                surface.occlusion=surface.alpha=1;
                surface.metallic=.08;
                surface.smoothness=saturate(.30h-.10h*gravel-.18h*cover.x-.15h*cover.y-tone*.09h);
                half4 result=UniversalFragmentPBR(input,surface);
                result.rgb=MixFog(result.rgb,i.fog);
                return result;
            }
            ENDHLSL
        }
    }
}
