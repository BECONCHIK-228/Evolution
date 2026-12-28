import bpy,sys,math,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).parent
names=['Shakhterov81B','Shakhterov81','Shakhterov81A','Shakhterov81V']; keys=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else names
for n in keys:
 if n not in names:continue
 bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models'/(n+'.blend')))
 stats=json.load(open(ROOT/'models'/(n+'.json')));scene=bpy.context.scene
 obj=[o for o in scene.objects if o.type=='MESH'];coords=[Vector(v.co) for o in obj for v in o.data.vertices if not o.name.endswith('_Collision')]; minx=min(x.x for x in coords);maxx=max(x.x for x in coords);miny=min(x.y for x in coords);maxy=max(x.y for x in coords);maxz=max(x.z for x in coords);C=Vector(((minx+maxx)/2,(miny+maxy)/2,maxz*.47));
 bpy.ops.mesh.primitive_plane_add(size=350, location=(0,0,-.045));g=bpy.context.object;g.name='PREVIEW ONLY · asphalt';mat=bpy.data.materials.new('preview paving');mat.diffuse_color=(.21,.20,.18,1);mat.use_nodes=True;mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.19,.18,.16,1);mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.9;g.data.materials.append(mat)
 world=bpy.data.worlds.new('Daylight');scene.world=world;world.use_nodes=True;bg=world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.54,.66,.82,1);bg.inputs[1].default_value=.7
 bpy.ops.object.light_add(type='SUN',location=(10,-15,25));sun=bpy.context.object;sun.rotation_euler=(math.radians(34),math.radians(-26),math.radians(148));sun.data.energy=2.3;sun.data.angle=math.radians(7)
 bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.lens=34;cam.data.clip_end=800
 scene.render.engine='CYCLES';scene.cycles.samples=28;scene.cycles.use_denoising=False;scene.render.resolution_x=1440;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
 # Front camera located outward from real public façade, oriented with slight skew. Direction from exact edge normal.
 r=stats['footprint'];i={'Shakhterov81B':1,'Shakhterov81':6,'Shakhterov81A':1,'Shakhterov81V':14}[n];a=Vector((r[i]['x'],-r[i]['y'],0));b=Vector((r[(i+1)%len(r)]['x'],-r[(i+1)%len(r)]['y'],0));t=(b-a).normalized();out=Vector((-t.y,t.x,0));L=(b-a).length;mid=(a+b)/2
 front_target=mid+Vector((0,0,maxz*.50));dist=max(29,L*1.45,max(maxx-minx,maxy-miny)*1.32)
 for view,point,target in [('front',mid+out*dist-t*L*.13+Vector((0,0,maxz*.58)),front_target),('rear',C-out*max(maxx-minx,maxy-miny)*1.1 + t*L*.18+Vector((0,0,maxz*.82)),C),('detail',mid+out*max(8,L*.25)+t*L*.18+Vector((0,0,2.1)),mid+t*L*.17+Vector((0,0,maxz*.31)))]:
  cam.location=point;cam.rotation_euler=(target-point).to_track_quat('-Z','Y').to_euler(); cam.data.lens=39 if view=='front' else (32 if view=='rear' else 30)
  scene.render.filepath=str(ROOT/'preview'/(n+'-'+view+'.png'));bpy.ops.render.render(write_still=True)
