# blender -b <Armas.blend> --python Art/Blender/V5/Armas/hoja_armas.py -- <salida.png> [frente|tres_cuartos]
# Las cinco armas de pie, una al lado de otra (Eevee, con el brillo de brasas y luz fría).
import bpy, sys, math
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]; VISTA = argv[1] if len(argv) > 1 else 'frente'
sc = bpy.context.scene
orden = ['Arma_Daga', 'Arma_Hoz', 'Arma_Espada', 'Arma_Orbe', 'Arma_Farol']
pie = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # Y local (la hoja) hacia arriba, X local (la cara) hacia +Y
x = 0.0
for nombre in orden:
    o = bpy.data.objects[nombre]
    ys = [v.co.y for v in o.data.vertices]; zs = [v.co.z for v in o.data.vertices]
    ancho = max(zs) - min(zs)
    x += ancho / 2 + 0.06
    alto = 0.12 if nombre in ('Arma_Orbe', 'Arma_Farol') else 0.0
    o.matrix_world = Matrix.Translation((x - (max(zs) + min(zs)) / 2, 0, alto - min(ys))) @ pie
    x += ancho / 2 + 0.06
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(x * 1.04, 0.98 * 1.8)
centro = Vector((x / 2, 0, 0.45))
if VISTA == 'frente':
    cam.location = centro + Vector((0, -3, 0))
else:
    cam.location = centro + Vector((1.4, -2.4, 0.9)); cam.data.ortho_scale = max(x * 1.1, 1.05 * 1.8)
cam.rotation_euler = (centro - cam.location).to_track_quat('-Z', 'Y').to_euler()
for nombre, rot, e, col in (('Clave', (50, 0, 150), 3.0, (1, 0.95, 0.9)), ('Relleno', (60, 0, -40), 1.2, (0.7, 0.8, 1.0))):
    l = bpy.data.objects.new(nombre, bpy.data.lights.new(nombre, 'SUN')); sc.collection.objects.link(l)
    l.rotation_euler = [math.radians(a) for a in rot]; l.data.energy = e; l.data.color = col
w = bpy.data.worlds.new('Fondo'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.035, 0.045, 1)
sc.render.engine = 'BLENDER_EEVEE'
sc.view_settings.view_transform = 'AgX'
sc.render.resolution_x, sc.render.resolution_y = 1800, 1000
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('RENDER', OUT)
