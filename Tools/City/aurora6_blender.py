"""Blender 5.3: import exact native staging mesh into editable blend and FBX preview.
No Unity asset changes. Run with blender -b -t 2 -P Tools/City/aurora6_blender.py.
"""
from pathlib import Path
import bpy,struct,json,math,os
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
R=Path(__file__).resolve().parents[2]; D=R/'Game/Assets/City/Buildings/Aurora6';S=R/'Game/Assets/Editor/CityBuild/Aurora6Facade.bytes'; OUT=Path(os.environ.get('AURORA_OUT',str(R/'Art/Blender')));OUT.mkdir(parents=True,exist_ok=True)
M=json.loads((R/'aurora6-metrics.json').read_text());o=M['worldPivot']; H=M['buildingHeight']
bpy.ops.wm.read_factory_settings(use_empty=True)
mat=bpy.data.materials.new('Aurora6Atlas');mat.use_nodes=True;nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.82
tex=nt.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(os.environ.get('AURORA_TEXTURE',str(D/'Aurora6Atlas.png')));tex.image.pack();nt.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
coords=lambda p:(-p[0],-p[2],p[1]) # right-handed Blender; Unity-facing text preserved
objects=[]
def mesh(name,v,idx,uv):
 me=bpy.data.meshes.new(name);me.from_pydata([coords(p)for p in v],[],[(a,c,b)for a,b,c in idx]);me.update();obj=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(obj);me.materials.append(mat)
 layer=me.uv_layers.new(name='Atlas');
 for poly in me.polygons:
  for li in poly.loop_indices:layer.data[li].uv=uv[me.loops[li].vertex_index]
 objects.append(obj);return obj
with S.open('rb') as f:
 assert f.read(4)==b'AUR6';f.read(4)
 for i in range(2):
  nv,ni=struct.unpack('<ii',f.read(8));data=list(struct.iter_unpack('<5f',f.read(nv*20)));ix=list(struct.iter_unpack('<3i',f.read(ni*4)));vv=[a[:3]for a in data]
  # Remove only degenerate faces as the Unity assembler does.
  ix=[(a,b,c)for a,b,c in ix if (Vector(vv[b])-Vector(vv[a])).cross(Vector(vv[c])-Vector(vv[a])).length_squared>1e-12]
  obj=mesh('Aurora6_LOD'+str(i),vv,ix,[a[3:]for a in data]);obj.hide_render=bool(i);obj.hide_set(bool(i))
 n=struct.unpack('<i',f.read(4))[0];boxes=list(struct.iter_unpack('<7f',f.read(n*28)))
r=[Vector((x-o[0],-(z-o[1]),H))for x,z in M['KMC1Ring']];tri=tessellate_polygon([r]); # Blender version returns tuples of indices.
tri=[tuple(t) if isinstance(t[0],int) else tuple(r.index(v)for v in t)for t in tri];
# Preserve up-facing roof.
tri=[(a,b,c) if (r[b]-r[a]).cross(r[c]-r[a]).z>0 else (a,c,b)for a,b,c in tri]
# Same visible exact underlying wall shell as native BuildPrefab, with open portal.
rv=[(p.x,H,-p.y)for p in r];ri=list(tri);rr=M['KMC1Ring'];arch={0:5.2422942388,6:77.5132667732};aw=4.7;ah=5.55
def ep(i,u,y):
 a,b=rr[i],rr[(i+1)%10];L=math.dist(a,b);return (a[0]-o[0]+(b[0]-a[0])*u/L,y,a[1]-o[1]+(b[1]-a[1])*u/L)
def wall(i,l,h,y0,y1):
 p=len(rv);rv.extend([ep(i,l,y0),ep(i,l,y1),ep(i,h,y1),ep(i,h,y0)]);ri.extend([(p,p+1,p+2),(p,p+2,p+3)])
for i in range(10):
 L=math.dist(rr[i],rr[(i+1)%10])
 if i in arch:
  a=arch[i]-aw/2;b=arch[i]+aw/2;wall(i,0,a,0,H);wall(i,b,L,0,H);wall(i,a,b,ah,H)
 else:wall(i,0,L,0,H)
roof=mesh('Aurora6_VisualUnderlay',rv,ri,[(.8125,.8125)]*len(rv))
# Simplified independent collision boxes; visible only in Blender's collision collection.
col=bpy.data.collections.new('Physics boxes');bpy.context.scene.collection.children.link(col);col.hide_render=True
for i,(x,y,z,sx,sy,sz,yaw) in enumerate(boxes):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(-x,-z,y),rotation=(0,0,math.radians(yaw)));ob=bpy.context.object;ob.name='Physics_%02d'%i;ob.dimensions=(sx,sz,sy);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);bpy.context.scene.collection.objects.unlink(ob);col.objects.link(ob);ob.hide_render=True;ob.hide_set(True);ob.display_type='WIRE'
# Save source with high-detail and far representations. FBX uses original metres and all visual meshes.
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Aurora6.blend'))
bpy.ops.object.select_all(action='DESELECT')
for ob in objects:ob.hide_set(False);ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(OUT/'Aurora6.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
objects[1].hide_render=True;objects[1].hide_set(True)
# Render only model, plus a neutral ground plane for shadows; no invented courtyard details.
bpy.ops.mesh.primitive_plane_add(size=600,location=(0,0,-.035));g=bpy.context.object;gm=bpy.data.materials.new('Preview_ground');gm.diffuse_color=(.29,.34,.25,1);g.data.materials.append(gm)
world=bpy.data.worlds.new('Overcast sky');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs[0].default_value=(.63,.72,.82,1);world.node_tree.nodes.get('Background').inputs[1].default_value=.75;bpy.context.scene.world=world
bpy.ops.object.light_add(type='SUN',location=(80,-30,100));sun=bpy.context.object;sun.rotation_euler=(math.radians(24),math.radians(-35),math.radians(-35));sun.data.energy=2.2;sun.data.angle=math.radians(15)
bpy.ops.object.camera_add();cam=bpy.context.object;bpy.context.scene.camera=cam
scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=1200;scene.render.resolution_y=720;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX';cam.data.clip_end=1600
if hasattr(scene,'eevee'):scene.eevee.taa_render_samples=12
# Orthographic survey shot and perspective actual arch approach; a third storefront framing.
def look(name,pos,target,lens=None,ortho=None):
 cam.location=Vector((-pos[0],pos[1],pos[2]));cam.rotation_euler=(Vector((-target[0],target[1],target[2]))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO' if ortho else 'PERSP';cam.data.ortho_scale=ortho or 180;cam.data.lens=lens or 42;scene.render.filepath=str(Path(os.environ.get('AURORA_PREVIEW_DIR',str(R)))/name);bpy.ops.render.render(write_still=True)
look('preview-overview.png',(130,-155,140),(0,0,10),ortho=190)
look('preview-arch.png',(-82.2,-9.9,2.1),(-63.79,.156,5.2),lens=27)
look('preview-cdek.png',(-32.8,-15.0,2.0),(-39.55,-18.85,1.8),lens=38)
look('preview-kb.png',(-4.5,-74.7,2.0),(-13.0,-61.9,2.0),lens=28)
