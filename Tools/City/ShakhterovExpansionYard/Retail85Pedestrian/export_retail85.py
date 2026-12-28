"""Blender-native editable delta and exact prior RDS4 append (no base remesh)."""
from pathlib import Path
import bpy,sys,json,struct,os
W=Path(__file__).parent;BASE=Path(os.environ.get('RETAIL85_BASE_DIR',W/'base' if (W/'base/work').is_dir() else W.parent));BASE_BYTES=Path(os.environ.get('RETAIL85_BASE_BYTES',W/'base.bytes'));D=json.load(open(W/'retail85_delta_geometry.json'));M=D['meta']
bpy.ops.wm.read_factory_settings(use_empty=True)
PAL={'RetailPavers':(.42,.30,.27),'Walk':(.25,.25,.23),'Curb':(.43,.42,.39)};MAT={}
for name,c in PAL.items():
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;nt=m.node_tree;pr=nt.nodes.get('Principled BSDF');pr.inputs['Base Color'].default_value=(*c,1);pr.inputs['Roughness'].default_value=.84
 if name=='RetailPavers':
  tx=nt.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(BASE/'work/QuarterExpansionPavers.png'));tx.image.pack();tx.extension='REPEAT';mul=nt.nodes.new('ShaderNodeMixRGB');mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1;mul.inputs[2].default_value=(.85,.68,.62,1);nt.links.new(tx.outputs['Color'],mul.inputs[1]);nt.links.new(mul.outputs['Color'],pr.inputs['Base Color']);b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.14;b.inputs['Distance'].default_value=.015;nt.links.new(tx.outputs['Color'],b.inputs['Height']);nt.links.new(b.outputs['Normal'],pr.inputs['Normal'])
 MAT[name]=m
col=bpy.data.collections.new('Retail85 frontage approach-only delta; stage x,-t,h');bpy.context.scene.collection.children.link(col);objs=[]
for g in D['groups']:
 name=g['name']+'_'+g['material'];mesh=bpy.data.meshes.new(name);mesh.from_pydata(g['vertices'],[],g['faces']);mesh.update();o=bpy.data.objects.new(name,mesh);col.objects.link(o);mesh.materials.append(MAT[g['material']]);uv=mesh.uv_layers.new(name='SurfaceUV');scale=5.0 if g['material']=='RetailPavers' else 6.0
 for f in mesh.polygons:
  n=f.normal;axis=max(range(3),key=lambda q:abs(n[q]));axes=[i for i in range(3) if i!=axis]
  for l in f.loop_indices:
   v=mesh.vertices[mesh.loops[l].vertex_index].co;uv.data[l].uv=(v[axes[0]]/scale,v[axes[1]]/scale)
 o['material_key']=g['material'];o['collider']=g['solid'];o['road_binding']=False;objs.append(o)
bpy.ops.object.select_all(action='DESELECT')
for o in objs:o.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(W/'Retail85Pedestrian.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
with (W/'newparts.rds4').open('wb')as f:
 f.write(struct.pack('<4sII',b'RDS4',1,len(objs)))
 def string(v):b=v.encode();f.write(struct.pack('<H',len(b)));f.write(b)
 for o in objs:
  mesh=o.data;mesh.calc_loop_triangles();string(o.name);string(o['material_key']);string('');f.write(struct.pack('<BB',o['collider'],False));vs=[];inds=[];keys={};uv=mesh.uv_layers.active.data
  for tri in mesh.loop_triangles:
   if tri.area<1e-9:continue
   for l in reversed(tri.loops):
    p=mesh.vertices[mesh.loops[l].vertex_index].co;u=uv[l].uv;k=tuple(round(float(a),6)for a in(*p,*u));i=keys.get(k)
    if i is None:i=len(vs);keys[k]=i;vs.append((p.x,p.z,p.y,u.x,u.y))
    inds.append(i)
  f.write(struct.pack('<II',len(vs),len(inds)))
  for v in vs:f.write(struct.pack('<5f',*v))
  f.write(struct.pack('<'+'I'*len(inds),*inds))
old=BASE_BYTES.read_bytes();delta=(W/'newparts.rds4').read_bytes();v1,n1=struct.unpack('<II',old[4:12]);v2,n2=struct.unpack('<II',delta[4:12]);assert v1==v2==1 and old[:4]==delta[:4]==b'RDS4';out=old[:8]+struct.pack('<I',n1+n2)+old[12:]+delta[12:];(W/'ShakhterovExpansionYard.bytes').write_bytes(out);assert out[12:len(old)]==old[12:]
bpy.ops.wm.save_as_mainfile(filepath=str(W/'Retail85Pedestrian.blend'))
print('RDS4 appended:',n1,'preserved groups +',n2,'new groups;',len(out),'bytes')
