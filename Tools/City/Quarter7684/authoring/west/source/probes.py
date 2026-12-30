from pathlib import Path
import math,json
D=Path(__file__).resolve().parents[1];m=json.load(open(D/'integration_manifest.json'))['models'][1];f=m['frame'];U=f['uWorld'];V=f['vWorld'];px=m['pivot']['x'];pz=m['pivot']['z'];v=f['short']/2;a=-f['long']/2+17.1;b=47.28;r=min(2*v*.244,9.78);gx=-f['long']/2+7.;out=[]
def world(u,w,h):return [round(px+u*U[0]+w*V[0],4),round(h,4),round(pz+u*U[1]+w*V[1],4)]
def test(name,u,w,h,direction,length,hit,expectedY=None):
 p=dict(label=name,origin=world(u,w,h),direction=direction,distance=length,hit=hit)
 if expectedY is not None:p['expectedY']=round(expectedY,4);p['toleranceY']=.06
 out.append(p)
for sign in [-1,1]:
 gy=sign*v*.494
 for k in range(8):
  a0=k*2*math.pi/8;rr=3.0
  test('tower %s concrete foundation %d'%(sign,k),gx+rr*math.cos(a0),gy+rr*math.sin(a0),.7,[0,-1,0],.80,True,.045)
 for turn in range(4):
  for i in range(1,9):
   t=(i-.5)/8;ang=sign*2*math.pi*t;rr=r-2.34;u=gx+rr*math.cos(ang);w=gy+rr*math.sin(ang);z=.065+3.12*(turn+t)
   test('tower %s turn %d sample %d support'%(sign,turn+1,i),u,w,z+.8,[0,-1,0],1.3,True,z)
   test('tower %s turn %d sample %d clearance2.14'%(sign,turn+1,i),u,w,z+.11,[0,1,0],2.14,False)
 for lv in range(5):
  test('tower %d deck spur %d'%(sign,lv),a-1.,gy,.065+3.12*lv+2.,[0,-1,0],2.4,True,.065+3.12*lv)
for lv in range(5):
 test('interior deck %d'%lv,a+22.,3.,.065+3.12*lv+2.2,[0,-1,0],2.7,True,.065+3.12*lv)
test('Drive portal chest clear',b-12.,v+1.1,1.4,[-V[0],0,-V[1]],2.1,False)
test('Drive portal left jamb rejects crossing',b-21,v+1.1,1.4,[-V[0],0,-V[1]],2.1,True)
test('Drive portal overheight rejects crossing',b-12.,v+1.1,2.95,[-V[0],0,-V[1]],2.1,True)
json.dump(dict(filter='use only static collider(s) of house id '+m['id'],worldSpace='Unity x,y,z metres; position/identity override frame',tests=out),open(D/'garage-unity-probes.json','w'),ensure_ascii=False,indent=2)
