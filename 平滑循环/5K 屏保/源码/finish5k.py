"""Remove isolated render specks and restore local luminance contrast at native size."""
from pathlib import Path
import os,sys,time,cv2,numpy as np
from concurrent.futures import ThreadPoolExecutor
cv2.setNumThreads(1)
def enhance(frame):
    med = cv2.medianBlur(frame,3)
    err = cv2.cvtColor(cv2.absdiff(frame,med),cv2.COLOR_BGR2GRAY)
    cv2.copyTo(med,cv2.compare(err,9,cv2.CMP_GT),frame)
    y=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
    f=y.astype('float32')
    fine=cv2.GaussianBlur(f,(9,9),1.45)
    broad=cv2.GaussianBlur(f,(19,19),3.3)
    dy=cv2.addWeighted(f,1.28,fine,-.78,0)
    dy=cv2.addWeighted(dy,1.,broad,-.50,0)
    kernel=np.ones((7,7),np.uint8)
    up=cv2.subtract(cv2.dilate(y,kernel),y,dtype=cv2.CV_32F)
    dn=cv2.subtract(cv2.erode(y,kernel),y,dtype=cv2.CV_32F)
    # Bound excursions by both a nearby pixel and a hard limit. Never move geometry.
    dy=cv2.max(dn-1,cv2.min(dy,up+1))
    dy=np.rint(np.clip(dy,-14,14)).astype('int16')
    return cv2.merge([cv2.add(ch,dy,dtype=cv2.CV_8U) for ch in cv2.split(frame)])
if __name__=='__main__':
    base,out=map(Path,sys.argv[1:3])
    out.mkdir(parents=True,exist_ok=True)
    def prepare(n):
        src=base/f'{n:03}.png'
        dst=out/f'{n:03}.raw'
        if dst.is_file() and dst.stat().st_size==5120*2880*3:return
        start=time.monotonic()
        while not src.exists():
            if time.monotonic()-start>300:raise RuntimeError(f'Missing {src}')
            time.sleep(.4)
        frame=cv2.imread(str(src),cv2.IMREAD_COLOR)
        assert frame.shape==(2880,5120,3)
        tmp=dst.with_suffix('.part')
        enhance(frame).tofile(tmp)
        os.replace(tmp,dst)
        if n%20==0:print('processed',n,flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(prepare,range(301)))
