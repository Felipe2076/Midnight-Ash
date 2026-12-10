"""Blender 5.2.2. Abrir un rig de Fase 1 y ejecutar con --python.

Las acciones son blocking escalonado a 30 FPS. Las piernas se resuelven por
cinemática inversa durante la preparación y quedan editables como rotaciones FK.
"""
import math
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

scene = bpy.context.scene
rig = next(o for o in scene.objects if o.type == 'ARMATURE')
bones = rig.pose.bones
wolf = 'TailBase' in bones
character = 'Lobo' if wolf else 'Elfo'
folder = Path(__file__).resolve().parent
update = bpy.context.view_layer.update
controls = [b for b in bones if not b.name.startswith('Giro')]
rad = math.radians

# Objetivos de muñeca relativos al hombro en longitudes de brazo (X lateral,
# -Y delante, Z arriba). Cada fila combina manos, pelvis, pecho y transferencia
# de peso. El lobo abre el arco de la garra y el elfo proyecta la palma.
if wolf:
    poses = {
        'Guardia': ((.33,-.53,-.32),(-.39,-.43,-.39), -5, 8, .01,-.073),
        'Carga': ((.43,-.39,-.36),(-.82,.10,.36), 12, 22,-.07,-.12),
        'Ataque': ((.67,-.10,-.38),(.43,-.84,-.38),-12,-22, .07,-.10),
        'Salida': ((.46,-.42,-.35),(.17,-.65,-.59),-8,-13,.04,-.09),
        'Desvio': ((.24,-.65,.43),(-.62,.02,-.40),-9,-13,.07,-.13),
        'Replica': ((.56,-.22,.12),(-.20,-.86,.30),9,-19,-.015,-.068),
    }
else:
    poses = {
        'Guardia': ((.24,-.49,-.24),(-.28,-.39,-.44), -5, 9,.012,-.034),
        'Carga': ((.38,-.46,-.12),(-.52,-.06,.16), 8,18,-.041,-.058),
        'Ataque': ((.53,-.11,-.35),(-.09,-.95,.07),-9,-17,.046,-.039),
        'Salida': ((.42,-.30,-.34),(-.22,-.67,-.15),-5,-10,.02,-.04),
        'Desvio': ((.10,-.57,.32),(-.42,-.14,-.25),-10,-13,.04,-.055),
        'Replica': ((.52,-.21,.07),(.09,-.88,-.20),8,-19,-.01,-.043),
    }

def rotate_body(name, xyz):
    bone = bones[name]
    rest = bone.bone.matrix_local.to_quaternion()
    bone.rotation_quaternion = rest.inverted() @ Euler(tuple(map(rad, xyz))).to_quaternion() @ rest

def orient(bone, desired):
    local = bone.matrix_basis.to_quaternion()
    parent_rest = bone.matrix.to_quaternion() @ local.inverted()
    bone.rotation_quaternion = parent_rest.inverted() @ desired
    update()

def aim(bone, direction):
    turn = (bone.tail - bone.head).rotation_difference(direction)
    orient(bone, turn @ bone.matrix.to_quaternion())

def solve_pair(upper, lower, target, pole):
    a, b = bones[upper], bones[lower]
    start = a.head.copy()
    ray = target - start
    axis = ray.normalized()
    length = max(abs(a.length-b.length)+.0001, min(ray.length, a.length+b.length-.0001))
    offset = (a.length**2-b.length**2+length**2)/(2*length)
    bend = (pole-axis*pole.dot(axis)).normalized()
    joint = start + axis*offset + bend*math.sqrt(max(0,a.length**2-offset**2))
    aim(a, joint-start)
    aim(b, start+axis*length-b.head)

def set_pose(label):
    for b in controls:
        b.rotation_mode = 'QUATERNION'
        b.matrix_basis = Matrix.Identity(4)
    left, right, pelvis, chest, shift, depth = poses[label]
    hips = bones['Hips']
    offset = Vector((shift, -.023 if label in ('Ataque','Replica') else 0, depth))
    hips.location = hips.bone.matrix_local.to_quaternion().inverted() @ offset
    rotate_body('Hips', (3 if wolf else 0,0,pelvis))
    rotate_body('Spine', (6 if wolf else 2,-chest*.14,chest*.32))
    rotate_body('Chest', (4 if wolf else 1,chest*.10,chest*.68))
    rotate_body('Neck', (-4 if wolf else -2,0,-(pelvis+chest)*.55))
    rotate_body('Head', (0,0,-(pelvis+chest)*.30))
    if wolf:
        for name, factor in [('TailBase',.8),('TailMid',.6),('TailTip',.35)]:
            rotate_body(name,(9*factor,0,-(chest+pelvis*.5)*factor))
    update()
    for side, sign, hand_offset in [('.L',1,left),('.R',-1,right)]:
        foot = bones['Foot'+side]
        # La misma base escalonada se conserva en todas las poses de cada acción.
        target = foot.bone.head_local + Vector((sign*(.042 if wolf else .026),-sign*(.10 if wolf else .084),0))
        solve_pair('Thigh'+side,'Shin'+side,target,Vector((sign*.16,-1,0)))
        orient(foot,foot.bone.matrix_local.to_quaternion())
        assert (foot.head-target).length < .002, (label,side,foot.head,target)
        upper, lower = bones['UpperArm'+side], bones['Forearm'+side]
        raised = hand_offset[2]
        rotate_body('Shoulder'+side,(0,-sign*(4+13*max(0,raised)),sign*hand_offset[1]*7))
        update()
        wrist = upper.head + Vector(hand_offset)*(upper.length+lower.length)
        solve_pair(upper.name,lower.name,wrist,Vector((sign*.75,.24,-.91)))
        hand = bones['Hand'+side]
        # Extensión y giro de muñeca para distinguir el desvío del impacto.
        active = (side=='.L' and label=='Desvio') or (side=='.R' and label in ('Ataque','Replica'))
        hand.rotation_quaternion = Euler((rad(-12 if active else 5),rad(sign*(32 if active else 9)),rad(sign*5))).to_quaternion()
    update()

attack = [(1,'Guardia'),(9,'Carga'),(15,'Ataque'),(21,'Salida'),(32,'Guardia')]
counter = [(1,'Guardia'),(7,'Desvio'),(12,'Replica'),(18,'Salida'),(28,'Guardia')]
if wolf:
    attack = [(1,'Guardia'),(12,'Carga'),(18,'Ataque'),(26,'Salida'),(40,'Guardia')]
    counter = [(1,'Guardia'),(8,'Desvio'),(15,'Replica'),(23,'Salida'),(36,'Guardia')]
scene.render.fps,scene.render.fps_base = 30,1
camera = scene.camera
camera.location = (-2.95,-5.4,2.05)
camera.rotation_euler = (Vector((0,-.15,1.06 if wolf else .92))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.ortho_scale = 2.53 if wolf else 2.12
scene.render.resolution_x,scene.render.resolution_y = 540,520
scene.render.resolution_percentage = 100
scene.cycles.samples = 8
blocks = []
for movement, keys in [('Ataque',attack),('Contraataque',counter)]:
    action = bpy.data.actions.new(f'Poses_{character}_{movement}')
    rig.animation_data_create().action = action
    action.use_fake_user = True
    previous = {}
    for frame,label in keys:
        scene.frame_set(frame)
        set_pose(label)
        for b in controls:
            q = b.rotation_quaternion.copy()
            if b.name in previous:
                q.make_compatible(previous[b.name])
            b.rotation_quaternion = previous[b.name] = q
            b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=b.name)
        bones['Hips'].keyframe_insert(data_path='location',frame=frame,group='Hips')
        action.pose_markers.new(label).frame = frame
    bag = action.layers[0].strips[0].channelbag(rig.animation_data.action_slot)
    for curve in bag.fcurves:
        for key in curve.keyframe_points:
            key.interpolation = 'CONSTANT'
    blocks.append(action)
    for frame,label in keys:
        if label in ('Ataque','Desvio','Replica'):
            scene.frame_set(frame)
            scene.render.filepath = str(folder/f'{character}_{label}.png')
            bpy.ops.render.render(write_still=True)
rig.animation_data.action = blocks[0]
scene.frame_start,scene.frame_end = 1,attack[-1][0]
scene.frame_set(attack[2][0])
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/f'{character}_Poses_Combate.blend'),compress=True)
