from pathlib import Path
R=Path(__file__).parent
p=R/'build.py';s=p.read_text();i=s.index('def hall(M,pts,near,coll):');j=s.index("\nexec((S/'accent.py')",i)
new='''def hall(M,pts,near,coll):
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
'''
s=s[:i]+new+s[j:];s=s.replace('for key in raw:run(key)','for key in (sys.argv[sys.argv.index(\'--\')+1:] if \'--\' in sys.argv else raw):run(key)');p.write_text(s)
