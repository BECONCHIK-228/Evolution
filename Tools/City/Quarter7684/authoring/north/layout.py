from pathlib import Path
import math,json
ROOT=Path(__file__).resolve().parents[1]
COLOURS={'cream':(212,194,147),'offwhite':(216,211,196),'rust':(190,98,63),'salmon':(199,139,112),'brown':(151,113,97),'base':(137,139,137),'cap':(110,113,110),'metal':(125,132,129),'door':(70,80,74),'silver':(193,194,186),'black':(60,55,49),'light':(224,219,199),'roof':(89,91,92),'gray':(128,130,130),'yellow':(213,190,135),'blue':(50,91,112)}
SPECS={'80':(0,[.152,.472,.792],3,14),'82':(1,[.137,.503,.849],3,9),'82А':(2,[.115,.375,.63,.89],4,13)}
def label(k):return 'Shakhterov'+k.replace('А','A')
def house(k):
 raw=json.loads((ROOT/'source'/('house-'+k+'.json')).read_text()); ring=raw['rings'][0]; edges=[]
 main,entries,count,n0=SPECS[k]
 observed=json.loads((ROOT/'source'/'yandex-entrances.json').read_text())[k]
 a,b=ring[main],ring[(main+1)%4];E=math.dist(a,b);tx=(b[0]-a[0])/E;tz=(b[1]-a[1])/E
 coords=[((o['coordinates'][0]-86.106)*111320*math.cos(math.radians(55.387)),(o['coordinates'][1]-55.387)*111320) for o in observed]
 entries=[((x-raw['pivot'][0]-a[0])*tx+(z-raw['pivot'][2]-a[1])*tz)/E for x,z in coords]
 n=14 if k=='80' else 9 if k=='82' else 13
 for i in range(4):
  a,b=ring[i],ring[(i+1)%4]; L=math.dist(a,b); islong=L>45; axis=(i-main)%4; outer=axis==2; bays=[]; doors=[]
  if islong:
   if not outer:
    # paired room bays with stair cores, Loggia stacks aligned beside each core
    seq=[]
    dss=[x*L for x in entries];cuts=[0]+[(a+b)/2 for a,b in zip(dss,dss[1:])]+[L]
    for j,s in enumerate(dss):
     half=1.5;u,v=cuts[j],cuts[j+1];seq+= [(u,s-half,'rooms'),(s-half,s+half,'stair'),(s+half,v,'porchrooms')];doors.append(dict(s=s,z=.34,d=1.52,w=2.1,kind='residential',method='Yandex Maps public entrance registry '+observed[j]['name']+'; map pin projected onto KMC1 wall; bearing '+str(observed[j]['azimuth'])+' deg; height approximate'))
   else:
    seq=[];span=L/n
    for j in range(n):
     cat='loggia' if k=='80' or (j%3!=1) else 'rooms';seq.append((j*span,(j+1)*span,cat))
   for j,(u,v,c) in enumerate(seq):
    if v-u<.15:continue
    wid=v-u
    if c=='porchrooms':
     if wid>5.3:
      cut=u+wid*.61;bays += [(u,cut,'loggia'),(cut,v,'rooms')]
     else: bays.append((u,v,'loggia'))
    else:bays.append((u,v,c))
  else:bays=[(0,L,'end')]
  if k=='82' and i==3:
   # The business is at the southeast extremity of the long south face. Edge3 runs NW→SE.
   doors.append(dict(s=L-1.6,z=1.67,d=1.44,w=1.63,kind='commercial',method='2025 street image + mapped Po Krasote; threshold approximate'))
  if k=='82А' and i==main:
   # Cream glazed annex at southwest end seen in front of blind south gable.
   doors.append(dict(s=L-3,z=.19,d=2.28,w=2.5,kind='annex',method='visible annex; tenant not assigned'))
  if islong:
   atlas=(8,8,2040,660) if axis==0 else (8,676,2040,1328)
  else:atlas=(8,1340,382,1992) if axis==1 else (398,1340,772,1992)
  wins=[]; doors.sort(key=lambda d:d['s'])
  for j,(u,v,c) in enumerate(bays):
   if c=='end':continue
   wid=v-u;dep=.34 if c=='loggia' else 0
   for fl in range(10):
    y=.57+fl*2.85
    if c=='loggia':
     count=2 if wid>6.25 else 1;ww=wid/count
     for ll in range(count):
      mid=u+(ll+.5)*ww;w=ww-.44;wins.append((mid-w/2,mid+w/2,y+.70,y+2.42,dep, max(3,round(w/.97)),'loggia',fl,j))
    elif c=='stair':
     if fl==0:continue
     mid=(u+v)/2; wins.append((mid-.56,mid+.56,y+.22,y+1.53,0,2,'stair',fl,j))
    else:
     count=max(1,round(wid/3));ww=wid/count;w=min(1.48,ww*.64)
     for ll in range(count):
      mid=u+(ll+.5)*ww;wins.append((mid-w/2,mid+w/2,y+.74,y+2.12,0,2,'room',fl,j))
  wins=[z for z in wins if not any(z[7]==0 and z[0]<d['s']+d['w']*.62 and z[1]>d['s']-d['w']*.62 for d in doors)]
  e=dict(i=i,L=L,a=a,b=b,axis=axis,bays=bays,doors=doors,windows=wins,atlas=atlas);edges.append(e)
 return raw,edges
def shadow_hull80(raw):
 # Exact intersection of inward offset half-planes, not an axis-aligned or protruding world box.
 ring=raw['rings'][0]
 def inset(amount):
  shifted=[]
  for a,b in zip(ring,ring[1:]+ring[:1]):
   x,z=b[0]-a[0],b[1]-a[1];L=math.hypot(x,z);v=(-z*amount/L,x*amount/L)
   shifted.append(((a[0]+v[0],a[1]+v[1]),(x,z)))
  pts=[]
  for i,(p,u) in enumerate(shifted):
   q,v=shifted[i-1];t=((q[0]-p[0])*v[1]-(q[1]-p[1])*v[0])/(u[0]*v[1]-u[1]*v[0])
   pts.append((p[0]+u[0]*t,p[1]+u[1]*t))
  return pts
 # Ground level must remain behind the real recessed facade plinth (-0.37 m); the upper ring stays behind the deepest glazing (-0.115 m).
 groups=[(inset(.455),-.08),(inset(.455),.91),(inset(.18),.91),(inset(.18),29.44)]
 return [(x,-z,h) for points,h in groups for x,z in points]
def point(e,s,d,z): 
 ax,az=e['a'];bx,bz=e['b'];tx=(bx-ax)/e['L'];tz=(bz-az)/e['L'];return ax+tx*s+tz*d,-(az+tz*s-tx*d),z
def wp(raw,e,s,d,z):
 x,y,h=point(e,s,d,z);return [round(raw['pivot'][0]+x,4),round(h,4),round(raw['pivot'][2]-y,4)]
def store_path(raw,e,d):
 s=d['s'];z=d['z'];b=s+.8
 # Local y is relative to architectural pivot, not the height of sloped yard terrain.
 return [wp(raw,e,s1,d1,h) for s1,d1,h in [(b+(i+.50)*.3,1.43,z*(10-i)/11+.025) for i in reversed(range(11))]+[(b-.10,1.43,z),(s+.02,1.43,z),(s+.02,.86,z),(s,.22,z)]]
def entry_manifest(k):
 raw,edges=house(k);return [dict(edge=e['i'],s=d['s'],kind=d['kind'],toeWorld=wp(raw,e,d['s']+(4.10 if d['kind']=='commercial' else 0),d['d'],.075),thresholdWorld=wp(raw,e,d['s'],0,d['z']),width=d['w'],basis=d['method'],walkPathSamples=store_path(raw,e,d) if d['kind']=='commercial' else []) for e in edges for d in e['doors']]
if __name__=='__main__':
 report={k:entry_manifest(k) for k in SPECS};(ROOT/'reference'/'entrances-world.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
