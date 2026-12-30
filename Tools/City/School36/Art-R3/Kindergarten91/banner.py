# Recreate public-facing advertising art as geometric lettering on the old shared atlas.
# One visible wing, no new textures/materials, no copied copyrighted photo.
from pathlib import Path
def banner91(b,e,top,near):
 L=e.L
 if L<13:return
 s0=L*.17;s1=L*.83;z=top-.60
 # Warm aquamarine band; simple flowers and little welcoming caption.
 palette=json.loads((wd.parent/'source/colors.json').read_text())
 def uvcolor(k):
  q=palette[k]['xy'];return ((q[0]+.5)/2048,1-(q[1]+.5)/2048)
 def colface(p,k,normal):b.face(p,'roof',normal,[uvcolor(k)]*len(p))
 colface([e.p(s0,.10,z-.20),e.p(s1,.10,z-.20),e.p(s1,.10,z+.32),e.p(s0,.10,z+.32)],'green',e.out)
 # Geometric texts remain in the sole existing material slot and distant silhouette is retained.
 # Source FBX is mirrored by map code; mirror inscription in builder before Unity.
 txt='АНТОШКА приглашает друзей!'
 fonts=['/System/Library/Fonts/Supplemental/Arial Bold.ttf','/System/Library/Fonts/Supplemental/Arial.ttf']
 font=next((x for x in fonts if Path(x).exists()),None)
 o=bpy.data.objects.new('TempBanner91',bpy.data.curves.new('TempBanner91','FONT'));bpy.context.scene.collection.objects.link(o)
 o.data.body=txt;o.data.resolution_u=3;o.data.size=1.;o.data.align_x='CENTER'
 if font:o.data.font=bpy.data.fonts.load(font)
 bpy.context.view_layer.update()
 dep=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dep);mesh=ev.to_mesh();mesh.calc_loop_triangles()
 verts=[tuple(v.co)for v in mesh.vertices]
 if verts:
  w=max(v[0]for v in verts)-min(v[0]for v in verts);h=max(v[1]for v in verts)-min(v[1]for v in verts)
  scale=min((s1-s0-.60)/max(w,.01),.36/max(h,.01));yy=(max(v[1]for v in verts)+min(v[1]for v in verts))*.5
  for t in mesh.loop_triangles:
   p=[e.p(L*.50-verts[i][0]*scale,.119,z+.035+(verts[i][1]-yy)*scale)for i in t.vertices]
   colface(p,'yellow',e.out)
 ev.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True)
