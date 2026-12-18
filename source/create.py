"""Blender 5.3. Execute with --background --factory-startup --python source/create.py
Optional: -- --test 0,60,97 --width 1280 --spp 12"""
import bpy, bmesh, sys, os, time, math, json
from mathutils import Vector
from pathlib import Path
src=Path(__file__).resolve().parent
root=src.parent
sys.path.insert(0,str(src))
import surfaces,studio
def arg(flag,default):return sys.argv[sys.argv.index(flag)+1] if flag in sys.argv else default
def read(n):return json.load(open(src/n))
def config(scn,spp):
 scn.render.engine='CYCLES'; scn.cycles.samples=spp;scn.cycles.use_denoising=True
 scn.cycles.max_bounces=9;scn.cycles.diffuse_bounces=3;scn.cycles.glossy_bounces=5;scn.cycles.transmission_bounces=8
 scn.cycles.caustics_reflective=False;scn.cycles.caustics_refractive=False;scn.cycles.sample_clamp_indirect=6
 scn.cycles.use_adaptive_sampling=True;scn.cycles.adaptive_threshold=.028
 scn.render.use_persistent_data=True
 try:
  pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='METAL';pr.get_devices()
  for dev in pr.devices:dev.use=dev.type=='METAL'
  if any(dev.use for dev in pr.devices):scn.cycles.device='GPU'
 except Exception as ex: print(ex)
def organize(nt):
 output=[k for k in nt.nodes if k.type in ('OUTPUT_MATERIAL','OUTPUT_WORLD','GROUP_OUTPUT')]
 dep={}
 def walk(n,d):
  if dep.get(n,-1)>=d:return
  dep[n]=d
  for k in n.inputs:
   for link in k.links:walk(link.from_node,d+1)
 for n in output:walk(n,0)
 for d in sorted(set(dep.values())):
  y=320
  for n in [n for n in dep if dep[n]==d]:
   n.location=(430-320*d,y);n.width=220 if n.type in ('TEX_IMAGE','VALTORGB','GROUP','BSDF_PRINCIPLED') else 170
   if n.type=='BSDF_PRINCIPLED':
    for inp in n.inputs:
     if not inp.is_linked and inp.name not in ['Base Color','Roughness','Metallic','IOR','Transmission Weight','Subsurface Weight']: inp.hide=True
   y-={'BSDF_PRINCIPLED':670,'TEX_IMAGE':400,'TEX_NOISE':500,'TEX_VORONOI':470,'MAPPING':490,'VALTORGB':335,'NEW_GEOMETRY':380,'LIGHT_PATH':453,'TEX_COORD':320,'BUMP':290,'MIX':298,'MAP_RANGE':350}.get(n.type,260)
 for n in list(nt.nodes):
  if n not in dep:nt.nodes.remove(n)
def curves(id):
 if not id.animation_data or not id.animation_data.action:return
 for l in id.animation_data.action.layers:
  for st in l.strips:
   for bag in st.channelbags:
    for fc in bag.fcurves:
     for k in fc.keyframe_points:k.interpolation='LINEAR'
     fc.update()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.name='01   精密拼合  |  Cycles'
sc.render.fps=30;sc.frame_start=1;sc.frame_end=300
sc.render.resolution_x=2560;sc.render.resolution_y=1440;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.compression=18
sc.render.filepath='//renders/Cycles_'
sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
config(sc,48)
def collection(t):
 c=bpy.data.collections.new(t);sc.collection.children.link(c);return c
shell=collection('01   主型材   /   Profiles')
pins=collection('02   升降件   /   Inlays')
stage=collection('03   摄影棚   /   Studio')
anim=read('animation.json')
geo=read('profiles.json')
K=anim['height']; camdata=anim['camera']; U=.01
M=surfaces.make_all()
colors={'alu_copper':'918f93','anod_violet':'b5c9e7','anod_violet2':'ab9ce1','irid':'ceb4ae','glass_red':'bf2b13','glass_blue':'161446','glass_violet':'6137cd','wine':'634d62','lime':'b8df62','terrazzo':'cebdd9','blue_plastic':'353bc9','pink_frost':'efc2ed','olive_dark':'424523','chrome':'75819a','lime_white':'d2efa9','olive_matte':'5b7027','red_matte':'ec470b','teal':'26886c','red_satin':'ac3e26','glitter_green':'5c7839','gear_violet':'cd9c8d','alu_dark':'333237','anod_dark':'58546c','alu_dark_tex':'64636b','wax_white':'f7e9d8','khaki':'61724f','stone':'918762','alu_blast':'c8c6c5','cream_speck':'e0cfab','cream':'f3dfb1','bronze':'a57b6e','slate':'72858c'}
for code,m in M.items():
 rgb=bytes.fromhex(colors.get(code,'b2b0aa'))
 m.diffuse_color=(*(pow(v/255,2.2) for v in rgb),1)
 m['surface']=code
 organize(m.node_tree)
 if hasattr(m,'cycles'):m.cycles.emission_sampling='NONE'
def ind(f):return min(f-1,300-f)
def base(i):
 a,e,f,s,u,v=camdata[i]
 return (720-v)/(math.cos(e)*s)
def build(n,p):
 xy=p['xy'];d=p['depth'];b=p['bevel']; nv=len(xy)
 cx=(max(x for x,y in xy)+min(x for x,y in xy))/2;cy=(max(y for x,y in xy)+min(y for x,y in xy))/2
 # Top rim as concentric closed profile rings. Each corner has independent clearance.
 seg=5
 v=[]
 for j in range(seg+1):
  a=math.pi*.5*j/seg
  for (x,y),(nx,ny,r) in zip(xy,p['roundover']):
   v.append(((x-cx+nx*(1-math.sin(a)))*U,(cy-y-ny*(1-math.sin(a)))*U,(math.cos(a)-1)*r*U))
 bottom=(seg+1)*nv
 v.extend([((x-cx)*U,(cy-y)*U,-d*U) for x,y in xy])
 faces=[(c,b,a) for a,b,c in p['crown']]+[(a+bottom,b+bottom,c+bottom) for a,b,c in p['cap']]
 k=0
 for end in p['ends']:
  for j in range(k,end):
   i=j+1 if j+1<end else k
   for layer in range(seg+1):
    a=j+layer*nv;b=i+layer*nv
    faces.append((a,b,b+nv,a+nv))
  k=end
 me=bpy.data.meshes.new(n+'  ·  closed profile')
 me.from_pydata(v,[],faces);me.update()
 bm=bmesh.new();bm.from_mesh(me);bm.normal_update()
 bmesh.ops.dissolve_limit(bm,angle_limit=.00015,verts=[],edges=[e for e in bm.edges if all(abs(f.normal.z)>.99999 for f in e.link_faces)])
 bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
 if not all(e.is_manifold for e in bm.edges):raise RuntimeError('Open boundary '+n)
 for f in bm.faces:f.smooth=True
 bm.to_mesh(me);bm.free();me.update()
 ob=bpy.data.objects.new(p['title'],me)
 (shell if p['group']==1 else pins).objects.link(ob)
 ob['part']=n;ob['pitch']=4.5;ob.location=(cx*U,-cy*U,0)
 ob.data.materials.append(M[p['mat']])
 wn=ob.modifiers.new('型材法线  ·  Weighted normals','WEIGHTED_NORMAL');wn.keep_sharp=True;wn.weight=35
 for f in range(1,301):
  i=ind(f);ob.location.z=(base(i)+K[n][i])*U
  ob.keyframe_insert('location',index=2,frame=f)
 curves(ob)
 return ob
obs={n:build(n,p) for n,p in geo.items()}
cd=bpy.data.cameras.new('长焦  ·  36 mm sensor');cd.type='PERSP';cd.lens=250;cd.sensor_width=36;cd.sensor_fit='HORIZONTAL'
cd.clip_start=1;cd.clip_end=700
camera=bpy.data.objects.new('主相机  ·  轨道推近',cd);stage.objects.link(camera);sc.camera=camera
for f in range(1,301):
 i=ind(f); a,e,F,s,u,v=camdata[i]
 forward=Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),-math.sin(e)))
 right=Vector((math.cos(a),-math.sin(a),0))
 up=right.cross(forward)
 target=Vector((0,0,base(i)*U))+(up*(v-720)-right*(u-1280))*(U/s)
 camera.location=target-forward*(U*F/s)
 camera.rotation_euler=forward.to_track_quat('-Z','Y').to_euler()
 camera.keyframe_insert('location',frame=f);camera.keyframe_insert('rotation_euler',frame=f)
 cd.dof.focus_distance=F/s*U;cd.dof.keyframe_insert('focus_distance',frame=f)
 # exposure in stops
 j=max(0,min(1,(i-1)/61)); j=j*j*(3-2*j)
 sc.view_settings.exposure=-1.76*(1-j)+.17
 sc.view_settings.keyframe_insert('exposure',frame=f)
curves(camera);curves(cd);curves(sc)
cd.dof.use_dof=True;cd.dof.aperture_fstop=.28;cd.dof.aperture_blades=9
studio.setup(sc,camera,Vector((0,0,0)),forward)
organize(sc.world.node_tree)
for ob in list(sc.collection.objects):
 if ob.type=='LIGHT':stage.objects.link(ob);sc.collection.objects.unlink(ob)
for f,t in [(1,'转入'),(31,'错层展开'),(61,'双晶上升'),(93,'琥珀芯出槽'),(117,'升至顶点'),(148,'平齐'),(153,'回程'),(240,'回落'),(300,'循环')]:sc.timeline_markers.new(t,frame=f)
for sn in bpy.data.screens:
 for ar in sn.areas:
  if ar.type=='VIEW_3D':
   vp=ar.spaces.active;vp.region_3d.view_distance=40;vp.region_3d.view_perspective='CAMERA';vp.region_3d.view_camera_zoom=11
   vp.clip_end=1100;vp.overlay.show_overlays=False;vp.shading.type='SOLID';vp.shading.color_type='MATERIAL';vp.shading.light='STUDIO';vp.shading.show_cavity=True
   vp.shading.cavity_type='BOTH';vp.shading.studio_light='paint.sl'
sc.frame_set(102)
sc['说明']='独立封闭实体，30 fps。第 1 帧对应原片第 0 帧。视口为材质识别色，F12 查看光追结果。'
sc['匹配方式']='透视相机与每件的 Z 轴关键帧。原视频不参与本场景渲染。'
bpy.context.preferences.filepaths.save_version=0
if '--save' in sys.argv:
 bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(root/'精密拼合 · 3D.blend'),compress=True)
if '--test' in sys.argv:
 w=int(arg('--width','960'));sc.render.resolution_x=w;sc.render.resolution_y=w*9//16
 sc.cycles.samples=int(arg('--spp','8'))
 for i in map(int,arg('--test','100').split(',')):
  sc.frame_set(i+1);sc.render.filepath=str(root/'.work'/('m%03d.png'%i))
  t=time.time();bpy.ops.render.render(write_still=True);print('DONE',i,time.time()-t,flush=True)
