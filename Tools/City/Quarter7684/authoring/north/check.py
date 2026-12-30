import sys,pathlib,math,json
sys.path.insert(0,str(pathlib.Path(__file__).parent));from layout import *
from mathutils import Vector
from collections import Counter
import bpy
out=[]
for k in SPECS:
 nm=label(k);bpy.ops.wm.read_factory_settings(use_empty=True);raw,edges=house(k)
 bpy.ops.import_scene.fbx(filepath=str(ROOT/'models'/(nm+'.fbx')))
 objects=[o for o in bpy.context.scene.objects if o.type=='MESH']; n=next(o for o in objects if o.name.endswith('_LOD0'));f=next(o for o in objects if o.name.endswith('_LOD1'));c=next(o for o in objects if o.name.endswith('_Collision'))
 imgs=[i for i in bpy.data.images if i.name.endswith('.png')];assert len(imgs)==1;imgs[0].filepath=str(ROOT/'textures'/(nm+'_Facade.png'));imgs[0].reload()
 report={'name':nm,'objects':[o.name for o in objects],'materials':[x.name for x in n.data.materials],'allUV':all(len(o.data.uv_layers)>0 for o in objects),'atlasSize':list(imgs[0].size),'nonzeroFaces':all(p.area>0.0000001 for o in objects for p in o.data.polygons)}
 assert report['allUV'] and report['nonzeroFaces'] and len(objects)==3 and report['atlasSize']==[2048,2048]
 src=[Vector((x,-z,0)) for x,z in raw['rings'][0]];dst=[c.matrix_world@v.co for v in c.data.vertices];err=max(min((v.xy-q.xy).length for v in dst) for q in src);report['maxFootprintErrorMeters']=err;assert err<.005
 ceval=c.evaluated_get(bpy.context.evaluated_depsgraph_get()); worldCollision=c.matrix_world;inv=worldCollision.inverted();up=Vector((0,0,-1))
 def ray(world):
  hit,pos,_,_=ceval.ray_cast(inv@world,inv.to_3x3()@up,distance=55)
  return None if not hit else (worldCollision@pos).z
 report['roofCentreRay']=ray(Vector((0,0,45)));assert abs(report['roofCentreRay']-29.5)<.004
 st=[]
 for e in edges:
  for d in e['doors']:
   s=d['s'];dep=d['d'];z=d['z']
   if d['kind']=='commercial':
    samples=[(s+.55,1.35,z)]+[(s+.8+(i+.50)*.3,1.35,z*(10-i)/11+.025) for i in range(11)]
   else:samples=[(s,dep*.60,z),(s,dep-.15,z/2)]
   for ss,dd,y in samples:
    actual=ray(Vector(point(e,ss,dd,4.2)))
    assert actual is not None and abs(actual-y)<.02,(k,d,ss,dd,actual,y)
    st.append(round(actual-y,5))
 report['verifiedLandingAndStepRays']=len(st); report['maxStepErrorMeters']=max(map(abs,st))
 if k=='80':
  expected=[Vector(p) for p in shadow_hull80(raw)]
  def hullfaces(o):
   vv=[o.matrix_world@v.co for v in o.data.vertices];which={}
   for i,v in enumerate(vv):
    c0=min(range(16),key=lambda j:(v-expected[j]).length)
    if (v-expected[c0]).length<.001:which[i]=c0
   return [[which[i] for i in p.vertices] for p in o.data.polygons if all(i in which for i in p.vertices)]
  test={}
  for o in (n,f):
   faces=hullfaces(o);assert len(faces)>0
   counts=Counter(tuple(sorted((a,b))) for ids in faces for a,b in zip(ids,ids[1:]+ids[:1]))
   assert set(i for ids in faces for i in ids)==set(range(16))
   assert all(v==2 for v in counts.values()),counts
   for ids in faces:
    q=[expected[i] for i in ids];normal=(q[1]-q[0]).cross(q[2]-q[0]);z=sum(v.z for v in q)/len(q)
    if len(set(round(v.z,5) for v in q))==1:outward=Vector((0,0,1 if z>29 else -1))
    else:outward=sum(q,Vector())/len(q)-Vector((0,0,z))
    assert normal.dot(outward)>0
    # Unity's negative X placement reverses winding. With mirrored coordinates and corrected handedness normals, outside must remain outside.
    mr=[Vector((-v.x,v.y,v.z)) for v in reversed(q)];mn=(mr[1]-mr[0]).cross(mr[2]-mr[0]);mo=Vector((-outward.x,outward.y,outward.z))
    assert mn.dot(mo)>0
   test[o.name]={'closedEdgeIncidences':len(counts),'allEdgesDegreeTwo':True,'outwardWinding':True,'mirroredOutwardWinding':True,'vertices':16}
  assert hullfaces(c)==[]
  report['opaqueInternalShadowBacking']=test
 out.append(report)
 c.hide_render=True;f.hide_render=True
 sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=3;sc.cycles.use_denoising=False;sc.cycles.max_bounces=2;sc.render.threads_mode='FIXED';sc.render.threads=2
 sc.render.resolution_x=960;sc.render.resolution_y=480;sc.render.resolution_percentage=100;sc.view_settings.view_transform='Standard'
 sc.world=bpy.data.worlds.new('Exterior sky');sc.world.use_nodes=True;sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.82,.85,.89,1);sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.83
 e=edges[3 if k=='82А' else (SPECS[k][0]+2)%4];ni=Vector(point(e,0,1,0))-Vector(point(e,0,0,0));t=Vector(point(e,1,0,0))-Vector(point(e,0,0,0))
 if k=='82А':
  eo=edges[2];n2=Vector(point(eo,0,1,0))-Vector(point(eo,0,0,0));ni=(ni*.78+n2*.68).normalized();t=Vector((0,0,0))
 bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=(-(ni+Vector((.25,-.25,1.0)))).to_track_quat('-Z','Y').to_euler();sun.data.energy=1.35;sun.data.angle=math.radians(4)
 bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam;look=Vector((0,0,13));cam.location=look+ni*(78 if k=='82А' else 65)+t*19+Vector((0,0,6));cam.rotation_euler=(look-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=25
 # Authoring space reflects Unity's horizontal handedness; render with unmirrored storefront lettering for review.
 sc.use_nodes=False
 sc.render.filepath=str(ROOT/'reference'/(nm+'-blender.png'));bpy.ops.render.render(write_still=True)
 if k=='82':
  e=edges[3];s=e['doors'][0]['s'];look=Vector(point(e,s+.20,.65,2.4));ni=Vector(point(e,0,1,0))-Vector(point(e,0,0,0));t=Vector(point(e,1,0,0))-Vector(point(e,0,0,0));cam.location=look+ni*8+t*4+Vector((0,0,.4));cam.rotation_euler=(look-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=28;sc.render.filepath=str(ROOT/'reference'/'salon-blender.png');bpy.ops.render.render(write_still=True)
(ROOT/'reference'/'roundtrip-qa.json').write_text(json.dumps(out,indent=2));print('QA',out)
