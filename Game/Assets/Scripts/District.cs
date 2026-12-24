using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos
{
    public sealed class District : MonoBehaviour
    {
        private readonly List<Mesh> meshes = new List<Mesh>();
        private Material surface;
        public DistrictData Load()
        {
            surface = new Material(Resources.Load<Shader>("Summer"));
            var cuts=BuildingReplacement.Cuts();
            int tile=0;
            foreach (var name in new[] {"Rudnichny","RudnichnyEast"})
            {
                var data = Resources.Load<TextAsset>(name);
                CityReader.Read(data.bytes,(x,z,solid,v,t)=>
                {
                    cuts.TryGetValue(tile++,out var cut);
                    var filtered=BuildingReplacement.Filter(t,cut);
                    if(filtered.Length>0) AddTile(x,z,solid,v,filtered);
                });
                Resources.UnloadAsset(data);
            }
            BuildingReplacement.SpawnAll(transform);
            var district=JsonUtility.FromJson<DistrictData>(Resources.Load<TextAsset>("District").text);
            gameObject.AddComponent<Grove>().Initialize(surface,district);
            Physics.SyncTransforms();
            return district;
        }

        private void AddTile(int x, int z, bool solid, byte[] vertices, int[] indices)
        {
            var obj = new GameObject($"Sector {x} {z} {(solid ? "solid" : "detail")}");
            obj.transform.SetParent(transform, false);
            var mesh = MakeMesh(obj.name, vertices, indices);
            meshes.Add(mesh);
            obj.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = obj.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = surface;
            renderer.shadowCastingMode = ShadowCastingMode.On;
            if (solid) obj.AddComponent<MeshCollider>().sharedMesh = mesh;
            mesh.UploadMeshData(true);
        }

        public static Mesh MakeMesh(string name, byte[] vertices, int[] indices)
        {
            var mesh = new Mesh { name = name, indexFormat = IndexFormat.UInt32 };
            mesh.SetVertexBufferParams(vertices.Length / CityReader.Stride,
                new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
                new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4),
                new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 2));
            mesh.SetVertexBufferData(vertices, 0, 0, vertices.Length);
            mesh.SetIndices(indices, MeshTopology.Triangles, 0, true);
            mesh.RecalculateBounds();
            return mesh;
        }

        private void OnDestroy()
        {
            foreach (var mesh in meshes) Destroy(mesh);
            Destroy(surface);
        }
    }
}
