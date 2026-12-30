from pathlib import Path
import re, json,subprocess,concurrent.futures as cf
from PIL import Image,ImageDraw,ImageOps
s=Path(__file__).parent.parent/'refs'
def get(url,path):
 subprocess.run(['curl','-Ls','--max-time','15','-A','Mozilla/5.0',url,'-o',str(path)],capture_output=True)
def org(it):
 k,oid=it; u='https://yandex.ru/maps/org/'+oid+'/gallery/';fp=s/('g'+k+'.html');get(u,fp)
 raw=fp.read_text(errors='replace'); found=[]
 for x in re.findall(r'https://avatars.mds.yandex.net/get-[^"<> ]{8,180}',raw):
  x=x.split('&quot;')[0].split('\\')[0].split('?')[0];m=re.search(r'(https://avatars.mds.yandex.net/get-(?:altay|tycoon|sprav|persugc|yp|ugc)/[^/]+/[^/"\\<>]+)',x)
  if m and m[1] not in found: found.append(m[1])
 jobs=[(i,x+'/XXL_height')for i,x in enumerate(found[:24])]
 def grab(obj):
  i,u=obj;p=s/(f'gallery-{k}-{i:02}.jpg');get(u,p)
 with cf.ThreadPoolExecutor(12) as ex: list(ex.map(grab,jobs))
 return k,{'gallery':u,'images':jobs}
ids={'dent':'222768995247','kg239':'1188472615','fitness':'1289905638','kg238':'','art':'1083920914'}
a=json.loads((s.parent/'sources/address-evidence.json').read_text());ids['kg238']=a['72V']['businesses'][0][1]
with cf.ThreadPoolExecutor(5) as ex: result=dict(ex.map(org,ids.items()))
(s.parent/'sources/gallery-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
for k in ids:
 imgs=[]
 for p in sorted(s.glob('gallery-'+k+'-*.jpg')):
  try:
   im=Image.open(p).convert('RGB');im.thumbnail((248,142));imgs.append((p.name,im.copy()))
  except:pass
 if not imgs:continue
 out=Image.new('RGB',(1000,164*((len(imgs)+3)//4)),(25,25,25));d=ImageDraw.Draw(out)
 for i,(l,im) in enumerate(imgs):
  x=i%4*250;y=i//4*164;out.paste(im,(x,y));d.text((x+1,y+141),l,fill='white')
 out.save(s/('gallery-'+k+'.jpg'))
