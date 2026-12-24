using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEditor;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Object = UnityEngine.Object;

namespace Panos.Editor
{
    // Keep both halves loaded; changing navigation points moves only the Scene camera.
    internal sealed class StreetPreview : IDisposable
    {
        readonly List<Mesh> meshes = new();
        readonly List<MeshCollider> ground = new();
        readonly List<GameObject> instances = new();
        readonly Dictionary<MeshCollider, BuildingReplacement> replacementColliders = new();
        readonly Dictionary<BuildingReplacement, GameObject> replacements = new();
        readonly Dictionary<(StreetLayout, int), GameObject> props = new();
        struct PickTriangle { public Vector3 a,b,c; }
        sealed class PickTile
        {
            public Bounds bounds;
            public readonly List<PickTriangle> triangles=new();
        }
        readonly List<PickTile> buildingTiles=new();
        MapFurnitureSelection furniture;
        GameObject root;
        Dictionary<int,HashSet<int>> cuts;
        int tileNumber;
        public readonly Dictionary<MeshCollider,int> TileIds=new Dictionary<MeshCollider,int>();
        Material surface;
        MaterialPropertyBlock surfaceProperties;
        Texture2D weights;
        UniversalRenderPipelineAsset previewPipeline;
        RenderPipelineAsset previousPipeline;
        readonly Dictionary<SceneView,bool> sceneLighting = new();
        public GameObject ghost;
        public int Count => ground.Count;
        public int MeshCount => meshes.Count;
        public int Triangles { get; private set; }
        public bool Active => root;

        static void Hide(GameObject go)
        {
            foreach (var t in go.GetComponentsInChildren<Transform>(true))
                t.gameObject.hideFlags = HideFlags.HideAndDontSave | HideFlags.NotEditable;
        }

        public void Load(DistrictData data)
        {
            if(Active) return;
            try
            {
                root = new GameObject("Street preview");
                Hide(root);
                var source=GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
                if(!source) throw new InvalidOperationException("Предпросмотру нужен URP.");
                previousPipeline=QualitySettings.renderPipeline;
                previewPipeline=Object.Instantiate(source);
                previewPipeline.name="Street preview lighting";
                previewPipeline.hideFlags=HideFlags.HideAndDontSave;
                previewPipeline.shadowDistance=2200;
                previewPipeline.shadowCascadeCount=4;
                previewPipeline.mainLightShadowmapResolution=4096;
                QualitySettings.renderPipeline=previewPipeline;
                var sunlight=new GameObject("Летнее солнце · предпросмотр");
                sunlight.transform.SetParent(root.transform,false);
                sunlight.transform.rotation=Quaternion.Euler(36,-49,0);
                var sun=sunlight.AddComponent<Light>();
                sun.type=LightType.Directional;
                sun.color=new Color(1,.92f,.77f);
                sun.intensity=1.35f;
                sun.shadows=LightShadows.Soft;
                sun.shadowStrength=1;
                Hide(sunlight);
                surface = new Material(Resources.Load<Shader>("Summer")) { hideFlags = HideFlags.HideAndDontSave };
                surfaceProperties = new MaterialPropertyBlock();
                void Texture(string key, string name) => surfaceProperties.SetTexture("_Pe"+key, Resources.Load<Texture2D>(name));
                Texture("Wall","concrete_wall_004"); Texture("Road","worn_asphalt");
                Texture("Grass","grass_path_2"); Texture("Path","pavement_02");
                Texture("Sand","sand_01"); Texture("Cliff","rock_boulder_cracked");
                Texture("Rock","rocky_terrain_02"); Texture("Clay","dry_ground_01"); Texture("Soil","brown_mud_03");
                var e = data.extent;
                weights = new Texture2D(2048,2048,TextureFormat.RGBA32,true,true)
                    { wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.HideAndDontSave };
                weights.SetPixelData(File.ReadAllBytes("Assets/Resources/GroundWeights.bytes"),0);
                weights.Apply(true,true);
                surfaceProperties.SetTexture("_PeGround",weights);
                surfaceProperties.SetVector("_PeBounds",new Vector4(e[0],e[1],1/(e[2]-e[0]),1/(e[3]-e[1])));
                surfaceProperties.SetVector("_SunDir",-sun.transform.forward);
                surfaceProperties.SetVector("_Horizon",new Vector4(.7f,.82f,.92f,0));
                surfaceProperties.SetVector("_Weather",Vector4.zero);
                surfaceProperties.SetFloat("_PePreview",30);
                cuts=BuildingReplacement.Cuts();tileNumber=0;
                furniture = new MapFurnitureSelection(data);
                Read("Rudnichny",0);
                Read("RudnichnyEast",.5f);
                furniture.Finish();
                if (Count==0) throw new InvalidDataException("Нет секторов карты");
                Physics.SyncTransforms();
            }
            catch { Dispose();throw; }
            finally { EditorUtility.ClearProgressBar(); }
        }

        public void LightSceneViews()
        {
            foreach(SceneView view in SceneView.sceneViews)
            {
                if(!sceneLighting.ContainsKey(view)) sceneLighting[view]=view.sceneLighting;
                view.sceneLighting=true;
                view.Repaint();
            }
        }

        void Read(string file,float progress)
        {
            using var r = new BinaryReader(File.OpenRead("Assets/Resources/"+file+".bytes"));
            if (new string(r.ReadChars(4))!="PE01" || r.ReadInt32()!=300) throw new InvalidDataException(file);
            int count=r.ReadInt32();
            for(int i=0;i<count;i++)
            {
                if(i%32==0 && EditorUtility.DisplayCancelableProgressBar("Предпросмотр всей карты",
                    file+" · "+i+" / "+count,progress+.5f*i/count))
                    throw new OperationCanceledException("Загрузка карты отменена. Можно открыть её снова.");
                int x=r.ReadInt32(), z=r.ReadInt32(), kind=r.ReadInt32(), nv=r.ReadInt32(), ni=r.ReadInt32();
                long length=(long)nv*CityReader.Stride+ni*4L;
                if(nv<3 || nv>2000000 || ni<3 || ni>10000000 || ni%3!=0 ||
                   length>r.BaseStream.Length-r.BaseStream.Position) throw new InvalidDataException(file);
                var vertices=r.ReadBytes(nv*CityReader.Stride);
                var indices=new int[ni];
                Buffer.BlockCopy(r.ReadBytes(ni*4),0,indices,0,ni*4);
                int id=tileNumber++;
                cuts.TryGetValue(id,out var cut);
                var visibleIndices=BuildingReplacement.Filter(indices,cut);
                if(visibleIndices.Length==0)continue;
                var pickTile=new PickTile();
                Vector3 Position(int i)=>new Vector3(BitConverter.ToSingle(vertices,i*24),
                    BitConverter.ToSingle(vertices,i*24+4),BitConverter.ToSingle(vertices,i*24+8));
                for(int j=0;j<indices.Length;j+=3)
                {
                    if(cut!=null && cut.Contains(j/3))continue;
                    int colorOffset=indices[j]*CityReader.Stride+12;
                    int type=vertices[colorOffset+3];
                    if(type==7 || type==13 || type==14)
                    {
                        int rgb=(vertices[colorOffset]<<16)|(vertices[colorOffset+1]<<8)|vertices[colorOffset+2];
                        if(furniture.AcceptsColor(rgb) &&
                           furniture.Add(rgb,Position(indices[j]),Position(indices[j+1]),Position(indices[j+2]),id,j/3))continue;
                    }
                    if(type<6 || type>8)continue;
                    var tri=new PickTriangle{a=Position(indices[j]),b=Position(indices[j+1]),c=Position(indices[j+2])};
                    if(pickTile.triangles.Count==0)pickTile.bounds=new Bounds(tri.a,Vector3.zero);
                    pickTile.bounds.Encapsulate(tri.a);pickTile.bounds.Encapsulate(tri.b);pickTile.bounds.Encapsulate(tri.c);
                    pickTile.triangles.Add(tri);
                }
                if(pickTile.triangles.Count>0)buildingTiles.Add(pickTile);
                var mesh=District.MakeMesh("Preview",vertices,visibleIndices);
                meshes.Add(mesh);
                Triangles+=ni/3;
                var tile=new GameObject("Preview "+x+", "+z);
                tile.transform.SetParent(root.transform,false);
                Hide(tile);
                tile.AddComponent<MeshFilter>().sharedMesh=mesh;
                SetPreviewSurface(tile.AddComponent<MeshRenderer>());
                if(kind==1)
                {
                    var collider=tile.AddComponent<MeshCollider>();
                    collider.sharedMesh=mesh;
                    ground.Add(collider);TileIds[collider]=id;
                }
            }
        }

        public bool Hit(Ray ray,out RaycastHit result,bool upwardOnly=true)
        {
            result=default;
            float limit=2000;
            foreach(var c in ground)
                if(c && c.Raycast(ray,out var h,limit))
                { limit=h.distance; result=h; }
            return result.collider && (!upwardOnly || result.normal.y>.65f);
        }
        internal static bool IntersectTriangle(Ray ray,Vector3 a,Vector3 b,Vector3 c,out float distance)
        {
            distance=0f;
            var edge1=b-a;
            var edge2=c-a;
            var p=Vector3.Cross(ray.direction,edge2);
            float determinant=Vector3.Dot(edge1,p);
            if(Mathf.Abs(determinant)<1e-7f)return false;
            float inverse=1f/determinant;
            var offset=ray.origin-a;
            float u=Vector3.Dot(offset,p)*inverse;
            if(u<0 || u>1)return false;
            var q=Vector3.Cross(offset,edge1);
            float v=Vector3.Dot(ray.direction,q)*inverse;
            if(v<0 || u+v>1)return false;
            distance=Vector3.Dot(edge2,q)*inverse;
            return distance>0;
        }

        public MapFurnitureSelection.Item PickFurniture(Ray ray,float limit)
        {
            var item=furniture?.Pick(ray,ref limit);
            if(item==null)return null;
            foreach(var collider in ground)
                if(collider && collider.Raycast(ray,out _,limit-.1f))return null;
            return item;
        }

        public bool PickBuilding(Ray ray,out Vector3 point,out BuildingReplacement replacement,out MeshCollider replacementCollider)
        {
            replacement=null;
            replacementCollider=null;
            point=default;float nearest=2000;
            bool found=false;
            foreach(var tile in buildingTiles)
            {
                if(!tile.bounds.IntersectRay(ray,out float entry) || entry>nearest)continue;
                foreach(var tri in tile.triangles)
                {
                    if(IntersectTriangle(ray,tri.a,tri.b,tri.c,out float distance) && distance<nearest)
                    {nearest=distance;found=true;}
                }
            }
            foreach(var pair in replacementColliders)
            {
                if(!pair.Key || !pair.Key.Raycast(ray,out var hit,nearest))continue;
                nearest=hit.distance;
                replacement=pair.Value;
                replacementCollider=pair.Key;
                found=true;
            }
            if(!found)return false;
            // Respect intervening terrain and other solid map geometry.
            foreach(var collider in ground)
                if(collider && collider.Raycast(ray,out var hit,nearest-.1f))return false;
            point=ray.GetPoint(nearest);return true;
        }

        public void Refresh()
        {
            foreach(var obj in instances) if(obj) Object.DestroyImmediate(obj);
            instances.Clear();
            props.Clear();
            replacementColliders.Clear();
            replacements.Clear();
            foreach(var edit in Resources.LoadAll<BuildingReplacement>("BuildingEdits"))
            {
                if(!edit.model)continue;
                var obj=Object.Instantiate(edit.model,edit.Position,Quaternion.identity,root.transform);
                replacements.Add(edit,obj);
                Hide(obj);
                foreach(var renderer in obj.GetComponentsInChildren<Renderer>())SetPreviewSurface(renderer);
                foreach(var collider in obj.GetComponentsInChildren<MeshCollider>())replacementColliders.Add(collider,edit);
                instances.Add(obj);
            }
            foreach(var layout in Resources.LoadAll<StreetLayout>("StreetLayouts"))
                for(int i=0;i<layout.items.Count;i++)
                    if(layout.items[i].prefab)
                    {
                        var obj=Show(layout.items[i]);
                        instances.Add(obj);
                        props[(layout,i)]=obj;
                    }
            Physics.SyncTransforms();
        }

        public void UpdateReplacementPosition(BuildingReplacement edit)
        {
            if(replacements.TryGetValue(edit,out var instance) && instance)
            {
                instance.transform.position=edit.Position;
                Physics.SyncTransforms();
            }
        }

        void SetPreviewSurface(Renderer renderer)
        {
            renderer.sharedMaterial=surface;
            renderer.SetPropertyBlock(surfaceProperties);
        }

        public int Pick(StreetLayout owner, Ray ray)
        {
            return PickProp(ray, float.PositiveInfinity, owner).index;
        }

        public (StreetLayout owner, int index) PickProp(Ray ray, float nearest, StreetLayout owner=null)
        {
            (StreetLayout owner, int index) selected=(null,-1);
            foreach(var pair in props)
            {
                if((owner && pair.Key.Item1!=owner) || !pair.Value) continue;
                foreach(var renderer in pair.Value.GetComponentsInChildren<Renderer>())
                    if(renderer.bounds.IntersectRay(ray,out float distance) && distance<nearest)
                    { nearest=distance; selected=pair.Key; }
            }
            if(selected.index<0)return selected;
            // Do not select through a building or other map surface.
            foreach(var collider in ground)
                if(collider && collider.Raycast(ray,out _,nearest)) return (null,-1);
            return selected;
        }

        public bool Bounds(StreetLayout owner,int index,out Bounds bounds)
        {
            bounds=default;
            if(!props.TryGetValue((owner,index),out var obj) || !obj) return false;
            bool first=true;
            foreach(var renderer in obj.GetComponentsInChildren<Renderer>())
            {
                if(first){ bounds=renderer.bounds;first=false; }
                else bounds.Encapsulate(renderer.bounds);
            }
            return !first;
        }
        public IEnumerable<MeshFilter> SelectionMeshes(StreetLayout owner,int index)
        {
            if(props.TryGetValue((owner,index),out var obj) && obj)
                foreach(var filter in obj.GetComponentsInChildren<MeshFilter>())
                    if(filter.sharedMesh)yield return filter;
        }

        public void UpdateItem(StreetLayout owner,int index)
        {
            if(props.TryGetValue((owner,index),out var obj) && obj)
            {
                var item=owner.items[index];
                obj.transform.SetPositionAndRotation(item.position,Quaternion.Euler(0,item.yaw,0));
            }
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
            foreach(var pair in sceneLighting)
                if(pair.Key) {pair.Key.sceneLighting=pair.Value;pair.Key.Repaint();}
            sceneLighting.Clear();
            if(previewPipeline)
            {
                if(QualitySettings.renderPipeline==previewPipeline) QualitySettings.renderPipeline=previousPipeline;
                Object.DestroyImmediate(previewPipeline);
                previewPipeline=null;previousPipeline=null;
            }
            if(root) Object.DestroyImmediate(root);
            foreach(var mesh in meshes) if(mesh) Object.DestroyImmediate(mesh);
            if(surface) Object.DestroyImmediate(surface);
            if(weights) Object.DestroyImmediate(weights);
            surfaceProperties=null;
            TileIds.Clear();
            furniture=null;
            meshes.Clear();ground.Clear();instances.Clear();props.Clear();buildingTiles.Clear();replacementColliders.Clear();replacements.Clear();Triangles=0;
        }
    }
}
