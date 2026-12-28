#!/usr/bin/env python3
"""Regenerate the authored structural bridge table (original road axes remain untouched)."""
import argparse,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def table():
    data=json.loads((HERE/'other_crossings.json').read_text())
    def vec(p):return f'new Vector2({p[0]:.3f}f,{p[1]:.3f}f)'
    out=[]
    for group in data['crossings']:
        out.append('            // '+group['name']+' · OSM '+', '.join(str(w['osm_way']) for w in group['axes']))
        out.append('            new TomCrossing(new Vector2[][]{')
        for side in (0,1):
            out.append('                new Vector2[]{'+','.join(vec(pair[side]) for pair in group['sections'])+'},')
        out.extend(('            },new Vector2[]{'+','.join(vec(p) for p in group['piers'])+'},'+vec(group['tangent'])+'),',))
    return '\n'.join(out)+'\n'
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--target',type=Path,default=HERE.parents[2]/'Game/Assets/Scripts/CityTomCrossings.cs')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    text=a.target.read_text();new,n=re.subn(r'(// BEGIN OSM STRUCTURES\n).*?(        // END OSM STRUCTURES)',lambda m:m.group(1)+table()+m.group(2),text,flags=re.S)
    assert n==1
    if a.check:
        if new!=text:raise SystemExit('Crossing structures stale')
    else:a.target.write_text(new)
    print('Ordinary crossing structures OK.')
if __name__=='__main__':main()
