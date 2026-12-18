"""Per-object radiance maps for the reference camera. All distances use the same XYZ basis as profiles.json.
Every texel is indexed by its part and depth. Occluded views are rejected before interpolation.
Python 3 + NumPy + OpenCV. Compile raster.cpp (C++17) into the scratch directory first."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,sys,os,ctypes,math
import cv2,numpy as np
src=Path(__file__).resolve().parent
root=src.parent
cache=root/'.work'; tex=root/'校准材质';tex.mkdir(exist_ok=True);cache.mkdir(exist_ok=True)
cv2.setNumThreads(1)
def pt(a):return ctypes.c_void_p(a.ctypes.data)
lib=ctypes.CDLL(str(cache/'raster.dylib'))
def load(n):return json.load(open(src/n))
P=load('profiles.json')
A=load('animation.json')
C=np.ascontiguousarray(A['camera'],dtype='d')
H=np.ascontiguousarray(np.array([np.zeros(150)]+[A['height'][n] for n in P]).T,dtype='d')
names=['void']+list(P);N=len(names)
keys=list(range(148))
W,T=2560,1440
def mesh():
 vs=[];tri=[]
 for id,(n,p) in enumerate(P.items(),1):
  xy=np.array(p['xy']);offset=np.array(p['roundover'])
  base=sum(len(s) for s in vs);nv=len(xy);d=p['depth'];seg=5
  for j in range(seg+1):
   angle=math.pi*.5*j/seg
   v=xy+offset[:,:2]*(1-math.sin(angle))
   vs.append(np.column_stack([v,(math.cos(angle)-1)*offset[:,2],np.full(nv,id)]))
  vs.append(np.column_stack([xy,np.full(nv,-d),np.full(nv,id)]))
  tri.extend([(a+base,b+base,c+base,id) for a,b,c in p['crown']])
  start=0
  for end in p['ends']:
   for i in range(start,end):
    j=i+1 if i+1<end else start
    for layer in range(seg+1):
     a=base+layer*nv+i;b=base+layer*nv+j
     tri.extend([(a,b,a+nv,id),(b,b+nv,a+nv,id)])
   start=end
 return np.concatenate(vs),np.array(tri,'i')
VS,TR=mesh()
X,Y,Z,I=VS.T;I=I.astype('i')
def draw(i,scale=1):
 a,e,f,k,u,v=C[i]
 z=Z+H[i,I]
 q=X*np.sin(a)-Y*np.cos(a);p=X*np.cos(a)+Y*np.sin(a)
 d=f/k+q*np.cos(e)-z*np.sin(e)
 uv=np.column_stack([(1280+(f*p+(u-1280)*f/k)/d)*scale,(720+(-f*(q*np.sin(e)+z*np.cos(e))+(v-720)*f/k)/d)*scale,f/d])
 rid=np.zeros((T*scale,W*scale),np.uint16);depth=np.zeros((T*scale,W*scale),'f')
 lib.draw(W*scale,T*scale,len(TR),pt(uv),pt(TR),pt(depth),pt(rid))
 return rid,depth
def bounds(idmap):
 out=np.zeros((N,4),'i');out[:,0]=W;out[:,1]=T
 lib.bounds(pt(idmap),pt(out))
 return out
def coord(t):return max(0,min(147,t))
def pack(bounds,side=4096,padding=10):
 # skyline packing of visible regions. Independent regions are padded so bilinear filtering never crosses parts.
 top=np.zeros(side,dtype='i');shift=np.full((N,6),-20000,'i')
 items=sorted([(i,int(x),int(y),int(r-x+1),int(b-y+1)) for i,(x,y,r,b) in enumerate(bounds) if i>0 and x<=r],key=lambda item:-item[4])
 for i,x,y,w,h in items:
  wide=w+2*padding
  maxh=cv2.dilate(top[None,:].astype('f'),np.ones((1,wide),'B'),anchor=(0,0))[0,:1+side-wide]
  l=int(maxh.argmin());t=int(maxh[l])
  top[l:l+wide]=t+h+2*padding
  shift[i]=[l+padding-x,t+padding-y,x,y,w,h]
 return shift,top.max()
def layout(i):
 ids,depth=draw(i)
 return pack(bounds(ids))
def create_plan():
 with ThreadPoolExecutor(max_workers=6) as ex: r=list(ex.map(layout,keys))
 h=int(max(t[1] for t in r)+63)//64*64
 plan={'width':4096,'height':h,'indices':keys,'names':names,'maps':[v[0].tolist() for v in r]}
 json.dump(plan,open(src/'atlas.json','w'),separators=(',',':'))
 print('Texture records:',len(keys),'size',4096,h)
if __name__=='__main__' and 'plan' in sys.argv:create_plan()
def ref(i):
 return cv2.imread(str(cache/'ref'/('%03d.png'%i)))
def view(i):return (pt(C[i]),pt(H[i]))
def bake(index):
 plan=load('atlas.json');i=keys[index];sid=plan['width'];hei=plan['height']
 buf=np.zeros((T,W,4),'f')
 ids,depth=draw(i)
 rgb=ref(i)
 for t in [-3,-2,-1,1,2,3]:
  if i+t<0 or i+t>147:continue
  target=ref(i+t);other,od=draw(i+t)
  lib.gather(pt(C[i]),pt(C[i+t]),pt(H[i]),pt(H[i+t]),pt(ids),pt(depth),pt(other),pt(od),pt(rgb),pt(target),pt(buf),ctypes.c_float({1:.66,2:.435,3:.27}[abs(t)] * (.35 if i<19 else 1.)))
 regions=np.array(plan['maps'][index],'i');atlas=np.zeros((hei,sid,4),'B')
 lib.assemble(*view(i),pt(ids),pt(depth),pt(rgb),pt(buf),pt(regions),pt(atlas),sid)
 lib.pad(pt(atlas),sid,hei)
 path=tex/('Surface_%04d.png'%(index+1))
 if not cv2.imwrite(str(path),atlas,[cv2.IMWRITE_PNG_COMPRESSION,3]):raise IOError(str(path))
 return (i,path.stat().st_size)
if __name__=='__main__' and 'bake' in sys.argv:
 with ThreadPoolExecutor(max_workers=6) as ex:
  for res in ex.map(bake,range(len(keys))):print(*res,flush=True)
