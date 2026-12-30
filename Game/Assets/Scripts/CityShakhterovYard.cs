using UnityEngine;

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        // The courtyard straddles x=1024. Keep its continuous paving in the western cell.
        private GameObject YardPrefab() =>
            Cell.y == 1 && (Cell.x == 0 || Cell.x == 1)
                ? Resources.Load<GameObject>("Kemerovo/Yard5864") : null;

        private bool YardDrive(string id) =>
            id is "250541774848" or "250541775872" or "470552598528" or "470552596480"
                or "470552599552" or "250542419968" or "470552597504"
                or "190430601216" or "1632977244160";

        private void BuildShakhterovYard(GameObject prefab, bool collision, PhysicsMaterial asphalt, Material[] palette)
        {
            if (!prefab || Cell.x != 0) return;
            var anchor = new GameObject("Шахтёров 58–64 · двор") { hideFlags = HideFlags.DontSave }.transform;
            anchor.SetParent(transform, false);
            anchor.localPosition = new Vector3(1000, 0, 1800) - CityData.Origin(Cell);
            anchor.localScale = new Vector3(-1, 1, 1);
            var site = Instantiate(prefab, anchor, false);
            foreach (var renderer in site.GetComponentsInChildren<MeshRenderer>())
            {
                var slots = renderer.sharedMaterials;
                if(renderer.name is "Yard5864_Kerbs" or "Yard5864_Paving") RegisterSiteGround(renderer,slots);
                for (int i = 0; i < slots.Length; ++i)
                {
                    var mat = slots[i];
                    if (!mat) continue;
                    bool road = mat.name == "Yard_asphalt";
                    bool concrete = mat.name is "Yard_walk" or "Yard_curb" or "Yard_patch";
                    if (road || concrete)
                    {
                        var color = road ? CityRoadKit.Tint(CityRoadKit.Style.Asphalt) : mat.color;
                        slots[i] = palette[road ? 3 : 2];
                        var props = MaterialProperties(slots[i]);
                        props.SetColor("_BaseColor", color);
                        renderer.SetPropertyBlock(props, i);
                    }
                }
                renderer.sharedMaterials = slots;
            }
            foreach (var collider in site.GetComponentsInChildren<MeshCollider>())
            {
                collider.enabled = collision;
                collider.sharedMaterial = asphalt;
            }
        }
    }
}
