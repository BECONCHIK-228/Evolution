"""Blender 5 headless. Shared world coordinates; no Unity changes. All runtime geometry is authored at edit time."""
import sys,json,math,os
from pathlib import Path
srcdir=Path(__file__).parent;sys.path.insert(0,str(srcdir))
from design import *
sys.path.insert(0,str(srcdir.parent/'support'))
import bpy, facade_core as fc
from mathutils import Vector
D=json.loads((srcdir/'houses.json').read_text());dir=ROOT/'models'
materials={
 'SafetyYellow':((255,204,36),0,.21),'WindowWhite':((237,237,226),.04,.32),'Azul':((42,88,199),.06,.22),'Pink':((211,61,148),.06,.22),'Ivory':((221,213,181),.01,.22),
 'Steel':((146,152,150),.40,.41),'Cloud':((213,215,205),.12,.28),'Dark':((48,57,62),.1,.19),'Glaze':((97,126,133),.10,.53),'Grey':((143,142,133),0,.14),'Pale':((187,166,135),0,.15),'Ochre':((201,185,146),0,.13),'Brick':((156,89,72),0,.12),'Clay':((169,106,89),0,.10),'Cream':((216,202,167),0,.11),'Roof':((98,92,87),0,.09),'Base':((110,125,137),0,.19),'Red':((196,36,49),.07,.27),'Green':((0,117,75),.08,.29),'Yellow':((233,178,38),0,.22),'Fish':((235,153,95),0,.25),'Paper':((232,223,191),0,.12),'Bear':((106,77,64),0,.12),'Collision':((64,64,64),0,0)}
def setup(nm):
 fc.MATS.clear();fc.MANIFEST.clear();bpy.ops.wm.read_factory_settings(use_empty=True)
 for k,(rgb,m,s) in materials.items():fc.material(k,rgb,metal=m,smooth=s)
 for mat,rep in fc.MATS.values():mat.name='Yunost_'+mat.name[3:]
 # Match manifest keys to the actual imported native material names.
 fc.MANIFEST={k.replace('QE_','Yunost_',1):v for k,v in fc.MANIFEST.items()}
 key=NAMES[nm]+'_Facade';mat=fc.material(key,(255,255,255),smooth=.22);old=mat.name;mat.name='Yunost_'+key;fc.MANIFEST[mat.name]=fc.MANIFEST.pop(old)
 im=bpy.data.images.load(str(dir/'textures'/(key+'.png')));node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=im;node.extension='EXTEND';mat.node_tree.links.new(node.outputs['Color'],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
 fc.MANIFEST[mat.name]['albedoPath']='Textures/Quarter7684East/'+key+'.png'
 glass=fc.material('Reflect',(255,255,255),metal=.04,smooth=.52);old=glass.name;glass.name='Yunost_Glass';fc.MANIFEST[glass.name]=fc.MANIFEST.pop(old);fc.MANIFEST[glass.name]['albedoPath']='Textures/Quarter7684East/Yunost_Glass.png'
 tex=glass.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(dir/'textures/Yunost_Glass.png'));tex.extension='EXTEND';glass.node_tree.links.new(tex.outputs['Color'],glass.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
 return key
def fact(e,s,h):return e.atlasUV(s,h)
def pquad(e,a,b,c,d,dep,group):
 if b-a>.00001 and d-c>.00001:e.quad(a,b,c,d,dep,e.mat,group,[fact(e,a,c),fact(e,b,c),fact(e,b,d),fact(e,a,d)])
def atlaswall(e,rects,group):
 levels=sorted({0,H,*[x for a,b,c,d in rects for x in (c,d)]})
 for c,d in zip(levels,levels[1:]):
  cuts=sorted((a,b) for a,b,x,y in rects if x<=c and y>=d);last=0
  for a,b in cuts:pquad(e,last,max(last,a),c,d,0,group);last=max(last,b)
  pquad(e,last,e.L,c,d,0,group)
def side(e,s,a,b,c,d,key,group,sgn):
 e.model.batch(group).add([e.p(s,a,c),e.p(s,b,c),e.p(s,b,d),e.p(s,a,d)],key,normal=(e.t.x*sgn,e.t.y*sgn,0))
def horizontal(e,a,b,d0,d1,h,key,group,up=True):
 e.model.batch(group).add([e.p(a,d0,h),e.p(b,d0,h),e.p(b,d1,h),e.p(a,d1,h)],key,normal=(0,0,1 if up else -1))
def pane(e,a,b,c,d,dep,idx,group):
 j=idx%16;u0=(j%4)/4+.005;u1=(j%4+1)/4-.005;v0=1-(j//4+1)/4+.005;v1=1-(j//4)/4-.005
 e.quad(a,b,c,d,dep,'Reflect',group,[(u0,v0),(u1,v0),(u1,v1),(u0,v1)])
def frames(e,a,b,c,d,depth,panes,group,verticals=True):
 # Planar frame lips, GPU batch shared; atlas inside gives different curtains/panes, not rows of uniform black holes.
 for lo,hi,z0,z1 in ((a,a+.05,c,d),(b-.05,b,c,d),(a+.05,b-.05,d-.048,d),(a+.05,b-.05,c,c+.047)):
  e.quad(lo,hi,z0,z1,depth,'Cloud',group)
 if verticals:
  for k in range(1,panes):
   s=a+(b-a)*k/panes;e.quad(s-.022,s+.022,c+.04,d-.04,depth,'Cloud',group)
def glyphs(e,s,h,d,group,words=None,width=3.63,ys=.78):
 # True raised vector uppercase glyphs in the two observed colours. Build left->right in project coordinates.
 fontpath=os.environ.get('CITY_FONT','/System/Library/Fonts/Supplemental/Arial Black.ttf');font=bpy.data.fonts.load(fontpath,check_existing=True) if os.path.isfile(fontpath) else bpy.data.fonts.get('Bfont');
 if not font: raise ValueError('Set CITY_FONT to an installed bold TTF with Cyrillic glyphs')
 glyphdata=[]
 for word,mat in (words if words is not None else [('СУШИ','Red'),('СЕЛЛ','Green')]):
  curve=bpy.data.curves.new('source letters',type='FONT');curve.body=word;curve.font=font;curve.size=1;curve.extrude=.035;curve.resolution_u=4
  o=bpy.data.objects.new('letters intermediate',curve);bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.update()
  deps=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(deps);me=ev.to_mesh();me.calc_loop_triangles();V=[tuple(v.co) for v in me.vertices];T=[tuple(t.vertices) for t in me.loop_triangles];ev.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True);bpy.data.curves.remove(curve)
  glyphdata.append((V,T,mat,min(v[0] for v in V),max(v[0] for v in V)))
 total=sum(r-l for vs,ts,m,l,r in glyphdata)+.025;scale=width/total;off=s-width/2
 for V,T,mat,lo,hi in glyphdata:
  for tri in T:
   vv=[V[i] for i in tri];n=(Vector(vv[1])-Vector(vv[0])).cross(Vector(vv[2])-Vector(vv[0]));normal=(e.t.x*n.x+e.n.x*n.z,e.t.y*n.x+e.n.y*n.z,n.y)
   e.model.batch(group).add([e.p(off+(x-lo)*scale,d+(z+.037)*.84,h+y*ys) for x,y,z in vv],mat,normal=normal)
  off+=(hi-lo+.025)*scale
def decal(e,s,h,z,kind,g):
 # Abstract original pictograms (observed roll clusters and dark bear silhouette, not fabricated text).
 def disc(x,y,rx,ry,dep,material,sides=12):
  e.model.batch(g).add([e.p(x+rx*math.cos(2*math.pi*j/sides),dep,y+ry*math.sin(2*math.pi*j/sides)) for j in range(sides)],material,normal=e.out)
 if kind=='roll':
  for j,(dx,dh) in enumerate([(-.085,0),(0,.045),(.085,-.005)]):
   disc(s+dx*2.35,h+dh*2.35,.134,.103,z,'Dark');disc(s+dx*2.35,h+dh*2.35,.110,.082,z+.0015,'Paper');disc(s+dx*2.35,h+dh*2.35,.052,.045,z+.0032,'Fish')
 else:
  disc(s,h,.208,.218,z,'Bear');disc(s,h+.251,.144,.139,z,'Bear');disc(s-.117,h+.339,.055,.054,z,'Bear');disc(s+.12,h+.336,.057,.054,z,'Bear');disc(s,h-.027,.116,.122,z+.002,'Paper');disc(s+.035,h+.227,.071,.050,z+.002,'Paper')
def sushi(e,en):
 g='Shop_LOD0';s=en['s'];half=1.575;a=s-half;b=s+half;h=en['height'];dep=-.66;front=.46;dh=3.59
 # A recessed salmon-coloured foyer, no fictitious white lightbox or hanging mall sign.
 side(e,a,dep,front,h,dh,'Clay',g,1);side(e,b,dep,front,h,dh,'Clay',g,-1);horizontal(e,a,b,dep,front,dh,'Clay',g,False);e.quad(a,b,h,dh,dep,'Clay',g)
 door=s+.70;w=.88;e.quad(door-w*.5-.055,door+w*.5+.055,h,dh-.09,dep+.025,'Cloud',g);e.quad(door-w*.5,door+w*.5,h+.075,dh-.15,dep+.04,'Glaze',g)
 pane(e,door-w*.5+.021,door+w*.5-.018,h+.079,dh-.154,dep+.044,11,g)
 for z in [h+.33,dh-.45]:e.quad(door-w*.5,door+w*.5,z,z+.034,dep+.06,'Steel',g)
 # A white ~58 mm visible frame, independent of atlas/glass; the top transom and the door bar stay visible in shade.
 for aa,bb,cc,dd in [(door-w*.5-.060,door-w*.5+.025,h+.025,dh-.045),(door+w*.5-.025,door+w*.5+.060,h+.025,dh-.045),(door-w*.5+.024,door+w*.5-.024,dh-.135,dh-.045),(door-w*.5+.024,door+w*.5-.024,h+.026,h+.088),(door-w*.5+.024,door+w*.5-.024,dh-.405,dh-.365),(door-w*.5+.024,door+w*.5-.024,h+.28,h+.315)]:
  e.box(aa,bb,dep+.07,dep+.103,cc,dd,'WindowWhite',g)
 e.quad(door-.16,door+.07,dh-.65,dh-.54,dep+.055,'Cloud',g)
 e.rod(door+.29,dep+.14,h+.82,door+.29,dep+.14,h+1.16,.018,'Steel',g,6)
 # Threshold remains at front plane for yard QA, camera sees the recessed real door beyond it.
 e.box(a-.02,b+.02,-.67,1.08,h-.15,h,'Grey',g);e.box(a,b,1.07,1.115,h-.09,h+.01,'SafetyYellow',g)
 total=en['depth'];tread=(total-1.08)/10
 for i in range(10):
  x=1.08+i*tread;yy=h*(10-i)/11
  e.box(a,b,x,x+tread,yy-.105,yy,'Pale',g);e.box(a,b,x+tread-.031,x+tread+.004,yy-.11,yy-.024,'Clay',g) if i!=9 else None
  if i==9:
   # The yellow lower riser faces the approach; +20 mm avoids fighting with tread fascia. Both ends are marked, never the full flight.
   e.box(a,b,x+tread-.053,x+tread+.020,.022,yy+.006,'SafetyYellow',g)
 for ss in (a+.055,b-.055):
  e.rod(ss,.56,h+.85,ss,1.06,h+.85,.028,'Steel',g);e.rod(ss,1.06,h+.85,ss,total+.06,.84,.026,'Steel',g);e.rod(ss,.58,h+.03,ss,.58,h+.84,.024,'Steel',g)
  for j in range(11):
   ds=1.09+j*(total-1.13)/10; yy=h*(total-ds)/(total-1.08);e.rod(ss,ds,yy+.045,ss,ds,yy+.835,.014,'Steel',g,6)
  e.rod(ss,1.05,h-.13,ss,total,.05,.058,'Steel',g,6)
 # Player walks on a single inclined collision surface, independent of fine steel edges.
 e.prism(a,b,[(-.66,-.025),(total,-.025),(total,.045),(1.04,h),(-.66,h)],'Collision','Collision')
 glyphs(e,s,dh-.017,front+.015,g)
 # Printed icons on window glass flank the recess; painted sills/grey posts are architectural, not POI labels.
 for sign in (-1,1):
  a0=max(.13,s+sign*3.1-1.03);b0=min(e.L-.15,s+sign*3.1+1.03)
  if b0-a0<.8:continue
  if b0-a0<1.3:continue
  # underlying storefront bank already provides the SINGLE set of physical mullions
  for j in range(3):decal(e,a0+(j+.53)*(b0-a0)/3,h+.46+.03*j,front+.035,'bear' if j==0 and sign>0 else 'roll',g)
 # Freestanding small green bin on a narrow stand, close to the left of the first tread.
 e.box(a-.42,a-.18,total-.64,total-.40,.29,.69,'Green',g)
 horizontal(e,a-.405,a-.195,total-.625,total-.415,.691,'Dark',g);e.rod(a-.42,total-.51,.035,a-.18,total-.51,.035,.017,'Dark',g,6)
 for ss in (a-.42,a-.18):e.rod(ss,total-.51,.035,ss,total-.51,.58,.016,'Dark',g,6)
def local_prism(e,a,b,pts,mat,g):
 e.prism(a,b,pts,mat,g)
def commercial(e,en):
 g='Shop_LOD0';s=en['s'];oz=en['kind']=='ozon_avito';h=en['height'];D=en['depth'];W=en['width'];a=s-W/2;b=s+W/2
 left=s-(3.02 if oz else 1.65);right=s+(1.40 if oz else 1.65);fr=.51;back=.016;top=3.98
 e.quad(left,right,max(P,h-.10),top,back,'Clay',g)
 side(e,left,back,fr,max(P,h-.10),top,'Brick',g,1);side(e,right,back,fr,max(P,h-.10),top,'Brick',g,-1);horizontal(e,left,right,back,fr,top,'Brick',g,False)
 door=s+.28 if oz else s;ww=1.23 if oz else 1.13
 e.quad(door-ww/2-.06,door+ww/2+.06,h+.012,h+2.17,.029,'Grey',g);e.quad(door-ww/2,door+ww/2,h+.037,h+2.10,.041,'Dark' if not oz else 'Bear',g)
 e.quad(door-.16,door-.145,h+.04,h+1.98,.051,'Dark',g);e.rod(door+.25,.091,h+.86,door+.25,.091,h+1.03,.016,'Dark',g,6)
 e.quad(door-.16,door+.13,h+1.21,h+1.40,.062,'Cloud',g)
 e.box((left if oz else a)-.03,b+.03,.02,.91,h-.16,h,'Grey',g)
 n=9 if oz else 8;td=(D-.91)/n
 for i in range(n):
  d=.91+i*td;yy=h*(n-i)/n;e.box(a,b,d,d+td,-.025,yy,'Grey',g);e.quad(a+.007,b-.007,max(.01,yy-h/n+.004),yy-.025,d+td+.002,'Ivory',g)
  for q in (-.43,.30):e.quad(s+q-.008,s+q+.008,max(.01,yy-h/n+.005),yy-.027,d+td+.005,'Pale',g)
  if not oz:
   for ss in (a-.15,b):e.box(ss,ss+.15,d,d+td,.0,yy+.023,'Clay',g)
 for u,sg in ((a,-1),(b,1)):
  if oz:
   j,k=sorted([u,u+sg*.21]);local_prism(e,j,k,[(.06,.015),(D,.015),(D,.33),(.92,h+.27),(.06,h+.27)],'Ivory',g)
  e.rod(u,.35,h+.93,u,.91,h+.93,.022,'Dark',g);e.rod(u,.91,h+.93,u,D,.91,.022,'Dark',g)
  for f in (0,.5,1.0):ds=.91+f*(D-.91);yy=h*(1-f);e.rod(u,ds,yy+.019,u,ds,yy+.92,.017,'Dark',g,6)
  for dh in (.38,.68):e.rod(u,.91,h+dh,u,D,dh,.013,'Dark',g,6)
 e.prism(a,b,[(0,-.025),(D,-.025),(D,.04),(.91,h),(0,h)],'Collision','Collision')
 if oz:
  # Raised individual white lettering with a blue/pink offset, no generic blue box.
  for dd,x,y,mat in ((.05,-.015,-.017,'Azul'),(.075,.012,-.011,'Pink'),(.106,0,0,'Cloud')):glyphs(e,s-.83+x,h+1.79+y,dd,g,[('OZON',mat)],1.42,.45)
  e.quad(left+.24,left+1.27,h+.36,h+1.67,.033,'Cloud',g);pane(e,left+.29,left+1.22,h+.41,h+1.62,.038,9,g)
  for ss in (left+.18,right-.35):e.quad(ss,ss+.21,h+1.73,h+1.95,.524,'Pink',g);e.quad(ss+.019,ss+.20,h+1.75,h+1.92,.526,'Azul',g)
  # Wall AC at the corner and little square hanging Ozon blade beside the door.
  for zz in (2.76,3.48):
   e.box(right+.18,right+.83,.026,.29,zz,zz+.40,'Cloud',g)
   for j in range(5):e.quad(right+.23,right+.57,zz+.07+j*.051,zz+.089+j*.051,.294,'Grey',g)
  e.box(right-.10,right-.045,.32,.88,3.37,3.91,'Azul',g);e.box(right-.109,right-.034,.68,.86,3.47,3.79,'Pink',g)
 else:
  e.quad(door+.7,door+.93,h+1.69,h+1.83,.04,'Pale',g);e.box(s-.13,s+.13,.34,.50,3.87,3.95,'Dark',g)
def waterunit(e,s):
 g='Shop_LOD0';a=s-.38;b=s+.38;f=.31
 e.box(a,b,.012,f,.55,1.85,'Cloud',g);e.quad(a+.046,b-.046,1.41,1.77,f+.004,'Cream',g)
 glyphs(e,s,1.48,f+.012,g,[('ЖИВАЯ ВОДА','Azul')],.59,.100)
 e.quad(a+.13,b-.17,.76,1.35,f+.005,'Grey',g); e.quad(a+.20,b-.21,.79,1.27,f+.009,'Pale',g)
 e.box(s-.13,s+.12,.30,.34,.73,.77,'Steel',g);e.rod(s,.343,1.22,s,.343,1.13,.027,'Dark',g,6)
 e.quad(b-.175,b-.047,.84,1.32,f+.007,'Yellow',g);e.quad(b-.168,b-.058,1.16,1.30,f+.012,'Dark',g);e.quad(a+.02,a+.113,.84,1.22,f+.007,'Azul',g)
def homeentry(e,en):
 g='Entrances_LOD0';s=en['s'];wide=en['width'];base=en['height'];D=en['depth']
 # Attached rectangular porch, ochre corrugated cap, dark service leaf and lightly-glazed paired entry.
 a=s-1.88;b=s+1.88;side(e,a,-.02,.65,.16,2.77,'Brick',g,-1);side(e,b,-.02,.65,.16,2.77,'Brick',g,1);e.quad(a,b,.16,2.77,.65,'Brick',g)
 e.quad(s-1.38,s-.49,.21,2.30,.663,'Base',g);e.quad(s-.29,s+1.52,.21,2.46,.666,'Cloud',g);e.quad(s-.22,s+1.44,.32,2.39,.676,'Glaze',g)
 for u in [-.20,.61,1.40]:e.quad(s+u,s+u+.047,.31,2.4,.69,'Cloud',g)
 e.quad(s-.20,s+1.42,.32,.78,.681,'Cloud',g)
 for k in range(2):
  p=s-.175+.815*k;pane(e,p,p+.748,.85,1.95,.681,6+k*2,g);pane(e,p,p+.748,2.025,2.375,.681,5+k,g)
 for u in (s+.51,s+.73):
  e.rod(u,.714,1.1,u,.714,1.33,.012,'Dark',g,6)
 e.rod(s-1.11,.689,.98,s-.99,.689,.98,.014,'Dark',g,6)
 e.quad(s-.21,s+1.42,.84,.89,.69,'Cloud',g);e.quad(s-.21,s+1.42,1.96,2.01,.69,'Cloud',g)
 e.box(a-.18,b+.18,-.035,1.05,2.66,3.10,'Ochre',g)
 for j in range(4):e.quad(a-.18,b+.18,2.70+.095*j,2.714+.095*j,1.053,'Pale',g)
 e.box(s-1.28,s+1.62,-.04,1.17,.01,base,'Grey',g);e.box(s-1.28,s+1.62,1.17,D,.008,base*.49,'Grey',g)
 e.prism(s-1.28,s+1.62,[(.0,-.04),(D,-.04),(D,.035),(1.13,base),(0,base)],'Collision','Collision')
 e.quad(s-1.65,s-1.39,1.41,1.6,.658,'Cloud',g);e.quad(s-.42,s-.36,1.34,1.52,.665,'Dark',g)
 # Verified low brick-walled ventilation light wells on same entrance side only, not obstacles elsewhere.
 for ss in (s-3.75,):
  if ss<1.6 or ss>e.L-1.65:continue
  for dk in (-.68,.68):e.box(ss+dk-.09,ss+dk+.09,.02,1.16,.017,.32,'Brick',g)
  e.box(ss-.77,ss+.77,1.03,1.17,.017,.22,'Brick',g);e.quad(ss-.39,ss+.39,.34,.65,.007,'Dark',g)
 # Small inclined wall light arm as visible over canopy.
 if e.model.name=='Shakhterov84A':
  e.rod(s+.92,.017,3.39,s+.92,.33,3.57,.018,'Dark',g,6);e.box(s+.86,s+1,.27,.39,3.52,3.58,'Grey',g)
def roof(m,nm,pg):
 # Flat roofing and rectangular raised access heads, one centred on each landing; positions approximate from satellite.
 for i in range(0,len(m.source['roof']),3):
  vs=[(p['x'],-p['y'],H) for p in m.source['roof'][i:i+3]];m.batch('Roof_LOD0').add(vs,'Roof',normal=(0,0,1));m.batch('Far_LOD1').add(vs,'Roof',normal=(0,0,1))
 for e in m.edges:
  e.box(0,e.L,-.15,.049,H-.08,H+.185,'Cream','Roof_LOD0')
  e.box(0,e.L,-.18,.08,H+.185,H+.225,'Grey','Roof_LOD0')
 prefer={'84':[1],'84a':[3],'82b':[3,4]}[nm]
 for i in prefer:
  e=m.edges[i]
  for en in pg[i]['doors']:
   if en['kind']!='residential':continue
   s=en['s'];w=2.2
   e.box(s-w,s+w,-9.6,-6.5,H,H+1.18,'Cream','Roof_LOD0');e.box(s-w-.11,s+w+.11,-9.70,-6.40,H+1.18,H+1.27,'Roof','Roof_LOD0')
   e.box(s-w-.05,s+w+.05,-5.7,-4.95,H,H+.57,'Grey','Roof_LOD0')
def part(nm,src):
 key=setup(nm);name=NAMES[nm];m=fc.Model(src,name,H);plans=plan(nm,src);uvs=json.loads((srcdir/(nm+'_uv.json')).read_text());ents=[]
 for e,pl,slot in zip(m.edges,plans,uvs):
  X,Y,W,V=slot;L=e.L;e.mat=key
  e.atlasUV=lambda s,h,X=X,Y=Y,W=W,V=V,L=L: ((X+.5+s/L*(W-1))/2048,1-(Y+.5+(1-h/H)*(V-1))/2048)
  openings=[];shop=next((en for en in pl['doors'] if en['kind']=='sushisell'),None)
  if shop:openings=[(shop['s']-1.575,shop['s']+1.575,shop['height'],3.59)]
  extra=next((en for en in pl['doors'] if en['kind'] in ('lash_studio_shared_address','ozon_avito')),None)
  # Commercial niches on 84A are recessed to main wall plane; the exact opening is removed from the projecting balcony skin only.
  if nm=='84a' and e is m.edges[0]:waterunit(e,13.21)
  atlaswall(e,openings,'Skin_LOD0');pquad(e,0,L,0,H,0,'Far_LOD1')
  # Tall glazed stacks, paired narrow independent horizontal panes over the stairs; all returns are shallow and tied to footprint.
  for a,b in pl['bays']:
   dep=.46;aa=a+.018;bb=b-.018
   cuts=[];sg=shop['s'] if shop else -99
   if shop and a<sg+1.59 and b>sg-1.59:
    cuts=[(max(a,sg-1.59),min(b,sg+1.59),P,3.60)]
   if extra:
    x=extra['s']-(3.02 if extra['kind']=='ozon_avito' else 1.65); y=extra['s']+(1.40 if extra['kind']=='ozon_avito' else 1.65)
    if a<y and b>x:cuts=[(max(a,x),min(b,y),P,3.98)]
   # Actual glass bank overhangs its grey steel base; measured depth estimated conservatively.
   pquad(e,aa,bb,P,H-.18,dep,'Skin_LOD0') if not cuts else None
   if cuts:
    x,y,c,d=cuts[0];pquad(e,aa,x,c,d,dep,'Skin_LOD0');pquad(e,y,bb,c,d,dep,'Skin_LOD0');pquad(e,aa,bb,d,H-.18,dep,'Skin_LOD0')
   side(e,aa,0,dep,P,H-.18,'Cream','Skin_LOD0',-1);side(e,bb,0,dep,P,H-.18,'Cream','Skin_LOD0',1)
   horizontal(e,aa,bb,.018,dep,P,'Base','Skin_LOD0',False);horizontal(e,aa,bb,0,dep,H-.18,'Grey','Skin_LOD0')
  for a,b,c,d,typ,f,j in pl['windows']:
   if b<=a:continue
   dep=.467 if typ=='ribbon' else .011
   panes=max(2,round((b-a)/(.9 if typ=='ribbon' else .71)))
   for k in range(panes):
    lo=a+k*(b-a)/panes+.033;hi=a+(k+1)*(b-a)/panes-.033
    if hi>lo+.03:pane(e,lo,hi,c+.038,d-.038,dep-.0034,(round(a*11)+f*23+k*7+j)%16,'Frames_LOD0')
   frames(e,a,b,c,d,dep,panes,'Frames_LOD0');e.box(a-.027,b+.027,dep-.003,dep+.075,c-.055,c-.002,'Grey','Frames_LOD0')
  for en in pl['doors']:
   if en['kind'] in ('lash_studio_shared_address','ozon_avito'):commercial(e,en)
   elif en['kind']=='sushisell':sushi(e,en)
   else:homeentry(e,en)
   s=en['s'];toe=e.p(s,en['depth'],0);threshold=e.p(s,0,en['height'])
   ents.append({**en,'toeWorld':[m.pivot[0]+toe[0],.075,m.pivot[1]-toe[1]],'thresholdWorld':[m.pivot[0]+threshold[0],threshold[2],m.pivot[1]-threshold[1]]})
 roof(m,nm,plans)
 # Opaque unenterable house envelope. Cut back the shell at the actual public shop niche so the landing remains accessible.
 m.solid_collision()
 if nm=='82b':
  e=m.edges[0];C=m.batch('Collision');a=e.a;b=e.b
  def existingWall(vs):
   return len(vs)==4 and all(abs((Vector(v[:2])-a).dot(e.n))<1e-4 for v in vs) and min(v[2] for v in vs)<0 and max(v[2] for v in vs)>H-.01
  for i in reversed(range(len(C.fac))):
   if existingWall([C.verts[j] for j in C.fac[i]]):
    for arr in (C.fac,C.keys,C.uvs):arr.pop(i)
  s=next(en['s'] for en in plans[0]['doors'] if en['kind']=='sushisell')
  for p,q,c,d in [(0,s-1.575,-.08,H),(s+1.575,e.L,-.08,H),(s-1.575,s+1.575,-.08,1.56),(s-1.575,s+1.575,3.59,H)]:e.quad(p,q,c,d,0,'Collision','Collision')
  e.quad(s-1.575,s+1.575,1.55,3.60,-.66,'Collision','Collision')
  for loc,sgn in ((s-1.575,1),(s+1.575,-1)):side(e,loc,-.66,0,1.56,3.59,'Collision','Collision',sgn)
 objs=m.finish();stats={};used=set()
 for o in objs:
  o.select_set(True);o.data.calc_loop_triangles();stats[o.name]={'triangles':len(o.data.loop_triangles),'vertices':len(o.data.vertices)};used.update(mat.name for mat in o.data.materials)
 bpy.context.view_layer.objects.active=objs[0]
 f=dir/(name+'.fbx');bpy.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,embed_textures=False,path_mode='STRIP')
 roofSamples=[];r=src['roof']
 for i in range(0,len(r),3):roofSamples.append({'world':[m.pivot[0]+sum(p['x'] for p in r[i:i+3])/3,H,m.pivot[1]+sum(p['y'] for p in r[i:i+3])/3],'sourceTriangle':i//3})
 mat={k:v for k,v in fc.MANIFEST.items() if k in used};qa={'address':src['address'],'id':src['id'],'osmId':src['way'],'name':name,'pivot':src['pivot'],'height':H,'heightOriginal':src['heightKMC'],'footprint':src['rings'][0]['vertices'],'footprintWorld':src['footprintWorld'],'entrances':ents,'roofSamples':roofSamples,'meshStats':stats,'materials':mat,'materialSpecs':[dict(name=k,**v) for k,v in mat.items()],'textureSource':'models/textures/'+key+'.png','textureFiles':{Path(v['albedoPath']).name:'models/textures/'+Path(v['albedoPath']).name for v in mat.values() if v['albedoPath']},'fbx':'models/'+f.name,'lod0':[k for k in stats if k.endswith('_LOD0')],'lod1':[k for k in stats if k.endswith('_LOD1')],'collisions':[k for k in stats if k.endswith('_Collision')]}
 (dir/(name+'.json')).write_text(json.dumps(qa,ensure_ascii=False,indent=2));print('BUILT',name,stats,flush=True)
 return qa
target=os.environ.get('EAST_ONLY');models=[part(k,D[k]) if not target or target==k else json.loads((dir/(NAMES[k]+'.json')).read_text()) for k in D];mt={k:v for m in models for k,v in m['materials'].items()}
(ROOT/'integration_manifest.json').write_text(json.dumps({'schema':1,'placementConvention':{'blenderModel':True,'yaw':0.,'offset':[0,0,0],'scale':[1,1,1],'collisionSuffix':'_Collision','collisionType':'MeshCollider','collisionRendererEnabled':False,'fbxAxisForward':'-Z','fbxAxisUp':'Y','useFileScale':True,'addColliders':False},'models':models,'materials':mt},ensure_ascii=False,indent=2))
