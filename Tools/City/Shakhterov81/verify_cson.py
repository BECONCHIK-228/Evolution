import bpy,json,hashlib,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).parent
p=json.load(open(R/'source/raw/House_89918280704-source.json'));ring=p['rings'][0]['vertices'];q=6;a=Vector((ring[q]['x'],-ring[q]['y'],0));b=Vector((ring[(q+1)%len(ring)]['x'],-ring[(q+1)%len(ring)]['y'],0));t=(b-a).normalized();out=Vector((-t.y,t.x,0))
def V(s,d,z):return a+t*s+out*d+Vector((0,0,z))
def inspect(f):
 bpy.ops.wm.open_mainfile(filepath=str(f));meshes={}
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  m=o.data;m.calc_loop_triangles();faces=[]
  for g in m.polygons:
   v=tuple(sorted(tuple(round(float(x),6) for x in m.vertices[i].co) for i in g.vertices));faces.append((v,m.materials[g.material_index].name))
  meshes[o.name]={'hash':hashlib.sha256(repr(sorted(faces)).encode()).hexdigest(),'triangles':len(m.loop_triangles)}
 trees=[]
 for o in bpy.context.scene.objects:
  if o.type!='MESH' or o.name.endswith('_Collision'):continue
  m=o.data;m.calc_loop_triangles();trees.append((o.name,BVHTree.FromPolygons([v.co.copy() for v in m.vertices],[tuple(u.vertices) for u in m.loop_triangles],all_triangles=True)))
 tests=[]
 for i in range(7):
  s=35.05+i*(42.50-35.05)/6
  for z in [2.78,2.85,2.92,2.99,3.075]:
   dest=V(s,1.305,z);eye=V(s,8.0,1.65);ray=dest-eye;L=ray.length;hits=[]
   for name,B in trees:
    hit=B.ray_cast(eye,ray.normalized(),L+.025)
    if hit[0] is not None:hits.append((hit[3],name))
   best=min(hits) if hits else None;ok=best is not None and best[1].endswith('_Signage') and abs(best[0]-L)<.004
   tests.append({'s':s,'z':z,'targetDistance':L,'closest':best,'visible':ok})
 return {'meshes':meshes,'tests':tests,'visible':sum(x['visible'] for x in tests),'total':len(tests)}
old=inspect(R/'before/Shakhterov81.blend');new=inspect(R/'models/Shakhterov81.blend');changed=[k for k in old['meshes'] if old['meshes'][k]!=new['meshes'].get(k)];result={'before':old,'after':new,'changedMeshes':changed};(R/'cson-qa.json').write_text(json.dumps(result,indent=2));print('CSON',old['visible'],'/',old['total'],'=>',new['visible'],'/',new['total'],'changed',changed,flush=True)
assert new['visible']==new['total'] and old['visible']<new['visible'];assert changed==['Shakhterov81_Entrances'];assert old['meshes']['Shakhterov81_Collision']==new['meshes']['Shakhterov81_Collision']
