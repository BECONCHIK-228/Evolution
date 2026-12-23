using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos
{
    // One draw batch per model / detail level. No scene object per tree.
    public sealed class Grove : MonoBehaviour
    {
        private struct Plant { public Vector3 pos; public Matrix4x4 matrix; public int model; }
        private readonly Dictionary<Vector2Int,List<Plant>> cells=new Dictionary<Vector2Int,List<Plant>>();
        private readonly Mesh[] models=new Mesh[24];
        private readonly List<Transform>[] batches=new List<Transform>[24];
        private readonly int[] count=new int[24];
        private readonly List<GameObject> trunks=new List<GameObject>();
        private Material leaf;
        private Camera view;
        private Vector3 last=new Vector3(99999,0,99999);
        private const float Size=100;
        private static Vector2Int Cell(Vector3 p) => new Vector2Int(Mathf.FloorToInt(p.x/Size),Mathf.FloorToInt(p.z/Size));

        public void Initialize(Material source,DistrictData district)
        {
            leaf=new Material(source) { enableInstancing=true };
            var wood=Resources.Load<TextAsset>("Grove");
            CityReader.Read(wood.bytes,(species,lod,solid,v,t)=>{
                int key=species*3+lod;
                models[key]=District.MakeMesh("Tree "+key,v,t);
                models[key].UploadMeshData(true);
                batches[key]=new List<Transform>();
            });
            Resources.UnloadAsset(wood);
            var positions=Resources.Load<TextAsset>("Planting");
            using(var r=new BinaryReader(new MemoryStream(positions.bytes)))
            {
                int n=r.ReadInt32();
                for(int i=0;i<n;++i)
                {
                    int kind=r.ReadInt32();
                    var pos=new Vector3(r.ReadSingle(),0,r.ReadSingle());
                    pos.y=district.Height(pos.x,pos.z);
                    float scale=r.ReadSingle(),yaw=r.ReadSingle(),spread=r.ReadSingle();
                    var matrix=Matrix4x4.TRS(pos,Quaternion.Euler(0,yaw,0),new Vector3(scale*spread,scale,scale*spread));
                    var cell=Cell(pos);
                    if(!cells.TryGetValue(cell,out var trees)) cells.Add(cell,trees=new List<Plant>());
                    trees.Add(new Plant{pos=pos,matrix=matrix,model=kind});
                }
            }
            Resources.UnloadAsset(positions);
        }

        private void UpdateCollision(Vector3 pos)
        {
            int active=0;
            Vector2Int center=Cell(pos);
            for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++)
            {
                if(!cells.TryGetValue(center+new Vector2Int(i,j),out var seeds))continue;
                foreach(var t in seeds)
                {
                    if((t.pos-pos).sqrMagnitude>26*26) continue;
                    if(trunks.Count==active)
                    {
                        var obj=new GameObject("Local trunk");
                        obj.transform.SetParent(transform,false);
                        var col=obj.AddComponent<CapsuleCollider>();
                        col.height=4.5f;col.radius=.19f;col.center=Vector3.up*2.15f;
                        trunks.Add(obj);
                    }
                    var trunk=trunks[active++];
                    trunk.transform.position=t.pos;trunk.SetActive(true);
                }
            }
            for(int i=active;i<trunks.Count;i++)trunks[i].SetActive(false);
            last=pos;
        }

        private void LateUpdate()
        {
            if(!view)view=Camera.main;
            if(!view)return;
            var pos=view.transform.position;
            if((pos-last).sqrMagnitude>16)UpdateCollision(pos);
            var center=Cell(pos);
            var forward=view.transform.forward;
            for(int x=-7;x<=7;x++)for(int z=-7;z<=7;z++)
            {
                if(!cells.TryGetValue(center+new Vector2Int(x,z),out var plants))continue;
                foreach(var t in plants)
                {
                    Vector3 delta=t.pos-pos;
                    float dist=delta.sqrMagnitude;
                    if(dist>680*680 || Vector3.Dot(delta,forward)+18 < .38f*Mathf.Sqrt(dist))continue;
                    int k=t.model*3+(dist<58*58?0:dist<182*182?1:2);
                    if(count[k]==batches[k].Count)
                    {
                        var obj=new GameObject("Crown");
                        obj.transform.SetParent(transform,false);
                        obj.AddComponent<MeshFilter>().sharedMesh=models[k];
                        var renderer=obj.AddComponent<MeshRenderer>();
                        renderer.sharedMaterial=leaf;
                        renderer.shadowCastingMode=ShadowCastingMode.On;
                        batches[k].Add(obj.transform);
                    }
                    Transform instance=batches[k][count[k]++];
                    if(!instance.gameObject.activeSelf)instance.gameObject.SetActive(true);
                    if(instance.position!=t.pos)
                    {
                        instance.SetPositionAndRotation(t.pos,t.matrix.rotation);
                        instance.localScale=t.matrix.lossyScale;
                    }
                }
            }
            for(int i=0;i<count.Length;i++)
            {
                for(int j=count[i];j<batches[i].Count;j++)
                    if(batches[i][j].gameObject.activeSelf)batches[i][j].gameObject.SetActive(false);
                count[i]=0;
            }
        }
        private void OnDestroy()
        {
            foreach(var model in models)if(model)Destroy(model);
            if(leaf)Destroy(leaf);
        }
    }
}
