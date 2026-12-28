#!/usr/bin/env python3
"""Refresh the exact joined highway cross-section data from the checked-in manifest."""
import argparse,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[3]
def generate(s,data):
    rows='\n'.join('            new(new Vector2(%.5ff,%.5ff),new Vector2(%.5ff,%.5ff)),' % (*p['a'],*p['b']) for p in data['crossSections'])
    guards='\n'.join('            new R10FilletGuard("%s",%.2ff,false,%.5ff,%.5ff),' % (g['id'],g['width'],*g['node']) for g in data['guards'])
    for name,value in [('R10JoinedSections',rows),('R10JoinedGuards',guards)]:
        s,n=re.subn(r'('+name+r'=\{\n).*?(\n        \};)',lambda m:m[1]+value+m[2],s,flags=re.S)
        if n!=1:raise ValueError(name)
    return s
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--check',action='store_true')
    p.add_argument('--target',type=Path,default=PROJECT/'Game/Assets/Scripts/CityRoute10JoinedHighway.cs')
    a=p.parse_args()
    s=a.target.read_text();q=generate(s,json.loads((HERE/'joined_highway.json').read_text()))
    if a.check and s!=q:raise SystemExit('Stale joined highway source table')
    if s!=q:a.target.write_text(q)
    print('Joined highway table OK')
