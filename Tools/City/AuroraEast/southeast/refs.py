import json,subprocess,re,math,pathlib,urllib.parse,concurrent.futures as cf
from PIL import Image,ImageDraw
R=pathlib.Path(__file__).parent.parent;S=R/'refs';f=json.loads((R/'sources/footprints.json').read_text());ua='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Safari/605.1.15';jobs=[]
def fetch(job):
 name,url=job
 try:subprocess.run(['curl','-Ls','--max-time','13','-A',ua,url,'-o',str(S/name)],capture_output=True)
 except:pass
def batch(j):
 with cf.ThreadPoolExecutor(12) as ex:list(ex.map(fetch,j))
for k,d in f.items():
 jobs.append((k+'.html','https://yandex.ru/maps/64/kemerovo/?'+urllib.parse.urlencode(dict(text='Кемерово проспект Шахтеров '+k.replace('A','А'),ll=f"{d['lon']},{d['lat']}",z=18))))
 for n,delta in enumerate([(-.00025,.00012),(.00033,-.00015)]):jobs.append((f'{k}pan{n}.json',f"https://api-maps.yandex.ru/services/panoramas/1.x/?l=stv&lang=ru_RU&ll={d['lon']+delta[0]},{d['lat']+delta[1]}&provider=Yandex&origin=userAction"))
lat=[d['lat'] for d in f.values()];lon=[d['lon'] for d in f.values()];sat=f'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox={min(lon)-.0012},{min(lat)-.0007},{max(lon)+.001},{max(lat)+.0007}&bboxSR=4326&imageSR=3857&size=880,700&format=jpg&f=image';jobs.append(('satellite.jpg',sat));batch(jobs);jobs=[];ev={}
for k,d in f.items():
 v={};ev[k]=v
 try:
  q=json.loads(re.search(r'<script type="application/json" class="state-view">(.*?)</script>',(S/(k+'.html')).read_text()).group(1))['stack'][0]['response']['items'][0];v.update({key:q.get(key) for key in ['address','coordinates','entrances','panorama','seoname']});v['photos']=[o['urlTemplate'].replace('%s','XXL_height') for o in q.get('photos',{}).get('items',[])[:6]];b=q.get('businesses',{});v['businesses']=[(o.get('title'),o.get('id')) for o in (b.get('items',[]) if isinstance(b,dict) else b)];
  if v.get('panorama'):jobs.append((k+'_P.jpg',v['panorama']['preview']))
  jobs.extend((k+'_F'+str(i)+'.jpg',u) for i,u in enumerate(v['photos']));print(k,v['address'],v['businesses'],flush=True)
 except Exception as e:print(k,str(e),flush=True)
 v['panoLookups']=[]
 for n in range(2):
  try:
   a=json.loads((S/f'{k}pan{n}.json').read_text())['data']['Data'];I=a['Images']['imageId'];v['panoLookups'].append((a['panoramaId'],a['Point']['coordinates']));
   for x in range(7):jobs.append((f'{k}_{n}_{x}.jpg',f'https://pano.maps.yandex.net/{I}/3.{x}.1'))
  except:pass
(R/'sources/address-evidence.json').write_text(json.dumps(ev,ensure_ascii=False,indent=2));(R/'sources/satellite-url.txt').write_text(sat);batch(jobs)
ls=[]
for k in f:
 for n in range(2):
  im=Image.new('RGB',(1792,256));
  for x in range(7):
   try:im.paste(Image.open(S/f'{k}_{n}_{x}.jpg'),(x*256,0))
   except: pass
  im.thumbnail((910,130));ls.append((f'{k} pano{n}',im))
 photos=[]
 for p in [S/(k+'_P.jpg'),*sorted(S.glob(k+'_F*.jpg'))]:
  try:im=Image.open(p).convert('RGB');im.thumbnail((270,170));photos.append((p.name,im.copy()))
  except:pass
 for a in range(0,len(photos),3):
  im=Image.new('RGB',(850,170));
  for j,(_,b) in enumerate(photos[a:a+3]):im.paste(b,(j*280,0))
  ls.append((' '.join(t[0] for t in photos[a:a+3]),im))
h=sum(i.height+20 for _,i in ls);o=Image.new('RGB',(910,h),(41,43,47));t=ImageDraw.Draw(o);y=0
for title,im in ls:o.paste(im,(0,y));y+=im.height;t.text((5,y),title,fill='white');y+=20
o.save(S/'overview.jpg')
