"""Encode a 10 second cycle from half of the Blender poses, including each turn only once."""
from pathlib import Path
import argparse, tempfile, subprocess, struct, os

def frame_index(n, fps, step):
    return min(n, fps*10-n)*step

def clean(src,dst):
    import cv2
    cv2.setNumThreads(1)
    a=cv2.imread(str(src),cv2.IMREAD_COLOR)
    mid=cv2.medianBlur(a,3)
    # Replace isolated bright/dark samples along silhouette boundaries only.
    d=cv2.cvtColor(cv2.absdiff(a,mid),cv2.COLOR_BGR2GRAY)
    cv2.copyTo(mid,cv2.compare(d,10,cv2.CMP_GT),a)
    if not cv2.imwrite(str(dst),a,[cv2.IMWRITE_PNG_COMPRESSION,1]):raise IOError(dst)

def encode(directory, output, ffmpeg, fps, step, keep_raw=False):
    directory, output = directory.resolve(), output.resolve()
    for i in range(0,fps*5*step+1,step):
        with (directory / f"{i:03}.png").open('rb') as file:
            header = file.read(24)
        if header[:8] != b'\x89PNG\r\n\x1a\n' or struct.unpack('>II', header[16:]) != (2560,1440):
            raise ValueError(f"Check {directory}/{i:03}.png")
    with tempfile.TemporaryDirectory(dir=output.parent) as tmpdir:
        temp = Path(tmpdir)
        from concurrent.futures import ThreadPoolExecutor
        def prepare(n):
            src=directory/f"{n*step:03}.png"
            dst=temp/f"{n:03}.png"
            if keep_raw:dst.symlink_to(src)
            else:clean(src,dst)
        with ThreadPoolExecutor(max_workers=5) as pool:list(pool.map(prepare,range(5*fps+1)))
        for n in range(fps*5+1,fps*10):
            (temp/f"{n:03}.png").symlink_to(temp/f"{frame_index(n,fps,1):03}.png")
        cmd = [ffmpeg,'-nostdin','-hide_banner','-loglevel','warning',
               '-framerate',str(fps),'-i',str(temp/'%03d.png'),'-an',
               '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
               '-c:v','libx264','-preset','fast','-crf','13','-g',str(fps*2),'-threads','12',
               '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
               '-color_range','tv','-movflags','+faststart',str(temp/'out.mp4')]
        subprocess.run(cmd, check=True)
        os.replace(temp/'out.mp4',output)
    print('Saved',output,output.stat().st_size)

if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--ffmpeg',default='ffmpeg')
    cli.add_argument('--fps',type=int,choices=[30,60,120],required=True)
    cli.add_argument('--step',type=int,choices=[1,2],default=1)
    cli.add_argument('--raw',action='store_true')
    args=cli.parse_args()
    encode(args.directory,args.output,args.ffmpeg,args.fps,args.step,args.raw)
