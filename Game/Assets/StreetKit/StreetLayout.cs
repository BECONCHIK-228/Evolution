using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Panos
{
    public sealed class StreetLayout : ScriptableObject
    {
        [Serializable]
        public struct Item
        {
            public GameObject prefab;
            public Vector3 position;
            public float yaw;
        }

        public List<Item> items = new();

        public static GameObject Spawn(Item item, Transform parent)
        {
            var obj = Instantiate(item.prefab, item.position, Quaternion.Euler(0, item.yaw, 0), parent);
            obj.name = item.prefab.name;
            return obj;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Load()
        {
            if (SceneManager.GetActiveScene().name != "Rudnichny") return;
            foreach (var layout in Resources.LoadAll<StreetLayout>("StreetLayouts"))
            {
                if (layout.items.Count == 0) continue;
                var parent = new GameObject("Окружение · " + layout.name).transform;
                foreach (var item in layout.items)
                    if (item.prefab) Spawn(item, parent);
            }
        }
    }
}
