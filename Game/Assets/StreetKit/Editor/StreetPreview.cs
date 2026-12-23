using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEditor;
using Object = UnityEngine.Object;

namespace Panos.Editor
{
    // Only the nine 300 m sectors around the current focus are decoded.
    internal sealed class StreetPreview : IDisposable
    {
        readonly List<Mesh> meshes = new();
        readonly List<MeshCollider> ground = new();
        readonly List<GameObject> instances = new();
        GameObject root;
        Material surface;
        Texture2D weights;
        public GameObject ghost;
        public int Count => ground.Count;
        public bool Active => root;

        static void Hide(GameObject go)
        {
            foreach (var t in go.GetComponentsInChildren<Transform>(true))
                t.gameObject.hideFlags = HideFlags.HideAndDontSave | HideFlags.NotEditable;
        }

        public void Load(DistrictData data, Vector3 focus)
        {
            Dispose();
            root = new GameObject("Street preview");
            Hide(root);
            surface = new Material(Resources.Load<Shader>("Summer")) { hideFlags = HideFlags.HideAndDontSave };
            void Texture(string key, string name) => surface.SetTexture("_Pe"+key, Resources.Load<Texture2D>(name));
            Texture("Wall","concrete_wall_004"); Texture("Road","worn_asphalt");
            Texture("Grass","grass_path_2"); Texture("Path","pavement_02");
            Texture("Sand","sand_01"); Texture("Cliff","rock_boulder_cracked");
            Texture("Rock","rocky_terrain_02"); Texture("Clay","dry_ground_01"); Texture("Soil","brown_mud_03");
            var e = data.extent;
            weights = new Texture2D(2048,2048,TextureFormat.RGBA32,true,true)
                { wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.HideAndDontSave };
            weights.SetPixelData(File.ReadAllBytes("Assets/Resources/GroundWeights.bytes"),0);
            weights.Apply(true,true);
            surface.SetTexture("_PeGround",weights);
            surface.SetVector("_PeBounds",new Vector4(e[0],e[1],1/(e[2]-e[0]),1/(e[3]-e[1])));
            surface.SetVector("_SunDir",new Vector3(.3f,.85f,.4f));
            surface.SetVector("_Horizon",new Vector4(.7f,.82f,.92f,0));
            surface.SetVector("_Weather",Vector4.zero);
            int cx = Mathf.FloorToInt(focus.x/300), cz = Mathf.FloorToInt(focus.z/300);
            if (cx <= 0) Read("Rudnichny",cx,cz);
            if (cx >= -1) Read("RudnichnyEast",cx,cz);
            if (Count==0) throw new InvalidDataException("Нет секторов в этой точке");
            Physics.SyncTransforms();
        }

        void Read(string file,int cx,int cz)
        {
            using var r = new BinaryReader(File.OpenRead("Assets/Resources/"+file+".bytes"));
            if (new string(r.ReadChars(4))!="PE01" || r.ReadInt32()!=300) throw new InvalidDataException(file);
            int count=r.ReadInt32();
            for(int i=0;i<count;i++)
            {
                int x=r.ReadInt32(), z=r.ReadInt32(), kind=r.ReadInt32(), nv=r.ReadInt32(), ni=r.ReadInt32();
                long length=(long)nv*CityReader.Stride+ni*4L;
                if(nv<3 || nv>2000000 || ni<3 || ni>10000000 || ni%3!=0 ||
                   length>r.BaseStream.Length-r.BaseStream.Position) throw new InvalidDataException(file);
                if(Math.Abs(x-cx)>1 || Math.Abs(z-cz)>1){r.BaseStream.Position+=length;continue;}
                var vertices=r.ReadBytes(nv*CityReader.Stride);
                var indices=new int[ni];
                Buffer.BlockCopy(r.ReadBytes(ni*4),0,indices,0,ni*4);
                var mesh=District.MakeMesh("Preview",vertices,indices);
                meshes.Add(mesh);
                var tile=new GameObject("Preview tile");
                tile.transform.SetParent(root.transform,false);
                Hide(tile);
                tile.AddComponent<MeshFilter>().sharedMesh=mesh;
                tile.AddComponent<MeshRenderer>().sharedMaterial=surface;
                if(kind==1)
                {
                    var collider=tile.AddComponent<MeshCollider>();
                    collider.sharedMesh=mesh;
                    ground.Add(collider);
                }
            }
        }

        public bool Hit(Ray ray,out RaycastHit result)
        {
            result=default;
            float limit=2000;
            foreach(var c in ground)
                if(c && c.Raycast(ray,out var h,limit))
                { limit=h.distance; result=h; }
            return result.collider && result.normal.y>.65f;
        }

        public void Refresh()
        {
            foreach(var obj in instances) if(obj) Object.DestroyImmediate(obj);
            instances.Clear();
            foreach(var layout in Resources.LoadAll<StreetLayout>("StreetLayouts"))
                foreach(var item in layout.items)
                    if(item.prefab) instances.Add(Show(item));
        }

        GameObject Show(StreetLayout.Item item)
        {
            var obj=StreetLayout.Spawn(item,root.transform);
            Hide(obj);
            foreach(var c in obj.GetComponentsInChildren<Collider>()) c.enabled=false;
            return obj;
        }

        public void SetGhost(GameObject prefab)
        {
            if(ghost) Object.DestroyImmediate(ghost);
            if(!prefab) return;
            ghost=Show(new StreetLayout.Item{prefab=prefab});
            ghost.SetActive(false);
        }

        public void Dispose()
        {
            if(root) Object.DestroyImmediate(root);
            foreach(var mesh in meshes) if(mesh) Object.DestroyImmediate(mesh);
            if(surface) Object.DestroyImmediate(surface);
            if(weights) Object.DestroyImmediate(weights);
            meshes.Clear();ground.Clear();instances.Clear();
        }
    }
}
