"""Filter each part's height across the true reflected cycle. Parts sharing a carriage use the same kernel."""
import json
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
src=Path(__file__).resolve().parent
a=json.loads((src/'initial.json').read_text())
def filter_path(values,sigma):
    v=np.asarray(values)
    u=gaussian_filter1d(v,sigma,axis=0,mode='mirror')
    t=np.arange(len(u))
    k=np.exp(-(t/(sigma*3+1))**2)
    if v.ndim>1:k=k[:,None]
    return u+(v[0]-u[0])*k+(v[-1]-u[-1])*k[::-1]
a['camera']=filter_path(a['camera'],1.3).round(10).tolist()
for name,v in a['height'].items():
    s=3.15
    if name in ('glass','C0'):s=1.15
    if name in ('hexA','hexB','plugA','plugB','L','W','PL','sideC'):s=1.9
    if name in ('G2','gear','reddisc','CB','glitter','blue'):s=3.55
    a['height'][name]=filter_path(v,s).round(7).tolist()
(src/'motion.json').write_text(json.dumps(a,separators=(',',':')))
