"""Generate the branch atlas and tiled turf for the Unity material. Python 3, Pillow, numpy."""
from pathlib import Path
from math import sin, cos, pi
from random import Random
import numpy as np
from PIL import Image, ImageDraw

out = Path("Game/Assets/Resources/Kemerovo")
random = Random(561)
rnd = random.uniform
n = 2048
atlas = Image.new("RGBA", (2*n, n), (55, 87, 30, 0))
draw = ImageDraw.Draw(atlas)

def offset(p, a, r):
    return p[0]+sin(a)*r, p[1]-cos(a)*r

def pigment(rgb, light):
    return tuple(min(255, int(c*light)) for c in rgb)

def leaf(p, a, length, light):
    hue = random.choice([(97,135,47), (110,145,55), (89,127,45), (129,153,51)])
    width = length*rnd(.2,.35)
    tip = offset(p, a, length)
    for sign, value in ((1,1.08),(-1,.85)):
        rim = [offset(offset(p,a,length*t),a+sign*pi/2,width*sin(pi*t)**.77*(1.15-.4*t)*rnd(.91,1.07))
               for t in (i/20 for i in range(21))]
        draw.polygon([p,*rim,tip], pigment(hue, value*light))
        for i in range(3,16,3):
            draw.line([offset(p,a,length*(i-2)/20),rim[i+2]],pigment(hue,light*value*1.14),1)
    draw.line([p,tip],pigment((164,180,83),light),2)

def shoot(p, a, length, depth, pine):
    pos = p
    count = (23 if depth==2 else 13) if depth else (130 if pine else 10)
    bend = rnd(-.24,.24)
    for i in range(count):
        t = i/count
        angle = a + t*bend
        q = offset(pos, angle, length/count)
        draw.line([pos,q],pigment((91,74,45),.65+t*.55),max(2,int((4+depth**2*5)*(1-t*.65))))
        pos = q
        if t < .09:
            continue
        sign = (-1)**i
        if depth:
            reach = (420 if depth==2 else 188)*(.51+.49*sin(pi*t)**.6)*(1-.32*t)
            shoot(q,angle+sign*rnd(.58,1.07),reach*rnd(.8,1.15),depth-1,pine)
        elif pine:
            tone = rnd(.55,1.33)*(.78+.36*t)
            tip = offset(q, angle+sign*rnd(.28,1.45),rnd(32,85))
            draw.line([q,tip],pigment((76,119,63),tone),random.randint(3,7))
            draw.line([offset(q,angle,2),tip],pigment((109,146,69),tone),1)
        else:
            leaf(q,angle+sign*rnd(.2,1.35),rnd(77,148),rnd(.72,1.22)*(.65+.4*t))
    if depth==0 and not pine:
        leaf(q,a,109,1.15)

for k in range(2):
    for angle, length in ((-.56,925),(.57,910),(-.21,1340),(.23,1320),(0,1390)):
        shoot((1024+k*n,1870),angle,length,2,bool(k))
atlas.save(out/'FriendshipBranches.png')

rng = np.random.default_rng(2022)
def noise(size):
    grid = rng.normal(size=(size,size)).astype('float32')
    return np.array(Image.fromarray(np.pad(grid,1,mode='wrap')).resize((n,n),Image.Resampling.BICUBIC,
        box=(1,1,size+1,size+1)))
turf = 7*noise(7) + 4*noise(32) + 4*noise(144) + 9*noise(750) + 9*noise(n)
image = Image.fromarray(np.clip(turf[:,:,None]+[117,143,69],0,255).astype('uint8'))
draw = ImageDraw.Draw(image)
for _ in range(170000):
    x,y = rnd(0,n),rnd(0,n)
    draw.line([(x,y),(x+rnd(-6,6),y-rnd(2,10))],pigment((127,148,65),rnd(.48,1.42)),random.randint(1,2))
image.save(out/'FriendshipTurf.png')

# Fine aggregate and bond at a 4 m repeat.
n = 1024
def save(rgb, name):
    Image.fromarray(np.clip(rgb,0,255).astype('uint8')).save(out/f'Friendship{name}.png')
grain = (4*noise(8)+3*noise(40)+6*noise(398)+10*noise(n))[:,:,None]
save(grain+[126,125,124], 'Gravel')
y,x = np.indices((n,n))
x = (x+y//16*32)%1024
variation = rng.normal(0,9,(64,16))[y//16,x//64]
rgb = (grain*.75+variation[:,:,None])+[167,86,57]
rgb[(x%64<2)|(y%16<2)] = [133,104,86]
save(rgb,'Brick')
