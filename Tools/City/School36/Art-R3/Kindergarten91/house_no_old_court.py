"""Build only kindergarten 91/2 on top of Evolution's authored South12 native support.
Usage: blender -b --factory-startup --python build.py -- <Evolution-repo> <scratch-folder>
No project files are written; atlas, existing prefab, City.bytes and collision stay in place.
"""
from pathlib import Path
import sys,json,hashlib,math
import bpy
import mathutils
args=sys.argv[sys.argv.index('--')+1:]
repo=Path(args[0]).resolve(); wd=Path(args[1]).resolve(); (wd/'output').mkdir(exist_ok=True,parents=True)
base=repo/'Tools/City/Microdistrict1213/south/source'
library=base/'build.py'
raw=library.read_text()
# Inherit the accepted generator's actual shell, pivot, FBX axes, LOD names, atlas and collision.
# Geometry refinements are applied only for this ID. Never execute the original multi-building export loop.
raw=raw[:raw.index('photo_records=')]
raw=raw.replace("ROOT=Path(__file__).resolve().parents[3];TOOL=Path(__file__).parent; AS=ROOT/'Game/Assets/City/Buildings/South12'; GEN=ROOT/'editable'; GEN.mkdir(exist_ok=True)", "ROOT=repo; TOOL=base; AS=repo/'Game/Assets/City/Buildings/South12'; GEN=wd/'output'")
raw=raw.replace("dest=AS/(fname+'.fbx')","dest=GEN/(fname+'.fbx')")
raw=raw.replace("  for i,e in enumerate(ee):\n   L=e.L;", """  for i,e in enumerate(ee):
   if name=='66А' and i==front:
    # Preserve the accepted collision slab and stair mesh byte geometry via the same generator.
    if cc:
     a,label,_=entry_edges[i][0]; entry(Batch(0),cc,e,a,label,h['pivot'],doors,True)
    facade91(b,e,top,near,i==label_i)
    height_max=max(height_max,top+1.33)
    continue
   L=e.L;""")
raw=raw.replace("e.quad(b,0,L,0,min(baseh,top),0,base,near);e.quad(b,0,L,min(baseh,top),top,0,wall,near)","""e.quad(b,0,L,0,min(baseh,top),0,base if not ped else 'terra',near);e.quad(b,0,L,min(baseh,top),top,0,wall,near)
   if ped:
    # Wrap the apricot / ivory school render into the four wings; no arbitrary store signage.
    e.quad(b,0,L,.54,1.53,.014,'cream',near)
    tint='apricot' if i%4 in (0,1) and not ent_known(e,entry_edges,i) else 'cream'
    if tint!='cream':e.quad(b,0,L,1.53,top,.013,tint,near)
    e.quad(b,0,L,top-.86,top-.58,.02,'fawn' if tint=='apricot' else 'buff')
    if near:e.quad(b,0,L,0,.39,.021,'terra')
""")
# Rebuild only the storefront look of the nursery windows with its characteristic wide horizontal lights.
raw=raw.replace("pane(b,e,u,w,z,ht,'stairswin' if stair else 'win2' if (j*7+f//3+i)%6==0 else 'win',near)","""if ped: sash91(b,e,u,min(step*.81,3.0) if not stair else w,z,ht,near,3 if not stair else 2,(j+f+i)%5,.065)
      else:pane(b,e,u,w,z,ht,'stairswin' if stair else 'win2' if (j*7+f//3+i)%6==0 else 'win',near)""")
assert "facade91(b,e,top,near,i==label_i)" in raw and 'dest=GEN/' in raw
def ent_known(e,ents,i):return i in ents
def strip(b,e,s0,s1,z0,z1,d,col):
 if z1-z0>.0001 and s1-s0>.0001:e.quad(b,s0,s1,z0,z1,d,col)
def sash91(b,e,s,w,z,h,near,n=4,variant=0,depth=.12):
 # One rectangle per tint; the rail faces are co-planar individually, with ~1.2cm relief per layer.
 # physical glass texture already in the old atlas and one draw call; no new renderer or atlas.
 if not near:
  # Distant mullions collapse into a single textured sash quad; no per-window geometry beyond LOD0.
  strip(b,e,s-w/2,s+w/2,z,z+h,depth,'win2' if n>2 else 'win')
  return
 def q(a,c,lo,hi,d,k):strip(b,e,a,c,lo,hi,d,k)
 a=s-w/2; c=s+w/2
 q(a-.047,c+.047,z-.04,z+h+.044,depth-.018,'grit')
 q(a,c,z,z+h,depth,'silver')
 f=.045 if near else .06
 q(a+f,c-f,z+f,z+h-f,depth+.005,['glass','glass2','glass3','glass2','glass'][variant%5])
 for j in range(1,n):q(a+w*j/n-f*.48,a+w*j/n+f*.48,z+.01,z+h-.01,depth+.013,'silver')
 q(a+.015,c-.015,z+h*.66-.027,z+h*.66+.027,depth+.014,'ivory')
 if near:
  e.box(b,a-.08,c+.08,depth-.004,depth+.10,z-.065,z-.027,'concrete')
def facade91(b,e,top,near,label_here):
 L=e.L;mid=.5*L
 def q(a,c,lo,hi,d,k):strip(b,e,a,c,lo,hi,d,k)
 def normalized(a,c,lo,hi,d,k):q(a*L,c*L,lo,hi,d,k)
 def p(a,d,z):return e.p(a*L,d,z)
 # Front end in photos 2,5,7 and 9: broad warm cream return, shallow symmetrical stepped rose band,
 # circular fanlight in a clipped, not spear-shaped, pediment. Preserve the existing width and cornice.
 e.quad(b,0,L,0,top,0,'cream',True if near else False);q(0,L,0,.46,.015,'terra')
 normalized(.318,.682,2.77,top,.04,'salmon')
 normalized(.273,.727,top-.25,top,.044,'salmon')
 for a,c in [(.00,.32),(.68,1.0)]:
  normalized(a,c,top-1.10,top-.78,.043,'fawn')
 normalized(.25,.316,top-1.1,top-.26,.045,'fawn');normalized(.684,.75,top-1.1,top-.26,.045,'fawn')
 pts=[(0,top),(.245,top+.035),(.34,top+.43),(.442,top+1.15),(.56,top+1.15),(.66,top+.43),(.755,top+.035),(1,top)]
 for (a,za),(c,zb) in zip(pts,pts[1:]):
  # trapezoids are front, back and inclined flashing. Avoid zero-area edge triangles.
  bot=top-.04
  b.face([p(a,.051,bot),p(c,.051,bot),p(c,.051,zb),p(a,.051,za)],'salmon' if .24<a<.76 and c<.76 else 'cream',e.out)
  b.face([p(a,.09,za),p(c,.09,zb),p(c,-.20,zb),p(a,-.20,za)],'roof_light',(0,0,1))
  b.face([p(a,-.19,za),p(c,-.19,zb),p(c,-.19,bot),p(a,-.19,bot)],'plaster',(-e.n.x,-e.n.y,0))
  b.face([p(a,.093,za-.052),p(c,.093,zb-.052),p(c,.093,zb+.014),p(a,.093,za+.014)],'metal',e.out)
 for i,(u,w) in enumerate(((.138,.184),(.292,.080),(.708,.080),(.862,.184))):
  for j,z in enumerate((.95,4.0)):sash91(b,e,L*u,L*w,z,1.54,near,4 if w>.1 else 2,(i+j)%5)
 for z in (4.38,):sash91(b,e,mid,L*.096,z,.98,near,2,2,.122)
 # Fanlight set in concentric pale plaster / aluminium rings. Ref 2/5/7.
 zc=top+.26; R=.57;seg=24 if near else 12
 def polar(r,t,d):return e.p(mid+r*math.cos(t),d,zc+r*math.sin(t))
 for i in range(seg):
  a,c=(2*math.pi*i/seg,2*math.pi*(i+1)/seg)
  b.face([polar(R+.07,a,.116),polar(R+.07,c,.116),polar(R-.012,c,.116),polar(R-.012,a,.116)],'silver',e.out)
  b.face([e.p(mid,.109,zc),polar(R,a,.109),polar(R,c,.109)],'glass2',e.out)
 q(mid-.024,mid+.024,zc-R,zc+R,.135,'silver');q(mid-R,mid+R,zc-.025,zc+.025,.136,'silver')
 # Two horizontal wall grilles are square accents in documented finish, not 3D service infrastructure.
 for t in (.23,.77):
  u=t*L;q(u-.13,u+.13,top-.69,top-.38,.074,'brown')
  if near:
   for j in range(3):q(u-.12,u+.12,top-.65+j*.084,top-.632+j*.084,.080,'grit')
 # Low broad front projection and shallow triangular cream soffit, maroon metal edges.
 porch=mid
 e.box(b,porch-2.27,porch+2.27,.025,1.14,.02,3.0,'salmon')
 q(porch-1.1,porch+1.1,.37,2.58,1.15,'silver')
 for u in (-.48,.48):
  q(porch+u-.44,porch+u+.44,.43,2.50,1.162,'door')
  q(porch+u-.35,porch+u+.35,1.02,2.40,1.181,'glass2')
  if near:q(porch+u+.20,porch+u+.23,1.01,1.31,1.197,'silver')
 q(porch-2.14,porch-1.54,1.23,1.70,1.169,'school_plaque')
 for u in (-1.72,1.72):
  if u>0:sash91(b,e,mid+u,.60,.91,1.79,near,1,1,1.15)
 e.box(b,mid-2.32,mid+2.32,.004,1.20,2.96,3.05,'fawn')
 # visual canopy pitched on two sides, not a generic slab.
 hw=1.86;dep=1.78;z0=2.61;high=3.12
 for side in (-1,1):
  u=mid+side*hw
  b.face([e.p(mid,1.17,high),e.p(mid,dep,high),e.p(u,dep,z0),e.p(u,1.17,z0)],'dark_red',(0,0,1))
  b.face([e.p(mid,dep,high),e.p(u,dep,z0),e.p(u,dep,z0-.085),e.p(mid,dep,high-.085)],'brown',e.out)
 b.face([e.p(mid-hw,dep-.003,z0-.075),e.p(mid+hw,dep-.003,z0-.075),e.p(mid,dep-.003,high-.08)],'school_yellow',e.out)
 for a in range(20 if near else 0):
  u=mid-hw+.14+(hw*2-.25)*a/19;zt=high-(high-z0)*abs(u-mid)/hw-.108
  if zt>z0: q(u-.011,u+.011,z0-.055,zt,dep+.001,'buff')
 e.box(b,mid-1.05,mid+1.05,0,1.14,.01,.38,'step')
 e.stairs(b,None,mid-.98,1.96,1.14,.38,[0,0,0],'',[],near)
exec(compile((wd/'source'/'banner.py').read_text(),str(wd/'source'/'banner.py'),'exec'),globals())
raw=raw.replace("   if near and ped and main:e.quad","   if ped and i==5:banner91(b,e,top,near)\n   if near and ped and main:e.quad")
exec(compile(raw,str(library),'exec'),globals())
photo_records=json.loads((base/'panos.json').read_text())
row=next(h for h in source if int(h['id'])==505042345984)
report=model(row)
assert len(bpy.context.scene.objects)==3
# Never include a navigational or service plan in the unrelated public art receipt.
report={k:report[k] for k in ('id','address','floors','height','roofHeight','model','LOD0','LOD1','collider','material','triangles')}
(wd/'qa/build.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
