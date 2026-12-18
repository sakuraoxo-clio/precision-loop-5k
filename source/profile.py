"""Reconstructed plan profiles, in a common manufacturing grid (450 per pitch).
Positive x runs up-right in frame, positive y down-right. All movable inserts have clearance.
Run with Python + shapely, numpy, mapbox-earcut to regenerate the mesh source."""
from pathlib import Path
import math,json
import numpy as np
from shapely.geometry import Point,box,Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.affinity import translate,rotate,scale
import mapbox_earcut
src=Path(__file__).resolve().parent
def u(*args):return unary_union(args)
def shift(g,x,y,a=0):return translate(rotate(g,a,origin=(0,0)),x,y)
def circ(x,y,r):return Point(x,y).buffer(r,resolution=32)
def rect(x,y,w,h,r=0):
 r=min(r,w/2-.001,h/2-.001)
 return box(x-w/2+r,y-h/2+r,x+w/2-r,y+h/2-r).buffer(r,resolution=14)
def soft(g,r):return g.buffer(-r,join_style=2).buffer(r,resolution=12)
def roundin(g,r):return g.buffer(r,join_style=2).buffer(-r,resolution=10)
def fillet(g,r):return roundin(soft(g,r),r)
def mir(pts):return Polygon(pts+[(-x,y) for x,y in reversed(pts)])
def vflip(g):return scale(g,1,-1,origin=(0,0))
def small():
 # socket in a horizontal edge, extending down from the seam
 return fillet(mir([(49,-18),(49,49),(117,49),(117,65),(38,142)]),10)
def big():
 a=mir([(98,-20),(98,113),(171,113),(171,50),(199,50),(243,94),(243,178),(130,301)])
 # large radii at the corners where the flanks meet the base
 b=soft(mir([(175,52),(243,52),(243,176),(117,301)]),64)
 return fillet(u(b,box(-98,-22,98,113),rect(0,154,347,86,12)),12)
def corner():
 return box(-76,-76,76,76).intersection(rect(-36,-36,224,224,78)).buffer(-9).buffer(9)
def bolt():
 return fillet(u(small(),vflip(small())),5).buffer(-2.6)
def widebolt():return fillet(u(big(),vflip(big())),5).buffer(-3)
def diamond():
 return soft(mir([(46,-140),(136,-54),(136,54),(46,140)]),7)
def glass():
 # contour outside corner is a quarter circle, the four notches have a flat root
 a=rect(0,0,569,569,90)
 for j in range(4):a-=shift(mir([(102,312),(102,284.5),(30,221)]),0,0,j*90)
 return shift(fillet(a,5),0,0,45)
def Iplug():
 # semicircular ends of the flanges
 a=rect(0,0,345,345,68)
 a=a-u(rect(0,-158,208,178,4),rect(0,158,208,178,4))
 return fillet(a,4)
def gear():
 teeth=[shift(rect(249,0,94,49,16),0,0,15+i*30) for i in range(12)]
 return fillet(u(circ(0,0,219),*teeth),6)
P=[]
def add(n,mat,g,t,group=1,d=2600,b=5):
 if g.is_empty: raise Exception(n)
 P.append((n,mat,g,t,group,d,b))
def plate(n,mat,g,t,b=5):add(n,mat,g,t,1,2600,b)
def ins(n,mat,g,t,b=4,d=2150):add(n,mat,g,t,2,d,b)
def cut(g,gap=2.6):return g.buffer(gap)
def sq(x,y):return rect(x,y,898,898,23)
def pocket(x,y,s,t):
 g=scale(corner(),s,t,origin=(0,0))
 return translate(g,x+s*342,y+t*342)
def pockets(x,y):return u(*(pocket(x,y,s,t) for s in [-1,1] for t in [-1,1]))
def opening(x,y,a=0):return shift(big(),x,y,a)
def notch(x,y,a=0):return shift(small(),x,y,a)
def cylinder(x,y):return circ(x,y,83)
ruby=glass()
pin1=shift(diamond(),450,-225)
pin2=shift(diamond(),450,225)
a1=shift(bolt(),-450,-225,90)
a2=shift(bolt(),-450,225,90)
ter=shift(widebolt(),450,-900,90)
pink=shift(widebolt(),0,-1350)
jade=shift(Iplug(),1350,-900)
blue=shift(Iplug(),1350,0)
bar=rect(900,-1350,116,886,58)
orange=shift(widebolt(),1350,-1800,90).intersection(box(900,-2110,1480,-1450))
wheel=shift(gear(),2250,-900)
hub=shift(circ(0,0,120)-u(circ(-110,0,22),circ(110,0,22)),2250,-900,0)
tube=shift(bolt(),-1125,900)
ivory=shift(bolt(),-675,900)
# full cap and mating negative profiles
core=sq(0,0)-u(cut(ruby,1.6),cut(pin1),cut(pin2),cut(a1),cut(a2),*[circ(i,j,38) for i in [-225,225] for j in [-225,225]],
 *[notch(i,-450) for i in [-225,225]],*[notch(i,450,180) for i in [-225,225]])
plate('C0','alu_copper',core,'01  中心 · 喷砂银框',3.5)
ins('glass','glass_red',ruby,'02  琥珀红 · 透光芯',1.65,1160)
ins('hexA','wine',pin1,'03  钛棕 · 后锁块',3)
ins('hexB','wine',pin2,'04  钛棕 · 前锁块',3)
ins('plugA','chrome',a1,'05  镜面铬 · 滑键',3)
ins('plugB','khaki',a2,'06  蛇纹石 · 滑键',5)
left=sq(-900,0)-u(cylinder(-900,0),opening(-900,-450),opening(-900,450,180),opening(-1350,0,-90),
  cut(a1),cut(a2),pocket(-900,0,-1,-1),pocket(-900,0,-1,1))
plate('L','lime',left,'07  青柠 · 微粒树脂',10)
white=sq(900,0)-u(circ(900,0,56),opening(900,-450),opening(900,450,180),opening(1350,0,90),
 cut(pin1),cut(pin2),pocket(900,0,1,-1),pocket(900,0,1,1))
plate('W','wax_white',white,'08  象牙 · 多孔陶瓷',13)
ins('blue','blue_plastic',blue,'09  钴蓝 · 工字键',7)
darkarm=u(shift(widebolt(),-1350,0,90),rect(-1780,0,840,184,22))
ins('dk','glass_blue',darkarm,'10  靛蓝 · 玻璃横键',2.6,1700)
# rear pair of horizontal and vertical double extrusions
pl=rect(-450,-900,1798,898,22)-u(cut(ter),cut(pink),opening(-900,-1350),
 opening(-900,-450,180),opening(0,-450,180),opening(-1350,-900,-90),
 pocket(0,-900,1,-1),pocket(0,-900,1,1),pocket(-900,-900,-1,1),pocket(-900,-900,-1,-1))
plate('PL','anod_violet',pl,'11  雾蓝紫 · 阳极氧化横梁',6)
ins('terrazzo','terrazzo',ter,'12  紫晶 · 水磨石键',4)
ins('pink','pink_frost',pink,'13  粉晶 · 磨砂玻璃键',10)
s1=sq(0,-1800)-u(pockets(0,-1800),cylinder(0,-1800),notch(-225,-2250),notch(225,-2250),opening(-450,-1800,-90),
 opening(450,-1800,90),cut(pink))
plate('S1','alu_satin',s1,'14  香槟银 · 后座',6)
g1=rect(900,-1350,898,1798,23)-u(cut(ter),cut(bar,3),opening(900,-2250),opening(450,-1800,-90),opening(900,-450,180),
 opening(1350,-900,90),opening(1350,-1800,90),cylinder(675,-1350),cylinder(1125,-1350),
 *[pocket(900,-1800,s,-1) for s in [-1,1]],*[pocket(900,-900,s,1) for s in [-1,1]])
plate('G1','alu_blast',g1,'15  喷砂铝 · 导光槽底座',4)
ins('slotbar','lime_white',bar,'16  薄荷白 · 导光条',7)
ins('olive','olive_dark',jade,'17  墨绿 · 工字键',4)
ins('red','red_matte',orange,'18  橘红 · 半透树脂键',7)
for j,(x,y) in enumerate([(558,-558),(1242,-558),(558,-2142),(1242,-2142)]):
 ins('cap'+str(j),'cream',pocket(900,-900 if j<2 else -1800,-1 if j%2==0 else 1,1 if j<2 else -1).buffer(-3),'19  黄油白 · 方帽 '+str(j+1),6)
g2=sq(1800,-900)-u(opening(1350,-900,-90),cut(wheel,5),pocket(1800,-900,-1,-1),pocket(1800,-900,-1,1),rect(1800,-900,168,470,84))
plate('G2','alu_satin',g2,'20  拉丝银 · 轮座',4)
ins('gear','gear_violet',wheel-cut(hub,2),'21  玫瑰金 · 齿环',4.5)
ins('reddisc','red_satin',hub,'22  朱砂 · 轴心',5)
plate('CB','concrete',sq(2700,-900)-cut(wheel,7)-pocket(2700,-900,-1,1),'23  花岗岩 · 边柱',5)
plate('G3','alu_dark_tex',sq(1800,0)-u(pockets(1800,0),opening(1350,0,-90),notch(2250,-225,90),notch(2250,225,90)),'24  钛灰 · 细纹板',4)
plate('LV','anod_slate',sq(2700,0)-u(pockets(2700,0),notch(2250,-225,-90),notch(2250,225,-90)),'25  青灰 · 连接座')
ins('slate','slate',shift(bolt(),2250,-225,90),'26  浅灰 · 斑岩键')
og=sq(1800,-1800)-u(opening(1350,-1800,-90),opening(1800,-1350,180),opening(1800,-2250),pockets(1800,-1800),circ(1800,-1800,42))
plate('OG','olive_matte',og,'27  橄榄绿 · 氧化铝底座',5)
for n,m,s,title in [('redcyl','red_satin',-1,'28  柿红 · 后柱'),('teal','teal',1,'29  松石绿 · 后柱')]:
 ins(n,m,pocket(1800,-1800,s,-1).buffer(-5),title,9)
for j,x in enumerate([0,900,1800,2700]):
 g=shift(core,x,-2700,180)
 plate('TD'+str(j),'alu_dark',g,str(30+j)+'  石墨 · 远景型材 '+str(j+1),4)
plate('TL','lime',sq(-900,-1800)-u(pockets(-900,-1800),cylinder(-900,-1800),opening(-900,-1350,180),opening(-450,-1800,90)),'34  绿 · 后侧座')
ins('bluetop','blue_plastic',shift(bolt(),225,-2250),'35  蓝 · 后滑键')
# front
pb=rect(0,675,2698,448,25)-u(opening(-900,450),opening(900,450),pocket(-900,900,-1,-1),pocket(900,900,1,-1),
 cut(tube),cut(ivory),notch(675,900,180),notch(1125,900,180))
plate('PB','anod_violet2',pb,'36  薰衣草紫 · 前横梁',5.5)
ins('tube','glass_violet',tube,'37  紫水晶 · 色散键',2,1820)
ins('plugC','cream_speck',ivory,'38  浅沙色 · 软木键',6)
disc=circ(-450,1350,159)
oval1=rect(0,1350,448,165,82)
oval2=rect(-900,1350,448,165,82)
dp=rect(-450,1350,1798,898,22)-u(cut(disc,6),cut(oval1,5),cut(oval2,5),opening(0,1800,180),opening(-900,1800,180),cut(tube),cut(ivory),
 notch(-225,900),notch(225,900),pocket(0,1350,1,1),pocket(-900,1350,-1,1))
plate('DP','anod_dark',dp,'39  烟紫 · 镶嵌板',5)
ins('disc','irid',disc,'40  虹彩 · 圆钮',5)
ins('oval1','irid',oval1,'41  虹彩 · 右胶囊',5)
ins('oval2','irid',oval2,'42  虹彩 · 左胶囊',5)
ins('glitter','glitter_green',shift(widebolt(),0,1800),'43  绿松 · 闪片树脂',7)
ins('chalk','cream_speck',shift(widebolt(),-900,1800),'44  粉白 · 石灰岩键',5)
plate('SP2','alu_satin',sq(900,1350)-u(opening(450,1350,-90),pockets(900,1350),notch(675,900),notch(1125,900),rect(900,1350,175,460,87),opening(1350,1350,90)),'45  浅银 · 右前底板')
for j,x in enumerate([-900,0,900]):
 plate('BR'+str(j),'alu_blast',sq(x,2250)-u(opening(x,1800),pockets(x,2250),cylinder(x,2250)),str(46+j)+'  浅银 · 近景型材 '+str(j+1))
plate('sideL','stone',sq(-1800,1350)-u(pockets(-1800,1350),opening(-1350,1350,90),opening(-1800,900)),'49  斑岩 · 近景左柱')
plate('sideB','bronze',sq(-1800,0)-u(pockets(-1800,0),opening(-1350,0,90),cut(darkarm),opening(-1800,450,180)),'50  玛瑙 · 条带岩板')
plate('sideC','blue_plastic',sq(-1800,-900)-u(pockets(-1800,-900),opening(-1350,-900,90),opening(-1800,-450,180)),'51  深蓝 · 边柱')
plate('tail','alu_dark_tex',sq(2700,-1800)-u(opening(2250,-1800,-90),pockets(2700,-1800)),'52  钛黑 · 远景边柱')
# A second row behind the graphite pieces, visible through their open sockets.
rail=rect(1350,-3600,3598,898,26)-u(*[rect(i,-3600,156,460,72) for i in [0,900,1800,2700]])
plate('rail','olive_matte',rail,'53  深绿 · 远景背梁',6)
def export():
 shapes={}; out={}
 for n,m,g,t,group,d,b in P:
  # check full plan clearance; independent translating extrusions must never intersect
  shapes[n]=g
  for name,other in shapes.items():
   if name!=n and g.intersection(other).area>1:print('overlap',n,name,round(g.intersection(other).area,1))
  vs=[];caps=[];ends=[]
  gs=[g] if g.geom_type=='Polygon' else [p for p in g.geoms if p.area>20]
  if len(gs)>1:print('islands',n,[round(x.area) for x in gs])
  for piece in gs:
   p=orient(piece.simplify(.38),1)
   loops=[np.asarray(r.coords)[:-1] for r in [p.exterior]+list(p.interiors)]
   z=np.concatenate(loops)
   ids=np.cumsum([len(r) for r in loops],dtype=np.uint32)
   tris=mapbox_earcut.triangulate_float64(z,ids).astype(int).reshape(-1,3)
   assert len(tris)==len(z)+2*len(loops)-4,(n,len(z),len(tris))
   caps.extend((tris+len(vs)).tolist()); ends.extend((ids+len(vs)).tolist()); vs.extend(z.round(4).tolist())
  out[n]=dict(title=t,mat=m,group=group,depth=d,bevel=b,xy=vs,ends=ends,cap=caps)
 print('parts',len(out),'corners',sum(len(p['xy']) for p in out.values()))
 json.dump(out,open(src/'profiles.json','w'),separators=(',',':'),ensure_ascii=False)
from pathlib import Path
import numpy as np,json,sys
from shapely.geometry import Polygon
from shapely.validation import explain_validity
import mapbox_earcut
def inset(x,w):
 d=np.roll(x,-1,0)-x
 length=np.linalg.norm(d,axis=1)
 u=d/length[:,None]
 v=np.roll(u,1,axis=0)
 di=(v+u)/(1+(u*v).sum(1))[:,None]
 normal=di[:,::-1]*[-1.,1.]
 # avoid overlapping bevel segments on tight shoulders
 amt=w*np.ones(len(x))
 q=(normal*u).sum(1).clip(min=0)
 for _ in range(4):
  req=q*amt
  r=np.minimum(1.,length*.89/(req+np.roll(req,-1)+1e-8))
  amt*=np.minimum(r,np.roll(r,1))
  for _ in range(2):
   amt=np.minimum(amt,np.minimum(np.roll(amt,1)+np.roll(length,1)*.5,np.roll(amt,-1)+length*.5))
 return normal*amt[:,None],amt
def add_roundover(p,loops):
 w=p['bevel']
 for _ in range(10):
  pts=[];vec=[]
  for x in loops:
   n,a=inset(x,w)
   pts.append(x+n);vec.extend(np.column_stack([n,a]).round(5).tolist())
  poly=Polygon(pts[0],pts[1:])
  if poly.is_valid:break
  w*=.84
 if w<p['bevel']*.66:print(p['title'],round(w,2),poly.is_valid)
 tri=mapbox_earcut.triangulate_float64(np.concatenate(pts),np.array(p['ends'],'uint32')).astype(int).reshape(-1,3)
 assert len(tri)==len(p['cap']) and poly.is_valid
 p.update(roundover=vec,crown=tri.tolist())
def bevels():
 path=src/'profiles.json';geo=json.load(open(path))
 for n,p in geo.items():add_roundover(p,np.split(np.array(p['xy']),p['ends'][:-1]))
 json.dump(geo,open(path,'w'),separators=(',',':'),ensure_ascii=False)
if __name__=='__main__':export();bevels()
