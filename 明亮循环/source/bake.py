"""Retimed 3D surface samples. The 56 meshes, camera and local lighting use the same 301 poses."""
from mesh import *
import time
plan=load('atlas.json')
curve=np.load(cache/'curve.npy')
samples=np.array(A['sample'])
def load_anchor(i):
    ids,dep=draw(i+len(keys))
    return np.ascontiguousarray(cv2.LUT(np.load(cache/'run'/f'{i}.npy'),curve[i])),ids
def vector_fields(a,b):
    def grey(x):return cv2.cvtColor(cv2.resize(x,(W//2,T//2),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
    g,h=map(grey,[a,b])
    solver=cv2.DISOpticalFlow_create(cv2.DISOpticalFlow_PRESET_MEDIUM)
    solver.setFinestScale(0)
    solver.setPatchStride(4)
    solver.setGradientDescentIterations(15)
    solver.setVariationalRefinementIterations(5)
    return solver.calc(g,h,None)*2.,solver.calc(h,g,None)*-2.
def bake_pair(job):
    i,indices=job
    a,m=load_anchor(i)
    b,n=load_anchor(i+1)
    ab,ba=vector_fields(a,b)
    for index in indices:
        dest=tex/f'Surface_{index+1:04d}.png'
        ids,depth=draw(index)
        assert ids.min()>0, index
        rgb=np.zeros((T,W,3),'B')
        t=float(samples[index]-i)
        lib.interpolate(*view(index),*view(i+len(keys)),*view(i+1+len(keys)),
           pt(ids),pt(depth),pt(m),pt(n),pt(a),pt(b),pt(ab),pt(ba),ctypes.c_float(t),pt(rgb))
        # Narrow isolated disocclusion spikes without filtering the glass edges.
        mid=cv2.medianBlur(rgb,3)
        err=cv2.cvtColor(cv2.absdiff(mid,rgb),cv2.COLOR_BGR2GRAY)
        cv2.copyTo(mid,cv2.compare(err,22,cv2.CMP_GT),rgb)
        if preview:
            cv2.imwrite(str(cache/f'test{index}.png'),rgb,[cv2.IMWRITE_PNG_COMPRESSION,1])
        else:
            regions=np.array(plan['maps'][index],'i')
            atlas=np.zeros((plan['height'],plan['width'],4),'B')
            buf=np.zeros((T,W,4),'f')
            lib.assemble(*view(index),pt(ids),pt(depth),pt(rgb),pt(buf),pt(regions),pt(atlas),plan['width'])
            lib.pad(pt(atlas),plan['width'],plan['height'])
            tmp=dest.with_suffix('.tmp.png')
            if not cv2.imwrite(str(tmp),atlas,[cv2.IMWRITE_PNG_COMPRESSION,2]): raise IOError(dest)
            tmp.replace(dest)
    return (i,indices)

if __name__=='__main__':
    jobs={}; started=time.time()
    preview=len(sys.argv)>1
    todo=list(map(int,sys.argv[1:])) if preview else keys
    for index in todo:
        if not preview and (tex/f'Surface_{index+1:04d}.png').is_file():continue
        i=min(int(samples[index]),146)
        jobs.setdefault(i,[]).append(index)
    with ThreadPoolExecutor(max_workers=7) as ex:
        for job in ex.map(bake_pair,jobs.items()):print(round(time.time()-started,2),*job,flush=True)
