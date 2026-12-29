import matplotlib;matplotlib.use('agg')
import matplotlib.pyplot as plt,json
from shapely import wkt
from shapely.geometry import Polygon
from matplotlib.path import Path
from matplotlib.patches import PathPatch
from shapely.ops import unary_union
D=json.load(open('yard_geometry.json'));H=json.load(open('../exact/raw/nearby-houses.json'));R=json.load(open('../exact/raw/nearby-roads.json'))
fig,ax=plt.subplots(figsize=(19,13),facecolor='#f4f4ef');ax.set_facecolor('#8ba371');
C={'road':'#585b58','walk':'#a7a5a0','pavers':'#c3ab93','curb':'#c4bcb0','dirt':'#b39b74','gravel':'#a9a093','grass':'#77955b','field':'#7b9b61','fieldwear':'#95a36a','play_red':'#a34e43','play8':'#a34e43','play_sand':'#c5b68f','school_patch':'#b8aa94','preserved':'#525d65','generic_road':'#4b4e50','generic_walk':'#9d9e94'}
def dpoly(g,c,alpha=1):
 if g.is_empty:return
 gs=list(g.geoms)if g.geom_type=='MultiPolygon'else[g]
 for q in gs:
  if q.geom_type!='Polygon':continue
  verts=[];codes=[]
  for ring in [q.exterior,*q.interiors]:
   p=list(ring.coords);verts+=p;codes+=[Path.MOVETO]+[Path.LINETO]*(len(p)-2)+[Path.CLOSEPOLY]
  ax.add_patch(PathPatch(Path(verts,codes),facecolor=c,edgecolor='none',alpha=alpha))
for k,c in C.items():dpoly(wkt.loads(D['polys'][k]),c)
for v in H:
 p=Polygon(v['stageRings'][0]);color='#b4a079'if v['id'] in D['meta']['targets'] else '#d3bda1';dpoly(p,color);x,t=v['stagePivot'];ax.text(x,t,v['nearAddresses'][0][1].split(' ')[-1],fontsize=8,color='#222',ha='center',va='center')
for g in D['groups']:
 if g['name'].startswith(('85A_obs','85A_85','school_obs','85A_yellow','school_nogin','6A_green','85A_short')):
  x=[p[0]for p in g['vertices']];t=[-p[1]for p in g['vertices']];ax.scatter(x[::20],t[::20],c='#273b38',s=0.8)
ax.set_aspect('equal');ax.set_xlim(-272,-5);ax.set_ylim(290,-286);ax.grid(alpha=.18);fig.savefig('expansion_plan.png',dpi=150,bbox_inches='tight');
