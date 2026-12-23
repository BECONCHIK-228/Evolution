"""Instanced trees generated from branching rules. Unit prototype height ~10 m."""
from math import sin,cos,pi,sqrt,tau
import struct,random
import numpy as np
from city import Mesh,RES,TREE,TRUNK,color
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,b):return tuple(x*b for x in a)
def radial(phi,r,y):return r*cos(phi),y,r*sin(phi)
def cross(u,v):return (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
def unit(v):return mul(v,1/max(1e-8,sqrt(sum(i*i for i in v))))
def tree(species,lod):
    R=random.Random(3104+species*19)
    detail=random.Random(517+species)
    m=Mesh()
    sp=species%4
    bark=['d5d3c3','786954','594d3d','65513a'][sp]
    palette=[['729932','96a942','598430','7d9d38'],['486c2a','648837','789942','597c2d'],['668331','4e752e','739434','668738'],['1f4937','315b42','3e6e47','285b42']][sp]
    def face(a,b,c,shade,kind=TREE):
        i=len(m.v)//24
        for p in (a,b,c):m.vertex(*p,shade,kind)
        m.tri(i,i+1,i+2)
    def twig(a,b,r,s,shade,n=5):
        d=unit(add(b,mul(a,-1)))
        side=unit(cross(d,(0,0,1)));other=cross(side,d)
        for i in range(n):
            def ring(angle):return add(mul(side,cos(angle)),mul(other,sin(angle)))
            u=ring(i*tau/n);v=ring((i+1)*tau/n)
            m.quad(add(a,mul(u,r)),add(b,mul(u,s)),add(b,mul(v,s)),add(a,mul(v,r)),
                   color(shade,.76+.19*(u[1]+u[0])+.11*u[2]),TRUNK)
    def leaves(center,rx,ry,angle,light):
        # Small sprays of individual leaf triangles around a broken, shaded core.
        n=[7,5,4][lod];offset=detail.random()*6
        shade=detail.choice(palette)
        def point(theta,k,y):return add(center,radial(theta,rx*k,ry*y))
        up=point(angle,.19,1);bt=point(angle-.7,.11,-.86)
        ring=[point(offset+i*tau/n,detail.uniform(.69,1.08),detail.uniform(-.24,.3)) for i in range(n)]
        for i,a in enumerate(ring):
            b=ring[(i+1)%n]
            face(a,up,b,color(shade,light*detail.uniform(.86,1.2)))
            face(a,b,bt,color(shade,light*detail.uniform(.51,.81)))
        if lod==2:return
        for i in range(32 if lod==0 else 6):
            phi=detail.random()*tau;dy=detail.uniform(-.91,.92)
            dx=sqrt(1-dy*dy)*detail.uniform(.71,1.02)
            base=point(phi,dx,dy)
            # Branchlets differ in hue, length and inclination.
            factor=light*detail.uniform(.8,1.19)*(.92+.26*dy+.11*cos(phi))
            tone=detail.choice(palette)
            for k in range(3 if lod==0 else 1):
                ang=phi+(k-1)*.84
                end=add(base,radial(ang,rx*detail.uniform(.19,.62),ry*detail.uniform(-.53,.29)))
                s=mul(radial(ang+pi/2,rx*.13,ry*detail.uniform(-.11,.12)),1 if lod==0 else 1.65)
                face(add(base,s),add(base,mul(s,-1)),end,color(tone,factor*(.92+.08*k)))
    # A tapered trunk with gentle bends, white birch bark and dark lenticels.
    stem=[(0,0,0)]
    drift=R.random()*tau
    for i in range(1,11):
        stem.append(add(stem[-1],radial(drift+R.uniform(-1,1),R.uniform(.015,.092),.945)))
    radius=[.16,.205,.251,.187][sp]
    for i in range(10):
        w=radius*(1-i*.093)
        twig(stem[i],stem[i+1],w*1.04,w*.91,bark,[8,5,3][lod])
        if lod==0 and sp==0:
            for j in range(5):
                a=detail.random()*tau
                c=add(add(stem[i],mul(add(stem[i+1],mul(stem[i],-1)),detail.random())),radial(a,w,0))
                side=radial(a+1.57,w*detail.uniform(.28,.65),.014)
                face(add(c,side),add(c,mul(side,-1)),add(c,(0,.066,0)),(56,58,51),TRUNK)
    if sp==3:
        for i in range(36):
            h=i/36;origin=stem[1+int(h*9)];a=i*2.399
            r=(1-h)*1.95+.23
            tip=add(origin,radial(a,r,-.48))
            if lod==0:twig(origin,tip,.057,.01,bark,3)
            if lod==2 and i%2:continue
            leaves(add(origin,radial(a,r*.56,-.19)),r*.66,.93-h*.42,a,.82+.35*h)
            if lod==0:
                for q in (-.46,.46):leaves(add(tip,radial(a+q,.14,.15)),.24+r*.24,.44,a,.96)
    else:
        for i in range(21):
            t=i/21; angle=i*2.39996+R.random()*.37
            trunk=stem[2+int(t*7)]
            length=([2.07,1.28,2.6][sp])*(.58+sin(t*pi)*.47)*(1-t*.27)*R.uniform(.83,1.13)
            start=add(trunk,radial(angle,length*.48,R.uniform(.45,1.16)))
            end=add(start,radial(angle+.16,length*.47,.65 if sp!=1 else 1.39))
            if lod<2:twig(trunk,start,.083,.05,bark if sp!=0 else '908b74',4)
            if lod==0:twig(start,end,.049,.02,'675543',3)
            if lod==2 and i%2:continue
            scale=[.89,.7,1.15][sp]
            leaves(end,scale*(1.28 if lod else 1),.98 if sp!=1 else 1.43,angle,.81+.32*t)
            if lod<2:
                for q in (-.79,.93):
                    tip=add(start,radial(angle+q,length*.63,detail.uniform(.12,.98)))
                    if lod==0:twig(start,tip,.037,.009,'685443',3)
                    leaves(tip,scale*.79,.94 if sp==0 else .7,angle+q,.75+.31*t)
        leaves(stem[10],.97,1.04,0,1.21)
    return m

def bake_forest(records):
    with (RES/'Grove.bytes').open('wb') as out:
        out.write(struct.pack('<4sii',b'PE01',300,24))
        for species in range(8):
            for lod in range(3):
                m=tree(species,lod)
                out.write(struct.pack('<iiiii',species,lod,0,len(m.v)//24,len(m.t)//4))
                out.write(m.v);out.write(m.t)
    with (RES/'Planting.bytes').open('wb') as out:
        out.write(struct.pack('<i',len(records)))
        for r in records:out.write(struct.pack('<i5f',*r))
