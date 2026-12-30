import bpy,json,math
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parents[1];O=D/'output';src=D/'source';I='House_326932763648'
def inspect(p):
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete();bpy.ops.import_scene.fbx(filepath=str(p));result={}
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  o.data.calc_loop_triangles();V=[tuple(round(n,4) for n in (o.matrix_world@x.co)) for x in o.data.vertices]
  ts=[]
  for t in o.data.loop_triangles:ts.append(tuple(sorted(V[i] for i in t.vertices)))
  result[o.name]=Counter(ts);assert all(t.area>1e-8 for t in o.data.loop_triangles)
 return result
a=inspect(src/'base.fbx');b=inspect(O/(I+'.fbx'));rows=[]
assert set(a)==set(b)
for name in a:
 assert not (a[name]-b[name]),(name,'lost base faces')
 d=b[name]-a[name]
 if name.endswith('_Collision'):assert not d
 else:
  orig=set(v for tri in a[name] for v in tri);assert all(v in orig for tri in d for v in tri),(name,'new vertex positions')
 rows.append(dict(name=name,preservedTriangles=sum(a[name].values()),onlyReversedCoincidentAdditional=sum(d.values())))
r=json.load(open(O/'manifest.json'));r['fbxReimportQA']=rows;json.dump(r,open(O/'manifest.json','w'),indent=2);print(rows)
