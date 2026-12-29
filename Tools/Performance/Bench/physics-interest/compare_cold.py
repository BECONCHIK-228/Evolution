"""Stable matched cold Play benchmark; all metrics from raw CSV/native image files, no synthetic FPS."""
from pathlib import Path
import math,csv,statistics as st,json,sys
from PIL import Image,ImageChops
a,b=map(Path,sys.argv[1:3])
def stats(v):
 v=sorted(v)
 return {k:round(x,4) for k,x in {'mean':st.mean(v),'median':st.median(v),'p95':v[math.ceil(.95*len(v))-1],'p99':v[math.ceil(.99*len(v))-1],'max':v[-1]}.items()}
def read(p):
 assert 'routeLength=3600.000' in (p/'env.txt').read_text() and 'maxNearMissing=0; groundMisses=0' in (p/'env.txt').read_text()
 r=list(csv.DictReader((p/'cold-play.csv').open()))
 assert len([x for x in r if x['phase']=='route80'])==1621
 out={}
 for q in ['startup','route80','horizon']:
  b=[v for v in r if v['phase']==q]
  v={key:stats([float(x[key])/scale for x in b if float(x[key])>=0]) for key,scale in [('main_ns',1e6),('wall_ms',1),('gcBytes',1),('draw',1),('triangles',1),('rss',2**20),('unity_allocated',2**20),('unity_reserved',2**20)]}
  v['missing_tile_ticks']=sum(int(x['missing']) for x in b);v['pending_ticks']=sum(int(x['pending']) for x in b)
  v['max_near_missing']=max(int(x['near_missing']) for x in b);v['ground_miss']=sum(x['ground']=='0' for x in b)
  v['hitches33']=sum(float(x['main_ns'])>33333333 for x in b)
  v['hitches100']=sum(float(x['main_ns'])>100e6 for x in b)
  out[q]=v
 return out,r
sa,ra=read(a);sb,rb=read(b)
route_a=[(x['distance'],x['cx'],x['cz'],x['x'],x['y'],x['z']) for x in ra if x['phase']=='route80']
route_b=[(x['distance'],x['cx'],x['cz'],x['x'],x['y'],x['z']) for x in rb if x['phase']=='route80']
assert route_a==route_b,"route poses differ"
pics={}
for f in sorted(a.glob('*.png')):
 g=b/f.name
 if not g.is_file():continue
 x,y=Image.open(f).convert('RGB'),Image.open(g).convert('RGB');assert x.size==y.size
 n=x.width*x.height;d=ImageChops.difference(x,y);bands=d.split()
 mx=ImageChops.lighter(ImageChops.lighter(bands[0],bands[1]),bands[2]);hh=mx.histogram();hist=[s.histogram() for s in bands];assert sum(hh)==n
 pct=lambda t:sum(hh[t+1:])*100/n
 pics[f.name]=dict(pixels=n,changed=n-hh[0],pct_over1=pct(1),pct_over4=pct(4),pct_over12=pct(12),mean_abs=sum(sum(i*z for i,z in enumerate(h)) for h in hist)/(3*n),max=max(i for i,v in enumerate(hh) if v),bbox=mx.getbbox())
rs={'A':sa,'B':sb,'images':pics,'metric':'Unity Editor genuine Play/Camera, fixed synthetic 3.6km route; wall and Main Thread ms, before/after identical poses. RSS in MiB.'}
if len(sys.argv)>3:Path(sys.argv[3]).write_text(json.dumps(rs,indent=2))
for k in ['startup','route80','horizon']:
 x,y=sa[k],sb[k];print(k,"main ms",[(field,x['main_ns'][field],y['main_ns'][field]) for field in ['mean','p95','p99','max']],"missing",x['missing_tile_ticks'],y['missing_tile_ticks'],"hitches>100",x['hitches100'],y['hitches100'])
print('pics',len(pics),'worst',sorted([(v['pct_over4'],v['mean_abs'],k) for k,v in pics.items()],reverse=True)[:8])
