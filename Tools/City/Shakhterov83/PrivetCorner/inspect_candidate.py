import bpy,json,hashlib,struct
from pathlib import Path
w=Path(__file__).parent
p=[]
for ob in bpy.context.scene.objects:
 if ob.type!='MESH':continue
 me=ob.data
 v=[tuple(q.co)for q in me.vertices]; ps=[tuple(q.vertices)for q in me.polygons]; uv=[tuple(q.uv)for q in me.uv_layers.active.data]if me.uv_layers.active else[]; b=(tuple(v),tuple(ps),tuple(uv),[m.name for m in me.materials]); sig=hashlib.sha256(repr(b).encode()).hexdigest()
 p.append({'name':ob.name,'mesh':me.name,'mat':[m.name for m in me.materials],'verts':len(v),'faces':len(ps),'bounds':[[min(a[i] for a in v)for i in range(3)],[max(a[i]for a in v)for i in range(3)]],'sig':sig,'location':tuple(ob.location)})
(w/'candidate_objects.json').write_text(json.dumps(p,indent=2))
