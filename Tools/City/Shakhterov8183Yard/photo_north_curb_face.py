"""Close the only 0.5667m exposed curb face at 83 north kiosk apron.
Existing physical top/grade surfaces and source ownership are untouched.
"""
from pathlib import Path
import json,numpy as np
from shapely import wkt
from shapely.geometry import LineString,box
from photo_hairline_weld import surface_heights,add
W=Path(__file__).parent
A=np.array([-15.2445,-28.5477]);B=np.array([-14.78755,-28.21275])
def fix_north_curb_face(d):
 assert 'photoNorthCurbFace'not in d['meta']
 G={k:wkt.loads(p) for k,p in d['polys'].items()}
 line=LineString([A,(-15.2442,-28.5475),B]);assert G['walk'].buffer(.00001).covers(line)and G['road'].buffer(.00001).covers(line)
 walk=next(g for g in d['groups']if g['name']=='asphalt_footways')
 road=next(g for g in d['groups']if g['name']=='interior_road')
 curb=next(g for g in d['groups']if g['name']=='photo_stone_curb_faces'and not g['solid'])
 ht=surface_heights(walk,box(-16,-29.3,-13.6,-27.5));hb=surface_heights(road,box(-16,-29.3,-13.6,-27.5))
 # Source heights .19 and .08575-.08187. Divide into short segments to
 # reproduce the exact continuous slope rather than a guessed flat skirt.
 samples=[]
 for frac in np.linspace(0,1,9):
  q=line.interpolate(frac,normalized=True);p=np.array([q.x,q.y]);low,high=hb(*p),ht(*p);assert low is not None and .075<low<.095 and abs(high-.19)<.001
  samples.append([float(p[0]),float(p[1]),low,high])
 for p,q in zip(samples,samples[1:]):
  x,t,h0,h1=p;a,b,k0,k1=q
  f=[(x,-t,h0-.0005),(a,-b,k0-.0005),(a,-b,k1),(x,-t,h1)]
  add(curb,f);add(curb,f[::-1])
 d['meta']['photoNorthCurbFace']={'lengthM':line.length,'samplePoints':samples,'noncollidingVisualOnly':True,'topTrianglesChanged':0}
 print('NORTH CURB FACE PASS',line.length,samples[0],samples[-1])
 return d
if __name__=='__main__':
 p=W/'yard_geometry.json';d=json.load(open(p));fix_north_curb_face(d);p.write_text(json.dumps(d,separators=(',',':')));(W/'yard_meta.json').write_text(json.dumps(d['meta'],indent=2,ensure_ascii=False))
