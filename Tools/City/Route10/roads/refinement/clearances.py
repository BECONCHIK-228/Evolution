#!/usr/bin/env python3
"""Targeted tram/junction marking and curb clearance masks, based on actual source crossings.
No new road axes, no widening, no overlapping duplicate asphalt. Native road mesh is continuous.
"""
import argparse,collections,hashlib,json,math,re,uuid
from pathlib import Path

def load(p):return json.loads(p.read_text())
def xz(p):return (p[0],p[2])
def norm(a,b):
 d=math.dist(a,b);return ((b[0]-a[0])/d,(b[1]-a[1])/d) if d else (0,0)
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def proj(q,a,b):
 d=math.dist(a,b);v=norm(a,b);t=max(0,min(d,dot((q[0]-a[0],q[1]-a[1]),v)));return math.dist(q,(a[0]+v[0]*t,a[1]+v[1]*t)),v,t

def build(root):
 base=load(root/'road/road_manifest.json')['sections']; refined=load(root/'road_refinement/manifest.json')['sections'];prof={(str(s['id']),tuple(s['cell'])):s for s in base+refined if s['status']=='profile'}
 cov=load(root/'coverage/coverage.json');protected=set(cov['protectedKmcIds']);pways=set(cov['protectedOsmWayIds']);bridge=load(root/'geometry/approach_heights.json');bridges=set(bridge['core'])|{int(k) for k in bridge['rows']}
 rows={ (str(s['kmc_id']),tuple(s['cell'])):s for s in load(root/'geometry/kmc_roads_near.json')}; masks=[];stats=collections.Counter();probes=[];skips=[]
 excluded={k for k,s in rows.items() if k[0] in protected or s['osm_id'] in pways or s['osm_id'] in bridges or s['kind']==0}
 for s in base:
  if s['status']=='reused':excluded.add((str(s['id']),tuple(s['cell'])))
 def get(k):
  row=rows[k];return prof.get(k,{}).get('width',row['width']),[xz(p) for p in row['points']]
 def add(k,p,r,mode,source):
  if k not in rows or k in excluded:return False
  w,ps=get(k);best=min((proj(p,a,b)[0] for a,b in zip(ps,ps[1:])),default=1e6)
  if best>1.0:return False
  m={'id':k[0],'cell':list(k[1]),'width':w,'profile':k in prof,'p':[round(p[0],3),round(p[1],3)],'radius':round(r,3),'mode':mode,'source':source}
  if any((v['id']==m['id'] and v['cell']==m['cell'] and v['mode']==mode and math.dist(v['p'],m['p'])<.3) for v in masks):return False
  masks.append(m);stats[mode]+=1;return True
 # All measured at-grade crossing centerlines. The road surface remains unbroken.
 for c in load(root/'rail/rail_road_crossings.json')['atGrade']:
  k=(str(c['roadKmc']),(math.floor(c['x']/1024),math.floor(c['z']/1024)));p=(c['x'],c['z'])
  if c['stage']!=0 or k in excluded or k not in rows:skips.append((c['roadKmc'],'author or bridge'));continue
  # Clear at least the railhead, sleeper/tram swept path and curb junction. Adjacent spans overlap over both tracks.
  r=3.45/max(.55,math.sin(math.radians(c['angle'])))+.35
  if add(k,p,r,'rail','actual crossing edge '+str(c['edge'])):
   w,ps=get(k);v=min((proj(p,a,b) for a,b in zip(ps,ps[1:])),key=lambda t:t[0])[1]
   # Native asphalt must persist across the full width, not just railhead points.
   for off in (-.40,0,.40):
    q=(p[0]+v[1]*w*off,p[1]-v[0]*w*off);probes.append({'kind':'road','name':'tram-road crossing clear pavement','id':k[0],'x':round(q[0],3),'z':round(q[1],3),'radius':0})
 # Source-linked junction clipping: evaluate actual native strip polygons, not broad proximity radii.
 def strip_polys(ps,width):
  E=[]
  for i,q in enumerate(ps):
   a=norm(ps[max(0,i-1)],q);b=norm(q,ps[min(len(ps)-1,i+1)]);a=(-a[1],a[0]);b=(-b[1],b[0]);v=norm((0,0),(a[0]+b[0],a[1]+b[1]));d=max(.45,dot(v,a),dot(v,b));E.append((v[0]*width/2/d,v[1]*width/2/d))
  return [[(p[0]-e[0],p[1]-e[1]),(p[0]+e[0],p[1]+e[1]),(q[0]+g[0],q[1]+g[1]),(q[0]-g[0],q[1]-g[1])] for p,q,e,g in zip(ps,ps[1:],E,E[1:])]
 polys={}
 def hostpol(k):
  if k not in polys:
   w,ps=get(k);polys[k]=strip_polys(ps,w+.32)
  return polys[k]
 def inside(p,poly):
  ok=False
  for a,b in zip(poly,poly[1:]+poly[:1]):
   if (a[1]>p[1])!=(b[1]>p[1]) and p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]:ok=not ok
  return ok
 def arms_for(a):return [(str(f['id']),tuple(f['cell'])) for f in a['loadedFragments'] if (str(f['id']),tuple(f['cell'])) in rows]
 def clip_branch(target,host_keys,node,source,window=32):
  if target in excluded or rows[target]['kind']<2:return
  host_keys=[k for k in set(host_keys) if k!=target]
  if not host_keys:return
  hp=[p for k in host_keys for p in hostpol(k) if min(math.dist(node,x) for x in p)<window+20]
  if not hp:return
  width,ps=get(target);chain=[0.]
  for a,b in zip(ps,ps[1:]):chain.append(chain[-1]+math.dist(a,b))
  best=min((proj(node,a,b)[0],chain[i]+proj(node,a,b)[2]) for i,(a,b) in enumerate(zip(ps,ps[1:])))
  if best[0]>1.05:return
  lo=max(0,best[1]-window);hi=min(chain[-1],best[1]+window);count=max(1,math.ceil((hi-lo)/.35));step=(hi-lo)/count
  flags={'sidePositive':[], 'sideNegative':[], 'mergePaint':[]};st=[]
  import bisect
  def locate(d):
   i=max(1,min(len(ps)-1,bisect.bisect_right(chain,d)));v=norm(ps[i-1],ps[i]);p=(ps[i-1][0]+v[0]*(d-chain[i-1]),ps[i-1][1]+v[1]*(d-chain[i-1]));return p,v
  def hit(q):return any(inside(q,p) for p in hp)
  for i in range(count):
   d=lo+(i+.5)*step;q,v=locate(d);n=(-v[1],v[0]);st.append(d)
   offset=lambda k:(q[0]+n[0]*k,q[1]+n[1]*k)
   # Markings are evaluated at actual lane divider offsets; raw roads have one centreline.
   p=prof.get(target);ln=p['lanes'] if p else 2;mark_offsets=[width*(t/ln-.5) for t in range(1,ln)] or [0]
   flags['mergePaint'].append(any(hit(offset(v)) for v in mark_offsets))
   flags['sidePositive'].append(any(hit(offset(width/2+x)) for x in (0,.35,.7,1.05,1.4)))
   flags['sideNegative'].append(any(hit(offset(-width/2-x)) for x in (0,.35,.7,1.05,1.4)))
  for mode,data in flags.items():
   start=None
   for i,yes in enumerate(data+[False]):
    if yes and start is None:start=i
    if not yes and start is not None:
     a=max(lo,st[start]-step/2-.16);b=min(hi,st[i-1]+step/2+.16);anchor,_=locate((a+b)/2)
     if b-a>.08:add(target,anchor,(b-a)/2,mode,source)
     start=None
 # Main road branches in ordinary and specialized legacy corridors can act as clipping hosts, but authored sections themselves are never changed.
 linked={str(v['id']) for v in base+refined}
 for j in load(root/'road_refinement/reference/major_junctions_with_profiles.json'):
  if j['distanceToTrack']>55 or len(j['arms'])<3:continue
  q=(j['x'],j['z']);arms=[(k,norm(a['p'],a['q'])) for a in j['arms'] for k in arms_for(a)]
  if not any(k[0] in linked for k,_ in arms):continue
  for k,v in arms:
   hosts=[o for o,u in arms if o!=k and abs(v[0]*u[1]-v[1]*u[0])>.34]
   if hosts:clip_branch(k,hosts,q,'exact source junction '+str(j['nodeId']),24)
 for j in load(root/'road_refinement/reference/acute_merge_candidates.json'):
  if j['distanceToTrack']>55:continue
  q=(j['x'],j['z']);hosts=[k for a in j['host'] for k in arms_for(a)]
  for k in arms_for(j['branch']):clip_branch(k,hosts,q,'acute source merge '+str(j['nodeId']),min(40,max(15,j['clipLengthHint']+4)))
 # Preserve zebra and lane paint separately. Real model is 4m along road, scaled by sz, starts at its origin.
 zupdate={o['id']:o for o in load(root/'road_refinement/streetscape/access_refitted.json').get('roadFixtureUpdates',[])} if (root/'road_refinement/streetscape/access_refitted.json').exists() else {}
 for z in load(root/'streetscape/manifest.json')['objects']:
  if z['kind']!='Zebra':continue
  a=math.radians(z['yaw']);u=(math.sin(a),math.cos(a));origin=xz(z['position']);sz=z['stretch'][2];p=(origin[0]+u[0]*2*sz,origin[1]+u[1]*2*sz);best=None
  for k,s in rows.items():
   if k in excluded or s['kind']<2:continue
   w,ps=get(k)
   for x,y in zip(ps,ps[1:]):
    d,v,t=proj(p,x,y)
    if d>1.0 or abs(dot(v,u))<.88:continue
    if best is None or d<best[0]:best=(d,k)
  if best:add(best[1],p,2*sz+.34,'zebra','existing editable zebra '+z['id'])
 # Seven independent bounded station corner chamfers, guarded by exact source geometry and effective widths.
 corners=[]
 for n in load(root/'road_refinement/reference/station_corner_triangles.json'):
  for tri in n['triangles']:
   if tri['areaM2']>=2 or tri['maxDistanceOutsideStripsM']>.901:continue
   cells={tuple(f['cell']) for group in tri['kmcIds'] for f in group}
   if len(cells)!=1:continue
   cell=next(iter(cells));ks=[];ws=[];styles=[];okay=True
   for group,width in zip(tri['kmcIds'],tri['widths']):
    if len(group)!=1:okay=False;break
    k=(str(group[0]['id']),cell)
    if k not in rows or k in excluded or abs(get(k)[0]-width)>.05:okay=False;break
    ks.append(k);ws.append(width);styles.append(k in prof)
   if not okay or not any(styles):continue
   if not styles[0]:ks.reverse();ws.reverse();styles.reverse()
   vertices=tri['vertices'];center=[sum(v[i] for v in vertices)/3 for i in (0,1)]
   corners.append({'cell':list(cell),'a':ks[0][0],'b':ks[1][0],'widthA':ws[0],'widthB':ws[1],'profileB':styles[1],'p':n['p'],'vertices':vertices,'areaM2':tri['areaM2'],'nodeId':n['nodeId']})
   probes.append({'kind':'road','name':'station junction corner','x':round(center[0],4),'z':round(center[1],4),'radius':0,'id':ks[0][0]+'+'+ks[1][0]})
 # Independent Unity raycast found three uncovered rail gauge points at the real Rakit/Antipova split.
 # Polygon is the convex hull of these hits (0.22m safety) and 3 adjacent existing asphalt edge anchors 0.4m inboard.
 gauge={'cell':[1,3],'a':'101240773632','b':'34903849984','width':9.0,'profileA':True,'profileB':False,'anchorA':[1155.029,3499.411],'anchorB':[1157.957,3499.845],'vertices':[[1154.143,3505.264],[1154.739,3504.806],[1156.98,3506.477],[1156.37,3507.04],[1154.94,3506.52],[1154.72,3506.3]],'areaM2':2.922,'reason':'Three confirmed non-asphalt gauge hits, 0.30–0.907m beyond original adjacent road edges. Narrow connected infill, no widening road axis.'}
 for x,z in [(1155.25,3505.47),(1154.94,3506.30),(1156.37,3506.82)]:probes.append({'kind':'road','name':'Rakit/Antipova gauge pavement gap','x':x,'z':z,'radius':0,'id':gauge['a']+'+'+gauge['b']})
 return {'schema':1,'source':'Exact source OSM junction nodes, current native widths, local verified at-grade rail crossings and existing zebra footprints.','masks':masks,'corners':corners,'gaugePatch':gauge,'legacyCurbGap':{'id':'1318149941248','cells':[[-2,-1],[-1,-1]],'anchor':[-1024,-146.962],'halfLengthM':3.1,'verifiedGaugeHits':[[-1024.52,-152.00],[-1025.03,-152.73]]},'probes':probes,'skippedAuthorOrBridge':skips,'stats':dict(stats)}

def code(m):
 f=lambda n:f'{n:.4f}f';out=['using System;','using System.Collections.Generic;','using UnityEngine;','namespace Panos.City','{','    public sealed partial class CityChunk','    {', '        // Exact route 10 crossing clearances. Native asphalt width is not modified.', '        private sealed class Route10Mask { public readonly string id; public readonly Vector2Int cell; public readonly float width; public readonly Vector2 point; public readonly float radius; public readonly int mode; public readonly bool profile; public Route10Mask(string id,int x,int z,float width,float px,float pz,float r,int mode,bool profile){this.id=id;cell=new(x,z);this.width=width;point=new(px,pz);radius=r;this.mode=mode;this.profile=profile;} }','        private static readonly Route10Mask[] route10Masks={']
 for v in m['masks']:
  args=[f'"{v["id"]}"',str(v['cell'][0]),str(v['cell'][1]),f(v['width']),f(v['p'][0]),f(v['p'][1]),f(v['radius']),str({'rail':0,'junction':1,'zebra':2,'sidePositive':3,'sideNegative':4,'mergePaint':5}[v['mode']]),str(v['profile']).lower()];out.append('            new('+','.join(args)+'),')
 out+=['        };', '''        private List<(float start,float end)> Route10Masks(Road road,Vector3[] path,int selection)
        {
            var res=new List<(float start,float end)>();
            foreach(var m in route10Masks)
            {
                if(m.cell!=Cell || m.id!=road.Id || Mathf.Abs(m.width-road.Width)>.06f || (road.Profile!=null)!=m.profile || (road.Profile?.smooth??false) || !(selection==0 ? (m.mode==0||m.mode==1||(road.Profile!=null&&(m.mode==3||m.mode==4))) : selection==1 ? (m.mode==2||m.mode==5) : m.mode==selection))continue;
                var q=new Vector3(m.point.x-Cell.x*CityData.CellSize,0,m.point.y-Cell.y*CityData.CellSize);
                float at=0,best=1.1f,center=0;
                for(int i=1;i<path.Length;i++)
                {
                    var a=path[i-1];var v=path[i]-a;float len=v.magnitude;if(len<.001f)continue;
                    float t=Mathf.Clamp(Vector3.Dot(q-a,v/len),0,len);float d=(q-a-v/len*t).magnitude;
                    if(d<best){best=d;center=at+t;}at+=len;
                }
                if(best<1.05f)res.Add((center-m.radius,center+m.radius));
            }
            return res;
        }
        private void Route10CrossingGaps(Road road,Vector3[] path,List<(float start,float end)> gaps)
        {
            gaps.AddRange(Route10Masks(road,path,0));gaps.Sort((a,b)=>a.start.CompareTo(b.start));
        }
        private List<(float start,float end)> Route10PaintGaps(Road road,Vector3[] path,List<(float start,float end)> geometryGaps)
        {
            var zebra=Route10Masks(road,path,1);if(zebra.Count==0)return geometryGaps;
            zebra.AddRange(geometryGaps);zebra.Sort((a,b)=>a.start.CompareTo(b.start));return zebra;
        }
        // Fallback roads used to draw an unconditional continuous centreline and sidewalk ribbon through every junction.
        // Only explicit route-adjacent source IDs opt in; preserve their original asphalt and collision exactly.
        private bool TryRoute10StockApproach(Road road,MeshBuffer walks,MeshBuffer asphalt,MeshBuffer lines)
        {
            if(road.Kind<2 || road.Profile!=null)return false;
            var path=road.Points;var geom=Route10Masks(road,path,0);var painted=Route10PaintGaps(road,path,geom);
            var positive=Route10Masks(road,path,3);var negative=Route10Masks(road,path,4);
            if(geom.Count==0 && painted.Count==0 && positive.Count==0 && negative.Count==0)return false;
            positive.AddRange(geom);negative.AddRange(geom);positive.Sort((a,b)=>a.start.CompareTo(b.start));negative.Sort((a,b)=>a.start.CompareTo(b.start));
            geom.Sort((a,b)=>a.start.CompareTo(b.start));painted.Sort((a,b)=>a.start.CompareTo(b.start));
            float half=road.Width*.5f;Strip(asphalt,path,half,.075f);
            foreach(var span in OpenSpans(path,positive))Strip(walks,span,.7f,.035f,half+.7f);
            foreach(var span in OpenSpans(path,negative))Strip(walks,span,.7f,.035f,-half-.7f);
            foreach(var span in OpenSpans(path,painted))Strip(lines,span,.055f,.09f);
            return true;
        }''', '        private sealed class Route10Corner { public readonly string a,b; public readonly Vector2Int cell; public readonly float wa,wb; public readonly bool pb; public readonly Vector2 node; public readonly Vector2[] vertices; public Route10Corner(string a,string b,int cx,int cz,float wa,float wb,bool pb,float x,float z,params Vector2[] vertices){this.a=a;this.b=b;cell=new(cx,cz);this.wa=wa;this.wb=wb;this.pb=pb;node=new(x,z);this.vertices=vertices;} }','        private static readonly Route10Corner[] route10Corners={']
 for c in m['corners']:
  args=[f'"{c["a"]}"',f'"{c["b"]}"',str(c['cell'][0]),str(c['cell'][1]),f(c['widthA']),f(c['widthB']),str(c['profileB']).lower(),f(c['p'][0]),f(c['p'][1])]+[f'new Vector2({f(p[0])},{f(p[1])})' for p in c['vertices']];out.append('            new('+','.join(args)+'),')
 out+=['        };','''        private void Route10StationCorners(Road road,MeshBuffer asphalt)
        {
            foreach(var j in route10Corners)
            {
                if(Cell!=j.cell || road.Id!=j.a || road.Profile==null || road.Profile.smooth || Mathf.Abs(road.Width-j.wa)>.05f)continue;
                var other=Roads.Find(r=>r.Id==j.b);
                if(other==null || (other.Profile!=null)!=j.pb || (other.Profile?.smooth??false) || Mathf.Abs(other.Width-j.wb)>.05f)continue;
                var n=new Vector3(j.node.x-Cell.x*CityData.CellSize,0,j.node.y-Cell.y*CityData.CellSize);
                bool Has(Road r){foreach(var q in r.Points)if((q-n).sqrMagnitude<.015f)return true;return false;}
                if(!Has(road)||!Has(other))continue;
                Vector3 P(Vector2 p)=>new(p.x-Cell.x*CityData.CellSize,.075f,p.y-Cell.y*CityData.CellSize);
                asphalt.Triangle(P(j.vertices[0]),P(j.vertices[1]),P(j.vertices[2]),true);
            }
        }''','    }','}']
 # Exact guarded six-vertex patch, only three physical misses at this junction.
 g=m['gaugePatch'];out=out[:-2];pts=','.join(f'new Vector2({f(p[0])},{f(p[1])})' for p in g['vertices']);out += ['        private static readonly Vector2[] route10GaugeInfill={'+pts+'};', '''        private void Route10GaugeInfill(Road road,MeshBuffer asphalt)
        {
            if(Cell!=new Vector2Int(1,3) || road.Id!="101240773632" || road.Profile==null || road.Profile.smooth || Mathf.Abs(road.Width-9f)>.05f)return;
            var other=Roads.Find(r=>r.Id=="34903849984");
            if(other==null || other.Profile!=null || Mathf.Abs(other.Width-9f)>.05f)return;
            bool Has(Road r,float x,float z){var p=new Vector3(x-Cell.x*CityData.CellSize,0,z-Cell.y*CityData.CellSize);foreach(var q in r.Points)if((q-p).sqrMagnitude<.015f)return true;return false;}
            if(!Has(road,1155.029f,3499.411f)||!Has(other,1157.957f,3499.845f))return;
            Vector3 P(Vector2 p)=>new(p.x-Cell.x*CityData.CellSize,.075f,p.y-Cell.y*CityData.CellSize);
            for(int i=1;i<route10GaugeInfill.Length-1;i++)asphalt.Triangle(P(route10GaugeInfill[0]),P(route10GaugeInfill[i]),P(route10GaugeInfill[i+1]),true);
        }
        // Two independently measured curb hits on a cross-tile Logovoe junction. Leave every other authored segment untouched.
        private void Route10LegacyGaugeGap(Road road,Vector3[] path,List<(float start,float end)> gaps)
        {
            if(road.Id!="1318149941248" || Cell.y!=-1 || (Cell.x!=-2&&Cell.x!=-1) || Mathf.Abs(road.Width-9f)>.05f || road.Profile!=null)return;
            var seam=new Vector3(-1024f-Cell.x*CityData.CellSize,0,-146.962f-Cell.y*CityData.CellSize);
            if(path.Length<2)return;float at=0;
            for(int i=0;i<path.Length;i++){if((path[i]-seam).sqrMagnitude<.015f){gaps.Add((at-3.1f,at+3.1f));gaps.Sort((a,b)=>a.start.CompareTo(b.start));return;}if(i+1<path.Length)at+=Vector3.Distance(path[i],path[i+1]);}
        }''','    }','}'];return '\n'.join(out)+'\n'

def patchdetails(text):
 # Native road geometry (walks/curbs) and lane paint get separate spans; only paint is hidden across zebras.
 old='private void RoadEdges(Road road, Vector3[] path, MeshBuffer walks, MeshBuffer lines)';assert text.count(old)==1;text=text.replace(old,old[:-1]+', bool geometry=true, bool paint=true)')
 n='            if (verge > 0)';assert text.count(n)==1;text=text.replace(n,'            if (geometry)\n            {\n'+n)
 n='            if (!style.markings) return;';assert text.count(n)==1;text=text.replace(n,'            }\n            if (!paint || !style.markings) return;')
 n='            Route10JoinFill(road, streets);';assert text.count(n)==1;text=text.replace(n,n+'\n            Route10StationCorners(road, streets);\n            Route10GaugeInfill(road, streets);')
 n='            foreach (var span in OpenSpans(path, gaps))\n                RoadEdges(road, span, walks, lines);';assert text.count(n)==1
 text=text.replace(n,'''            Route10CrossingGaps(road,path,gaps);
            var paintGaps=Route10PaintGaps(road,path,gaps);
            foreach (var span in OpenSpans(path, gaps))
                RoadEdges(road, span, walks, lines,true,paintGaps==gaps);
            if(paintGaps!=gaps)foreach(var span in OpenSpans(path,paintGaps))RoadEdges(road,span,walks,lines,false,true);''')
 return text

def patchchunk(text):
 n='            if (TryRenderLogovoeRoad(road, sidewalks, streets, lines)) return;';assert text.count(n)==1
 call='\n            if (TryRoute10StockApproach(road, sidewalks, streets, lines)) return;'
 return text.replace(call,'').replace(n,n+call)

def main():
 a=argparse.ArgumentParser();a.add_argument('--root',type=Path);a.add_argument('--replay',type=Path);a.add_argument('--details',type=Path,required=True);a.add_argument('--chunk',type=Path,required=True);a.add_argument('--logovoe',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--manifest',type=Path,required=True);v=a.parse_args();m=load(v.replay) if v.replay else build(v.root)
 v.manifest.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n');d=v.out/'Game/Assets/Scripts';d.mkdir(parents=True,exist_ok=True)
 (d/'CityDetails.cs').write_text(patchdetails(v.details.read_text()));(d/'CityChunk.cs').write_text(patchchunk(v.chunk.read_text()));l=v.logovoe.read_text();n='            var gaps=Junctions(original,path);';assert l.count(n)==1;l=l.replace('\n            Route10LegacyGaugeGap(road,path,gaps);','').replace(n,n+'\n            Route10LegacyGaugeGap(road,path,gaps);');(d/'CityLogovoeRoad.cs').write_text(l);p=d/'CityRoute10RoadCrossings.cs';p.write_text(code(m));Path(str(p)+'.meta').write_text('fileFormatVersion: 2\nguid: '+uuid.uuid5(uuid.NAMESPACE_URL,'https://evolution.local/kmr/route10-road-crossings.cs').hex+'\n')
 print('masks',m['stats'],'unique native roads',len({(s['id'],tuple(s['cell'])) for s in m['masks']}),'corners',len(m['corners']),'area',sum(c['areaM2'] for c in m['corners']),'probes',len(m['probes']))
if __name__=='__main__':main()
