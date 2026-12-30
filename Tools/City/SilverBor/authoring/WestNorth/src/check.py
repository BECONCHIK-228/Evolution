from pathlib import Path
import math,sys,hashlib,bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout import *
def verify(d):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 path=root/d['fbx'];assert hashlib.sha256(path.read_bytes()).hexdigest()==d['sha256']
 bpy.ops.import_scene.fbx(filepath=str(path),use_custom_normals=False)
 scene=bpy.context.scene
 objects={ob.name.split('_')[-1]:ob for ob in scene.objects if ob.type=='MESH'}
 assert len(objects)==3 and set(objects)==set(d['triangles'])
 for tag,ob in objects.items():
  m=ob.data
  assert [a.name for a in m.materials]==[d['materialSpecs'][0]['name']]
  assert len(m.uv_layers)==1 and all(0<u<1 and 0<v<1 for u,v in (a.uv for a in m.uv_layers.active.data))
  assert min(p.area for p in m.polygons)>1.e-7
  assert sum(len(p.vertices)-2 for p in m.polygons)==d['triangles'][tag]
 c=objects['Collision'];M=c.matrix_world;inv=M.inverted();col=c.evaluated_get(bpy.context.evaluated_depsgraph_get());cx,_,cz=d['pivotWorld']
 pts=[M@v.co for v in c.data.vertices]
 err=max(min(math.hypot(v.x-x+cx,v.y+z-cz) for v in pts) for x,z in d['kmcPolygonXZ'])
 assert err<.001,err
 hits=0;miss=0
 def test(x,z,h,y=2.2):
  nonlocal hits,miss
  hit,pos,normal,_=col.ray_cast(inv@Vector((x-cx,cz-z,y)),inv.to_3x3()@Vector((0,0,-1)),distance=1000)
  if h is None:
   assert not hit,(d['code'],x,z,'unexpected ground',M@pos);miss+=1
  else:
   assert hit and abs((M@pos).z-h)<.004 and (M.to_3x3()@normal).z>0,(d['code'],x,z,h,hit,M@pos,normal);hits+=1
 for e in d['entrances']:
  x,h,z=e['thresholdWorld'];u,v=e['outwardXZ'];a=e['landing']
  def sample(s,t,height):test(x+s*u-t*v,z+s*v+t*u,height)
  sample(.18,0,h);sample(a-.06,0,h)
  for j in range(e['steps']-1):sample(a+.31*(j+.5),0,h-.15*(j+1))
  sample(a+.31*e['steps']+.18,0,None)
  if d['floors']==16 and e['kind']=='residential' or e['kind']=='Город мастеров':
   val=8.6 if h>1 else 3.6
   for j in range(1,10):sample(a*.6,(e['width']/2+j*.1*val)*(1 if h>1 else -1),h*(1-j*.1))
 if d['code']=='27':test(cx,cz,None,65)
 a,b=d['kmcPolygonXZ'][:2];_,u,v=seg(a,b)
 test((a[0]+b[0])*.5-v[0],(a[1]+b[1])*.5-v[1],d['roofY'],65)
 print(d['code'],hits,miss,err,flush=True)
 return dict(code=d['code'],id=d['id'],maxKmcErrorMetres=err,hitRays=hits,clearRays=miss)
if __name__=='__main__':
 result=[verify(d) for d in json.load(open(root/'qa/candidate.json'))['models']]
 write('qa/roundtrip.json',result)
