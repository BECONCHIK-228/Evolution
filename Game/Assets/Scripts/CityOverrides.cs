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

        [Serializable]
        public sealed class RadugaProfile
        {
            public bool enabled = true;
            [Range(0, 40)] public float start = 0;
            [Range(200, 320)] public float end = 280;
            [Tooltip("Расстояние между центрами полос; ширина полотна правится инструментом «Дорога».")]
            [Range(2, 5)] public float laneWidth = 3.8f;
            [Range(.5f, 4)] public float grassWidth = 2.2f;
            [Range(1.5f, 7)] public float sidewalkWidth = 3.2f;
            [Range(0, 180)] public float guardrailEnd = 85;
            [Range(0, 120)] public float crossing = 56;
            public bool tramTracks = true;
            public bool guardrails = true;
            public bool sidewalks = true;
            public bool markings = true;
            public bool trafficPaths = true;
            public bool streetLights = true;
            public bool contactWires = true;
            [Range(25, 55)] public float lampSpacing = 40;
            [Header("Продолжение к школе №34")]
            public bool extensionEnabled = true;
            [Range(210, 265)] public float wideningStart = 230;
            [Range(450, 640)] public float extensionEnd = 560;
            [Range(3.1f, 4.2f)] public float threeLaneWidth = 3.65f;
            public bool junctionDetails = true;
            public bool stopDetails = true;
            [Header("Дальнейший проспект")]
            public bool longEnabled = true;
            [Range(1000, 1490)] public float longEnd = 1450;
            public bool rakitEnabled = true;
            public bool roadsideGreenery = false;
            public bool roadsideFences = true;
        }

        public RadugaProfile raduga = new();
        public List<Building> buildings = new();
        public List<Road> roads = new();
        public List<Surface> surfaces = new();
    }
}
