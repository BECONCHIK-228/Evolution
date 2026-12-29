using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using U = UnityEngine.Object;

namespace Panos.CityEditor
{
    // Isolated editor-only acceptance harness. No changes to the runtime map.
    public static class FifthLodQA
    {
        static string Dir => Environment.GetEnvironmentVariable("FIFTH_LOD_QA_OUT") ?? Path.Combine(Path.GetTempPath(), "Evolution-FifthLODQA");
        static Vector3 Point(float u,float v,float h) =>
            new Vector3(683+.66f*u-.373f*v,h,1481-.317f*u-.636f*v);

        [Serializable] public sealed class Item
        {
            public string id, nearHash;
            public long nearTriangles,farTriangles,nearVertices,farVertices;
            public int materialCount, colliderCount;
        }
        [Serializable] sealed class Report
        {
            public List<Item> models=new();
            public int entranceColliderCount, colliderRayHits;
            public long nearTriangles,farTriangles,nearVertices,farVertices;
            public float lod0,lod1;
        }
        static string HashMesh(Mesh m)
        {
            using var ms=new MemoryStream();
            using var bw=new BinaryWriter(ms);
            foreach(var q in m.vertices){bw.Write(q.x);bw.Write(q.y);bw.Write(q.z);}
            foreach(int q in m.triangles)bw.Write(q);
            foreach(var q in m.uv){bw.Write(q.x);bw.Write(q.y);}
            using var sha=SHA256.Create(); return BitConverter.ToString(sha.ComputeHash(ms.ToArray())).Replace("-", "");
        }
        public static void Run()
        {
            Directory.CreateDirectory(Dir);
            // Capture natural near/far render selection for the original 22 cameras.
            FifthQA.Run();
            EditorSceneManager.OpenScene(CityProject.ScenePath);
            var city=U.FindFirstObjectByType<CityWorld>();
            city.ShowArea(Point(212,733,1),1); Physics.SyncTransforms();
            var groups=Resources.FindObjectsOfTypeAll<LODGroup>()
                .Where(x=>x.gameObject.activeInHierarchy && x.gameObject.name.StartsWith("5 мкр. ")).OrderBy(x=>x.gameObject.name).ToArray();
            if(groups.Length!=42)throw new InvalidDataException("Profile count "+groups.Length);
            var m=new Report();
            foreach(var g in groups)
            {
                var lods=g.GetLODs();
                if(lods.Length!=2||lods[0].renderers.Length!=1||lods[1].renderers.Length!=1)
                    throw new InvalidDataException(g.name+" LOD topology");
                var near=lods[0].renderers[0];var far=lods[1].renderers[0];
                var n=near.GetComponent<MeshFilter>().sharedMesh;var f=far.GetComponent<MeshFilter>().sharedMesh;
                if(!n||!f||near.sharedMaterial!=far.sharedMaterial)
                    throw new InvalidDataException(g.name+" material or mesh");
                if(f.GetIndexCount(0)>n.GetIndexCount(0))throw new InvalidDataException(g.name+" far larger");
                if(f.bounds.size.y<n.bounds.size.y-.015f || f.bounds.size.x<n.bounds.size.x-.05f ||
                    f.bounds.size.z<n.bounds.size.z-.05f)
                    throw new InvalidDataException(g.name+" far bounds clipped "+n.bounds+" to "+f.bounds);
                var row=new Item {id=g.name,nearHash=HashMesh(n),nearTriangles=n.GetIndexCount(0)/3,farTriangles=f.GetIndexCount(0)/3,
                    nearVertices=n.vertexCount,farVertices=f.vertexCount,materialCount=near.sharedMaterials.Length,
                    colliderCount=g.GetComponentsInChildren<Collider>().Length};
                if(row.colliderCount!=0)throw new InvalidDataException(g.name+" facade renderer unexpectedly owns collision");
                m.models.Add(row);m.nearTriangles+=row.nearTriangles;m.farTriangles+=row.farTriangles;
                m.nearVertices+=row.nearVertices;m.farVertices+=row.farVertices;
                m.lod0=lods[0].screenRelativeTransitionHeight;m.lod1=lods[1].screenRelativeTransitionHeight;
            }
            foreach(var box in Resources.FindObjectsOfTypeAll<BoxCollider>())
            {
                if(!box.gameObject.activeInHierarchy||!box.name.StartsWith("Вход "))continue;
                m.entranceColliderCount++;
                if(box.Raycast(new Ray(box.bounds.center+Vector3.up*5,Vector3.down),out var hit,6)
                    && Mathf.Abs(hit.point.y-box.bounds.max.y)<.002f)m.colliderRayHits++;
            }
            if(m.entranceColliderCount<40||m.colliderRayHits!=m.entranceColliderCount)
                throw new InvalidDataException("Entrance collision mismatch");
            File.WriteAllText(Path.Combine(Dir,"lod-report.json"),JsonUtility.ToJson(m,true));
            var obj=new GameObject("Fifth LOD comparison camera");var camera=obj.AddComponent<Camera>();
            camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=new Color(.65f,.77f,.9f);
            camera.allowHDR=camera.allowMSAA=false;camera.nearClipPlane=.08f;camera.farClipPlane=2800;camera.useOcclusionCulling=false;
            camera.fieldOfView=58;camera.aspect=1.6f;
            void Shot(string name,Vector3 eye,Vector3 aim)
            {
                camera.transform.position=eye;camera.transform.LookAt(aim,Vector3.up);
                var prev=RenderTexture.active;var rt=RenderTexture.GetTemporary(1536,960,24,RenderTextureFormat.ARGB32);
                var tex=new Texture2D(1536,960,TextureFormat.RGB24,false);
                try
                {
                    var request=new UniversalRenderPipeline.SingleCameraRequest{destination=rt};
                    foreach(int l in new[]{0,1})
                    {
                        foreach(var group in groups)group.ForceLOD(l);
                        for (int i=0;i<2;i++)RenderPipeline.SubmitRenderRequest(camera,request);
                        RenderTexture.active=rt;tex.ReadPixels(new Rect(0,0,1536,960),0,0);tex.Apply();
                        File.WriteAllBytes(Path.Combine(Dir,name+"-"+l+".png"),tex.EncodeToPNG());
                    }
                }
                finally{RenderTexture.active=prev;RenderTexture.ReleaseTemporary(rt);U.DestroyImmediate(tex);}
            }
            try
            {
                Shot("street-context",Point(-140,737,24),Point(190,737,14));
                Shot("courtyard-context",Point(530,998,61),Point(205,943,16));
                Shot("college-oblique",Point(30,590,46),Point(300,455,10));
                Shot("sh46a-tower",Point(-85,610,47),Point(170,705,10));
                Debug.Log($"FIFTH_LOD_PROOF near={m.nearTriangles} far={m.farTriangles} nearVertices={m.nearVertices} farVertices={m.farVertices} entrances={m.colliderRayHits}/{m.entranceColliderCount}");
            }
            finally
            {
                foreach(var group in groups)group.ForceLOD(-1);
                U.DestroyImmediate(obj);city.Clear();
            }
            FifthQA.VerifyAll();
        }
    }
}
