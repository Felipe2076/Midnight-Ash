# blender -b <Props.blend> --python Art/Blender/V5/Mapa/hoja_props.py -- <salida.png>
# Los adornos del mapa en fila, en tres cuartos (Eevee, con llamas y brasas encendidas).
import bpy, sys, math
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1:][0]
sc = bpy.context.scene
objs = [o for o in sc.objects if o.type == 'MESH']
puesto = next(o for o in objs if o.name.startswith('Puesto'))
resto = [o for o in objs if o is not puesto]
puesto.hide_render = True   # el puesto tiene su propia vista (Docs/Capturas/Puesto_Herrero.png)
x = 0.0
for o in resto:
    xs = [v.co.x for v in o.data.vertices]; ys = [v.co.y for v in o.data.vertices]
    ancho = max(xs) - min(xs)
    o.location = (x + ancho / 2 - (max(xs) + min(xs)) / 2, 0.6 - (max(ys) + min(ys)) / 2, 0)
    x += ancho + 0.35
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
centro = Vector((x / 2 - 0.5, 0.3, 0.8)); cam.data.lens = 27
cam.location = centro + Vector((-1.5, -9.0, 3.6)); cam.rotation_euler = (centro - cam.location).to_track_quat('-Z', 'Y').to_euler()
for nombre, r, e in (('Sol', (52, 0, -35), 3.0), ('Relleno', (65, 0, 150), 0.8)):
    l = bpy.data.objects.new(nombre, bpy.data.lights.new(nombre, 'SUN')); sc.collection.objects.link(l)
    l.rotation_euler = [math.radians(a) for a in r]; l.data.energy = e
suelo = bpy.data.meshes.new('Suelo'); suelo.from_pydata([(-5, -5, 0), (x + 3, -5, 0), (x + 3, 6, 0), (-5, 6, 0)], [], [(0, 1, 2, 3)])
so = bpy.data.objects.new('Suelo', suelo); sc.collection.objects.link(so)
ms = bpy.data.materials.new('Suelo'); ms.use_nodes = True; ms.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.08, 0.075, 0.07, 1); suelo.materials.append(ms)
w = bpy.data.worlds.new('F'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.03, 0.035, 0.05, 1)
sc.render.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'AgX'
sc.render.resolution_x, sc.render.resolution_y = 1920, 900; sc.render.filepath = OUT
bpy.ops.render.render(write_still=True); print('RENDER', OUT)
