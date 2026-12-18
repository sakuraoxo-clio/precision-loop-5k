"""Re-key a physical Blender assembly. Optional -- --calibration creates a 60 fps master for the calibrated shader."""
import bpy,sys,math,json
from mathutils import Vector
from pathlib import Path
src=Path(__file__).resolve().parent;root=src.parent
sc=bpy.context.scene; cam=sc.camera;cd=cam.data
data=json.loads((src/'motion.json').read_text())
hi='--calibration' in sys.argv
fps=60
sc.render.use_motion_blur=not hi
sc.render.motion_blur_shutter=.48
N=fps*10
sc.frame_start=1;sc.frame_end=N;sc.render.fps=fps;sc.render.fps_base=1.
sc.animation_data_clear();cam.animation_data_clear();cd.animation_data_clear()
sc.view_settings.exposure=.30
sc.timeline_markers.clear()
for t,name in [(0,'缓入'),(1.05,'错层展开'),(1.99,'双晶上升'),(2.83,'琥珀芯出槽'),(3.63,'透光芯顶点'),(5,'平齐 · 转向'),(6.37,'透光芯顶点'),(8.01,'双晶回落'),(8.95,'合拢')]:
    sc.timeline_markers.new(name,frame=1+round(t*fps))
def linear_keys(obj):
    for layer in obj.animation_data.action.layers:
        for strip in layer.strips:
            for channels in strip.channelbags:
                for curve in channels.fcurves:
                    for key in curve.keyframe_points:key.interpolation='LINEAR'
                    curve.update()
pieces={ob['part']:ob for ob in sc.objects if ob.type=='MESH'}
for ob in pieces.values():ob.animation_data_clear()
for n in range(N+1):
    i=min(n,N-n)*(60//fps)
    a,e,F,s,u,v=data['camera'][i]
    forward=Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),-math.sin(e)))
    right=Vector((math.cos(a),-math.sin(a),0))
    up=right.cross(forward)
    base=(720-v)/(math.cos(e)*s)
    target=Vector((0,0,base*.01))+(up*(v-720)-right*(u-1280))*(.01/s)
    cam.location=target-forward*(.01*F/s)
    cam.rotation_euler=forward.to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=n+1)
    cam.keyframe_insert('rotation_euler',frame=n+1)
    cd.dof.focus_distance=.01*F/s
    cd.dof.keyframe_insert('focus_distance',frame=n+1)
    for name,ob in pieces.items():
        ob.location.z=(base+data['height'][name][i])*.01
        ob.keyframe_insert('location',index=2,frame=n+1)
for obj in [cam,cd,*pieces.values()]:linear_keys(obj)
sc.name='平滑循环 | 独立材质'
sc['说明']='相机曝光固定 +0.30 EV。末帧后的第一帧与开头重合，循环播放时不重复端点。'
sc.render.filepath='//renders/Light_'
sc.frame_set(round(fps*3.05)+1)
bpy.context.preferences.filepaths.save_version=0
if not hi:
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'平滑循环 · 3D.blend'),compress=True)
