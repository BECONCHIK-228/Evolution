from pathlib import Path
import urllib.parse as u,re,json,subprocess,concurrent.futures as cf
from PIL import Image,ImageDraw
P=Path(__file__).resolve().parents[1];r=P/'refs';records=json.loads((P/'sources/houses.json').read_text())
def fetch(url,p):
 subprocess.run(['curl','-Ls','--max-time','13','-A','Mozilla/5.0',url,'-o',str(p)])
def go(h):
 a=h['name']; ll=f"{h['lon']},{h['lat']}"; page='https://yandex.com/maps/64/kemerovo/search/'+u.quote('Кемерово, проспект Шахтёров, '+a)+'/?ll='+ll+'&z=17';f=r/(a+'-page.html');fetch(page,f);t=f.read_text();data=[]
 for m in re.finditer(r'"panorama":\s*(\{"id":)',t):
  q,_=json.JSONDecoder().raw_decode(t[m.start(1):])
  if q.get('preview') and q['id'] not in [v['id'] for v in data]:data.append(q)
 for i,q in enumerate(data[:2]):fetch(q['preview'],r/(a+'-p'+str(i)+'.jpg'))
 o={'url':page,'items':data};(r/(a+'-p.json')).write_text(json.dumps(o,ensure_ascii=False))
with cf.ThreadPoolExecutor(5) as x:list(x.map(go,records))
c=Image.new('RGB',(800,480))
for j,h in enumerate(records):
 p=r/(h['name']+'-p0.jpg')
 if not p.exists():continue
 try:im=Image.open(p);im.thumbnail((260,180));c.paste(im,((j%3)*266,(j//3)*240));ImageDraw.Draw(c).text(((j%3)*266,(j//3)*240+181),str(h['id']),fill='white')
 except:pass
c.save(r/'preview-cards.jpg')
