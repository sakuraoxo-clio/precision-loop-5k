from mesh import *
import time
course=cache/'course'
def material(i,amount=.54):
    arr=np.load(cache/'run'/f'{i}.npy')
    mv=np.load(course/f'{i}.npy')
    rgb=np.empty_like(arr)
    lib.expose(pt(arr),pt(mv),pt(rgb),ctypes.c_float(amount))
    return rgb
def demo(i):
    rgb=material(i)
    crop=cv2.resize(rgb[22:1418,40:2520],(1280,720),interpolation=cv2.INTER_AREA)
    np.save(cache/'probe'/f'{i}.npy',crop)
    if i in [21,25,80,90,98,105,108,190,196,198,201,203,205,207,218,235,251]:
        cv2.imwrite(str(cache/f'p{i}.png'),rgb,[cv2.IMWRITE_PNG_COMPRESSION,1])
    return i
if __name__=='__main__':
    (cache/'probe').mkdir(exist_ok=True)
    t0=time.time()
    with ThreadPoolExecutor(max_workers=7) as ex:
        for i in ex.map(demo,keys):
            if i%50==0:print(i,round(time.time()-t0,2),flush=True)
