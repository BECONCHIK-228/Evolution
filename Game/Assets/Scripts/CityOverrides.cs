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
            public string id;
            public GameObject model;
            public bool blenderModel;
            public Vector3 offset;
            public float rotationY;
            public float height;
        }

        [Serializable]
        public sealed class Road
        {
            public string id;
            public Vector2Int cell;
            public Vector3[] points;
            public bool flatCoordinates;
            public float width;
        }

        [Serializable]
        public sealed class Surface
        {
            public Vector2Int cell;
            public Vector2 center;
            public Vector2 size = Vector2.one;
            public bool round;
            [Range(0, 3)] public int material;
        }

        public List<Building> buildings = new();
        public List<Road> roads = new();
        public List<Surface> surfaces = new();
    }
}
