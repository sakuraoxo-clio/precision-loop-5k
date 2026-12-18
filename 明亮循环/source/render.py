"""Run Blender -b [project.blend] -P source/render.py -- [width] [samples] [folder]"""
import bpy,sys,time,os
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
w=int(args[0]);spp=int(args[1]);directory=Path(args[2]).resolve()
directory.mkdir(parents=True,exist_ok=True)
sc=bpy.context.scene;sc.render.resolution_x=w;sc.render.resolution_y=w*9//16
sc.render.resolution_percentage=100;sc.render.use_persistent_data=True
sc.render.image_settings.file_format='PNG';sc.render.image_settings.compression=12
sc.cycles.samples=spp
try:
 pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='METAL';pr.get_devices()
 for dev in pr.devices:dev.use=dev.type=='METAL'
 sc.cycles.device='GPU' if any(dev.use for dev in pr.devices) else 'CPU'
except Exception:sc.cycles.device='CPU'
for i in range(sc.frame_end//2+1):
 p=directory/('%03d.png'%i)
 if p.is_file():continue
 sc.frame_set(i+1);sc.render.filepath=str(p)
 t=time.time();bpy.ops.render.render(write_still=True);print('DONE',i,time.time()-t,flush=True)
