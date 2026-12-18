"""Encode the symmetric Blender timeline just once, without duplicated endpoints."""
from pathlib import Path
import os,sys,subprocess,time
folder=Path(sys.argv[1])
out=Path(sys.argv[2]).resolve()
temp=out.with_suffix('.part.mp4')
assert not out.exists()
total=int(sys.argv[3]) if len(sys.argv)>3 else 600
ff=os.getenv('FF','ffmpeg')
cmd=[ff,'-nostdin','-v','warning','-stats_period','3','-stats',
     '-f','rawvideo','-pixel_format','bgr24','-video_size','5120x2880','-framerate','60','-i','pipe:0','-an',
     '-filter_threads','6','-vf','scale=out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd,format=p010le,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
     '-c:v','hevc_videotoolbox','-profile:v','main10','-b:v','130M','-g','60','-tag:v','hvc1',
     '-bsf:v','hevc_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1',
     '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv',
     '-metadata','title=平滑循环 · 5K 60fps','-movflags','+faststart','-y',str(temp)]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
    for i in range(total):
        p=folder/f'{min(i,600-i):03}.raw'
        start=time.monotonic()
        while not p.is_file():
            if time.monotonic()-start>300:raise FileNotFoundError(str(p))
            time.sleep(.2)
        assert p.stat().st_size==5120*2880*3
        enc.stdin.write(p.read_bytes())
        if i%60==0:print('frame',i,flush=True)
    enc.stdin.close()
    assert enc.wait()==0
os.replace(temp,out)
print('Done',out,out.stat().st_size)
