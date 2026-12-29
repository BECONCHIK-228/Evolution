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
out=D/'Game/Assets/Resources/Kemerovo/CourtFoliageAtlas4K.png';name='CourtFoliageAtlas4K'
out.parent.mkdir(parents=True,exist_ok=True)
x=np.fromfile(D/'atlas.raw',dtype='uint8').reshape((4096,4096,4))
def write_png(path,a):
 h,w,c=a.shape
 def chunk(tag,body):return struct.pack('>I',len(body))+tag+body+struct.pack('>I',zlib.crc32(tag+body))
 filt=np.empty((h,w*c+1),np.uint8);filt[:,0]=1;flat=a.reshape(h,w*c);filt[:,1:1+c]=flat[:,:c];filt[:,1+c:]=flat[:,c:]-flat[:,:-c]
 path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6 if c==4 else 2,0,0,0))+chunk(b'sRGB',b'\x00')+chunk(b'IDAT',zlib.compress(filt.tobytes(),6))+chunk(b'IEND',b''))
write_png(out,x)
A=x[:,:,3:4].astype('float32')/255;image=np.round(x[:,:,:3]*A+np.array([178,188,194],np.float32)*(1-A)).astype('uint8');del A
preview=np.round(image.reshape(1024,4,1024,4,3).mean((1,3))).astype('uint8');write_png(D/'preview-atlas.png',preview)
write_png(D/'preview-leaf-detail.png',image[400:1424,500:1524]);
meta=(Path(__file__).resolve().parent/'CourtFoliageAtlas4K.importer.yml').read_text()
guid=uuid.uuid5(uuid.NAMESPACE_URL,'Evolution/Kemerovo/CourtFoliageAtlas4K/v1').hex
assert 'guid: '+guid in meta
Path(str(out)+'.meta').write_text(meta)
metrics={'png':str(out),'guid':guid,'bytes':out.stat().st_size,'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'size':[4096,4096],'coverage':[float((x[y:y+2048,a:a+2048,3]>122).mean()) for y,a in [(0,0),(0,2048),(2048,0)]],'fullMipsBC3MiB':21.33336,'settings':{'clamp':True,'mipmaps':True,'preserveCoverage':True,'alphaCutoff':.48,'streamingMipmaps':True,'anisotropy':8,'filter':'trilinear','readable':False,'alpha':True,'sRGB':True,'compression':'Standalone DXT5/BC3'}};(D/'CourtFoliageAtlas4K.metrics.json').write_text(json.dumps(metrics,indent=2));print(json.dumps(metrics,indent=2))
