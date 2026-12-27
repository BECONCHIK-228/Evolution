using System;
using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    [CreateAssetMenu(menuName = "pAnos/Правки города")]
    public sealed class CityOverrides : ScriptableObject
    {
        [Serializable]
        public sealed class Building
        {
            public CityFinish.Slot[] finishes;
            public CityFinish wallFinish, roofFinish;
            public string id;
            public GameObject model;
            public bool blenderModel;
            public bool deleted;
            public Vector3 offset;
            public float rotationY;
            public float height;
            public float modelHeight;
            public Vector2 modelScale = Vector2.one;
            public int floors;
            public int facade;
            public int[] wallColors;
            public bool windows, balconies, entrances, pitched;
            public HouseRing[] outline;
            public Vector2[] roof;
            [SerializeReference] public HouseFootprint copy;
        }

        [Serializable]
        public sealed class HouseFootprint
        {
            public Vector3 pivot;
            public HouseRing[] rings;
            public Vector2[] roof;
        }

        [Serializable]
        public sealed class HouseRing
        {
            public Vector2[] vertices;
        }

        [Serializable]
        public sealed class Road
        {
            public CityFinish pavement, walk;
            public string id;
            public Vector2Int cell;
            public Vector3[] points;
            public bool flatCoordinates, footpath;
            public float width;
            [SerializeReference] public RoadProfile profile;
        }

        [Serializable]
        public sealed class RoadProfile
        {
            public int lanes = 2;
            public float left = 1.4f, right = 1.4f;
            public bool markings = true;
            public bool oneWay;
            public bool curbs, lamps, fences, crossing, parking, stop, signal, sign, smooth;
            public float crossingAt = .5f;
        }

        [Serializable]
        public sealed class Prop
        {
            public CityFinish.Slot[] finishes;
            public string id, kind, group, variant, layer, roadSource, caption;
            public Vector3[] path;
            public int lineTool, lineIndex;
            public string lineId;
            public float interval, sag, poleHeight;
            public int paintStyle;
            public float soft;
            public float elevation, tilt, roll;
            public Vector3 stretch = Vector3.one;
            public bool mirror;
            public Color tint = Color.white;
            public Quaternion Rotation => Quaternion.Euler(tilt, yaw, roll);
            public Vector3 Size => Vector3.Scale(new Vector3(mirror ? -scale : scale, scale, scale), stretch == Vector3.zero ? Vector3.one : stretch);
            public Vector3 position;
            public float yaw;
            public float scale = 1;
            public bool locked;

            public Prop Clone() => (Prop)MemberwiseClone();
        }

        [Serializable]
        public sealed class Surface
        {
            public CityFinish finish;
            public Vector2Int cell;
            public Vector2 center;
            public Vector2 size = Vector2.one;
            public bool round;
            [Range(0, 3)] public int material;
        }

        [Serializable]
        public sealed class Entry
        {
            public string kind, title, category, tags;
            public GameObject model;
            public Texture2D texture;
        }

        public List<Entry> library = new();


        public GameObject Resolve(string kind, string variant = null)
        {
            if (!string.IsNullOrEmpty(variant))
            {
                var revision = Resources.Load<GameObject>("StreetVariants/" + variant);
                if (revision)
                    return revision;
            }
            return library.Find(x => x.kind == kind)?.model ?? Resources.Load<GameObject>("Street/" + kind);
        }

        public List<Prop> props = new();
        public List<Building> buildings = new();
        public List<Road> roads = new();
        public List<Surface> surfaces = new();
    }
}
