"""Re-import delivered FBXs in independent clean Blender, geometric BVH of exact game collision."""
from pathlib import Path
import bpy,math,json,collections
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D=Path(__file__).resolve().parents[1]; doc=json.load(open(D/'integration_manifest.json'));report={}
for m in doc['models']:
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 bpy.ops.import_scene.fbx(filepath=str(D/m['fbx']),use_custom_normals=True)
 oo={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'};n=m['name']; assert len(oo)==3 and all(n+k in oo for k in ['_LOD0','_LOD1','_Collision'])
 def verts(o):return [o.matrix_world@v.co for v in o.data.vertices]
 detail,lod,co=(oo[n+k] for k in ['_LOD0','_LOD1','_Collision']);vs=verts(co); c=BVHTree.FromPolygons(vs,[list(f.vertices) for f in co.data.polygons])
 for o in [detail,lod]:assert len(o.data.materials)==1 and len(o.data.uv_layers)==1
 frame=m['frame'];U=frame['uWorld'];V=frame['vWorld'];L=frame['long'];B=frame['short']
 def p(u,v,h):return Vector([U[0]*u+V[0]*v,-(U[1]*u+V[1]*v),h])
 def cast(label,u,v,z,du,dv,dh,distance,should,lo=None,hi=None):
  direction=p(du,dv,dh).normalized();loc,normal,i,t=c.ray_cast(p(u,v,z),direction,distance);ok=(loc is not None)==should
  if loc is not None:ok &= direction.dot(normal)<-.01
  if loc and lo is not None:ok &= lo<=loc.z<=hi
  out.append([label,ok,round(t,4) if t!=None else None,round(loc.z,4) if loc else None]);return ok
 out=[]
 if n.startswith('Shakhterov76'):
  cast('Clean roof',0,0,9,0,0,-1,15,True,4.62,4.68)
  cast('Roadward shop threshold',-L/2-.45,-1.58,2,0,0,-1,3,True,.06,.12)
  cast('Clear in front of glazing at chest',-L/2-.64,-1.58,1.3,0,1,0,1.7,False)
  cast('Main shop wall at doorway',-L/2-.64,-1.58,1.3,1,0,0,1.1,True)
  cast('Public approach outside frontage not blocked',-L/2-2.0,-11.2,.95,0,1,0,20,False)
  for side,where in [(-1,-L/2+6),(1,L/2-5)]:
   for q in [.12,.51,.91]:
    expected=.075+q*.305
    cast('Inclined service ramp '+str(side)+' '+str(q),where-6.95+q*4.15,side*(B/2+.68),2,0,0,-1,3,True,expected-.02,expected+.02)
 else:
  b=47.28;a=-L/2+17.1;v=B/2
  cast('Solid overheight lintel',b-12.,v+1.1,2.95,0,-1,0,2.1,True)
  cast('Gate clear',b-12.,v+1.1,1.4,0,-1,0,2.1,False);cast('Solid jamb adjoining gate',b-21,v+1.1,1.4,0,-1,0,2.1,True)
  for lv in range(5):cast('Interior deck '+str(lv),a+22,3.,.065+3.12*lv+2.2,0,0,-1,2.7,True,.03+3.12*lv,.10+3.12*lv)
  for t,s in [(-1,-1),(1,1)]:
   gy=s*v*.494;gx=-L/2+7.;r=min(B*.244,9.78)
   for k in range(8):
    ang=k*2*math.pi/8;rr=3.0
    cast('Concrete tower ground '+str(s)+' '+str(k),gx+rr*math.cos(ang),gy+rr*math.sin(ang),.70,0,0,-1,.80,True,.040,.050)
   for turn in range(4):
    for k in [.125,.375,.625,.875]:
     ang=t*2*math.pi*k;rr=r-2.34;z=.065+3.12*(turn+k)
     cast('Ramp '+str(s)+' '+str(turn)+' '+str(k),gx+rr*math.cos(ang),gy+rr*math.sin(ang),z+.83,0,0,-1,1.4,True,z-.045,z+.045)
     cast('Clear car roof '+str(s)+' '+str(turn)+' '+str(k),gx+rr*math.cos(ang),gy+rr*math.sin(ang),z+.11,0,0,1,2.14,False)
  cast('Flat public shop corner is present',b+1,-16.,1.4,-1,0,0,1.5,True)
  cast('Roof pitched ridge',a+30,0,20,0,0,-1,6,True,16.46,16.50)
 xyz=verts(detail);bounds=[[round(min(p[i] for p in xyz),3),round(max(p[i] for p in xyz),3)] for i in range(3)];assert all(ok for _,ok,*_ in out),[p for p in out if not p[1]]
 report[n]=dict(boundsBlender=bounds,objects=sorted(oo.keys()),native='Blender FBX import + game collider mesh raycast (not Unity)',checks=out)
json.dump(report,open(D/'qa_roundtrip.json','w'),indent=2,ensure_ascii=False)
print('WEST QA PASSED:', [(k,len(v['checks'])) for k,v in report.items()])
