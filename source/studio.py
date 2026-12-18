import bpy, math, os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
def _arg(k,d):
    a=sys.argv; return a[a.index(k)+1] if k in a else d
HDRI=_arg('--hdri','studio_small_09'); HDRI_ROT=float(_arg('--hdri-rot','120')); HDRI_STR=float(_arg('--hdri-str','0.9')); LIGHTS=float(_arg('--lights','1.0'))
from mathutils import Vector
VIEW = 'Standard'; LOOK = 'None'
def setup(scn, cam, tgt, fwd):
    w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.85,0.87,0.95,1); bg.inputs[1].default_value = 0.045
    if HDRI:                                                   # studio HDRI (Poly Haven, CC0) as environment: richer reflections on metal and glass
        nt = w.node_tree; env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(ROOT,'assets','hdri',HDRI+'.hdr'))
        mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value[2] = math.radians(HDRI_ROT)
        nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector']); # reflections only: glossy / transmission rays see the HDRI, diffuse and camera rays keep the plain dim sky
        lp = nt.nodes.new('ShaderNodeLightPath'); mxf = nt.nodes.new('ShaderNodeMath'); mxf.operation='MAXIMUM'
        nt.links.new(lp.outputs['Is Glossy Ray'], mxf.inputs[0]); nt.links.new(lp.outputs['Is Transmission Ray'], mxf.inputs[1])
        bg2 = nt.nodes.new('ShaderNodeBackground'); nt.links.new(env.outputs['Color'], bg2.inputs[0]); bg2.inputs[1].default_value = HDRI_STR
        ms = nt.nodes.new('ShaderNodeMixShader'); out = nt.nodes['World Output']
        nt.links.new(mxf.outputs[0], ms.inputs[0]); nt.links.new(bg.outputs[0], ms.inputs[1]); nt.links.new(bg2.outputs[0], ms.inputs[2]); nt.links.new(ms.outputs[0], out.inputs['Surface'])
    right = fwd.cross(Vector((0,0,1))).normalized()
    def area(name, pos, size, power, col=(1,1,1)):
        l = bpy.data.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size=size[0]; l.size_y=size[1]; l.energy=power*LIGHTS; l.color=col
        o = bpy.data.objects.new(name,l); scn.collection.objects.link(o); o.location = pos
        o.rotation_euler = (tgt-Vector(pos)).to_track_quat('-Z','Y').to_euler(); return o
    back = Vector((fwd.x,fwd.y,0)).normalized()
    area('key',  tgt - right*38 + back*10 + Vector((0,0,45)), (11,11), 40100, (1.0,0.99,0.98))            # upper-left, slightly behind
    area('fill', tgt + right*45 - back*20 + Vector((0,0,25)), (40,40), 6500, (0.7,0.72,1.0))
    area('top',  tgt + Vector((0,0,60)), (60,60), 3000)
    area('warm', tgt + right*30 + back*45 + Vector((0,0,14)), (50,12), 2350, (1.0,0.53,0.3))      # copper kick from behind-right
    area('viol', tgt - right*45 - back*35 + Vector((0,0,12)), (50,12), 8300, (0.55,0.38,1.0))      # violet kick from front-left
