"""Generate traffic study meshes and lane samples from the same road data."""
import math,struct,sys,json
from city import RES,load,Mesh,color,CLEARANCE
from shapely.geometry import LineString

def model(paint,kind):
    m=Mesh()
    def quad(a,b,c,d,hex,k=14,lum=1):m.quad(a,b,c,d,color(hex,lum),k)
    def panel(x,y,z,w,h,d,c,k=14):
        a,b=x-w/2,x+w/2;u,v=z-d/2,z+d/2
        for pos,L in ((a,.79),(b,.98)):quad((pos,y,u),(pos,y,v),(pos,y+h,v),(pos,y+h,u),c,k,L)
        for pos in (u,v):quad((a,y,pos),(b,y,pos),(b,y+h,pos),(a,y+h,pos),c,k,.9)
        quad((a,y+h,u),(b,y+h,u),(b,y+h,v),(a,y+h,v),c,k,1.08)
        quad((a,y,u),(b,y,u),(b,y,v),(a,y,v),c,k,.58)
    bus=kind==2; wagon=kind==1
    w,l,r=(1.19,5.1,.48) if bus else (.91,2.25,.337)
    tint='30434e'
    panel(0,.27,0,2*w,.52,2*l,paint)
    panel(0,.25,0,2*w+.02,.11,2*l+.02,'272c31')
    panel(0,.45,0,2*w+.014,.032,2*l+.014,'a1a5a4')
    if bus:
        panel(0,.75,0,2*w,2.02,2*l,paint)
        panel(0,1.2,0,2*w+.04,1.19,2*l+.04,tint)
        panel(0,2.77,0,2*w-.06,.13,2*l-.1,'ede9e0')
        panel(0,2.89,-1.7,1.67,.27,3.8,'c5c6c1')
        for side in (-1,1):
            panel(side*w,.8,0,.065,.22,l*2,'26719f')
            for n in range(10):panel(side*w,1.18,-4.98+n*1.1,.08,1.22,.085,'151c20')
        for z in (-3.72,.1,3.89):
            panel(w+.05,.36,z,.07,2.07,1.2,'202429')
            for s in (-.29,.29):panel(w+.09,.63,z+s,.03,1.64,.48,'485f68')
        panel(0,2.41,l+.03,1.89,.27,.04,'1e252b')
    else:
        panel(0,.73,0,w*1.96,.14,l*1.97,paint)
        roofH=1.6 if wagon else 1.44
        rear=-1.85 if wagon else -1.02
        panel(0,roofH,(-.29+rear*.5+.29),1.46,.092,.98-rear-.35,paint)
        for side in (-1,1):
            a=side*.87;b=side*.726
            back=-2 if wagon else -1.75
            quad((a,.85,back),(a,.85,1.22),(b,roofH,.32),(b,roofH,rear),tint)
            for k in (.04,.53,.97):
                u=back+k*(1.22-back);v=rear+k*(.32-rear)
                quad((a*1.005,.85,u-.042),(a*1.005,.85,u+.042),(b*1.005,roofH,v+.042),(b*1.005,roofH,v-.042),'151d22')
            for k in (-1.07,.01):panel(w*side,.716,k,.032,.038,.22,'d0d2cf')
            panel(.97*side,.927,1.06,.22,.11,.21,paint)
        for end,z in ((back,rear),(1.22,.32)):
            quad((-.87,.85,end),(.87,.85,end),(.726,roofH,z),(-.726,roofH,z),'384c56')
        panel(0,.49,l+.016,.75,.22,.06,'1e2528')
        for y in (.525,.59,.65):panel(0,y,l+.052,.73,.02,.02,'8d969b')
    for s in (-1,1):
        panel(s*w*.7,.59,l+.024,w*.48,.139,.054,'eedebe',13)
        panel(s*w*.7,.59,-l-.03,w*.48,.154,.064,'ad291e',15)
        panel(0,.375,l*s+.045*s,.48,.114,.032,'e1dfd7')
        for z in (-l*.62,l*.62):
            xx=s*(w+.024)
            for j in range(14):
                a=j*math.tau/14;b=(j+1)*math.tau/14
                def p(phi,rad,depth=0):return (xx+s*depth,r+rad*math.sin(phi),z+rad*math.cos(phi))
                quad(p(a,r),p(b,r),p(b,r,-.22),p(a,r,-.22),'14181a')
                quad(p(a,r),p(b,r),p(b,.63*r),p(a,.63*r),'1a1d1e')
                quad(p(a,.63*r),p(b,.63*r),p(b,.145*r),p(a,.145*r),'b0b4b6' if j%2 else '4d535a')
                quad(p(a,.15*r),p(b,.15*r),p(a,0),p(a,0),'6f7378')
    return m

def main(src):
    models=[model(c,i%2) for i,c in enumerate(['953324','bcc2ca','26343e','e6e2d9','445f7c','796552','494951','adb9b3'])]
    models.append(model('e7e5d7',2))
    with (RES/'Vehicles.bytes').open('wb') as out:
        out.write(struct.pack('<4sii',b'PE01',300,len(models)))
        for i,m in enumerate(models):
            out.write(struct.pack('<iiiii',i,0,0,len(m.v)//24,len(m.t)//4));out.write(m.v);out.write(m.t)
    ways={i['id']:i['geom'] for i in load(src)['items'] if i['kind']=='road'}
    routes=[]
    def route(line,offset,speed,spacing,lift=0):
        line=line.offset_curve(offset)
        dist=math.ceil(line.length/4)
        coords=[line.interpolate(i/dist,normalized=True) for i in range(dist+1)]
        routes.append(dict(speed=speed,spacing=spacing,points=[dict(x=round(p.x,2),z=round(p.y,2),**({"lift":lift} if lift else {})) for p in coords]))
    sb=LineString([p for fid in [188137203,698856388,698856387,698856314,1076464671,698856315] for p in ways[fid].coords])
    route(sb,-3.38,10,78);route(sb.reverse(),-3.38,11,96)
    for ids in ((75552104,917561765,216909312,252258539),(98867939,1331173811,252258540,216909311)):
        avenue=LineString([p for fid in ids for p in ways[fid].coords])
        route(avenue,-1.89,12,71);route(avenue,1.91,15,113)
    for fid in (76922941,85041829,374799117,1296213578):
        route(ways[fid],-.9,14,96,CLEARANCE)
    (RES/'Routes.json').write_text(json.dumps(dict(routes=routes),separators=(',',':')))
if __name__=='__main__':main(sys.argv[1])
