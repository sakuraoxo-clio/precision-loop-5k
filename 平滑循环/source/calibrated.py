"""Add occlusion-aware, part-space appearance samples to the physical Blender project.
Run after retime.py with --calibration on the 3D scene, both scripts in the same Blender process.
No movie, scene plane, compositing layer or camera-background image is used."""
from pathlib import Path
import bpy, sys, math, json, bisect, time
from math import sin,cos
from mathutils import Vector
src=Path(__file__).resolve().parent;root=src.parent
sc=bpy.context.scene
assert sc.frame_end==600 and sc.render.fps==60
A=json.load(open(src/'motion.json'));plan=json.load(open(src/'atlas.json'))
W=plan['width'];H=plan['height'];keys=plan['indices']
print('Planning',len(keys),'poses',flush=True)
def table(frame):
 i=min(frame-1,601-frame)
 return i,i
frames={i:table(i) for i in range(1,602)}
changes=[i for i in frames if i==1 or frames[i][1]!=frames[i-1][1]]
def curves(nt):
 if not nt.animation_data:return
 for l in nt.animation_data.action.layers:
  for s in l.strips:
   for bag in s.channelbags:
    for c in bag.fcurves:
     for k in c.keyframe_points:k.interpolation='CONSTANT'
     c.update()
def typeid(kind):return {'V':'NodeSocketVector','C':'NodeSocketColor','F':'NodeSocketFloat','S':'NodeSocketShader'}[kind]
def group(title,inp,out):
 g=bpy.data.node_groups.new(title,'ShaderNodeTree')
 for mode,values in [('INPUT',inp),('OUTPUT',out)]:
  for name,kind in values:g.interface.new_socket(name=name,in_out=mode,socket_type=typeid(kind))
 return g
def new(g,typ,pos,label=''):
 n=g.nodes.new(typ);n.location=pos;n.width=177
 if label:n.label=label
 return n
def setv(g,port,val):
 if isinstance(val,bpy.types.NodeSocket):g.links.new(val,port)
 else:port.default_value=val
def vm(g,op,a,b,pos):
 n=new(g,'ShaderNodeVectorMath',pos);n.operation=op
 setv(g,n.inputs[0],a);setv(g,n.inputs[3 if op=='SCALE' else 1],b)
 return n.outputs[1 if op=='DOT_PRODUCT' else 0]
def sm(g,op,a,b,pos):
 n=new(g,'ShaderNodeMath',pos);n.operation=op
 setv(g,n.inputs[0],a)
 if b!=None:setv(g,n.inputs[1],b)
 return n.outputs[0]
def join(g,x,y,pos):
 n=new(g,'ShaderNodeCombineXYZ',pos)
 setv(g,n.inputs[0],x);setv(g,n.inputs[1],y);return n.outputs[0]
def val(g,pos,lab):return new(g,'ShaderNodeValue',pos,lab).outputs[0]
def key(port,v,f):
 port.default_value=v;port.keyframe_insert('default_value',frame=f)
def anchor(side):
 g=group('表面采样   |   Project & test',[('局部坐标','V'),('零件位置','V'),('图块偏移','V'),('图块中心','V'),('半宽高','V')],[('辐射色','C'),('可见','F')])
 srcN=new(g,'NodeGroupInput',(-1900,200))
 outN=new(g,'NodeGroupOutput',(1330,90))
 p=vm(g,'ADD',srcN.outputs[0],srcN.outputs[1],(-1660,470))
 def axis(y,l):
  v=new(g,'ShaderNodeVectorMath',(-1410,y),l);v.operation='DOT_PRODUCT';g.links.new(p,v.inputs[0])
  return v.inputs[1],v.outputs['Value']
 px,x=axis(740,'横向');py,y=axis(490,'竖向');pz,z=axis(240,'深度')
 ybias=val(g,(-1410,-30),'画心偏移')
 d0=val(g,(-1410,-170),'相机距离')
 q=sm(g,'ADD',z,d0,(-1180,125))
 k=sm(g,'DIVIDE',17777.78,q,(-955,115))
 xy=join(g,x,sm(g,'ADD',y,ybias,(-1180,410)),(-950,620))
 screen=vm(g,'SCALE',xy,k,(-714,515))
 texel=vm(g,'ADD',screen,srcN.outputs[2],(-505,500))
 uv=vm(g,'MULTIPLY',texel,(1/W,1/H,0),(-281,505))
 bg=vm(g,'SUBTRACT',texel,srcN.outputs[3],(-275,-200))
 dist=vm(g,'ABSOLUTE',bg,(0,0,0),(-55,-200))
 ex=vm(g,'SUBTRACT',dist,srcN.outputs[4],(161,-201))
 split=new(g,'ShaderNodeSeparateXYZ',(380,-210));g.links.new(ex,split.inputs[0])
 limit=sm(g,'MAXIMUM',split.outputs[0],split.outputs[1],(582,-227))
 inbox=sm(g,'LESS_THAN',limit,2.8,(805,-221))
 image=bpy.data.images.load(str(root/'校准材质'/'Surface_0001.png'),check_existing=False)
 image.source='SEQUENCE';image.alpha_mode='CHANNEL_PACKED';image.colorspace_settings.name='sRGB'
 image.name='辐射与深度  ·  301 poses';image.filepath='//校准材质/Surface_0001.png'
 tx=new(g,'ShaderNodeTexImage',(-30,533),'分件辐射图   •   RGB + Depth')
 tx.image=image;tx.extension='CLIP';tx.interpolation='Linear';tx.width=209
 tx.image_user.frame_start=1;tx.image_user.frame_duration=601;tx.image_user.use_auto_refresh=True
 g.links.new(uv,tx.inputs[0])
 # Encoded depth in channel 4. Permit subpixel mixing in the depth discontinuity guard band.
 dep=sm(g,'DIVIDE',sm(g,'ADD',z,24,(-725,-35)),65,(-515,-40))
 diff=sm(g,'SUBTRACT',dep,tx.outputs['Alpha'],(245,131))
 dz=sm(g,'ABSOLUTE',diff,None,(468,114))
 hit=sm(g,'LESS_THAN',dz,.037,(698,90))
 valid=sm(g,'MULTIPLY',hit,inbox,(1032,35))
 g.links.new(tx.outputs['Color'],outN.inputs[0]);g.links.new(valid,outN.inputs[1])
 for f in changes:
  i=keys[frames[f][side]];a,e,F,k,u,v=A['camera'][i]
  for port,vec in ((px,(cos(a),-sin(a),0)),(py,(sin(a)*sin(e),cos(a)*sin(e),cos(e))),(pz,(sin(a)*cos(e),cos(a)*cos(e),-sin(e))),(ybias,(720-v)*.01/k),(d0,F*.01/k)):key(port,vec,f)
 for f in frames:
  tx.image_user.frame_offset=frames[f][side]+1-f
  tx.image_user.keyframe_insert('frame_offset',frame=f)
 curves(g);return g
projector=anchor(1)
inputs=[('真实材质','S'),('位置','V'),('贴图平移','V'),('边界中心','V'),('边界半径','V')]
g=group('原机位   |   表面校准',inputs,[('表面','S')])
sinp=new(g,'NodeGroupInput',(-995,330));sout=new(g,'NodeGroupOutput',(988,140))
co=new(g,'ShaderNodeTexCoord',(-995,685),'物体坐标')
proj=new(g,'ShaderNodeGroup',(-707,566))
proj.node_tree=projector;proj.width=244
g.links.new(co.outputs['Object'],proj.inputs[0])
for l in range(4):g.links.new(sinp.outputs[1+l],proj.inputs[l+1])
exposure=val(g,(-641,-13),'曝光补偿')
exposure.default_value=2.**(-sc.view_settings.exposure)
light=new(g,'ShaderNodeEmission',(-75,516),'多帧融合的表面亮度')
g.links.new(proj.outputs[0],light.inputs[0]);g.links.new(exposure,light.inputs[1])
path=new(g,'ShaderNodeLightPath',(-376,160))
fac=sm(g,'MULTIPLY',proj.outputs[1],path.outputs['Is Camera Ray'],(-118,219))
override=val(g,(147,5),'表面校准占比   0 – 1')
override.node.name='校准占比';override.default_value=1.
active=sm(g,'MULTIPLY',fac,override,(202,264))
mxsh=new(g,'ShaderNodeMixShader',(598,242),'光照校准与物理材质')
for p,o in enumerate([active,sinp.outputs[0],light.outputs[0]]):g.links.new(o,mxsh.inputs[p])
g.links.new(mxsh.outputs[0],sout.inputs[0]);curves(g)
# Each material carries its own sparse transform curves, so modifying geometry or transforms moves its surface samples with it.
for ob in list(sc.objects):
 if ob.type!='MESH':continue
 name=ob['part'];idx=plan['names'].index(name)
 m=ob.data.materials[0].copy();ob.data.materials[0]=m
 m.name='校准 / '+ob.name;m.cycles.emission_sampling='NONE'
 nt=m.node_tree
 out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
 old=out.inputs['Surface'].links[0].from_socket
 node=new(nt,'ShaderNodeGroup',(585,270),'校准贴图  ·  '+name)
 node.node_tree=g;node.width=238
 out.location=(914,256)
 nt.links.new(old,node.inputs[0]);nt.links.new(node.outputs[0],out.inputs[0])
 for f in changes:
  for side in [1]:
   k=frames[f][side];i=keys[k];z=A['height'][name][i]
   ox,oy,x,y,w,h=plan['maps'][k][idx]
   data=[(ob.location.x,ob.location.y,z*.01),(ox+1280,H-oy-720,0),(ox+x+w*.5,H-oy-y-h*.5,0),(w*.5,h*.5,0)]
   for col,v in enumerate(data):key(node.inputs[(side-1)*4+1+col],v,f)
 curves(nt)
sc.name='平滑循环  |  原机位 60 fps'
sc['说明']='独立网格，局部坐标重投影。301 组经深度筛选的表面光照图以相对路径读取，保留旁边的“校准材质”文件夹。'
sc['匹配方式']='材质节点组“原机位 | 表面校准”中的校准占比为 1。改机位、改灯光时用配套 3D 工程。'
sc.render.filepath='//renders/Calibrated_'
sc.camera.data.dof.use_dof=False
# Crop the dark border in the initial surface samples. Projector focal length stays at 250 mm.
sc.camera.data.lens=258.0
sc.cycles.samples=6;sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=False;sc.cycles.device='CPU'
sc.render.filter_size=.82;sc.render.dither_intensity=.38
sc.frame_set(185)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'平滑循环 · 原机位.blend'),compress=True)
print('Ready',flush=True)
