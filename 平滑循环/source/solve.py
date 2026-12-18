from mesh import *
from scipy.ndimage import gaussian_filter1d
import time
land=cache/'course';land.mkdir(exist_ok=True)
t0=time.time()
# Stable local coordinates of the calibrated painted surfaces, along the original motion.
def fld(c,i):return np.load(cache/'mv'/f'{c}{i}.npy',mmap_mode='r')
fwd=[fld('f',i) for i in range(300)]
bwd=[fld('b',i) for i in range(300)]
def mirror(i):return min(abs(i),600-abs(i))
def select(i,j):
    i,j=mirror(i),mirror(j)
    return fwd[i] if i<j else bwd[j]
def arrays(v):return (ctypes.c_void_p*len(v))(*(x.ctypes.data for x in v))
# Track the silver carriage as a single rigid piece through the fast drop.
# Its slotted top has little texture, so use robust motion from the whole crown.
Y,X=np.mgrid[:360,:640].astype('f')*4
def ramp(z):
    u=np.clip(z,0,1)
    return u*u*(3-2*u)
roi=ramp((X-1220)/270)*ramp((2500-X)/245)*ramp((610-Y)/205)
def crown_y(i,template):
    src=np.load(cache/'run'/f'{i}.npy',mmap_mode='r')[0:540,1625:1836]
    score=cv2.matchTemplate(src,template,cv2.TM_CCOEFF_NORMED)
    _,v,_,(x,y)=cv2.minMaxLoc(score)
    assert v>.82,(i,v)
    a,b=score[y-1,x],score[y+1,x]
    return y+.5*(a-b)/(a+b-2*v)
template=np.load(cache/'run'/'195.npy',mmap_mode='r')[90:150,1660:1800]
path=np.array([crown_y(j,template) for j in range(182,222)])
speeds=np.diff(path)
ideal=gaussian_filter1d(path,2.8)
def settle(i,out):
    if not 188<i<216:return
    k=i-182
    speed=.5*(speeds[k-1]+speeds[k])
    ref=.5*(ideal[k+1]-ideal[k-1])
    active=ramp((i-188)/6)*ramp((216-i)/7)
    near=ramp((out[:,:,3]-1.2)/max(2.,speed*.41))
    # Prevent unmeasured background pixels from picking up the drop.
    confidence=cv2.GaussianBlur(near,(0,0),5.2)*roi*active
    blend=confidence*.95
    out[:,:,1]+=(ideal[k]-path[k]-out[:,:,1])*blend
    out[:,:,3]+=(ref-out[:,:,3])*blend
def solve(i):
    N=9
    ptr=[arrays([select(i+sign*(j+reverse),i+sign*(j+1-reverse)) for j in range(N)]) for reverse in [0,1] for sign in [1,-1]]
    z=np.zeros((360,640,5),'f')
    lib.trace(*ptr,pt(z),N)
    def bl(a,s):return cv2.GaussianBlur(a,(0,0),s)
    m=z[:,:,4].copy(); weight=(m.clip(0,1)**2+.002)
    out=np.empty((360,640,4),'f')
    for k in range(2):
        d=z[:,:,k].copy()
        med=cv2.medianBlur(d,5)
        w=weight/(1+((d-med)/.68)**2)
        # Confidence-weighted interpolation crosses small disocclusion holes.
        a=bl(w*d,2.0)/(bl(w,2.0)+.001)
        c=bl(w*d,6.5)/(bl(w,6.5)+.001)
        t=np.minimum(bl(w,1.95)*1.4,1)
        out[:,:,k]=a*t+c*(1-t)
        out[:,:,k+2]=bl(cv2.medianBlur(z[:,:,k+2],5),1.05)
    settle(i,out)
    np.save(land/f'{i}.npy',out)
    return i
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=7) as pool:
        for i in pool.map(solve,range(301)):
            if i%30==0:print(i,round(time.time()-t0,2),flush=True)
