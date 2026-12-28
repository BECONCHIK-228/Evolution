from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).parent/'textures'; F='/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf';G='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def fit(d,txt,box,col,pa=F):
 x,y,X,Y=box;h=Y-y;w=X-x;n=int(h*1.25)
 while n>5:
  f=ImageFont.truetype(pa,n);l,t,r,b=d.textbbox((0,0),txt,font=f)
  if r-l<=w and b-t<=h:break
  n-=1
 d.text((x+(w-r+l)/2-l,y+(h-b+t)/2-t),txt,font=f,fill=col)
# Exact observed blue number-and-street plaque on blind Noginskaya 8 end.
im=Image.new('RGB',(800,180),(39,75,129));d=ImageDraw.Draw(im);d.rounded_rectangle((4,4,796,176),16,outline=(226,228,221),width=5);fit(d,'НОГИНСКАЯ',(18,30,638,150),(233,236,230));d.line((644,15,644,165),fill=(217,226,228),width=4);fit(d,'8',(657,10,783,166),(238,239,235));im.save(R/'QE_addr_nog8.png')
# Actual small pale address plaque at 6's corner. The miniature street letters are redrawn, observed number exact.
im=Image.new('RGB',(560,160),(212,208,193));d=ImageDraw.Draw(im);d.rounded_rectangle((3,3,155,157),7,outline=(101,100,92),width=4);fit(d,'6',(13,12,145,151),(59,58,50),G);fit(d,'УЛ. ЦИМЛЯНСКАЯ',(166,45,554,116),(94,88,77),G);im.save(R/'QE_addr_tsim6.png')
# Blue ministry/educational institution fascia photographed in 2025. Readable lines replicated; pre-reorganization institution name deliberately not invented.
im=Image.new('RGB',(1800,300),(44,84,151));d=ImageDraw.Draw(im);d.rectangle((5,5,1794,294),outline=(175,193,214),width=4);fit(d,'Министерство образования Кузбасса',(35,19,1765,93),(240,243,239),G);fit(d,'Государственное профессиональное образовательное учреждение',(34,102,1766,174),(241,243,241),G);fit(d,'г. Кемерово',(30,186,1770,264),(240,242,239),G);im.save(R/'QE_campus_sign.png')
