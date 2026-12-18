"""Remap positions in time before sampling the camera, focus and z curves.
The effective phase in seconds is independent of the output frame rate.
Python 3 with numpy and scipy. The prepared poses are stored in motion.json."""
import json
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d
src=Path(__file__).resolve().parent
def make(path):
    raw=json.loads(path.read_text())
    # Keep the first and last pose only once. Ease at the two turnarounds.
    phase=np.arange(301)*.5
    knots=[[0,0],[3,1.26],[7,4.35],[12,8.45],[18,14.36],
           [26,23.8],[37,38.25],[47,51.1],[64,69.0],[80,86.0],
           [99,108.0],[113,122.9],[126,134.4],[133,139.7],
           [139,143.45],[144,145.93],[147,146.76],[150,147.0]]
    t,u=np.array(knots).T
    sample=CubicSpline(t,u,bc_type='clamped')(phase).clip(0,147)
    assert np.all(np.diff(sample)>0)
    def fit(curve):
        x=np.arange(148)
        return PchipInterpolator(x,np.asarray(curve[:148]),axis=0)(sample)
    camera=fit(raw['camera'])
    z={n:fit(v) for n,v in raw['height'].items()}
    # Smooth bumps caused by rounding in the last few perspective solves.
    y=camera[:,5].copy()
    r=np.clip((sample-120)/7.,0,1)
    soft=gaussian_filter1d(y,1.95,mode='mirror')
    delta=(y[-1]-soft[-1])*np.exp(-((phase-150)/4)**2)
    camera[:,5]+=r*(soft+delta-y)
    out={'sample':sample.round(8).tolist(),'camera':camera.round(10).tolist(),
         'height':{n:v.round(7).tolist() for n,v in z.items()}}
    (src/'motion.json').write_text(json.dumps(out,separators=(',',':')))
    print('phases',sample[::10].round(2),'max speed',np.diff(sample).max()*2)
    print('final camera velocity at 60fps in px',np.diff(camera[-35:,5]).round(2))
if __name__=='__main__':
    import sys
    make(Path(sys.argv[1]) if len(sys.argv)>1 else src.parents[1]/'source'/'animation.json')
