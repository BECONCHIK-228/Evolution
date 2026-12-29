// Physical regressions for the Bor bus boarding shoulder and Kemdor accessible island.
using System;
using System.Linq;
using UnityEditor.SceneManagement;
using UnityEngine;
using Panos.City;
namespace Panos.CityEditor
{
    public static class TramManualStopFitQA
    {
        public static void Check()
        {
            if(!Application.isBatchMode)throw new InvalidOperationException("Run only in an isolated batch editor");
            EditorSceneManager.OpenScene(CityProject.ScenePath);
            var world=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if(!world)throw new InvalidOperationException("Missing CityWorld");
            var probes=new (string kind,Vector3 pos)[]{
                ("traffic", new Vector3(-1310.0811f,0.0750f,-1050.9529f)),
                ("traffic", new Vector3(-1308.9031f,0.0750f,-1051.8405f)),
                ("traffic", new Vector3(-1306.0679f,0.0750f,-1053.9769f)),
                ("traffic", new Vector3(-1304.8101f,0.0750f,-1054.9248f)),
                ("shoulder", new Vector3(-1304.4507f,0.0430f,-1055.1956f)),
                ("shoulder", new Vector3(-1303.8916f,0.0430f,-1055.6169f)),
                ("shoulder", new Vector3(-1303.4364f,0.0430f,-1055.9599f)),
                ("traffic", new Vector3(-1307.9748f,0.0750f,-1048.1576f)),
                ("traffic", new Vector3(-1306.7968f,0.0750f,-1049.0453f)),
                ("traffic", new Vector3(-1303.9616f,0.0750f,-1051.1817f)),
                ("traffic", new Vector3(-1302.7038f,0.0750f,-1052.1295f)),
                ("shoulder", new Vector3(-1302.3444f,0.1252f,-1052.4003f)),
                ("shoulder", new Vector3(-1301.7853f,0.1252f,-1052.8216f)),
                ("shoulder", new Vector3(-1301.3301f,0.1252f,-1053.1646f)),
                ("traffic", new Vector3(-1305.2667f,0.0750f,-1044.5637f)),
                ("traffic", new Vector3(-1304.0887f,0.0750f,-1045.4514f)),
                ("traffic", new Vector3(-1301.2535f,0.0750f,-1047.5878f)),
                ("traffic", new Vector3(-1299.9957f,0.0750f,-1048.5356f)),
                ("shoulder", new Vector3(-1299.6363f,0.1800f,-1048.8064f)),
                ("shoulder", new Vector3(-1299.0772f,0.1800f,-1049.2277f)),
                ("shoulder", new Vector3(-1298.6220f,0.1800f,-1049.5707f)),
                ("traffic", new Vector3(-1302.8595f,0.0750f,-1041.3692f)),
                ("traffic", new Vector3(-1301.6815f,0.0750f,-1042.2568f)),
                ("traffic", new Vector3(-1298.8463f,0.0750f,-1044.3932f)),
                ("traffic", new Vector3(-1297.5884f,0.0750f,-1045.3411f)),
                ("shoulder", new Vector3(-1297.2291f,0.1800f,-1045.6119f)),
                ("shoulder", new Vector3(-1296.6700f,0.1800f,-1046.0331f)),
                ("shoulder", new Vector3(-1296.2148f,0.1800f,-1046.3762f)),
                ("traffic", new Vector3(-1300.4523f,0.0750f,-1038.1746f)),
                ("traffic", new Vector3(-1299.2743f,0.0750f,-1039.0622f)),
                ("traffic", new Vector3(-1296.4391f,0.0750f,-1041.1986f)),
                ("traffic", new Vector3(-1295.1812f,0.0750f,-1042.1465f)),
                ("shoulder", new Vector3(-1294.8218f,0.1800f,-1042.4173f)),
                ("shoulder", new Vector3(-1294.2628f,0.1800f,-1042.8386f)),
                ("shoulder", new Vector3(-1293.8076f,0.1800f,-1043.1816f)),
                ("traffic", new Vector3(-1298.0451f,0.0750f,-1034.9800f)),
                ("traffic", new Vector3(-1296.8671f,0.0750f,-1035.8677f)),
                ("traffic", new Vector3(-1294.0319f,0.0750f,-1038.0041f)),
                ("traffic", new Vector3(-1292.7740f,0.0750f,-1038.9519f)),
                ("shoulder", new Vector3(-1292.4146f,0.1800f,-1039.2227f)),
                ("shoulder", new Vector3(-1291.8556f,0.1800f,-1039.6440f)),
                ("shoulder", new Vector3(-1291.4003f,0.1800f,-1039.9870f)),
                ("traffic", new Vector3(-1296.2397f,0.0750f,-1032.5841f)),
                ("traffic", new Vector3(-1295.0617f,0.0750f,-1033.4717f)),
                ("traffic", new Vector3(-1292.2265f,0.0750f,-1035.6081f)),
                ("traffic", new Vector3(-1290.9686f,0.0750f,-1036.5560f)),
                ("shoulder", new Vector3(-1290.6092f,0.1800f,-1036.8268f)),
                ("shoulder", new Vector3(-1290.0502f,0.1800f,-1037.2480f)),
                ("shoulder", new Vector3(-1289.5949f,0.1800f,-1037.5911f)),
                ("traffic", new Vector3(-1294.8856f,0.0750f,-1030.7871f)),
                ("traffic", new Vector3(-1293.7076f,0.0750f,-1031.6748f)),
                ("traffic", new Vector3(-1290.8724f,0.0750f,-1033.8112f)),
                ("traffic", new Vector3(-1289.6145f,0.0750f,-1034.7590f)),
                ("shoulder", new Vector3(-1289.2552f,0.1115f,-1035.0298f)),
                ("shoulder", new Vector3(-1288.6961f,0.1115f,-1035.4511f)),
                ("shoulder", new Vector3(-1288.2409f,0.1115f,-1035.7941f)),
                ("ramp", new Vector3(-2808.1975f,0.1685f,-4262.2294f)),
                ("ramp", new Vector3(-2807.4975f,0.1685f,-4262.2194f)),
                ("ramp", new Vector3(-2808.2080f,0.1197f,-4261.4945f)),
                ("ramp", new Vector3(-2807.5081f,0.1197f,-4261.4845f)),
                ("ramp", new Vector3(-2808.2191f,0.0681f,-4260.7176f)),
                ("ramp", new Vector3(-2807.5192f,0.0681f,-4260.7076f)),
                ("ramp", new Vector3(-2808.2239f,0.0458f,-4260.3816f)),
                ("ramp", new Vector3(-2807.5240f,0.0458f,-4260.3716f)),
                ("ramp", new Vector3(-2807.2911f,0.1685f,-4276.6380f)),
                ("ramp", new Vector3(-2807.9911f,0.1685f,-4276.6480f)),
                ("ramp", new Vector3(-2807.2806f,0.1197f,-4277.3729f)),
                ("ramp", new Vector3(-2807.9805f,0.1197f,-4277.3829f)),
                ("ramp", new Vector3(-2807.2695f,0.0681f,-4278.1498f)),
                ("ramp", new Vector3(-2807.9694f,0.0681f,-4278.1598f)),
                ("ramp", new Vector3(-2807.2647f,0.0458f,-4278.4858f)),
                ("ramp", new Vector3(-2807.9646f,0.0458f,-4278.4958f)),
                ("platform", new Vector3(-2807.8409f,0.1824f,-4262.6844f)),
                ("platform", new Vector3(-2807.7486f,0.1824f,-4269.1337f)),
                ("platform", new Vector3(-2807.6512f,0.1824f,-4275.9330f)),
            };
            var errors=new System.Collections.Generic.List<string>();
            foreach(var group in probes.GroupBy(p=>world.CellAt(p.pos)))
            {
                world.ShowArea(group.First().pos,1);Physics.SyncTransforms();
                foreach(var test in group)
                {
                    var q=test.pos;
                    var hits=Physics.RaycastAll(new Vector3(q.x,1.3f,q.z),Vector3.down,2f);
                    bool Road(RaycastHit h)=>h.collider.name=="Дорожное полотно"||h.collider.name=="Road"||h.collider.name.StartsWith("Асфальт",StringComparison.Ordinal);
                    bool Surface(RaycastHit h)
                    {
                        if(Mathf.Abs(h.point.y-q.y)>.020f)return false;
                        if(test.kind=="traffic")return Road(h);
                        if(test.kind=="shoulder")return h.collider.name=="Тротуары и дорожки";
                        if(test.kind=="platform")return h.collider.name=="Платформа";
                        return h.collider.name=="Поверхность";
                    }
                    if(!hits.Any(Surface)||(test.kind=="shoulder"&&hits.Any(Road)))
                        errors.Add(test.kind+" "+q.ToString("F3")+" "+string.Join(",",hits.Select(h=>h.collider.name+"@"+h.point.y.ToString("F3"))));
                }
            }
            Debug.Log($"TRAM_STOP_FIT physicalProbes={probes.Length} violations={errors.Count}");
            if(errors.Count!=0)throw new InvalidOperationException(string.Join("; ",errors.Take(10)));
        }
    }
}
