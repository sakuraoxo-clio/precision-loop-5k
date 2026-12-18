"""Inside Blender verify the model, the playback timing and the shader resources."""
from pathlib import Path
import bpy,bmesh
sc=bpy.context.scene
assert (sc.frame_start,sc.frame_end,sc.render.fps,sc.render.fps_base)==(1,300,30,1.)
assert (sc.render.resolution_x,sc.render.resolution_y)==(2560,1440)
assert sc.camera.data.type=='PERSP'
pieces=[obj for obj in sc.objects if obj.type=='MESH']
assert len(pieces)==len(set(obj['part'] for obj in pieces))==56
assert not any(i.source=='MOVIE' for i in bpy.data.images)
for obj in pieces:
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    assert all(e.is_manifold for e in bm.edges),obj.name
    assert bm.calc_volume(signed=True)>0.00001,obj.name
    bm.free()
    assert obj.data.materials[0].node_tree
    assert obj.animation_data.action.frame_range[:]==(1.,300.)
seq=[im for im in bpy.data.images if im.source=='SEQUENCE']
for im in bpy.data.images:
    if im.source=='FILE' and im.users>0:
        assert im.packed_file or Path(bpy.path.abspath(im.filepath)).is_file(), im.name
if seq:
    assert len(seq)==1
    folder=Path(bpy.path.abspath(seq[0].filepath)).parent
    assert all((folder/f'Surface_{i:04d}.png').is_file() for i in range(1,149))
    group=bpy.data.node_groups['表面采样   |   Project & test']
    tex=next(n for n in group.nodes if n.type=='TEX_IMAGE')
codes=[]
for i in range(300):
    sc.frame_set(i+1)
    if seq:assert tex.image_user.frame_offset+i==min(i,299-i,147)
    codes.append((*sc.camera.location,*sc.camera.rotation_euler,sc.view_settings.exposure,
                  *(ob.location.z for ob in pieces)))
assert codes==codes[::-1]
assert len(set(codes))==148,len(set(codes))
print('Passed:',sc.name,len(pieces),'closed meshes,',len(set(ob.data.materials[0].name for ob in pieces)),'surface assignments,',len([im for im in bpy.data.images if im.packed_file]),'packed files',len(seq),'texture sequences.')
