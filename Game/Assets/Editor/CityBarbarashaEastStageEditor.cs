using System;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Panos.City;

namespace Panos.CityEditor
{
    internal static class CityBarbarashaEastStageEditor
    {
        private const string TogglePath="pAnos/Кемерово/Детализация/Барбараша — к кардиоцентру · 183 м";
        private static readonly Vector2Int Cell=new(0,1);
        private static readonly Vector3 O=new(667.3954f,0,1398.01343f),F=new(.479626466f,0,.877472765f),R=new(.877472765f,0,-.479626466f);
        private static Vector3 P(float x,float t)=>O+R*x-F*t;
        private static CityWorld Load()
        {
            var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if(!w)throw new InvalidOperationException("Сначала открой карту Кемерово.");
            w.ShowArea(P(151,269),1);w.Rebuild(Cell);return w;
        }
        [MenuItem(TogglePath)]private static void Toggle(){EditorPrefs.SetBool(CityChunk.BarbarashaEastPreference,!EditorPrefs.GetBool(CityChunk.BarbarashaEastPreference,true));Load();}
        [MenuItem(TogglePath,true)]private static bool Check(){Menu.SetChecked(TogglePath,EditorPrefs.GetBool(CityChunk.BarbarashaEastPreference,true));return true;}
        [MenuItem("pAnos/Кемерово/Переходы по карте/Барбараша — в сторону кардиоцентра")]
        public static void Focus(){Load();var s=SceneView.lastActiveSceneView;if(s){s.LookAtDirect(P(147,268),Quaternion.Euler(49,120,0),94);s.Repaint();}}
        [MenuItem("pAnos/Кемерово/Проверки/Барбараша — восточный участок")]
        public static void Verify()
        {
            var w=Load();Physics.SyncTransforms();var chunk=w.LoadedChunk(Cell);
            if(!chunk||!chunk.TsimlyanskayaStageActive||!chunk.BarbarashaEastActive)throw new InvalidOperationException("Детализация отключена или карта отредактирована; исходные дороги сохранены.");
            var root=chunk.transform.Find(CityChunk.BarbarashaEastRoot);
            if(!root)throw new InvalidOperationException("Отсутствует активный слой.");
            int count=0;
            void Road(float x,float t,string expected=null)
            {
                var h=Physics.RaycastAll(P(x,t)+Vector3.up*3,Vector3.down,4).Where(v=>v.collider.name=="Дорожное полотно").ToArray();
                if(h.Length!=1||Mathf.Abs(h[0].point.y-.075f)>.0025f)throw new InvalidOperationException($"Разрыв/наложение полотна: {x:0.00}/{t:0.00} ({h.Length}).");
                if(!chunk.TryRoadFace(h[0],out var owner,out _)||owner==null||expected!=null&&owner.Id!=expected)throw new InvalidOperationException("Не сохранён исходный ID на "+x+"/"+t);
                count++;
            }
            foreach(var k in new[]{new Vector2(54.50f,266.56f),new Vector2(55.48f,266.54f),new Vector2(61.72f,266.46f),new Vector2(73.48f,266.30f),new Vector2(90.34f,266.06f),new Vector2(149.9f,265.37f),new Vector2(182.4f,264.90f),new Vector2(223.4f,265.69f),new Vector2(235.8f,267.52f),new Vector2(245.75f,270.32f),new Vector2(249.68f,271.42f)})
            {
                Road(k.x,k.y-2.61f);Road(k.x,k.y+2.42f);
            }
            Road(54.52f,260.06f);Road(55.48f,260.03f);Road(88.1f,258.9f);
            Road(54.6f,280.8f);Road(55.6f,280.81f);Road(71.89f,280.32f);
            // At a southern driveway, two embedded rails run through accessible asphalt, not raised ballast/curbs.
            Road(140.45f,273.86f);Road(209.32f,273.07f);Road(86.49f,274.48f);
            var names=root.GetComponentsInChildren<MeshFilter>().Select(x=>x.sharedMesh.name).ToArray();
            foreach(string prefix in new[]{"single_tram_railheads","tactile_warning_tiles","curb_fronts","pedestrian_X","pedestrian_zebra","gutter_grate","joint_contact_lamp","continuous_footpaths","precast_tram_sleepers"})
                if(!names.Any(n=>n.StartsWith(prefix)))throw new InvalidOperationException("Не найдена модель: "+prefix);
            var soil=root.GetComponentsInChildren<MeshCollider>().FirstOrDefault(c=>c.name=="Ручное покрытие");if(!soil||!w.IsSoil(soil))throw new InvalidOperationException("Потеряно редактирование газона.");
            Debug.Log($"BARBARASHA_EAST_STAGE_PASS: {count} проверок покрытия; обе стороны, исходные ID, стык старой горловины и 3 проезда через путь. {names.Length} групп.");
        }
    }
}
