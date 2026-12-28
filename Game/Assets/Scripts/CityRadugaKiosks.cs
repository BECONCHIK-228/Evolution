using System;
using System.Linq;
using System.Collections.Generic;
using UnityEngine.Rendering;
using UnityEngine;
namespace Panos.City
{
    [Serializable] public sealed class CityRadugaKioskManifest { public Placement[] items; [Serializable] public sealed class Placement { public string name,title; public Vector3 world; public Vector2 min,max; public bool pad; public string[] markers; public int renderMeshes; } }
    public sealed partial class CityChunk
    {
        public const string RadugaKioskPreference="Panos.Raduga85Kiosks.Enabled";
        public const string RadugaKioskRoot="Радуга · киоски и остановка МЖК";
        private bool radugaKiosksActive;
        public bool RadugaKiosksActive=>radugaKiosksActive;
        private static readonly string[] RadugaKioskNames={"Raduga85Podorozhnik","Raduga85Stoloto","Raduga85SnezhnyGorodok","Raduga83SibirskieBlinyT2","Raduga83ShoeRepair","Raduga83TabakVape","Raduga85MzhkStop","Raduga85NorthKioskLanding","Raduga85MzhkLanding","Raduga85MzhkBoardingStrip","Raduga85MzhkYellowZigzag"};
        public static CityRadugaKioskManifest LoadRadugaKioskPlacements(){var asset=Resources.Load<TextAsset>("Kemerovo/RadugaKiosks/placements");if(!asset)return null;return JsonUtility.FromJson<CityRadugaKioskManifest>(asset.text);}
        private bool KioskConflict(CityOverrides source,CityRadugaKioskManifest.Placement[] items)
        {
            if(!source)return false;
            bool Touch(Vector2 lo,Vector2 hi)=>items.Any(e=>lo.x<=e.max.x&&hi.x>=e.min.x&&lo.y<=e.max.y&&hi.y>=e.min.y);
            foreach(var p in source.props){if(CityData.CellAt(p.position)!=Cell)continue;var q=new Vector2(p.position.x,p.position.z);if(Touch(q-new Vector2(.1f,.1f),q+new Vector2(.1f,.1f)))return true;}
            var origin=CityData.Origin(Cell);foreach(var s in source.surfaces){if(s.cell!=Cell)continue;var q=s.center+new Vector2(origin.x,origin.z);var half=s.size*.5f;if(Touch(q-half,q+half))return true;}
            return false;
        }
        private void BuildRadugaKiosks(CityOverrides edits,PhysicsMaterial surfacePhysics,bool collision)
        {
#if UNITY_EDITOR
            if(!UnityEditor.EditorPrefs.GetBool(RadugaKioskPreference,true))return;
#endif
            if(Cell!=new Vector2Int(0,1)||!Shakhterov8183YardActive||!ShakhterovExpansionYardActive||!edits)return;
            var m=LoadRadugaKioskPlacements();if(m?.items==null||m.items.Length!=RadugaKioskNames.Length||m.items.Select(e=>e.name).Distinct().Count()!=RadugaKioskNames.Length||!RadugaKioskNames.All(n=>m.items.Any(e=>e.name==n)))return;
            if(m.items.Any(e=>CityData.CellAt(e.world)!=Cell||e.world.y<0||e.world.y>.3f||e.max.x<e.min.x||e.max.y<e.min.y||e.markers==null||(e.name=="Raduga85MzhkYellowZigzag"?e.markers.Length!=0:e.markers.Length==0)))return;
            if(KioskConflict(edits,m.items)||(overrides!=edits&&KioskConflict(overrides,m.items)))return;
            // Any independently authored new road in these exact footprints wins.
            var origin=CityData.Origin(Cell);
            foreach(var r in Roads.Where(r=>r.Id.StartsWith("manual-",StringComparison.Ordinal)))for(int j=1;j<r.Points.Length;j++)
            {
                var a=r.Points[j-1]+origin;var b=r.Points[j]+origin;float h=r.Width*.5f;
                if(m.items.Any(e=>Mathf.Min(a.x,b.x)-h<=e.max.x&&Mathf.Max(a.x,b.x)+h>=e.min.x&&Mathf.Min(a.z,b.z)-h<=e.max.y&&Mathf.Max(a.z,b.z)+h>=e.min.y))return;
            }
            var prefabs=m.items.Select(e=>Resources.Load<GameObject>("Kemerovo/RadugaKiosks/Prefabs/"+e.name)).ToArray();if(prefabs.Any(p=>!p))return;
            // This exact independent landing replaces only the verified preexisting western verge.
            // Construct its retained mesh before instantiating anything; if the user's source
            // profile no longer matches, the entire kiosk stage falls back non-destructively.
            if(!TryMakeMzhkGrassRemainder(out var oldGrass,out var remainder))return;
            var originalGrass=oldGrass.sharedMesh;var grassCollider=oldGrass.GetComponent<MeshCollider>();
            var root=new GameObject(RadugaKioskRoot){hideFlags=HideFlags.DontSave};root.transform.SetParent(transform,false);
            try
            {
                for(int i=0;i<m.items.Length;i++)
                {
                    var e=m.items[i];var obj=Instantiate(prefabs[i],root.transform,false);obj.name=e.name;obj.hideFlags=HideFlags.DontSave|HideFlags.NotEditable;
                    obj.transform.SetLocalPositionAndRotation(e.world-origin,Quaternion.identity);obj.transform.localScale=new Vector3(-1,1,1);
                    foreach(var c in obj.GetComponentsInChildren<MeshCollider>(true)){c.enabled=collision;c.sharedMaterial=surfacePhysics;}
                }
                if(!ValidateMzhkMarking(root.transform.Find("Raduga85MzhkYellowZigzag"),out int markingSamples)||markingSamples!=316)
                {
                    // The live road has been edited independently. Do not retain a floating
                    // road marking or replace the original verge when its exact source changes.
                    if(Application.isPlaying){Destroy(root);Destroy(remainder);}else{DestroyImmediate(root);DestroyImmediate(remainder);}return;
                }
                oldGrass.sharedMesh=remainder;
                if(grassCollider){grassCollider.sharedMesh=null;grassCollider.sharedMesh=remainder;}
                ownedMeshes.Add(remainder);radugaKiosksActive=true;
            }
            catch(Exception e){oldGrass.sharedMesh=originalGrass;if(grassCollider)grassCollider.sharedMesh=originalGrass;ownedMeshes.Remove(remainder);if(Application.isPlaying){Destroy(remainder);Destroy(root);}else{DestroyImmediate(remainder);DestroyImmediate(root);}Debug.LogError("Радуга: киоски не загружены, исходная карта сохранена. "+e.Message);}
        }
        // A marking is visual-only. Check its actual imported triangles against the
        // current old roadway and gutter mesh; never add a physical duplicate surface.
        public int VerifyRadugaMzhkMarking()
        {
            var marker=transform.Find(RadugaKioskRoot+"/Raduga85MzhkYellowZigzag");return ValidateMzhkMarking(marker,out int count)?count:0;
        }
        private bool ValidateMzhkMarking(Transform marker,out int count)
        {
            count=0;if(!marker||marker.GetComponentsInChildren<Collider>(true).Length!=0)return false;
            var root=transform.Find("Шахтёров · Радуга — 230 м · детальный участок/02 · В сторону центра");if(!root)return false;
            var source=new List<(Vector3 a,Vector3 b,Vector3 c)>();
            foreach(var name in new[]{"Асфальт · две полосы","Водоотводная кромка"})
            {
                var child=root.Find(name);if(!child||!child.TryGetComponent<MeshFilter>(out var mf)||!mf.sharedMesh)return false;
                var vs=mf.sharedMesh.vertices.Select(mf.transform.TransformPoint).ToArray();var ids=mf.sharedMesh.triangles;
                for(int i=0;i<ids.Length;i+=3)source.Add((vs[ids[i]],vs[ids[i+1]],vs[ids[i+2]]));
            }
            float Height(Vector3 p)
            {
                float y=float.NegativeInfinity;
                foreach(var t in source)
                {
                    float ax=t.b.x-t.a.x,az=t.b.z-t.a.z,bx=t.c.x-t.a.x,bz=t.c.z-t.a.z,px=p.x-t.a.x,pz=p.z-t.a.z;float d=ax*bz-az*bx;
                    if(Mathf.Abs(d)<1e-8f)continue;float u=(px*bz-pz*bx)/d,v=(ax*pz-az*px)/d;
                    if(u<-.0002f||v<-.0002f||u+v>1.0002f)continue;y=Mathf.Max(y,t.a.y+u*(t.b.y-t.a.y)+v*(t.c.y-t.a.y));
                }
                return y;
            }
            foreach(var mf in marker.GetComponentsInChildren<MeshFilter>(true))
            {
                if(!mf.sharedMesh)return false;var vs=mf.sharedMesh.vertices.Select(mf.transform.TransformPoint).ToArray();var ids=mf.sharedMesh.triangles;
                for(int i=0;i<ids.Length;i+=3){var center=(vs[ids[i]]+vs[ids[i+1]]+vs[ids[i+2]])/3f;float y=Height(center);if(float.IsNegativeInfinity(y)||Mathf.Abs(center.y-y-.008f)>.003f)return false;count++;}
            }
            return count==316;
        }
        // Clip the actual older west-side grass triangles, not a projected road guess.
        // t=-134..-119 is a measured 15m stretch. Existing curb, road and walkway
        // meshes remain byte-for-byte unchanged, and the original grass outside the
        // cut retains its positions, UVs and vertex normals.
        private bool TryMakeMzhkGrassRemainder(out MeshFilter target,out Mesh replacement)
        {
            replacement=null;target=null;
            var root=transform.Find("Шахтёров · Радуга — 230 м · детальный участок/02 · В сторону центра/Газон");
            if(!root||!root.TryGetComponent<MeshFilter>(out target)||!target.sharedMesh)return false;
            var old=target.sharedMesh;if(old.name!="Газон"||old.subMeshCount!=1)return false;
            var v=old.vertices;var uv=old.uv;var n=old.normals;var tris=old.triangles;
            if(v.Length!=uv.Length||v.Length!=n.Length)return false;
            var matrix=transform.worldToLocalMatrix*target.transform.localToWorldMatrix;
            var all=new QuarterPhotoVertex[v.Length];
            for(int i=0;i<v.Length;i++){var a=matrix.MultiplyPoint3x4(v[i]);all[i]=new QuarterPhotoVertex{v=v[i],uv=uv[i],n=n[i],index=i,stage=new Vector2(StageX(a),StageT(a))};}
            var positions=new List<Vector3>(v);var normal=new List<Vector3>(n);var tex=new List<Vector2>(uv);var indices=new List<int>();
            int Vertex(QuarterPhotoVertex a){if(a.index>=0)return a.index;int i=positions.Count;positions.Add(a.v);normal.Add(a.n);tex.Add(a.uv);return i;}
            void Emit(List<QuarterPhotoVertex> p){for(int i=1;i+1<p.Count;i++){if(Vector3.Cross(p[i].v-p[0].v,p[i+1].v-p[0].v).sqrMagnitude<1e-14f)continue;indices.Add(Vertex(p[0]));indices.Add(Vertex(p[i]));indices.Add(Vertex(p[i+1]));}}
            float area=0,minX=float.PositiveInfinity,maxX=float.NegativeInfinity;int intersected=0;
            for(int i=0;i<tris.Length;i+=3)
            {
                var t=new List<QuarterPhotoVertex>{all[tris[i]],all[tris[i+1]],all[tris[i+2]]};
                float lo=t.Min(a=>a.stage.y),hi=t.Max(a=>a.stage.y);
                if(hi<=-134f||lo>=-119f){Emit(t);continue;}
                var cut=QuarterPhotoClip(QuarterPhotoClip(t,1,-134f,true),1,-119f,false);
                if(cut.Count<3){Emit(t);continue;}
                intersected++;
                foreach(var a in cut){minX=Mathf.Min(minX,a.stage.x);maxX=Mathf.Max(maxX,a.stage.x);if(Mathf.Abs(matrix.MultiplyPoint3x4(a.v).y-.19f)>.002f)return false;}
                // Subtract before area evaluation to avoid cancellation at absolute stage coords.
                for(int j=1;j+1<cut.Count;j++){var a=cut[j].stage-cut[0].stage;var b=cut[j+1].stage-cut[0].stage;area+=Mathf.Abs(a.x*b.y-a.y*b.x)*.5f;}
                Emit(QuarterPhotoClip(t,1,-134f,false));Emit(QuarterPhotoClip(t,1,-119f,true));
            }
            if(intersected!=16||Mathf.Abs(area-33.001526f)>.025f||Mathf.Abs(minX+15.954187f)>.004f||Mathf.Abs(maxX+13.594202f)>.004f||indices.Count<3)return false;
            replacement=new Mesh{name=old.name,indexFormat=positions.Count>65535?IndexFormat.UInt32:IndexFormat.UInt16};
            replacement.SetVertices(positions);replacement.SetNormals(normal);replacement.SetUVs(0,tex);replacement.SetTriangles(indices,0);replacement.RecalculateBounds();return true;
        }
    }
}
