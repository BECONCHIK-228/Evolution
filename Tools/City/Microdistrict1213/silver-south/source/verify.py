"""Re-import every delivered FBX, check projected collision shell against the source KMC1 rings including concavities and stepped wings. Save quantitative checks, no Unity assumptions."""
from pathlib import Path
import bpy,math,json,random,hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D=Path(__file__).resolve().parents[3];S=Path(__file__).parent;R=json.loads((S/'geometry.json').read_text());package=json.loads((S/'manifest.json').read_text());rep=[]
def inside(x,z,r):return sum((a[1]>z)!=(b[1]>z) and x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0] for a,b in zip(r,r[1:]+r[:1]))%2==1
def dist(v,a,b):
 t=b-a;l=t.length_squared
 return (v-a-t*max(0,min(1,(v-a).dot(t)/l))).length if l else (v-a).length
for row in package:
 bpy.ops.wm.read_factory_settings(use_empty=True);a=next(k for k,v in R.items() if v['id']==row['id']);f=D/'Game'/row['fbxAsset'];source=D/row['source'];bpy.ops.import_scene.fbx(filepath=str(f),use_image_search=False)
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(objs)==3,(a,len(objs))
 coll=next(o for o in objs if o.name.endswith('_Collision'));m=coll.data;verts=[coll.matrix_world@v.co for v in m.vertices];meshBVH=BVHTree.FromPolygons(verts,[tuple(p.vertices)for p in m.polygons]);ring=R[a]['rings'][0];r2=[Vector(q) for q in ring];probes=0;bad=0;miss=0
 for o in objs:
  assert o.data.uv_layers.active;assert len(o.data.materials)==1;assert len(o.data.polygons)>0
  for v in o.data.vertices:assert all(math.isfinite(x) for x in v.co)
  for uv in o.data.uv_layers.active.data:assert all(.00001<k<.99999 for k in uv.uv),(a,uv.uv)
 corners=[]
 for x,z in ring:
  # Source collision vertex in the exported scene (X,Y,Z) corresponding to x,z footprint, not merely a matching AABB.
  corners.append(min(math.hypot(v.x-x,v.y+z) for v in verts))
 assert max(corners)<.002,(a,max(corners))
 rng=random.Random(int(row['id'])&0xFFFFFFFF);x0=min(x for x,z in ring)-5;x1=max(x for x,z in ring)+5;z0=min(z for x,z in ring)-5;z1=max(z for x,z in ring)+5
 for _ in range(1600):
  x,z=rng.uniform(x0,x1),rng.uniform(z0,z1);pt=Vector((x,z));isIn=inside(x,z,ring);edge=min(dist(pt,u,v) for u,v in zip(r2,r2[1:]+r2[:1]))
  if edge<.035 or abs(x-12)<.02:continue
  hit,n,face,howfar=meshBVH.ray_cast(Vector((x,-z,100)),Vector((0,0,-1)),180);probes+=1
  if isIn:
   nfloor=(row['maximumHeight'] if a not in ('5','7','9') or x<12 else row['minimumHeight'])
   if hit is None:miss+=1
   elif abs(hit.z-nfloor)>.02 or n.z<.99:bad+=1
  elif hit is not None and hit.z>2:bad+=1
 assert not(miss+bad),(a,miss,bad,probes)
 rep.append(dict(address=row['address'],id=row['id'],probes=probes,misses=miss,mismatches=bad,maxCornerDelta=max(corners),sha256FBX=hashlib.sha256(f.read_bytes()).hexdigest(),sha256Blend=hashlib.sha256(source.read_bytes()).hexdigest(),renderMeshes=2,colliderMeshes=1,sharedMaterialsPerMesh=1,triangleCount=row['stats']))
 print('SILVER_VERIFY',row['id'],probes,max(corners),flush=True)
(S/'qa.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2));print('SILVER_TEN_FBX_PASS',len(rep),sum(x['probes'] for x in rep))
