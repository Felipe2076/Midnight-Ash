# blender -b Personajes/Elfo/Elfo.blend --python Art/Blender/V5/Armas/exportar_armas.py -- <Armas.blend> <agarre.json> <focos.json> <salida.fbx>
# Un FBX con el esqueleto del elfo en reposo y cada arma colgada de su hueso: las empuñadas de Hand.R con el marco del
# agarre y las mágicas de Hand.L donde flotan. Unity lee de ahí la posición y la rotación de cada arma en su hueso.
import bpy, sys, os, json
from mathutils import Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
BLEND, AGARRE, FOCOS, OUT = argv[0], argv[1], argv[2], os.path.abspath(argv[3])
EMPUNADAS = ('Arma_Daga', 'Arma_Hoz', 'Arma_Espada')
MAGICAS = ('Arma_Orbe', 'Arma_Farol')
sc = bpy.context.scene
rig = next(o for o in sc.objects if o.type == 'ARMATURE')
rig.animation_data.action = None
for b in rig.pose.bones: b.matrix_basis = Matrix.Identity(4)
bpy.context.view_layer.update()
G = Matrix(json.load(open(AGARRE))['agarre_mano'])
focos = json.load(open(FOCOS))
with bpy.data.libraries.load(os.path.abspath(BLEND)) as (src, dst): dst.objects = list(EMPUNADAS + MAGICAS)
for o in sc.objects: o.select_set(False)
for ob in dst.objects:
    sc.collection.objects.link(ob)
    hueso, M = ('Hand.R', G) if ob.name in EMPUNADAS else ('Hand.L', Matrix(focos[ob.name]['mano']))
    destino = rig.matrix_world @ rig.pose.bones[hueso].matrix @ M
    ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = hueso
    bpy.context.view_layer.update()
    ob.matrix_world = destino
    ob.select_set(True)
    print('ARMA', ob.name, hueso)
rig.select_set(True); bpy.context.view_layer.objects.active = rig
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={'ARMATURE', 'MESH'}, bake_anim=False, use_mesh_modifiers=True,
                         axis_forward='-Z', axis_up='Y', add_leaf_bones=False, use_armature_deform_only=True, path_mode='STRIP')
print('EXPORTADO', OUT)
