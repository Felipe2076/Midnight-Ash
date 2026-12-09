# blender -b --python video_cuadros.py -- <carpeta de cuadros .jpg> <secciones.txt> <salida.mp4>
# Monta en MP4 los cuadros que graba la prueba CapturasEfectos (30 fps) con el título de cada sección encima.
# secciones.txt: una línea "cuadro|título" por sección.
import bpy, sys, os
carpeta, secciones, out = sys.argv[sys.argv.index('--') + 1:][:3]
cuadros = sorted(f for f in os.listdir(carpeta) if f.endswith('.jpg'))
sc = bpy.context.scene; sc.render.fps = 30
ancho, alto = bpy.data.images.load(os.path.join(carpeta, cuadros[0])).size   # el tamaño de los cuadros (960×540 sin HUD, 1600×900 el recorrido)
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = ancho, alto, 100
ed = sc.sequence_editor_create()
img = ed.strips.new_image('Cuadros', os.path.join(carpeta, cuadros[0]), 1, 1)
for f in cuadros[1:]: img.elements.append(f)
n = len(cuadros); sc.frame_start, sc.frame_end = 1, n
marcas = [l.split('|', 1) for l in open(secciones, encoding='utf-8').read().splitlines() if '|' in l]
for k, (ini, titulo) in enumerate(marcas):
    a = int(ini) + 1; b = int(marcas[k + 1][0]) + 1 if k + 1 < len(marcas) else n + 1
    t = ed.strips.new_effect(titulo[:60], 'TEXT', 2, a, length=b - a)
    t.text = titulo; t.font_size = round(30 * alto / 540); t.location = (0.03, 0.05); t.anchor_x = 'LEFT'; t.anchor_y = 'BOTTOM'   # abajo: arriba va el HUD
    t.use_shadow = True; t.color = (1, 0.93, 0.82, 1)
r = sc.render
if hasattr(r.image_settings, 'media_type'): r.image_settings.media_type = 'VIDEO'   # Blender 5
r.image_settings.file_format = 'FFMPEG'
r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'; r.ffmpeg.constant_rate_factor = 'HIGH'
if alto > 540:   # el recorrido a 1600×900 con calidad alta pasa de 100 MB: por tasa fija cabe en unos 30 MB
    r.ffmpeg.constant_rate_factor = 'NONE'; r.ffmpeg.video_bitrate = 2800; r.ffmpeg.maxrate = 4000; r.ffmpeg.buffersize = 2000
r.filepath = out; r.use_sequencer = True
bpy.ops.render.render(animation=True)
print('VIDEO', out, n, 'cuadros', len(marcas), 'secciones')
