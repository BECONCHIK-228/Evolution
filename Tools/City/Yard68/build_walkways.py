"""Generate the photographed pedestrian network in Unity world X/Z metres.
The reference transform is fitted to the eight ground-level corners of garage
68B. House entry/balcony geometry comes from generator probes, not roof pixels.
Writes only to the caller's staging directory. Standard library only.
"""
import json, math, sys
from pathlib import Path
from collections import Counter
from math import hypot, sin, cos, radians
HERE=Path(__file__).resolve().parent
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source",type=Path,default=HERE.parent,help="Existing Tools/City folder with original footprint JSON")
parser.add_argument("--data",type=Path,default=HERE,help="Yard68 source directory with roads and model access JSON")
parser.add_argument("--out",type=Path,default=HERE,help="Output directory for the two polygon arrays")
parser.add_argument("--diagnostics",type=Path,default=None,help="Optional audit directory for world sockets and route centers")
args=parser.parse_args()
M=lambda x:json.loads(Path(x).read_text())
SRC=args.source; DATA=args.data; STAGE=args.out
STAGE.mkdir(exist_ok=True,parents=True)
b=M(SRC/'shakhterov68_footprint.json'); a=M(SRC/'shakhterov68a_footprint.json'); g=M(SRC/'parking68b_footprint.json')
sok=M(HERE/'walkway_anchors.json')
bp=sok['68'];ap=sok['68A']
def xy(x): return [round(float(y),5) for y in x]
def add(p,q):return p[0]+q[0],p[1]+q[1]
def sub(p,q):return p[0]-q[0],p[1]-q[1]
def mul(p,s):return p[0]*s,p[1]*s
def mix(p,q,t):return add(p,mul(sub(q,p),t))
def dot(p,q):return p[0]*q[0]+p[1]*q[1]
def mag(p):return hypot(*p)
def unit(p):return mul(p,1/mag(p))
def perp(p):return -p[1],p[0]
def surf(j,q):
  c,s=cos(radians(j['yaw'])),sin(radians(j['yaw']))
  return j['pivot'][0]+q[0]*c-q[1]*s,j['pivot'][2]-q[0]*s-q[1]*c
def socket(j,r,u,v):
  c,s=cos(r['angle']),sin(r['angle'])
  return surf(j,(r['x']+u*c-v*s,r['d']+u*s+v*c))
K=8.11358856; L=.00554201
def pixel(u,v,ref=2):
  du,dv=((226,-1037),(81,-450),(0,0))[ref-1]
  U=u+du+7792.908816;V=v+dv-16300.610551
  return ((K*U-L*V)/(K*K+L*L),(-L*U-K*V)/(K*K+L*L))
def screen(p):
  x,z=p;return round(K*x-L*z-7792.908816-81,1),round(-L*x-K*z+16300.610551+450,1)
def linepx(ref,pts):return [pixel(x,z,ref) for x,z in pts]
def nearest(p,line):
  def hit(a,b):
    v=sub(b,a);t=max(0,min(1,dot(sub(p,a),v)/dot(v,v)));return mix(a,b,t)
  return min((hit(a,b) for a,b in zip(line,line[1:])),key=lambda q:mag(sub(q,p)))
def simplify(ps):
  r=[]
  for p in ps:
    if not r or mag(sub(p,r[-1]))>1e-5:r.append(tuple(p))
  if len(r)>1 and mag(sub(r[0],r[-1]))<1e-5:r.pop()
  return r
def area(p):return abs(sum(x*Z-z*X for (x,z),(X,Z) in zip(p,p[1:]+p[:1])))*.5
records=[];reserv=[];sockets={};paths={}
def poly(name,coords,el=.12,material='Paving'):
  pts=simplify(coords)
  if len(pts)<3 or area(pts)<.00001:return
  records.append((name,material,el,pts))
def railpoints(line,d):
  line=[tuple(p) for p in line];ds=[unit(sub(q,p)) for p,q in zip(line,line[1:])]
  out=[]
  for i,q in enumerate(line):
    n0=perp(ds[max(i-1,0)]);n1=perp(ds[min(i,len(ds)-1)]);norm=add(n0,n1)
    scl=min(2.,1/max(.01,1+dot(n0,n1)))
    out.append(add(q,mul(norm,d*scl)))
  return out
def ribbon(name,line,width,el=.12,mat='Paving'):
  line=simplify(line)
  if len(line)<2:return
  left,right=railpoints(line,width*.5),railpoints(line,-width*.5)
  paths[name]=line
  for i in range(len(line)-1):poly(name,[left[i],right[i],right[i+1],left[i+1]],el,mat)
def link(name,p,path,width=2.2,el=.12):
  q=nearest(p,path);ribbon(name,[p,q],width,el)
  return q
# Adjacent paved sidewalks (not a road centreline). Green verge rectangles are
# deliberately preserved between each broad transverse approach and the next.
R68=[*linepx(3,[(891,1032),(875,985),(856,937),(839,877),(822,825),(801,771),(789,725),(789,697),(797,658)]),*linepx(2,[(740,1101),(773,1065),(799,1040),(850,919),(905,788),(959,656),(1013,523),(1070,391),(1125,260),(1167,165),(1181,134),(1202,115),(1256,95),(1332,71)])]
# Continuity of 68A's west and north-facing residential footway, with an angled
# turn at entrance #3, not a diagonal path through the corner lobby.
# Use actual door-side normal of each 68A wall; the overhead roof is
# displaced from the ground footprint. A narrow continuous margin beyond the
# foot of every staircase avoids falsely laying a sidewalk under the house.
aw=[surf(a,q) for q in a['local']]
RA=railpoints(aw[4:9],-7.15)
# East edge public path and south green verge; never extend asphalt markings
# or pavement into the photographed play surface or into parking bays.
EA=linepx(2,[(1488,157),(1517,246),(1546,340),(1575,432),(1603,521),(1634,617),(1666,711),(1694,800),(1721,885),(1751,981),(1775,1063)])
S68A=linepx(3,[(1106,776),(1158,825),(1208,859),(1237,866),(1276,857),(1359,830),(1482,790),(1581,759),(1676,731),(1718,720)])
N68=linepx(1,[(805,521),(835,498),(892,480),(966,457),(1044,432),(1138,407),(1180,396),(1229,379)])
F68=linepx(3,[(664,1105),(639,1023),(612,940),(579,843),(560,779),(552,721),(552,687),(536,659),(475,610)])+linepx(2,[(403,1042),(399,1000),(424,941),(470,841),(510,751),(561,646),(614,538),(668,428),(721,312),(771,211)])+linepx(1,[(675,741),(724,645),(766,560),(807,473),(837,427)])
# Tight south return: the true Begemag ramp projects beyond the occupied
# canopy; the walking line passes to its west, not under its high landing.
F68[:9]=[(1043.6,1872.15),(1039.1,1878.8),(1035.8,1882.4),(1032.0,1885.7),(1030.2,1891.2),(1027.9,1899.9),(1027.1,1905.1),(1027.4,1913.2),(1026.5,1920.0),(1024.0,1926.8),(1020.34,1933.17)]
# Southern walk was surveyed in ref3, which continues where ref2 ends.
for n,l,w in [('68_Courtyard_spine',R68,2.4),('68A_Inside_spine',RA,2.25),('68A_Clinic_sidewalk',EA,2.1),('68A_Garden_walk',S68A,1.9),('68_North_promenade',N68,2.65),('68_Shops_parking_sidewalk',F68,2.6)]:
  ribbon(n,l,w)
# Small connectors at outer 68A corners, the clinic and foot arch.
ribbon('68A_North_end',[RA[0],*linepx(1,[(1138,823),(1170,809),(1210,796),(1250,783),(1294,769),(1337,754)]),nearest(pixel(1337,754,1),EA)],2.1)
ribbon('68A_NE_garden',linepx(1,[(1276,779),(1304,755),(1335,728),(1354,713)]),1.6)
ribbon('68A_South_end',linepx(3,[(1070,618),(1080,655),(1089,703),(1098,747),(1106,776)]),1.6)
ribbon('68A_East_south_join',[S68A[-1],nearest(S68A[-1],EA)],1.9)
ribbon('68_North_end_to_crossroad',linepx(1,[(1140,407),(1177,440),(1219,480),(1262,521),(1283,551),(1301,577)]),1.75)
ribbon('68_North_end_return',[R68[-1],*linepx(1,[(1208,677),(1230,660),(1228,632),(1223,601),(1212,564),(1206,535)]),nearest(pixel(1206,535,1),linepx(1,[(1140,407),(1177,440),(1219,480),(1262,521),(1283,551),(1301,577)]))],1.85)
ribbon('68_South_rear_join',[R68[0],pixel(891,1023,3)],1.8)
ribbon('68A_Southwing_join',[RA[-1],*linepx(3,[(1033,594),(1056,605),(1070,618)])],1.9)
ribbon('68_North_verge_paths',linepx(1,[(858,468),(910,446),(965,427),(1021,411),(1081,393),(1132,377),(1185,360),(1226,346)]),1.7)
ribbon('68_North_verge_cut',linepx(1,[(965,495),(993,461),(1020,423),(1038,398)]),1.65)
# Short, local pedestrian route on the south end of 68 to its foyer and the
# next street; no hidden connection through the blank shop end.
ribbon('68_South_gable_walk',linepx(3,[(665,1092),(710,1083),(786,1059),(846,1038),(891,1023)]),1.8)
# Ground-level stair and ramp socket transitions: actual stair tops begin at
# +0.040. The final plate only reaches the first tread's outside edge.
def descent(name,p,out,width,levels=(.055,.080,.100)):
  stops=(0,.33,.68,1.04)
  for n,lev in enumerate(levels):ribbon(name+'_'+str(n+1),[add(p,mul(out,stops[n])),add(p,mul(out,stops[n+1]))],width,lev)
  return add(p,mul(out,stops[-1]))
def entrances(j,probes,spine,label,stepdepth,stepwidth):
  for r in probes:
    i=r['number']; name=label+'_E'+str(i)
    p=socket(j,r,0,stepdepth); n=unit(sub(socket(j,r,0,stepdepth+1),p))
    p2=descent(name+'_StairFoot',p,n,stepwidth)
    s=link(name+'_Forecourt',p2,spine,stepwidth+.06)
    l=r['lower'];lo=r['low']
    direction=unit(sub(l,lo));half=mag(sub(l,lo)) # midpoint of bottom landing
    end=add(l,mul(direction,half));rp=socket(j,r,*end);rn=unit(sub(rp,socket(j,r,*lo)))
    q=descent(name+'_RampFoot',rp,rn,1.31)
    # Continue beyond the bottom in the ramp direction before turning toward
    # the spine so a person never walks across the ramp's side curb/planter.
    turn=add(q,mul(n,1.45));ribbon(name+'_RampTurn',[q,turn],1.6)
    rq=link(name+'_RampApproach',turn,spine,1.65)
    sockets[name]={'stairs':p,'ramp':rp,'spine':s,'rampSpine':rq}
entrances(b,bp,R68,'68',2.42,4.0)
entrances(a,ap['entrances'],RA,'68A',3.72,3.55)
# Medical entrance and its red side ramp have very different width and direction
# to the residential entries; approach both from outside the west courtyard.
clinic=ap['clinic'];center=socket(a,clinic,0,5.07);n=unit(sub(socket(a,clinic,0,6.07),center))
cend=descent('68A_Clinic_stairs',center,n,4.35);link('68A_Clinic_front',cend,EA,4.35)
ramp=socket(a,clinic,clinic['rampU'],5.12);rend=descent('68A_Clinic_ramp',ramp,n,1.1);link('68A_Clinic_ramp_path',rend,EA,1.3)
sockets['68A_Clinic']={'stairs':center,'ramp':ramp}
arch=ap['arch'];c=arch['center'];v=arch['inward'];depth=arch['depth']
for name,t,sp in [('inner',-1.125,RA),('outer',depth+1.125,EA)]:
  p=surf(a,add(c,mul(v,t)));n=unit(sub(surf(a,add(c,mul(v,t+(-1 if name=='inner' else 1)))),p))
  e=descent('68A_Arch_'+name,p,n,3.72);link('68A_Arch_walk_'+name,e,sp,3.72)
  sockets['68A_Arch_'+name]=p
# House 68's two arches have their own asphalt across the entire shell.
# Sidewalks stay on both flanks, with flush short connectors instead of blocking
# the already passable road permission/collider inside either portal.
r=[tuple(p) for p in b['local']]
r[5]=(r[5][0],r[4][1]+(r[6][1]-r[4][1])*(r[5][0]-r[4][0])/(r[6][0]-r[4][0]))
def depth_at(x,front):
  ds=[p[1]+(q[1]-p[1])*(x-p[0])/(q[0]-p[0]) for p,q in zip(r,r[1:]+r[:1]) if min(p[0],q[0])<=x<=max(p[0],q[0]) and abs(p[0]-q[0])>1e-7]
  return (max if front else min)(ds)
# The outer shop-floor edge: copy how the generator mitres the lower outside
# landing, not the recessed apartment wall. This includes corrected BirMa.
def vn(idx,dist):
  i=idx%len(r);p=r[i]
  pa=perp(unit(sub(p,r[(i-1)%len(r)])));pb=perp(unit(sub(r[(i+1)%len(r)],p)))
  d=mul(add(pa,pb),dist/max(.25,1+dot(pa,pb)));d=mul(d,min(1,abs(dist)*1.8/max(.001,mag(d))))
  return add(p,d)
def edge_at(i,t,dist):
  base=vn(i,dist);end=vn(i+1,dist)
  for f,h in [(17,22),(22,26)]:
    if f<=i<h:
      x=mix(r[i],r[i+1],t)[0];return mix(vn(f,dist),vn(h,dist),(x-r[f][0])/(r[h][0]-r[f][0]))
  return mix(base,end,t)
archholes=[(-49.3367,7.72),(39.2654,7.72)]
for i in range(10,35):
  a0=r[i];b0=r[i+1]
  cuts=sorted({0,1}|{(X-a0[0])/(b0[0]-a0[0]) for aX,W in archholes for X in (aX-W/2,aX+W/2) if min(a0[0],b0[0])<X<max(a0[0],b0[0])})
  high=5.8 if i>=34 else 5.08
  # The Begemag side ramp body is itself 6.86 m in front of this face.
  if i==34:high=7.1
  for t,u in zip(cuts,cuts[1:]):
    if any(abs(mix(a0,b0,(t+u)*.5)[0]-x)<w*.5 for x,w in archholes):continue
    for inner,outer,y in [(high,high+.70,.068),(high+.70,high+2.35,.12)]:
      # Cut ends align with vertical portals (mitered source geometry clamps x).
      p=[edge_at(i,t,inner),edge_at(i,t,outer),edge_at(i,u,outer),edge_at(i,u,inner)]
      lo,hi=-1e9,1e9;mid=mix(a0,b0,(t+u)*.5)[0]
      for X,W in archholes:
        if mid<X:hi=min(hi,X-W*.5)
        else:lo=max(lo,X+W*.5)
      p=[(min(hi,max(lo,px)),pd) for px,pd in p]
      poly('68_Gallery_'+str(i),[surf(b,P) for P in p],y)
# Northern shop end uses shallow landings (2.57m) and square end caps. Provide
# fully connected equivalent sidewalk along edge 9, no detached point miter.
def edge9(t,d):
  a9,b9=r[9:11];d0=unit(sub(b9,a9));n9=perp(d0);return surf(b,add(mix(a9,b9,t),mul(n9,d)))
northFace=[edge9(t,d) for t,d in [(0,3.49),(.62,3.49),(.83,4.3),(1,5.97)]]
ribbon('68_North_shops_shallow',northFace,1.8,.069)
for t in [.14,.58,.91]:link('68_North_shop_approach_'+str(t),edge9(t,4.0 if t<.8 else 5.5),N68,2.9)
for k,(x,w) in enumerate(archholes,1):
  for side in (-1,1):
    for fr,sp in ((False,R68),(True,F68)):
      xx=x+side*(w*.5+.65);dd=depth_at(xx,fr)+(6.6 if fr else -1.6)
      p=surf(b,(xx,dd));q=link('68_Arch_%d_%s_%s'%(k,side,fr),p,sp,1.65,.085)
# Regular broad cuts across the green verge join the shop promenade to street
# sidewalk and surface parking. Anchored to model in the spots with open paving.
for i,t,width in [(11,.45,3.7),(13,.7,4.2),(16,.2,3.2),(17,.64,1.9),(21,.88,4.5),(24,.88,3.3),(26,.78,3.6),(29,.49,4.1),(31,.9,3.3),(33,.48,2.6),(34,.48,2.2)]:
  q=surf(b,edge_at(i,t,7.0 if i<34 else 8.5));link('68_Shop_verge_'+str(i),q,F68,width)
# Real cross-yard landing approaches: go to the near road edge only. The
# crossing itself is ordinary asphalt (no invented zebra stripes or barriers).
for i,pix,sp in [(1,(1148,438),R68),(2,(949,955),R68),(3,(1363,865),RA),(4,(1097,1001),RA)]:
  p=pixel(*pix);link('Courtyard_at_grade_crossing_'+str(i),p,sp,2.4,.1)
Acs=M(DATA/'model_access_points.json')
beg=Acs['68']['BegemagRamp'];p=beg['ramp_exit_center'];n=unit(sub(beg['ramp_approach_center'],p))
q=descent('68_Begemag_ramp',p,n,1.35);link('68_Begemag_ramp_walk',q,F68,1.72)
sockets['68_Begemag']={'ramp':p,'stairs':p}
# The two wide 68 arches lead into pedestrian forecourts on the shop side.
# Both already have asphalt and collision inside; stop at *exact* outside seam.
for j,rec in enumerate(Acs['68']['arches'],1):
 for side,sp in [('street',F68),('courtyard',R68)]:
  name='68_Portal_'+str(j)+'_'+side; p=rec[side+'_paving_end_center'];oth=rec[('courtyard' if side=='street' else 'street')+'_paving_end_center']
  n=unit(sub(p,oth)); q=descent(name+'_threshold',p,n,4.0)
  link(name+'_forecourt',q,sp,4.0)
# Bridge the actual changing treads on the shallow north end and the
# 68Avenue dog-shop miter. Outer landing is not parallel to the street wall
# here; use the measured toes rather than an averaged facade offset.
for k,sec in enumerate(Acs['68']['outer_gallery_segments']):
 edge=sec['edge']; tenant=sec['tenant']
 if not ((edge==9 and tenant=='Переход северного торца') or (edge in (26,27) and 'КОТОПЁС' in tenant)):continue
 A,B=sec['outer_landing_line'];C,D0=sec['floor_outer_line']
 normal=unit(sub(mix(A,B,.5),mix(C,D0,.5)));length=mag(sub(B,A))
 if length<.1:continue
 depth=1.95 if edge==9 else 1.0
 # Symmetric curb-free band flush with the 45 mm landing, ending in the old
 # walkway. Its outer strip is only 25 mm higher.
 for lo,hi,ht in [(0,.52,.055),(.52,depth,.08)]:
  poly('68_Measured_toe_'+str(edge)+'_'+str(k),[add(A,mul(normal,lo)),add(B,mul(normal,lo)),add(B,mul(normal,hi)),add(A,mul(normal,hi))],ht)
# Reserve real geometry and collision tests around it. Sheltered porches are
# mesh components of the buildings, not new surface stamps.
reserved=[]
def mask(poly):reserved.append(simplify(poly))
mask([surf(b,p) for p in r]);mask([surf(a,q) for q in a['local']]);mask([add((g['pivot'][0],g['pivot'][2]),q) for q in g['ring']])
for j,items,depth,width,levelV in [(b,bp,2.42,5.35,.78),(a,ap['entrances'],3.72,4.0,2.04)]:
  for record in items:
    W=width if j==b else (3.15 if record['number']==3 else 3.80)
    mask([socket(j,record,u,v) for u,v in [(-W/2,0),(W/2,0),(W/2,depth),(-W/2,depth)]])
    L,H=record['lower'],record['high'];end=add(L,sub(L,record['low']));uvs=[end,H]
    centerline=[socket(j,record,*q) for q in uvs];left=railpoints(centerline,.685);right=railpoints(centerline,-.685)
    mask(left+list(reversed(right)))
    # Protect the 0.42 m-high upper platform, both ordinary and angled variant.
    top,hi=record['top'],record['high'];corner=record['corner']
    connected=[socket(j,record,*q) for q in (hi,corner,top)];connected.append(socket(j,record,-W*.5,levelV))
    connected=simplify(connected)
    if len(connected)>1:
      ll,rr=railpoints(connected,.70),railpoints(connected,-.70)
      for k in range(len(connected)-1):mask([ll[k],ll[k+1],rr[k+1],rr[k]])
    cx,cz=record['planter']
    mask([socket(j,record,cx+u,cz+v) for u,v in [(-.62,-.51),(.62,-.51),(.62,.51),(-.62,.51)]])
mask([socket(a,clinic,u,v) for u,v in [(-3.35,0),(2.28,0),(2.28,5.07),(-3.35,5.07)]])
def trimx(P,bound,sign):
    out=[]
    for a0,b0 in zip(P,P[1:]+P[:1]):
        d,f=sign*(a0[0]-bound),sign*(b0[0]-bound)
        if d>=0:out.append(a0)
        if (d>=0)!=(f>=0):out.append(mix(a0,b0,d/(d-f)))
    return out
for i in range(10,35):
    if i==26:continue
    high=5.8 if i>=34 else 5.08
    P=[edge_at(i,0,.0),edge_at(i,1,.0),edge_at(i,1,high),edge_at(i,0,high)]
    for low,highx in [(-200,-49.3367-3.86),(-49.3367+3.86,39.2654-3.86),(39.2654+3.86,200)]:
        Q=trimx(trimx(P,low,1),highx,-1)
        if len(Q)>2:mask([surf(b,p) for p in Q])
for sec in Acs['68']['outer_gallery_segments']:
  if sec['edge'] not in (9,26):continue
  A,B=sec['outer_landing_line']; C,D0=sec['floor_outer_line']
  # Restrict mask precisely to the original front steps; do not extend it
  # past the angled transition and cut a false strip out of the approach.
  mask([A,B,D0,C])
# Explicit reserved playground pad, rounded corners handled in its own asset.
mask([(1116.155,2005.084),(1093.437,1947.295),(1130.543,1958.609)])
# Native convex fragments. Clip each shape against existing footprints first,
# then eliminate coplanar ribbon intersections/self overlaps. No editor package
# dependencies: the ear and half-plane operations work solely on a local patch.
def cross(p,q):return p[0]*q[1]-p[1]*q[0]
def orient(p):return sum(cross(sub(v,p[0]),sub(w,p[0])) for v,w in zip(p,p[1:]+p[:1]))
def white(p):
  p=simplify(p)
  if len(p)<3:return []
  q=[]
  for i,V in enumerate(p):
    u=sub(V,p[i-1]);v=sub(p[(i+1)%len(p)],V)
    if abs(cross(u,v))>1e-8*max(1,mag(u)*mag(v)):q.append(V)
  return q if len(q)>2 and abs(orient(q))>1e-8 else []
def convex(p):return all(cross(sub(V,p[i-1]),sub(p[(i+1)%len(p)],V))>=-1e-7 for i,V in enumerate(p))
def triangles(ps):
  p=white(ps)
  if len(p)<3:return
  if orient(p)<0:p.reverse()
  if convex(p):yield p;return
  while len(p)>3:
    for i,b in enumerate(p):
      a,c=p[i-1],p[(i+1)%len(p)]
      if cross(sub(b,a),sub(c,b))<=1e-8:continue
      vs=[v for j,v in enumerate(p) if j not in ((i-1)%len(p),i,(i+1)%len(p))]
      if any(min(cross(sub(b,a),sub(v,a)),cross(sub(c,b),sub(v,b)),cross(sub(a,c),sub(v,c)))> -1e-7 for v in vs):continue
      yield [a,b,c];p.pop(i);break
    else:raise ValueError(('Invalid ring',p))
  yield p
def cut(p,a,b,keep):
  d=sub(b,a)
  def side(q):return cross(d,sub(q,a))*keep
  out=[]
  for u,v in zip(p,p[1:]+p[:1]):
    uS,vS=side(u),side(v)
    ui,vi=uS>=-1e-9,vS>=-1e-9
    if ui:out.append(u)
    if ui!=vi:out.append(mix(u,v,max(0,min(1,uS/(uS-vS)))))
  return white(out)
def minus(p,h):
  rem=p;rs=[]
  for a,b in zip(h,h[1:]+h[:1]):
    old=rem;rem=cut(old,a,b,1)
    if not rem:return [p]
    other=cut(old,a,b,-1)
    if other:rs.append(other)
  return rs
def box(p):return min(t[0] for t in p),min(t[1] for t in p),max(t[0] for t in p),max(t[1] for t in p)
def contact(a,b):return a[0]<b[2]-1e-7 and a[1]<b[3]-1e-7 and a[2]>b[0]+1e-7 and a[3]>b[1]+1e-7
out=[];solid=[];original=[]
for P in Acs['68']['arches']:
 cs=P['courtyard_paving_end_line'];ts=P['street_paving_end_line'];reserved.append([cs[0],cs[1],ts[1],ts[0]])
reserved.append(Acs['68']['BegemagRamp']['ramp_lower_platform_corners'])
for h in reserved:
 for p in triangles(h):solid.append((box(p),p))
for name,mat,y,p in sorted(records,key=lambda item:item[2]):
  for t in triangles(p):
    B=box(t);R=[t]
    for C,h in solid:
      if not contact(B,C):continue
      R=[z for q in R for z in (minus(q,h) if contact(box(q),C) else [q])]
      if not R:break
    if not R:continue
    for q in R:
      Q=white([tuple(xy(P)) for P in q])
      if not Q or area(Q)<.0006:continue
      out.append(dict(name=name,material=mat,elevation=y,polygon=Q))
    solid.append((B,t))
(STAGE/'sidewalks.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n')
if args.diagnostics:
  args.diagnostics.mkdir(exist_ok=True,parents=True)
  (args.diagnostics/'sockets_world.json').write_text(json.dumps(sockets,indent=2))
  (args.diagnostics/'paths_world.json').write_text(json.dumps(paths,indent=2))
print('pedestrian footprints:',len(out),'area:',round(sum(area(obj['polygon']) for obj in out),2),'square meters')
print('socket groups:',len(sockets))

# Final lowered-edge verge strips.
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def add(a,b):return (a[0]+b[0],a[1]+b[1])
def mul(a,x):return (a[0]*x,a[1]*x)
def dseg(p,v,w):
 u=sub(w,v);r=sub(p,v);k=max(0,min(1,(r[0]*u[0]+r[1]*u[1])/max(1e-12,u[0]**2+u[1]**2)))
 return math.hypot(r[0]-k*u[0],r[1]-k*u[1])
def contains(p,poly):
 inside=False;x,z=p
 for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
  if (b>z)!=(d>z) and x<(c-a)*(z-b)/(d-b)+a:inside=not inside
 return inside
walks=M(STAGE/'sidewalks.json')
# Sample at endpoints and sides in world space; reject any hint of an adjacent
# paved branch, driveway, underpass, or usable ramp. Only the verge side gets a
# curb (not the opposite street side, which is an at-grade walking route).
avoid=[('road',r['polygon']) for layer in ('outer_roads.json','inner_roads.json') for r in M(DATA/layer) if r['material']=='Road']
avoid+= [(r['name'],r['polygon']) for r in walks]
socks=[]
for building in ('68','68A'):
 for e in Acs[building]['entrances']:socks+= [e['ramp_exit_center'],e['step_center']]
 for a in Acs[building]['arches']:socks+=[a['street_paving_end_center'],a['courtyard_paving_end_center']]
def box(p):return min(q[0] for q in p),max(q[0] for q in p),min(q[1] for q in p),max(q[1] for q in p)
avoid=[(n,p,box(p)) for n,p in avoid]
def nearby(p,b,t):return b[0]-t<p[0]<b[1]+t and b[2]-t<p[1]<b[3]+t
out=[];total=0
for name,side,half in [('68_Shops_parking_sidewalk',-1,1.3),('68A_Inside_spine',1,1.125),('68A_Clinic_sidewalk',-1,1.05),('68A_Garden_walk',1,.95),('68_Courtyard_spine',1,1.2)]:
 pts=paths[name]
 for i,(A,B) in enumerate(zip(pts,pts[1:])):
  v=sub(B,A);L=math.hypot(*v)
  if L<6:continue
  t=mul(v,1/L);n=mul((-t[1],t[0]),side)
  def P(s,w):return add(add(A,mul(t,s)),mul(n,half+w))
  def green(s):
   p=P(s,.22)
   if any(math.dist(sok,p)<2.5 for sok in socks):return False
   for k,q,b in avoid:
    if k==name or not nearby(p,b,1.15):continue
    if contains(p,q) or min(dseg(p,v,w) for v,w in zip(q,q[1:]+q[:1]))<1.10:return False
   return True
  # Survey only the middle of known green margins, not close to open junctions.
  u0=max(1.35,L*.1);u1=min(L-1.35,L*.9)
  if u1-u0<2.2: continue
  pieces=max(1,int((u1-u0)/.32));r=0
  ok=[green(u0+(u1-u0)*j/pieces) for j in range(pieces+1)]+[False]
  for j,can in enumerate(ok):
   if can:continue
   if j-r>=3:
    low=u0+(u1-u0)*r/pieces;high=u0+(u1-u0)*(j-1)/pieces
    if high-low>2.2:
     q=[P(low,.0),P(low,.16),P(high,.16),P(high,.0)]
     out.append(dict(name='VergeCurb_'+name+'_%d_%d'%(i,r),material='Curb',elevation=.17,polygon=[[round(x,4),round(y,4)] for x,y in q]));total+=high-low
   r=j+1
(STAGE/'sidewalk_curbs.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
print(len(out),'verge strips,',round(total,1),'m; all are 16cm wide, 5cm above the adjacent walk.')
