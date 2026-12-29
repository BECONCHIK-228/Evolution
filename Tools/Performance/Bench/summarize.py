"""CLI: summarize.py OUT_DIR; accepts results from SystemNativeBench/Play. No fabricated GPU values."""
from pathlib import Path
import math,statistics,csv,itertools,json,sys
def stats(v):
 v=sorted(v)
 return {k:round(x,4) for k,x in {'mean':statistics.mean(v),'median':statistics.median(v),'p95':v[math.ceil(.95*len(v))-1],'p99':v[math.ceil(.99*len(v))-1],'max':v[-1]}.items()}
def summarize(folder):
 p=Path(folder); out={}
 for f,group,keys in [('frames.csv','stage',['total_ms','stream_ms','render_submit_ms','readback_wait_ms']),('play.csv','phase',['wall_interval_ms','main_profiler_ns','frameTimingCPU_ms','frameTimingGPU_ms','draw_calls','drawn_triangles','gc_alloc_bytes'])]:
  if not (p/f).exists():continue
  rows=list(csv.DictReader((p/f).open())); rec={}
  for k in sorted({i[group] for i in rows}):
   a=[r for r in rows if r[group]==k]; d={'n':len(a)}
   for col in keys:
    v=[float(r[col]) for r in a]
    if col=='frameTimingGPU_ms' and max(v)<=0:d[col]=None
    else:d[col]=stats(v)
   if 'camera_renders_prev' in a[0]:d['camera_render_events']=sum(int(r['camera_renders_prev']) for r in a)
   rec[k]=d
  out[f]=rec
 return out
if __name__=='__main__':print(json.dumps(summarize(sys.argv[1]),indent=2))
