import bpy,math,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).parent.parent;S=R/'sources';Q=R/'qa';bpy.ops.wm.open_mainfile(filepath=str(R/'models/Shakhterov111.blend'));axis=Vector((.478,-.878)).normalized();v=Vector((-.878,-.478)).normalized();result={};W=0
for n in ('LOD0','LOD1','COL_Shell'):
 obj=bpy.data.objects[n];m=obj.data;group=obj.vertex_groups['Blue double barrel roofing'].index;groupinds={p.index for p in m.vertices if any(g.group==group for g in p.groups)};f=[]
 for poly in m.polygons:
  if len(poly.vertices)!=4 or poly.normal.z<.02 or not all(i in groupinds for i in poly.vertices):continue
  pp=[m.vertices[i].co for i in poly.vertices];span=[Vector((p.x,p.y)).dot(v)for p in pp];lng=[Vector((p.x,p.y)).dot(axis)for p in pp]
  if max(lng)-min(lng)<5:continue
  f.append((min(span),max(span),min(p.z for p in pp),max(p.z for p in pp)))
 f.sort();assert len(f)==(73 if n=='LOD0' else 17),(n,len(f));gaps=[b[0]-a[1] for a,b in zip(f,f[1:])];assert max(abs(g) for g in gaps)<1e-4,(n,gaps);result[n]={'roofPanels':len(f),'maxGapOrOverlapM':max(abs(g) for g in gaps),'positiveInteriorOverlaps':sum(g<-.00001 for g in gaps),'maximumTopHeightM':max(a[3] for a in f)}
 if n=='LOD0':W=(f[-1][1]-f[0][1]-4.47)/2
h=[4+6.55*math.sin(math.pi*i/18)**.72 for i in range(19)];old=[max(abs((h[i+1]-h[i])/(W/18)),abs((h[i]-h[i-1])/(W/18)))*.047-.035 for i in range(1,18,2)];result['originalOverlappingRibStrips']=2*sum(q>0 for q in old);result['originalMaxPenetrationM']=max(old);(Q/'roof-validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
