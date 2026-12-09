# blender -b X_anim.blend --python ver_cruces.py -- <salida.png> Accion:frame:vista [...]
# Pinta en rojo los triángulos que se cruzan (respecto al reposo) para localizar las intersecciones.
import bpy, sys, os
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(__file__))
import colision
argv = sys.argv[sys.argv.index('--') + 1:]
out = argv[0]
sc = bpy.context.scene
rig = next(o for o in sc.objects if o.type == 'ARMATURE')
mo = next(o for o in sc.objects if o.type == 'MESH' and o.parent == rig)
for m in mo.modifiers:
    if m.type == 'CORRECTIVE_SMOOTH': m.show_viewport = m.show_render = False
keep = rig.animation_data.action; rig.animation_data.action = None
for b in rig.pose.bones: b.matrix_basis.identity()
bpy.context.view_layer.update()
cu = colision.Cuerpo(rig, mo)
poly_index = {}
for p in mo.data.polygons: poly_index[tuple(p.vertices)] = p.index
red = bpy.data.materials.new('Cruce'); red.diffuse_color = (1, 0, 0, 1)
gray = bpy.data.materials.new('Gris'); gray.diffuse_color = (0.6, 0.6, 0.6, 1)
mo.data.materials.clear(); mo.data.materials.append(gray); mo.data.materials.append(red)
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
W, H = 420, 520; sc.render.resolution_x, sc.render.resolution_y = W, H
cd = bpy.data.cameras.new('C'); cd.type = 'ORTHO'; cam = bpy.data.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam
h = mo.dimensions.z
views = {'side': (1, 0, 0.08), '3q': (0.8, -1, 0.2), 'front': (0, -1, 0.1), 'back': (-0.6, 1, 0.15), 'left': (-1, 0, 0.08), 'top': (0.15, 0.3, 1)}
tiles = []
for spec in argv[1:]:
    name, f, v = spec.split(':')
    a = bpy.data.actions[name]; rig.animation_data.action = a; rig.animation_data.action_slot = a.slots[0]
    sc.frame_set(int(f))
    pairs = cu.pares(cu.coords())
    mark = set()
    for (ra, rb), s in pairs.items():
        for i, j in s:
            mark.add(poly_index[cu.polys[ra][i]]); mark.add(poly_index[cu.polys[rb][j]])
    mi = np.zeros(len(mo.data.polygons), np.int32); mi[list(mark)] = 1
    mo.data.polygons.foreach_set('material_index', mi); mo.data.update()
    print('CRUCES', spec, {'/'.join(k): len(s) for k, s in pairs.items() if s})
    d = Vector(views[v]).normalized(); tgt = Vector((0, 0.5, h * 0.15)) if v == 'top' else Vector((0, 0, h * 0.4)); cd.ortho_scale = h * (1.3 if v == 'top' else 0.9)
    cam.location = tgt + d * 6; cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    p = out + f'_{len(tiles)}.png'; sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(p); tiles.append(np.array(im.pixels[:], np.float32).reshape(H, W, 4))
img = np.concatenate(tiles, 1); res = bpy.data.images.new('s', img.shape[1], img.shape[0]); res.pixels = img.ravel()
res.filepath_raw = out; res.file_format = 'PNG'; res.save(); print('IMG', out)
