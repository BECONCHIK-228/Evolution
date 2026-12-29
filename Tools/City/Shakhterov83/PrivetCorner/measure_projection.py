import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
w=Path(__file__).parent
d=json.load(open(w/'r13-contract.json'));p=json.load(open(w/'house-83-placement.json'))['pivot'];O=Vector((p[0],p[2]))
P=[Vector(v)-O for v in [d['streetFacadePlane'][0],d['streetFacadePlane'][1],d['northFacadePlane'][1]]]
def measure(v):
 q=Vector((v[0],-v[1]));ds=[]
 for a,b in zip(P,P[1:]):
  u=b-a;ds.append((q-(a+max(0,min(1,(q-a).dot(u)/u.dot(u)))*u)).length)
 return min(ds)
groups={}
for ob in bpy.context.scene.objects:
 if ob.type!='MESH' or not ob.name.startswith('Privet_Corner_'):continue
 k=ob.name.split('__')[0]
 groups[k]=max(groups.get(k,0),max(measure(v.co) for v in ob.data.vertices))
name=sys.argv[sys.argv.index('--')+1]
(w/f'{name}-measured-projection.json').write_text(json.dumps(groups,sort_keys=True,indent=2));print(name,groups)
