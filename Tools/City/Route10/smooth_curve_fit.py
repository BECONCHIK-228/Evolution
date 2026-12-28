"""Reproducible common-centre paired railway bend; both directions share an offset.
Endpoint position and tangent are preserved with compact quintic correction functions.
"""
import math
add=lambda a,b:tuple(x+y for x,y in zip(a,b))
sub=lambda a,b:tuple(x-y for x,y in zip(a,b))
mul=lambda a,t:tuple(x*t for x in a)
dot=lambda a,b:sum(x*y for x,y in zip(a,b))
norm=lambda a:mul(a,1/max(1e-8,math.hypot(*a)))
normlen=lambda a:math.hypot(*a)
cross=lambda a,b:a[0]*b[1]-a[1]*b[0]
def bezier(C,t):
 u=1-t;n=len(C)-1;weights=[math.comb(n,i)*u**(n-i)*t**i for i in range(n+1)]
 return tuple(sum(w*p[k] for w,p in zip(weights,C)) for k in (0,1))
def derivative(C,t):
 n=len(C)-1;return bezier([mul(sub(b,a),n) for a,b in zip(C,C[1:])],t)
def right(v):
 d=norm(v);return d[1],-d[0]
def control(F,ps):
 ca,cb=F['center'];ta,tb=F['ct'];a,b,c,d=ps
 return [ca,add(ca,mul(ta,a)),add(ca,mul(ta,b)),sub(cb,mul(tb,d)),sub(cb,mul(tb,c)),cb]
def fit_func(F,C):
 h0,h1=F['half'];AA,AB,DA,DB=F['ends'];tA,tB,tDA,tDB=F['tangs'];signA=F['sign']
 def raw(t,sign):
  h=h0+(h1-h0)*(t*t*(3-2*t))
  return add(bezier(C,t),mul(right(derivative(C,t)),sign*signA*h))
 T=.22;correction={}
 for sign,a,b,start,end in ((1,AA,AB,tA,tB),(-1,DA,DB,tDA,tDB)):
  p0=raw(0,sign);p1=raw(1,sign);der0=mul(sub(raw(.00001,sign),p0),100000);der1=mul(sub(p1,raw(.99999,sign)),100000)
  correction[sign]=(sub(a,p0),sub(b,p1),sub(mul(start,normlen(der0)),der0),sub(mul(end,normlen(der1)),der1))
 def evaluate(t,sign):
  p=raw(t,sign);p0,p1,d0,d1=correction[sign]
  if t<T:
   u=t/T;w=1-10*u**3+15*u**4-6*u**5;v=u-6*u**3+8*u**4-3*u**5;p=add(p,add(mul(p0,w),mul(d0,T*v)))
  elif t>1-T:
   u=(1-t)/T;w=1-10*u**3+15*u**4-6*u**5;v=u-6*u**3+8*u**4-3*u**5;p=add(p,add(mul(p1,w),mul(d1,-T*v)))
  return p
 return evaluate
def fit(spec):return fit_func(spec['F'],control(spec['F'],spec['params']))
def fit_deriv(f,t,sign):
 h=.00001;a=max(0,t-h);b=min(1,t+h)
 return mul(sub(f(b,sign),f(a,sign)),1/max(1e-8,b-a))
def closest_parameter(f,sign,target,samples):
 i=min(range(len(samples)),key=lambda i:math.dist(samples[i],target))
 lo=max(0,(i-1)/(len(samples)-1));hi=min(1,(i+1)/(len(samples)-1))
 for _ in range(24):
  a=lo+(hi-lo)/3;b=hi-(hi-lo)/3
  if math.dist(f(a,sign),target)<math.dist(f(b,sign),target):hi=b
  else:lo=a
 return (lo+hi)/2
def apply_decorative(points,specs):
 """Apply fitted matched bend only to surveyed decorative samples in the named span;
 maintain count and raw OSM way membership; actual bed/crossing profile is regenerated."""
 import bisect
 for spec in specs:
  if spec['kind']!='decor':continue
  start,end=spec['b0'],spec['b1'];assert start>end
  old=[points[i] for i in range(start,end-1,-1)]
  f=fit(spec);sgn=-1
  assert math.dist(old[0],f(0,sgn))<.01 and math.dist(old[-1],f(1,sgn))<.01
  old_d=[0.]
  for a,b in zip(old,old[1:]):old_d.append(old_d[-1]+math.dist(a,b))
  n=1600;new=[f(i/n,sgn) for i in range(n+1)];new_d=[0.]
  for a,b in zip(new,new[1:]):new_d.append(new_d[-1]+math.dist(a,b))
  # Even chainage correspondence ensures the rendered decorative path is just
  # as smooth at very densely sampled OSM vertices as on long straight pieces.
  for j,i in enumerate(range(start-1,end,-1),1):
   s=old_d[j]/old_d[-1]*new_d[-1]
   k=max(1,bisect.bisect_left(new_d,s));t=(k-1+(s-new_d[k-1])/max(.000001,new_d[k]-new_d[k-1]))/n
   points[i]=f(t,sgn)
 return points
