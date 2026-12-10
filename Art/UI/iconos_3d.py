# blender -b <Armas.blend> --python Art/UI/iconos_3d.py -- armas <carpeta>      iconos de las cinco armas (fondo transparente)
# blender -b Personajes/Elfo/Elfo.blend --python Art/UI/iconos_3d.py -- retrato <salida.png>   retrato del elfo para el HUD
import bpy, sys, math
from mathutils import Vector, Matrix

modo, salida = sys.argv[sys.argv.index('--') + 1:][:2]
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'; sc.render.film_transparent = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy' if 'AgX - Punchy' in [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties['look'].enum_items] else 'None'
w = bpy.data.worlds.new('Fondo'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.02, 0.02, 0.03, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.6

def luz(nombre, tipo, rot, energia, color, pos=(0, 0, 0)):
    l = bpy.data.objects.new(nombre, bpy.data.lights.new(nombre, tipo)); sc.collection.objects.link(l)
    l.rotation_euler = [math.radians(a) for a in rot]; l.location = pos; l.data.energy = energia; l.data.color = color
    return l

cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam

if modo == 'armas':
    import os; os.makedirs(salida, exist_ok=True)
    luz('Clave', 'SUN', (45, 0, 140), 4.6, (1, 0.92, 0.8)); luz('Contra', 'SUN', (-60, 0, -30), 5.0, (0.6, 0.75, 1.0))
    luz('Brasa', 'SUN', (110, 0, 20), 1.2, (1, 0.45, 0.2))
    pie = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # Y local (la hoja) hacia arriba
    armas = {'Daga': 'Arma_Daga', 'Hoz': 'Arma_Hoz', 'Espada': 'Arma_Espada', 'Orbe': 'Arma_Orbe', 'Farol': 'Arma_Farol'}
    cam.data.type = 'ORTHO'
    sc.render.resolution_x = sc.render.resolution_y = 512
    for nombre, obj in armas.items():
        for o in bpy.data.objects:
            if o.type == 'MESH': o.hide_render = o.name != obj
        o = bpy.data.objects[obj]
        giro = 0 if nombre in ('Orbe', 'Farol') else -42
        o.matrix_world = Matrix.Rotation(math.radians(giro), 4, 'Y') @ pie
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ v.co for v in o.data.vertices]
        lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
        centro = (lo + hi) / 2; ext = max(hi.x - lo.x, hi.z - lo.z)
        cam.data.ortho_scale = ext * 1.12
        cam.location = centro + Vector((0, -3, 0)); cam.rotation_euler = (math.radians(90), 0, 0)
        sc.render.filepath = os.path.join(salida, f'Icono_{nombre}.png')
        bpy.ops.render.render(write_still=True)
        print('ICONO', nombre)

elif modo == 'retrato':
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    for o in bpy.data.objects:
        if o.name.startswith('WGT_'): o.hide_render = True
    arm.animation_data_create(); arm.animation_data.action = bpy.data.actions['Elfo_Guardia']
    sc.frame_set(1); bpy.context.view_layer.update()
    cabeza = arm.matrix_world @ ((arm.pose.bones['Head'].head + arm.pose.bones['Head'].tail) / 2)
    foco = cabeza + Vector((0, 0, -0.05))
    cam.data.lens = 85; cam.data.sensor_width = 36; cam.data.shift_x = -0.1; cam.data.shift_y = 0.07
    cam.location = foco + Vector((0.62, -1.05, 0.06))      # tres cuartos: mira hacia la derecha del retrato
    cam.rotation_euler = (foco - cam.location).to_track_quat('-Z', 'Y').to_euler()
    luz('Clave', 'AREA', (60, 0, 35), 70, (1, 0.82, 0.62), foco + Vector((0.6, -0.9, 0.6))).data.size = 0.8
    luz('Contra', 'AREA', (70, 0, 200), 120, (0.55, 0.65, 1.0), foco + Vector((-0.5, 0.7, 0.4))).data.size = 0.6
    luz('Relleno', 'AREA', (80, 0, -20), 18, (1, 0.5, 0.3), foco + Vector((-0.4, -0.9, -0.3))).data.size = 1.0
    sc.render.resolution_x = sc.render.resolution_y = 512
    sc.render.filepath = salida
    bpy.ops.render.render(write_still=True)
    print('RETRATO', salida)
