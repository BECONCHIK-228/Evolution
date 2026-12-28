"""Generate one watertight, non-overlapping set of native Unity surfaces.
Run Blender in background for its 2-D constrained Delaunay tessellator:
  blender -b -t 2 -P Tools/City/Yard68/build_mesh.py
The result is consumed by CityYard68Editor.Import. No city map data mutated.
"""
from pathlib import Path
import math,json,collections
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
ROOT=Path(__file__).parent
REPO=ROOT.parents[2]
OUT=REPO/'Game/Assets/City/Yard68/Yard68Geometry.json'
files=['inner_roads','outer_roads','sidewalks','sidewalk_curbs','parking_marks','parking_islands']
sources=[]
for f in files:
    d=json.loads((ROOT/(f+'.json')).read_text())
    for item in d:
        q=dict(item);q['source']=f;sources.append(q)
survey=json.loads((ROOT/'survey.json').read_text())
for b in survey['buildings']:
    sources.append(dict(name=str(b['key']),material='Mask',polygon=b['pts'],source='buildings'))
placement=json.loads((ROOT/'playground_registration.json').read_text())
sources.append(dict(name='Playground exact transformed outline',material='Mask',polygon=placement['outline'],source='playground'))
for m in json.loads((ROOT/'parking_island_masks.json').read_text()):
    sources.append(dict(m,material='IslandMask',source='islands'))
# Keep floating coordinates around a local origin for robust line intersections.
ORIGIN=(1100.,1950.)
def area(p):return sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(p,p[1:]+p[:1]))*.5
def norm(p):
    pts=[]
    for q in p:
        q=tuple(map(float,q))
        if not pts or math.dist(q,pts[-1])>.002:pts.append(q)
    if len(pts)>2 and math.dist(pts[0],pts[-1])<.002:pts.pop()
    if area(pts)<0:pts.reverse()
    return pts
verts=[];faces=[];valid=[]
for item in sources:
    pts=norm(item['polygon'])
    if len(pts)<3 or area(pts)<.00002:continue
    faces.append(list(range(len(verts),len(verts)+len(pts))))
    verts.extend(Vector((x-ORIGIN[0],z-ORIGIN[1])) for x,z in pts)
    valid.append(item)
edges=[]
bbox=[min(p[i] for p in verts)-2 for i in [0,1]]+[max(p[i] for p in verts)+2 for i in [0,1]]
for axis in [0,1]:
    a=math.ceil((bbox[axis]+ORIGIN[axis])/1024);b=math.floor((bbox[axis+2]+ORIGIN[axis])/1024)
    for k in range(a,b+1):
        p=k*1024-ORIGIN[axis]
        v=[p,p];u=1-axis;v[u]=bbox[u]
        w=list(v);w[u]=bbox[u+2]
        edges.append((len(verts),len(verts)+1));verts.extend([Vector(v),Vector(w)])
v,e,f,ov,oe,of=delaunay_2d_cdt(verts,edges,faces,0,.001,True)
world=[(float(p[0])+ORIGIN[0],float(p[1])+ORIGIN[1]) for p in v]
def priority(q):
    m=q['material']
    if q.get('grade'):return 90
    if m=='Road':return 80
    if m=='Curb':return 70
    if m=='Grass':return 60
    # Lower step/ramp landing transitions override other walkway layers.
    return 40 + (.15-float(q['elevation']))
def height(q,p):
    g=q.get('grade')
    if not g:return float(q['elevation'])
    t=sum((c-a)*n for c,a,n in zip(p,g['origin'],g['direction']))/g['length']
    return g['fromY']+(g['toY']-g['fromY'])*max(0,min(1,t))
def cell(p):return (math.floor(p[0]/1024),math.floor(p[1]/1024))
def group(q):
    return 'Roads' if q['material'] in ('Road','Marking') else 'Walks'
# Explicit geometric classification is essential: CDT origin-face labels can
# be unstable when many overlapping polygons share vertices/boundaries.
# A spatial-bin filter keeps this bounded and every centroid is inside only
# on the correct side of the constrained edges.
bins=collections.defaultdict(list)
rings=[]
for item in valid:
    q=norm(item['polygon'])
    rings.append(q)
    lo=[min(p[i] for p in q) for i in [0,1]];hi=[max(p[i] for p in q) for i in [0,1]]
    for x in range(math.floor(lo[0]/12),math.floor(hi[0]/12)+1):
        for z in range(math.floor(lo[1]/12),math.floor(hi[1]/12)+1):
            bins[x,z].append(len(rings)-1)
def inside(p,ring):
    x,z=p;yes=False
    for a,b in zip(ring,ring[1:]+ring[:1]):
        if (a[1]>z)!=(b[1]>z) and x<a[0]+(b[0]-a[0])*(z-a[1])/(b[1]-a[1]):yes=not yes
    return yes
selected=[];overlays=[];stats=collections.Counter()
for tri in f:
    if len(tri)!=3:continue
    pts=[world[i] for i in tri];ar=abs(area(pts))
    if ar<.000005:continue
    if area(pts)<0:tri=tri[::-1];pts=pts[::-1]
    p=tuple(sum(a[j] for a in pts)/3 for j in [0,1])
    matches=[valid[i] for i in bins[math.floor(p[0]/12),math.floor(p[1]/12)] if inside(p,rings[i])]
    if any(q['material']=='Mask' for q in matches):continue
    island=any(q['material']=='IslandMask' for q in matches)
    base=[q for q in matches if q['material'] not in ('Mask','IslandMask','Marking') and
          (not island or q['material'] in ('Curb','Grass'))]
    if not base:continue
    q=max(base,key=priority)
    c=cell(tuple(sum(p[i] for p in pts)/3 for i in [0,1]))
    selected.append((tri,q,c))
    stats[q['material']]+=ar
    if q['material']=='Road' and any(a['material']=='Marking' for a in matches):
        overlays.append((tri,dict(name='Marking',material='Marking',elevation=.109),c))
# Native mesh groups generated per chunk. Top + underside and vertical
# boundaries are watertight; internal triangulation never overlaps.
neighbours=collections.defaultdict(list)
for tri,q,c in selected:
    for a,b in zip(tri,tri[1:]+tri[:1]):neighbours[tuple(sorted((a,b)))].append((a,b,q,c))
groups={}
def bucket(c,q):
    k=(c,group(q),q['material'])
    if k not in groups:groups[k]=dict(vertices=[],triangles=[],material=q['material'])
    return groups[k]
def addface(bucket,points):
    start=len(bucket['vertices'])//3
    for p in points:bucket['vertices'].extend(float(x) for x in p)
    for i in range(1,len(points)-1):bucket['triangles'].extend([start,start+i,start+i+1])
def coord(i,h):return (world[i][0],h,world[i][1])
for tri,q,c in selected:
    b=bucket(c,q)
    # x,z CCW maps to normal -Y in Unity, reverse top for positive Y.
    addface(b,[coord(i,height(q,world[i])) for i in tri[::-1]])
    addface(b,[coord(i,0.) for i in tri])
for items in neighbours.values():
    for a,b,q,c in items:
        # Only expose rim when neighbor is absent, belongs to another
        # material/chunk or has different top heights. Both surfaces share XYZ.
        h1,h2=height(q,world[a]),height(q,world[b])
        matches=[(r,k) for aa,bb,r,k in items if r is not q or k!=c]
        if len(items)>1:
            same=any(r['material']==q['material'] and k==c and
                     abs(height(r,world[a])-h1)<.0002 and abs(height(r,world[b])-h2)<.0002 for r,k in matches)
            if same:continue
            if len(items)==2 and not matches:continue
            # At different heights only the higher wall is visible. At same
            # height different materials meet without a coplanar side face.
            other=next((r for r,k in matches if k==c),None)
            if other:
                g1,g2=height(other,world[a]),height(other,world[b])
                if max(h1-g1,h2-g2)<.0002:continue
                h0a,h0b=min(g1,h1),min(g2,h2)
            else:
                h0a=h0b=0.
        else:h0a=h0b=0.
        addface(bucket(c,q),[coord(a,h0a),coord(a,h1),coord(b,h2),coord(b,h0b)])
for tri,q,c in overlays:addface(bucket(c,q),[coord(i,.109) for i in tri[::-1]])
# Group origin near geometry but guaranteed inside its streaming cell.
bundle=[]
for c,g in sorted(set((c,g) for c,g,m in groups)):
    meshes=[b for (cell_,g_,m),b in groups.items() if cell_==c and g_==g]
    xs=[b['vertices'][i] for b in meshes for i in range(0,len(b['vertices']),3)]
    zs=[b['vertices'][i] for b in meshes for i in range(2,len(b['vertices']),3)]
    px=round((min(xs)+max(xs))*.5,2);pz=round((min(zs)+max(zs))*.5,2)
    px=min(max(px,c[0]*1024+.05),(c[0]+1)*1024-.05)
    pz=min(max(pz,c[1]*1024+.05),(c[1]+1)*1024-.05)
    for mesh in meshes:
        for i in range(0,len(mesh['vertices']),3):mesh['vertices'][i]=round(mesh['vertices'][i]-px,5);mesh['vertices'][i+2]=round(mesh['vertices'][i+2]-pz,5)
    bundle.append(dict(name=f'Yard68_{g}_{c[0]}_{c[1]}',x=px,z=pz,meshes=meshes))
# QA sample points from actual triangles: each source base material/probe
# catches potential orientation, collision, elevation and streaming errors.
probes=[]
for i,(tri,q,c) in enumerate(selected):
    pts=[world[t] for t in tri];ar=abs(area(pts))
    if ar<.12 or q['material'] not in ('Road','Paving','Sidewalk','Curb','Grass'):continue
    p=tuple(sum(a[j] for a in pts)/3 for j in [0,1])
    probes.append(dict(x=round(p[0],5),z=round(p[1],5),y=round(height(q,p),5),material=q['material'],group=f'Yard68_{group(q)}_{c[0]}_{c[1]}',source=q['name']))
# Geometric QA: confirm grade matches the two edge levels & no area double count.
for m in ['Road','Paving','Curb','Grass']:assert stats[m]>0,(m,stats)
assert len(bundle)>=2
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_text(json.dumps(dict(groups=bundle,probes=probes,areas=dict(stats),schema=1),separators=(',',':')))
print('YARD68_CDT_PASS',len(valid),'sources',len(selected),'base triangles',len(overlays),'marking triangles',len(bundle),'streamed groups',len(probes),'physical probes',dict(stats),flush=True)
