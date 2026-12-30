from pathlib import Path
import math,json,subprocess,re,urllib.parse,concurrent.futures as cf
from PIL import Image,ImageDraw,ImageOps
from io import BytesIO
ids={'18':'89918277632','16':'89918316544','113':'100378357760','auxU':'101244358656','12':'89918283776','k2':'89918315520','auxS':'89918215168'}
a=json.loads(Path('sources/all-candidates.json').read_text());data={s:a[k] for s,k in ids.items()};Path('sources/footprints.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
H='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Version/18.6 Safari/605.1.15'
def get(url,name):
 p=Path('refs')/name
 if not p.exists():subprocess.run(['curl','-Ls','--max-time','13','-A',H,url,'-o',str(p)],capture_output=True)
 return p.read_bytes() if p.exists() else b''
def qa(t):
 n,k,dx,dz=t;c=data[k];ll=f"{c['lon']+dx/63200},{c['lat']+dz/111320}";u='https://api-maps.yandex.ru/services/panoramas/1.x/?l=stv&lang=ru_RU&ll='+ll+'&provider=Yandex&origin=userAction'
 try:
  raw=json.loads(get(u,n+'.json'))['data']['Data'];I=raw['Images']['imageId'];url=raw.get('Point',{}); print(n,I,url,flush=True)
  imgs=[];url=f'https://pano.maps.yandex.net/{I}/3.'
  def tile(k):
   x,y=k
   try:return x,y,Image.open(BytesIO(get(url+f'{x}.{y}',n+f'_{x}_{y}.jpg'))).convert('RGB')
   except:return x,y,None
  im=Image.new('RGB',(1792,768))
  with cf.ThreadPoolExecutor(12) as ex:
   for x,y,img in ex.map(tile,[(x,y) for x in range(7) for y in range(3)]):
    if img:im.paste(img,(x*256,y*256))
  im.save('refs/'+n+'_360.jpg')
 except Exception as e: print(n,str(e)[:90],flush=True)
def card(t):
 k,addr=t;c=data[k];qs=urllib.parse.urlencode(dict(text='Кемерово '+addr,ll=f"{c['lon']},{c['lat']}",z=18));txt=get('https://yandex.ru/maps/64/kemerovo/?'+qs,k+'_card.html').decode('utf8','ignore');m=re.search(r'<script type="application/json" class="state-view">(.*?)</script>',txt)
 if m:
  try:
   d=json.loads(m[1])['stack'][0]['response']['items'][0]; dd={j:d.get(j)for j in ['address','coordinates','panorama','photos','title','id','type']};Path('refs/'+k+'_card.json').write_text(json.dumps(dd,indent=2,ensure_ascii=False));print(k,dd['address'],dd['title'],dd['id'],flush=True)
   if dd['panorama'] and dd['panorama'].get('preview'):get(dd['panorama']['preview'],k+'_preview.jpg')
   for i,item in enumerate((dd['photos']or{}).get('items',[])[:5]):
    u=item.get('urlTemplate','').replace('%s','orig' if 'core-pht' in item.get('urlTemplate','') else 'XXL_height');get(u,k+f'_f{i}.jpg')
  except Exception as e:print(k,str(e)[:120])
def sat():
 u='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox=86.1218,55.4090,86.1260,55.4118&bboxSR=4326&imageSR=3857&size=1000,900&format=jpg&f=image';get(u,'sat.jpg')
tp=[('s','k2',20,-5),('m','113',-15,0),('e','auxU',10,24),('w','16',-5,-30),('n','18',-30,-6)]
with cf.ThreadPoolExecutor(12)as ex:
 jobs=[ex.submit(qa,v)for v in tp]+[ex.submit(card,v)for v in [('113','проспект Шахтеров 113'),('16','Магнесия проспект Шахтеров 113/1'),('18','улица Авроры 18'),('k2','проспект Шахтеров 113 к2'),('auxU','проспект Шахтеров 113З')]]+[ex.submit(sat)]
 for j in jobs:j.result()
imgs=[]
for p in sorted(Path('refs').glob('*.jpg')):
 if not re.search(r'(?:_360|_preview|_f\d+|sat)\.jpg$',p.name):continue
 try:
  i=Image.open(p).convert('RGB');i.thumbnail((720,210));imgs.append((p.name,i.copy()))
 except:pass
if imgs:
 im=Image.new('RGB',(1440,235*((len(imgs)+1)//2)),(20,25,32));dr=ImageDraw.Draw(im)
 for j,(s,i) in enumerate(imgs):x=(j%2)*720;y=(j//2)*235;im.paste(i,(x,y));dr.text((x+1,y+209),s)
 im.save('refs/contact.jpg')
