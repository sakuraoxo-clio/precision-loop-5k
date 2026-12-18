from pathlib import Path
import os,re,subprocess,numpy as np
import sys
for f in map(Path,sys.argv[1:]):
 p=subprocess.run([os.environ.get('FF','ffmpeg'),'-nostdin','-hide_banner','-i',str(f),'-an','-vf','showinfo=checksum=0','-f','null','-'],capture_output=True,text=True,check=True)
 print(f,[s for s in p.stderr.splitlines() if 'Stream #0:0' in s and 'Video:' in s][0])
 a=np.array([int(x) for x in re.findall(r'\bn:\s*\d+\s+pts:\s*(-?\d+)\s+pts_time:',p.stderr)])
 print('count',len(a),'steps',np.unique(np.diff(a),return_counts=True),'first last',a[0],a[-1])
 assert len(a) in (300,600,1200) and len(set(np.diff(a)))==1
