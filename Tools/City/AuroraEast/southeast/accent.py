# Detailed street-facing glazing, wraparound entrance, articulated roofline. Imported by main generator.
def glassend(e,N,P,near,coll):
 L=e.L;M=e.M;profile=[(-.47,-1.46),(-.67,-.56),(-.53,.20),(.10,.74),(1.13,1.24),(2.62,1.58),(4.77,1.76),(L*.5,1.86),(L-4.77,1.76),(L-2.62,1.58),(L-1.13,1.24),(L-.10,.74),(L+.53,.20),(L+.67,-.56),(L+.47,-1.46)];H=.44+N*P;M.group='Continuous projecting multi-facet glass street end'
 if coll:profile=[profile[j] for j in [0,2,4,7,10,12,14]]
 for j,((s,d),(t,g)) in enumerate(zip(profile,profile[1:])):
  # Outer face normals use edge tangent through the bend; unlike a frontal projection this handles side returns.
  def shell(z0,z1,k,dx=0):
   vs=[e.p(s,d+dx,z0),e.p(t,g+dx,z0),e.p(t,g+dx,z1),e.p(s,d+dx,z1)];n=(Vector(vs[1])-Vector(vs[0])).cross(Vector((0,0,-1))).normalized();M.face(vs,k,n)
  if coll:shell(-.055,H+.02,'concrete')
  else:
   for f in range(N):
    z=.44+f*P
    if f==0:shell(.01,.94,'redbrick');shell(.94,3.14,'pane'+str((j+2)%4));shell(3.14,3.36,'trim')
    else:
     shell(z,z+.12,'trim');shell(z+.12,z+P-.12,'pane'+str((j+f//3)%4));shell(z+P-.12,z+P,'silver')
     if near:shell(z+P*.59,z+P*.59+.038,'frame',.012)
   if near:
    for t0 in [0,.5] if math.hypot(s-t,d-g)>2.01 else [0]:
     ss=s+(t-s)*t0;dd=d+(g-d)*t0;e.box(ss-.019,ss+.019,dd+.006,dd+.041,.91,H+.12,'frame')
  # Cap is fan swept to core. Only exterior footprint (no self-penetration at returns) needed to close visible canopy.
  top=H+.09;mid=e.p(L*.5,-2.,top);M.face([e.p(s,d,top),e.p(t,g,top),mid],'roof',(0,0,1));M.face([e.p(s,d,-.055),e.p(t,g,-.055),e.p(L*.5,-2.,-.055)],'base',(0,0,-1))
 if not coll:
  # Sign faces street at d=1.93 (glass maximum d=1.86). No other mesh or porch overlaps signage.
  M.group='Real medcentre entrance sign';e.box(L*.12,L*.88,1.85,1.915,2.77,3.67,'trim');e.face(L*.125,L*.875,2.80,3.64,1.929,'med');e.face(L*.38,L*.49,.94,2.71,1.886,'door')
 # Elevated tile landing, side stair fan, and ramp running parallel to facade. Width+length fully within facade limits.
 M.group='Clinic landing and accessible side approach';x=L*.425;il=x-1.41;ir=x+1.41;low=1.83;hi=3.10;hh=.91;e.box(il,ir,low,hi,-.035,hh,'concrete')
 for k in range(6):
  z=hh*(6-k)/7;e.box(ir+k*.31,ir+(k+1)*.31,low,hi,-.035,z,'concrete')
 e.ramp(max(.17,il-5.8),il,low+.02,hi,.014,hh,'concrete')
 if near and not coll:
  e.rod(il,hi,hh+.78,ir,hi,hh+.78,.04);e.rod(ir,hi,hh+.78,ir+1.86,hi,.80,.04);e.rod(max(.17,il-5.8),hi,.80,il,hi,hh+.78,.04)
  for ss,z in [(il,hh),(ir,hh),(ir+1.86,.02),(max(.17,il-5.8),.02),((il+max(.17,il-5.8))*.5,hh*.5)]:e.rod(ss,hi,z,ss,hi,z+.78,.034)
  for k in range(6):e.box(ir+(k+.88)*.31,ir+(k+1)*.31,low,hi,hh*(6-k)/7,hh*(6-k)/7+.013,'silver')

def crown(e,H,near):
 # Silhouette: two brick piers step above the roof; recessed mechanical caps avoid a shoebox roof.
 M=e.M;M.group='Stepped brick crowns and returns';L=e.L
 for q in [.22,.74]:
  s=q*L;w=min(6.6,L*.12);e.box(s-w*.61,s+w*.61,-2.9,.13,H-.04,H+.57,'redbrick');e.box(s-w*.53,s+w*.53,-2.65,.14,H+.57,H+1.10,'redbrick');e.box(s-w*.43,s+w*.43,-2.48,.16,H+1.1,H+1.46,'redbrick');e.box(s-w*.44,s+w*.44,-2.49,.18,H+1.46,H+1.52,'silver')
