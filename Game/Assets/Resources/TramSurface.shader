Shader "Panos/TramSurface"
{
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
            struct Vertex { float4 positionOS : POSITION; float3 normalOS : NORMAL; half4 color : COLOR0; };
            struct Fragment { float4 clipPos : SV_POSITION; float3 world : TEXCOORD0; float3 normal : TEXCOORD1; half4 color : COLOR0; float fog : TEXCOORD2; };
            Fragment Vert(Vertex v)
            {
                Fragment o;
                o.world=TransformObjectToWorld(v.positionOS.xyz);
                o.clipPos=TransformWorldToHClip(o.world);
                o.normal=TransformObjectToWorldNormal(v.normalOS);
                o.color=v.color;
                o.fog=ComputeFogFactor(o.clipPos.z);
                return o;
            }
            half4 Frag(Fragment i) : SV_Target
            {
                InputData input=(InputData)0;
                input.positionWS=i.world;
                input.normalWS=normalize(i.normal);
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
                surface.albedo=tint;
                surface.occlusion=surface.alpha=1;
                surface.metallic=.08;
                surface.smoothness=.32;
                half4 result=UniversalFragmentPBR(input,surface);
                result.rgb=MixFog(result.rgb,i.fog);
                return result;
            }
            ENDHLSL
        }
    }
}
