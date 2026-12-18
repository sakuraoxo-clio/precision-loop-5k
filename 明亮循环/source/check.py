"""Blender data and loop verification. Run with -b SCENE --python-exit-code 1 -P source/check.py."""
import bpy,bmesh,sys
from pathlib import Path
sc=bpy.context.scene
fps=sc.render.fps
count=fps*10
assert fps in (30,60)
assert (sc.frame_start,sc.frame_end,sc.render.fps_base)==(1,count,1.)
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
    assert obj.animation_data.action.frame_range[:]==(1.,float(count+1))
seq=[im for im in bpy.data.images if im.source=='SEQUENCE']
for im in bpy.data.images:
    if im.source=='FILE' and im.users>0:
        assert im.packed_file or Path(bpy.path.abspath(im.filepath)).is_file(), im.name
if seq:
    assert len(seq)==1 and fps==60
    folder=Path(bpy.path.abspath(seq[0].filepath)).parent
    assert all((folder/f'Surface_{i:04d}.png').is_file() for i in range(1,302))
    group=bpy.data.node_groups['表面采样   |   Project & test']
    tex=next(n for n in group.nodes if n.type=='TEX_IMAGE')
codes=[]
for i in range(count+1):
    sc.frame_set(i+1)
    if seq:assert tex.image_user.frame_offset+i==min(i,count-i)
    assert abs(sc.view_settings.exposure-.30)<1e-6
    codes.append((*sc.camera.location,*sc.camera.rotation_euler,sc.camera.data.dof.focus_distance,
                  *(ob.location.z for ob in pieces)))
assert codes==codes[::-1]
assert len(set(codes))==count//2+1,len(set(codes))
assert all(a!=b for a,b in zip(codes,codes[1:]))
print('Passed:',sc.name,len(pieces),'closed meshes,',len(set(ob.data.materials[0].name for ob in pieces)),'surface assignments,',len([im for im in bpy.data.images if im.packed_file]),'packed files',len(seq),'texture sequences.',len(set(codes)),'distinct poses. Exposure fixed at +0.30 EV.')
if '--probes' in sys.argv:
    dest=Path(sys.argv[sys.argv.index('--probes')+1]).resolve();dest.mkdir(exist_ok=True)
    for i in (count-1,count-28,count//2+1,count):
        sc.frame_set(i+1)
        sc.render.filepath=str(dest/f'{i:03}.png')
        bpy.ops.render.render(write_still=True)
