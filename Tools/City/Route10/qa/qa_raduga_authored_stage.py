#!/usr/bin/env python3
"""Verify the actual serialized 243m authored mesh against the active native tram graph.
T in metres in CityRadugaSouthStage's exact local frame. Includes both portal seams.
No generation code or target position arrays imported. The graph and compiled RDS bytes are independently decoded.
"""
import argparse,hashlib,math,json,struct
from collections import defaultdict
from pathlib import Path
from qa_manual_polish import Network,at,xz,dot,sub,ang,unit
BASE_GRAPH='275cd6ee553dbe2b7109a8c84bdce697c50e9dbdcc12144be84b976172849548'
BASE_STAGE='1e5f4efef1fda8d288eea4e29f1b178cee93807645624568294fb522ac9a0ad9'
O=(667.3954,1398.01343);F=unit((.479626466,.877472765));X=(F[1],-F[0]);L=243.2196058
E=list(range(900,951));W=list(range(1512,1564))
SCOPE=set(range(900,969))|set(range(1497,1564))|{2818}
DESIGN_CURB_BODY=1.3125
ALLOWED_PARTS={'road_east_Road','road_west_Road','paint_lanes_Paint','paint_edges_Paint','gutter_Curb','median_foundation_Grass','median_slabs_Pavers','median_slabs_Bed','rail_grooves_Groove','four_continuous_rails_Rail','contact_spans_Dark','contact_wires_Dark'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def decode(file):
    b=file.read_bytes();hdr=struct.unpack_from('<4sii',b);assert hdr==(b'RDS4',1,66)
    off=12;out={}
    for _ in range(hdr[-1]):
        start=off;info=[]
        for _ in range(3):
            n,=struct.unpack_from('<H',b,off);off+=2;info.append(b[off:off+n].decode('utf8'));off+=n
        solid,road,nv,ni=struct.unpack_from('<BBii',b,off);off+=10
        assert nv>0 and ni>0 and ni%3==0 and solid<=1 and road<=1
        verts=list(struct.iter_unpack('<5f',b[off:off+nv*20]));off+=nv*20
        idx=list(struct.unpack_from('<'+'i'*ni,b,off));off+=ni*4
        assert min(idx)>=0 and max(idx)<nv and all(math.isfinite(x)for p in verts for x in p)
        assert info[0] not in out
        out[info[0]]=dict(raw=b[start:off],meta=tuple(info)+(solid,road,nv,ni),verts=verts,idx=idx)
    assert off==len(b)
    return out
class Sections:
    # Each edge that crosses the plane belongs to a surface triangle. This is
    # actual rendered geometry, not vertices snapped to approximate stations.
    def __init__(self,mesh):
        v=mesh['verts'];ix=mesh['idx'];self.bins=defaultdict(list)
        pairs=set()
        for i in range(0,len(ix),3):
            p,q,r=ix[i:i+3];pairs.update(tuple(sorted(x))for x in ((p,q),(q,r),(r,p)))
        for a,b in pairs:
            v0=v[a][:3];v1=v[b][:3];t0,t1=-v0[2],-v1[2]
            for k in range(math.floor(min(t0,t1)),math.floor(max(t0,t1))+1):self.bins[k].append((t0,t1,v0,v1))
    def cut(self,t):
        out=[]
        for t0,t1,a,b in self.bins.get(math.floor(t),()):
            if t<min(t0,t1)-1e-5 or t>max(t0,t1)+1e-5:continue
            if abs(t1-t0)<1e-6:
                if abs(t-t0)<1e-5:out.extend((a[:2],b[:2]))
                continue
            r=max(0,min(1,(t-t0)/(t1-t0)));out.append((a[0]+r*(b[0]-a[0]),a[1]+r*(b[1]-a[1])))
        return out
def clusters(points,threshold=.13):
    p=sorted(set(x for x,y in points))
    if not p:return []
    g=[[p[0]]]
    for v in p[1:]:
        if v-g[-1][-1]>threshold:g.append([])
        g[-1].append(v)
    return [(v[0],v[-1],(v[0]+v[-1])*.5)for v in g]
def local(p):v=sub(xz(p),O);return -dot(v,F),dot(v,X),p[1]
def graph_x(net,ids,t):
    for i in ids:
        q=tuple(map(local,net.curves[i]));a,b=q[0][0],q[-1][0]
        if t<min(a,b)-.001 or t>max(a,b)+.001:continue
        lo,hi=0.,1.
        for _ in range(32):
            m=(lo+hi)*.5
            if (at(q,m)[0]<t)==(a<b):lo=m
            else:hi=m
        p=at(q,(lo+hi)*.5)
        return p[1],p[2],i
    raise ValueError(f'Native path absent at {t:.5f}m')
def audit(before_graph,after_graph,stage_base,stage_new):
    if sha(before_graph)!=BASE_GRAPH or sha(stage_base)!=BASE_STAGE:raise ValueError('Wrong authored-stage baseline')
    o,n=Network(before_graph),Network(after_graph);errors=[]
    if o.edges!=n.edges or o.meta!=n.meta or o.nodesMeta!=n.nodesMeta or o.start!=n.start or any(o.trace(r)!=n.trace(r)for r in(10,1010)):errors.append('Authored native graph metadata/topology changed')
    changes={i for i in range(len(n.curves))if n.curves[i]!=o.curves[i]}
    if not changes or changes-SCOPE:errors.append(f'Unexpected changes outside the one approved authored stage: {sorted(changes-SCOPE)}')
    if any(n.curves[i]!=o.curves[i]for i in(899,1564)):errors.append('Neighbouring detailed stage2 modified')
    if max(abs(p[1]-q[1])for a,b in zip(o.curves,n.curves)for p,q in zip(a,b))>1.e-8:errors.append('Elevation changed')
    if any('authoredStage: 1' not in n.meta[i]for i in E+W):errors.append('Authored-stage exclusion tags lost')
    p0,p1=decode(stage_base),decode(stage_new)
    if list(p0)!=list(p1):errors.append('RDS parts added/removed/reordered')
    changedParts=[k for k in p0 if p0[k]['raw']!=p1[k]['raw']]
    if set(changedParts)-ALLOWED_PARTS:errors.append('Unrelated authored content changed')
    for k in changedParts:
        a,b=p0[k],p1[k]
        if a['meta']!=b['meta'] or a['idx']!=b['idx']:errors.append(k+' altered material/collider/index topology')
        if any(abs(u[1]-v[1])>1e-5 or abs(u[2]-v[2])>1e-5 for u,v in zip(a['verts'],b['verts'])):errors.append(k+' changed longitudinal/height survey')
    needed=('four_continuous_rails_Rail','contact_wires_Dark','road_east_Road','road_west_Road','median_foundation_Grass','paint_lanes_Paint')
    S={k:Sections(p1[k])for k in needed}
    checks=[];holes=[];bad=[];lanes=[]
    # .25m probes between tessellation endpoints, and the actual two portal planes.
    ts=sorted({0.0, L, L-24, L-24+.001, *[j*.25 for j in range(1,int(L/.25)+1)]})
    for t in ts:
        rail=clusters(S['four_continuous_rails_Rail'].cut(t));wire=clusters(S['contact_wires_Dark'].cut(t))
        east=S['road_east_Road'].cut(t);west=S['road_west_Road'].cut(t);bed=S['median_foundation_Grass'].cut(t)
        if len(rail)!=4 or len(wire)!=2 or not east or not west or not bed:
            holes.append((t,len(rail),len(wire),len(east),len(west),len(bed)));continue
        wx,wy,wi=graph_x(n,W,t);ex,ey,ei=graph_x(n,E,t)
        rail_axis=[(rail[0][-1]+rail[1][-1])/2,(rail[2][-1]+rail[3][-1])/2]
        rail_width=[r[1]-r[0]for r in rail]
        gauge_centres=[rail[1][-1]-rail[0][-1],rail[3][-1]-rail[2][-1]]
        bodygap=min(ex-wx-2*DESIGN_CURB_BODY,wx-max(x for x,y in west)-DESIGN_CURB_BODY,min(x for x,y in east)-ex-DESIGN_CURB_BODY)
        graphMesh=max(abs(rail_axis[0]-wx),abs(rail_axis[1]-ex));wireGap=max(abs(wire[0][-1]-wx),abs(wire[1][-1]-ex))
        carriageway=min(max(x for x,y in e)-min(x for x,y in e)for e in (east,west))
        coverage=min(rail[0][0]-min(x for x,y in bed),max(x for x,y in bed)-rail[-1][1])
        roadbed=max(abs(min(x for x,y in east)-max(x for x,y in bed)),abs(max(x for x,y in west)-min(x for x,y in bed)))
        # Each half has two lanes. Their actual marking is also decoded; require >=3.75m from centre stripe to either asphalt edge.
        marks=clusters(S["paint_lanes_Paint"].cut(t))
        for mark in marks:
            x=mark[2];road=east if x>0 else west;bounds=(min(x for x,y in road),max(x for x,y in road));lane=min(x-bounds[0],bounds[1]-x);lanes.append((t,lane))
        rec=dict(t=t,graphMeshM=graphMesh,wireM=wireGap,pairGap=ex-wx,bodyGap=bodygap,gaugeCentres=gauge_centres,railWidth=rail_width,roadWidth=carriageway,bedRailMargin=coverage,bedRoadSeam=roadbed)
        checks.append(rec)
        if graphMesh>.02 or wireGap>.025 or (t<=L-24 and abs(ex-wx-3.45)>.002) or bodygap<-.007 or carriageway<7.50 or coverage<0 or roadbed>.035:bad.append(rec)
    if len(lanes)<200 or min(w for t,w in lanes)<3.75:errors.append("Car lane width below preserved 3.75m target")
    if holes:errors.append(f'{len(holes)} cross sections with unrendered component')
    if bad:errors.append(f'{len(bad)} native/mesh/clearance/road section mismatch(es)')
    for a,b in ((899,900),(950,951),(1511,1512),(1563,1564)):
        x,y=n.curves[a],n.curves[b]
        if math.dist(x[-1],y[0])>1.e-7 or ang(sub(xz(x[-1]),xz(x[-2])),sub(xz(y[1]),xz(y[0])))>.05:errors.append(f'Authored seam {a}->{b} not continuous')
    straight=[r for r in checks if r['t']<=L-24]
    def extrema(k):return [min(r[k]for r in checks),max(r[k]for r in checks)]
    info=dict(nativeGraphSHA=sha(after_graph),RDS_SHA=sha(stage_new),unchangedRDSParts=66-len(changedParts),changedRDSParts=changedParts,changedNativeEdges=len(changes),sampledSections=len(checks),maxGraphToRailAxisM=extrema('graphMeshM')[1],maxGraphToWireAxisM=extrema('wireM')[1],minTramVehicleBodyClearanceM=extrema('bodyGap')[0],minRoadWidthM=extrema('roadWidth')[0],minActualLaneWidthM=min(w for t,w in lanes),markedLaneProbes=len(lanes),stageSpacing=extrema('pairGap'),maxStraightSpacingDeviationM=max(abs(r['pairGap']-3.45)for r in straight),straightGaugeCentreRangeM=[min(min(r['gaugeCentres'])for r in straight),max(max(r['gaugeCentres'])for r in straight)],straightHeadWidthRangeM=[min(min(r['railWidth'])for r in straight),max(max(r['railWidth'])for r in straight)],minBedRailMarginM=extrema('bedRailMargin')[0],maxBedRoadSeamM=extrema('bedRoadSeam')[1],portals=[checks[0],checks[-1]],holes=holes[:8],badSections=bad[:8],failures=errors)
    if any(abs(g-1.594)>.002 for r in straight for g in r['gaugeCentres']) or any(abs(g-.07)>.002 for r in straight for g in r['railWidth']):errors.append('Rendered Railheads do not match native 1.524m inside gauge and .07m rail width')
    return info
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('baseline_graph',type=Path);a.add_argument('candidate_graph',type=Path);a.add_argument('baseline_rds',type=Path);a.add_argument('candidate_rds',type=Path);a.add_argument('-o','--output',type=Path)
    p=a.parse_args();d=audit(p.baseline_graph,p.candidate_graph,p.baseline_rds,p.candidate_rds);s=json.dumps(d,indent=2,ensure_ascii=False)
    if p.output:p.output.write_text(s+'\n')
    print(s);raise SystemExit(bool(d['failures']))
