#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <random>
#include <vector>
using namespace std;
constexpr int W=4096, MASK=W-1;
uint32_t mixhash(uint32_t x){x^=x>>16; x*=0x7feb352dU; x^=x>>15; x*=0x846ca68bU; return x^(x>>16);}
float val(int x,int y,int g,int seed){x=(x%g+g)%g;y=(y%g+g)%g;return (mixhash(x*0x85ebca6bU ^ y*0xc2b2ae35U ^ seed)&0xffffff)*(1.f/8388607.5f)-1.f;}
float smooth(float t){return t*t*(3-2*t);}
float noise(float x,float y,int g,int seed){float gx=x*g/W, gy=y*g/W;int ix=floorf(gx),iy=floorf(gy);float tx=smooth(gx-ix),ty=smooth(gy-iy);float a=val(ix,iy,g,seed),b=val(ix+1,iy,g,seed),c=val(ix,iy+1,g,seed),d=val(ix+1,iy+1,g,seed);return (a+(b-a)*tx)*(1-ty)+(c+(d-c)*tx)*ty;}
struct RGB{float r,g,b;};
vector<float> fields((size_t)W*W*2);vector<uint8_t> rgb((size_t)W*W*3);
uint8_t u8(float x){return (uint8_t)clamp((int)lroundf(x),0,255);}
void paint(int px,int py,RGB c,float alpha){size_t i=((size_t)(py&MASK)*W+(px&MASK))*3;rgb[i]=u8(rgb[i]+(c.r-rgb[i])*alpha);rgb[i+1]=u8(rgb[i+1]+(c.g-rgb[i+1])*alpha);rgb[i+2]=u8(rgb[i+2]+(c.b-rgb[i+2])*alpha);}
int main(int argc,char**argv){if(argc!=2)return 2;mt19937 rng(9827342);auto randf=[&](){return std::generate_canonical<float,24>(rng);};
 for(int y=0;y<W;y++)for(int x=0;x<W;x++){
  float broad=noise(x,y,9,23)*.46f+noise(x,y,23,56)*.32f+noise(x,y,65,57)*.22f;
  float patch=noise(x,y,45,77)*.56f+noise(x,y,126,78)*.44f;
  float detail=noise(x,y,190,887)*5.5f+noise(x,y,710,889)*4.f+noise(x,y,1500,904)*1.8f+val(x,y,W,788)*1.5f;
  size_t i=(size_t)y*W+x;fields[i*2]=broad;fields[i*2+1]=patch;
  float dry=clamp(patch*.66f+.18f,0.f,.65f);float b=8*broad+detail;
  rgb[i*3]=u8(97+b+16*dry);rgb[i*3+1]=u8(114+b+2*dry);rgb[i*3+2]=u8(64+b*.64f+9*dry);
 }
 // broadleaf/moss and minute straw fragments in diverse sizes, layered under fine blades.
 for(int i=0;i<65000;i++){
  float x=randf()*W,y=randf()*W;size_t k=(size_t)((int)y&MASK)*W+((int)x&MASK);float v=fields[2*k]*8;
  float a=randf()*6.283185f,c=cosf(a),s=sinf(a),rw=1.5f+randf()*3.5f,rh=2.5f+randf()*7.0f;
  RGB color{110+v+(randf()-.5f)*20,132+v+(randf()-.5f)*20,77+v*.65f+(randf()-.5f)*12};
  if(randf()<.115f)color={137+v,139+v,90+v*.7f};
  float extent=max(rw,rh)+1;
  for(int py=(int)floorf(y-extent);py<=(int)ceilf(y+extent);py++)for(int px=(int)floorf(x-extent);px<=(int)ceilf(x+extent);px++){
   float dx=px-x,dy=py-y,u=(c*dx+s*dy)/rw,w=(-s*dx+c*dy)/rh,d=u*u+w*w;
   if(d<1.17f)paint(px,py,color,clamp((1.17f-d)*2.5f,0.f,.55f));
  }
 }
 // Leaf ribbons are drawn over the periodic coordinates in randomized orientation.
 // Every blade crossing an edge appears on the opposing edge. No shadow or highlights are baked.
 const int blades=465000;
 for(int i=0;i<blades;i++){
  float x=randf()*W,y=randf()*W;size_t k=(size_t)((int)y&MASK)*W+((int)x&MASK);
  float patch=fields[k*2+1],broad=fields[k*2];
  float a=randf()*6.283185f,ca=cosf(a),sa=sinf(a);
  float len=5+powf(randf(),.85f)*29, width=1.15f+powf(randf(),1.25f)*3.05f,bend=(randf()-.5f)*len*.27f;
  if(randf()<.025f){len*=1.24f;width*=1.22f;}
  float p=randf(),dry=.055f+max(0.f,patch)*.19f;
  RGB cc;
  if(p<dry)cc={147,146,91};
  else if(p<.19f+dry)cc={126,150,84};
  else if(p<.56f+dry)cc={112,139,79};
  else if(p<.82f+dry)cc={99,124,70};
  else cc={87,113,62};
  float tone=(randf()-.5f)*21.f+broad*9.5f;
  cc.r+=tone+patch*4;cc.g+=tone+patch*1;cc.b+=tone*.66f+patch*4;
  float ex=x+ca*len-sa*bend,ey=y+sa*len+ca*bend;float margin=width*.6f+abs(bend)*.28f+2.f;
  int x0=floorf(min(x,ex)-margin),x1=ceilf(max(x,ex)+margin),y0=floorf(min(y,ey)-margin),y1=ceilf(max(y,ey)+margin);
  for(int py=y0;py<=y1;py++)for(int px=x0;px<=x1;px++){
   float dx=px-x,dy=py-y,u=ca*dx+sa*dy,t=u/len;
   if(t<-.05f||t>1.03f)continue;
   float q=clamp(t,0.f,1.f),v=-sa*dx+ca*dy-bend*q*q;
   float halfwidth=(width*.5f)*(0.65f+.35f*sinf(q*3.14159265f))*powf(1-q,.53f);
   float cov=clamp(halfwidth-abs(v)+.55f,0.f,1.f)*clamp((1.03f-abs(t-.49f))/0.45f,0.f,1.f);
   if(cov<=0)continue;
   // Variation in pigmentation along a leaf, rather than directional lighting.
   float qcol=(q-.5f)*6.f;RGB col{cc.r+qcol,cc.g+qcol,cc.b+qcol*.65f};
   paint(px,py,col,cov*.81f);
  }
 }
 // Fine, periodic pigment grain, never photographic lighting. Keep noise controlled for GPU BC1.
 for(int y=0;y<W;y++)for(int x=0;x<W;x++){
   size_t i=((size_t)y*W+x)*3;float g=val(x,y,W,8394)*1.75f;rgb[i]=u8(rgb[i]+g);rgb[i+1]=u8(rgb[i+1]+g);rgb[i+2]=u8(rgb[i+2]+g*.65f);
 }
 FILE* f=fopen(argv[1],"wb");if(!f)return 3;fwrite(rgb.data(),1,rgb.size(),f);fclose(f);
}
