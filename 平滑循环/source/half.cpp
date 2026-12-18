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
// A pixel on an interpolated 3D pose has a predicted track in each adjacent
// capture. Estimate changes in reflected light along that track. Reject
// screen-space velocities that disagree with either direction at occlusions.
struct V2{
  float x,y;
  inline V2 operator+(V2 o) const{return {x+o.x,y+o.y};}
  inline V2 operator-(V2 o) const{return {x-o.x,y-o.y};}
  inline V2 operator*(float k) const{return {x*k,y*k};}
  inline float d2() const{return x*x+y*y;}
};
struct RGB{
 float x,y,z;
 inline RGB operator+(RGB o) const{return {x+o.x,y+o.y,z+o.z};}
 inline RGB operator-(RGB o) const{return {x-o.x,y-o.y,z-o.z};}
 inline RGB operator*(float k) const{return {x*k,y*k,z*k};}
 inline float d2() const{return (x*x+y*y+z*z)*.33333f;}
};
inline RGB color(const U8 *p){return {float(p[0]),float(p[1]),float(p[2])};}
inline RGB subpixel(const U8 *a,V2 xy){
 float x=clamp(xy.x,0.f,W-1.001f),y=clamp(xy.y,0.f,H-1.001f);
 int ix=int(x),iy=int(y);
 float u=x-ix,v=y-iy;
 const U8* p=a+3*(iy*W+ix);
 return (color(p)*(1-u)+color(p+3)*u)*(1-v)+(color(p+3*W)*(1-u)+color(p+3*(W+1))*u)*v;
}
inline V2 field(const V2 *a,V2 xy){
 float x=clamp(xy.x*.5f-.25f,0.f,W/2-1.001f),y=clamp(xy.y*.5f-.25f,0.f,H/2-1.001f);
 int ix=int(x),iy=int(y);
 float u=x-ix,v=y-iy;
 const V2* p=a+(iy*W/2+ix);
 return (p[0]*(1-u)+p[1]*u)*(1-v)+(p[W/2]*(1-u)+p[W/2+1]*u)*v;
}
inline bool visible(const Id* ids,V2 p,int id){
 return p.x>=0&&p.y>=0&&p.x<W-1&&p.y<H-1&&ids[int(p.y+.5)*W+int(p.x+.5)]==id;
}
extern "C" void interpolate(const double* C,const double* h,const double* c0,const double* h0,const double* c1,const double* h1,
 const Id *ids,const float *depth,const Id *prev,const Id *next,const U8 *a,const U8 *b,const V2* flow1,const V2* flow2,
 float t,U8* out){
 View cur(C,h),va(c0,h0),vb(c1,h1);
 float s=1-t;
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
   int j=y*W+x,id=ids[j];
   if(!id)continue;
   V3 local=cur.ray(x+.5,y+.5,depth[j],id),aa=va.project(local,id),bb=vb.project(local,id);
   V2 pg={float(aa.x-.5),float(aa.y-.5)},qg={float(bb.x-.5),float(bb.y-.5)};
   V2 predicted=qg-pg, origin=pg*s+qg*t;
   V2 fa=field(flow1,pg),fb=field(flow2,qg);
   V2 fa1=field(flow1,origin-fa*t),fb1=field(flow2,origin+fb*s);
   V2 flow=fa1*s+fb1*t;
   const float uncertainty=(fa1-fb1).d2();
   V2 p=pg,q=qg;
   RGB l=subpixel(a,p),r=subpixel(b,q);
   float err=(l-r).d2();
   auto regular=[](float z){return 35.f*z/(z+3.f);};
   auto cost=[&](V2 v,float d){
       float fg=regular((v-predicted).d2());
       float photo=600.f*d/(d+600.f);
       float valid=regular((v-fa1).d2())*s+regular((v-fb1).d2())*t;
       return photo+valid+fg*(.33f+.53f*uncertainty/(uncertainty+10.f));
   };
   float best=cost(predicted,err);
   auto test=[&](V2 v){
     V2 xx=origin-v*t,yy=origin+v*s;
     RGB ll=subpixel(a,xx),rr=subpixel(b,yy);
     float ee=(ll-rr).d2(),cc=cost(v,ee);
     if(cc<best){best=cc;p=xx;q=yy;l=ll;r=rr;err=ee;}
   };
   if ((flow-predicted).d2()>.012f || err>8.f)test(flow);
   if(uncertainty>.40f || err>65.f){test(fa1);test(fb1);}
   float blend=t;
   if(err>145.f){
     const bool hit1=visible(prev,p,id),hit2=visible(next,q,id);
     float wa=s, wb=t;
     if(hit1!=hit2){ if(hit1)wb*=.09f;else wa*=.09f; }
     else{
       V2 ab=field(flow1,p),ba=field(flow2,q);
       float ca=(ab-field(flow2,p+ab)).d2(),cb=(ba-field(flow1,q-ba)).d2();
       wa/=2+min(ca,100.f);wb/=2+min(cb,100.f);
     }
     float strength=(err-145.f)/(err+370.f);
     blend=t+strength*(wb/(wa+wb)-t);
   }
   RGB f=l*(1-blend)+r*blend;
   out[j*3]=U8(f.x+.5f);out[j*3+1]=U8(f.y+.5f);out[j*3+2]=U8(f.z+.5f);
 }
}
