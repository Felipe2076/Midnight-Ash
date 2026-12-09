# blender -b X_anim.blend --python hoja_clips.py -- <salida_prefijo> <vista> [clip ...]
# Una fila de 8 fotogramas por acción; una imagen cada 4 acciones.
import bpy, sys, os
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
out, view = argv[0], argv[1]
only = argv[2:]
sc = bpy.context.scene
rig = next(o for o in sc.objects if o.type == 'ARMATURE')
mesh = next(o for o in sc.objects if o.type == 'MESH' and o.parent == rig)
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = True
W, H = 210, 270
sc.render.resolution_x, sc.render.resolution_y = W, H
cd = bpy.data.cameras.new('C'); cd.type = 'ORTHO'
cam = bpy.data.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam
h = mesh.dimensions.z
cd.ortho_scale = h * 1.5
d = {'side': Vector((1, 0, 0.08)), '3q': Vector((0.8, -1, 0.2)), 'front': Vector((0, -1, 0.1))}[view].normalized()
tgt = Vector((0, 0, h * 0.48))
cam.location = tgt + d * 6
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
# suelo de referencia
bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, 0))
acts = [a for a in bpy.data.actions if not only or a.name.split('_', 1)[1] in only]
tmp = out + '_tmp'; os.makedirs(tmp, exist_ok=True)
rows = []
for a in acts:
    rig.animation_data.action = a
    rig.animation_data.action_slot = a.slots[0]
    f0, f1 = int(a.frame_range[0]), int(a.frame_range[1])
    frames = [round(f0 + (f1 - f0) * i / 7) for i in range(8)]
    row = []
    for f in frames:
        sc.frame_set(f)
        p = os.path.join(tmp, f'{a.name}_{f:03d}.png'); sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p)
        row.append(np.array(im.pixels[:], np.float32).reshape(H, W, 4)); bpy.data.images.remove(im)
    r = np.concatenate(row, 1); r[:, ::W, :3] = 0.15; r[:2, :, :3] = 0.0
    rows.append((a.name, r))
for k in range(0, len(rows), 4):
    chunk = rows[k:k + 4]
    img = np.concatenate([r for _, r in chunk][::-1], 0)  # Blender guarda de abajo arriba
    res = bpy.data.images.new('s', img.shape[1], img.shape[0]); res.pixels = img.ravel()
    path = f'{out}_{k // 4}.png'; res.filepath_raw = path; res.file_format = 'PNG'; res.save()
    print('HOJA', path, [n for n, _ in chunk])
