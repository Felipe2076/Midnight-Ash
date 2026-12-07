"""Aplicar sobre la versión de Parry creada por separar_parry.py."""
from pathlib import Path
from math import sin, pi, radians
import bpy
from mathutils import Quaternion

scene = bpy.context.scene
rig = next(o for o in scene.objects if o.type=='ARMATURE')
bones = rig.pose.bones
wolf = 'TailTip' in bones
name = 'Lobo' if wolf else 'Elfo'
action = bpy.data.actions[f'Anim_{name}_Parry_IP']
reply = bpy.data.actions[f'Anim_{name}_Replica_IP']
contact = action.pose_markers['Desvio'].frame
end = int(action.frame_range.y)
def select(a, frame):
    rig.animation_data.action = a
    rig.animation_data.action_slot = a.slots[0]
    scene.frame_set(frame)
def matrices():
    return [b.matrix.copy() for b in bones]
select(reply,1)
branch = matrices()
select(action,1)
guard = matrices()
targets = [b for b in bones if not b.name.startswith('Giro')]
# Acelerar el frenado del tren inferior y conservar el último balanceo de cola.
# El codo del elfo inicia el regreso antes que la mano.
frames = {}
for frame in range(contact+1,end):
    u = (frame-contact)/(end-contact)
    entries = []
    for b in targets:
        part = b.name.split('.')[0]
        lead = 0
        if wolf and part in ('Hips','Thigh','Shin','Foot','Toe'):
            lead = .52
        elif not wolf and b.name=='Forearm.L':
            lead = .58
        elif not wolf and b.name=='Hand.L':
            lead = -.50
        t = contact+(end-contact)*(u+lead*u*(1-u))
        scene.frame_set(int(t),subframe=t-int(t))
        q = b.rotation_quaternion.copy()
        pos = b.location.copy()
        if wolf:
            arcs = {'UpperArm.L':((0,0,1),-18,.30),'Forearm.L':((1,0,0),-12,.42),
                    'Chest':((0,0,1),10,.37),'TailBase':((0,0,1),-12,.43),
                    'TailMid':((0,0,1),-17,.57),'TailTip':((0,0,1),-22,.69)}
        else:
            arcs = {'UpperArm.L':((0,1,0),10,.32),'Forearm.L':((1,0,0),14,.43),
                    'Hand.L':((0,1,0),25,.63),'Chest':((0,0,1),-4,.41)}
        if b.name in arcs:
            axis,angle,peak = arcs[b.name]
            x = u/peak if u<=peak else (1-u)/(1-peak)
            pulse = sin(pi*.5*x)**2
            # Ejes de la armadura para la trayectoria y eje longitudinal local para la muñeca.
            offset = Quaternion(axis,radians(angle*pulse))
            if part!='Hand':
                rest = b.bone.matrix_local.to_quaternion()
                offset = rest.inverted() @ offset @ rest
            q = q @ offset
        entries.append((q,pos))
    frames[frame] = entries
for frame,entries in frames.items():
    for b,(q,pos) in zip(targets,entries):
        b.rotation_quaternion = q
        b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=b.name)
        if b.name=='Hips':
            b.location = pos
            b.keyframe_insert(data_path='location',frame=frame,group=b.name)
def verify(frame, expected):
    scene.frame_set(frame)
    assert max(abs(v[i][j]-w[i][j]) for v,w in zip(matrices(),expected)
               for i in range(4) for j in range(4)) < .00002
verify(contact,branch)
verify(end,guard)
scene.frame_set(1)
feet=[bones['Toe'+side] for side in ('.L','.R')]
anchors=[b.tail.copy() for b in feet]
drift=0
for i in range(2,end*2+1):
    scene.frame_set(i//2,subframe=(i%2)*.5)
    drift=max(drift,*[(b.tail-p).length for b,p in zip(feet,anchors)])
print('Deriva de puntas (mm):',drift*1000)
assert drift < .002
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).resolve().parent/f'{name}_Parry.blend'),compress=True)
