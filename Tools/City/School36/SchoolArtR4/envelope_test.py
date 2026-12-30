from context_art import *
# Only previous artistic surfaces+game building shape. No reading/using institutional lot boundary.
base=union([AG,school]).buffer(14,quad_segs=8,join_style=1).buffer(-11,quad_segs=8,join_style=1)
base=max(polys(base),key=lambda p:p.area).simplify(3.2,preserve_topology=True)
x0,y0,x1,y1=305,380,595,655;K=3;im=Image.open(B/'game-art-context.jpg').copy();dd=ImageDraw.Draw(im);colors=['#e04436','#a158db','#347dff','#de9635','#42b175','#50412d']
for i,dist in enumerate([-3,-1,1,3,5,7]):
 q=base.buffer(dist,quad_segs=7,join_style=1);ln=max(polys(q),key=lambda p:p.area).boundary
 ls=lineparts(ln.difference(blocked.buffer(.26)));r=sorted([p.length for p in ls],reverse=True)
 print(dist,'len',round(ln.length),'usable',round(sum(n for n in r if n>15)),'runs',[round(n)for n in r[:12]])
 dd.line([((pix(*p)[0]-x0)*K,(pix(*p)[1]-y0)*K)for p in ln.coords],fill=colors[i],width=2)
 for g in ls:
  if g.length>18:dd.line([((pix(*p)[0]-x0)*K,(pix(*p)[1]-y0)*K)for p in g.coords],fill=colors[i],width=4)
im.save(B/'envelope-context.jpg',quality=90)
