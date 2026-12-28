using System;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEngine;

namespace Panos.CityEditor
{
    internal static class CityMinersSouthStageEditor
    {
        private const string TogglePath="pAnos/Кемерово/Детализация/Шахтёров — южное продолжение 275 м";
        private static readonly Vector2Int North=new(0,1),South=new(0,0);
        private static readonly Vector3 O=new(667.3954f,0,1398.01343f);
        private static readonly Vector3 F=new(.479626466f,0,.877472765f);
        private static readonly Vector3 R=new(.877472765f,0,-.479626466f);
        private static CityWorld Load()
        {
            var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if(!w)throw new InvalidOperationException("Сначала открой карту Кемерово.");
            return w;
        }
        private static void Show(CityWorld w)
        {
            w.ShowArea(O-F*535,1);w.Rebuild(North);w.Rebuild(South);
        }
        [MenuItem(TogglePath)]
        private static void Toggle()
        {
            EditorPrefs.SetBool(CityChunk.MinersStagePreference,!EditorPrefs.GetBool(CityChunk.MinersStagePreference,true));
            Show(Load());
        }
        [MenuItem(TogglePath,true)]
        private static bool ToggleCheck()
        {
            Menu.SetChecked(TogglePath,EditorPrefs.GetBool(CityChunk.MinersStagePreference,true));return true;
        }
        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров — новое южное продолжение")]
        private static void Focus()
        {
            Show(Load());var scene=SceneView.lastActiveSceneView;
            if(scene){scene.LookAtDirect(O-F*535,Quaternion.Euler(53,208,0),140);scene.Repaint();}
        }
        [MenuItem("pAnos/Кемерово/Проверки/Шахтёров — южное продолжение 275 м")]
        public static void Verify()
        {
            var w=Load();Show(w);Physics.SyncTransforms();
            var n=w.LoadedChunk(North);var s=w.LoadedChunk(South);
            if(!n||!s||!n.MinersSouthStageActive||!s.MinersSouthStageActive||!n.RadugaSouthStageActive||!n.TsimlyanskayaStageActive)
                throw new InvalidOperationException("Детализация не активна на обоих тайлах: проверьте выключатели и исходные профили.");
            int checkedRays=0;
            foreach(var q in new Vector2[]{
                new Vector2(-8.1619173f,400.4300000f), new Vector2(-3.8719173f,400.4300000f), new Vector2(8.9102248f,400.4300000f), new Vector2(13.2002248f,400.4300000f),
                new Vector2(-8.1149406f,412.1300000f), new Vector2(-3.8249406f,412.1300000f), new Vector2(9.2144839f,412.1300000f), new Vector2(13.5044839f,412.1300000f),
                new Vector2(-8.0701952f,423.2700000f), new Vector2(-3.7801952f,423.2700000f), new Vector2(9.5041762f,423.2700000f), new Vector2(13.7941762f,423.2700000f),
                new Vector2(-8.0363076f,431.7100000f), new Vector2(-3.7463076f,431.7100000f), new Vector2(9.4023534f,431.7100000f), new Vector2(13.6923534f,431.7100000f),
                new Vector2(-7.9700567f,448.2100000f), new Vector2(-3.6800567f,448.2100000f), new Vector2(8.6366698f,448.2100000f), new Vector2(12.9266698f,448.2100000f),
                new Vector2(-7.9086760f,461.3000000f), new Vector2(-3.6186760f,461.3000000f), new Vector2(8.0291878f,461.3000000f), new Vector2(12.3191878f,461.3000000f),
                new Vector2(-7.8296795f,477.5100000f), new Vector2(-3.5396795f,477.5100000f), new Vector2(7.3814732f,477.5100000f), new Vector2(11.6714732f,477.5100000f),
                new Vector2(-7.7429380f,495.3100000f), new Vector2(-3.4529380f,495.3100000f), new Vector2(7.4350538f,495.3100000f), new Vector2(11.7250538f,495.3100000f),
                new Vector2(-7.6710613f,515.5300000f), new Vector2(-3.3810613f,515.5300000f), new Vector2(7.4959451f,515.5300000f), new Vector2(11.7859451f,515.5300000f),
                new Vector2(-7.6027312f,539.4700000f), new Vector2(-3.3127312f,539.4700000f), new Vector2(7.5680094f,539.4700000f), new Vector2(11.8580094f,539.4700000f),
                new Vector2(-7.5489805f,558.2900000f), new Vector2(-3.2589805f,558.2900000f), new Vector2(7.4035534f,558.2900000f), new Vector2(11.6935534f,558.2900000f),
                new Vector2(-7.5032266f,574.3100000f), new Vector2(-3.2132266f,574.3100000f), new Vector2(7.2114854f,574.3100000f), new Vector2(11.5014854f,574.3100000f),
                new Vector2(-7.4141749f,589.1300000f), new Vector2(-3.1241749f,589.1300000f), new Vector2(7.3841956f,589.1300000f), new Vector2(11.6741956f,589.1300000f),
                new Vector2(-7.2967658f,608.3700000f), new Vector2(-3.0067658f,608.3700000f), new Vector2(7.6989201f,608.3700000f), new Vector2(11.9889201f,608.3700000f),
                new Vector2(-7.1878641f,631.2300000f), new Vector2(-2.8978641f,631.2300000f), new Vector2(8.0729000f,631.2300000f), new Vector2(12.3629000f,631.2300000f),
                new Vector2(-7.0950471f,652.3900000f), new Vector2(-2.8050471f,652.3900000f), new Vector2(8.0728866f,652.3900000f), new Vector2(12.3628866f,652.3900000f),
                new Vector2(-7.0404890f,674.6900000f), new Vector2(-2.7504890f,674.6900000f), new Vector2(8.0588039f,674.6900000f), new Vector2(12.3488039f,674.6900000f),
                new Vector2(-8.0414309f,430.4343660f), new Vector2(-8.0398244f,430.8343660f), new Vector2(-3.7608260f,428.0945882f), new Vector2(-3.7592201f,428.4945882f),
                new Vector2(9.4419118f,420.8755701f), new Vector2(9.4523133f,421.2755701f), new Vector2(13.6717879f,418.5635204f), new Vector2(13.6821899f,418.9635204f),
                new Vector2(29.1500000f,425.7499928f), new Vector2(29.1500000f,426.7499928f), new Vector2(-26.6500000f,449.9133050f), new Vector2(-26.6500000f,450.9133050f),
                new Vector2(30.1500000f,475.2977848f), new Vector2(30.1500000f,476.2977848f), new Vector2(29.6500000f,579.4945324f), new Vector2(29.6500000f,580.4945324f),
                new Vector2(-22.6500000f,609.8344172f), new Vector2(-22.6500000f,610.8344172f), new Vector2(30.1500000f,631.1367399f), new Vector2(30.1500000f,632.1367399f)
            })
            {
                var point=O-F*q.y+R*q.x;
                var hits=Physics.RaycastAll(point+Vector3.up*3,Vector3.down,4)
                    .Where(h=>h.collider.name=="Дорожное полотно").ToArray();
                if(hits.Length!=1)
                    throw new InvalidOperationException($"На дороге {q.x:0.00}/{q.y:0.00}: {hits.Length} коллайдеров вместо одного.");
                // Resolve the owning tile from collider hierarchy, including
                // its side of the oblique split.
                var chunk=hits[0].collider.GetComponentInParent<CityChunk>();
                if(!chunk||!chunk.TryRoadFace(hits[0],out var owner,out _))
                    throw new InvalidOperationException($"Потерян исходный дорожный ID {q.x:0.00}/{q.y:0.00}.");
                if(Mathf.Abs(hits[0].point.y-.075f)>.0025f)throw new InvalidOperationException("Перепад асфальта.");
                checkedRays++;
            }
            foreach(var chunk in new[]{n,s})
            {
                var root=chunk.transform.Find("Шахтёров — южное продолжение · 275 м");
                if(!root)throw new InvalidOperationException("Не найден слой одного из тайлов.");
                var soil=root.GetComponentsInChildren<MeshCollider>().FirstOrDefault(c=>c.name=="Ручное покрытие");
                if(!soil||!w.IsSoil(soil))throw new InvalidOperationException("Газон не редактируется.");
            }
            // Ramps at both outer ends of verified crossing, no 15cm curb wall.
            foreach(var q in new[]{new Vector2(-9.92f,574.66f),new Vector2(13.96f,575.16f)})
            {
                var p=O-F*q.y+R*q.x;
                var hits=Physics.RaycastAll(p+Vector3.up*2,Vector3.down,3);
                if(hits.Length==0||hits.Max(h=>h.point.y)>.13f)
                    throw new InvalidOperationException($"Зебра: высокий борт у {q}.");
            }
            var names=s.GetComponentsInChildren<MeshFilter>().Select(f=>f.sharedMesh?f.sharedMesh.name:"").ToArray();
            foreach(string prefix in new[]{"tram_rails","pedestrian_X_fence","junction_signals","east_shelter","west_shelter","south_crosswalk","curb_returns"})
                if(!names.Any(nm=>nm.StartsWith(prefix)))throw new InvalidOperationException("Отсутствует модель "+prefix);
            foreach(string prefix in new[]{"east_shelter_Glass","west_shelter_Glass"})
            {
                var glass=s.GetComponentsInChildren<MeshRenderer>().FirstOrDefault(r=>
                    r.GetComponent<MeshFilter>()&&r.GetComponent<MeshFilter>().sharedMesh&&
                    r.GetComponent<MeshFilter>().sharedMesh.name.StartsWith(prefix));
                if(!glass||!glass.sharedMaterial||glass.sharedMaterial.renderQueue<3000||
                    !glass.sharedMaterial.IsKeywordEnabled("_SURFACE_TYPE_TRANSPARENT"))
                    throw new InvalidOperationException("Стеклянный павильон не использует прозрачный материал.");
            }
            Debug.Log($"MINERS_SOUTH_STAGE_PASS: {checkedRays} дорожных лучей, оба тайла, исходные ID, два пониженных борта и редактируемый газон.");
        }
    }
}
