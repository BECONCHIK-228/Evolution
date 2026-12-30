"""Coherent fictional art screens, intentionally not traced from actual property or security fencing."""
from context_art import *
from shapely.geometry import LineString
# Broad artistic contours are rounded approximate game visual composition, not the institutional lot line.
# We model decorative visual framing; no actual gate, fence layout or access logic.
# Test several smooth design offsets against existing rendered game roads/surfaces.
candidate={
 'frontArt':[(342,406),(355,401),(382,399),(409,402),(441,401),(474,399),(509,400),(537,401),(549,406)],
 'eastArt':[(549,406),(561,417),(570,432),(574,447),(568,459),(552,472),(531,484),(513,496),(505,508)],
 'southOfEastArt':[(505,508),(502,526),(501,545),(495,564),(484,583),(468,599),(450,608)],
 'westArt':[(342,406),(332,420),(328,440),(337,460),(350,480),(367,498),(369,515),(370,542),(368,566),(369,590),(373,609)],
 'courtArt':[(373,609),(377,617),(397,619),(424,619),(448,619),(450,608)],
 'alternateSouth':[(372,574.1),(392,574.2),(412,574.1),(437,574.0),(460,574.1),(482,572.0)],
}
def path(points):return project(LineString(points))
for k,vs in candidate.items():
 ln=path(vs);print(k,'length',round(ln.length,1),'runs protected-hard',sorted([round(x.length,1)for x in lineparts(ln.difference(hard.buffer(.32)))],reverse=True),'runs plants',sorted([round(x.length,1)for x in lineparts(ln.difference(blocked.buffer(.20)))],reverse=True))
x0,y0,x1,y1=305,380,595,655;K=3;im=Image.open(B/'game-art-context.jpg').copy();dd=ImageDraw.Draw(im);colors=['#e04436','#a158db','#347dff','#de9635','#42b175','#50412d']
for i,(k,vs)in enumerate(candidate.items()):
 dd.line([((x-x0)*K,(y-y0)*K)for x,y in vs],fill=colors[i],width=3)
 for q in lineparts(path(vs).difference(hard.buffer(.32))):
  dd.line([((pix(*p)[0]-x0)*K,(pix(*p)[1]-y0)*K)for p in q.coords],fill='#ffffaa',width=3)
im.save(B/'design-context.jpg',quality=92)
