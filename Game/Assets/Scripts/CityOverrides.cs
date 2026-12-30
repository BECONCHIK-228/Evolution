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

        // Value types and explicit enum values keep old saves compatible. Default (0)
        // never changes the legacy road/stage renderer or generated city geometry.
        public enum CurbStyle { Default=0, None=1, Concrete=2, Beveled=3, Low=4, Granite=5, RedStone=6 }
        [Serializable]
        public struct CurbSpec
        {
            public CurbStyle style;
            public float width, height; // metres; height above the asphalt surface
            public static CurbSpec Preset(CurbStyle style) => style switch
            {
                CurbStyle.Concrete=>new CurbSpec{style=style,width=.18f,height=.15f},
                CurbStyle.Beveled=>new CurbSpec{style=style,width=.24f,height=.16f},
                CurbStyle.Low=>new CurbSpec{style=style,width=.24f,height=.025f},
                CurbStyle.Granite=>new CurbSpec{style=style,width=.20f,height=.15f},
                CurbStyle.RedStone=>new CurbSpec{style=style,width=.18f,height=.12f},
                _=>new CurbSpec{style=style}
            };
            public CurbSpec Safe()
            {
                if(style==CurbStyle.Default||style==CurbStyle.None)return new CurbSpec{style=style};
                var p=Preset(style);
                return new CurbSpec{style=style,width=float.IsFinite(width)&&width>0?Mathf.Clamp(width,.06f,.60f):p.width,
                    height=float.IsFinite(height)?Mathf.Clamp(height,0,.35f):p.height};
            }
        }
        [Serializable]
        public struct CurbRange
        {
            [Range(0,1)] public float from, to; // normalized arc length, survives editing the axis
            public CurbSpec left, right; // Default means inherit the base side on this interval
        }

        [Serializable]
        public sealed class RoadProfile
        {
            public int lanes = 2;
            public bool avenue, dashed, carriageway, guardrail;
            public bool Boulevard => avenue || carriageway;
            public float verge;
            public const float TrackWidth = 5f;
            // Older saves and freestanding templates use the nominal five-metre bed.
            public float measuredBed;
            public float BedWidth => measuredBed >= 4.1f ? measuredBed : TrackWidth;
            public float MinimumWidth => avenue ? BedWidth + lanes * 2.5f : .7f;
            public float left = 1.4f, right = 1.4f;
            public bool markings = true;
            public bool oneWay;
            public bool curbs, lamps, fences, crossing, parking, stop, signal, sign, smooth;
            public float crossingAt = .5f;
            public CurbSpec leftCurb, rightCurb;
            public CurbRange[] curbRanges;
            public bool CustomCurbs(int side)
            {
                if((side>0?leftCurb:rightCurb).style!=CurbStyle.Default)return true;
                if(curbRanges!=null)foreach(var x in curbRanges)
                    if((side>0?x.left:x.right).style!=CurbStyle.Default&&x.to>x.from)return true;
                return false;
            }
            public bool HasCustomCurbs => CustomCurbs(1)||CustomCurbs(-1);
            public CurbSpec CurbAt(int side,float t)
            {
                var value=side>0?leftCurb:rightCurb;
                if(curbRanges!=null)foreach(var x in curbRanges)
                {
                    var v=side>0?x.left:x.right;
                    if(v.style!=CurbStyle.Default&&t>=x.from&&t<=x.to)value=v;
                }
                return value.Safe();
            }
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
            // Zero preserves the original one-image decal behavior and all old history.
            public float floorTileMetres;
            public Vector3 floorOrigin;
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
            if (CityRoadKit.IsProp(kind)) return Resources.Load<GameObject>(kind);
            return library.Find(x => x.kind == kind)?.model ?? Resources.Load<GameObject>("Street/" + kind);
        }

        public List<Prop> props = new();
        public List<Building> buildings = new();
        public List<Road> roads = new();
        public List<Surface> surfaces = new();
    }
}
