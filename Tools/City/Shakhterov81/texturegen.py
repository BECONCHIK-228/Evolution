#!/usr/bin/env python3
"""Original hand-authored procedural PBR-ish facade colour tiles, no external map imagery."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
import os, math, random
from pathlib import Path
D=Path(__file__).parent/'textures'; D.mkdir(exist_ok=True)
N=768
rng=np.random.default_rng(8143)
def noise(size=N):
    n=np.zeros((size,size),dtype=float)
    for scale,amp in [(4,9),(12,4.4),(36,3.8),(90,2.3),(240,2.2),(size,2.5)]:
        x=rng.normal(127,23,(scale,scale)).clip(0,255).astype('uint8')
        n+= (np.asarray(Image.fromarray(x).resize((size,size),Image.Resampling.BICUBIC),float)-127)/23*amp
    return n

def save(name,a): Image.fromarray(np.uint8(np.clip(a,0,255)),mode='RGB').save(D/(name+'.png'),optimize=True)
def tile(name,c,rough=1):
    a=np.ones((N,N,3))*np.array(c); a+=noise()[...,None]*rough
    save(name,a)

def brick(name,c,mortar=(154,145,129)):
    # Running bond 8x24 units per 2m x 1.5m tile; subpixel grain and mortar edges.
    a=np.zeros((N,N,3))+np.array(mortar)
    pix=N//8; row=N//24
    for j in range(24):
        for i in range(-1,9):
            x=i*pix+(pix//2 if j%2 else 0); y=j*row
            l=max(x+3,0); r=min(x+pix-3,N); t=y+3;b=min(y+row-3,N)
            if r<=l: continue
            dc=np.array(c)+rng.normal(0,7,(1,1,1))+rng.normal(0,2,(1,1,3))
            a[t:b,l:r]=dc
            if t<N: a[t:t+1,l:r]+=11
            if b>t: a[b-1:b,l:r]-=13
            if l==x+3: a[t:b,l:l+1]+=5
            if r==x+pix-3: a[t:b,r-1:r]-=8
    a+=noise()[...,None]*.7;save(name,a)
brick('S81_brick_pale',(185,175,153),(156,151,134))
brick('S81_brick_yellow',(186,168,124),(159,151,128))
brick('S81_brick_red',(151,96,72),(147,134,119))
brick('S81_brick_gray',(160,157,145),(135,135,125))
tile('S81_plaster_light',(195,188,171),.55)
tile('S81_plaster_cream',(178,160,119),.78)
tile('S81_plaster_gray',(152,152,145),.8)
tile('S81_concrete',(130,126,118),.9)
tile('S81_roof',(78,77,73),1.0)
tile('S81_painted_metal',(135,132,120),.45)
# Bake window panes as opaque dusk/day reflected skylight and occasional curtains. 4x4 atlas, 256 px panes, no green/no cartoon glare.
S=1024;P=S//4; a=np.zeros((S,S,3),float)
for i in range(16):
    y,x=(i//4)*P,(i%4)*P; shade=np.array([(54,71,81),(64,78,83),(70,75,78),(82,89,87),(73,87,98),(57,76,88),(96,106,108),(61,75,86),(86,89,84),(66,77,78),(68,86,94),(92,101,103),(66,71,69),(90,103,109),(112,114,106),(72,80,84)][i]); yn,xn=np.mgrid[0:P,0:P]
    pane=np.ones((P,P,3))*shade+(((1-yn/P)*12)+(np.sin(xn/P*2)*4))[...,None]; pane+=rng.normal(0,.65,(P,P,1))
    if i in (0,2,7,9,13):
        w=int(P*.30); side=0 if i%2 else P-w; fold=np.sin(np.arange(w)*.17)*5+np.sin(np.arange(w)*.049)*10
        pane[:,side:side+w]=np.array((143,136,123))+fold[None,:,None]+(yn[:,side:side+w]/P* -13)[...,None]
    elif i in (5,10,14):
        h=int(P*(.37+(i%3)*.10)); gradient=(np.sin(yn[:h]*.5)*4+np.sin(yn[:h]*.06)*4)[...,None]
        pane[:h]=np.array((143,143,130))+gradient
    # glass edges subtly catch light, inset dark.
    pane[:2]-=18; pane[-2:]-=18; pane[:,:2]-=8; pane[:,-2:]-=8
    a[y:y+P,x:x+P]=pane
save('S81_glazing',a)
