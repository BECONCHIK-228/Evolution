using System;
using UnityEngine;

namespace Panos.City
{
    // One shared PBR material for each road surface, separate from the legacy
    // palette: author-imported meshes and custom finish shaders keep their own UVs.
    public static class CityRoadSurfaceMaterials
    {
        const string Folder="Kemerovo/RoadSurfaces/";
        public static Material Load(string name)=>Resources.Load<Material>(Folder+name);
        static bool Starts(string label,string prefix)=>label.StartsWith(prefix,StringComparison.Ordinal);

        // These ten material assets originally used the shared kit slot names.
        // Unity requires the main object's name to agree with the new asset
        // filename, but saved edits must continue targeting the original slots.
        // Guard by asset identity as well as an explicit name: a user's imported
        // material named "KitRoad2" is not one of our stock procedural surfaces.
        internal static string LegacyKitSlot(Material source)
        {
            if(!source)return null;
            var legacy=source.name switch
            {
                "KitRoad2" or "KitRoad3" or "KitRoadLane" or "KitDriveway"=>"Asphalt",
                "KitSidewalk" or "KitRamp" or "KitCurb" or "KitTramBed" or "KitTramPlatform"=>"Concrete",
                "KitGravelShoulder"=>"Gravel",
                _=>null
            };
            return legacy!=null&&source==Load(source.name)?legacy:null;
        }
        internal static Material ForGenerated(string label,Material original,CityFinish finish,CityGroundClearance.Layer layer)
        {
            if(!original||finish.Active)return original;
            string name=null;
            switch(original.name)
            {
                case "Road":
                    if(Starts(label,"Асфальт")||Starts(label,"Дорожное полотно")||Starts(label,"Въезды")||
                        Starts(label,"Расширения въездов")||label=="Парковочные карманы"||
                        (layer&CityGroundClearance.Layer.Roads)!=0)
                        name="RoadDetailed";
                    break;
                case "Sidewalk":
                    if(Starts(label,"Бордюр")||Starts(label,"Водоотвод")||Starts(label,"Лотки водоотвода")||
                        (layer&CityGroundClearance.Layer.Curbs)!=0)
                        name="CurbDetailed";
                    else if(Starts(label,"Тротуар")||Starts(label,"Дворовые дорожки")||
                        Starts(label,"Подходы к переходам")||Starts(label,"Пониженные подходы")||
                        Starts(label,"Посадочная площадка")||Starts(label,"Трамвайная платформ")||
                        Starts(label,"Трамвайная посадочная платформа")||
                        label=="Трамвай №10 · примыкания тротуаров"||label=="Трамвайное основание"||
                        label=="Бетонное основание трамвая"||(layer&CityGroundClearance.Layer.Walks)!=0)
                        name="SidewalkDetailed";
                    break;
                case "Paint-Asphalt": name="Paint-AsphaltDetailed";break;
                case "Paint-Gravel": name="Paint-GravelDetailed";break;
            }
            if(name==null)return original;
            return Load(name)??original;
        }

        // A stock prefab stores 1:1 top-face repeat in its shared material.
        // Adjust it when a placed object is scaled, without asset/mesh copies.
        public static void ScaleKitSurface(Transform root,CityOverrides.Prop prop)
        {
            if(!CityRoadKit.IsProp(prop.kind)||!string.IsNullOrEmpty(prop.variant))return;
            if(!Enum.TryParse<CityRoadKit.Kind>(prop.kind.Substring(CityRoadKit.PropPrefix.Length),out var kind))return;
            var size=prop.Size;
            MaterialPropertyBlock block=null;
            foreach(var renderer in root.GetComponentsInChildren<MeshRenderer>())
            {
                var original=ForKitPart(kind,renderer.gameObject.name);
                if(!original||renderer.sharedMaterial!=original||CityFinish.ForSlot(prop.finishes,CityFinish.SlotName(original)).Active)continue;
                if(size==Vector3.one&&!renderer.HasPropertyBlock())continue;
                block??=new MaterialPropertyBlock();
                renderer.GetPropertyBlock(block);
                var s=original.GetTextureScale("_BaseMap");var o=original.GetTextureOffset("_BaseMap");
                block.SetVector("_BaseMap_ST",new Vector4(s.x*Mathf.Abs(size.x),s.y*Mathf.Abs(size.z),o.x,o.y));
                renderer.SetPropertyBlock(block);
            }
        }

        // Surface-only; never overwrite signs, steel, fences, lamps, rail/wire.
        internal static Material ForKitPart(CityRoadKit.Kind kind,string name)
        {
            if(name is not ("Поверхность" or "Бетон" or "Платформа"))return null;
            return kind switch
            {
                CityRoadKit.Kind.Road2 or CityRoadKit.Kind.Road3 or CityRoadKit.Kind.RoadLane or
                CityRoadKit.Kind.Driveway or CityRoadKit.Kind.Sidewalk or CityRoadKit.Kind.Curb or
                CityRoadKit.Kind.Ramp or CityRoadKit.Kind.GravelShoulder or CityRoadKit.Kind.TramBed or
                CityRoadKit.Kind.TramPlatform=>Load("Kit"+kind),
                _=>null
            };
        }
    }
}
