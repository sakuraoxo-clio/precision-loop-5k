"""Encode full-resolution Cycles renders as a 10 s, 30 fps ping-pong loop.
Usage: python3 source/finish.py DIRECTORY OUTPUT.mp4 [--ffmpeg path/to/ffmpeg]"""
from pathlib import Path
import argparse, tempfile, subprocess, struct, os

def frame_index(n):
    # Index 147 is held for six frames, including both endpoints.
    return min(n, 299 - n, 147)

def encode(directory, output, ffmpeg):
    directory, output = directory.resolve(), output.resolve()
    for i in range(148):
        with (directory / f"{i:03}.png").open('rb') as file:
            header = file.read(24)
        if header[:8] != b'\x89PNG\r\n\x1a\n' or struct.unpack('>II', header[16:]) != (2560,1440):
            raise ValueError(f"Check {directory}/{i:03}.png")
    with tempfile.TemporaryDirectory(dir=output.parent) as tmpdir:
        temp = Path(tmpdir)
        for n in range(300):
            (temp/f"{n:03}.png").symlink_to(directory/f"{frame_index(n):03}.png")
        cmd = [ffmpeg, '-nostdin', '-hide_banner','-loglevel','warning',
               '-framerate','30','-i',str(temp/'%03d.png'), '-an',
               '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
               '-c:v','libx264', '-preset','fast','-crf','13','-g','60','-threads','12',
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
    args=cli.parse_args()
    encode(args.directory,args.output,args.ffmpeg)
