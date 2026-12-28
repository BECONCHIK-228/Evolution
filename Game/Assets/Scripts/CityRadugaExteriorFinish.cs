using System;
using UnityEngine;

namespace Panos.City
{
    // One instance, one call per model rebuild; no Update, material cloning or global shader change.
    internal static class CityRadugaExteriorFinish
    {
        private static readonly int Metallic = Shader.PropertyToID("_Metallic");
        private static readonly int Smoothness = Shader.PropertyToID("_Smoothness");

        // Called only for House 350955214848. Preserve CityFinish's existing color, texture,
        // transparency and any manual per-slot overrides.
        internal static void Apply(Transform model)
        {
            if (!model) return;
            var block = new MaterialPropertyBlock();
            foreach (var renderer in model.GetComponentsInChildren<MeshRenderer>())
            {
                var slots = renderer.sharedMaterials;
                for (int i = 0; i < slots.Length; ++i)
                {
                    var mat = slots[i];
                    if (!mat || !mat.HasProperty(Metallic) || !mat.HasProperty(Smoothness)) continue;
                    bool glass;
                    string n = mat.name;
                    if (n.StartsWith("Стекло · оттенок",StringComparison.Ordinal)
                        || n.StartsWith("Торец DNS • витраж",StringComparison.Ordinal)
                        || n == "Витрина первого этажа" || n == "Фасад · триплекс серебристый"
                        || n == "Навес • многослойное стекло" || n == "Торец DNS • тёмная витрина")
                        glass = true;
                    else if (n == "Фасад · алюминий щёточный" || n == "Фасад · оцинкованный воздуховод"
                        || n == "Торец DNS • кассета шампань" || n.StartsWith("Алюкобонд · ",StringComparison.Ordinal))
                        glass = false;
                    else continue;
                    block.Clear();
                    renderer.GetPropertyBlock(block, i);
                    block.SetFloat(Metallic, glass ? .22f : .45f);
                    block.SetFloat(Smoothness, glass ? .89f : .62f);
                    renderer.SetPropertyBlock(block, i);
                }
            }
        }
    }
}
