using System;
using UnityEngine;
using Panos.City;
using Item=Panos.City.CityYardPlan.Item;
using Tool=Panos.City.CityYardPlan.Tool;
using Line=Panos.City.CityYardPlan.Line;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        public static void CheckYardEditorFootprints()
        {
            void Need(bool condition,string detail){if(!condition)throw new InvalidOperationException("Yard editor: "+detail);}
            var plan=CreateInstance<CityYardPlan>();
            try
            {
                var tile=NewItem(Tool.Tile);tile.width=18;tile.length=23;tile.level=.16f;tile.angle=36;
                var origin=new Vector3(3000,0,3500);tile.points.Add(origin);plan.items.Add(tile);
                Need(PickYardFace(plan,origin+tile.Across*8+tile.Along*10,.03f)==tile,"picker at far rotated tile corner");
                Need(PickYardFace(plan,origin+tile.Across*10,.03f)==null,"picker outside rotated tile");
                var road=NewItem(Tool.Road);road.width=8;road.level=.12f;
                Vector3 p=origin+Vector3.right*100;
                road.points.Add(p);road.points.Add(p+Vector3.right*10);
                var mark=NewItem(Tool.Mark);mark.line=Line.Broken;mark.level=.13f;mark.dash=1;mark.gap=1;
                mark.points.AddRange(road.points);
                plan.items.Add(mark);plan.items.Add(road);
                Need(PickYardFace(plan,p+Vector3.right*.5f,.03f)==mark,"visible stripe takes precedence regardless of insertion order");
                Need(PickYardFace(plan,p+Vector3.right*1.5f,.03f)==road,"space between dashes selects road");
                int bands=0;
                foreach(Line line in Enum.GetValues(typeof(Line)))
                {
                    mark.line=line;int local=0;
                    YardFaces(mark,mark.Route(),mark.level,(a,b,c,d)=>
                    {
                        Need(Vector3.Cross(b-a,d-a).sqrMagnitude>0,"empty preview face");
                        Need(a.y==mark.level,"face elevation");local++;
                    });
                    Need(line switch{Line.Solid=>local==1,Line.Double=>local==2,Line.Broken or Line.Crossing=>local==5,Line.Parking=>local==6,_=>false},"band count "+line+": "+local);
                    bands+=local;
                }
                var bend=NewItem(Tool.Walk);bend.width=2;bend.points.Add(p);bend.points.Add(p+Vector3.right*5);bend.points.Add(p+new Vector3(5,0,6));
                Vector3 previousLeft=default,previousRight=default;int quads=0;
                YardFaces(bend,bend.Route(),bend.level,(a,b,c,d)=>
                {
                    if(quads!=0)Need(Vector3.Distance(a,previousLeft)<.001f&&Vector3.Distance(b,previousRight)<.001f,"bend seam");
                    previousLeft=d;previousRight=c;quads++;
                });
                Need(quads==2,"bend preview");
                Debug.Log($"YARD_EDITOR_FOOTPRINT_PASS bands={bands} broad-tile/top-stripe/stripe-gap/miter");
            }
            finally{DestroyImmediate(plan);}
        }
    }
}
