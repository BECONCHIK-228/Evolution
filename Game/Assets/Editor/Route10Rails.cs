using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Panos.City;

namespace Panos.CityEditor
{
    // Bakes data via the exact same graph/Connect mechanism as the manual rail-laying tool.
    // The survey stays in Editor, not in the player. Original tracks never get deleted.
    public static class Route10Rails
    {
        const string Input="Assets/Editor/Route10Data/Route10RailPlan.json";
        const string Output="Assets/Resources/Kemerovo/TramNetwork.asset";
        [Serializable] sealed class Sample { public Vector3 p; public int bed,stage; public TramNetwork.RoadCrossing[] crossings;
            public bool customCurve; public Vector3 from_,to; }
        [Serializable] sealed class Plan { public int route,direction2; public string source; public Sample[] points; }
        [MenuItem("pAnos/Кемерово/Обслуживание/Обновить переезды маршрута №10")]
        public static void ApplyCrossingProfiles()
        {
            var data=JsonUtility.FromJson<Plan>(File.ReadAllText(Input));
            var net=AssetDatabase.LoadAssetAtPath<TramNetwork>(Output);
            if(!net||data?.points==null||data.route!=10)throw new InvalidDataException("Нет полного исходного цикла №10.");
            var route=net.edges.Where(e=>e.route==10).ToArray();
            if(route.Length!=data.points.Length)throw new InvalidDataException("Геометрия маршрута уже изменена; исходные переезды не подменены.");
            for(int i=0;i<route.Length;i++)
                if(Vector3.Distance(net.nodes[route[i].a].point,data.points[i].p)>.003f ||
                   Vector3.Distance(net.nodes[route[i].b].point,data.points[(i+1)%route.Length].p)>.003f)
                    throw new InvalidDataException("Узлы маршрута уже изменены; исходные переезды не подменены.");
            Undo.RecordObject(net,"Переезды маршрута №10");
            for(int i=0;i<route.Length;i++)route[i].crossings=data.points[i].crossings;
            net.InvalidateCaches();EditorUtility.SetDirty(net);AssetDatabase.SaveAssetIfDirty(net);
            Debug.Log($"ROUTE10_CROSSINGS_APPLIED edges={route.Count(e=>e.crossings is {Length:>0})}");
        }
        [MenuItem("pAnos/Кемерово/Обслуживание/Уложить маршрут трамвая №10")]
        public static void Install()
        {
            var data=JsonUtility.FromJson<Plan>(File.ReadAllText(Input));
            if(data?.points==null || data.route!=10 || data.points.Length<150 || data.direction2<=0 || data.direction2>=data.points.Length)throw new InvalidDataException("Нет полного исходного цикла №10.");
            var net=AssetDatabase.LoadAssetAtPath<TramNetwork>(Output);
            if(!net)throw new FileNotFoundException("Трамвайная сеть не найдена",Output);
            if(net.HasRoute(10))
            {
                Debug.Log("Маршрут №10 уже уложен. Существующие ручные изменения сохранены.");
                return;
            }
            // Validate and build in an in-memory copy first: no damaged asset on a failed import.
            var temp=UnityEngine.Object.Instantiate(net);temp.name=net.name;
            try
            {
                var pts=data.points;
                int first=temp.edges.Count, offset=temp.nodes.Count, n=pts.Length;
                foreach(var pt in pts)
                {
                    if(!float.IsFinite(pt.p.sqrMagnitude) || pt.bed<0 || pt.bed>5 || pt.stage<0 || pt.stage>3)throw new InvalidDataException("Некорректная вершина.");
                    temp.AddPoint(pt.p);
                }
                for(int i=0;i<n;i++)
                {
                    int j=(i+1)%n; var p=pts[i].p;var q=pts[j].p;var chord=q-p;float length=chord.magnitude;
                    if(length<.1f || length>50f)throw new InvalidDataException($"Разрыв №10 {i}: {length:F2} м.");
                    var prev=(p-pts[(i+n-1)%n].p).normalized;var next=(pts[(j+1)%n].p-q).normalized;
                    var tangentA=(prev+chord.normalized).normalized;var tangentB=(next+chord.normalized).normalized;
                    if(tangentA.sqrMagnitude<.9f||tangentB.sqrMagnitude<.9f)throw new InvalidDataException("Несогласованная ориентация.");
                    var edge=new TramNetwork.Edge{route=10,authoredStage=pts[i].stage,crossings=pts[i].crossings,bed=(TramNetwork.Bed)pts[i].bed,limit=40};
                    int id=temp.Connect(offset+i,offset+j,edge);edge=temp.edges[id];
                    float Arm(Vector3 dir)=>Mathf.Min(length/3f,.60f/Mathf.Max(.001f,Vector3.Cross(dir,chord.normalized).magnitude));
                    edge.from=pts[i].customCurve?pts[i].from_:tangentA*Arm(tangentA);
                    edge.to=pts[i].customCurve?pts[i].to:-tangentB*Arm(tangentB);
                    if(Vector3.Angle(tangentA,tangentB)>12f)edge.limit=18;
                }
                temp.start=first;
                var run=new TramJourney(temp,first);
                float metres=0;for(int e=first;e<temp.edges.Count;e++)metres+=run.curves[e].Length;
                run.Advance(metres);
                if(run.Current!=first || Mathf.Abs(run.Behind(0).y- (new TramJourney(temp,first)).Behind(0).y)>.02f)throw new InvalidDataException("Цикл не замкнулся.");
                Undo.RecordObject(net,"Маршрут трамвая №10");
                EditorUtility.CopySerialized(temp,net);EditorUtility.SetDirty(net);AssetDatabase.SaveAssetIfDirty(net);
                Debug.Log($"ROUTE10_INSTALL_PASS first={first} reverse={first+data.direction2} edges={n} loop={metres:F1} m; прежние {offset} узлов и {first} рёбер сохранены.");
            }
            finally{UnityEngine.Object.DestroyImmediate(temp);}
        }
    }
}
