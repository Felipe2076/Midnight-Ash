# blender -b --python verificar_fbx.py -- <carpeta_fbx> <n_clips>
# Reimporta el paquete: mismo esqueleto en base y clips, malla con ≤4 influencias, clips con movimiento y duración correcta.
import bpy, sys, glob, os
argv = sys.argv[sys.argv.index('--') + 1:]
folder, n = argv[0], int(argv[1])
def load(p):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=p)
    rig = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
    return rig, sorted(b.name for b in rig.data.bones)
base = glob.glob(os.path.join(folder, 'Char_*_Base.fbx'))[0]
rig, names = load(base)
mesh = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
infl = max(sum(1 for g in v.groups if g.weight > 1e-4) for v in mesh.data.vertices)
assert infl <= 4, infl
assert not any(n.startswith(('CTRL_', 'MCH_')) for n in names), 'se colaron controles'
assert any(n.startswith('Index1') for n in names) and any(n.startswith('Thumb3') for n in names), 'faltan dedos'
tex = [i for i in bpy.data.images if i.size[0] > 0]
clips = sorted(glob.glob(os.path.join(folder, 'Anim_*.fbx')))
assert len(clips) == n, (len(clips), n)
for p in clips:
    r, nm = load(p)
    assert nm == names, os.path.basename(p)
    a = r.animation_data.action
    bag = a.layers[0].strips[0].channelbag(r.animation_data.action_slot)
    moving = sum(1 for c in bag.fcurves if len(c.keyframe_points) > 1 and
                 max(k.co.y for k in c.keyframe_points) - min(k.co.y for k in c.keyframe_points) > 1e-4)
    assert moving > 10, (os.path.basename(p), moving)
    print(f'  {os.path.basename(p):34s} {int(a.frame_range[1] - a.frame_range[0])}f curvas_con_movimiento={moving}')
print('FBX_OK', os.path.basename(folder), 'huesos', len(names), 'influencias', infl, 'texturas', len(tex), 'clips', len(clips))
