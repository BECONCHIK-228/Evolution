Shader "Panos/Summer"
{
 Properties
 {
    [HideInInspector] _PePreview ("Editor preview distance", Float) = 0
 }
 SubShader
 {
    Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" }
    Pass
    {
        Tags { "LightMode"="UniversalForward" }
        Cull Off
        HLSLPROGRAM
        #pragma vertex vert
        #pragma target 3.5
        #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
        #pragma multi_compile_fragment _ _SHADOWS_SOFT
        #pragma multi_compile_instancing
        #pragma fragment frag
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        sampler2D _PeRoad,_PeGrass,_PeWall,_PePath;
        sampler2D _PeGround,_PeSand,_PeRock,_PeSoil,_PeClay,_PeCliff;
        float4 _PeBounds;
        float4 _Weather,_Horizon,_Pools[12];
        float _PePreview; // Zero in Play; extend atmospheric visibility in the map editor.
        float _Breeze;
        float3 _SunDir;
        float grain(float2 p){float3 h=frac(float3(p.xyx)*.1031);h+=dot(h,h.yzx+33.33);return frac((h.x+h.y)*h.z);}
        struct App { float4 positionOS : POSITION; float4 tint : COLOR; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
        struct Vary { float4 clipPos : SV_POSITION; float4 tint : COLOR; float2 uv : TEXCOORD0; float3 world : TEXCOORD1; };
        Vary vert(App a)
        {
            UNITY_SETUP_INSTANCE_ID(a);
            Vary v;
            v.world = TransformObjectToWorld(a.positionOS.xyz);
            if (round(a.tint.a*255)==9)
            {
                float sway = sin(dot(v.world.xz,float2(.25,.21))+_Breeze*1.7);
                sway += .37*sin(dot(v.world.xyz,float3(1,.7,1.3))+_Breeze*3.1);
                v.world.xz += float2(1,.38)*sway*saturate(a.positionOS.y*.09)*(.13+.25*_Weather.y);
            }
            v.clipPos = TransformWorldToHClip(v.world);
            v.tint = a.tint;
            v.uv = a.uv;
            return v;
        }
        half3 spaceColor(half3 rgb)
        {
            #if defined(UNITY_COLORSPACE_GAMMA)
                return rgb;
            #else
                return SRGBToLinear(rgb);
            #endif
        }
        half3 sampleRGB(sampler2D map, float2 coords)
        {
            half3 s=tex2D(map,coords).rgb;
            #if defined(UNITY_COLORSPACE_GAMMA)
                return s;
            #else
                return LinearToSRGB(s);
            #endif
        }
        float field(float2 p)
        {
            float2 i=floor(p), f=frac(p);
            f=f*f*(3-2*f);
            return lerp(lerp(grain(i),grain(i+float2(1,0)),f.x),
                        lerp(grain(i+float2(0,1)),grain(i+1),f.x),f.y);
        }
        float3 rockColor(float2 coords)
        {
            float3 c=sampleRGB(_PeCliff,coords);
            float grey=dot(c,float3(.3,.55,.15));
            return lerp(grey*float3(.98,1,1.02),c,.13)*.81;
        }
        half4 frag(Vary v) : SV_Target
        {
            float type = round(v.tint.a*255);
            float3 rgb = v.tint.rgb;
            float2 uv = frac(v.uv);
            float2 pix = fwidth(v.uv);
            float dist = distance(v.world, _WorldSpaceCameraPos);
            float night=_Weather.x, rain=_Weather.y;
            float litWindow=0;
            float3 dir=normalize(_WorldSpaceCameraPos-v.world);
            float3 N=normalize(cross(ddy(v.world),ddx(v.world)));
            float2 wallUV=float2(dot(v.world.xz,float2(N.z,-N.x)),v.world.y);
            if(type==8 || type==7)
                rgb*=clamp(sampleRGB(_PeWall,wallUV/float2(9,12.5))*2.23,.56,1.3);
            if(type==8)
            {
                float2 d = abs(uv-float2(.5,.55));
                float2 win = 1-smoothstep(float2(.22,.235),float2(.23,.245)+pix,d);
                float frame = step(.014,d.x)*step(.013,abs(uv.y-.64));
                float rand = frac(sin(dot(floor(v.uv),float2(12.99,48.334)))*4375.55);
                float3 glass=lerp(float3(.08,.14,.19),float3(.59,.66,.68),rand*.83);
                glass=lerp(glass,_Horizon.rgb,saturate(.23-dir.y*.36));
                glass*=.65+.35*smoothstep(.316,.49,uv.y);
                glass+=step(.63,rand)*.09*sin(uv.x*68);

                float3 facade = lerp(rgb, lerp(float3(.87,.86,.81),glass,frame),win.x*win.y);
                float sill=step(.286,uv.y)*step(uv.y,.32)*step(d.x,.26);
                facade=lerp(facade,float3(.73,.73,.68),sill);
                facade*=1-.19*step(.22,uv.y)*step(uv.y,.28)*step(d.x,.25);
                litWindow = win.x*win.y*frame*step(.69,rand)*night;
                facade *=  .87+.13*step(.018,min(uv.x,uv.y));
                rgb = lerp(facade,rgb*.89,smoothstep(130,380,dist));
                rgb *= lerp(.67,1.,smoothstep(.0,2.4,v.uv.y*3.12));
            }
            if(type==2)
            {
                float2 st=v.world.xz*.012;
                float wave=sampleRGB(_PeGrass,st+float2(0,_Breeze*.008)).r+sampleRGB(_PeWall,st.yx-float2(_Breeze*.01,0)).g;
                wave+=.16*sin(v.world.z*2+_Breeze+sin(v.world.x*.4)*3);
                wave=wave-.9;
                rgb=lerp(float3(.125,.286,.33),_Horizon.rgb,.48*pow(1-abs(dir.y),3))+.14*wave;
            }
            if(type==0 || type==1 || type==3)
                rgb *= .97+.03*sin(v.world.x*1.7)*sin(v.world.z*.58);
            float3 normal=normalize(cross(ddy(v.world),ddx(v.world)));
            if(dot(normal,_WorldSpaceCameraPos-v.world)<0)normal=-normal;
            float sunlight=saturate(dot(normal,_SunDir));
            float rough=grain(floor(v.world.xz*26));
            if(type==0 || type==1 || type==12 || type==16)
            {
                float2 p=v.world.xz;
                // R bank proximity, G woodland, B grade, A unpaved tracks.
                float4 map=tex2D(_PeGround,(p-_PeBounds.xy)*_PeBounds.zw);
                float broad=field(p/62);
                float patchiness=.52*field(p/12)+.31*field(p/3.2)+.17*field(p/.68);
                float breakup=patchiness-.5;
                float2 rotated=float2(.8*p.x+.6*p.y,.8*p.y-.6*p.x);
                float3 grass=lerp(sampleRGB(_PeGrass,p/4.7),sampleRGB(_PeGrass,rotated/7.6),patchiness);
                grass=grass*lerp(float3(.65,1.02,.52),float3(1.04,1.26,.68),broad);
                grass*=1-.24*map.g;
                float3 dirt=sampleRGB(_PeSoil,rotated/3.7);
                float3 sand=sampleRGB(_PeSand,p/4.3);
                float3 clay=sampleRGB(_PeClay,rotated/2.5)*float3(1.03,.76,.61);
                float3 stone=lerp(sampleRGB(_PeRock,p/4.9),rockColor(rotated/4.3),smoothstep(.26,.64,patchiness+.19*map.b));
                float bare=smoothstep(.57,.76,patchiness+.17*map.g+.13*(broad-.5));
                bare=max(bare,smoothstep(.12,.59,map.a+breakup*.32));
                float bank=smoothstep(.065,.48,map.r+breakup*.26);
                float exposed=smoothstep(.31,.77,map.b+breakup*.85+.25*(broad-.5));
                float rock=smoothstep(.56,.91,map.b+breakup*.79+.12*broad);
                float clayBand=smoothstep(.33,.73,broad+breakup);
                rgb=lerp(grass,dirt,bare);
                rgb=lerp(rgb,lerp(dirt,clay,clayBand),exposed);
                rgb=lerp(rgb,lerp(sand,clay,smoothstep(.56,.86,broad+breakup)),bank);
                rgb=lerp(rgb,stone,max(rock,bank*smoothstep(.6,.81,patchiness)));
                // Perturb the lighting at foot level without displacing collision edges.
                float relief=dot(rgb,float3(.3,.55,.15));
                float3 dx=ddx(v.world),dy=ddy(v.world);
                float3 tx=cross(dy,normal),ty=cross(normal,dx);
                float det=dot(dx,tx);
                float3 grad=(ddx(relief)*tx+ddy(relief)*ty)*sign(det)/max(abs(det),1e-7);
                float3 micro=normalize(normal+grad*.055*(1-smoothstep(8,38,dist)));
                rgb*=(.83+.24*saturate(dot(micro,_SunDir)))*(.93+.14*rough)*(1-rain*(.16+.2*bare+.14*bank));
            }
            if(type==16)
            {
                float2 p=v.world.xz;
                // Project the outcrop along the river, keeping strata continuous
                // across adjacent triangles even when their normals differ.
                float2 cliff=float2(p.x-.18*p.y,v.world.y+.4*field(p/8));
                float3 ledge=lerp(rockColor(cliff/5.7),rockColor(cliff/2.3),field(p/4));
                float3 scree=sampleRGB(_PeRock,p/2.8);
                float3 rock=lerp(ledge*1.22,scree,.17+.39*field(p/5));
                float3 sand=sampleRGB(_PeSand,p/4.3)*float3(1.09,1.02,.92);
                float mixSand=smoothstep(.26,.69,v.uv.x+.39*(field(p/3)-.5)+.2*(rough-.5));
                float wetEdge=1-smoothstep(-7.17,-6.49,v.world.y+field(p/2)*.22);
                float3 shore=lerp(rock,sand,mixSand)*(.86+.18*sunlight)*(1-.31*wetEdge-.12*rain);
                float blend=smoothstep(.0,.32,v.uv.y+.23*(field(p/3)-.5)+.07*(rough-.5));
                rgb=lerp(rgb,shore,v.uv.y==0?1:blend);
            }
            if(type==17)
            {
                float2 p=v.world.xz;
                float3 soil=sampleRGB(_PeSoil,p/3.2);
                float3 stone=sampleRGB(_PeRock,p.yx/1.35);
                float gravel=smoothstep(.38,.72,.58*field(p/8)+.31*field(p/1.3)+.21*rough);
                rgb=lerp(soil,stone,gravel)*(.79+.29*sunlight)*(.89+.22*rough)*(1-.26*rain);
            }
            if(type==3 || type==5 || type==4)
            {
                float3 road=sampleRGB(_PeRoad,v.world.xz/6.5);
                rgb=lerp(rgb,road.bbb*float3(1.47,1.52,1.61),.65);
                if(type==4)
                {
                    float2 p=v.world.xz;
                    float2 block=p/float2(.26,.13);
                    float2 aa=min(.45,fwidth(block));
                    block.x+=frac(.5*floor(block.y));
                    float2 edge=.5-abs(frac(block)-.5);
                    float2 bevel=smoothstep(float2(.009,.018)-aa,float2(.025,.05)+aa,edge);
                    float closeUp=1-smoothstep(9,32,dist);
                    float3 brick=sampleRGB(_PePath,p/3.5).ggg*float3(1.29,.96,.78);
                    brick*=lerp(.95,(.71+.29*bevel.x*bevel.y)*(.88+.24*grain(floor(block))),closeUp);
                    float3 asphalt=road.bbb*float3(1.68,1.69,1.72);
                    rgb=lerp(asphalt,brick,smoothstep(.46,.51,field(p/115)));
                    float trail=tex2D(_PeGround,(v.world.xz-_PeBounds.xy)*_PeBounds.zw).a;
                    float3 earth=sampleRGB(_PeSoil,v.world.zx/3.5);
                    rgb=lerp(rgb,earth*1.14,smoothstep(.22,.6,trail));
                }
                float grit=grain(floor(v.world.xz*9));
                rgb*=.89+rough*.17+grit*.08;
                float patch=sin(v.world.x*1.55+sin(v.world.z*.85))+cos(v.world.z*.85);
                float ripple=sin(v.world.z*37+_Breeze*5)*.035;
                rgb=lerp(rgb,rgb*.49+_Horizon.rgb*(.15+.09*patch+ripple),rain);
            }
            if(type==9)rgb*=.86+.21*sunlight;
            if(type==7 || type==8 || type==6)rgb*=.79+.29*sunlight;
            if(type==11) rgb*=.75+.23*rough;
            float shadow=MainLightRealtimeShadow(TransformWorldToShadowCoord(v.world+float3(0,.075,0)));
            float2 shadowFade=_PePreview>0 ? float2(1700,2100) : float2(82,110);
            shadow=lerp(shadow,1,smoothstep(shadowFade.x,shadowFade.y,dist));
            float shade=(1-shadow)*(1-night)*(1-_Weather.w*.76);
            rgb*=lerp(float3(1,1,1),float3(.52,.61,.73),shade);
            if(type==6)rgb*=.78+rough*.23;
            rgb*=lerp(float3(1,1,1),float3(1.09,.81,.62),_Horizon.w);
            rgb*=lerp(float3(1,1,1),float3(.16,.22,.35),night);
            rgb*=1-.19*_Weather.w;
            rgb+=litWindow*float3(.93,.65,.32);
            if(type==13)rgb=lerp(rgb*.7,float3(1,.86,.54),night);
            if(type==15)rgb+=float3(1,.06,.02)*night;
            if(type==14)rgb*=.71+.38*sunlight;
            if(night>.01 && dist<130)
            {
                float pool=0;
                for(int l=0;l<12;l++)
                {
                    float2 delta=v.world.xz-_Pools[l].xy;
                    pool+=pow(saturate(1-dot(delta,delta)/max(1.,_Pools[l].z)),2)*saturate(1-abs(v.world.y-_Pools[l].w)/10);
                }
                rgb+=float3(.84,.59,.27)*night*pool*(.48+.38*rain)*(1-smoothstep(75,130,dist));
            }
            float haze=smoothstep(lerp(75.,4.,_Weather.z),lerp(780.-rain*320.,150.,_Weather.z),dist/max(1.,_PePreview));
            return half4(spaceColor(lerp(rgb,_Horizon.rgb,haze)),1);
        }
        ENDHLSL
    }
    Pass
    {
        Name "Caster"
        Tags { "LightMode"="ShadowCaster" }
        Cull Off ZWrite On ColorMask 0
        HLSLPROGRAM
        #pragma target 3.5
        #pragma vertex shadowVert
        #pragma fragment shadowFrag
        #pragma multi_compile_instancing
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        struct ShadowIn {float4 p:POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
        float4 shadowVert(ShadowIn i):SV_POSITION
        {
            UNITY_SETUP_INSTANCE_ID(i);
            return TransformObjectToHClip(i.p.xyz);
        }
        half4 shadowFrag():SV_Target {return 0;}
        ENDHLSL
    }
 }
}
