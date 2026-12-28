import bpy,sys,math,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).parent
N={'Noginskaya8':2,'Tsimlyanskaya6A':2,'Tsimlyanskaya6':2,'QuarterEastAnnex98025707':5,'QuarterEastAnnex98025690':1,'QuarterEastCourtyard592315834':1};names=list(N);keys=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else names
for n in keys:
 if n not in names:continue
 bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models'/(n+'.blend')))
 stats=json.load(open(ROOT/'models'/(n+'.json')));scene=bpy.context.scene
 obj=[o for o in scene.objects if o.type=='MESH'];coords=[Vector(v.co) for o in obj for v in o.data.vertices if not o.name.endswith('_Collision')]; minx=min(x.x for x in coords);maxx=max(x.x for x in coords);miny=min(x.y for x in coords);maxy=max(x.y for x in coords);maxz=max(x.z for x in coords);C=Vector(((minx+maxx)/2,(miny+maxy)/2,maxz*.47));
 bpy.ops.mesh.primitive_plane_add(size=350, location=(0,0,-.045));g=bpy.context.object;g.name='PREVIEW ONLY · asphalt';mat=bpy.data.materials.new('preview paving');mat.diffuse_color=(.21,.20,.18,1);mat.use_nodes=True;mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.19,.18,.16,1);mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.9;g.data.materials.append(mat)
 world=bpy.data.worlds.new('Daylight');scene.world=world;world.use_nodes=True;bg=world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.54,.66,.82,1);bg.inputs[1].default_value=.7
 bpy.ops.object.light_add(type='SUN',location=(10,-15,25));sun=bpy.context.object;sun.rotation_euler=(math.radians(34),math.radians(-26),math.radians(148));sun.data.energy=2.3;sun.data.angle=math.radians(7)
 bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.lens=34;cam.data.clip_end=800
 scene.render.engine='CYCLES';scene.cycles.samples=20;scene.cycles.use_denoising=False;scene.render.resolution_x=1200;scene.render.resolution_y=750;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
 # Front camera located outward from real public façade, oriented with slight skew. Direction from exact edge normal.
 r=stats['footprint'];i=N[n];a=Vector((r[i]['x'],-r[i]['y'],0));b=Vector((r[(i+1)%len(r)]['x'],-r[(i+1)%len(r)]['y'],0));t=(b-a).normalized();out=Vector((-t.y,t.x,0));L=(b-a).length;mid=(a+b)/2
 front_target=mid+Vector((0,0,maxz*.50));dist=max(14,L*1.3,max(maxx-minx,maxy-miny)*1.30)
 views=[('front',mid+out*dist-t*max(L*.13,max(maxx-minx,maxy-miny)*.34)+Vector((0,0,maxz*.58)),front_target),('detail',mid+out*max(7,L*.20)+t*L*.18+Vector((0,0,2.1)),mid+t*L*.17+Vector((0,0,maxz*.31)))];
 if n=='Noginskaya8':views.append(('north',C+Vector((.49,-.87,0))*62+Vector((0,0,20)),C))
 for view,point,target in views:
  cam.location=point;cam.rotation_euler=(target-point).to_track_quat('-Z','Y').to_euler(); cam.data.lens=39 if view=='front' else (32 if view=='rear' else 30)
  scene.render.filepath=str(ROOT/'preview'/(n+'-'+view+'.png'));bpy.ops.render.render(write_still=True)
