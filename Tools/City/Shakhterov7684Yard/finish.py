from geom import *
from pathlib import Path
import shutil,re,uuid
from PIL import Image,ImageDraw
J=OUT
tgt=J/'Game/Assets/Resources/Kemerovo'; tool=D; rloc=R/'Game/Assets/Resources/Kemerovo'
def guid(n):return uuid.uuid5(uuid.NAMESPACE_URL,'Evolution-quarter-7684:'+n).hex
def meta(path,source):
 s=source.read_text();s=re.sub(r'^guid: [0-9a-f]+','guid: '+guid(path.name),s,flags=re.M);Path(str(path)+'.meta').write_text(s)
dst=J/'Game/Assets/Scripts/CityQuarter7684Yard.cs';stats=json.loads((OUT/'qa/stats.json').read_text())
dst.write_text((D/'runtime.cs.template').read_text().replace(' HIDS ',','.join('"'+str(i*1024)+'"' for i in IDs.values())).replace(' IDS ',','.join('"'+i+'"' for i in stats['guardRoadIds'])))
meta(dst,R/'Game/Assets/Scripts/CityShakhterov8183Yard.cs.meta');meta(tgt/'Shakhterov7684Yard.bytes',rloc/'Shakhterov8183Yard.bytes.meta')
png=tgt/'Q7684WireMask.png';im=Image.new('RGBA',(128,128),(107,115,107,0));d=ImageDraw.Draw(im); 
for x in range(0,128,18):d.rectangle((x,0,x+1,127), fill=(109,117,107,240))
for y in range(0,128,24):d.rectangle((0,y,127,y+1),fill=(103,112,106,245))
im.save(png);meta(png,rloc/'Quarter8183Pavers.png.meta');m=Path(str(png)+'.meta');m.write_text(m.read_text().replace('mipMapsPreserveCoverage: 0','mipMapsPreserveCoverage: 1').replace('alphaIsTransparency: 0','alphaIsTransparency: 1'))
mat=tgt/'Q7684Wire.mat';mat.write_text((rloc/'FriendshipBranches.mat').read_text().replace('FP_Branches','Q7684Wire').replace('88cb3f653d984de0929747bc29cd3808',guid(png.name)).replace('_Cutoff: 0.42','_Cutoff: 0.32'));meta(mat,rloc/'FriendshipBranches.mat.meta')

# Independently generated seamless grey mineral noise; no tile joints or satellite imagery.
# Wrap sample indices on every octave. Shared low-cost 256px luminance map, two material tint/scale combinations.
gsize=256
rng=np.random.default_rng(7684)
def periodic_noise(n):
 ix=np.arange(gsize)*n/gsize
 i0=ix.astype('int64'); i1=(i0+1)%n; f=ix-i0; f=f*f*(3-2*f)
 a=rng.standard_normal((n,n))
 row=a[:,i0]*(1-f)+a[:,i1]*f
 return row[i0,:]*(1-f[:,None])+row[i1,:]*f[:,None]
noise=205+3.4*periodic_noise(5)+4.2*periodic_noise(12)+4.0*periodic_noise(31)+6.0*periodic_noise(93)+rng.normal(0,5.9,(gsize,gsize))
pep=rng.random((gsize,gsize));noise-=np.where(pep<.021,22.,0.);noise+=np.where(pep>.976,15.,0.)
grey=np.rint(np.clip(noise,160,242)).astype('uint8');tex=tgt/'Q7684GroundGrain.png';Image.fromarray(np.stack((grey,grey,grey),axis=-1)).save(tex)
meta(tex,rloc/'FriendshipGravel.png.meta')
shutil.copyfile(OUT/'qa/rays.json',J/'yard-rays.json');shutil.copyfile(OUT/'qa/stats.json',J/'yard-stats.json');shutil.copyfile(OUT/'qa/sockets.json',J/'yard-sockets.json')
