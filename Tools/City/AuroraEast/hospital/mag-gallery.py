from pathlib import Path
import re, json,subprocess,concurrent.futures as cf
from PIL import Image,ImageDraw
s=Path('refs');u='https://yandex.ru/maps/org/1305982140/gallery/';p=s/'mag-gallery.html'
def get(url,path):subprocess.run(['curl','-Ls','--max-time','12','-A','Mozilla/5.0',url,'-o',str(path)],capture_output=True)
get(u,p);urls=[]
for v in re.findall(r'https://avatars.mds.yandex.net/get-[^"<> ]{8,180}',p.read_text()):
 m=re.search(r'(https://avatars.mds.yandex.net/get-(?:altay|tycoon|sprav|persugc|yp|ugc)/[^/]+/[^/"\\<>]+)',v.split('&quot;')[0].split('\\')[0].split('?')[0])
 if m and m[1] not in urls:urls.append(m[1])
urls=urls[:18];Path('sources/mag-gallery-urls.json').write_text(json.dumps(urls))
with cf.ThreadPoolExecutor(12)as ex: list(ex.map(lambda t:get(t[1]+'/XXL_height',s/f'mag-g{t[0]}.jpg'),enumerate(urls)))
out=Image.new('RGB',(1080,180*max(1,(len(urls)+3)//4)));d=ImageDraw.Draw(out)
for i in range(len(urls)):
 try:
  im=Image.open(s/f'mag-g{i}.jpg');im.thumbnail((268,155));x=i%4*270;y=i//4*180;out.paste(im,(x,y));d.text((x+1,y+156),str(i))
 except:pass
out.save(s/'mag-gallery.jpg')
