import os,math,json,re,urllib.parse,urllib.request,concurrent.futures as cf,pathlib,subprocess
from urllib.parse import quote
R=pathlib.Path(__file__).parent.parent; data=json.loads((R/'sources/footprints.json').read_text());H={'User-Agent':'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Safari/605.1.15','Accept-Language':'ru-RU,ru;q=0.9'}
def dl(name,url):
 p=R/'refs'/name
 try:
  subprocess.run(['curl','-Ls','--max-time','14','-A',H['User-Agent'],url,'-o',str(p)],capture_output=True);b=p.read_bytes();print(name,len(b),b[:95],flush=True);return b
 except Exception as e: print(e)
jobs=[]
for name,offset in [('72',(-46,0)),('72A',(0,0)),('70',(-15,10)),('70A',(0,0)),('70B',(0,0)),('72B',(0,0)),('72V',(0,0))]:
 d=data[name];lon=d['lon']+offset[0]/63200;lat=d['lat']+offset[1]/111320;ru=name.replace('A','А').replace('B','Б').replace('V','В')
 jobs+=[(name+'_pano.json',f'https://api-maps.yandex.ru/services/panoramas/1.x/?l=stv&lang=ru_RU&ll={lon},{lat}&provider=Yandex&origin=userAction'),(name+'_goog.json',f'https://maps.googleapis.com/maps/api/js/GeoPhotoService.SingleImageSearch?pb=!1m5!1sapiv3!5sUS!11m2!1d{lat}!2d{lon}!2m1!1e2!3m3!2m2!1sen!2sUS!4v1&callback=cb'),(name+'_map.html','https://yandex.ru/maps/64/kemerovo/?'+urllib.parse.urlencode({'text':'Кемерово проспект Шахтеров '+ru,'ll':f'{lon},{lat}','z':18})),(name+'_praw.html',f'https://prawdom.ru/dom.php?hm=miners14_{name.lower()}')]
jobs+=[('satellite.jpg','https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox=86.1230,55.40425,86.12985,55.40775&bboxSR=4326&imageSR=3857&size=1000,900&format=jpg&f=image')]
with cf.ThreadPoolExecutor(12) as ex: list(ex.map(lambda v:dl(*v),jobs))
