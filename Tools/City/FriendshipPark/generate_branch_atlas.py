"""Friendship Park: original leaf-and-needle sprigs rendered at 4096x2048 RGBA.
Left/right use the existing branchcard UV split and lower-root to upper-tip coordinates.
No source photography; multiply and tint are baked only for within-leaf form and overlap.
Deterministic seed; PIL is the only dependency. Output is local to this script.
"""
from PIL import Image,ImageDraw,ImageFilter,ImageStat
from pathlib import Path
import math,random,statistics,json
out=Path(__file__).parent
N=3072
R=random.Random(822478)
def RG(a,b):return R.uniform(a,b)
def mix(a,b,t):return tuple(x+(y-x)*t for x,y in zip(a,b))
def add(p,q):return p[0]+q[0],p[1]+q[1]
def sub(p,q):return p[0]-q[0],p[1]-q[1]
def mul(p,k):return p[0]*k,p[1]*k
def norm(p):
    d=math.hypot(*p);return p[0]/d,p[1]/d
def per(d):return -d[1],d[0]
def bz(a,b,c,t):return mix(mix(a,b,t),mix(b,c,t),t)
def tan(a,b,c,t):return norm(mix(sub(b,a),sub(c,b),t))
def rgb(base,dt=0):
    return tuple(round(max(0,min(255,c+dt)))for c in base)
def rgba(c):return tuple(c)+(255,)
def xy(p):return tuple(int(x*N)for x in p)
def line(a,b,c,w):
    draw.line([xy(a),xy(b)],fill=rgba(c),width=max(1,int(N*w)))
def poly(ps,c):draw.polygon([xy(p)for p in ps],fill=rgba(c))
def rod(curve,w0,w1,col):
    a,b,c=curve; pts=[bz(a,b,c,j/25)for j in range(26)]
    for j in range(25):
        line(pts[j],pts[j+1],col,w0+(w1-w0)*(j/25))
def tile():
    global im,draw
    im=Image.new("RGBA",(N,N),(58,79,47,0));draw=ImageDraw.Draw(im)

def lancet(p,d,L,w,col,curve=0):
    n=per(d);tip=add(p,add(mul(d,L),mul(n,curve)));I=add(p,add(mul(d,L*.42),mul(n,curve*.18)))
    P=add(I,mul(n,w*.55));Q=add(I,mul(n,-w*.45))
    poly([p,P,tip,Q],col)

def pine_cluster(cv,scale,shade,terminal=False):
    a,b,c=cv;L=math.dist(a,c)
    # A thin woody jet and two staggered needle ranks; bundles don't share a single tip.
    rod(cv,.0024*scale,.00075,(97+shade,84+shade,57+shade))
    n=max(6,round(L*190))
    for j in range(n):
        for side in (-1,1):
            t=max(.009,min(.998,(j+RG(.09,.94))/n))
            p=bz(a,b,c,t);D=tan(a,b,c,t);S=per(D)
            ang=RG(.47,1.30)*(1.02-.27*t);Q=add(mul(D,math.cos(ang)),mul(S,side*math.sin(ang)))
            ln=scale*RG(.021,.055)*(.70+.36*math.sin(t*math.pi))*(1-.38*t)
            tone=shade+RG(-10,16)+t*7+side*2
            # Spring growth is modestly lighter toward tips, not a neon green outline.
            col=rgb((50+t*9,85+t*12,60+t*8),tone)
            lancet(p,Q,ln,RG(.00155,.0030)*max(.80,scale),col,side*RG(.0003,.0053))
        if j%2==0:
            t=(j+.26)/n;p=bz(a,b,c,t);D=tan(a,b,c,t);S=per(D)
            Q=norm(add(D,mul(S,RG(-.48,.48))))
            lancet(p,Q,scale*RG(.018,.035),RG(.0018,.0032),rgb((56,93,64),shade+RG(-4,17)))

def pine():
    tile(); trunk=((.51,.977),(.435,.527),(.571,.062))
    rod(trunk,.0135,.0029,(76,70,53));rod(trunk,.0068,.0015,(122,103,71))
    roots=[.069,.148,.221,.329,.407,.497,.58,.67,.734,.814,.878]
    shoots=[]
    for side in (-1,1):
        for i,q in enumerate(roots):
            t=q+RG(-.046,.032)+(side+1)*.008
            p=bz(*trunk,t);length=(.475-.265*t)*(1-t)**.60*min(1.0,.66+2*t)*RG(.87,1.08)
            tip=add(p,(side*length,-length*RG(.39,.90)))
            control=add(p,(side*length*RG(.44,.67),-length*RG(.09,.43)))
            shoots.append((t,side,(p,control,tip),RG(-14,8)))
    for t,side,cv,shade in sorted(shoots,key=lambda x:x[0],reverse=True):
        a,b,c=cv;L=math.dist(a,c);sc=.84+(1-t)*.25
        rod(cv,.0063*sc,.0018,(int(104+shade),int(92+shade),int(67+shade)))
        n=4 if t<.69 else 2
        for j in range(n):
            for lr in (-1,1):
                f=.14+j*(.64/n)+RG(-.045,.065);p=bz(a,b,c,f);d=tan(a,b,c,f);s=per(d)
                # sparse irregular side twigs provide transparent slots between needle sprays
                th=RG(.40,1.04);d2=add(mul(d,math.cos(th)),mul(s,lr*math.sin(th)))
                ln=L*RG(.17,.33)*(1-.38*f);tip=add(p,mul(d2,ln))
                ctrl=add(mix(p,tip,.51),mul(s,lr*ln*RG(.02,.14)))
                pine_cluster((p,ctrl,tip),sc,round(shade+RG(-4,7)))
        pine_cluster(cv,sc,round(shade+RG(-5,3)))
    pine_cluster((bz(*trunk,.74),(.54,.17),trunk[-1]),.93,8,True)
    return im

def leaflet(p,angle,L,W,tone):
    d=(math.cos(angle),math.sin(angle));s=per(d);bend=RG(-.17,.17)*W;sw=RG(.85,1.13)
    def mid(t):return add(p,add(mul(d,t*L),mul(s,bend*math.sin(math.pi*t))))
    def edge(t,side,scale=1):
        envelope=(math.sin(math.pi*t**.85))**.81
        return add(mid(t),mul(s,side*W*.51*envelope*scale*(sw if side==1 else 1)))
    # Small irregular alternating teeth, rather than a synthetic five-sided leaf.
    rights=[];lefts=[]
    for k in range(13):
        t=k/12;f=1-(.10 if k%2 else .0)
        rights.append(edge(t,+1,f));lefts.append(edge(t,-1,f))
    vein=[mid(k/8) for k in range(9)]
    # Gradient across the lamina & discrete oblique vein tint, no thick charcoal outline
    light=(76,111,53);shadow=(61,97,47)
    poly(rights+list(reversed(vein)),rgb(light,tone))
    poly(lefts+list(reversed(vein)),rgb(shadow,tone))
    if L>.039:
        for i in range(8):line(vein[i],vein[i+1],rgb((90,122,66),tone+RG(-.8,1)),.00060)
        for t in (.26,.47,.63):
            for side in (-1,1):
                line(mid(t),edge(t+.12,side,.78),rgb((87,116,56) if side==1 else (76,106,52),tone),.00040)
def broadleaf():
    tile();trunk=((.505,.982),(.473,.651),(.554,.067))
    rod(trunk,.014,.0017,(82,73,55));rod(trunk,.0055,.0011,(133,112,81))
    sprigs=[]
    for s in (-1,1):
        for i,base in enumerate((.094,.284,.444,.594,.752,.856)):
            t=base+RG(-.036,.032)+(1+s)*.017
            a=bz(*trunk,t);length=(.424*(1-t)**.55)*RG(.85,1.1)
            c=add(a,(s*length,-length*RG(.49,1.04)))
            b=add(a,(s*length*.44,-length*RG(.08,.38)))
            sprigs.append((t,s,(a,b,c),RG(-14,8)))
    leaves=[]
    for t,s,cv,shade in sprigs:
        a,b,c=cv;L=math.dist(a,c);rod(cv,.0060,.0013,rgb((113,93,60),shade))
        for j in range(3 if t>.7 else 5):
            for side in [-1,1]:
                f=(.21+j*(.65/(3 if t>.7 else 5)))+RG(-.055,.052)
                q=bz(a,b,c,f);d=tan(a,b,c,f);n=per(d)
                Q=norm(add(mul(d,RG(.42,.85)),mul(n,side*RG(.60,1.0))))
                ell=L*RG(.12,.37);C=add(q,mul(Q,ell));B=add(mix(q,C,.46),mul(n,side*ell*.08))
                twig=(q,B,C);rod(twig,.0025,.0008,rgb((119,101,68),shade))
                for k in range(2 if ell<.06 else 4):
                    f2=.30+k/(3 if ell<.06 else 6)+RG(-.06,.06);start=bz(*twig,f2)
                    sign=(-1 if (k+j+(1 if side<0 else 0))%2 else 1);v=per(Q)
                    vein=norm(add(Q,mul(v,sign*RG(.60,1.45))))
                    stem=add(start,mul(vein,RG(.002,.006)));line(start,stem,rgb((107,114,64),shade),.0008)
                    l=RG(.035,.076)*(.90+.20*(1-t))*(1-.18*k/4);w=l*RG(.43,.69)
                    leaves.append((f2+RG(-.38,.38),stem,math.atan2(vein[1],vein[0]),l,w,shade+RG(-11,20)))
        d=tan(*cv,1);a=math.atan2(d[1],d[0]);l=RG(.038,.065)
        leaves.append((1,c,a,l,l*.59,shade+RG(2,20)))
    # Terminal leaf cluster closes tip at .025 without cut edges.
    for j in range(11):
        t=.69+.027*j;q=bz(*trunk,t);d=tan(*trunk,t);s=per(d);v=norm(add(d,mul(s,(-1)**j*RG(.55,1.55))))
        l=RG(.038,.061)
        leaves.append((t,q,math.atan2(v[1],v[0]),l,l*RG(.48,.62),RG(-4,18)))
    for _,q,a,l,w,t in sorted(leaves,key=lambda k:k[0]):leaflet(q,a,l,w,t)
    return im

def save():
    B=broadleaf().resize((2048,2048),Image.Resampling.LANCZOS)
    P=Image.new("RGBA",(2048,2048),(61,85,54,0)); P.paste(pine().resize((2036,2004),Image.Resampling.LANCZOS),(6,12))
    atlas=Image.new("RGBA",(4096,2048));atlas.paste(B,(0,0));atlas.paste(P,(2048,0))
    atlas.save(out/'FriendshipBranches.png',compress_level=7)
    preview=Image.new('RGB',(1024,512),(181,191,202));small=atlas.resize(preview.size,Image.Resampling.LANCZOS)
    preview.paste(small,mask=small.getchannel('A'));preview.save(out/'branch-motifs.jpg',quality=92)
    report={'source':'original deterministic procedural branch art, existing two UV tiles','tiles':[]}
    for name,i in [('leafy branch',B),('spruce lateral branch',P)]:
        a=i.getchannel('A');hi=sum(a.histogram()[108:])/a.width/a.height
        ext=a.point(lambda x:255 if x>107 else 0).getbbox()
        report['tiles'].append({'name':name,'alphaCoverage':hi,'bbox':ext})
    (out/'atlas-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
if __name__=='__main__':save()

