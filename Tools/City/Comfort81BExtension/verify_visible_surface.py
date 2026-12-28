import bpy,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).parent;bpy.ops.wm.open_mainfile(filepath=str(R/'models/Shakhterov81B.blend'));site=json.load(open(R/'comfort-site.json'));src=json.load(open(R/'source/raw/House_89918237696-source.json'));rr=src['rings'][0]['vertices'];a=Vector((rr[1]['x'],-rr[1]['y'],0));b=Vector((rr[2]['x'],-rr[2]['y'],0));t=(b-a).normalized();out=Vector((-t.y,t.x,0));L=(b-a).length;F=lambda s:11.5+(36.4-s)*.014+1.2*max(0,-s)/5.4;P=lambda s:F(s)+6.69;U=lambda s:.70-.25*max(0,min(1,(s-18)/27.));p=lambda s,d,z:a+t*s+out*d+Vector((0,0,z))
o=bpy.data.objects['Shakhterov81B_Entrances'];m=o.data;m.calc_loop_triangles();V=[v.co.copy() for v in m.vertices]
# Separate visible surfaces by material to prove backing and brick top are never coplanar from above.
B={}
for mat in ['S81_ComfortPavers','S81_PlinthRed','S81_Concrete','S81_ComfortCoping']:
 fs=[tuple(q.vertices) for q in m.loop_triangles if m.materials[m.polygons[q.polygon_index].material_index].name==mat]
 B[mat]=BVHTree.FromPolygons(V,fs,all_triangles=True)
res=[]
def check(ss,dd,y,dy,under,label):
 orig=p(ss,dd,2.4);d=Vector((0,0,-1));T=B['S81_ComfortPavers'].ray_cast(orig,d,4)[0];C=B[under].ray_cast(orig,d,4)[0];top=None if T is None else T.z;below=None if C is None else C.z;ok=top is not None and below is not None and abs(top-y)<.003 and top-below>=dy-.003;res.append({'s':ss,'d':dd,'kind':label,'top':top,'backing':below,'exact':y,'pass':ok})
for s in (-4.2,-1.1,.7,3,6,12,17.98,18.02,25,34.8,44.98,45.02,52,55,59,64.55,L-1):
 for d in (F(s)+1.2,F(s)+3.3,P(s)-.3):check(s,d,U(s),.032,'S81_PlinthRed','upper pavers separated from red structure')
for q in site['entrances']:
 s=q['s'];toe=q['run'];n=q['stepCount'];ra=s-q['width']/2+(.68 if s==15 else 0);bb=s+q['width']/2;ss=(ra+bb)/2
 for i in range(n):check(ss,P(ss)+toe*(i+.5)/n,U(ss)-(i+1)*(U(ss)-.19)/n,.025,'S81_Concrete','step pavers separated from concrete')
for q in site['entrances']:
 ss=q['s'];d=P(ss)-.035;o0=p(ss,d,2.4);d0=Vector((0,0,-1));T=B['S81_ComfortPavers'].ray_cast(o0,d0,4)[0];C=B['S81_ComfortCoping'].ray_cast(o0,d0,4)[0];ok=T is not None and abs(T.z-U(ss))<.003 and C is None;res.append({'s':ss,'d':d,'kind':'open stair mouth, no red coping across entrance','pass':ok})
out={'passed':sum(x['pass'] for x in res),'total':len(res),'samples':res};(R/'visible-surface-qa.json').write_text(json.dumps(out,indent=2));print('VISIBLE TILE SEPARATION',out['passed'],'/',out['total']);print([x for x in res if not x['pass']]);assert out['passed']==out['total']
