"""Rebuild per-part RGB + depth atlases using adjusted poses. No previous movie frames are encoded."""
from sample import *
plan=load('atlas.json')
def bake(i):
    ids,depth=draw(i)
    holes=np.count_nonzero(ids[22:1418,40:2520]==0)
    assert not holes,(i,holes)
    rgb=material(i)
    regions=np.array(plan['maps'][i],dtype='i')
    atlas=np.zeros((plan['height'],plan['width'],4),'B')
    buf=np.zeros((T,W,4),'f')
    lib.assemble(*view(i),pt(ids),pt(depth),pt(rgb),pt(buf),pt(regions),pt(atlas),plan['width'])
    lib.pad(pt(atlas),plan['width'],plan['height'])
    dest=tex/f'Surface_{i+1:04d}.png'
    tmp=dest.with_suffix('.tmp.png')
    if not cv2.imwrite(str(tmp),atlas,[cv2.IMWRITE_PNG_COMPRESSION,2]):raise OSError(tmp)
    tmp.replace(dest)
    return i
if __name__=='__main__':
    t0=time.time()
    with ThreadPoolExecutor(max_workers=7) as ex:
        for i in ex.map(bake,keys):
            if i%25==0:print(i,round(time.time()-t0,2),flush=True)
