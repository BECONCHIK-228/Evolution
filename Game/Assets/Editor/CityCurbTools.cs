using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Profile= Panos.City.CityOverrides.RoadProfile;
using Spec= Panos.City.CityOverrides.CurbSpec;
using Style= Panos.City.CityOverrides.CurbStyle;
using Range= Panos.City.CityOverrides.CurbRange;
using Panos.City;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        static readonly string[] CurbNames={"Как раньше", "Без бордюра", "Бетон · прямой", "Бетон · с фаской", "Пониженный / вровень", "Серый камень", "Красный камень"};
        static Spec CurbFields(string label,Spec spec,bool local)
        {
            var names=(string[])CurbNames.Clone();
            if(local)names[0]="Как на всём участке";
            var style=(Style)EditorGUILayout.Popup(label,Mathf.Clamp((int)spec.style,0,names.Length-1),names);
            if(style!=spec.style)spec=Spec.Preset(style);
            if(style!=Style.Default&&style!=Style.None)
            {
                var safe=spec.Safe();
                using(new EditorGUI.IndentLevelScope())
                {
                    spec.width=RoadNumber("Ширина, м",safe.width,.06f,.60f);
                    spec.height=RoadNumber("Высота над дорогой, м",safe.height,0,.35f);
                }
            }
            return spec;
        }
        static void CurbSettings(Profile next,bool editing,float length,float from,float to)
        {
            using var box=new EditorGUILayout.VerticalScope(EditorStyles.helpBox);
            GUILayout.Label("Бордюры · профиль и размеры",EditorStyles.boldLabel);
            GUILayout.Label("Лево / право — по направлению от первой точки дороги. «Как раньше» оставляет обычное оформление, «Без бордюра» отключает выбранную сторону.",EditorStyles.wordWrappedMiniLabel);
            next.leftCurb=CurbFields("Левый",next.leftCurb,false);
            next.rightCurb=CurbFields("Правый",next.rightCurb,false);
            if(!editing||length<.1f)return;
            GUILayout.Space(4);
            GUILayout.Label("Локальные участки",EditorStyles.boldLabel);
            GUILayout.Label("Укажи начало и конец в метрах вдоль оси. Новый участок начинается от выбранной точки; последняя запись важнее при наложении.",EditorStyles.wordWrappedMiniLabel);
            var ranges=new List<Range>(next.curbRanges??Array.Empty<Range>());
            int remove=-1;
            for(int i=0;i<ranges.Count;i++)
            {
                using var item=new EditorGUILayout.VerticalScope(EditorStyles.helpBox);
                var r=ranges[i];
                using(new EditorGUILayout.HorizontalScope())
                {
                    GUILayout.Label($"Участок {i+1}",EditorStyles.boldLabel);
                    if(GUILayout.Button("Удалить",GUILayout.Width(76)))remove=i;
                }
                float a=RoadNumber("От начала, м",r.from*length,0,Mathf.Max(0,length-.10f));
                float b=RoadNumber("Конец, м",r.to*length,Mathf.Min(length,a+.10f),length);
                r.from=a/length;r.to=Mathf.Max(a+.10f,b)/length;
                r.left=CurbFields("Левый на участке",r.left,true);
                r.right=CurbFields("Правый на участке",r.right,true);
                ranges[i]=r;
            }
            if(remove>=0){ranges.RemoveAt(remove);GUI.changed=true;}
            if(GUILayout.Button("Добавить локальный участок"))
            {
                float a=Mathf.Clamp(from,0,Mathf.Max(0,1-.10f/length));
                ranges.Add(new Range{from=a,to=Mathf.Clamp(to,a+.10f/length,1),
                    left=Spec.Preset(Style.Concrete),right=default});
                GUI.changed=true;
            }
            next.curbRanges=ranges.Count==0?null:ranges.ToArray();
        }
        static (float length,float from,float to) CurbSelection(CityChunk.Road road,int node)
        {
            var path=road.Route;float total=0;
            for(int i=1;i<path.Length;i++)total+=Vector3.Distance(path[i-1],path[i]);
            float ArcAt(Vector3 p)
            {
                float best=float.PositiveInfinity,at=0,answer=0;
                for(int i=1;i<path.Length;i++)
                {
                    var d=path[i]-path[i-1];float n=d.magnitude;
                    if(n<.0001f)continue;
                    float t=Mathf.Clamp01(Vector3.Dot(p-path[i-1],d)/d.sqrMagnitude);
                    float dist=(p-path[i-1]-t*d).sqrMagnitude;
                    if(dist<best){best=dist;answer=at+t*n;}
                    at+=n;
                }
                return answer/Mathf.Max(.001f,total);
            }
            if(node<0||node>=road.Points.Length-1)return(total,.25f,.50f);
            float a=ArcAt(road.Points[node]),b=ArcAt(road.Points[node+1]);
            return(total,Mathf.Min(a,b),Mathf.Max(a,b));
        }
    }
}
