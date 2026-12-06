"""Abrir Elfo_Combate_Animado.blend en segundo plano antes de ejecutar."""
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

folder = Path(bpy.data.filepath).parent
scene = bpy.context.scene
elf = next(o for o in scene.objects if o.type=='ARMATURE')
elf.location.x = -.83
with bpy.data.libraries.load(str(folder/'Lobo_Combate_Animado.blend'),link=False) as (src,dst):
    dst.objects = [name for name in src.objects if name in ('Rig Lobo','Hombre lobo')]
new = [o for o in dst.objects if o and o.type in ('MESH','ARMATURE')]
for obj in new:
    scene.collection.objects.link(obj)
wolf = next(o for o in new if o.type=='ARMATURE')
assert any(o.type=='MESH' and o.find_armature()==wolf for o in new)
wolf.location.x = .83
camera = scene.camera
camera.location = (-2.3,-7.6,2.05)
camera.rotation_euler = (Vector((0,-.1,1.01))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type = 'ORTHO'
scene.render.resolution_x,scene.render.resolution_y = 680,432
scene.render.resolution_percentage = 100
# Encuadrar la superficie animada en los 95 fotogramas, incluidas las garras.
meshes = [o for o in scene.objects if o.type=='MESH' and o.find_armature()]
minimum,maximum = np.full(2,np.inf),np.full(2,-np.inf)
for frame in range(1,96):
    scene.frame_set(frame)
    camera_inverse = camera.matrix_world.inverted()
    for mesh in meshes:
        obj = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        xyz = np.empty(len(obj.data.vertices)*3,dtype=np.float32)
        obj.data.vertices.foreach_get('co',xyz)
        transform = np.asarray(camera_inverse @ obj.matrix_world,dtype=np.float32)
        xy = xyz.reshape(-1,3) @ transform[:2,:3].T + transform[:2,3]
        minimum = np.minimum(minimum,xy.min(axis=0))
        maximum = np.maximum(maximum,xy.max(axis=0))
center = (minimum+maximum)*.5
extent = maximum-minimum
camera.location += camera.rotation_euler.to_quaternion() @ Vector((*center,0))
camera.data.ortho_scale = 1.13*max(extent[0],extent[1]*680/432)
scene.frame_set(1)
scene.render.engine = 'CYCLES'
scene.cycles.samples = 4
scene.cycles.use_denoising = True
scene.frame_end = 95
scene.render.fps = 30
scene.render.image_settings.media_type = 'VIDEO'
scene.render.image_settings.file_format = 'FFMPEG'
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.constant_rate_factor = 'HIGH'
scene.render.filepath = str(folder/'Midnight_Ash_Combate.mp4')
bpy.ops.render.render(animation=True)
