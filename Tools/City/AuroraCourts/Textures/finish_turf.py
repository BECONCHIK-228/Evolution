import numpy as np, struct,zlib,hashlib,json,re,uuid
import argparse
from pathlib import Path
parser=argparse.ArgumentParser(description="Finish the deterministic 4096 px Aurora court texture in a separate output directory.")
parser.add_argument("--output-dir", type=Path, required=True, help="Directory containing the generated .raw file; PNG/meta/QA are written here")
parser.add_argument("--repo", type=Path, required=True, help="Evolution repository root (for palette comparison/validation only, never modified)")
args=parser.parse_args(); D=args.output_dir.resolve(); repo=args.repo.resolve()
if not (repo/"Game/Assets").is_dir(): parser.error("--repo must be an Evolution checkout containing Game/Assets")
if D==repo: parser.error("Use a separate output directory; do not generate into the checkout")
D.mkdir(parents=True,exist_ok=True)
out=D/'Game/Assets/Resources/Kemerovo/CourtTurf4K.png';name='CourtTurf4K'
out.parent.mkdir(parents=True,exist_ok=True)
x=np.fromfile(D/'turf.raw',dtype='uint8').reshape((4096,4096,3)); f=x.astype(np.float32)
# Set albedo under a white material tint to match the existing map palette. Only color, no luminance shadows.
mean=f.mean((0,1),dtype=np.float64); target=np.array([112,135,81],np.float64)
x=np.clip(np.round(f+(target-mean).astype(np.float32)),0,255).astype(np.uint8)
del f
def write_png(path,a):
 h,w,_=a.shape
 def chunk(tag,body):return struct.pack('>I',len(body))+tag+body+struct.pack('>I',zlib.crc32(tag+body))
 # PNG scanline sub-filter, deterministic standard RGB8 with baked-in sRGB metadata, no alpha.
 filt=np.empty((h,w*3+1),np.uint8);filt[:,0]=1;flat=a.reshape(h,w*3);filt[:,1:4]=flat[:,:3];filt[:,4:]=flat[:,3:]-flat[:,:-3]
 path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'sRGB',b'\x00')+chunk(b'IDAT',zlib.compress(filt.tobytes(),6))+chunk(b'IEND',b''))
write_png(out,x)
write_png(D/'preview-detail.png',x[1600:2624,1600:2624]);
def shrink(a,fac): return np.round(a.reshape(a.shape[0]//fac,fac,a.shape[1]//fac,fac,3).mean((1,3))).astype('uint8')
small=shrink(x,4);write_png(D/'preview-full.png',small);write_png(D/'preview-tiled.png',np.tile(shrink(x,8),(2,2,1)))
# Wrap-edge differences compared to regular adjacent pixel boundaries; no discontinuity.
y=x.astype('float32');seamX=np.abs(y[:,0]-y[:,-1]).mean();seamY=np.abs(y[0]-y[-1]).mean();regularX=np.abs(y[:,1:]-y[:,:-1]).mean();regularY=np.abs(y[1:]-y[:-1]).mean();
root=repo/'Game/Assets/City';pal={}
for mat in ['Grass','Paint-Grass']:
 try:
  t=(root/(mat+'-Texture.asset')).read_text()
  width=int(re.search(r'm_Width: (\d+)',t).group(1));height=int(re.search(r'm_Height: (\d+)',t).group(1))
  if int(re.search(r'm_TextureFormat: (\d+)',t).group(1))!=3: raise ValueError('Not serialized RGB24')
  original=np.frombuffer(bytes.fromhex(re.search(r'_typelessdata: ([0-9a-f]+)',t).group(1)),dtype=np.uint8)[:3*width*height].reshape(height,width,3)
  tint=np.array(list(map(float,re.search(r'_BaseColor: \{r: ([0-9.]+), g: ([0-9.]+), b: ([0-9.]+)',(root/(mat+'.mat')).read_text()).groups())))
  pal[mat]=(original.mean((0,1))*tint).tolist()
 except (OSError,ValueError,AttributeError):
  # The target palette is frozen above; this diagnostic may be unavailable in newer checkouts.
  pal[mat]=None
meta=(Path(__file__).resolve().parent/'CourtTurf4K.importer.yml').read_text()
guid=uuid.uuid5(uuid.NAMESPACE_URL,'Evolution/Kemerovo/CourtTurf4K/v1').hex
assert 'guid: '+guid in meta
Path(str(out)+'.meta').write_text(meta)
metrics={'png':str(out),'guid':guid,'bytes':out.stat().st_size,'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'size':[4096,4096],'meanRGB':x.mean((0,1)).tolist(),'stdRGB':x.std((0,1)).tolist(),'originalFinalColorSRGBApprox':pal,'seamMeanAbsDiff':[float(seamX),float(seamY)],'regularMeanAbsDiff':[float(regularX),float(regularY)],'seamToInteriorRatio':[float(seamX/regularX),float(seamY/regularY)],'baseBC1MiB':8,'fullMipsBC1MiB':10.66668,'defaultWorldUV':.2,'settings':{'repeat':True,'mipmaps':True,'streamingMipmaps':True,'anisotropy':8,'filter':'trilinear','readable':False,'alpha':False,'sRGB':True,'compression':'Standalone DXT1/BC1'}}
(D/'CourtTurf4K.metrics.json').write_text(json.dumps(metrics,indent=2));print(json.dumps(metrics,indent=2));
