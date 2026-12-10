# blender -b X.blend --python muestra_seq.py -- <carpeta> <vista> <encuadre> Accion:repeticiones [...]
# Renderiza secuencias PNG con cámara fija (misma para V3 y V5) para componer videos de muestra.
import bpy, sys, os
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
out, view, frame = argv[0], argv[1], argv[2]
sc = bpy.context.scene; sc.render.fps = 30
rig = next(o for o in sc.objects if o.type == 'ARMATURE')
mesh = next(o for o in sc.objects if o.type == 'MESH' and o.parent == rig)
for o in sc.objects:
    if o not in (rig, mesh) and o.type in {'MESH', 'CURVE', 'EMPTY', 'FONT'}: o.hide_render = True
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = True; sh.show_shadows = True
sc.render.resolution_x = sc.render.resolution_y = 640
sc.render.image_settings.file_format = 'PNG'
h = mesh.dimensions.z
cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.type = 'ORTHO'
d = Vector({'3q': (0.8, -1, 0.18), 'side': (1, 0, 0.08), 'front': (0, -1, 0.1)}[view]).normalized()
if frame == 'cuerpo':
    tgt = Vector((0, 0, h * 0.5)); cd.ortho_scale = h * 1.25
elif frame == 'piernas':
    tgt = Vector((0, 0, h * 0.27)); cd.ortho_scale = h * 0.7
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
manos = frame == 'manos'
if manos: cd.ortho_scale = h * 0.3
n = 0
os.makedirs(out, exist_ok=True)
for spec in argv[3:]:
    name, reps = spec.split(':')
    a = bpy.data.actions.get(name)
    if a is None: continue
    rig.animation_data.action = a; rig.animation_data.action_slot = a.slots[0]
    f0, f1 = int(a.frame_range[0]), int(a.frame_range[1])
    for r in range(int(reps)):
        for f in range(f0, f1 if (r < int(reps) - 1) else f1 + 1):
            sc.frame_set(f)
            if manos:  # la cámara sigue a la mano derecha
                hb = rig.pose.bones['Hand.R']; tgt = rig.matrix_world @ ((hb.head + hb.tail) / 2)
            cam.location = tgt + d * 6; cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
            n += 1; sc.render.filepath = os.path.join(out, f'{n:04d}.png'); bpy.ops.render.render(write_still=True)
print('SEQ', out, n)
