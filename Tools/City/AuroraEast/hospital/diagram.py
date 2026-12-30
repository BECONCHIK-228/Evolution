from PIL import Image,ImageDraw
from pathlib import Path
import json
o=json.loads(Path('sources/all-candidates.json').read_text()); im=Image.new('RGB',(1400,800),'#344236');d=ImageDraw.Draw(im)
def f(x,z):return (int(590+.8*(x-1035)+1.9*(z-2452)),int(200+1.9*(x-1035)-.8*(z-2452)))
for k,v in o.items():
 c=f(v['x'],v['z'])
 d.polygon([f(v['x']+a,v['z']+b)for a,b in v['rings'][0]],fill='#a8a398',outline='white');d.text(c,k,fill='black',stroke_width=1,stroke_fill='white')
im.save('refs/index.png')
