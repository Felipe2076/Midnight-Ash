"""Ejecutar sobre Elfo/Lobo_Poses_Combate.blend en Blender 5.2."""
from math import pi, radians, sin
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

scene = bpy.context.scene
rig = next(obj for obj in scene.objects if obj.type == 'ARMATURE')
bones = rig.pose.bones
animated = [b for b in bones if not b.name.startswith('Giro')]
wolf = 'TailTip' in bones
character = 'Lobo' if wolf else 'Elfo'
output = Path(__file__).resolve().parent
animation = rig.animation_data
rest = {b.name: b.bone.matrix_local.to_quaternion() for b in animated}
update = bpy.context.view_layer.update


def activate(action):
    animation.action = action
    if len(action.slots):
        animation.action_slot = action.slots[0]


def delay(name):
    if name.startswith('Tail'):
        return {'TailBase':1.3, 'TailMid':2.3, 'TailTip':3.4}[name]
    if name.startswith('Hand'):
        return 1.15
    if name.startswith('Forearm'):
        return .65
    if name in ('Neck','Head'):
        return .85 if name == 'Neck' else 1.45
    if name == 'Chest':
        return .3
    return 0


def phase(frames, time):
    i = next((j for j in range(len(frames)-1) if time <= frames[j+1]), len(frames)-2)
    u = max(0, min(1, (time-frames[i])/(frames[i+1]-frames[i])))
    return i, u, u*u*(3-2*u)


def orient(bone, desired):
    parent_frame = bone.matrix.to_quaternion() @ bone.matrix_basis.to_quaternion().inverted()
    bone.rotation_quaternion = parent_frame.inverted() @ desired
    update()


def aim(bone, direction):
    turn = (bone.tail-bone.head).rotation_difference(direction)
    orient(bone, turn @ bone.matrix.to_quaternion())


def plant(side, anchor, foot_rotation):
    thigh, shin, foot = (bones[n+side] for n in ('Thigh','Shin','Foot'))
    start = thigh.head.copy()
    ray = anchor-start
    length, axis = ray.length, ray.normalized()
    a, b = thigh.length, shin.length
    assert abs(a-b) < length < a+b, 'El tobillo supera el alcance de la pierna'
    offset = (a*a-b*b+length*length)/(2*length)
    knee = shin.head-start
    bend = (knee-axis*knee.dot(axis)).normalized()
    joint = start + axis*offset + bend*(max(0,a*a-offset*offset)**.5)
    aim(thigh,joint-start)
    aim(shin,anchor-shin.head)
    orient(foot,foot_rotation)


def key(action, frame, previous):
    for bone in animated:
        q = bone.rotation_quaternion.copy()
        if bone.name in previous:
            q.make_compatible(previous[bone.name])
        bone.rotation_quaternion = previous[bone.name] = q
        bone.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=bone.name)
    bones['Hips'].keyframe_insert(data_path='location',frame=frame,group='Hips')


clips = []
for move in ('Ataque','Contraataque'):
    source = bpy.data.actions[f'Poses_{character}_{move}']
    activate(source)
    markers = sorted(source.pose_markers,key=lambda m:m.frame)
    frames = [m.frame for m in markers]
    poses, positions = [], []
    for frame in frames:
        scene.frame_set(frame)
        poses.append({b.name:b.rotation_quaternion.copy() for b in animated})
        positions.append(bones['Hips'].location.copy())
    anchors = {side:(bones['Foot'+side].head.copy(),bones['Foot'+side].matrix.to_quaternion())
               for side in ('.L','.R')}
    # Resolver sin acción asignada evita que la evaluación reemplace una rotación
    # intermedia antes de completar la cadena de la pierna.
    animation.action = None
    samples = []
    for frame in range(1,frames[-1]+1):
        i,u,eased = phase(frames,frame)
        bones['Hips'].location = positions[i].lerp(positions[i+1],eased)
        for bone in animated:
            # El desfase se disipa antes del último fotograma de guardia.
            lag = delay(bone.name)*min(1,(frames[-1]-frame)/5)
            j,t,s = phase(frames,frame-lag)
            q = poses[j][bone.name].slerp(poses[j+1][bone.name],s)
            arc = sin(pi*t)**2
            if j in (1,2) and bone.name == 'Forearm.R':
                angle = (12 if wolf else 7) * (1 if j == 1 else -.55)
                q = q @ Quaternion((0,1,0),radians(angle*arc))
            if j == 1 and bone.name == 'UpperArm.R':
                q = q @ Quaternion((1,0,0),radians((11 if wolf else 4)*arc))
            bone.rotation_quaternion = q
        update()
        for side,(position,rotation) in anchors.items():
            plant(side,position,rotation)
        samples.append(([b.rotation_quaternion.copy() for b in animated],bones['Hips'].location.copy()))

    act = bpy.data.actions.new(f'Anim_{character}_{move}_IP')
    act.use_fake_user = True
    clips.append((move, samples, act, anchors))
    for m in markers:
        act.pose_markers.new(m.name).frame = m.frame


def write_action(action, samples):
    activate(action)
    prior = {}
    for frame,(rotations,position) in enumerate(samples,1):
        for bone,q in zip(animated,rotations):
            bone.rotation_quaternion = q
        bones['Hips'].location = position
        key(action,frame,prior)
    bag = action.layers[0].strips[0].channelbag(animation.action_slot)
    for curve in bag.fcurves:
        for k in curve.keyframe_points:
            k.interpolation = 'BEZIER'
            k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
        curve.update()


for move,samples,act,anchors in clips:
    write_action(act,samples)
    worst = 0
    # Comprobar también los medios fotogramas después de escribir las curvas.
    for half in range(2,2*len(samples)+1):
        scene.frame_set(half//2,subframe=(half%2)*.5)
        for side,(position,rotation) in anchors.items():
            foot = bones['Foot'+side]
            worst = max(worst,(foot.head-position).length)
        for name in ('Root','Hips'):
            assert all(abs(v)<100 for v in bones[name].matrix.translation)
    assert worst < .0015,(move,worst)
    print(f'{act.name}: deriva máxima del tobillo {worst*1000:.4f} mm',flush=True)

# Una tercera acción de revisión reproduce ambos clips al abrir el archivo.
first,second = clips
counter_start = 52
combined = first[1]+[first[1][-1]]*(counter_start-1-len(first[1]))+second[1]
preview = bpy.data.actions.new(f'Revision_{character}_Combate')
write_action(preview,combined)
for m in list(scene.timeline_markers):
    scene.timeline_markers.remove(m)
for move,_,act,_ in clips:
    start = 0 if move=='Ataque' else counter_start-1
    for m in act.pose_markers:
        scene.timeline_markers.new(f'{move} · {m.name}',frame=m.frame+start)
scene.frame_start,scene.frame_end = 1,len(combined)+7
scene.render.fps,scene.render.fps_base = 30,1
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output/f'{character}_Combate_Animado.blend'),compress=True)
