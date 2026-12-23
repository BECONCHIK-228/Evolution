// Tiny offline rasterizer for inspecting the real PE01 mesh before a Unity import.
// clang++ -std=c++17 -O3 preview.cpp -o preview
// preview district.bytes x height z yaw pitch width > view.ppm
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <stdexcept>
#include <vector>
using namespace std;
struct Vertex {float x,y,z; uint8_t r,g,b,kind; float u,v;};
static_assert(sizeof(Vertex)==24);
struct Screen {double x,y,z,u,v;};
using Pixel=array<unsigned char,3>;
static float fract(float f){return f-floor(f);}
static float smooth(float lo,float hi,float d){float v=clamp((d-lo)/(hi-lo),0.f,1.f);return v*v*(3-2*v);}
int main(int argc,char** argv){
    if(argc!=8) return 1;
    const float x=atof(argv[2]),y=atof(argv[3]),z=atof(argv[4]);
    const float yaw=atof(argv[5])*.0174532925f, pitch=atof(argv[6])*.0174532925f;
    const float sn=sin(yaw),cs=cos(yaw),up=sin(pitch),fw=cos(pitch);
    const int w=atoi(argv[7]),h=int(w*9/16);
    const float lens=w*.76;
    vector<float> depth(w*h);
    constexpr Pixel haze={194,214,220};
    vector<Pixel> canvas(w*h,haze);
    ifstream input(argv[1],ios::binary);
    input.exceptions(ios::failbit | ios::badbit);
    auto integer=[&](){int i;input.read((char*)&i,4);return i;};
    if(integer()!=0x31304550||integer()!=300) return 2;
    int count=integer();
    auto draw=[&](Screen a,Screen b,Screen c,const Vertex& v){
        for(auto p:{&a,&b,&c}){
            p->z=1/p->z; p->x=w*.5f+p->x*p->z*lens; p->y=h*.5f-p->y*p->z*lens;
            p->u*=p->z;p->v*=p->z;
        }
        int x0=max(0,(int)floor(min({a.x,b.x,c.x}))),x1=min(w-1,(int)ceil(max({a.x,b.x,c.x})));
        int y0=max(0,(int)floor(min({a.y,b.y,c.y}))),y1=min(h-1,(int)ceil(max({a.y,b.y,c.y})));
        double det=(b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y);
        if(x0>x1 || y0>y1 || abs(det)<.01f)return;
        for(int j=y0;j<=y1;++j) for(int i=x0;i<=x1;++i){
            double s=((b.y-c.y)*(i-c.x)+(c.x-b.x)*(j-c.y))/det;
            double t=((c.y-a.y)*(i-c.x)+(a.x-c.x)*(j-c.y))/det;
            double q=1-s-t;
            if(min({s,t,q})<-.00001f)continue;
            int k=j*w+i;
            float dz=a.z*s+b.z*t+c.z*q;
            if(dz<depth[k]||dz<=1.f/930)continue;
            depth[k]=dz;
            float d=1/dz;
            float rgb[]={(float)v.r,(float)v.g,(float)v.b};
            if(v.kind==8){
                float u=(a.u*s+b.u*t+c.u*q)*d, r=(a.v*s+b.v*t+c.v*q)*d;
                float ux=fract(u),ry=fract(r);
                float random=fract(sin(floor(u)*12.99f+floor(r)*48.334f)*4375.55f);
                float blend=smooth(130,380,d);
                for(int l=0;l<3;l++){
                    float color=rgb[l];
                    if(abs(ux-.5)<.225f && abs(ry-.55)<.24f)
                        color=(abs(ux-.5)<.015f||abs(ry-.64)<.016f)?218:(44+17*l+random*100);
                    if(min(ux,ry)<.018f)color*=.87f;
                    rgb[l]=color*(1-blend)+rgb[l]*.89f*blend;
                }
            }
            if(v.kind==2)for(auto& channel:rgb)channel+=6*sin(.07*i+1.6*j)+4*cos(j*.57);
            float fog=smooth(90,865,d);
            for(int l=0;l<3;l++)canvas[k][l]=uint8_t(clamp(rgb[l]*(1-fog)+haze[l]*fog,0.f,255.f));
        }
    };
    for(int sector=0;sector<count;sector++){
        integer();integer();integer();
        int nv=integer(),ni=integer();
        vector<Vertex> verts(nv);
        input.read((char*)verts.data(),nv*sizeof(Vertex));
        vector<Screen> view(nv);
        for(int i=0;i<nv;i++){
            const auto& v=verts[i];float f=(v.x-x)*sn+(v.z-z)*cs;
            view[i]={(v.x-x)*cs-(v.z-z)*sn,(v.y-y)*fw+f*up,f*fw-(v.y-y)*up,v.u,v.v};
        }
        for(int i=0;i<ni;i+=3){
            int ia=integer(),ib=integer(),ic=integer();
            Screen tri[]={view.at(ia),view.at(ib),view.at(ic)},out[5];
            int n=0;
            for(int a=0;a<3;++a){
                auto A=tri[a],B=tri[(a+1)%3];
                if(A.z>=.1f)out[n++]=A;
                if((A.z>=.1f)!=(B.z>=.1f)){
                    double t=(.1f-A.z)/(B.z-A.z);
                    out[n++]={A.x+(B.x-A.x)*t,A.y+(B.y-A.y)*t,.1f,A.u+(B.u-A.u)*t,A.v+(B.v-A.v)*t};
                }
            }
            for(int a=2;a<n;++a)draw(out[0],out[a-1],out[a],verts[ia]);
        }
    }
    printf("P6\n%d %d\n255\n",w,h);
    fwrite(canvas.data(),3,canvas.size(),stdout);
}
