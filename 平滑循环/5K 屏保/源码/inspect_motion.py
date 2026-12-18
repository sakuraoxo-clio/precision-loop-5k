"""Check an entire 10 s video, including the transition from index 599 to 0.
For comparison between resolutions all distances are in 2560x1440 coordinates.
"""
import subprocess as sp, numpy as np, cv2, os,sys,json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ff=os.getenv('FF','ffmpeg')
cv2.setNumThreads(1)
movie=Path(sys.argv[1]);prefix=Path(sys.argv[2])
w,h=1280,720
cmd=[ff,'-nostdin','-v','error','-xerror','-hwaccel','videotoolbox','-i',str(movie),'-an','-filter_threads','5','-vf',f'scale={w}:{h}:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo','-']
a=np.frombuffer(sp.check_output(cmd),np.uint8).reshape(-1,h,w)
assert len(a)==600
def seek(mid,to,points):
    q,good,err=cv2.calcOpticalFlowPyrLK(mid,to,points,None,winSize=(21,21),maxLevel=3,criteria=(3,16,.01),minEigThreshold=.0002)
    back,ok,_=cv2.calcOpticalFlowPyrLK(to,mid,q,None,winSize=(17,17),maxLevel=2,criteria=(3,14,.01),minEigThreshold=.0002)
    valid=(good[:,0]==1)&(ok[:,0]==1)&(err[:,0]<10)&(np.linalg.norm(back-points,axis=1)<.55)
    return (q-points)*2,valid
def measure(i):
    prev,mid,nxt=a[i-1],a[i],a[(i+1)%len(a)]
    assert not np.array_equal(prev,mid)
    pts=cv2.goodFeaturesToTrack(mid,1800,.0015,12,blockSize=9).reshape(-1,2)
    x,m=seek(mid,prev,pts)
    y,k=seek(mid,nxt,pts)
    valid=m&k
    edge=np.maximum(abs(pts[:,0]-w/2)/(w/2),abs(pts[:,1]-h/2)/(h/2))>.7
    e=valid&edge
    assert e.sum()>80
    accel=np.linalg.norm(x[e]+y[e],axis=1)
    speed=np.linalg.norm(y[e],axis=1)
    return [i,cv2.absdiff(prev,mid).mean(),np.mean(mid),int(e.sum()),*np.percentile(speed,[50,90,99]),np.median(accel),np.percentile(accel,90),np.mean(accel>1)]
with ThreadPoolExecutor(max_workers=6) as pool:data=np.array(list(pool.map(measure,range(len(a)))))
np.savetxt(str(prefix)+'.csv',data,delimiter=',',header='index,delta_prev,luminance,n_edge,edge_speed_median,edge_speed_p90,edge_speed_p99,accel_median,accel_p90,accel_gt_1',comments='',fmt='%.6f')
print(movie.name,'frames',len(a),'adjacent duplicates: 0')
print('samples [frame, diff, edge median motion, edge p90 motion, rate of edge acceleration >1]:')
print(np.round(data[[597,598,599,0,1,2,3,96,190,206,298,299,300,301,302]][:,[0,1,4,5,9]],4))
print('edge pairs',int(data[:,3].sum()),'mean exceedance %',round(100*data[:,9].mean(),4),'peak difference frame',np.argmax(data[:,1]),'min and max diff',data[:,1].min(),data[:,1].max())
print('peak speed p90',data[:,5].max(),'frames',np.argsort(data[:,5])[-6:],'p90 acc highest frames',np.argsort(data[:,8])[-6:])
