"""Render surface radiance on identical geometry. Use finish.py to encode the camera-matched movie."""
from pathlib import Path
import bpy,os,time,sys
args=sys.argv[sys.argv.index('--')+1:]
sc=bpy.context.scene
directory=Path(args[0]).resolve();directory.mkdir(parents=True,exist_ok=True)
sc.render.resolution_percentage=100;sc.cycles.samples=6;sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=False
sc.render.use_persistent_data=True;sc.cycles.device='CPU'
sc.render.threads_mode='FIXED';sc.render.threads=min(18,os.cpu_count() or 8)
sc.render.image_settings.compression=10
bpy.data.node_groups['原机位   |   表面校准'].nodes['校准占比'].outputs[0].default_value=1
for i in [0,1,28,60]+list(range(sc.frame_end//2+1)):
 atlas=Path(bpy.path.abspath('//校准材质'))/('Surface_%04d.png'%(i+1))
 if not atlas.is_file():raise FileNotFoundError(str(atlas))
 p=directory/('%03d.png'%i)
 if p.is_file():continue
 sc.frame_set(i+1);sc.render.filepath=str(p)
 t=time.time();bpy.ops.render.render(write_still=True)
 print('DONE',i,time.time()-t,flush=True)
