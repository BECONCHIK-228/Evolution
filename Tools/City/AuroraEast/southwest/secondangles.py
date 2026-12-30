import json,pathlib,subprocess,concurrent.futures as cf
from PIL import Image,ImageDraw
R=pathlib.Path(__file__).parent.parent;S=R/'refs'
def get(url,p):subprocess.run(['curl','-Ls','--max-time','14',url,'-o',str(p)],capture_output=True)
def angle(arg):
 k,lon,lat=arg;fp=S/(k+'_other.json');get(f'https://api-maps.yandex.ru/services/panoramas/1.x/?l=stv&lang=ru_RU&ll={lon},{lat}&provider=Yandex&origin=userAction',fp)
 try:d=json.loads(fp.read_bytes())['data']['Data']
 except:return
 id=d['Images']['imageId']
 def part(a):
  x,y=a;p=S/f'{k}-rev-{x}-{y}.jpg';get(f'https://pano.maps.yandex.net/{id}/3.{x}.{y}',p);return x,y,p
 im=Image.new('RGB',(1792,689))
 with cf.ThreadPoolExecutor(12) as ex:
  for x,y,p in ex.map(part,[(x,y)for x in range(7) for y in range(3)]):
   try:im.paste(Image.open(p),(x*256,y*256))
   except:pass
 im.save(S/(k+'-opposite.jpg'))
with cf.ThreadPoolExecutor(3) as ex:list(ex.map(angle,[('99',86.12224,55.40669),('101A',86.12210,55.40707),('103',86.12265,55.40755)]))
