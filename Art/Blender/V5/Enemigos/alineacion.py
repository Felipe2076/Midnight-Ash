# Alineación de personajes: elfo, lobo, Necrófago y Sombriente en la misma escena (EEVEE, luz fría de ambiente
# y luz cálida de brasero; la emisión de pústulas y grietas encendida). Uso: blender -b --python alineacion.py -- salida.png
import sys, os, math, bpy
from mathutils import Vector
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
salida = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else os.path.join(REPO, 'Docs', 'Capturas', 'Enemigos_Alineacion.png')
P = lambda n: os.path.join(REPO, 'Personajes', n, n + '.blend')   # los personajes instalados (malla en reposo, sin rig)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene

def traer(blend, nombre, x):
    with bpy.data.libraries.load(blend) as (src, dst): dst.objects = [nombre]
    ob = dst.objects[0]; sc.collection.objects.link(ob)
    for m in list(ob.modifiers):
        if m.type == 'ARMATURE': ob.modifiers.remove(m)
    ob.parent = None; ob.matrix_world.identity(); ob.location.x = x
    return ob

traer(P('Elfo'), 'Elfo aristócrata', -2.45)
traer(P('Lobo'), 'Hombre lobo', -0.85)
traer(P('Necrofago'), 'Necrofago', 0.95)
traer(P('Sombriente'), 'Sombriente', 2.65)

bpy.ops.mesh.primitive_plane_add(size=14, location=(0, 1, 0)); suelo = bpy.context.active_object
ms = bpy.data.materials.new('Suelo'); ms.use_nodes = True
b = next(n for n in ms.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
b.inputs['Base Color'].default_value = (0.035, 0.038, 0.045, 1); b.inputs['Roughness'].default_value = 0.9
suelo.data.materials.append(ms)

w = bpy.data.worlds.new('Noche'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs['Color'].default_value = (0.018, 0.022, 0.032, 1); bg.inputs['Strength'].default_value = 1.0

def luz(tipo, pos, energia, color, tamano=1.0):
    d = bpy.data.lights.new(tipo, tipo); d.energy = energia; d.color = color
    if hasattr(d, 'shadow_soft_size'): d.shadow_soft_size = tamano
    o = bpy.data.objects.new(tipo, d); sc.collection.objects.link(o); o.location = pos
    o.rotation_euler = (Vector((0, 0, 1.1)) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    return o
luz('AREA', (-3.5, -4.0, 3.2), 900, (1.0, 0.72, 0.45), 2.5)       # brasero (cálido)
luz('AREA', (4.0, -3.0, 2.5), 350, (0.55, 0.65, 0.9), 3.0)         # relleno frío
luz('AREA', (0.0, 4.5, 3.5), 700, (0.6, 0.7, 1.0), 4.0)            # contraluz frío: separa la silueta

cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.lens = 50; cam.location = (0.05, -9.6, 1.55)
cam.rotation_euler = (Vector((0.05, 0, 1.05)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
for e in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try: sc.render.engine = e; break
    except TypeError: pass
sc.render.resolution_x, sc.render.resolution_y = 1920, 960
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except TypeError: pass
sc.render.filepath = salida
bpy.ops.render.render(write_still=True)
print('alineación:', salida)
