from pathlib import Path
import json,re,subprocess,math,concurrent.futures as cf
from PIL import Image,ImageOps,ImageDraw
R=Path(__file__).parent.parent;S=R/'refs';notes={};jobs=[]
for p in sorted(S.glob('*_map.html')):
 n=p.name.split('_')[0];d=json.loads(re.search(r'<script type="application/json" class="state-view">(.*?)</script>',p.read_text()).group(1))['stack'][0]['response']['items'][0]; b=d.get('businesses',{}); print(n,d['address'],d['coordinates'],d.get('entrances'),str(b)[:120]);dd=notes[n]={k:d.get(k) for k in ['address','coordinates','entrances','panorama','photos','seoname','encodedCoordinates']}; dd['businesses']=[(x.get('title'),x.get('id')) for x in (b.get('items',[]) if isinstance(b,dict) else b)];pan=d.get('panorama',{}); jobs.append((n+'_P.jpg',pan.get('preview'))) if pan else None
 for i,v in enumerate(d.get('photos',{}).get('items',[])[:3]):
  url=v.get('urlTemplate','').replace('%s','orig' if 'core-pht' in v.get('urlTemplate','') else 'XXL_height');jobs.append((n+'_F'+str(i)+'.jpg',url))
 a=json.loads((S/(n+'_pano.json')).read_text())['data']['Data'];I=a['Images']['imageId']
 for x in range(7):
  for y in range(0,3):jobs.append((f'{n}_tile_{x}_{y}.jpg',f'https://pano.maps.yandex.net/{I}/3.{x}.{y}'))
(R/'sources/address-evidence.json').write_text(json.dumps(notes,indent=2,ensure_ascii=False))
def get(v):
 k,u=v
 if u: subprocess.run(['curl','-Ls','--max-time','10',u,'-o',str(S/k)],capture_output=True)
with cf.ThreadPoolExecutor(22) as ex: list(ex.map(get,jobs))
imgs=[]
for n in sorted(notes):
 pp=Image.new('RGB',(1792,768))
 for x in range(7):
  for y in range(3):
   try: pp.paste(Image.open(S/f'{n}_tile_{x}_{y}.jpg'),(x*256,y*256))
   except: pass
 pp.save(S/(n+'_360.jpg'));
 for p in [S/(n+'_P.jpg'),*sorted(S.glob(n+'_F*.jpg'))]:
  try:
   im=Image.open(p).convert('RGB');im.thumbnail((370,199));imgs.append((p.name,im.copy()))
  except: pass
out=Image.new('RGB',(1110,222*((len(imgs)+2)//3)),(27,27,27)); dr=ImageDraw.Draw(out)
for i,(l,im) in enumerate(imgs):
 x=(i%3)*370;y=(i//3)*222;out.paste(im,(x,y));dr.text((x+4,y+200),l,fill='white')
out.save(S/'overview.jpg')
