using System.Collections.Generic;
using UnityEngine;
namespace Panos.City
{
    // Only the eight authored RDS site builders call this helper with constant
    // palette colors, never user props, building assets or interactive finishes.
    // Keep Scene editor behavior and asset references unless a stock authored rail surface
    // has an explicitly assigned shared, physically scaled replacement.
    [DisallowMultipleComponent, AddComponentMenu("")]
    internal sealed class CityStageMaterialCache : MonoBehaviour
    {
        private readonly Dictionary<(Material source, Color tint), Material> variants = new();

        // The RDS median slabs and turf joints are already separate geometry; adding
        // a generic paving-grid map here would create false seams across individual tiles.
        internal static Material AuthoredTramFinish(string meshName)
        {
            switch(meshName)
            {
                case "tram_rails_Rail":
                case "four_continuous_rails_Rail":
                case "single_tram_railheads_Rail":
                    return Resources.Load<Material>("Kemerovo/TramFinish/RailHeadAuthored");
                case "median_foundation_Grass":
                    return Resources.Load<Material>("Kemerovo/TramFinish/GrassTurfDetailed");
                case "median_tiles_Pavers":
                case "median_tiles_Bed":
                case "median_slabs_Pavers":
                case "median_slabs_Bed":
                case "tram_crossing_Pavers":
                    return CityRoadSurfaceMaterials.Load("CurbDetailed");
                case "east_tram_ballast_Gravel":
                    return CityRoadSurfaceMaterials.Load("Paint-GravelDetailed");
                case "road_surface_Road":
                case "road_surface_east_Road":
                case "road_east_Road":
                case "road_west_Road":
                    return CityRoadSurfaceMaterials.Load("RoadDetailed");
                case "walkway_Walk":
                    return CityRoadSurfaceMaterials.Load("SidewalkDetailed");
                case "curb_returns_CurbRose":
                case "curb_faces_CurbRose":
                case "curb_caps_CurbRose":
                    return CityRoadSurfaceMaterials.Load("CurbDetailed");
                default:
                    return null;
            }
        }

        internal static void Apply(GameObject stageRoot, MeshRenderer renderer,
            MaterialPropertyBlock block, Material[] palette)
        {
            bool upgraded=false;
            if (renderer && block!=null && renderer.TryGetComponent<MeshFilter>(out var filter) && filter.sharedMesh)
            {
                var replacement=AuthoredTramFinish(filter.sharedMesh.name);
                if(replacement)
                {
                    renderer.sharedMaterial=replacement;
                    block.SetTexture("_BaseMap",replacement.mainTexture);
                    // MeshBuffer authored UVs already repeat every five metres; don't
                    // change vertices, face order, layout, physics, or authored tint.
                    if(replacement.IsKeywordEnabled("_NORMALMAP") &&
                        !filter.sharedMesh.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.Tangent))
                        filter.sharedMesh.RecalculateTangents();
                    upgraded=true;
                }
            }
            // Scene tools can edit source palette materials interactively; the
            // original PropertyBlock path is retained outside actual Play.
            if (!Application.isPlaying || !stageRoot || !renderer || block == null ||
                renderer.transform.parent != stageRoot.transform ||
                renderer.sharedMaterials.Length != 1)
            {
                if (renderer) renderer.SetPropertyBlock(block);
                return;
            }
            var source = renderer.sharedMaterial;
            var owner = stageRoot.transform.parent;
            bool inPalette = upgraded;
            if (source && palette != null)
                for (int i = 0; i < palette.Length; i++)
                    if (source == palette[i]) { inPalette = true; break; }
            if (!inPalette || !owner || !owner.GetComponent<CityChunk>() ||
                !source.shader || source.shader.name != "Universal Render Pipeline/Lit" ||
                !source.HasProperty("_Surface") || source.GetFloat("_Surface") != 0 ||
                !source.HasProperty("_AlphaClip") || source.GetFloat("_AlphaClip") != 0 ||
                !block.HasColor("_BaseColor") ||
                (block.HasTexture("_BaseMap") && block.GetTexture("_BaseMap") != source.GetTexture("_BaseMap")) ||
                block.HasVector("_BaseMap_ST"))
            {
                renderer.SetPropertyBlock(block);
                return;
            }

            // MPB stores its Color in linear shader space; GetColor returns source
            // color (sRGB in a Linear project). Do not use the raw GetVector here.
            // SetColor on the cloned URP material matches the original MPB exactly.
            var tint = block.GetColor("_BaseColor");
            var cache = owner.GetComponent<CityStageMaterialCache>();
            if (!cache)
            {
                cache = owner.gameObject.AddComponent<CityStageMaterialCache>();
                cache.hideFlags = HideFlags.DontSave | HideFlags.NotEditable;
            }
            var key = (source, tint);
            if (!cache.variants.TryGetValue(key, out var mat) || !mat)
            {
                // Inherit ALL other properties, texture bindings, shader variant
                // keywords, queue and physical lighting from the shared source.
                mat = new Material(source) {
                    name = source.name + " · cached stage tint", hideFlags = HideFlags.HideAndDontSave
                };
                mat.SetColor("_BaseColor", tint);
                cache.variants[key] = mat;
            }
            renderer.sharedMaterial = mat;
            renderer.SetPropertyBlock(null);
        }

        // Attached to the same chunk that owns the generated stage renderers.
        // DestroyChunk deactivates the chunk first; no live renderer continues
        // using these materials on unload, Rebuild or Clear/ReloadStreet.
        internal void Release()
        {
            foreach (var m in variants.Values)
                if (m)
                {
                    if (Application.isPlaying) Destroy(m);
                    else DestroyImmediate(m);
                }
            variants.Clear();
        }
        private void OnDestroy()=>Release();
    }
}
