"""Optional regeneration of calibrated surfaces on macOS. The two .blend files open without this script.
Run: python3 source/prepare.py /path/to/壁纸.mp4
Requires Python with numpy and opencv-python, and a C++17 compiler."""
from pathlib import Path
import sys,subprocess,os
import cv2

def prepare(path):
    src=Path(__file__).resolve().parent
    scratch=src.parent/'.work'
    refs=scratch/'ref'
    cap=cv2.VideoCapture(str(path))
    if not cap.isOpened():raise OSError(path)
    if not (cap.get(cv2.CAP_PROP_FPS)==30 and cap.get(cv2.CAP_PROP_FRAME_COUNT)==300):
        raise ValueError('Use the ten-second 30 fps master.')
    refs.mkdir(exist_ok=True,parents=True)
    for i in range(148):
        ok,frame=cap.read()
        if not ok or frame.shape!=(1440,2560,3):raise ValueError(f'Unexpected size or decoder error on frame {i}')
        if not cv2.imwrite(str(refs/f'{i:03}.png'),frame,[cv2.IMWRITE_PNG_COMPRESSION,0]):raise OSError(refs)
    cap.release()
    subprocess.run([os.environ.get('CXX','clang++'),'-std=c++17','-O3','-dynamiclib',str(src/'raster.cpp'),'-o',str(scratch/'raster.dylib')],check=True)
    subprocess.run([sys.executable,str(src/'capture.py'),'plan','bake'],check=True)
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit(__doc__)
    prepare(Path(sys.argv[1]))
