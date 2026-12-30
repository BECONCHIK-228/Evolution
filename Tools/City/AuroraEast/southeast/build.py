"""Four original city assets from the Aurora / Shakhterov reference survey. Build via Blender -b -P build.py. Shared repo primitives provide mesh/UV, shells, stairs and railings only."""
from pathlib import Path
R=Path(__file__).resolve().parents[1];S=R/'sources';O=R/'models';root=Path.home()/'Evolution-Git';tmpl=(root/'Tools/City/Microdistrict1213/middle/source/build.py').read_text();exec(tmpl[tmpl.index('import bpy'):tmpl.index('R=Path')]);tiles=json.loads((S/'tiles.json').read_text());raw=json.loads((S/'footprints.json').read_text());ev=json.loads((S/'address-evidence.json').read_text());exec(tmpl[tmpl.index('FWD='):tmpl.index('def dentist')]);cfg={'107':(2,3.55,'ochreclad'),'107A':(10,2.95,'beigebrick'),'109':(15,2.92,'redbrick'),'111':(1,3.82,'stone')}

def steps(e,s,kind,near,coll):
 if kind=='res':return porch(e,s,'res',near,coll)
 w={'mall':3.7,'market':5.8,'clinic':2.7}.get(kind,2.3);h={'market':.67,'clinic':.91,'mall':.19}.get(kind,.24);n={'market':5,'clinic':6,'mall':1}.get(kind,2);depth=1.05;M=e.M;M.group='Entrance_'+kind
 for j in range(n):e.box(s-w*.5,s+w*.5,-.05,depth+.30*(n-j-1),-.045,(j+1)*h/n,'concrete')
 ra=(kind=='clinic' or kind=='market') and s+w/2+6.6<e.L
 if ra:e.ramp(s+w*.5,s+w*.5+6.5,.04,1.04,h,.015,'concrete')
 if coll:return
 e.face(s-.84,s+.84,h,2.62+h,.18,'door');e.box(s-w*.48,s+w*.48,-.01,1.02,2.75+h,2.88+h,'trim')
 if near and n>2:
  for side in (-1,1):
   x=s+side*w*.5;e.rod(x,depth,h+.85,x,depth+.30*(n-1),.85,.034);e.rod(x,depth+.30*(n-1),.02,x,depth+.30*(n-1),.85,.034)
  if ra:
   for dep in [.11,.96]:
    e.rod(s+w*.5,dep,h+.82,s+w*.5+6.5,dep,.835)
    for j in (0,1,2,3):
     t=j/3;e.rod(s+w*.5+t*6.5,dep,h*(1-t),s+w*.5+t*6.5,dep,h*(1-t)+.82)

def bow(e,s,w,z0,pitch,N,near):
 # Projected polygonal masonry spandrels and glass. Rich center relief; no extra floor geometry in distant LOD.
 if near:bay(e,s,w,z0,pitch,N,True,True);return
 for j in range(3):
  x=s-w/2+w*j/3;xx=x+w/3;d1=1.18*(.52+.48*math.sin(math.pi*j/3));d2=1.18*(.52+.48*math.sin(math.pi*(j+1)/3))
  for f in range(N):
   z=z0+f*pitch;e.qu(x,xx,d1,d2,z,z+pitch*.86,'log'+str((f+j)%4));e.qu(x,xx,d1,d2,z+pitch*.86,z+pitch,'trim')

def hall(M,pts,near,coll):
 # Satellite and street side: twin vaults along NE/SW. Distinct from flat front canopy; closed ends.
 axis=Vector((.478,-.878)).normalized();v=Vector((-.878,-.478)).normalized();q=[Vector(p) for p in pts];lo=min(p.dot(axis) for p in q);hi=max(p.dot(axis) for p in q);a=min(p.dot(v) for p in q);b=max(p.dot(v) for p in q);side=4.5
 def pt(l,w,z):p=axis*l+v*w;return (p.x,p.y,z)
 def strip(a,b,h1,h2,k,v0=0.,v1=1.):
  # Keep a continuous V coordinate inside each ORIGINAL roof panel. The narrow rib is
  # part of the panel's geometry, not an overlay with a separate full UV tile.
  M.face([pt(lo+.12,a,h1),pt(hi-.13,a,h1),pt(hi-.13,b,h2),pt(lo+.12,b,h2)],k,(0,0,1),[(1,v0),(0,v0),(0,v1),(1,v1)])
 M.group='Blue double barrel roofing';strip(a+.03,a+side,3.92,4.73,'lead');W=(b-a-side-.25)/2
 # Close the junction on the street canopy; distinct roof planes meet without overlap.
 M.face([pt(lo+.12,a+side,3.82),pt(hi-.13,a+side,3.82),pt(hi-.13,a+side,4.73),pt(lo+.12,a+side,4.73)],'lead',(*(-v),0))
 for arch in (0,1):
  w=a+side+arch*W; arcs=8 if coll else 18 if near else 8
  zs=[(w+W*i/arcs,4.+6.55*math.sin(i/arcs*math.pi)**.72)for i in range(arcs+1)]
  for n,((u,h1),(u2,h2)) in enumerate(zip(zs,zs[1:])):
   k='nightblue' if n<arcs*.8 or arch==0 else 'lead'
   # Raised standing seams follow the roof chord and share edges. The earlier fixed-
   # height ribs intersected the underlying slopes when the slope > 0.035/0.047.
   # Splitting the original panel eliminates ALL coplanar/penetrating roof overlays.
   d=u2-u;profile=[(u,h1+(.035 if near and not coll and n%2==1 else 0))]
   if near and not coll and n%2==1:profile += [(u+.047,h1+(h2-h1)*.047/d)]
   if near and not coll and (n+1)%2==1:profile += [(u2-.047,h2-(h2-h1)*.047/d)]
   profile += [(u2,h2+(.035 if near and not coll and (n+1)%2==1 else 0))]
   for (x,z),(xx,zz) in zip(profile,profile[1:]):strip(x,xx,z,zz,k,(x-u)/d,(xx-u)/d)
   # Roof end walls match the same roof profile exactly, including narrow raised rib crests.
   for end,norm in [(lo+.12,-axis),(hi-.13,axis)]:
    for (x,z),(xx,zz) in zip(profile,profile[1:]):M.face([pt(end,x,3.82),pt(end,xx,3.82),pt(end,xx,zz),pt(end,x,z)],'lead' if coll else 'log'+str(n%4) if arch==1 else 'nightblue',(*norm,0))

exec((S/'accent.py').read_text())

def mesh(key,lod):
 M=Mesh();M.house=key;r=raw[key];poly=[(x,-z)for x,z in r['rings'][0]];assert sum(x*v-u*y for (x,y),(u,v) in zip(poly,poly[1:]+poly[:1]))<0;E=[Edge(M,a,b,i)for i,(a,b) in enumerate(zip(poly,poly[1:]+poly[:1]))];N,P,base=cfg[key];H=.44+N*P if key not in ('111','107') else N*P;near=lod==0;coll=lod==2;en=[]
 for it in ev[key]['entrances'] or []:
  xy=geo(*it['coordinates'],r);_,i,s=nearest(E,xy)
  if E[i].L<8:
   alt=nearest([e for e in E if e.L>=8],xy);i,s=alt[1:]
  s=max(2.6,min(E[i].L-2.6,s));en.append((i,s,it.get('name',''), 'res' if key in ['109','107A'] else 'market' if key=='111' else 'mall'))
 if key=='109':en.append((0,E[0].L*.43,'Здоровье / INVITRO','clinic'))
 for e in E:
  i,L=e.i,e.L;doors=[(s,k)for ix,s,n,k in en if i==ix];M.group='Shell';e.face(0,L,-.055,H,0,base);end=L<20;street=(i==1 if key in ('107','107A') else i==0 if key=='109' else i==4)
  if coll:
   if street and key=='109':glassend(e,N,P,False,True)
   for s,k in doors:
    if k!='clinic':steps(e,s,k,False,True)
   continue
  M.group='Plinth';e.face(0,L,.01,.58,.012,'slate' if key=='107A' else 'base');M.group='Parapet';e.box(0,L,-.06,.08,H-.08,H+.14,'silver')
  if key=='111':
   if street:
    M.group='Street retail gallery';cells=round(L/3.15);step=L/cells
    for j in range(cells):
     e.face(j*step+.10,(j+1)*step-.10,.76,2.96,.07,'shop'+str(j%4));
     if near:e.box(j*step,j*step+.12,-.02,.16,.51,3.41,'trim')
    e.box(0,L,-.05,1.25,3.27,3.60,'stone');anchor=next((s for s,k in doors),L*.5);e.face(anchor-5.0,anchor+5,3.35,4.17,1.265,'farm');e.face(L*.65,L*.82,3.32,3.9,1.27,'magn')
   elif L>15:
    for j in range(max(1,round(L/9))):
     s=(j+.5)*L/max(1,round(L/9));e.face(s-.73,s+.73,1.45,2.61,.045,'w4')
   for s,k in doors:steps(e,s,k,near,False)
   continue
  if key=='107':
   if i!=3:
    cells=max(2,round(L/2.5));step=L/cells
    for j in range(cells):
     e.face(j*step+.05,(j+1)*step-.05,3.03,6.42,.09,'w'+str((j+2)%8))
     if street and (j>cells*.27 and j<cells*.68):e.face(j*step+.05,(j+1)*step-.05,.14,2.81,.10,'shop'+str(j%4))
     if near:e.box(j*step,j*step+.08,-.025,.16,3.01,6.49,'silver')
    e.box(0,L,-.02,.45,2.88,3.10,'base');e.box(0,L,-.04,.21,6.45,7.30,'ochreclad')
   if street:
    # Blue central emblem physically rises above roof; two separate wordmarks sized for street-level viewing.
    e.box(.451*L,.549*L,-.12,.31,6.42,8.52,'ochreclad');e.face(.456*L,.544*L,6.77,8.48,.329,'tc7');e.face(.305*L,.446*L,6.44,7.23,.226,'tcR');e.face(.554*L,.706*L,6.44,7.23,.226,'tcL');e.face(.457*L,.543*L,6.37,6.77,.33,'tcc');e.face(.516*L,.635*L,2.85,3.58,.48,'fix');e.face(.393*L,.512*L,2.85,3.58,.48,'kb')
   if i==3:
    for s in [.2*L,.72*L]:e.face(s-1.6,s+1.6,.02,2.73,.032,'gate')
   for s,k in doors:steps(e,s,k,near,False)
   continue
  high=key=='109';M.group='Apartment glazing and masonry';step=L/max(1,round(L/3.30));cells=round(L/step);fac=[]
  if not end:fac=[(L*.24,4.75),(L*.74,4.75)] if high else [(L*.17,3.65),(L*.48,4.1),(L*.84,3.65)]
  elif street and high:fac=[]
  elif high:fac=[(L*.51,6.2)]
  else:fac=[(L*.56,3.7)]
  for s,w in fac:
   M.group='Projecting winter gardens';bow(e,s,w,3.36 if street and high else 1.05,P,N-1,near)
  for j in range(cells):
   s=(j+.5)*step
   if any(abs(s-q)<w*.5+.52 for q,w in fac):continue
   M.group='Brick piers and windows'
   if street and high:continue
   if not end and (j%5 in (0,1) if high else j%4 in (0,1)):e.face(j*step+.05,(j+1)*step-.04,.57,H-.09,.02,'beigebrick' if high else 'redbrick')
   for fl in range(N):
    if fl==0 and (any(abs(s-d)<2.21 for d,k in doors) or street and high):continue
    z=.48+P*fl+.74;e.panel(s,min(2.25,step-.51),z,1.53,.087,'w'+str((fl+j*3)%8),near)
  if near:
   for j in range(1,N):e.face(0,L,.45+j*P-.045,.45+j*P+.04,.031,'pale')
   if not end:
    for s in [.47,L-.47]:e.pipe(s,.61,H-.12)
  if street and high:glassend(e,N,P,near,False)
  if not end and high:crown(e,H,near)
  for s,k in doors:
   if k!='clinic':steps(e,s,k,near,False)
  if near and not end:
   M.group='Roof plant';
   for s in [.26*L,.71*L]:e.box(s-1.1,s+1.1,-3.15,-1.34,H,H+1.16,'redbrick');e.box(s-1.2,s+1.2,-3.25,-1.24,H+1.16,H+1.29,'slate')
 M.group='Roof deck';splitroof(M,poly,H,'roof');splitroof(M,poly,-.055,'concrete')
 if key=='111':hall(M,poly,near,coll)
 return M,en,H,poly
buildmesh=mesh
part=tmpl[tmpl.index('def run(key):'):tmpl.index('for nm in (sys.argv')].replace('M12_Middle_Facades','AuroraSE_Facades');exec(part)
for key in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else raw):run(key)
