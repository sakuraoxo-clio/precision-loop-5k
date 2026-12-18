"""Decode a full stream, measure frame-to-frame luma, verify the turn and seam.
Run python3 source/measure.py *.mp4 using OpenCV and NumPy."""
import numpy as np
import cv2,sys,os
from pathlib import Path
cv2.setNumThreads(3)
def measure(file):
    cap=cv2.VideoCapture(str(file))
    fps=int(round(cap.get(cv2.CAP_PROP_FPS)))
    assert fps in [30,60,120]
    assert int(cap.get(cv2.CAP_PROP_FRAME_COUNT))==fps*10
    stats=[];first=None;last=None;half={}
    for i in range(10*fps):
        ok,frame=cap.read()
        assert ok and frame.shape==(1440,2560,3)
        gray=cv2.cvtColor(cv2.resize(frame,(640,360),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
        if i==0:first=gray
        if i<=fps*5: half[i]=gray
        mirror=cv2.absdiff(half[min(i,10*fps-i)],gray)
        delta=cv2.absdiff(last if i else gray,gray).mean()
        q=np.cumsum(np.bincount(gray.ravel(),minlength=256))
        stats.append([gray.mean(),gray.std(),*np.searchsorted(q,np.array([.01,.5,.99])*q[-1]),delta,mirror.mean()])
        last=gray
    assert not cap.read()[0]
    cap.release()
    s=np.asarray(stats);s[0,5]=cv2.absdiff(first,last).mean()
    assert s[:,0].min()>90, 'Check exposure or decoder'
    assert s[:,6].max()<5, 'Playback order mismatch'
    p=fps*5
    out={'fps':fps,'frames':len(s),'min_mean':s[:,0].min(),'max_mean':s[:,0].max(),
         'start':s[0,0],'end':s[-1,0],'mean_step_max':abs(np.diff(s[:,0])).max(),
         'highlight_min':s[:,4].min(),'highlight_max':s[:,4].max(),
         'wrap':s[np.arange(-4,6),5].round(2).tolist(),
         'turn':s[p-4:p+6,5].round(2).tolist(),
         'worst_mirror_diff':s[:,6].max(),'step_peak':s[:,5].max(),'step_median':np.median(s[:,5]),
         'peak_time':s[:,5].argmax()/fps,'first_second':s[:fps,0].mean(),'last_second':s[-fps:,0].mean()}
    print(file,{k:round(float(v),3) if isinstance(v,np.floating) else v for k,v in out.items()},flush=True)
    if os.getenv('LOOP_REPORT'):
        np.savetxt(Path(os.environ['LOOP_REPORT'])/(Path(file).stem+'.csv'),s,fmt='%.4f',delimiter=',',header='mean,sd,p01,p50,p99,change,mirror_delta')
    return s
if __name__=='__main__':
    for f in sys.argv[1:]:measure(f)
