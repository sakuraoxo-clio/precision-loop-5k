#include <cmath>
#include <algorithm>
using namespace std;
struct Vertex{double u,v,r;};
extern "C" void draw(int w,int h,int n,const Vertex* vs,const int* tr,float* range,unsigned short* mat){
 for(int i=0;i<n;i++,tr+=4){
   auto a=vs[tr[0]], b=vs[tr[1]], c=vs[tr[2]];
   if(a.v>b.v)swap(a,b);
   if(b.v>c.v)swap(b,c);
   if(a.v>b.v)swap(a,b);
   int y0=max(0,(int)ceil(a.v-.5)),y1=min(h,(int)ceil(c.v-.5));
   if(y1<=y0)continue;
   double den=(b.u-a.u)*(c.v-a.v)-(b.v-a.v)*(c.u-a.u);
   if(abs(den)<1e-10)continue;
   double dx=((b.r-a.r)*(c.v-a.v)-(b.v-a.v)*(c.r-a.r))/den;
   double dy=((b.u-a.u)*(c.r-a.r)-(b.r-a.r)*(c.u-a.u))/den;
   for(int y=y0;y<y1;y++){
    double Y=y+.5;
    double u=a.u+(c.u-a.u)*((Y-a.v)/(c.v-a.v));
    double v=(Y<b.v)?a.u+(b.u-a.u)*((Y-a.v)/(b.v-a.v)):b.u+(c.u-b.u)*((Y-b.v)/(c.v-b.v));
    if(v<u)swap(u,v);
    int x0=max(0,(int)ceil(u-.5)),x1=min(w,(int)ceil(v-.5));
    float d=a.r+dy*(Y-a.v)+dx*(x0+.5-a.u);
    for(int x=x0;x<x1;x++){
     auto j=y*w+x;
     float z=d+float(dx)*(x-x0);
     if(z>range[j]){range[j]=z;mat[j]=tr[3];}
    }
   }
 }
}
constexpr int W=2560,H=1440;
extern "C" void bounds(const unsigned short* ids,int* boxes){
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
   int* b=boxes+4*ids[y*W+x];b[0]=min(b[0],x);b[1]=min(b[1],y);b[2]=max(b[2],x);b[3]=max(b[3],y);
 }
}
using U8 = unsigned char;
using Id = unsigned short;
struct V3 { double x,y,z; };
struct View{
 double ca,sa,ce,se,f,dist,u,v;
 const double* height;
 View(const double* p,const double* heights){
  ca=cos(p[0]);sa=sin(p[0]);ce=cos(p[1]);se=sin(p[1]);f=p[2];dist=f/p[3];u=p[4]-1280;v=p[5]-720;height=heights;
 }
 inline V3 ray(double X,double Y,float rho,int id) const {
  double z=f/rho, dz=z-dist;
  double x=((X-1280)*z-u*dist)/f,y=((720-Y)*z+v*dist)/f;
  double b=dz*ce+y*se;
  return {ca*x+sa*b,sa*x-ca*b,y*ce-dz*se-height[id]};
 }
 inline V3 project(V3 a,int id) const {
  double z=a.z+height[id],b=a.x*sa-a.y*ca,d=b*ce-z*se;
  return {1280+(f*(a.x*ca+a.y*sa)+u*dist)/(dist+d),720-(f*(b*se+z*ce)-v*dist)/(dist+d),d};
 }
};
extern "C" void assemble(const double* c0,const double* h0, const Id* ids,const float* rho,const U8* img,const float* buf,const int* regions,U8* atlas,int width){
 View src(c0,h0);
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  int j=y*W+x,id=ids[j];
  if(!id)continue;
  auto *p=atlas+4*((y+regions[id*6+1])*width+x+regions[id*6]);
  for(int k=0;k<3;k++)p[k]=round((img[j*3+k]+buf[j*4+k])/(1+buf[j*4+3]));
  p[3]=clamp((int)round((src.f/rho[j]-src.dist+2400.)*(255./6500.)),1,255);
 }
}
extern "C" void pad(U8* image,int w,int h){
 for(int it=0;it<3;it++){
  for(int y=1;y<h-1;++y)for(int x=1;x<w-1;++x){
   auto* p=image+4*(y*w+x);
   if(p[3]>0)continue;
   for(int j:{-w,-1,1,w}){
    auto* q=p+4*j;
    if(q[3]>0 && q[3]<250){p[0]=q[0];p[1]=q[1];p[2]=q[2];p[3]=255;break;}
   }
  }
  for(int y=1;y<h-1;++y)for(int x=1;x<w-1;++x){
   auto* p=image+4*(y*w+x);
   if(p[3]!=255)continue;
   // reserve 250..255 for one-pass dilation, using a separate depth scan below
   for(int j:{-w,-1,1,w}){
    auto* q=p+4*j;
    if(q[3]>0 && q[3]<250 && p[0]==q[0] && p[1]==q[1] && p[2]==q[2]){p[3]=q[3];break;}
   }
  }
 }
}
// Recover a camera sample for each visible texel of a component.
extern "C" void lookup(const Id *ids,const int *offsets,const U8 *atlas,int width,U8 *rgb){
 for (int y=0;y<H;y++)for(int x=0;x<W;x++){
  const int j=y*W+x, id=ids[j]; if(!id)continue;
  const int *r=offsets+6*id;
  const auto *p=atlas+4*((y+r[1])*width+(x+r[0]));
  for(int c=0;c<3;c++)rgb[3*j+c]=p[c];
 }
}
// Short, bidirectional surface tracks. Flow is in 1/256 pixels on a 1280 grid.
struct V {
 float x,y;
 V operator+(V t)const{return {x+t.x,y+t.y};}
 V operator-(V t)const{return {x-t.x,y-t.y};}
 V operator*(float k)const{return {x*k,y*k};}
 float length2()const{return x*x+y*y;}
};
struct Q{short x,y;};
constexpr int FW=W/2,FH=H/2,GW=W/4,GH=H/4;
inline V unpack(Q q){return {q.x/256.f,q.y/256.f};}
inline V field(const Q* a,V p){
 float x=clamp(p.x,0.f,FW-1.0002f),y=clamp(p.y,0.f,FH-1.0002f);
 int X=int(x),Y=int(y);float u=x-X,v=y-Y;
 a+=Y*FW+X;
 return (unpack(a[0])*(1-u)+unpack(a[1])*u)*(1-v)+(unpack(a[FW])*(1-u)+unpack(a[FW+1])*u)*v;
}
extern "C" void trace(const Q** pos,const Q** neg,const Q** check1,const Q** check2,float* data,int N){
 float taps[20],soft[20];
 float a=1,b=1;
 for(int k=0;k<N;k++){
  float d=(k+1)*(k+1);
  taps[k]=expf(-d/(2*3.05f*3.05f));soft[k]=expf(-d/(2*1.45f*1.45f));
  a+=2*taps[k];b+=2*soft[k];
 }
 for(int k=0;k<N;k++){taps[k]/=a;soft[k]/=b;}
 for(int y=0;y<GH;y++)for(int x=0;x<GW;x++){
  V p{2*x+.5f,2*y+.5f},q=p,r=p,delta{},vs{},jitter{};
  float w=0,conf=1,coverage=0;
  for(int k=0;k<N;k++){
    V f=field(pos[k],q),g=field(neg[k],r);q=q+f;r=r+g;
    V ef=field(check1[k],q)+f,eg=field(check2[k],r)+g;
    float err=ef.length2()+eg.length2();
    conf*=1.f/(1.f+err*.32f);
    V z=q-p+(r-p);
    float curv=z.length2()/((k+1)*(k+1));
    float ok=conf*min(1.f,3.7f/sqrtf(.0001f+curv));
    coverage+=ok*2.f*taps[k];
    if(k<4){float v=(k==0?1.5f:taps[k])*max(conf,.04f);vs=vs+(q-r)*(v/(k+1));w+=v;}
    delta=delta+z*(2.f*taps[k]*ok);
    jitter=jitter+z*(2.f*soft[k]*ok);
    if(conf<.001f && k>2)break;
  }
  vs=vs*(1.f/w);
  float rx=fabsf(p.x-640.f)/640.f,ry=fabsf(p.y-360.f)/360.f;
  float edge=clamp((sqrtf(rx*rx+ry*ry)-.19f)/.52f,0.f,1.f);
  edge=edge*edge*(3-2*edge);
  float cut=.12f+.88f*edge;
  V adj=delta*cut+jitter*(1-cut);
  float limit=2.25f+8.0f*edge;
  adj=adj*(1.f/sqrtf(1.f+adj.length2()/(limit*limit)));
  float *dst=data+(y*GW+x)*5;
  dst[0]=adj.x;dst[1]=adj.y;dst[2]=vs.x;dst[3]=vs.y;dst[4]=coverage;
 }
}
struct RGB{
 float x,y,z;
 RGB operator+(RGB t)const{return {x+t.x,y+t.y,z+t.z};}
 RGB operator-(RGB t)const{return {x-t.x,y-t.y,z-t.z};}
 RGB operator*(float k)const{return {x*k,y*k,z*k};}
 RGB sq()const{return {x*x,y*y,z*z};}
 RGB root()const{return {sqrtf(x),sqrtf(y),sqrtf(z)};}
};
inline RGB read3(const U8* p){return {float(p[0]),float(p[1]),float(p[2])};}
inline RGB line(const U8* a,V p){
 float x=clamp(p.x,0.f,W-1.0005f),y=clamp(p.y,0.f,H-1.0005f);
 int X=int(x),Y=int(y);float u=x-X,v=y-Y;
 a+=3*(Y*W+X);
 return (read3(a)*(1-u)+read3(a+3)*u)*(1-v)+(read3(a+3*W)*(1-u)+read3(a+3*(W+1))*u)*v;
}
inline RGB cubic(RGB a,RGB b,RGB c,RGB d,float t){
 return b+((c-a)+((a*2-b*5+c*4-d)+(b*3-c*3+d-a)*t)*t)*(.5f*t);
}
inline RGB row(const U8* a,float x){return cubic(read3(a-3),read3(a),read3(a+3),read3(a+6),x);}
inline RGB sharp(const U8* a,V p){
 if(p.x<1||p.x>=W-2||p.y<1||p.y>=H-2)return line(a,p);
 int X=int(p.x),Y=int(p.y);float u=p.x-X,v=p.y-Y;
 a+=3*(Y*W+X);
 return cubic(row(a-3*W,u),row(a,u),row(a+3*W,u),row(a+6*W,u),v);
}
struct Move{
 V shift,velocity;
 Move operator*(float f) const{return {shift*f,velocity*f};}
 Move operator+(Move t)const{return {shift+t.shift,velocity+t.velocity};}
};
inline Move filt(const Move* a,V p){
 float x=clamp((p.x-1.5f)*.25f,0.f,GW-1.0002f),y=clamp((p.y-1.5f)*.25f,0.f,GH-1.0002f);
 int X=int(x),Y=int(y);float u=x-X,v=y-Y;
 a+=Y*GW+X;
 return (a[0]*(1-u)+a[1]*u)*(1-v)+(a[GW]*(1-u)+a[GW+1]*u)*v;
}
inline void save(U8* out,RGB a){
 out[0]=U8(clamp(a.x+.5f,0.f,255.f));out[1]=U8(clamp(a.y+.5f,0.f,255.f));out[2]=U8(clamp(a.z+.5f,0.f,255.f));
}
// Integrate the shutter along each tracked surface. Hold the ruby core sharp.
extern "C" void expose(const U8* image,const Move *course,U8* out,float strength){
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
   int i=y*W+x;
   V p{float(x),float(y)};
   Move a=filt(course,p);V o=p-a.shift;
   a=filt(course,o);o=p-a.shift;
   float sp=sqrtf(a.velocity.length2());
   float rx=fabsf((p.x-1280.f)/1280.f),ry=fabsf((p.y-720.f)/720.f);
   float r=clamp((sqrtf(rx*rx+ry*ry)-.28f)/.60f,0.f,1.f);
   float span=strength*(.28f+.72f*r*r*(3-2*r))*max(0.f,sp-2.1f);
   RGB result=sharp(image,o);
   if(span>.5f){
     int taps=min(13,1+int(span*.55f));V dir=a.velocity*(span/(sp*(2*taps+1)));
     RGB avg=result.sq();float total=1;
     for(int j=1;j<=taps;j++){
       V inc=dir*float(j);float w=1.f-.31f*j*j/(taps*taps);
       avg=avg+(line(image,o+inc).sq()+line(image,o-inc).sq())*w;
       total+=2*w;
     }
     float k=clamp((span-.5f)*.72f,0.f,1.f);
     result=result*(1-k)+(avg*(1.f/total)).root()*k;
   }
   save(out+i*3,result);
 }
}
