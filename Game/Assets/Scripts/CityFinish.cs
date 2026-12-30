using System;
using UnityEngine;

namespace Panos.City
{
    // Data belongs to the placed instance. The imported material stays untouched.
    [Serializable]
    public struct CityFinish
    {
        public enum Pattern { Original, Asphalt, Concrete, Wood, Steel, Paint, Brick, Stone, Earth, Grass, Rubber, Plastic, Fabric }
        public Pattern pattern;
        public float grainMM, contrast, relief, roughness, metallic, wetness, dirt, fade, wear, rust, direction;
        public int seed;
        public Color tint;
        public bool Active => pattern != Pattern.Original;

        public static CityFinish Preset(Pattern p)
        {
            var f = new CityFinish { pattern = p, tint = Color.white, roughness = .76f, contrast = .38f, relief = .38f, grainMM = 8 };
            switch (p)
            {
                case Pattern.Original: return default;
                case Pattern.Asphalt: f.grainMM = 12; f.roughness = .91f; f.contrast = .69f; f.relief = .58f; break;
                case Pattern.Concrete: f.grainMM = 6; f.roughness = .85f; break;
                case Pattern.Wood: f.grainMM = 5; f.contrast = .58f; f.roughness = .65f; break;
                case Pattern.Steel: f.grainMM = 2; f.metallic = .87f; f.roughness = .36f; f.relief = .13f; break;
                case Pattern.Paint: f.grainMM = 3; f.roughness = .46f; f.relief = .12f; f.wear = .22f; break;
                case Pattern.Brick: f.grainMM = 6; f.tint = new Color(1, .63f, .44f); f.relief = .64f; break;
                case Pattern.Stone: f.grainMM = 35; f.roughness = .66f; break;
                case Pattern.Earth: f.grainMM = 25; f.roughness = .95f; f.contrast = .66f; break;
                case Pattern.Grass: f.grainMM = 14; f.contrast = .7f; f.relief = .55f; break;
                case Pattern.Rubber: f.grainMM = 3; f.roughness = .88f; f.relief = .24f; break;
                case Pattern.Plastic: f.grainMM = 1; f.roughness = .29f; f.relief = .08f; f.contrast = .1f; break;
                case Pattern.Fabric: f.grainMM = 4; f.roughness = .91f; f.contrast = .54f; break;
            }
            return f;
        }

        [Serializable]
        public struct Slot
        {
            public string name;
            public CityFinish finish;
        }

        private static Material shared;
        private static Texture3D grain;
#if UNITY_EDITOR
        [UnityEditor.InitializeOnLoadMethod]
        private static void RegisterCleanup()
        {
            UnityEditor.AssemblyReloadEvents.beforeAssemblyReload += () =>
            {
                if (shared) UnityEngine.Object.DestroyImmediate(shared);
                if (grain) UnityEngine.Object.DestroyImmediate(grain);
            };
        }
#endif
        private static Material Shared
        {
            get
            {
                if (shared && grain) return shared;
                const int size = 64;
                var texels = new Color32[size * size * size];
                var random = new System.Random(147);
                for (int i = 0; i < texels.Length; i++)
                    texels[i] = new Color32((byte)random.Next(256), (byte)random.Next(256), (byte)random.Next(256), 255);
                grain = new Texture3D(size, size, size, TextureFormat.RGBA32, true)
                {
                    name = "Фактура города",
                    filterMode = FilterMode.Trilinear,
                    wrapMode = TextureWrapMode.Repeat,
                    hideFlags = HideFlags.HideAndDontSave
                };
                grain.SetPixels32(texels);
                grain.Apply(true, true);
                shared = new Material(Resources.Load<Shader>("CityFinish")) { hideFlags = HideFlags.HideAndDontSave };
                shared.SetTexture("_Grain", grain);
                return shared;
            }
        }

        public static bool Supports(Material source) =>
            source && source.renderQueue < 3000 && !source.IsKeywordEnabled("_ALPHATEST_ON");

        // Stable serialized slot name, independent of the Unity asset filename.
        // The only alias is the known stock RoadKit surface migration.
        public static string SlotName(Material source) =>
            CityRoadSurfaceMaterials.LegacyKitSlot(source) ?? (source ? source.name : null);

        public static CityFinish ForSlot(Slot[] slots, string name)
        {
            var fallback = default(CityFinish);
            if (slots == null) return fallback;
            foreach (var slot in slots)
            {
                if (slot.name == name) return slot.finish;
                if (string.IsNullOrEmpty(slot.name)) fallback = slot.finish;
            }
            return fallback;
        }

        public static void ApplyModel(Transform root, Slot[] slots)
        {
            if (slots == null || slots.Length == 0) return;
            foreach (var renderer in root.GetComponentsInChildren<MeshRenderer>())
            {
                var sources = renderer.sharedMaterials;
                for (int i = 0; i < sources.Length; i++)
                {
                    if (!sources[i]) continue;
                    var value = ForSlot(slots, SlotName(sources[i]));
                    if (value.Active) value.Apply(renderer, i);
                }
            }
        }

        public void Apply(Renderer renderer, int index = 0, Color? baseColor = null)
        {
            if (!Active) return;
            var materials = renderer.sharedMaterials;
            var source = materials[index];
            if (!Supports(source)) return;
            var b = new MaterialPropertyBlock();
            b.SetColor("_BaseColor", baseColor ?? (source.HasProperty("_BaseColor") || source.HasProperty("_Color") ? source.color : Color.white));
            if (source.HasProperty("_BaseMap") || source.HasProperty("_MainTex"))
            {
                if (source.mainTexture) b.SetTexture("_BaseMap", source.mainTexture);
                var s = source.mainTextureScale;
                var o = source.mainTextureOffset;
                b.SetVector("_BaseMap_ST", new Vector4(s.x, s.y, o.x, o.y));
            }
            b.SetColor("_Tint", tint);
            b.SetVector("_Profile", new Vector4((int)pattern, Mathf.Max(grainMM, .5f) * .001f, contrast, relief));
            b.SetVector("_State", new Vector4(roughness, metallic, wetness, dirt));
            b.SetVector("_Age", new Vector4(fade, wear, rust, seed));
            b.SetFloat("_Direction", direction * Mathf.Deg2Rad);
            materials[index] = Shared;
            renderer.sharedMaterials = materials;
            renderer.SetPropertyBlock(b, index);
        }
    }
}
