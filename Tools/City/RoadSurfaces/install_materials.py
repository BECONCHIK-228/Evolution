"""Generate deterministic material refs and targeted RoadKit surface prefab refs.
The input is the owner-approved live checkout, copied to output; geometry, identities
and existing non-surface materials are not touched. Idempotent for a second run.
"""
import re,sys,hashlib
from pathlib import Path
src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
game=Path('Game/Assets');folder=game/'Resources/Kemerovo/RoadSurfaces'
def guid(s):return hashlib.sha256(('Evolution/StreetSurface/highres/2/'+s).encode()).hexdigest()[:32]
def setguid(txt,g):return re.sub(r'^guid: [0-9a-f]{32}','guid: '+g,txt,count=1,flags=re.M)
def write(rel,s):p=out/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
def patch(s,kind,normal,scale=None):
 for prop in ['_BaseMap','_MainTex']+(['_BumpMap'] if normal else []):
  suffix='Normal' if prop=='_BumpMap' else 'Color'
  base=r'(- '+prop+r':\n\s*m_Texture: )\{[^}]*\}'
  s,n=re.subn(base,lambda m:m[1]+'{fileID: 2800000, guid: '+guid(kind+'-'+suffix)+', type: 3}',s,count=1);assert n==1,prop
  if scale is not None:
   base=r'(- '+prop+r':\n\s*m_Texture: \{[^}]+\}\n\s*m_Scale: )\{[^}]+\}'
   s,n=re.subn(base,lambda m:m[1]+'{x: '+str(scale[0])+', y: '+str(scale[1])+'}',s,count=1);assert n==1,prop
 if normal:s=s.replace('m_ValidKeywords: []','m_ValidKeywords:\n  - _NORMALMAP').replace('_BumpScale: 1','_BumpScale: 0.9').replace('m_EnableInstancingVariants: 0','m_EnableInstancingVariants: 1')
 return s
def variant(name,original,kind,scale=None):
 rel=folder/(name+'.mat');s=(src/original).read_text()
 s=re.sub(r'^  m_Name: .+', '  m_Name: '+name,s,count=1,flags=re.M)
 s=patch(s,kind,True,scale)
 write(rel,s);write(Path(str(rel)+'.meta'),setguid((src/Path(str(original)+'.meta')).read_text(),guid('mat/'+name)))
def palette(name):return game/'City'/(name+'.mat')
for name,kind in [('Road','Asphalt'),('Sidewalk','Walk'),('Paint-Asphalt','Asphalt'),('Paint-Gravel','Gravel')]:
 rel=palette(name);write(rel,patch((src/rel).read_text(),kind,False))
 for detailName,detailKind in [(name+'Detailed',kind)]+([('CurbDetailed','Curb')] if name=='Sidewalk' else []):
  variant(detailName,rel,detailKind)
# Every stock cube has UV 0..1. Make small material-only variants based on its
# actual 1:1 top-face dimensions so extending a slab never scales the pixels
# by the full width of a 9 m road. Prefab original GUIDs and all subobjects survive.
kit=game/'Resources/RoadKit'
props={'Road2':('Asphalt','Asphalt',9,10),'Road3':('Asphalt','Asphalt',10.95,10),
       'RoadLane':('Asphalt','Asphalt',3.65,10),'Driveway':('Asphalt','Asphalt',6,5),
       'Sidewalk':('Concrete','Walk',3.2,5),'Ramp':('Concrete','Walk',3.2,4.4),
       'Curb':('Concrete','Curb',.18,2),'GravelShoulder':('Gravel','Gravel',1.15,5),
       'TramBed':('Concrete','Walk',5,5),'TramPlatform':('Concrete','Walk',.85,5)}
for name,(original,kind,width,length) in props.items():
 mat=kit/'Materials'/(original+'.mat')
 variant('Kit'+name,mat,kind,(round(width/5,5),round(length/5,5)))
 old=(src/Path(str(mat)+'.meta')).read_text();g=re.search('^guid: (\\w+)',old,re.M)[1]
 rel=kit/(name+'.prefab');s=(src/rel).read_text()
 v=guid('mat/Kit'+name)
 if v not in s:assert s.count(g)==1,(name,s.count(g))
 write(rel,s.replace(g,v))
