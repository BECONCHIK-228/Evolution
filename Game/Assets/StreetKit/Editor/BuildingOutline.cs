using System.Collections.Generic;
using Unity.Collections;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.Editor
{
    internal sealed class BuildingOutline
    {
        sealed class Edge
        {
            public Vector3 start, end;
            public readonly List<Vector3> normals = new();
        }

        Mesh mesh;
        readonly Dictionary<(int, int), Edge> edges = new();
        readonly Vector3[] segment = new Vector3[2];

        internal void Invalidate()
        {
            mesh=null;
            edges.Clear();
        }

        void SetMesh(Mesh selected)
        {
            mesh = selected;
            edges.Clear();
            using var snapshot = MeshUtility.AcquireReadOnlyMeshData(mesh);
            var data = snapshot[0];
            using var vertices = new NativeArray<Vector3>(data.vertexCount, Allocator.Temp);
            data.GetVertices(vertices);
            var welded = new Dictionary<Vector3Int, int>();
            var ids = new int[vertices.Length];
            for (int i = 0; i < vertices.Length; i++)
            {
                var key = Vector3Int.RoundToInt(vertices[i] * 1000f);
                if (!welded.TryGetValue(key, out int id))
                {
                    id = welded.Count;
                    welded.Add(key, id);
                }
                ids[i] = id;
            }

            void AddEdge(int a, int b, Vector3 normal)
            {
                if (ids[a] == ids[b]) return;
                var key = ids[a] < ids[b] ? (ids[a], ids[b]) : (ids[b], ids[a]);
                if (!edges.TryGetValue(key, out var edge))
                {
                    edge = new Edge { start = vertices[a], end = vertices[b] };
                    edges.Add(key, edge);
                }
                edge.normals.Add(normal);
            }

            for (int s = 0; s < data.subMeshCount; s++)
            {
                var subMesh = data.GetSubMesh(s);
                if (subMesh.topology != MeshTopology.Triangles) continue;
                using var triangles = new NativeArray<int>(subMesh.indexCount, Allocator.Temp);
                data.GetIndices(triangles, s);
                for (int i = 0; i < triangles.Length; i += 3)
                {
                    int a = triangles[i], b = triangles[i + 1], c = triangles[i + 2];
                    var normal = Vector3.Cross(vertices[b] - vertices[a], vertices[c] - vertices[a]);
                    if (normal.sqrMagnitude < 1e-12f) continue;
                    normal.Normalize();
                    AddEdge(a, b, normal);
                    AddEdge(b, c, normal);
                    AddEdge(c, a, normal);
                }
            }
        }

        internal void Draw(Mesh selected, Matrix4x4 localToWorld, Camera camera, bool twoSided = false)
        {
            if (!selected || !camera) return;
            if (mesh != selected) SetMesh(selected);
            var worldToLocal = localToWorld.inverse;
            var cameraPosition = worldToLocal.MultiplyPoint3x4(camera.transform.position);
            var cameraDirection = worldToLocal.MultiplyVector(-camera.transform.forward);
            var oldDepth = Handles.zTest;
            using (new Handles.DrawingScope(new Color(1f, 0.76f, 0.12f), Matrix4x4.identity))
            {
                Handles.zTest = CompareFunction.LessEqual;
                try
                {
                    foreach (var edge in edges.Values)
                    {
                        var towardCamera = camera.orthographic
                            ? cameraDirection : cameraPosition - (edge.start + edge.end) * 0.5f;
                        bool front = false, back = false;
                        foreach (var normal in edge.normals)
                        {
                            if (Vector3.Dot(normal, towardCamera) > 0) front = true;
                            else back = true;
                        }
                        if (edge.normals.Count == 1)
                        {
                            if (!front && !twoSided) continue;
                        }
                        else if (!front || !back) continue;

                        var start = localToWorld.MultiplyPoint3x4(edge.start);
                        var end = localToWorld.MultiplyPoint3x4(edge.end);
                        var offset = camera.orthographic ? -camera.transform.forward
                            : (camera.transform.position - (start + end) * 0.5f).normalized;
                        offset *= Mathf.Clamp(HandleUtility.GetHandleSize((start + end) * 0.5f) * 0.002f, 0.002f, 0.12f);
                        segment[0] = start + offset;
                        segment[1] = end + offset;
                        Handles.DrawAAPolyLine(3f, segment);
                    }
                }
                finally { Handles.zTest = oldDepth; }
            }
        }
    }
}
