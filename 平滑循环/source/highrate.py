"""120 Hz option. Keep every full Cycles sample, reproject and track intervening half-poses."""
from mesh import *
import time
from scipy.interpolate import CubicSpline
lib120=ctypes.CDLL(str(cache/'half.dylib'))
# Match the Blender camera whose 258 mm lens trims the 250 mm calibration overscan.
for mat in (C,H):
    mat[301:601]=CubicSpline(keys,mat[:301],axis=0,bc_type='clamped')(np.arange(300)+.5)
ratio=258./250.
C[:,2:4]*=ratio
C[:,4:]=(C[:,4:]-[1280,720])*ratio+[1280,720]
directory=Path(sys.argv[1]).resolve()
dest=Path(sys.argv[2]).resolve();dest.mkdir(exist_ok=True,parents=True)
def frame(i):
    return directory/f'{i:03d}.png'
def read(i):
    until=time.time()+240
    p=frame(i)
    while True:
        if p.is_file() and p.stat().st_size>1500:
            with p.open('rb') as f:
                f.seek(-8,2)
                if f.read(4)==b'IEND':break
        if time.time()>until:raise OSError(p)
        time.sleep(.25)
    a=cv2.imread(str(p),cv2.IMREAD_COLOR)
    assert a.shape==(T,W,3)
    return a
def vector_fields(a,b):
    def grey(x):return cv2.cvtColor(cv2.resize(x,(W//2,T//2),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
    g,h=map(grey,[a,b])
    s=cv2.DISOpticalFlow_create(cv2.DISOpticalFlow_PRESET_MEDIUM)
    s.setFinestScale(0);s.setPatchStride(3)
    s.setGradientDescentIterations(16);s.setVariationalRefinementIterations(5)
    return s.calc(g,h,None)*2.,s.calc(h,g,None)*-2.
def half(i):
    out=dest/f'{2*i+1:03d}.png'
    a,b=read(i),read(i+1)
    for j in (i,i+1):
        try:(dest/f'{j*2:03d}.png').symlink_to(frame(j))
        except FileExistsError:pass
    if out.is_file():return i
    m=draw(i)[0]; n=draw(i+1)[0];ids,dep=draw(i+301)
    assert ids.min()>0
    ab,ba=vector_fields(a,b)
    rgb=np.zeros_like(a)
    lib120.interpolate(*view(i+301),*view(i),*view(i+1),pt(ids),pt(dep),pt(m),pt(n),
                       pt(a),pt(b),pt(ab),pt(ba),ctypes.c_float(.5),pt(rgb))
    mid=cv2.medianBlur(rgb,3)
    err=cv2.cvtColor(cv2.absdiff(mid,rgb),cv2.COLOR_BGR2GRAY)
    cv2.copyTo(mid,cv2.compare(err,22,cv2.CMP_GT),rgb)
    tmp=out.with_suffix('.tmp.png')
    if not cv2.imwrite(str(tmp),rgb,[cv2.IMWRITE_PNG_COMPRESSION,1]):raise OSError(tmp)
    tmp.replace(out)
    return i
if __name__=='__main__':
    start=time.time()
    with ThreadPoolExecutor(max_workers=4) as workers:
        for i in workers.map(half,range(300)):
            if i%15==0 or i==299:print(i,round(time.time()-start,2),flush=True)
