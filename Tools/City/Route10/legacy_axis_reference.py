#!/usr/bin/env python3
"""Capture the original native ordinary-route ownership corridor before geometry edits.
Usage: legacy_axis_reference.py ORIGINAL_TRAM_ASSET OUTPUT_JSON
This static mask is used only by procedural legacy detail to prevent old courses
from reappearing when their corresponding native Route 10 geometry is edited.
Baked authored stages are excluded and their actual rails remain untouched.
"""
import json,math,re,sys
from pathlib import Path
asset=Path(sys.argv[1]).read_text();head,tail=asset.split('  edges:',1);V=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups());nodes=[V(l) for l in head.splitlines() if l.startswith('  - point: ')];rows=[];fmt=lambda p:dict(x=round(p[0],4),y=round(p[2],4));
for b in re.split(r'^  - a: ',tail,flags=re.M)[1:]:
 f=lambda k:re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
 if f('route')!='10' or int(f('authoredStage'))!=0:continue
 A,D=nodes[int(b.splitlines()[0])],nodes[int(f('b'))];U=tuple(x+y for x,y in zip(A,V(f('from'))));W=tuple(x+y for x,y in zip(D,V(f('to'))));n=max(1,math.ceil((math.dist(A,U)+math.dist(U,W)+math.dist(W,D))/3.0));ps=[]
 for j in range(n+1):
  t=j/n;u=1-t;ps.append(tuple(u**3*a+3*u*u*t*b+3*u*t*t*c+t**3*d for a,b,c,d in zip(A,U,W,D)))
 for a,b in zip(ps,ps[1:]):rows.append(dict(a=fmt(a),b=fmt(b)))
Path(sys.argv[2]).write_text(json.dumps(dict(version=1,segments=rows),separators=(',',':'))+'\n');print('Legacy ownership',len(rows),'segments')
