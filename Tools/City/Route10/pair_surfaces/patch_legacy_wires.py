#!/usr/bin/env python3
'''Exact ownership transfer of longitudinal conductors only. Existing author support structures,
road materials, rails, switches, signals and crossing geometry are unchanged.'''
from pathlib import Path
import argparse

def patch_helper(s):
 marker='        private const float LogovoeDash = 3f, LogovoePeriod = 9f;';assert s.count(marker)==1
 return s.replace(marker,marker+'''

        // Replace only a longitudinal author wire when a current route-10 native
        // conductor of the same original renderer mode actually occupies its corridor.
        // Exact presence, tangent and 4m horizontal bounds retain unrelated wires and fallbacks.
        private bool Route10NativeConductorReplaces(int mode,Transform root,Vector3 a,Vector3 b)
        {
            var net=Resources.Load<TramNetwork>(TramNetwork.Resource);
            if(!net||!net.HasRoute(TramNetwork.KemerovoRoute))return false;
            var world=root.TransformPoint((a+b)*.5f);var tangent=root.TransformDirection(b-a);
            Vector2 p=new(world.x,world.z),dir=new(tangent.x,tangent.z);dir=dir.normalized;
            if(dir.sqrMagnitude<.5f)return false;
            var cell=new Vector2Int(Mathf.FloorToInt(world.x/CityData.CellSize),Mathf.FloorToInt(world.z/CityData.CellSize));
            // The authored old segment can straddle the tile seam while its native replacement belongs
            // to a neighbouring tile. Never choose another mode or a crossed branch.
            for(int x=cell.x-1;x<=cell.x+1;x++)for(int z=cell.y-1;z<=cell.y+1;z++)
            {
                if(!TryRoute10ContactTile(new Vector2Int(x,z),out var t)||t.lines==null)continue;
                foreach(var row in t.lines)
                {
                    if(row.legacy!=mode)continue;
                    Vector2 u=new(row.a.x,row.a.z),v=new(row.b.x-row.a.x,row.b.z-row.a.z);
                    if(v.sqrMagnitude<.0001f||Mathf.Abs(Vector2.Dot(dir,v.normalized))<.90f)continue;
                    float q=Mathf.Clamp01(Vector2.Dot(p-u,v)/v.sqrMagnitude);
                    if((p-u-v*q).sqrMagnitude<=16f&&Mathf.Abs(world.y-Mathf.Lerp(row.a.y,row.b.y,q))<1.0f)return true;
                }
            }
            return false;
        }''')

def patch(s,filename):
 reps={
 'CityRaduga.cs':('''                    foreach (float u in new[] { .27f, .73f })
                        Tube(wires, Tram(s, u, 5.8f), Tram(t, u, 5.8f), .018f, 5);''','''                    foreach (float u in new[] { .27f, .73f })
                    {
                        var wa=Tram(s,u,5.8f);var wb=Tram(t,u,5.8f);
                        if(!Route10NativeConductorReplaces(1,root,wa,wb))Tube(wires,wa,wb,.018f,5);
                    }'''),
 'CityShakhterovNorth.cs':('''                    foreach(float u in new[]{.27f,.73f})
                        Tube(w,T(s,u,5.8f),T(Mathf.Min(end,s+4),u,5.8f),.017f,5);''','''                    foreach(float u in new[]{.27f,.73f})
                    {
                        var wa=T(s,u,5.8f);var wb=T(Mathf.Min(end,s+4),u,5.8f);
                        if(!Route10NativeConductorReplaces(6,root,wa,wb))Tube(w,wa,wb,.017f,5);
                    }'''),
 'CityShakhterovLong.cs':('''                if(p.contactWires)foreach(float d in new[]{-1.24f,1.24f})
                    Tube(wires,T(s,Mathf.Lerp(d<0?.27f:.73f,.5f+d/sw,Mathf.Clamp01((s-p.extensionEnd)/20)),5.8f),
                        T(t,Mathf.Lerp(d<0?.27f:.73f,.5f+d/tw,Mathf.Clamp01((t-p.extensionEnd)/20)),5.8f),.017f,5);''','''                if(p.contactWires)foreach(float d in new[]{-1.24f,1.24f})
                {
                    var wa=T(s,Mathf.Lerp(d<0?.27f:.73f,.5f+d/sw,Mathf.Clamp01((s-p.extensionEnd)/20)),5.8f);
                    var wb=T(t,Mathf.Lerp(d<0?.27f:.73f,.5f+d/tw,Mathf.Clamp01((t-p.extensionEnd)/20)),5.8f);
                    if(!Route10NativeConductorReplaces(7,root,wa,wb))Tube(wires,wa,wb,.017f,5);
                }'''),
 'CityRakitRoad.cs':('''                if(p.contactWires)foreach(float d in new[]{-1.24f,1.24f})
                    Tube(wire,T(s,.5f+d/sw,5.8f),T(t,.5f+d/tw,5.8f),.017f,5);''','''                if(p.contactWires)foreach(float d in new[]{-1.24f,1.24f})
                {
                    var wa=T(s,.5f+d/sw,5.8f);var wb=T(t,.5f+d/tw,5.8f);
                    if(!Route10NativeConductorReplaces(8,root,wa,wb))Tube(wire,wa,wb,.017f,5);
                }''')}
 a,b=reps[filename];assert s.count(a)==1,filename;return s.replace(a,b)

def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--source-logovoe',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();d=a.out/'Game/Assets/Scripts';src=a.repo/'Game/Assets/Scripts'
 for f in ('CityRaduga.cs','CityShakhterovNorth.cs','CityShakhterovLong.cs','CityRakitRoad.cs'):(d/f).write_text(patch((src/f).read_text(),f))
 (d/'CityLogovoeRoad.cs').write_text(patch_helper(a.source_logovoe.read_text()))
if __name__=='__main__':main()
