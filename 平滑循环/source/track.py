import os,sys,cv2,numpy as np,time
from pathlib import Path
cv2.setNumThreads(5)
def stats(movie,out):
    t=time.time();cap=cv2.VideoCapture(movie);fps=int(cap.get(cv2.CAP_PROP_FPS))
    W=1280;H=720
    def get():
        ok,a=cap.read()
        if ok:return cv2.cvtColor(cv2.resize(a,(W,H),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
    def flow(img,b,p):
        q,st,err=cv2.calcOpticalFlowPyrLK(img,b,p,None,winSize=(21,21),maxLevel=3,criteria=(3,15,.01),minEigThreshold=2e-4)
        back,st1,err1=cv2.calcOpticalFlowPyrLK(b,img,q,None,winSize=(17,17),maxLevel=2,criteria=(3,12,.01),minEigThreshold=2e-4)
        keep=((st[:,0]==1)&(st1[:,0]==1)&(err[:,0]<10)&(np.linalg.norm(back-p,axis=1)<.55))
        return (q-p)*2,keep
    data=[];imgs=[];px=[];pts=[]
    a=get();b=get()
    for i in range(1,fps*5+1):
        c=get()
        p=cv2.goodFeaturesToTrack(b,2500,.0015,11,blockSize=9).reshape(-1,2)
        x,k=flow(b,a,p);y,m=flow(b,c,p)
        v=(y-x)/2;j=(x+y);ok=k&m
        edge=np.maximum(abs(p[:,0]-W/2)/(W/2),abs(p[:,1]-H/2)/(H/2))
        pts.append(np.column_stack([np.full(ok.sum(),i),p[ok]*2,v[ok],j[ok]]))
        d=[]
        for keep in (ok & (edge<.42),ok & (edge>.70),ok & (edge>.85),ok):
            z=np.linalg.norm(v[keep],axis=1)
            err=np.linalg.norm(j[keep],axis=1)
            d.extend([*np.percentile(z,[50,90,99]),*np.percentile(err,[50,90,97]),np.mean(err>1),np.mean(err>2)])
        data.append(d)
        a,b=b,c
    d=np.array(data);np.save(out+'.npy',d);np.save(out+'-pts.npy',np.concatenate(pts))
    print(out,time.time()-t,flush=True)
    for i in [0,1,2,3]:
        f=d[:,i*8:i*8+8]
        print(['center','edge','outer','all'][i],'average',np.round(f.mean(axis=0),3),'peaks',np.round(f.max(axis=0),3),np.round(np.argsort(f[:,4])[-16:],1)+1)
    print('frame: center,edge speed,p90,p99 | center,edge median p90 and p97 acceleration')
    for i in range(0,len(d),12):
        q=d[i:i+12]
        print('%3d'%i,' '.join('%5.2f'%v for v in q.mean(axis=0)[[0,1,2,8,9,10,3,4,5,11,12,13]]))
if __name__=='__main__':stats(*sys.argv[1:])
