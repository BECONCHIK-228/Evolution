from pathlib import Path
import json
from shapely import wkt
import helpers as h
W=Path(__file__).resolve().parent;f=W/'yard_geometry.json';D=json.load(open(f));g={k:wkt.loads(v) for k,v in D['polys'].items()}
h.geom('generic_road_preview','Road',g['generic_road'],.075,True,False,4)
h.geom('generic_walk_preview','Walk',g['generic_walk'],.035,True,False,4)
D['previewGeneric']=[dict(name=k[0],material=k[1],vertices=v[0],faces=v[1]) for k,v in h.B.items()]
f.write_text(json.dumps(D,separators=(',',':')))
