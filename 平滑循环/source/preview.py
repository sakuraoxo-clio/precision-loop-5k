"""Build local, browser-readable fragmented segments. Only needed by the continuous-buffer preview."""
from pathlib import Path
import os,base64,subprocess
root=Path(__file__).resolve().parent.parent
dest=root/'连续预览';dest.mkdir(exist_ok=True)
for name in ('原机位 60fps','原机位 120fps','边缘对比 60fps'):
    raw=subprocess.check_output([os.getenv('FF','ffmpeg'),'-v','error','-nostdin',
        '-i',str(root/f'平滑循环 · {name}.mp4'),'-c','copy',
        '-movflags','frag_keyframe+empty_moov+default_base_moof+negative_cts_offsets','-f','mp4','pipe:1'])
    i=raw.index(b'avcC')
    codec='avc1.'+raw[i+5:i+8].hex().upper()
    with (dest/f'{name}.js').open('wb') as out:
        out.write(f'loadSegment(document.currentScript,"{codec}",['.encode('ascii'))
        for i in range(0,len(raw),192*1024):
            out.write(b'"'+base64.b64encode(raw[i:i+192*1024])+b'",\n')
        out.write(b']);\n')
    print(name,len(raw),codec)
