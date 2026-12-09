# blender -b Personajes/Elfo/Elfo.blend --python Art/Blender/V5/Armas/primer_plano.py -- <Armas.blend> <agarre.json> <carpeta salida>
# Comprueba en reposo que cada arma empuñada no atraviesa la mano cerrada en 'empuñe' (mango, guarda y pomo) y saca
# un primer plano del puño con cada una, por delante y por detrás.
import bpy, sys, os, math
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import anim_lib, personajes, colision

argv = sys.argv[sys.argv.index('--') + 1:]
BLEND, AGARRE, OUT = argv[0], argv[1], os.path.abspath(argv[2])
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
rig = next(o for o in sc.objects if o.type == 'ARMATURE')
mo = next(o for o in sc.objects if o.type == 'MESH' and o.parent == rig)
for m in mo.modifiers:
    if m.type == 'CORRECTIVE_SMOOTH': m.show_viewport = m.show_render = False
rig.animation_data.action = None
pb = rig.pose.bones
for b in pb: b.rotation_mode = 'QUATERNION'; b.matrix_basis.identity()
bpy.context.view_layer.update()
cuerpo = colision.Cuerpo(rig, mo)
armas = colision.Armas(cuerpo, BLEND, AGARRE)
r = anim_lib.Rig(rig, personajes.CFG['Elfo'])
for bn, (_, q) in r.hand_shape('.R', {'empuñe': 1}).items(): pb[bn].rotation_quaternion = q
bpy.context.view_layer.update()
print('ESTATICO', {n: (a, b, round(s, 2)) for n, (a, b, s) in armas.choques().items()})

with bpy.data.libraries.load(os.path.abspath(BLEND)) as (src, dst): dst.objects = sorted(armas.armas)
G = Matrix(armas.G)
M = rig.matrix_world @ pb['Hand.R'].matrix @ G
for o in dst.objects:
    sc.collection.objects.link(o); o.matrix_world = M; o.hide_render = True
centro = M.translation.copy()
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 85
for nombre, rot, e in (('Clave', (40, 10, 120), 3.5), ('Relleno', (70, 0, -60), 1.2)):
    l = bpy.data.objects.new(nombre, bpy.data.lights.new(nombre, 'SUN')); sc.collection.objects.link(l)
    l.rotation_euler = [math.radians(a) for a in rot]; l.data.energy = e
w = bpy.data.worlds.new('Fondo'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.05, 0.06, 1)
sc.render.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'AgX'
sc.render.resolution_x = sc.render.resolution_y = 900
Mh = (rig.matrix_world @ pb['Hand.R'].matrix).to_3x3()
for o in dst.objects:
    o.hide_render = False
    for vista, dirv in (('palma', Vector((1, -0.35, 0.15))), ('dorso', Vector((-1, -0.5, 0.25)))):
        cam.location = centro + dirv.normalized() * 0.55
        cam.rotation_euler = (centro - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, f'Agarre_{o.name[5:]}_{vista}.png')
        bpy.ops.render.render(write_still=True)
    o.hide_render = True
print('RENDER', OUT)
