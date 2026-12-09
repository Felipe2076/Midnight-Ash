# blender -b <P>_anim.blend --python export_v4.py -- <carpeta_salida>
# Un FBX base (malla + esqueleto de deformación) y un FBX por clip (solo esqueleto, horneado con IK y resortes).
import bpy, sys, os
from mathutils import Matrix
argv = sys.argv[sys.argv.index('--') + 1:]
out = argv[0]; os.makedirs(out, exist_ok=True)
sc = bpy.context.scene; sc.render.fps = 30
rig = next(o for o in sc.objects if o.type == 'ARMATURE')
mesh = next(o for o in sc.objects if o.type == 'MESH' and o.parent == rig)
actor = rig.name.replace('Rig ', '')
actions = sorted(bpy.data.actions, key=lambda a: a.name)
ad = rig.animation_data
for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
ad.action = None
for b in rig.pose.bones: b.matrix_basis = Matrix.Identity(4)
for o in sc.objects: o.select_set(False)
opts = dict(use_selection=True, axis_forward='-Z', axis_up='Y', add_leaf_bones=False, use_armature_deform_only=True,
            bake_anim_simplify_factor=0.0, bake_anim_force_startend_keying=True)
rig.select_set(True); mesh.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.fbx(filepath=os.path.join(out, f'Char_{actor}_Base.fbx'), object_types={'ARMATURE', 'MESH'}, bake_anim=False,
                         path_mode='COPY', embed_textures=True, **opts)
mesh.select_set(False)
for a in actions:
    ad.action = a; ad.action_slot = a.slots[0]
    sc.frame_start, sc.frame_end = int(a.frame_range[0]), int(a.frame_range[1])
    sc.frame_set(sc.frame_start)
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, f'Anim_{a.name}_IP.fbx'), object_types={'ARMATURE'}, bake_anim=True,
                             bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, **opts)
print('EXPORTADO', out, len(actions) + 1)
