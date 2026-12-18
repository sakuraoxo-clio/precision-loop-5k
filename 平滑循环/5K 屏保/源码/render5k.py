"""Native 5120 x 2880 Cycles render for the calibrated source. Do not save over source."""
import bpy, sys, os, time, argparse, struct
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('out',type=Path)
p.add_argument('--device',choices=('METAL','CPU'), default='METAL')
p.add_argument('--samples',type=int,default=8)
p.add_argument('--threads',type=int,default=10)
p.add_argument('--frames',nargs='+',type=int)
p.add_argument('--share',action='store_true')
p.add_argument('--offset',type=int,default=0)
p.add_argument('--step',type=int,default=1)
p.add_argument('--end',type=int,default=301)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
sc=bpy.context.scene
assert (sc.frame_start, sc.frame_end, sc.render.fps,sc.render.fps_base)==(1,600,60,1.)
assert len([ob for ob in sc.objects if ob.type=='MESH'])==56
assert all(im.source!='MOVIE' for im in bpy.data.images)
assert sc.render.engine=='CYCLES'
sc.render.resolution_x=5120
sc.render.resolution_y=2880
sc.render.resolution_percentage=100
sc.render.use_persistent_data=True
sc.render.threads_mode='FIXED'
sc.render.threads=a.threads
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.color_depth='8'
sc.render.image_settings.compression=5
sc.cycles.samples=a.samples
sc.cycles.use_denoising=False
sc.cycles.use_adaptive_sampling=False
sc.cycles.filter_width=1.25
sc.cycles.device='CPU'
if a.device=='METAL':
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='METAL';pref.get_devices()
    for d in pref.devices:d.use=d.type=='METAL'
    assert any(d.use for d in pref.devices)
    sc.cycles.device='GPU'
bpy.data.node_groups['原机位   |   表面校准'].nodes['校准占比'].outputs[0].default_value=1
a.out=a.out.resolve()
a.out.mkdir(exist_ok=True,parents=True)
print('BEGIN',sc.name,sc.cycles.device,sc.cycles.samples,sc.render.resolution_x,sc.render.resolution_y,flush=True)
for i in a.frames or range(a.offset,a.end,a.step):
    f=a.out/f'{i:03}.png'
    if f.is_file():continue
    if a.share:
        try:(a.out/f'.task-{i:03}').mkdir()
        except FileExistsError:continue
    n=min(i,600-i)
    tex=Path(bpy.path.abspath('//校准材质'))/f'Surface_{n+1:04}.png'
    assert tex.is_file(),tex
    sc.frame_set(i+1)
    temp=a.out/f'write-{i:03}.png'
    sc.render.filepath=str(temp)
    t=time.monotonic()
    bpy.ops.render.render(write_still=True)
    with temp.open('rb') as source:assert struct.unpack('>II',source.read(24)[16:])==(5120,2880)
    os.replace(temp,f)
    print('DONE',i,round(time.monotonic()-t,3),flush=True)
