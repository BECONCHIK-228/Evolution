using UnityEngine;

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        public Transform MallSite { get; private set; }

        private void BuildMallSite(bool collision, PhysicsMaterial asphalt, Material[] palette)
        {
            if (Cell != new Vector2Int(0, 1)) return;
            var sever = Houses.Find(h => h.Id == "100378260480")?.Model;
            var rio = Houses.Find(h => h.Id == "558412733440")?.Model;
            var domingo = Houses.Find(h => h.Id == "370604470272")?.Model;
            // Hide the baked vehicles including their colliders, even in a partial layout.
            if (sever)
                foreach (var mesh in sever.GetComponentsInChildren<MeshFilter>())
                    if (mesh.name == "Sever_08") mesh.gameObject.SetActive(false);

            if (!sever || !rio || !domingo) return;
            var prefab = Resources.Load<GameObject>("Kemerovo/MallSite");
            if (!prefab) return;
            MallSite = new GameObject("Шахтёров 87–89А · общая площадка")
                { hideFlags = HideFlags.DontSave }.transform;
            MallSite.SetParent(transform, false);
            MallSite.localPosition = new Vector3(648.44336f, 0, 1745.34174f) - CityData.Origin(Cell);
            // Same east / minus north FBX convention as the 89A building.
            MallSite.localScale = new Vector3(-1, 1, 1);
            var site = Instantiate(prefab, MallSite, false);
            // Same map-space UVs, textures and tints as the adjoining street.
            foreach (var renderer in site.GetComponentsInChildren<MeshRenderer>())
            {
                var slots = renderer.sharedMaterials;
                if(renderer.name is "Surface" or "Kerbs" or "Paint") RegisterSiteGround(renderer,slots);
                var names = System.Array.ConvertAll(slots, m => m.name);
                for (int i = 0; i < slots.Length; ++i)
                    slots[i] = names[i] switch
                    {
                        "Mall_asphalt" or "Mall_gutter" => palette[3],
                        "Mall_walk" or "Mall_brick" or "Mall_curb" => palette[2],
                        "Mall_grass" => palette[0],
                        "Mall_white" => palette[4],
                        _ => slots[i]
                    };
                renderer.sharedMaterials = slots;
                for (int i = 0; i < slots.Length; ++i)
                {
                    var color = names[i] switch
                    {
                        "Mall_asphalt" => CityRoadKit.Tint(CityRoadKit.Style.Asphalt),
                        "Mall_gutter" => new Color(.26f, .26f, .24f),
                        "Mall_brick" => new Color(.62f, .48f, .42f),
                        "Mall_curb" => CityRoadKit.Tint(CityRoadKit.Style.Concrete),
                        "Mall_white" => CityRoadKit.Tint(CityRoadKit.Style.Paint),
                        _ => slots[i].color
                    };
                    var props = MaterialProperties(slots[i]);
                    props.SetColor("_BaseColor", color);
                    renderer.SetPropertyBlock(props, i);
                }
            }
            foreach (var col in site.GetComponentsInChildren<MeshCollider>())
            {
                col.enabled = collision && col.name != "Paint";
                col.sharedMaterial = asphalt;
            }
            // Only replace the independent ground batches of these three instances.
            foreach (var mesh in domingo.GetComponentsInChildren<MeshFilter>())
                if (mesh.name == "Domingo_Paving") mesh.gameObject.SetActive(false);
            foreach (var mesh in sever.GetComponentsInChildren<MeshFilter>())
                if (mesh.name is "Sever_04" or "Sever_06") mesh.gameObject.SetActive(false);
            foreach (var mesh in rio.GetComponentsInChildren<MeshFilter>())
                if (mesh.name is "COL_Parking" or "COL_Въезд к парковке" or "COL_Пешеходный подход")
                    mesh.gameObject.SetActive(false);
        }
    }
}
