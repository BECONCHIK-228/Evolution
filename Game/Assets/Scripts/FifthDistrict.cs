using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        // Keyed by persistent city IDs. The short numbers refer to the survey plan.
        readonly struct FifthProfile
        {
            public readonly int Site, Floors, Finish;
            public readonly float Height;
            public FifthProfile(int site, int floors, int finish, float height)
                => (Site, Floors, Finish, Height) = (site, floors, finish, height);
        }

        static readonly Dictionary<string,FifthProfile> FifthSites = new()
        {
            ["99072691200"] = new(3, 2, 1, 6.60f), // Институтская улица 28А
            ["99072779264"] = new(4, 4, 14, 12.60f), // проспект Шахтёров 54А
            ["89918311424"] = new(6, 9, 1, 27.00f), // Институтская улица 28
            ["101244472320"] = new(8, 3, 13, 11.50f), // проспект Шахтёров 52
            ["89918291968"] = new(12, 9, 6, 27.00f), // Институтская улица 26
            ["89918248960"] = new(14, 2, 7, 8.00f), // проспект Шахтёров 50
            ["99072739328"] = new(15, 3, 6, 11.00f), // Институтская улица 26А
            ["185284923392"] = new(16, 2, 7, 7.80f), // проспект Шахтёров 50
            ["101244381184"] = new(17, 1, 7, 3.60f), // проспект Шахтёров 50Б
            ["-15956629504"] = new(21, 2, 11, 7.00f), // проспект Шахтёров 48А
            ["99072837632"] = new(23, 3, 14, 10.00f),
            ["-15956628480"] = new(25, 9, 13, 27.00f), // проспект Шахтёров 48А
            ["89612311552"] = new(28, 5, 0, 15.60f), // проспект Шахтёров 48
            ["89612484608"] = new(29, 5, 0, 15.60f), // Институтская улица 24
            ["89612419072"] = new(32, 2, 13, 6.60f), // проспект Шахтёров 46Б
            ["89918264320"] = new(35, 1, 11, 5.20f), // проспект Шахтёров 46А
            ["89918249984"] = new(36, 5, 0, 15.60f), // проспект Шахтёров 46
            ["89612413952"] = new(37, 2, 13, 6.60f), // проспект Шахтёров 46/1
            ["89612340224"] = new(38, 4, 14, 13.00f), // Институтская улица 22
            ["89612274688"] = new(41, 5, 0, 15.60f), // проспект Шахтёров 44А
            ["89612301312"] = new(42, 5, 0, 15.60f), // проспект Шахтёров 44
            ["89612288000"] = new(43, 2, 1, 8.10f), // Институтская улица 20
            ["89612476416"] = new(47, 5, 0, 15.60f), // проспект Шахтёров 42
            ["188390736896"] = new(48, 1, 2, 5.40f), // проспект Шахтёров 42А
            ["89612303360"] = new(50, 5, 0, 15.60f), // Институтская улица 18
            ["89612389376"] = new(51, 5, 0, 15.60f), // проспект Шахтёров 40А
            ["89612370944"] = new(54, 5, 0, 15.60f), // проспект Шахтёров 40
            ["89612347392"] = new(57, 5, 0, 15.60f), // Институтская улица 16А
            ["594795359232"] = new(58, 10, 12, 29.95f), // Институтская улица 16
            ["92042448896"] = new(61, 1, 1, 5.00f),
            ["89612342272"] = new(62, 1, 1, 5.00f), // проспект Шахтёров 38А
            ["89612407808"] = new(63, 9, 1, 27.00f), // Институтская улица 12А
            ["1035174135808"] = new(64, 1, 13, 3.60f),
            ["89612355584"] = new(66, 5, 0, 15.60f), // Институтская улица 12Б
            ["89612285952"] = new(67, 9, 1, 27.00f), // Институтская улица 14
            ["89612372992"] = new(68, 5, 0, 15.60f), // проспект Шахтёров 38
            ["194203521024"] = new(71, 5, 0, 15.60f), // проспект Шахтёров 38Б
            ["89612298240"] = new(72, 5, 5, 15.60f), // Институтская улица 12
            ["99072773120"] = new(10, 12, 1, 35.85f), // Цимлянская улица 13
            ["99072917504"] = new(11, 12, 13, 35.85f), // Цимлянская улица 15
            ["89918214144"] = new(33, 9, 1, 27.00f), // Институтская улица 11
            ["89612306432"] = new(79, 5, 0, 15.60f), // проспект Шахтёров 36
        };

        // One shared original atlas and one renderer per visible LOD. LOD0 keeps every
        // surveyed trim, step and balcony face; LOD1 retains cladding rhythm,
        // signs, window arrangements, dominant volumes and silhouettes. The ordinary
        // collidable city shell and its selection identity stay independent of LOD.
        sealed class FifthSkin
        {
            readonly List<Vector3> vertices = new();
            readonly List<int> indices = new();
            readonly List<Vector2> uv = new();
            readonly FifthSkin far;
            public FifthSkin(bool isFar = false)
            {
                if(!isFar) far = new FifthSkin(true);
            }
            public Vector3 start, along, normal;
            public Vector3 Point(float x,float h,float z) => start + along*x + Vector3.up*h + normal*z;

            public void Triangle(Vector3 a,Vector3 b,Vector3 c,int tile)
            {
                int k=vertices.Count;
                vertices.Add(a); vertices.Add(b); vertices.Add(c);
                indices.Add(k); indices.Add(k+1); indices.Add(k+2);
                Vector2 color=new Vector2(tile%8+.5f,7.5f-tile/8)/8;
                uv.Add(color); uv.Add(color); uv.Add(color);
                far?.Triangle(a,b,c,tile);
            }

            public void Panel(Vector3 a,Vector3 b,Vector3 c,Vector3 d,int tile)
            {
                AddPanel(a,b,c,d,tile);
                far?.AddPanel(a,b,c,d,tile);
            }

            void AddPanel(Vector3 a,Vector3 b,Vector3 c,Vector3 d,int tile)
            {
                int k=vertices.Count;
                vertices.Add(a); vertices.Add(b); vertices.Add(c); vertices.Add(d);
                indices.Add(k); indices.Add(k+1); indices.Add(k+2);
                indices.Add(k); indices.Add(k+2); indices.Add(k+3);
                bool sign=tile>=48;
                float u=sign ? ((tile-48)%2*1024+16) : tile%8*256+16;
                float v=sign ? 1536+(tile-48)/2*128+12 : tile/8*256+16;
                float right=u+(sign?992:224), bottom=v+(sign?104:224);
                uv.Add(new Vector2(u,2048-bottom)/2048);
                uv.Add(new Vector2(u,2048-v)/2048);
                uv.Add(new Vector2(right,2048-v)/2048);
                uv.Add(new Vector2(right,2048-bottom)/2048);
            }

            // Width is centred at x. Small depth faces are retained in LOD0; at
            // distance the same front tile conveys their details, without
            // redrawing centimetre-thick edges. Projecting balconies, columns,
            // canopies, roofs and stair treads still have side/top silhouettes.
            public void Box(float x,float y,float width,float height,float back,float front,int face,int trim=-1,bool inFar=true)
            {
                float l=x-width/2,r=x+width/2,t=y+height;
                var a=Point(l,y,front); var b=Point(l,t,front);
                var c=Point(r,t,front); var d=Point(r,y,front);
                AddPanel(a,b,c,d,face);
                if(inFar) far?.AddPanel(a,b,c,d,face);
                if(trim<0)return;
                var e=Point(l,y,back); var f=Point(l,t,back);
                var g=Point(r,t,back); var h=Point(r,y,back);
                AddPanel(e,f,b,a,trim); AddPanel(d,c,g,h,trim);
                AddPanel(b,f,g,c,trim); AddPanel(e,a,d,h,trim);
                if(back>0)AddPanel(h,g,f,e,trim);
                if(!inFar || far==null) return;
                float depth=front-back;
                if(depth > .26f || back>.3f)
                {
                    far.AddPanel(e,f,b,a,trim);
                    far.AddPanel(d,c,g,h,trim);
                }
                // Long awnings and slabs need the visible upper and lower
                // surfaces. In the repeated rail/glass balcony stack these
                // hidden junction faces don't need a second distant draw.
                if(depth>.26f && (height<.24f || width>=3.9f || back>.35f))
                {
                    far.AddPanel(b,f,g,c,trim);
                    far.AddPanel(e,a,d,h,trim);
                }
                // Free-standing columns keep their fourth silhouette face.
                if(back>.3f && depth>.1f && height>.3f)
                    far.AddPanel(h,g,f,e,trim);
            }

            // Keep the patterned panel lines/brick courses at their original
            // physical scale. Plain plaster's tile is noise; when it projects
            // to a few pixels, one uniformly coloured strip is sufficient.
            // Every near bay remains the original panel.
            public void DistantCladding(int[,] tiles,int bays,int floors,float bay,float storey)
            {
                if(far==null) return;
                var emitted=new bool[bays,floors];
                bool Pattern(int tile) => tile is 34 or 37 or 43 or 44 or 46;
                for(int j=0;j<bays;j++)
                    for(int i=0;i<floors;i++)
                    {
                        if(emitted[j,i])continue;
                        int color=tiles[j,i], endX=j+1, endY=i+1;
                        if(!Pattern(color))
                        {
                            while(endX<bays && !emitted[endX,i] && tiles[endX,i]==color)endX++;
                            bool more=true;
                            while(endY<floors && more)
                            {
                                for(int k=j;k<endX;k++)
                                    if(emitted[k,endY] || tiles[k,endY]!=color){more=false;break;}
                                if(more)endY++;
                            }
                        }
                        for(int k=j;k<endX;k++)for(int f=i;f<endY;f++)emitted[k,f]=true;
                        float x=j*bay,u=endX*bay,y=.45f+i*storey,h=.45f+endY*storey;
                        far.AddPanel(Point(x,y,.037f),Point(x,h,.037f),Point(u,h,.037f),Point(u,y,.037f),color);
                    }
            }

            Mesh ToMesh(CityChunk owner,string name)
            {
                var mesh=new Mesh {name=name, indexFormat=vertices.Count>65535 ? IndexFormat.UInt32 : IndexFormat.UInt16};
                mesh.SetVertices(vertices); mesh.SetTriangles(indices,0); mesh.SetUVs(0,uv);
                mesh.RecalculateNormals();
                owner.ownedMeshes.Add(mesh);
                return mesh;
            }

            public void Publish(CityChunk owner,string id)
            {
                if(vertices.Count==0)return;
                var mesh=ToMesh(owner,"5 мкр. "+id);
                var go=new GameObject(mesh.name){hideFlags=HideFlags.DontSave | HideFlags.NotEditable};
                go.transform.SetParent(owner.transform,false);
                go.AddComponent<MeshFilter>().sharedMesh=mesh;
                var renderer=go.AddComponent<MeshRenderer>();
                renderer.sharedMaterial=Resources.Load<Material>("Kemerovo/FifthAtlas");
                var farMesh=far.ToMesh(owner,"Дальний фасад "+id);
                var farGo=new GameObject(farMesh.name){hideFlags=HideFlags.DontSave | HideFlags.NotEditable};
                farGo.transform.SetParent(go.transform,false);
                farGo.AddComponent<MeshFilter>().sharedMesh=farMesh;
                var distant=farGo.AddComponent<MeshRenderer>();
                distant.sharedMaterial=renderer.sharedMaterial;
                var lod=go.AddComponent<LODGroup>();
                lod.SetLODs(new[]{new LOD(.115f,new Renderer[]{renderer}),
                                 new LOD(.018f,new Renderer[]{distant})});
                lod.RecalculateBounds();
                lod.size=Mathf.Clamp(lod.size,24,55);
            }
        }

        void FifthFacade(House house,FifthProfile profile,Vector3 origin,Quaternion rotation,bool collision)
        {
            var skin=new FifthSkin();
            int site=profile.Site, floors=profile.Floors, color=profile.Finish;
            bool residential=floors>=5;
            float height=house.Height, storey=(height-.45f)/floors;
            Vector2[] ring=house.Rings[0];
            for(int edge=0;edge<ring.Length;edge++)
            {
                Vector3 At(int n)
                {
                    Vector2 p=ring[n%ring.Length];
                    return origin+rotation*new Vector3(p.x,0,p.y);
                }
                skin.start=At(edge);
                Vector3 axis=At(edge+1)-skin.start;
                float length=axis.magnitude, mid=length*.5f;
                if(length<.1f) continue;
                skin.along=axis/length;
                skin.normal=Vector3.Cross(Vector3.up,skin.along);
                int sign=(site,edge) switch
                {
                    (15,1)=>55,(14,1)=>48,(23,2)=>49,(43,6)=>50,(48,2)=>51,(61,2)=>53,(35,3)=>54,_=>-1
                };
                int plinth=site is 28 or 50 or 14 ? 4 : 3;
                skin.Box(mid,0,length,.48f,0,.065f,plinth,plinth);
                skin.Box(mid,height-.15f,length,.16f,-.21f,.14f,10,10);
                if(length<2)continue;
                int bays=Mathf.Max(1,Mathf.RoundToInt(length/(residential?3.25f:3.8f)));
                float bay=length/bays;
                bool end=residential && length<17;
                bool avenue=site is 28 or 42 or 54 or 68 && edge==(site==68?2:3);
                bool commercial=site is 35 or 48 or 61 or 62;
                bool school=site is 8 or 43;
                bool entry=sign>=0 || residential && !end && !avenue &&
                    (site switch {6=>edge is 3 or 4,12 or 29 or 41 or 50 or 51 or 67=>edge==3,
                    36 or 47 or 72=>edge==2,68 or 58=>edge==0,25=>edge is 0 or 1 or 14,_=>edge==1});
                int sections=entry?Mathf.Max(1,Mathf.RoundToInt(length/22)):1;
                if(sign>=0)sections=1;
                int span=Mathf.Max(1,bays/sections);
                var wallTiles=new int[bays,floors];
                for(int j=0;j<bays;j++)
                {
                    float x=(j+.5f)*bay;
                    bool entrance=entry && (sign>=0 ? Mathf.Abs(x-(site==14?length-4:mid))<(site is 43 or 15?5:3) :
                        j%span==span/2 && j/span<sections);
                    for(int i=0;i<floors;i++)
                    {
                        float y=.45f+i*storey;
                        int seed=(i*17+j*7+site+edge*3)%11;
                        int tint=site==14 && i==0?4:site==38 && j%5==2?5:color;
                        wallTiles[j,i]=32+tint;
                        skin.Box(x,y,bay,storey,0,.037f,32+tint,inFar:false);
                        if((site==35 && edge==3) || end || i==0 && entrance || commercial && sign<0 && j%4!=1) continue;
                        bool balcony=residential && i>0 && j>0 && j<bays-1 && j%span!=span/2 &&
                            (site is 58 or 67 ? j%4<2 : j%4==1);
                        if(balcony)
                        {
                            int rail=site is 58 or 67 ? 2 : seed<2?11:seed==3?12:2;
                            skin.Box(x,y,bay*.94f,1.02f,.04f,1.03f,rail,rail);
                            if(seed!=1 || floors>5)
                                skin.Box(x,y+1.02f,bay*.94f,storey-1.11f,.045f,1,24+seed%8,1);
                            else skin.Box(x,y+1,1.65f,1.45f,0,.08f,16+seed%4);
                            skin.Box(x,y+storey-.09f,bay*.96f,.09f,0,1.06f,3,3);
                        }
                        else
                        {
                            float w=bay*(school?.92f:commercial?.84f:seed%3==0?.62f:.49f);
                            skin.Box(x,y+(commercial?.36f:.55f),w,storey*(commercial?.49f:school?.59f:.51f),
                                0,.086f,(school||commercial?24:16)+seed%8);
                            skin.Box(x,y+(commercial?.31f:.5f),w+.1f,.055f,0,.18f,2);
                        }
                    }
                    if(entrance && sign<0)
                        FifthDoor(skin,x,1.45f,.18f,10,collision,house.Id);
                }
                skin.DistantCladding(wallTiles,bays,floors,bay,storey);
                if(sign>=0)
                {
                    float w=Mathf.Min(length*.8f,site==43?10:site==15?9:5.6f);
                    float x=site==14?length-4:site==35?7:mid;
                    float rise=site is 43 or 15?.9f:site==14?.36f:.12f;
                    FifthDoor(skin,x,w,rise,site==48?8:site==43?4:site==15?2:10,collision,house.Id);
                    float y=site is 43 or 15?4.05f:3.36f;
                    skin.Box(x,y,w,site==43?.55f:.85f,0,1.95f,sign,site==48?2:11);
                    if(site==48)skin.Box(x+8,y,7,.85f,0,.18f,52,8);
                }
                if(site==8 && edge==0)
                    FifthDoor(skin,length*.47f,3.8f,.45f,10,collision,house.Id);
                if(site==35 && edge==3)
                {
                    // Recessed arch on the right wing and a pair of triangular lights.
                    float cx=length-5;
                    for(int k=0;k<24;k++)
                    {
                        float dx=(k-11.5f)*.24f;
                        skin.Box(cx+dx,.48f,.24f,Mathf.Sqrt(8.4f-dx*dx),0,.11f,k==12?2:10);
                    }
                    for(int k=0;k<2;k++)
                    {
                        float p=1.6f+k*2.7f;
                        skin.Triangle(skin.Point(p-.94f,1.38f,.09f),skin.Point(p,2.52f,.09f),skin.Point(p+.94f,1.38f,.09f),3);
                    }
                    FifthTower(skin,collision);
                }
                if(site==15 && length>10)
                    for(int k=1;k<bays;k++)
                        if(sign<0 || Mathf.Abs(k*bay-mid)>5) skin.Box(k*bay,.48f,.34f,height-.62f,0,.43f,13,6);
                if(site==48 || site==35)
                    skin.Box(mid,4.35f,length,.55f,0,.16f,8,8);
                if(avenue && site is 28 or 42)
                    for(float x=10;x<length-5;x+=28)
                        FifthDoor(skin,x,2.4f,.72f,site==42?15:4,collision,house.Id);
            }
            skin.Publish(this,house.Id);
        }

        // Northern volume of 46A, set back from the single-storey storefront.
        void FifthTower(FifthSkin skin,bool collision)
        {
            Vector3 side=skin.along, outward=skin.normal;
            Vector3 centre=skin.Point(5.2f,0,-12);
            const float width=11, depth=10, roof=15.4f;
            for(int i=0;i<4;i++)
            {
                skin.normal=i switch {0=>outward,1=>side,2=>-outward,_=>-side};
                skin.along=Vector3.Cross(skin.normal,Vector3.up);
                float span=i%2==0?width:depth;
                skin.start=centre+skin.normal*(i%2==0?depth:width)*.5f;
                for(int f=0;f<3;f++)
                {
                    float y=5.2f+3.4f*f;
                    for(int j=-1;j<=1;j++)
                    {
                        float x=j*span/3;
                        skin.Box(x,y,span/3,3.4f,0,0,43);
                        if(j==0 || i!=0 || f==2)skin.Box(x,y+1,1.3f,1.42f,0,.06f,17);
                        else
                        {
                            var tip=skin.Point(x,y+1.94f,.065f);
                            skin.Triangle(skin.Point(x-.62f,y+1,.065f),tip,skin.Point(x+.62f,y+1,.065f),3);
                        }
                    }
                }
                skin.Box(0,13.65f,span,.94f,0,.13f,8,8);
                skin.Box(span/2-.54f,5.2f,1.08f,8.5f,0,.14f,8,8);
                skin.Box(0,roof-.1f,span,.12f,-.1f,.14f,10,10);
            }
            var a=centre+Vector3.up*roof-side*width/2+outward*depth/2;
            skin.Panel(a,a-outward*depth,a-outward*depth+side*width,a+side*width,10);
            skin.along=side;
            skin.normal=outward;
            if(!collision)return;
            var tower=new GameObject("Шахтёров 46А • верхний корпус"){hideFlags=HideFlags.DontSave | HideFlags.NotEditable};
            tower.transform.SetParent(transform,false);
            tower.transform.SetLocalPositionAndRotation(centre+Vector3.up*10.3f,Quaternion.LookRotation(outward));
            tower.AddComponent<BoxCollider>().size=new Vector3(width,10.2f,depth);
        }

        void FifthDoor(FifthSkin skin,float x,float width,float rise,int trim,bool collision,string id)
        {
            float door=Mathf.Min(width*.8f,3.8f);
            skin.Box(x,rise,door,2.24f,0,.19f,10,trim);
            skin.Box(x,rise+.62f,door*.87f,1.48f,0,.21f,21);
            skin.Box(x,rise+.02f,.06f,2.2f,0,.23f,2);
            float canopy=width>4?(rise>.8f?3.9f:3.2f):rise+2.35f;
            skin.Box(x,canopy,width,.18f,0,1.74f,trim,trim);
            int steps=Mathf.CeilToInt(rise/.16f);
            for(int i=0;i<steps;i++)
            {
                float depth=1.85f+.32f*i, h=rise*(steps-i)/steps;
                float back=i==0?0:depth-.32f;
                skin.Box(x,0,width,h,back,depth,width>8?14:1,1);
                if(collision)Solid(x,h/2,(depth+back)*.5f,width,h,depth-back);
            }
            if(rise>.5f)
            {
                foreach(int side in new[]{-1,1})
                {
                    float p=x+side*(width*.5f-.09f);
                    for(int i=0;i<steps;i++)
                    {
                        float depth=1.69f+.32f*i, h=rise*(steps-i)/steps;
                        if(i==0 || i==steps-1)skin.Box(p,h,.058f,.88f,depth-.03f,depth+.03f,10,10);
                        skin.Box(p,h+.83f,.07f,.06f,depth-.17f,depth+.17f,10,10);
                        if(i>0)skin.Box(p,h+.83f,.07f,rise/steps,depth-.18f,depth-.11f,10,10);
                    }
                }
            }
            if(width>4)
                foreach(int side in new[]{-1,1})
                {
                    float p=x+side*(width*.5f-.25f);
                    skin.Box(p,rise,.32f,canopy-rise,1.32f,1.66f,trim,trim);
                    if(collision)Solid(p,canopy/2,1.49f,.32f,canopy,.34f);
                }
            void Solid(float p,float y,float z,float w,float h,float depth)
            {
                var go=new GameObject("Вход "+id){hideFlags=HideFlags.DontSave | HideFlags.NotEditable};
                go.transform.SetParent(transform,false);
                go.transform.SetLocalPositionAndRotation(skin.Point(p,y,z),Quaternion.LookRotation(skin.normal));
                go.AddComponent<BoxCollider>().size=new Vector3(w,h,depth);
            }
        }
    }
}
