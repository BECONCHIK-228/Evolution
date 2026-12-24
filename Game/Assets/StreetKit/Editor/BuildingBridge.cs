using System;
using System.Collections.Generic;
using System.IO;
using System.Diagnostics;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Debug=UnityEngine.Debug;
namespace Panos.Editor
{
    internal static class BuildingBridge
    {
        [Serializable] internal class Data
        {
            public List<Vector3> vertices=new List<Vector3>();
            public List<Vector2> uv=new List<Vector2>();
            public List<Face> faces=new List<Face>();
            public List<int[]> colors=new List<int[]>();
            public List<int> materials=new List<int>();
        }
        [Serializable] internal class Face { public int[] unused; }
        // Blender writes nested arrays. JsonUtility cannot read them, so use a flat bridge format.
        [Serializable] internal class Flat
        {
            public List<Vector3> vertices=new List<Vector3>();
            public List<Vector2> uv=new List<Vector2>();
            public List<int> indices=new List<int>();
            public List<int> colors=new List<int>();
            public List<int> materials=new List<int>();
        }
        internal struct Tri
        {
            public int tile,index,type;
            public Vector3 a,b,c;
            public Color32 color;
            public Vector2 u,v,w;
            public Vector3 Center => (a+b+c)/3;
        }
        static float DistanceXZ(Vector3 p,Tri t)
        {
            Vector2 a=new Vector2(t.a.x,t.a.z),b=new Vector2(t.b.x,t.b.z),c=new Vector2(t.c.x,t.c.z),q=new Vector2(p.x,p.z);
            float Cross(Vector2 x,Vector2 y)=>x.x*y.y-x.y*y.x;
            float den=Cross(b-a,c-a);
            if(Mathf.Abs(den)>1e-6f)
            {
                float u=Cross(q-a,c-a)/den,v=Cross(b-a,q-a)/den;
                if(u>=0 && v>=0 && u+v<=1)return 0;
            }
            float Edge(Vector2 x,Vector2 y)=>Vector2.Distance(q,x+(y-x)*Mathf.Clamp01(Vector2.Dot(q-x,y-x)/Mathf.Max(1e-8f,(y-x).sqrMagnitude)));
            return Mathf.Min(Edge(a,b),Mathf.Min(Edge(b,c),Edge(c,a)));
        }
        static string Key(Vector3 p)=>Mathf.RoundToInt(p.x*100)+":"+Mathf.RoundToInt(p.y*100)+":"+Mathf.RoundToInt(p.z*100);
        static bool OverlapsXZ(Tri a,Tri b,float tolerance)
        {
            if(DistanceXZ(a.a,b)<=tolerance || DistanceXZ(a.b,b)<=tolerance || DistanceXZ(a.c,b)<=tolerance ||
               DistanceXZ(b.a,a)<=tolerance || DistanceXZ(b.b,a)<=tolerance || DistanceXZ(b.c,a)<=tolerance)return true;
            float Cross(Vector3 p,Vector3 q)=>p.x*q.z-p.z*q.x;
            bool Intersects(Vector3 p,Vector3 q,Vector3 r,Vector3 s)
            {
                var u=q-p;var v=s-r;float den=Cross(u,v);
                if(Mathf.Abs(den)<1e-6f)return false;
                float t=Cross(r-p,v)/den,w=Cross(r-p,u)/den;
                return t>=0 && t<=1 && w>=0 && w<=1;
            }
            return Intersects(a.a,a.b,b.a,b.b)||Intersects(a.a,a.b,b.b,b.c)||Intersects(a.a,a.b,b.c,b.a)||
                Intersects(a.b,a.c,b.a,b.b)||Intersects(a.b,a.c,b.b,b.c)||Intersects(a.b,a.c,b.c,b.a)||
                Intersects(a.c,a.a,b.a,b.b)||Intersects(a.c,a.a,b.b,b.c)||Intersects(a.c,a.a,b.c,b.a);
        }
        internal static Bounds SelectionBounds { get; private set; }
        internal static Mesh SelectionMesh { get; private set; }
        internal static BuildingReplacement Extract(Vector3 hit,string folder) => Extract(new[]{hit},folder);
        internal static BuildingReplacement Extract(IReadOnlyList<Vector3> hits,string folder)
        {
            if(hits==null || hits.Count==0) throw new ArgumentException("No roof points");
            Vector3 hit=hits[0];
            var tris=new List<Tri>();int tile=0;
            foreach(string file in new[]{"Rudnichny","RudnichnyEast"})
            using(var r=new BinaryReader(File.OpenRead("Assets/Resources/"+file+".bytes")))
            {
                r.ReadBytes(8);int count=r.ReadInt32();
                for(int n=0;n<count;n++,tile++)
                {
                    int x=r.ReadInt32(),z=r.ReadInt32();r.ReadInt32();int nv=r.ReadInt32(),ni=r.ReadInt32();
                    if(!hits.Any(p=>Mathf.Abs(x*300+150-p.x)<=550 && Mathf.Abs(z*300+150-p.z)<=550))
                    {r.BaseStream.Position+=(long)nv*24+ni*4L;continue;}
                    byte[] bytes=r.ReadBytes(nv*24);int[] idx=new int[ni];Buffer.BlockCopy(r.ReadBytes(ni*4),0,idx,0,ni*4);
                    Vector3 Pos(int i)=>new Vector3(BitConverter.ToSingle(bytes,i*24),BitConverter.ToSingle(bytes,i*24+4),BitConverter.ToSingle(bytes,i*24+8));
                    Vector2 UV(int i)=>new Vector2(BitConverter.ToSingle(bytes,i*24+16),BitConverter.ToSingle(bytes,i*24+20));
                    for(int i=0;i<ni;i+=3)
                    {
                        int a=idx[i],b=idx[i+1],c=idx[i+2],k=bytes[a*24+15];
                        if(k<6 || k>8)continue;
                        var t=new Tri{tile=tile,index=i/3,type=k,a=Pos(a),b=Pos(b),c=Pos(c),
                            color=new Color32(bytes[a*24+12],bytes[a*24+13],bytes[a*24+14],(byte)k),u=UV(a),v=UV(b),w=UV(c)};
                    if(hits.Any(p=>(t.Center-p).sqrMagnitude<400*400))tris.Add(t);
                    }
                }
            }
            var seeds=new List<int>();
            foreach(var point in hits)
            {
                int seed=-1;float best=float.PositiveInfinity;
                for(int i=0;i<tris.Count;i++)if(tris[i].type==6)
                {
                    var t=tris[i];float y=t.Center.y;
                    if(y<point.y-1)continue;
                    float area=Mathf.Abs((t.b.x-t.a.x)*(t.c.z-t.a.z)-(t.b.z-t.a.z)*(t.c.x-t.a.x))*.5f;
                    if(area<1)continue;
                    float d=DistanceXZ(point,t),score=d*100+Mathf.Abs(y-point.y)*.01f;
                    if(d<20 && score<best){best=score;seed=i;}
                }
                if(seed<0)throw new InvalidOperationException("Roof not found. Click the main roof.");
                seeds.Add(seed);
            }
            float roofY=seeds.Min(i=>tris[i].Center.y), highest=seeds.Max(i=>tris[i].Center.y);
            // Roof triangulation may contain T junctions and separate roof sections.
            // Find touching roof triangles in XZ, including vertices on another edge.
            const float tolerance=.22f, cell=12f;
            var grid=new Dictionary<Vector2Int,List<int>>();
            IEnumerable<Vector3> Points(Tri t){yield return t.a;yield return t.b;yield return t.c;}
            IEnumerable<Vector2Int> Cells(Tri t)
            {
                float minX=Mathf.Min(t.a.x,Mathf.Min(t.b.x,t.c.x));
                float maxX=Mathf.Max(t.a.x,Mathf.Max(t.b.x,t.c.x));
                float minZ=Mathf.Min(t.a.z,Mathf.Min(t.b.z,t.c.z));
                float maxZ=Mathf.Max(t.a.z,Mathf.Max(t.b.z,t.c.z));
                int x0=Mathf.FloorToInt((minX-tolerance)/cell);
                int x1=Mathf.FloorToInt((maxX+tolerance)/cell);
                int z0=Mathf.FloorToInt((minZ-tolerance)/cell);
                int z1=Mathf.FloorToInt((maxZ+tolerance)/cell);
                for(int x=x0;x<=x1;x++)for(int z=z0;z<=z1;z++)yield return new Vector2Int(x,z);
            }
            for(int i=0;i<tris.Count;i++)
            {
                var t=tris[i];
                if(t.type!=6 || t.Center.y<roofY-4 || t.Center.y>highest+4)continue;
                float area=Mathf.Abs((t.b.x-t.a.x)*(t.c.z-t.a.z)-(t.b.z-t.a.z)*(t.c.x-t.a.x))*.5f;
                if(area<1)continue;
                foreach(var cellId in Cells(t))
                {
                    if(!grid.TryGetValue(cellId,out var list))grid[cellId]=list=new List<int>();
                    list.Add(i);
                }
            }
            var roof=new HashSet<int>();var queue=new Queue<int>();
            foreach(int seed in seeds)if(roof.Add(seed))queue.Enqueue(seed);
            while(queue.Count>0)
            {
                var current=tris[queue.Dequeue()];
                foreach(var cellId in Cells(current))
                {
                    if(!grid.TryGetValue(cellId,out var list))continue;
                    foreach(int i in list)
                    {
                        if(roof.Contains(i))continue;
                        var candidate=tris[i];
                        if(Mathf.Abs(candidate.Center.y-current.Center.y)>3.5f)continue;
                        bool touches=Points(current).Any(p=>DistanceXZ(p,candidate)<=tolerance) ||
                            Points(candidate).Any(p=>DistanceXZ(p,current)<=tolerance);
                        if(touches && roof.Add(i))queue.Enqueue(i);
                    }
                }
            }
            var footprint=roof.Select(i=>tris[i]).ToList();
            float roofMax=footprint.Max(r=>r.Center.y);
            bool OverlapsFootprint(Tri triangle)
            {
                foreach(var cellId in Cells(triangle))
                {
                    if(!grid.TryGetValue(cellId,out var candidates))continue;
                    foreach(int index in candidates)
                        if(roof.Contains(index) && OverlapsXZ(triangle,tris[index],tolerance))return true;
                }
                return false;
            }
            var selected=tris.Where(t=>t.Center.y<=roofMax+3 && t.Center.y>=roofY-100 &&
                OverlapsFootprint(t)).ToList();
            if(selected.Count<4)throw new InvalidOperationException("Недостаточно геометрии здания.");
            var origin=new Vector3(footprint.Average(t=>t.Center.x),selected.Min(t=>Mathf.Min(t.a.y,Mathf.Min(t.b.y,t.c.y))),footprint.Average(t=>t.Center.z));
            var flat=Flatten(selected,origin);
            var bounds=new Bounds(selected[0].a,Vector3.zero);
            foreach(var t in selected){bounds.Encapsulate(t.a);bounds.Encapsulate(t.b);bounds.Encapsulate(t.c);}
            SelectionBounds=bounds;
            if(folder==null)
            {
                var vertices=flat.vertices.Select(v=>v+origin-bounds.center).ToArray();
                SelectionMesh=new Mesh{name="Building selection",hideFlags=HideFlags.HideAndDontSave,
                    indexFormat=UnityEngine.Rendering.IndexFormat.UInt32};
                SelectionMesh.vertices=vertices;SelectionMesh.SetTriangles(flat.indices,0);
                SelectionMesh.RecalculateBounds();
            }
            if(folder!=null)
            {
                Directory.CreateDirectory(folder);File.WriteAllText(Path.Combine(folder,"source.json"),JsonUtility.ToJson(flat));
            }
            var edit=ScriptableObject.CreateInstance<BuildingReplacement>();edit.origin=origin;
            foreach(var g in selected.GroupBy(t=>t.tile))edit.cuts.Add(new BuildingReplacement.TileCut{tile=g.Key,triangles=g.Select(t=>t.index).Distinct().ToArray()});
            return edit;
        }

        static Flat Flatten(IEnumerable<Tri> triangles,Vector3 origin)
        {
            var flat=new Flat();
            var colors=new List<Color32>();
            foreach(var triangle in triangles)
            {
                int material=colors.IndexOf(triangle.color);
                if(material<0){material=colors.Count;colors.Add(triangle.color);}
                foreach(var point in new[]{triangle.a,triangle.b,triangle.c})
                {
                    flat.indices.Add(flat.vertices.Count);
                    flat.vertices.Add(point-origin);
                }
                flat.uv.Add(triangle.u);flat.uv.Add(triangle.v);flat.uv.Add(triangle.w);
                flat.materials.Add(material);
            }
            foreach(var color in colors)flat.colors.AddRange(new[]{(int)color.r,(int)color.g,(int)color.b,(int)color.a});
            return flat;
        }

        internal static BuildingReplacement ExtractFurniture(MapFurnitureSelection.Item item,string folder)
        {
            var groups=item.source.GroupBy(face=>face.tile)
                .ToDictionary(group=>group.Key,group=>group.Select(face=>face.index).Distinct().ToArray());
            var triangles=new List<Tri>();
            int tile=0;
            foreach(string resource in new[]{"Rudnichny","RudnichnyEast"})
            using(var reader=new BinaryReader(File.OpenRead("Assets/Resources/"+resource+".bytes")))
            {
                reader.ReadBytes(8);
                int count=reader.ReadInt32();
                for(int n=0;n<count;n++,tile++)
                {
                    reader.ReadBytes(12);
                    int vertexCount=reader.ReadInt32(),indexCount=reader.ReadInt32();
                    if(!groups.TryGetValue(tile,out var wanted))
                    {
                        reader.BaseStream.Position+=(long)vertexCount*24+indexCount*4L;
                        continue;
                    }
                    var vertices=reader.ReadBytes(vertexCount*24);
                    var indices=reader.ReadBytes(indexCount*4);
                    Vector3 Position(int i)=>new Vector3(BitConverter.ToSingle(vertices,i*24),
                        BitConverter.ToSingle(vertices,i*24+4),BitConverter.ToSingle(vertices,i*24+8));
                    Vector2 UV(int i)=>new Vector2(BitConverter.ToSingle(vertices,i*24+16),BitConverter.ToSingle(vertices,i*24+20));
                    foreach(int face in wanted)
                    {
                        int a=BitConverter.ToInt32(indices,face*12),b=BitConverter.ToInt32(indices,face*12+4),
                            c=BitConverter.ToInt32(indices,face*12+8),color=a*24+12;
                        triangles.Add(new Tri { a=Position(a),b=Position(b),c=Position(c),u=UV(a),v=UV(b),w=UV(c),
                            color=new Color32(vertices[color],vertices[color+1],vertices[color+2],vertices[color+3]) });
                    }
                }
            }
            if(triangles.Count==0)throw new InvalidDataException("У объекта нет граней в карте.");
            var origin=new Vector3(item.bounds.center.x,item.bounds.min.y,item.bounds.center.z);
            WriteSource(folder,Flatten(triangles,origin));
            var edit=ScriptableObject.CreateInstance<BuildingReplacement>();
            edit.origin=origin;
            edit.displayName=item.Name;
            foreach(var group in groups)edit.cuts.Add(new BuildingReplacement.TileCut{tile=group.Key,triangles=group.Value});
            return edit;
        }

        internal static void ExportMapModel(GameObject prefab,string folder)
        {
            var mesh=prefab.GetComponent<MeshFilter>().sharedMesh;
            var vertices=mesh.vertices;
            var colors=mesh.colors32;
            var uv=mesh.uv;
            var indices=mesh.triangles;
            var triangles=new List<Tri>();
            for(int i=0;i<indices.Length;i+=3)
            {
                int a=indices[i],b=indices[i+1],c=indices[i+2];
                triangles.Add(new Tri { a=vertices[a],b=vertices[b],c=vertices[c],
                    u=uv[a],v=uv[b],w=uv[c],color=colors[a] });
            }
            WriteSource(folder,Flatten(triangles,Vector3.zero));
        }

        static void WriteSource(string folder,Flat flat)
        {
            Directory.CreateDirectory(folder);
            File.WriteAllText(Path.Combine(folder,"source.json"),JsonUtility.ToJson(flat));
        }
        internal static string BlenderPath()
        {
            string path=EditorPrefs.GetString("Panos.Blender","");
            if(File.Exists(path))return path;
            path="/Applications/Blender.app/Contents/MacOS/Blender";
            if(File.Exists(path))return path;
            path=EditorUtility.OpenFilePanel("Выбери исполняемый файл Blender","","");
            if(!string.IsNullOrEmpty(path))EditorPrefs.SetString("Panos.Blender",path);
            return path;
        }
        internal static void Blender(string folder,bool export)
        {
            string exe=BlenderPath();if(string.IsNullOrEmpty(exe))throw new OperationCanceledException();
            if(!export && File.Exists(Path.Combine(folder,"Building.blend")))
            {
                Process.Start(new ProcessStartInfo(exe,"\""+Path.Combine(folder,"Building.blend")+"\""){UseShellExecute=false});
                return;
            }
            string script=Path.GetFullPath("../Tools/Blender/building_bridge.py");
            string Quote(string s)=>"\""+s.Replace("\\","/").Replace("\"","\\\"")+"\"";
            string args=(export?"-b "+Quote(Path.Combine(folder,"Building.blend"))+" ":"-b ")+"--python-exit-code 1 --python "+Quote(script)+" -- "+(export?"export ":"import ")+Quote(folder);
            var info=new ProcessStartInfo(exe,args){UseShellExecute=false,CreateNoWindow=true,RedirectStandardError=true,RedirectStandardOutput=true};
            using(var process=Process.Start(info))
            {
                var stdout=process.StandardOutput.ReadToEndAsync();var stderr=process.StandardError.ReadToEndAsync();process.WaitForExit();
                if(process.ExitCode!=0)throw new Exception(stderr.Result+stdout.Result);
            }
            if(!export)Process.Start(new ProcessStartInfo(exe,Quote(Path.Combine(folder,"Building.blend"))){UseShellExecute=false});
        }
        internal static void ExportProp(GameObject prefab,string folder)
        {
            var flat=new Flat();var colors=new List<Color32>();
            foreach(var filter in prefab.GetComponentsInChildren<MeshFilter>(true))
            {
                var mesh=filter.sharedMesh;
                if(!mesh || !mesh.isReadable)throw new InvalidOperationException("Сетка объекта недоступна для чтения.");
                var vertices=mesh.vertices;var uv=mesh.uv;
                var renderer=filter.GetComponent<MeshRenderer>();
                var mats=renderer?renderer.sharedMaterials:Array.Empty<Material>();
                var matrix=prefab.transform.worldToLocalMatrix*filter.transform.localToWorldMatrix;
                for(int s=0;s<mesh.subMeshCount;s++)
                {
                    var mat=s<mats.Length?mats[s]:null;
                    Color32 c=mat && mat.HasProperty("_BaseColor")?(Color32)mat.GetColor("_BaseColor"):
                        mat && mat.HasProperty("_Color")?(Color32)mat.GetColor("_Color"):(Color32)Color.gray;
                    c.a=6;
                    int ci=colors.IndexOf(c);if(ci<0){ci=colors.Count;colors.Add(c);}
                    var indices=mesh.GetTriangles(s);
                    for(int i=0;i<indices.Length;i++)
                    {
                        int v=indices[i];flat.indices.Add(flat.vertices.Count);
                        flat.vertices.Add(matrix.MultiplyPoint3x4(vertices[v]));
                        flat.uv.Add(v<uv.Length?uv[v]:Vector2.zero);
                        if(i%3==0)flat.materials.Add(ci);
                    }
                }
            }
            if(flat.vertices.Count<3)throw new InvalidOperationException("У объекта нет сеток.");
            foreach(var c in colors)flat.colors.AddRange(new[]{(int)c.r,(int)c.g,(int)c.b,(int)c.a});
            Directory.CreateDirectory(folder);File.WriteAllText(Path.Combine(folder,"source.json"),JsonUtility.ToJson(flat));
        }
        internal static GameObject Import(string folder,string assetPath,bool prop=false,GameObject existing=null)
        {
            Blender(folder,true);
            return SaveModel(folder,"result.json",assetPath,prop,existing);
        }
        internal static GameObject SaveModel(string folder,string sourceFile,string assetPath,bool prop=false,GameObject existing=null)
        {
            var flat=JsonUtility.FromJson<Flat>(File.ReadAllText(Path.Combine(folder,sourceFile)));
            if(flat.vertices.Count<3 || flat.indices.Count<3 || flat.indices.Count%3!=0 ||
               flat.materials.Count!=flat.indices.Count/3 || flat.colors.Count%4!=0)
                throw new InvalidDataException("В модели нет подходящих граней.");
            var mesh=new Mesh{name="Building",indexFormat=UnityEngine.Rendering.IndexFormat.UInt32};
            mesh.SetVertices(flat.vertices);mesh.SetUVs(0,flat.uv);mesh.SetTriangles(flat.indices,0);
            var colors=new Color32[flat.vertices.Count];
            for(int i=0;i<flat.materials.Count;i++)
            {
                int m=flat.materials[i]*4;
                var c=new Color32((byte)flat.colors[m],(byte)flat.colors[m+1],(byte)flat.colors[m+2],(byte)flat.colors[m+3]);
                for(int j=0;j<3;j++)colors[flat.indices[i*3+j]]=c;
            }
            mesh.colors32=colors;mesh.RecalculateNormals();mesh.RecalculateBounds();
            if(existing && !prop && existing.TryGetComponent<MeshFilter>(out var filter) && filter.sharedMesh)
            {
                var target=filter.sharedMesh;
                mesh.name=Path.GetFileNameWithoutExtension(AssetDatabase.GetAssetPath(target));
                EditorUtility.CopySerialized(mesh,target);
                EditorUtility.SetDirty(target);
                UnityEngine.Object.DestroyImmediate(mesh);
                AssetDatabase.SaveAssetIfDirty(target);
                return existing;
            }
            if(AssetDatabase.LoadAssetAtPath<UnityEngine.Object>(assetPath+".asset")) throw new IOException("Модель уже существует.");
            AssetDatabase.CreateAsset(mesh,assetPath+".asset");
            var go=new GameObject(Path.GetFileName(assetPath));go.AddComponent<MeshFilter>().sharedMesh=mesh;
            var renderer=go.AddComponent<MeshRenderer>();
            if(prop)
            {
                int count=flat.colors.Count/4;
                var mats=new Material[count];
                mesh.subMeshCount=count;
                for(int i=0;i<count;i++)
                {
                    var triangles=new List<int>();
                    for(int j=0;j<flat.materials.Count;j++)if(flat.materials[j]==i)
                        for(int k=0;k<3;k++)triangles.Add(flat.indices[j*3+k]);
                    mesh.SetTriangles(triangles,i);
                    var mat=new Material(Shader.Find("Universal Render Pipeline/Lit"));
                    mat.SetColor("_BaseColor",new Color32((byte)flat.colors[i*4],(byte)flat.colors[i*4+1],(byte)flat.colors[i*4+2],255));
                    AssetDatabase.CreateAsset(mat,assetPath+"_"+i+".mat");mats[i]=mat;
                }
                renderer.sharedMaterials=mats;
            }
            else
            {
                var mat=new Material(Resources.Load<Shader>("Summer"));
                AssetDatabase.CreateAsset(mat,assetPath+".mat");renderer.sharedMaterial=mat;
            }
            go.AddComponent<MeshCollider>().sharedMesh=mesh;
            var prefab=PrefabUtility.SaveAsPrefabAsset(go,assetPath+".prefab");UnityEngine.Object.DestroyImmediate(go);return prefab;
        }
    }
}
