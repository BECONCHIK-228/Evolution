import bpy,math
from mathutils import Vector
m=bpy.data.objects['SBor11B_LOD0'].data;uv=m.uv_layers.active.data
rows=[]
for p in m.polygons:
 if abs(p.normal.z)>.001 or len(p.vertices)!=4:continue
 ks={int(uv[i].uv.x*8)+8*(7-int(uv[i].uv.y*8)) for i in p.loop_indices}
 if len(ks)!=1 or next(iter(ks))not in(56,63):continue
 pts=[m.vertices[i].co for i in p.vertices];z0=min(x.z for x in pts);z1=max(x.z for x in pts);n=p.normal.normalized();u=Vector((n.y,-n.x,0));q=min(x.dot(u)for x in pts);r=max(x.dot(u)for x in pts);a=u*q+n*pts[0].dot(n);a.z=0;rows.append((p.index,next(iter(ks)),z0,z1,a,u,n,r-q))
R=next(r for r in rows if r[1]==63 and r[2]>8 and r[2]<9 and r[3]>11 and r[3]<13 and r[7]>1)
print('Riser art width:',R[7]);ends=(R[4],R[4]+R[5]*R[7]);possible=[]
for r in rows:
 if r[2]>0 or abs(r[3]-R[2])>.01 or r[7]<.5:continue
 e=(r[4],r[4]+r[5]*r[7]);d=min((a-b).length for a in ends for b in e)
 if d<25:possible.append((r[0],round(r[7],2),round(d,2),round(r[6].dot(R[6]),2)))
print('CANDIDATE existing fictional wall face ids,width,cp-distance,normal relation:',sorted(possible,key=lambda x:x[2]))
