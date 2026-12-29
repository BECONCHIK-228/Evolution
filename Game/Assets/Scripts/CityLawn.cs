using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        // Grass FBXs have paired blades, plus one-sided beds or solid seed heads.
        // Match by position within each material: the two sides can have different diagonals.
        private readonly Dictionary<string, Transform> plantTemplates = new();
        // Shared only between chunks with an identical original mesh/material signature.
        // Cloned roots and their selection colliders/LOD stay individually owned.
        private sealed class GrassAsset
        {
            public Mesh source, mesh;
            public Material[] inputs, slots;
            public Color[] colors;
            public float[] smoothness, metallic;
            public Shader shader;
            public string revision;
            public ColorSpace colorSpace;
            public readonly List<Material> materials = new();
            public Texture2D palette;
            public int references;
        }
        private static readonly List<GrassAsset> sharedGrass = new();
        private readonly HashSet<GrassAsset> grassLeases = new();
        private void ReleaseGrassAssets()
        {
            foreach (var a in grassLeases)
            {
                if (--a.references != 0) continue;
                sharedGrass.Remove(a);
                void Release(Object item)
                {
                    if (!item) return;
                    if (Application.isPlaying) Destroy(item);
                    else DestroyImmediate(item);
                }
                foreach (var mat in a.materials) Release(mat);
                Release(a.palette);
                Release(a.mesh);
            }
            grassLeases.Clear();
        }
        private (Mesh, Material[]) LeaseGrass(GrassAsset a)
        {
            if (grassLeases.Add(a)) a.references++;
            return (a.mesh, a.slots);
        }
        private static string GrassRevision(Mesh source)
        {
#if UNITY_EDITOR
            // Asset reimport can replace geometry without changing the vertex count.
            // Non-asset meshes never share their derived variant across chunks.
            var path = UnityEditor.AssetDatabase.GetAssetPath(source);
            return string.IsNullOrEmpty(path) ? null : UnityEditor.AssetDatabase.GetAssetDependencyHash(path).ToString();
#else
            return "";
#endif
        }

        private Transform SpawnPlantInstance(CityOverrides.Prop prop)
        {
            if (!plantTemplates.TryGetValue(prop.kind, out var template) || !template)
            {
                template = Place(prop.kind, Vector3.zero, 0, 1);
                if (!template) return null;
                var filter = Tree(prop.kind) ? null : template.GetComponentInChildren<MeshFilter>();
                if (filter && filter.sharedMesh && filter.sharedMesh.isReadable &&
                    filter.TryGetComponent<MeshRenderer>(out var renderer))
                {
                    var (mesh, slots) = BuildGrass(filter.sharedMesh, renderer.sharedMaterials);
                    if (mesh)
                    {
                        filter.sharedMesh = mesh;
                        renderer.sharedMaterials = slots;
                    }
                }
                template.gameObject.SetActive(false);
                template.name = "Образец " + prop.kind;
                plantTemplates[prop.kind] = template;
            }
            // Clone the prepared collider and LOD bindings, never a user's edited plant.
            var root = Instantiate(template, transform, false);
            root.name = prop.kind;
            root.SetLocalPositionAndRotation(prop.position - transform.position, prop.Rotation);
            // Match Place: the collider enters the physics scene at uniform scale.
            // Pine width variation is applied afterwards, as in the original brush.
            root.localScale = Vector3.one * prop.scale;
            if (plantInstance != null)
                root.GetComponentInChildren<MeshRenderer>(true)?.SetPropertyBlock(plantInstance);
            root.gameObject.SetActive(true);
            root.localScale = prop.Size;
            Props[prop.id] = root;
            return root;
        }

        private (Mesh, Material[]) BuildGrass(Mesh source, Material[] materials)
        {
            var shader = Resources.Load<Shader>("LawnBlade");
            if (!shader || !shader.isSupported || materials.Length != source.subMeshCount) return default;
            foreach (var m in materials)
                if (!m || m.shader.name != "Universal Render Pipeline/Lit" || m.mainTexture ||
                    m.shaderKeywords.Length != 0 || !m.name.StartsWith("City_")) return default;

            var revision = GrassRevision(source);
            var colors = System.Array.ConvertAll(materials, m => m.color);
            var smoothness = System.Array.ConvertAll(materials, m => m.GetFloat("_Smoothness"));
            var metallic = System.Array.ConvertAll(materials, m => m.GetFloat("_Metallic"));
            var colorSpace = QualitySettings.activeColorSpace;
            foreach (var a in sharedGrass)
            {
                if (a.source != source || !a.mesh || a.shader != shader ||
                    a.inputs.Length != materials.Length || a.colorSpace != colorSpace ||
                    revision == null || a.revision != revision) continue;
                bool same = true;
                for (int i = 0; i < materials.Length && same; i++)
                    same = a.inputs[i] == materials[i] && a.colors[i].Equals(colors[i]) &&
                        a.smoothness[i] == smoothness[i] && a.metallic[i] == metallic[i];
                if (same) return LeaseGrass(a);
            }
            var asset = new GrassAsset { source = source, inputs = materials, colors = colors,
                smoothness = smoothness, metallic = metallic, shader = shader,
                revision = revision, colorSpace = colorSpace };

            var points = source.vertices;
            var normals = source.normals;
            if (normals.Length != points.Length || points.Length > 65535) return default;
            var slots = new List<Material>();
            var parts = new List<List<int>>();
            var blades = new List<List<int>>();
            var beds = new List<List<int>>();
            for (int slot = 0; slot < materials.Length; slot++)
            {
                var triangles = source.GetTriangles(slot);
                // Field stems can connect several previously separate groups.
                // Join triangles by shared positions even across UV seams.
                var parents = new int[triangles.Length / 3];
                int Root(int i)
                {
                    while (i != parents[i]) i = parents[i] = parents[parents[i]];
                    return i;
                }
                var seen = new Dictionary<Vector3, int>();
                for (int i = 0; i < parents.Length; i++)
                {
                    parents[i] = i;
                    for (int j = 0; j < 3; j++)
                    {
                        var v = points[triangles[3*i+j]];
                        if (seen.TryGetValue(v, out int other)) parents[Root(other)] = i;
                        else seen.Add(v, i);
                    }
                }
                var islands = new Dictionary<int, List<int>>();
                for (int i = 0; i < parents.Length; i++)
                {
                    int id = Root(i);
                    if (!islands.TryGetValue(id, out var group)) islands[id] = group = new List<int>();
                    for (int j = 0; j < 3; j++) group.Add(triangles[3*i+j]);
                }
                var blade = new List<int>();
                var bed = new List<int>();
                foreach (var group in islands.Values)
                {
                    if (group.Count != 6 && group.Count != 12) { bed.AddRange(group); continue; }
                    var normal = normals[group[0]];
                    int start = blade.Count;
                    for (int j = 0; j < group.Count; j += 3)
                    {
                        float sign = Mathf.Sign(Vector3.Dot(normals[group[j]], normal));
                        for (int t = j; t < j + 3; t++)
                        {
                            int k = group[t];
                            if (sign * Vector3.Dot(normals[k], normal) < .9999f) return default;
                            bool paired = false;
                            foreach (int other in group)
                                if (points[other].Equals(points[k]) && Vector3.Dot(normals[other], normals[k]) < -.9999f)
                                {
                                    paired = true;
                                    break;
                                }
                            if (!paired) return default;
                            if (sign > 0) blade.Add(k);
                        }
                    }
                    if ((blade.Count - start) * 2 != group.Count) return default;
                }
                blades.Add(blade);
                beds.Add(bed);
            }
            // The six stock grass meshes have untextured opaque blades with identical
            // roughness/metalness. Retain every triangle and color, but one instanced
            // material/pass for the paired blades instead of one pass per color.
            // Solid seed heads and basal beds keep their original one-sided Lit slots.
            bool packed = blades.FindAll(b => b.Count > 0).Count > 1 &&
                SystemInfo.SupportsTextureFormat(TextureFormat.RGBAFloat);
            for (int i = 0; i < materials.Length && packed; i++)
                if (colors[i].a != 1f || smoothness[i] != smoothness[0] || metallic[i] != metallic[0])
                    packed = false;
            var paletteIds = new List<int>();
            var perPartPalette = new List<List<int>>();
            if (packed)
            {
                var tex = new Texture2D(materials.Length, 1, TextureFormat.RGBAFloat, false, true)
                {
                    name = "Panos grass palette " + source.name, hideFlags = HideFlags.HideAndDontSave,
                    filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp
                };
                var pixels = System.Array.ConvertAll(colors, c => colorSpace == ColorSpace.Linear ? c.linear : c);
                tex.SetPixels(pixels);
                tex.Apply(false, true);
                asset.palette = tex;
                var mat = new Material(shader) { color = Color.white, enableInstancing = true,
                    name = "Panos grass packed blades", hideFlags = HideFlags.HideAndDontSave };
                mat.mainTexture = tex;
                mat.SetFloat("_Smoothness", smoothness[0]);
                mat.SetFloat("_Metallic", metallic[0]);
                asset.materials.Add(mat);
                slots.Add(mat);
                var mergedBlades = new List<int>();
                for (int i = 0; i < blades.Count; i++)
                {
                    mergedBlades.AddRange(blades[i]);
                    for (int j = 0; j < blades[i].Count; j++) paletteIds.Add(i);
                }
                parts.Add(mergedBlades);
                perPartPalette.Add(paletteIds);
                for (int i = 0; i < materials.Length; i++)
                    if (beds[i].Count != 0)
                    {
                        slots.Add(materials[i]);
                        parts.Add(beds[i]);
                        perPartPalette.Add(null);
                    }
            }
            else
            {
                for (int i = 0; i < materials.Length; i++)
                {
                    var original = materials[i];
                    if (blades[i].Count == 0)
                    {
                        slots.Add(original);
                        parts.Add(beds[i]);
                        perPartPalette.Add(null);
                        continue;
                    }
                    var mat = new Material(shader) { color = original.color, enableInstancing = true, hideFlags = HideFlags.HideAndDontSave };
                    mat.SetFloat("_Smoothness", smoothness[i]);
                    mat.SetFloat("_Metallic", metallic[i]);
                    asset.materials.Add(mat);
                    slots.Add(mat);
                    parts.Add(blades[i]);
                    perPartPalette.Add(null);
                    if (beds[i].Count == 0) continue;
                    slots.Add(original);
                    parts.Add(beds[i]);
                    perPartPalette.Add(null);
                }
            }

            // Compact vertices; duplicate only a vertex shared by different palette IDs
            // so that no triangle ever interpolates across two material colors.
            var remaps = new int[packed ? materials.Length + 1 : 1][];
            var vertices = new List<Vector3>();
            var directions = new List<Vector3>();
            var uv = new List<Vector2>();
            for (int slot = 0; slot < parts.Count; slot++)
            {
                var part = parts[slot];
                var palette = perPartPalette[slot];
                for (int i = 0; i < part.Count; i++)
                {
                    int k = part[i], id = palette == null ? -1 : palette[i];
                    var remap = remaps[id + 1] ??= new int[points.Length];
                    int index = remap[k] - 1;
                    if (index < 0)
                    {
                        index = vertices.Count;
                        remap[k] = index + 1;
                        vertices.Add(points[k]);
                        directions.Add(normals[k]);
                        uv.Add(id < 0 ? Vector2.zero : new Vector2((id + .5f) / materials.Length, .5f));
                    }
                    part[i] = index;
                }
            }
            var mesh = new Mesh { name = source.name, subMeshCount = parts.Count,
                hideFlags = HideFlags.HideAndDontSave,
                indexFormat = vertices.Count > ushort.MaxValue ? UnityEngine.Rendering.IndexFormat.UInt32 : UnityEngine.Rendering.IndexFormat.UInt16 };
            // Setting indexFormat can reset submesh count, so explicitly restore.
            mesh.subMeshCount = parts.Count;
            mesh.SetVertices(vertices);
            mesh.SetNormals(directions);
            if (packed) mesh.SetUVs(0, uv);
            for (int i = 0; i < parts.Count; i++) mesh.SetTriangles(parts[i], i, false);
            mesh.bounds = source.bounds;
            asset.mesh = mesh;
            asset.slots = slots.ToArray();
            sharedGrass.Add(asset);
            return LeaseGrass(asset);
        }
    }
}
