# Copia un modelo al repositorio con sus texturas al lado y rutas relativas.
# Uso: blender -b <Nombre>_modelo.blend --python instalar.py -- <carpeta Personajes/Nombre>
import bpy, os, sys, shutil
dst = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); tex = os.path.join(dst, 'Texturas')
os.makedirs(tex, exist_ok=True)
for im in bpy.data.images:
    if not im.filepath: continue
    src = bpy.path.abspath(im.filepath); nombre = os.path.basename(src)
    shutil.copy2(src, os.path.join(tex, nombre)); im.filepath = os.path.join(tex, nombre)   # absoluta: al guardar se vuelve relativa a la nueva carpeta
nombre = os.path.basename(dst)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(dst, nombre + '.blend'))
bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile()             # rutas //Texturas/... (portables)
print('instalado', os.path.join(dst, nombre + '.blend'), [i.filepath for i in bpy.data.images if i.filepath])
