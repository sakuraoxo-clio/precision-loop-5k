"""Resample measured radiance, normalize the white point, preserve hue and avoid exposure pumping."""
from mesh import *
from scipy.ndimage import gaussian_filter1d
old=load('base_atlas.json')
def unpack(i):
    ids,_=draw(len(keys)+i)
    region=np.ascontiguousarray(old['maps'][i],dtype='i')
    arr=cv2.imread(str(root.parent/'校准材质'/f'Surface_{i+1:04d}.png'),-1)
    assert arr is not None and arr.shape==(old['height'],old['width'],4)
    image=np.zeros((T,W,3),'B')
    lib.lookup(pt(ids),pt(region),pt(arr),old['width'],pt(image))
    thumb=cv2.resize(image[24:-24,43:-43],(640,360),interpolation=cv2.INTER_AREA)
    np.save(cache/'run'/f'{i}.npy',image)
    return cv2.cvtColor(thumb,cv2.COLOR_BGR2GRAY),thumb

def correct():
    (cache/'run').mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=5) as ex:
        g,color=map(np.array,zip(*ex.map(unpack,range(148))))
    w=np.percentile(g,99.35,axis=(1,2))
    white=gaussian_filter1d(w,2.8,mode='reflect')
    # Correction is driven by white ceramic highlights, not by the area of moving objects.
    fade=np.clip((235-white)/103,0,1)
    scale=1.+np.maximum(0,235/white-1)
    bias=3.2*fade
    lin=np.arange(256,dtype=np.float32)[None,:]
    z=np.maximum(0,(lin-bias[:,None])/(white[:,None]-bias[:,None]))
    hist=np.stack([np.bincount(im.ravel(),minlength=256)/im.size for im in g])
    def table(gamma):
        v=235*np.power(z,gamma[:,None])
        over=np.maximum(0,v-240)
        return np.minimum(240,v)+15*(1-np.exp(-over/15))
    gamma0=1.0+fade*.03
    gamma=gamma0.copy()
    for k in range(6):
        avg=np.sum(table(gamma)*hist,axis=1)
        goal=135.0
        gamma+=.013*(avg-goal)
        gamma=np.clip(gamma,.92,1.22)
    gamma=gaussian_filter1d(.6*gamma+.4*gamma0,3.3)
    lut=table(gamma).round().clip(0,255).astype('uint8')
    np.save(cache/'curve.npy',lut)
    stats=[]
    for i,data in enumerate(color):
        x=cv2.LUT(data,lut[i])
        y=cv2.cvtColor(x,cv2.COLOR_BGR2GRAY)
        stats.append([i,white[i],gamma[i],y.mean(),*np.percentile(y,[5,50,95,99])])
    print(np.round(stats,2)[::5],flush=True)
    np.savetxt(cache/'norm.txt',stats,fmt='%.4f')
    cv2.imwrite(str(cache/'tone.jpg'),np.vstack([np.hstack([cv2.LUT(color[i],lut[i]) for i in r]) for r in [[0,12,25],[37,54,64],[80,100,147]]]),[1,94])
if __name__=='__main__':
    if 'plan' in sys.argv:create_plan()
    if 'correct' in sys.argv:correct()
