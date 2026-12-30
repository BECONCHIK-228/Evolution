#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <random>
#include <vector>
using namespace std;
constexpr int W=4096, S=2048; constexpr float PI=3.141592653589793f;
struct V {float x,y; V operator+(V b)const{return {x+b.x,y+b.y};} V operator-(V b)const{return {x-b.x,y-b.y};} V operator*(float f)const{return{x*f,y*f};}};
struct C{float r,g,b;};vector<uint8_t> image((size_t)W*W*4);mt19937 gen(6879217);
float R(){return std::generate_canonical<float,24>(gen);} float rr(float a,float b){return a+(b-a)*R();}float sat(float v){return clamp(v,0.f,1.f);}uint8_t u8(float x){return (uint8_t)clamp((int)lroundf(x),0,255);}
float dot(V a,V b){return a.x*b.x+a.y*b.y;}float norm(V a){return sqrtf(dot(a,a));}V dir(float a){return{cosf(a),sinf(a)};}V perp(V a){return{-a.y,a.x};}
void paint(int tx,int ty,int x,int y,C color,float a){if(x<12||x>=S-12||y<12||y>=S-12||a<=0)return;size_t i=((size_t)(y+ty)*W+x+tx)*4;float old=image[i+3]/255.f,combined=a+old*(1-a);float base=old*(1-a);image[i]=u8((color.r*a+image[i]*base)/combined);image[i+1]=u8((color.g*a+image[i+1]*base)/combined);image[i+2]=u8((color.b*a+image[i+2]*base)/combined);image[i+3]=u8(combined*255);}
void line(int tx,int ty,V a,V b,float w,C c,float opacity=1){V d=b-a;float l=dot(d,d);if(l<1)return;
 for(int y=floorf(min(a.y,b.y)-w-2);y<=ceilf(max(a.y,b.y)+w+2);y++)for(int x=floorf(min(a.x,b.x)-w-2);x<=ceilf(max(a.x,b.x)+w+2);x++){V q={x-a.x,y-a.y};float t=sat(dot(q,d)/l);float dist=norm(q-d*t);paint(tx,ty,x,y,c,sat(w*.5f+.6f-dist)*opacity);}}
void leaf(int tx,int ty,V origin,float angle,float length,float width,int kind){V f=dir(angle),n=perp(f),end=origin+f*length;
 // Birch leaf bodies are pointed and subtly serrated. Intrinsic pigment and visible veins only, no lighting.
 float q=R();C co=q<.12f?C{93,121,54}:q<.34f?C{109,145,65}:q<.79f?C{82,122,53}:C{68,105,47};
 if(kind==2){co.r+=5;co.g-=3;co.b+=3;}
 float hue=rr(-8,8),bend=rr(-.13f,.13f),vein=rr(6,13);co.r+=hue;co.g+=hue;co.b+=hue*.6f;
 for(int y=floorf(min(origin.y,end.y)-width*.72f-2);y<=ceilf(max(origin.y,end.y)+width*.72f+2);y++)for(int x=floorf(min(origin.x,end.x)-width*.72f-2);x<=ceilf(max(origin.x,end.x)+width*.72f+2);x++){
  V v={x-origin.x,y-origin.y};float t=dot(v,f)/length;if(t<0||t>1)continue;float lateral=dot(v,n)-bend*width*sinf(PI*t);
  float profile=powf(sinf(PI*t),.77f)*(1.08f-.20f*t);float tooth=.045f*sinf(t*PI*32);float hw=width*.5f*profile*(1+tooth);
  float a=sat(hw-abs(lateral)+.75f);if(a<=0)continue;float vside=abs(lateral)/max(1.f,hw);float middle=expf(-abs(lateral)/1.35f)*vein;
  float branchvein=2.8f*powf(max(0.f,cosf(t*PI*19-vside*2.7f)),22.f);float pigment=5.0f*sinf(18*t+vside*3.14159f)+3.0f*(t-.5f);
  float d=middle+branchvein+pigment;paint(tx,ty,x,y,{co.r+d,co.g+d,co.b+d*.65f},a*.96f);
 }
}
void tile(int tx,int ty,int kind){V center={1024,1060};int mainCount=kind==1?11:13;float aspectX=kind==1?.84f:kind==2?.98f:1.f,aspectY=kind==1?1.03f:kind==2?.96f:.93f;
 for(int y=0;y<S;y++)for(int x=0;x<S;x++){size_t i=((size_t)(ty+y)*W+(tx+x))*4;image[i]=83;image[i+1]=120;image[i+2]=52;image[i+3]=0;}
 // Dense inner canopy, textured with many overlapping leaves, plus separately cut-out
 // sprig tips. This interior supplies the stable textured lobes at far distance and top views.
 for(int y=30;y<S-30;y++)for(int x=30;x<S-30;x++){
   float nx=(x-center.x)/(785*aspectX),ny=(y-center.y)/(775*aspectY),a=atan2f(ny,nx),r=sqrtf(nx*nx+ny*ny);
   float boundary=1+.075f*sinf(a*7+.7f)+.041f*sinf(a*13-.3f)+.025f*sinf(a*21+1.6f);
   float alph=sat((boundary-r)*60.f);if(alph<=0)continue;
   float pigment=6*sinf(x*.041f)*sinf(y*.032f)+3*sinf(x*.113f+y*.077f);
   paint(tx,ty,x,y,{83+pigment,116+pigment,51+pigment*.7f},alph);
 }
 for(int i=0;i<2700;i++){
   float a=R()*2*PI,r=sqrtf(R())*rr(650,815);V p=center+V{cosf(a)*r*aspectX,sinf(a)*r*aspectY};
   float len=rr(54,116),width=len*rr(.48f,.65f);
   leaf(tx,ty,p,rr(0,2*PI),len,width,kind);
 }
 // Leaf groups have uneven branching and holes, avoiding solid blob silhouettes.
 struct Sprig{V a,b;float w;int layers;}; vector<Sprig> sprigs;
 for(int j=0;j<mainCount;j++){
  float a=2*PI*(j+rr(.04f,.93f))/mainCount;float radi=rr(585,820);V d=dir(a);V end=center+V{d.x*radi*aspectX,d.y*radi*aspectY};V org=center+V{rr(-110,110),rr(-70,120)};sprigs.push_back({org,end,rr(4,7),7});
  for(int m=0;m<3;m++){
   float t=(m*.20f+.27f)+rr(-.045f,.045f);V off=org+(end-org)*t;float side=(m%2==0?1:-1);float ang=a+side*rr(.55f,1.10f);float step=rr(240,390)*(1-.18f*m);V tip=off+V{cosf(ang)*step*aspectX,sinf(ang)*step*aspectY};
   // Clamp endpoints into the defined irregular silhouette.
   V delta=tip-center;float ell=sqrtf((delta.x/(850*aspectX))*(delta.x/(850*aspectX))+(delta.y/(850*aspectY))*(delta.y/(850*aspectY)));if(ell>1)tip=center+delta*(1/ell);
   sprigs.push_back({off,tip,rr(2.4f,4.0f),4});
  }
 }
 for(auto sp:sprigs)line(tx,ty,sp.a,sp.b,sp.w,{91,91,46});
 // Leaves grow primarily in alternating pairs along twigs; randomized orientation and occasional secondary leaf clusters.
 for(auto sp:sprigs){V v=sp.b-sp.a;float ang=atan2f(v.y,v.x);float distance=norm(v);int pairs=max(2,(int)(distance/(sp.layers==7?78:60)));
  for(int l=0;l<pairs;l++)for(int side:{-1,1}){
    float t=.15f+.81f*(l+.33f+rr(-.18f,.18f))/pairs;V p=sp.a+v*t+perp(dir(ang))*rr(-5,5);float la=ang+side*rr(.53f,1.38f);float lev=rr(72,137)*(1-.19f*t);float lw=lev*rr(.47f,.66f);
    if(norm(p-center)>840&&kind!=1)lev*=.87f;leaf(tx,ty,p,la,lev,lw,kind);
    if(R()<.25f)leaf(tx,ty,p+dir(la)*rr(18,36),la+rr(-.85f,.85f),lev*.65f,lw*.73f,kind);
  }
  leaf(tx,ty,sp.b,ang+rr(-.3f,.3f),rr(57,95),rr(30,48),kind);
 }
}
uint32_t mixhash(uint32_t x){x^=x>>16; x*=0x7feb352dU; x^=x>>15; x*=0x846ca68bU; return x^(x>>16);}
float value(int x,int y,int seed){return ((mixhash(x*0x85ebca6bU ^ y*0xc2b2ae35U ^ seed)&0xffffff)/8388607.5f)-1;}
float noise(float x,float y,float gx,float gy,int seed){x/=gx;y/=gy;int ix=floorf(x),iy=floorf(y);float tx=x-ix,ty=y-iy;tx=tx*tx*(3-2*tx);ty=ty*ty*(3-2*ty);return (value(ix,iy,seed)*(1-tx)+value(ix+1,iy,seed)*tx)*(1-ty)+(value(ix,iy+1,seed)*(1-tx)+value(ix+1,iy+1,seed)*tx)*ty;}
void bark(){
 for(int y=0;y<S;y++)for(int x=0;x<S;x++){
  bool birch=x<S/2;int xx=x%(S/2);float n=noise(xx,y,12,105,1)*18+noise(xx,y,3,36,2)*10+noise(xx,y,40,360,3)*10+value(xx,y,98)*4;
  float b=birch?188:106;float d=birch?8:12;size_t i=((size_t)(y+S)*W+x+S)*4;image[i]=u8(b+n+d);image[i+1]=u8(b+n);image[i+2]=u8(b+n-(birch?14:22));image[i+3]=255;
 }
 // Distinct birch horizontal lenticels and dark scars, scattered and not directional shading.
 for(int i=0;i<2200;i++){int x=rr(8,1016),y=rr(8,2040);float w=rr(7,85),h=rr(.7f,4.8f);C co{rr(62,115),rr(62,100),rr(48,85)};line(S,S,{(float)x,(float)y},{x+w,y+rr(-2,2)},h,co,.75f);}
 for(int i=0;i<60;i++){float x=rr(20,980),y=rr(25,2020),w=rr(23,110),h=rr(5,18);line(S,S,{x,y},{x+w,y+rr(-3,4)},h,{72,69,55},.90f);}
 // Brown bark thin vertical cracks.
 for(int i=0;i<1300;i++){float x=rr(1040,2035),y=rr(10,2034),h=rr(8,95);line(S,S,{x,y},{x+rr(-4,4),y+h},rr(.7f,2.1f),{58,49,35},.42f);}
}
int main(int argc,char**argv){if(argc!=2)return 2;tile(0,0,0);tile(S,0,1);tile(0,S,2);bark();auto f=fopen(argv[1],"wb");if(!f)return 3;fwrite(image.data(),1,image.size(),f);fclose(f);}
