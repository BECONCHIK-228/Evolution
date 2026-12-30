"""Render actual packed Blender source, no photo overlays. Usage: Blender -b model.blend -P preview.py -- outdir."""
import bpy,math,sys
from mathutils import Vector
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1]); scene=bpy.context.scene
scene.render.engine='BLENDER_WORKBENCH'; sh=scene.display.shading;sh.light='STUDIO';sh.color_type='TEXTURE';sh.show_shadows=True;sh.show_specular_highlight=False;sh.show_cavity=True;sh.cavity_type='WORLD';sh.cavity_ridge_factor=.85;sh.cavity_valley_factor=.90;sh.show_object_outline=False;sh.background_type='WORLD';world=bpy.data.worlds.new('preview background');scene.world=world;world.color=(.50,.60,.66)
bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-.08));m=bpy.data.materials.new('preview ground');m.diffuse_color=(.31,.37,.31,1);bpy.context.object.data.materials.append(m)
camdata=bpy.data.cameras.new('Preview lens');cam=bpy.data.objects.new('Preview camera',camdata);scene.collection.objects.link(cam);scene.camera=cam;camdata.clip_end=1400
scene.render.resolution_x=1500;scene.render.resolution_y=820;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard';scene.view_settings.exposure=1.15
a=Vector((10.6611,-86.9020,0));b=Vector((-48.405,62.6342,0));t=(b-a).normalized();n=Vector((-t.y,t.x,0))
for nm,s,ys,off,dist,zfocus,eye,ortho in [('front',78,.3,-52,123,14,54,237),('clinic',108,0,-11,52,10,9,65),('north',10,0,-27,61,13,16,69),('court',79,.5,43,-125,14,52,225)]:
 center=a+s*t+n*ys+Vector((0,0,zfocus));pos=a+(s+off)*t+n*dist+Vector((0,0,eye));cam.location=pos;cam.rotation_euler=(center-pos).to_track_quat('-Z','Y').to_euler();camdata.type='ORTHO' if nm in ('front','court') else 'PERSP'
 if camdata.type=='ORTHO':camdata.ortho_scale=ortho
 else:camdata.lens=34
 scene.render.filepath=str(out/('S72-'+nm+'.png'));bpy.ops.render.render(write_still=True)
