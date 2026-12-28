"""Read-only XZ vertical probes of the actual baked top triangles before Unity."""
import math,json
from pathlib import Path
import argparse
here=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--geometry",type=Path,default=here.parents[2]/"Game/Assets/City/Yard68/Yard68Geometry.json")
parser.add_argument("--anchors",type=Path,default=here/"model_access_points.json")
parser.add_argument("--json",type=Path,default=None,help="Optional per-threshold report")
args=parser.parse_args()
data=json.loads(args.geometry.read_text());sockets=json.loads(args.anchors.read_text())
tri=[]
for G in data['groups']:
 for M in G['meshes']:
  V=list(zip(*[iter(M['vertices'])]*3))
  for I in zip(*[iter(M['triangles'])]*3):
   P=[V[i] for i in I]
   def C(U,A,B):return (A[0]-U[0])*(B[2]-U[2])-(A[2]-U[2])*(B[0]-U[0])
   if C(*P)>=-1e-8:continue
   tri.append(([ (x+G['x'],y,z+G['z']) for x,y,z in P],M['material']))
def ray(q):
 x,z=q;best=(-1,'outside')
 for P,mat in tri:
  (a,y,b),(c,h,d),(e,k,f)=P
  if x<min(a,c,e)-1e-4 or x>max(a,c,e)+1e-4 or z<min(b,d,f)-1e-4 or z>max(b,d,f)+1e-4:continue
  ar=(c-a)*(f-b)-(d-b)*(e-a)
  t=((x-a)*(f-b)-(z-b)*(e-a))/ar;u=((c-a)*(z-b)-(d-b)*(x-a))/ar
  if min(t,u,1-t-u)<-1e-5:continue
  yy=y+(h-y)*t+(k-y)*u; best=max(best,(round(yy,3),mat))
 if best[0]<0:
  for H in ('68','68A'):
   for A in sockets[H]['arches']:
    c=A['courtyard_paving_end_line']; t=A['street_paving_end_line'];ring=[c[0],c[1],t[1],t[0]]
    if sum((b>z)!=(d>z) and x<(c-a)*(z-b)/(d-b)+a for (a,b),(c,d) in zip(ring,ring[1:]+ring[:1]))%2: best=(A['paving_y'],'Existing model paving')
 return best
res={}
def check(label,a,b):
 dx,dz=(b[i]-a[i] for i in [0,1]);L=math.hypot(dx,dz);res[label]=[ray([a[0]+t*dx/L,a[1]+t*dz/L]) for t in [.14,.48,.85]]
for H in ('68','68A'):
 for r in sockets[H]['entrances']:
  name=H+'_'+str(r['number']);check(name+' steps',r['step_center'],r['step_approach_center']);check(name+' ramp',r['ramp_exit_center'],r['ramp_approach_center'])
 for i,r in enumerate(sockets[H]['arches'],1):
  for side,other in [('street','courtyard'),('courtyard','street')]:
   a=r[side+'_paving_end_center'];b=r[other+'_paving_end_center'];check(H+' arch '+str(i)+side,a,[2*a[j]-b[j] for j in [0,1]])
for name,r in [('Clinic',sockets['68A']['clinic']),('Begemag',sockets['68']['BegemagRamp'])]:check(name+' ramp',r['ramp_exit_center'],r['ramp_approach_center'])
R=sockets['68A']['clinic']; c=R['steps_center']
check('Clinic steps',c,[c[i]+R['ramp_approach_center'][i]-R['ramp_exit_center'][i] for i in (0,1)])
fail=[(k,v) for k,v in res.items() if any(mat not in ('Paving','Existing model paving') for y,mat in v) and not ('arch' in k and all(mat in ('Paving','Road') for y,mat in v))]
print('Checked',len(res),'thresholds x3 offsets in',len(tri),'actual top faces. Unexpected:',fail)
if args.json:args.json.write_text(json.dumps(res,indent=2)+'\n')
assert len(res)==33, 'Missing a doorway, clinic, market, or arch threshold'
if fail:raise SystemExit(1)
