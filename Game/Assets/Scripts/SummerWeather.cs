using System;
using UnityEngine;

namespace Panos
{
    public sealed class SummerWeather : MonoBehaviour
    {
        private Light sun;
        private Camera view;
        private PointOfInterest[] lamps;
        private DistrictData terrain;
        private readonly Vector4[] pools=new Vector4[12];
        private readonly float[] distances=new float[12];
        private Vector3 cached=Vector3.one*99999;
        private Material sky, rainMaterial;
        private Mesh drops;
        private Texture2D groundWeights;
        private MeshRenderer rain;
        private float clock=17.4f,wet,fog,clouds,simTime;
        private int mode;
        private static readonly string[] Names={"Ясно","Дождь","Туман","Облачно"};
        public string Status => $"{(int)clock:00}:{(int)((clock%1)*60):00}   ·   {Names[mode]}";
        public void Initialize(Camera camera, Light daylight, DistrictData district)
        {
            view=camera; sun=daylight; lamps=district.lamps; terrain=district;
            sun.shadows=LightShadows.Soft;
            Shader.SetGlobalTexture("_PeWall",Resources.Load<Texture2D>("concrete_wall_004"));
            Shader.SetGlobalTexture("_PeRoad",Resources.Load<Texture2D>("worn_asphalt"));
            Shader.SetGlobalTexture("_PeGrass",Resources.Load<Texture2D>("grass_path_2"));
            Shader.SetGlobalTexture("_PePath",Resources.Load<Texture2D>("pavement_02"));
            Shader.SetGlobalTexture("_PeSand",Resources.Load<Texture2D>("sand_01"));
            Shader.SetGlobalTexture("_PeCliff",Resources.Load<Texture2D>("rock_boulder_cracked"));
            Shader.SetGlobalTexture("_PeRock",Resources.Load<Texture2D>("rocky_terrain_02"));
            Shader.SetGlobalTexture("_PeClay",Resources.Load<Texture2D>("dry_ground_01"));
            Shader.SetGlobalTexture("_PeSoil",Resources.Load<Texture2D>("brown_mud_03"));
            var weights=Resources.Load<TextAsset>("GroundWeights");
            groundWeights=new Texture2D(2048,2048,TextureFormat.RGBA32,true,true);
            groundWeights.wrapMode=TextureWrapMode.Clamp;
            groundWeights.SetPixelData(weights.bytes,0);
            groundWeights.Apply(true,true);
            Resources.UnloadAsset(weights);
            Shader.SetGlobalTexture("_PeGround",groundWeights);
            var e=district.extent;
            Shader.SetGlobalVector("_PeBounds",new Vector4(e[0],e[1],1/(e[2]-e[0]),1/(e[3]-e[1])));
            sky=new Material(Resources.Load<Shader>("Sky"));
            RenderSettings.skybox=sky;
            view.clearFlags=CameraClearFlags.Skybox;
            rainMaterial=new Material(Resources.Load<Shader>("Rain"));
            BuildRain();
            var volume=new GameObject("Rain volume");
            volume.transform.SetParent(view.transform,false);
            volume.AddComponent<MeshFilter>().sharedMesh=drops;
            rain=volume.AddComponent<MeshRenderer>();
            rain.sharedMaterial=rainMaterial;
            rain.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            Apply();
        }

        private void BuildRain()
        {
            const int count=1800;
            var rng=new System.Random(389);
            var positions=new Vector3[count*3];
            var indices=new int[count*3];
            var uv=new Vector2[count*3];
            for(int i=0;i<count;i++)
            {
                Vector3 p=new Vector3((float)rng.NextDouble()*28-14,(float)rng.NextDouble()*16,(float)rng.NextDouble()*28-14);
                for(int j=0;j<3;j++)
                {
                    positions[i*3+j]=p;
                    indices[i*3+j]=i*3+j;
                    uv[i*3+j]=new Vector2(j==0?-1:j==1?1:0,j==2?1:0);
                }
            }
            drops=new Mesh{name="July rain",vertices=positions,uv=uv,triangles=indices,bounds=new Bounds(Vector3.zero,Vector3.one*46)};
        }

        public void Preset(int weather, float hour)
        {
            mode=weather;clock=hour;wet=mode==1?1:0;fog=mode==2?1:0;clouds=mode==0?0:1;Apply();
        }
        public void Tick(float dt)
        {
            if(Input.GetKeyDown(KeyCode.F5))mode=(mode+1)%Names.Length;
            if(Input.GetKeyDown(KeyCode.F6))clock=(clock+4)%24;
            simTime+=dt;
            clock=(clock+dt/150f)%24;
            wet=Mathf.MoveTowards(wet,mode==1?1:0,dt/3);
            fog=Mathf.MoveTowards(fog,mode==2?1:0,dt/4);
            clouds=Mathf.MoveTowards(clouds,mode==0?0:1,dt/3);
            Apply();
        }

        private void Apply()
        {
            float altitude=Mathf.Sin((clock-6.5f)*Mathf.PI/14);
            float day=Mathf.SmoothStep(0,1,Mathf.InverseLerp(-.2f,.25f,altitude));
            float sunset=Mathf.Clamp01(1-Mathf.Abs(altitude-.12f)*3.1f)*(1-clouds);
            var horizon=Color.Lerp(new Color(.068f,.093f,.158f),new Color(.78f,.86f,.91f),day);
            horizon=Color.Lerp(horizon,new Color(.99f,.61f,.38f),sunset*.85f);
            horizon=Color.Lerp(horizon,new Color(.57f,.65f,.7f)*(.18f+.82f*day),clouds*.82f);
            horizon.a=1;
            view.backgroundColor=horizon;
            sun.transform.rotation=Quaternion.Euler(altitude*65,clock*15-181,0);
            sun.intensity=day*(1.32f-.74f*clouds);
            sun.color=Color.Lerp(new Color(1,.96f,.86f),new Color(1,.55f,.26f),sunset);
            RenderSettings.ambientLight=Color.Lerp(new Color(.13f,.16f,.24f),new Color(.7f,.73f,.78f),day);
            Shader.SetGlobalVector("_Weather",new Vector4(1-day,wet,fog,clouds));
            Shader.SetGlobalVector("_Horizon",new Vector4(horizon.r,horizon.g,horizon.b,sunset));
            Shader.SetGlobalVector("_SunDir",-sun.transform.forward);
            Shader.SetGlobalFloat("_Breeze",simTime);
            var pos=view.transform.position;
            if((pos-cached).sqrMagnitude>16)
            {
                cached=pos;
                for(int i=0;i<pools.Length;i++)
                {
                    pools[i]=new Vector4(-10000,-10000,1,0);
                    distances[i]=float.MaxValue;
                }
                foreach(var lamp in lamps)
                {
                    float d=(lamp.x-pos.x)*(lamp.x-pos.x)+(lamp.z-pos.z)*(lamp.z-pos.z);
                    if(d>=distances[pools.Length-1])continue;
                    int i=pools.Length-1;
                    while(i>0 && d<distances[i-1])
                    {
                        pools[i]=pools[i-1];
                        distances[i]=distances[i-1];
                        --i;
                    }
                    distances[i]=d;
                    pools[i]=new Vector4(lamp.x,lamp.z,lamp.small ? 51f : 185f,terrain.Height(lamp.x,lamp.z)+lamp.lift);
                }
                Shader.SetGlobalVectorArray("_Pools",pools);
            }
        }
        private void LateUpdate()
        {
            rain.enabled=wet>.01f;
            rain.transform.rotation=Quaternion.identity;
        }
        private void OnDestroy()
        {
            if(RenderSettings.skybox==sky)RenderSettings.skybox=null;
            Destroy(groundWeights);Destroy(sky);Destroy(rainMaterial);Destroy(drops);
        }
    }
}
