#!/usr/bin/env python3
"""Postprocess exact final paired native asset/plan. Only flat, un-authored shared corridors."""
import argparse,collections,hashlib,importlib.util,json,math,re,uuid
from pathlib import Path
from analyze_pairs import analyze,load

def main():
 a=argparse.ArgumentParser();a.add_argument('--repo',type=Path,required=True);a.add_argument('--root',type=Path,required=True);a.add_argument('--plan',type=Path,required=True);a.add_argument('--asset',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--manifest',type=Path,required=True);n=a.parse_args();plan=load(n.plan);rs,pp,vote,changes,ap=analyze(plan,n.root,n.repo);text=n.asset.read_text();head,edges=text.split('  edges:',1);seg=re.split(r'^  - a: ',edges,flags=re.M);prefix=seg[0];chunks=seg[1:];native=[i for i,c in enumerate(chunks) if re.search(r'^    route: 10\s*$',c,re.M)];assert len(native)==len(rs)==len(plan['points']);
 # Validate local plan/native exact nodes; never blindly overwrite later user-edited tracks.
 V=lambda s:tuple(map(float,re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',s).groups()));nodes=[V(l) for l in head.splitlines() if l.startswith('  - point: ')];f=lambda c,k:re.search(r'^    '+k+r': (.*)$',c,re.M)[1]
 for i,k in enumerate(native):
  block=chunks[k];node=nodes[int(block.splitlines()[0])];p=plan['points'][i]['p'];assert math.dist(node,(p['x'],p['y'],p['z']))<.004;assert int(f(block,'bed'))==plan['points'][i]['bed'];
 records=[]
 for i,b in sorted(changes.items()):
  k=native[i];old=rs[i]['bed'];assert rs[i]['flat'] and rs[i]['stage']==0 and old!=b
  c=chunks[k];q=re.compile(r'^    bed: '+str(old)+r'\s*$',re.M);assert len(q.findall(c))==1;chunks[k]=q.sub('    bed: '+str(b),c,count=1);plan['points'][i]['bed']=b;records.append({'index':k,'planIndex':i,'oldBed':old,'bed':b,'points':rs[i]['points'],'vote':dict(collections.Counter(vote[i]))})
 result=head+'  edges:'+prefix+''.join('  - a: '+c for c in chunks)
 # Preserve every byte except exactly selected bed scalar lines.
 oldrows=text.splitlines();newrows=result.splitlines();assert len(oldrows)==len(newrows);diff=[(a,b) for a,b in zip(oldrows,newrows) if a!=b];assert len(diff)==len(records) and all(a.startswith('    bed: ') and b.startswith('    bed: ') for a,b in diff)
 assets=n.out/'Game/Assets';d=assets/'Resources/Kemerovo';e=assets/'Editor/Route10Data';d.mkdir(parents=True,exist_ok=True);e.mkdir(parents=True,exist_ok=True);(d/'TramNetwork.asset').write_text(result);(e/'Route10RailPlan.json').write_text(json.dumps(plan,ensure_ascii=False,separators=(',',':'))+'\n')
 # Explicit native same-corridor pair relationships. Exact endpoint and bed guards let a later manual edit detach cleanly.
 def endpoint(i):
  q=plan['points'][i]['p'];return {'x':q['x'],'y':q['z']}
 def guard(i):return dict(index=native[i],bed=plan['points'][i]['bed'],a=endpoint(i),b=endpoint((i+1)%len(rs)))
 edgeset=sorted({i for a,b in ap for i in (a,b)});pair_data={'version':1,'edges':[guard(i) for i in edgeset],'pairs':[{'a':native[i],'b':native[j]} for i,j in sorted(ap)]}
 path=d/'Route10PairedSurface.json';path.write_text(json.dumps(pair_data,ensure_ascii=False,separators=(',',':'))+'\n');Path(str(path)+'.meta').write_text('fileFormatVersion: 2\nguid: '+uuid.uuid5(uuid.NAMESPACE_URL,'https://evolution.local/kmr/Route10PairedSurface.json').hex+'\nTextScriptImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
 m={'schema':1,'sourcePlanSHA':hashlib.sha256(n.plan.read_bytes()).hexdigest(),'sourceNativeSHA':hashlib.sha256(n.asset.read_bytes()).hexdigest(),'nativeSHA':hashlib.sha256(result.encode()).hexdigest(),'pairedEdges':len(edgeset),'matchedPairs':len(ap),'records':records,'samples':pp}
 n.manifest.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n');print('changes',len(records),'pair guards',len(edgeset),'pairs',len(ap),'asset SHA',m['nativeSHA'])
if __name__=='__main__':main()
