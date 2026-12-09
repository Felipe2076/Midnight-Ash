# blender -b <P>_anim.blend --python instalar_anim.py -- <Personajes/<P>/<P>.blend>
# Guarda el enemigo animado en el repositorio: texturas copiadas a su carpeta Texturas (rutas //Texturas) y todas las acciones conservadas.
import bpy, sys, os, shutil
out = os.path.abspath(sys.argv[sys.argv.index('--') + 1])
sc = bpy.context.scene
rig = next(o for o in sc.objects if o.type == 'ARMATURE')
acts = sorted(bpy.data.actions, key=lambda a: a.name)
for a in acts: a.use_fake_user = True
bpy.data.orphans_purge(do_recursive=True)   # materiales y bocetos que la malla ya no usa
tex = os.path.join(os.path.dirname(out), 'Texturas'); os.makedirs(tex, exist_ok=True)
for im in bpy.data.images:   # texturas horneadas fuera del repositorio: se copian junto al .blend
    src = os.path.abspath(bpy.path.abspath(im.filepath)) if im.filepath else ''
    if src and os.path.isfile(src) and os.path.dirname(src) != tex:
        shutil.copy2(src, os.path.join(tex, os.path.basename(src))); im.filepath = os.path.join(tex, os.path.basename(src))
rig.animation_data.action = acts[0]; rig.animation_data.action_slot = acts[0].slots[0]
sc.frame_start, sc.frame_end = 1, int(acts[0].frame_range[1]); sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out, relative_remap=True)
print('INSTALADO', out, [a.name for a in acts], [im.filepath for im in bpy.data.images if im.filepath])
