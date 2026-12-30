from pathlib import Path
import re,json,subprocess,concurrent.futures as cf
from PIL import Image,ImageDraw
R=Path(__file__).parent.parent;s=R/'refs'
def get(url,path):subprocess.run(['curl','-Ls','--max-time','13','-A','Mozilla/5.0',url,'-o',str(path)],capture_output=True)
def org(it):
 k,oid=it;u='https://yandex.ru/maps/org/'+oid+'/gallery/';fp=s/('g'+k+'.html');get(u,fp);found=[]
 for x in re.findall(r'https://avatars.mds.yandex.net/get-[^"<> ]{8,180}',fp.read_text(errors='replace')):
  x=x.split('&quot;')[0].split('\\')[0].split('?')[0];m=re.search(r'(https://avatars.mds.yandex.net/get-(?:altay|tycoon|sprav|persugc|yp|ugc)/[^/]+/[^/"\\<>]+)',x)
  if m and m[1] not in found:found.append(m[1])
 jobs=[(i,x+'/L_height') for i,x in enumerate(found[:10])]
 with cf.ThreadPoolExecutor(5) as ex:list(ex.map(lambda t:get(t[1],s/(f'gallery-{k}-{t[0]:02}.jpg')),jobs))
 return k,{'gallery':u,'images':jobs}
ids={'mall':'1125891821','fix':'91079110023','med':'1565545943','market':'1048883538','ozon':'81351355881'}
with cf.ThreadPoolExecutor(4) as ex:res=dict(ex.map(org,ids.items()))
(R/'sources/gallery-evidence.json').write_text(json.dumps(res,ensure_ascii=False,indent=2));add=json.loads((R/'sources/address-evidence.json').read_text());js=[(u.replace('image_size=XXL_height','image_size=orig'),s/f'{k}-street{i}.jpg') for k,v in add.items() for i,u in enumerate(v['photos'])]
with cf.ThreadPoolExecutor(6) as ex:list(ex.map(lambda v:get(*v),js))
ims=[]
for p in sorted([*s.glob('gallery-*.jpg'),*s.glob('*-street*.jpg')]):
 try:i=Image.open(p).convert('RGB');i.thumbnail((230,145));ims.append((p.name,i.copy()))
 except:pass
a=Image.new('RGB',(960,165*((len(ims)+3)//4)),(35,35,35));d=ImageDraw.Draw(a)
for i,(k,img) in enumerate(ims):x=i%4*240;y=i//4*165;a.paste(img,(x,y));d.text((x+1,y+144),k,fill='white')
a.save(s/'gallery.jpg')
