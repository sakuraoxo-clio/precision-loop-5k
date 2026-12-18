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
extern "C" void gather(const double* c0,const double* c1,const double* h0,const double* h1, const Id* ids,const float* rho,const Id* other,const float* depth,const U8* image0,const U8* image1,float* buf,float strength){
 View src(c0,h0),dst(c1,h1);
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  int j=y*W+x,id=ids[j];
  if(!id)continue;
  V3 loc=src.ray(x+.5,y+.5,rho[j],id),ref=dst.project(loc,id);
  double ax=ref.x-.5,ay=ref.y-.5;
  if(ax<0||ax>=W-1||ay<0||ay>=H-1)continue;
  int x0=int(ax),y0=int(ay),m=y0*W+x0;
  int nearest=int(ref.x)+int(ref.y)*W;
  if(other[nearest]!=id || std::abs((dst.dist+ref.z)*depth[nearest]-dst.f)>22)continue;
  float fx=ax-x0,fy=ay-y0;
  float col[3],diff=0;
  for(int k=0;k<3;k++){
   const auto *p=image1+m*3+k;
   col[k]= (p[0]*(1-fx)+p[3]*fx)*(1-fy) + (p[3*W]*(1-fx)+p[3*(W+1)]*fx)*fy;
   float v=col[k]-image0[3*j+k];
   diff+=v*v;
  }
  float weight=strength*900/(900+diff);
  for(int k=0;k<3;k++)buf[4*j+k]+=weight*col[k];
  buf[4*j+3]+=weight;
 }
}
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
