"""Round-trip the exported FBXs. Measurements compare actual imported meshes to the native KMC footprints, not exporter promises."""
import bpy,json,hashlib,math,sys
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
M=json.loads((D/'manifest.json').read_text());out=[]
for it in M:
 n=it['name'];p=D/'fbx'/(n+'.fbx');bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(p), use_image_search=False)
 ob={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
 assert set(ob)=={'LOD0','LOD1','COL_Body'},(n,list(ob))
 pts={};tri=[];mins=[];maxs=[]
 for s in ('LOD0','LOD1','COL_Body'):
  o=ob[s];me=o.data;me.calc_loop_triangles();P=[o.matrix_world@v.co for v in me.vertices];pts[s]=P
  assert all(math.isfinite(f) for v in P for f in v)
  assert len(me.materials)==1 and me.materials[0].name=='AuroraNorthFacade'
  assert me.uv_layers.active and all(0<=c<=1 for uv in me.uv_layers.active.data for c in uv.uv)
  assert all(p.area>1e-10 for p in me.polygons),n
  tri.append(len(me.loop_triangles))
 assert tri==it['triangles'],(n,tri,it['triangles'])
 hi=max(v.z for v in pts['LOD0']);lo=min(v.z for v in pts['LOD0']);assert abs((hi-lo)-it['expectedHeight']) < .005,(n,lo,hi)
 P=pts['COL_Body'];shell=max(v.z for v in P);top=[Vector((v.x,-v.y))for v in P if abs(v.z-shell)<.002]
 delta=max(min((v-Vector(x)).length for v in top)for x in it['footprintXZ']);assert delta<.002,(n,delta)
 assert tri[2]<900 and tri[1] < .40*tri[0],(n,tri)
 bp=D/'blend'/(n+'.blend');bpy.ops.wm.open_mainfile(filepath=str(bp));near=bpy.data.objects['LOD0'];assert near.visible_get() and not bpy.data.objects['LOD1'].visible_get() and not bpy.data.objects['COL_Body'].visible_get()
 mat=near.data.materials[0];assert any(node.type=='TEX_IMAGE' and node.image and node.image.packed_file for node in mat.node_tree.nodes)
 out.append(dict(id=it['id'],model=n,nearTris=tri[0],farTris=tri[1],collisionTris=tri[2],heightM=round(hi-lo,4),maxKmcPivotResidualM=round(delta,6),sha256FBX=sha(p),sha256Blend=sha(bp),material='AuroraNorthFacade',packedEditableTexture=True))
 print('ROUND_TRIP_OK',n,tri,round(delta,6),flush=True)
(D/'qa.json').write_text(json.dumps(out,indent=2))
