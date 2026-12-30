import bpy,json,hashlib,math
from pathlib import Path
D=Path(__file__).resolve().parents[1];O=D/'output';src=D/'source';I='House_326932763648'
def load(p):
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete();bpy.ops.import_scene.fbx(filepath=str(p));return [o for o in bpy.context.scene.objects if o.type=='MESH']
def collision(oo):
 o=next(x for x in oo if x.name.endswith('_Collision'));v=[tuple(o.matrix_world@p.co) for p in o.data.vertices];o.data.calc_loop_triangles();tris=[]
 for tri in o.data.loop_triangles:tris.append(tuple(sorted(tuple(round(a,4) for a in v[i]) for i in tri.vertices)))
 return sorted(tris),dict(v=v,f=[tuple(p.vertices) for p in o.data.polygons])
base,raw=collision(load(src/'live-original.fbx'));(src/'preserved-collision.json').write_text(json.dumps(raw));objects=load(O/(I+'.fbx'));new,_=collision(objects);assert new==base
rows=[]
for o in objects:
 assert all(math.isfinite(a) for p in o.data.vertices for a in p.co)
 o.data.calc_loop_triangles();zero=sum(p.area<1e-8 for p in o.data.loop_triangles);uv=o.data.uv_layers.active
 assert not zero and (o.name.endswith('_Collision') or uv is not None)
 if uv:assert all(-.0001<=a<=1.0001 for x in uv.data for a in x.uv)
 rows.append(dict(name=o.name,triangles=len(o.data.loop_triangles),materials=[m.name for m in o.data.materials],zeroArea=zero))
r={'collisionTrianglesBefore':len(base),'collisionTrianglesAfter':len(new),'identicalCollisionWorldFacesAt0_1mm':True,'objects':rows,'nativeUnityRun':False,'fbxSHA':hashlib.sha256((O/(I+'.fbx')).read_bytes()).hexdigest()}
(O/'qa.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
