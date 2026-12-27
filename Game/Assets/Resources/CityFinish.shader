Shader "Panos/CityFinish"
{
    Properties
    {
        [MainTexture] _BaseMap("Albedo", 2D) = "white" {}
        [MainColor] _BaseColor("Color", Color) = (1,1,1,1)
        _Tint("Tint", Color) = (1,1,1,1)
        _Grain("Grain", 3D) = "" {}
        _Profile("Pattern", Vector) = (1,0.01,0.5,0.4)
        _State("State", Vector) = (0.75,0,0,0)
        _Age("Age", Vector) = (0,0,0,0)
        _Direction("Direction", Float) = 0
        [HideInInspector] _Cull("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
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
            TEXTURE3D(_Grain);
            SAMPLER(sampler_Grain);
            TEXTURE2D(_BaseMap);
            SAMPLER(sampler_BaseMap);
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST, _BaseColor, _Tint, _Profile, _State, _Age;
                float _Direction;
            CBUFFER_END

            struct Vertex { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; };
            struct Fragment
            {
                float4 clipPos : SV_POSITION;
                float3 world : TEXCOORD0;
                float3 normal : TEXCOORD1;
                float3 metres : TEXCOORD2;
                float2 uv : TEXCOORD3;
                float fog : TEXCOORD4;
            };
            Fragment Vert(Vertex v)
            {
                Fragment o;
                o.world = TransformObjectToWorld(v.positionOS.xyz);
                o.clipPos = TransformWorldToHClip(o.world);
                o.normal = TransformObjectToWorldNormal(v.normalOS);
                o.metres = v.positionOS.xyz * float3(length(TransformObjectToWorldDir(float3(1,0,0),false)),
                    length(TransformObjectToWorldDir(float3(0,1,0),false)), length(TransformObjectToWorldDir(float3(0,0,1),false)));
                o.uv = TRANSFORM_TEX(v.uv, _BaseMap);
                o.fog = ComputeFogFactor(o.clipPos.z);
                return o;
            }
            float3 Grain(float3 p) { return SAMPLE_TEXTURE3D(_Grain, sampler_Grain, p / 64).rgb; }
            half4 Frag(Fragment i) : SV_Target
            {
                float3 p = i.metres;
                float sn, cs;
                sincos(_Direction, sn, cs);
                p.xz = mul(float2x2(cs,-sn,sn,cs), p.xz);
                p += frac(_Age.w * .618034) * 13;
                float3 coarse = Grain(p * 2.4);
                float3 detail = p / max(.0005, _Profile.y);
                int pattern = (int)_Profile.x;
                if (pattern == 3) detail.x = detail.x * .045 + coarse.y * 3;
                if (pattern == 9) detail.y *= .2;
                float3 grain = Grain(detail) - .5;
                float variation = grain.x + (coarse.x - .5) * .44;
                if (pattern == 12) variation += Grain(detail * float3(.1,1,1)).g - .5;
                float3 color = SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,i.uv).rgb * _BaseColor.rgb * _Tint.rgb;
                color *= max(.1, 1 + variation * _Profile.z * 1.8);
                if (pattern == 6)
                {
                    float3 n = abs(TransformWorldToObjectNormal(i.normal));
                    float2 brick = (n.y > .7 ? p.xz : (n.z > n.x ? p.xy : p.zy)) / float2(.26,.08);
                    brick.x += floor(brick.y) * .5;
                    float2 edge = abs(frac(brick) - .5);
                    float joint = smoothstep(.44,.49,max(edge.x,edge.y * 1.06));
                    color = lerp(color,.38,joint * saturate(1 - length(fwidth(p)) * 8));
                }
                color = lerp(color, Luminance(color) + .13, _Age.x * .7);
                color = lerp(color, .32, _Age.y * smoothstep(.62,.85,coarse.g + grain.y * .35));
                float rust = smoothstep(1 - _Age.z,1.15 - _Age.z,coarse.b + grain.z * .15) * saturate(_Age.z * 8);
                color = lerp(color,float3(.26,.067,.017),rust);
                color = lerp(color,float3(.079,.056,.031),_State.w * coarse.r);
                InputData input = (InputData)0;
                input.positionWS = i.world;
                input.normalWS = normalize(i.normal + grain * _Profile.w);
                input.viewDirectionWS = GetWorldSpaceNormalizeViewDir(i.world);
                input.shadowCoord = TransformWorldToShadowCoord(i.world);
                input.bakedGI = SampleSH(input.normalWS);
                input.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.clipPos);
                input.shadowMask = 1;
                SurfaceData surface = (SurfaceData)0;
                surface.albedo = color * (1 - .32 * _State.z);
                surface.occlusion = surface.alpha = 1;
                surface.metallic = _State.y * (1 - rust);
                surface.smoothness = lerp(1 - _State.x, .94, _State.z);
                half4 result = UniversalFragmentPBR(input,surface);
                result.rgb = MixFog(result.rgb,i.fog);
                return result;
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/ShadowCaster"
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
    }
}
