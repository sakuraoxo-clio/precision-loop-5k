"""Unpack the measured material atlases, then track details in both directions at subpixel resolution."""
from mesh import *
import time
old=load('original_map.json')
out=cache/'run'
flow=cache/'mv'
for q in (out,flow):q.mkdir(exist_ok=True)
def unpack(i):
    ids,_=draw(i+len(keys))
    region=np.ascontiguousarray(old['maps'][i],dtype='i')
    arr=cv2.imread(str(root.parent/'明亮循环'/'校准材质'/f'Surface_{i+1:04d}.png'),-1)
    assert arr is not None and arr.shape==(old['height'],old['width'],4)
    image=np.zeros((T,W,3),'B')
    lib.lookup(pt(ids),pt(region),pt(arr),old['width'],pt(image))
    g=cv2.cvtColor(cv2.resize(image,(1280,720),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
    np.save(out/f'{i}.npy',image)
    np.save(out/f'g{i}.npy',g)
    return i
def find(i):
    g=np.load(out/f'g{i}.npy');h=np.load(out/f'g{i+1}.npy')
    solver=cv2.DISOpticalFlow_create(cv2.DISOpticalFlow_PRESET_MEDIUM)
    solver.setFinestScale(0)
    solver.setPatchSize(8)
    solver.setPatchStride(3)
    solver.setGradientDescentIterations(18)
    solver.setVariationalRefinementIterations(6)
    for prev,nxt,k in [(g,h,'f'),(h,g,'b')]:
        v=solver.calc(prev,nxt,None)
        np.save(flow/f'{k}{i}.npy',np.clip(np.rint(v*256),-32767,32767).astype('int16'))
    return i
if __name__=='__main__':
    t=time.time()
    for func,n in [(unpack,301),(find,300)]:
        with ThreadPoolExecutor(max_workers=7) as ex:
            for i in ex.map(func,range(n)):
                if i%25==0:print(func.__name__,i,round(time.time()-t,2),flush=True)
