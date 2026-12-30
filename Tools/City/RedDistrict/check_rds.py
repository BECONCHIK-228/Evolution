"""Static acceptance for address-sector mesh payloads. Y is ground-plane relative."""
import argparse,collections,io,json,math,re,struct,sys
from pathlib import Path
MATERIALS=set('Walk CourtWalk Entry Asphalt Sand Soil Grass Curb RubberDark PaintedLine Steel Timber PaintRed PaintBlue PaintGreen RoofBlue PhysicsOnly'.split())
def ck(v,s):
 if not v:raise ValueError(s)
def parse(path):
 f=io.BytesIO(Path(path).read_bytes());rd=lambda form:struct.unpack('<'+form,f.read(struct.calcsize('<'+form)))
 def word():
  sz=rd('H')[0];ck(sz<=512,'long part name');return f.read(sz).decode('utf8')
 ck(f.read(4)==b'RDS4' and rd('i')==(1,),'format');ng=rd('i')[0];ck(0<ng<=400,'parts')
 total=0;mats=collections.Counter();names=set();rows=[];phys=[];rx=[];rz=[];errs=[]
 for g in range(ng):
  name,mat,house=word(),word(),word();solid,road=rd('BB');nv,ni=rd('ii');total+=nv
  ck(0<nv<=1000000 and 0<ni<=3000000 and ni%3==0 and total<=2500000,'mesh size');ck(name not in names and name,'duplicate name '+name);names.add(name)
  p=list(struct.iter_unpack('<5f',f.read(nv*20)));ix=[x[0] for x in struct.iter_unpack('<i',f.read(ni*4))]
  ck(len(p)==nv and len(ix)==ni and min(ix)>=0 and max(ix)<nv,'indices');ck(all(all(map(math.isfinite,v)) for v in p),'nonfinite positions/UV')
  xs=[v[0] for v in p];ys=[v[1] for v in p];zs=[v[2] for v in p];box=[min(xs),min(ys),min(zs),max(xs),max(ys),max(zs)]
  if min(box[0],box[2])<-.51 or max(box[3],box[5])>1024.51:errs.append('vertices cross tile: '+name+str(box))
  if mat not in MATERIALS:errs.append('unknown material: '+mat)
  if (mat=='PhysicsOnly')!=bool(solid):errs.append('visual/physics flags inconsistent '+name)
  if mat=='PhysicsOnly':
   if road:errs.append('unexpected road attribution on physical shell '+name)
   phys.append(name)
  if not -3<min(ys)<100 or max(ys)>100:errs.append('unexpected vertical extent '+name)
  rx.extend((box[0],box[3]));rz.extend((box[2],box[5]));mats[mat]+=ni//3;rows.append((name,mat,nv,ni//3,box))
 ck(f.read(1)==b'','trailing bytes');ck(phys,'no authored collision shells')
 if errs:raise ValueError('; '.join(errs[:15]))
 return {'parts':ng,'triangles':sum(mats.values()),'vertices':total,'byMaterial':dict(mats),'shells':len(phys),'localXZ':[min(rx),min(rz),max(rx),max(rz)],'rows':rows}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('paths',nargs='+');a=p.parse_args()
 for file in a.paths:
  r=parse(file);r.pop('rows');print(file,json.dumps(r,ensure_ascii=False))
