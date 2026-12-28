#!/usr/bin/env python3
"""Refresh the exact local native road-corner/closed-sliver data in the runtime module."""
import argparse,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def table():
 data=json.loads((HERE/'fillets.json').read_text())['fillets']
 rows=[]
 for q in data:
  guards=[dict(id=id,width=w,profile=p,node=q['node'])for id,w,p in zip(q['roads'],q['widths'],q['profiles'])]
  rows.append((q['id'],q['cell'],guards,q['polygon']))
 for q in json.loads((HERE/'slivers.json').read_text())['slivers']:rows.append((q['id'],q['cell'],q['guards'],q['polygon']))
 f=lambda a:f'{float(a):.4f}f'
 out=[]
 for id,cell,guards,poly in rows:
  ga=','.join(f'new R10FilletGuard("{g["id"]}",{f(g["width"])},{str(bool(g["profile"])).lower()},{f(g["node"][0])},{f(g["node"][1])})'for g in guards)
  pa=','.join(f'new Vector2({f(p[0])},{f(p[1])})'for p in poly)
  out.append(f'            new("{id}",{cell[0]},{cell[1]},new R10FilletGuard[]{{{ga}}},{pa}),')
 return '\n'.join(out)+'\n'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--target',type=Path,default=HERE.parents[3]/'Game/Assets/Scripts/CityRoute10JunctionFillets.cs');p.add_argument('--check',action='store_true');a=p.parse_args()
 text=a.target.read_text();new,n=re.subn(r'(// BEGIN GENERATED ROAD CORNERS\n).*?(        // END GENERATED ROAD CORNERS)',lambda m:m.group(1)+table()+m.group(2),text,flags=re.S);assert n==1
 if a.check:
  if text!=new:raise SystemExit('Road junction table needs regeneration.')
 else:a.target.write_text(new)
 print('Road junction table OK.')
if __name__=='__main__':main()
