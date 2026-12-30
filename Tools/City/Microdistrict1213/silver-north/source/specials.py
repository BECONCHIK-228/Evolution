"""Specific verified storefront / blue school entrance. No third-party frame or photo is used as an asset."""
def beam(B,a,b,r,key,segments=5):
 from mathutils import Vector
 a,b=Vector(a),Vector(b);t=(b-a).normalized();v=t.cross(Vector((0,0,1)))
 if v.length<.05:v=t.cross(Vector((0,1,0)))
 v.normalize();w=t.cross(v).normalized();p=[];q=[]
 for i in range(segments):
  th=i*2*math.pi/segments;d=r*(v*math.cos(th)+w*math.sin(th));p.append(tuple(a+d));q.append(tuple(b+d))
 for i in range(segments):j=(i+1)%segments;B.face([p[i],p[j],q[j],q[i]],key)
 B.face(p[::-1],key);B.face(q,key)
def alisa(e,u,near,far,porch):
 w=1.72;z=1.58;run=2.77;landing=1.2;steps=10;rampend=landing+run
 # The entrance has its own shopfront riser, slightly proud of the residential loggias. Do not bury the door behind a balcony.
 for q in (near,far):e.box(q,u-1.42,u+1.42,.02,4.24,-.02,.52,'clay','brown')
 e=Edge(e.p(0,.40,0)[:2],e.p(e.L,.40,0)[:2])

 for q in (near,far):
  e.face(q,u-1.42,u+1.42,.02,4.24,.15,'clay')
  e.face(q,u-.79,u+.74,z+.03,z+2.10,.195,'double')
  e.box(q,u-1.45,u+1.45,z+2.12,z+2.61,.12,.43,'alisasign','steel')
  e.box(q,u-w/2,u+w/2,z-.14,z,.00,landing,'concrete','steel')
 e.box(porch,u-w/2,u+w/2,-.12,z,-.04,landing,'concrete')
 for i in range(steps):
  top=z*(steps-i)/steps;back=landing+run*i/steps;front=landing+run*(i+1)/steps
  e.box(near,u-w/2,u+w/2,max(0,top-.125),top,back,front,'concrete','steel')
 # Far and collider use ramp shape, preserving an obstruction below stairs and walkability at both ends.
 for q in (far,porch):
  a,b=u-w/2,u+w/2;P=[e.p(a,landing,z),e.p(a,rampend,.12),e.p(b,rampend,.12),e.p(b,landing,z)];G=[(p[0],p[1],-.14)for p in P]
  q.face(P if area([p[:2]for p in P])>0 else P[::-1],'concrete');q.face(G if area([p[:2]for p in G])<0 else G[::-1],'base')
  for i in range(4):j=(i+1)%4;q.face([P[i],P[j],G[j],G[i]],'steel')
 for side in (-1,1):
  p=u+side*w*.5
  for height in (.91,.48):
   beam(near,e.p(p,.04,z+height),e.p(p,landing,z+height),.028,'zinc');beam(near,e.p(p,landing,z+height),e.p(p,rampend,.12+height),.029,'zinc')
  beam(far,e.p(p,landing,z+.92),e.p(p,rampend,.12+.92),.04,'zinc',4)
  for s in (0,.5,1.0):
   o=landing+run*s;h=z*(1-s)+.12*s;beam(near,e.p(p,o,h),e.p(p,o,h+.92),.031,'zinc')
def schoolportal(e,u,near,far,porch):
 wide=min(25.3,e.L*.61);u=min(e.L-wide/2,max(wide/2,u));l=u-wide/2;r=u+wide/2;h=levels('11B',e.a[0]+u*e.dx)
 for q in (near,far):
  e.face(q,l,r,.38,h-.11,.155,'poolblue');e.face(q,l,r,0,.62,.18,'base')
  for s in range(3):
   for j in range(6):
    x=l+(.54+j)*wide/8.2;w=wide/8.2*.94;lo=.68+s*3.65;hi=lo+1.65
    e.face(q,x-w*.5,x+w*.5,lo,hi,.18,'ribbon')
   for j in (6,7):
    x=l+(j+.70)*wide/8.2;lo=.81+s*3.65;e.face(q,x-.46,x+.46,lo,lo+1.51,.18,'window2')
  e.face(q,u-4.45,u+3.45,.56,3.55,.22,'shop')
  e.box(q,u-6.15,u+4.0,3.64,4.54,.18,2.52,'schoolname','enamel')
  e.box(q,u-6.25,u+4.1,.01,.51,-.015,2.68,'concrete','base')
  for p in (u-5.73,u+3.58):e.box(q,p-.09,p+.09,.5,3.65,2.08,2.31,'enamel')
 e.box(porch,u-6.25,u+4.1,-.12,.51,-.02,2.68,'concrete')
 for i in range(3):
  b=2.68+.26*i;e.box(near,u-5.68,u+3.52,.0,.51-(i+1)*.12,b,b+.26,'concrete')
 # Slope and rail run parallel to the façade toward the right as on the official entrance photo.
 a=u+4.1;b=min(e.L-.22,u+10.55);po=1.93;pi=.61
 for q in (near,far,porch):
  P=[e.p(a,pi,.48),e.p(b,pi,.065),e.p(b,po,.065),e.p(a,po,.48)];G=[(p[0],p[1],-.1)for p in P];q.face(P if area([p[:2]for p in P])>0 else P[::-1],'concrete');q.face(G if area([p[:2]for p in G])<0 else G[::-1],'base')
  for i in range(4):j=(i+1)%4;q.face([P[i],P[j],G[j],G[i]],'base')
 for o in (pi,po):
  beam(near,e.p(a,o,1.39),e.p(b,o,.98),.035,'zinc')
  for j in (0,.5,1):v=a+(b-a)*j;z=.48-.415*j;beam(near,e.p(v,o,z),e.p(v,o,z+.92),.03,'zinc')
