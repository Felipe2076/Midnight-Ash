"""Separar parry y réplica del contraataque original de Midnight Ash."""
import math
from pathlib import Path
import bpy

scene = bpy.context.scene
rig = next(o for o in scene.objects if o.type == 'ARMATURE')
actor = 'Lobo' if 'TailTip' in rig.pose.bones else 'Elfo'
anim = rig.animation_data
source = bpy.data.actions[f'Anim_{actor}_Contraataque_IP']
contact = source.pose_markers['Desvio'].frame
impact = source.pose_markers['Replica'].frame
last = int(source.frame_range.y)
dest = Path(__file__).resolve().parent
controls = [b for b in rig.pose.bones if not b.name.startswith('Giro')]

def bake(label, times, markers):
    anim.action = source
    anim.action_slot = source.slots[0]
    samples = []
    for t in times:
        scene.frame_set(math.floor(t), subframe=t-math.floor(t))
        samples.append(([b.rotation_quaternion.copy() for b in controls],
                        rig.pose.bones['Hips'].location.copy()))
    action = bpy.data.actions.new(f'Anim_{actor}_{label}_IP')
    action.use_fake_user = True
    anim.action = action
    for frame,(angles,position) in enumerate(samples,1):
        for bone,q in zip(controls,angles):
            bone.rotation_quaternion = q
            bone.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=bone.name)
        hips = rig.pose.bones['Hips']
        hips.location = position
        hips.keyframe_insert(data_path='location',frame=frame,group='Hips')
    for name,frame in markers:
        action.pose_markers.new(name).frame = frame
    return action

recovery = 14 if actor=='Lobo' else 10
times = list(range(1,contact+1))
for k in range(1,recovery+1):
    u = k/recovery
    times.append(contact-(contact-1)*u*u*(3-2*u))
parry = bake('Parry', times, [('Inicio',1),('Desvio',contact),('Guardia',len(times))])
riposte = bake('Replica', range(contact,last+1), [('Enlace',1),('Impacto',impact-contact+1)])
def snapshot(action,frame):
    anim.action = action
    anim.action_slot = action.slots[0]
    scene.frame_set(frame)
    return [b.matrix.copy() for b in rig.pose.bones]
def compare(a,b):
    assert max(abs(x[i][j]-y[i][j]) for x,y in zip(a,b) for i in range(4) for j in range(4)) < 1e-5
compare(snapshot(parry,contact),snapshot(riposte,1))
compare(snapshot(parry,1),snapshot(parry,len(times)))
for marker in list(scene.timeline_markers):
    scene.timeline_markers.remove(marker)
for marker in parry.pose_markers:
    scene.timeline_markers.new(marker.name,frame=marker.frame)
scene.frame_start,scene.frame_end=1,len(times)
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest/f'{actor}_Parry.blend'),compress=True)
