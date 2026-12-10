# blender -b --python Art/Audio/trailer.py -- <cuadros .jpg> <secciones.txt> <audio.wav> <salida.mp4> <horizontal|vertical> <kbps> <fuentes Cinzel>
# Monta el tráiler grabado por CapturasEfectos.CapturarTrailer (imagen con la interfaz y el sonido del juego):
# fundido de entrada, frases en los momentos clave, cierre con el título y la música que se apaga.
#   horizontal: 1920x1080 (YouTube, presentación)   vertical: 1080x1920 (Reels), el juego entero en el centro
import bpy, sys, os
args = sys.argv[sys.argv.index('--') + 1:]
carpeta, secciones, audio, out, formato, kbps, fuentes = args[:7]
prueba = int(args[7]) if len(args) > 7 else None      # un cuadro suelto en JPG para revisar el montaje
vertical = formato == 'vertical'
cuadros = sorted(f for f in os.listdir(carpeta) if f.endswith('.jpg')); n = len(cuadros)
FPS, COLA = 30, 105                                 # 3,5 s de cierre después del último cuadro

sc = bpy.context.scene; sc.render.fps = FPS
sc.render.resolution_x, sc.render.resolution_y = (1080, 1920) if vertical else (1920, 1080)
sc.render.resolution_percentage = 100; sc.view_settings.view_transform = 'Standard'
sc.frame_start, sc.frame_end = 1, n + COLA
ed = sc.sequence_editor_create()
titulo_f = bpy.data.fonts.load(os.path.join(fuentes, 'Cinzel-Black.ttf'))
negrita = bpy.data.fonts.load(os.path.join(fuentes, 'Cinzel-Bold.ttf'))

def imagenes(nombre, canal, ajuste):
    s = ed.strips.new_image(nombre, os.path.join(carpeta, cuadros[0]), canal, 1, fit_method=ajuste)
    for f in cuadros[1:]: s.elements.append(f)
    return s

if vertical:
    fondo = imagenes('Fondo', 1, 'FILL')
    try: blur = ed.strips.new_effect('Desenfoque', 'GAUSSIAN_BLUR', 2, 1, length=n, input1=fondo)
    except TypeError: blur = ed.strips.new_effect('Desenfoque', 'GAUSSIAN_BLUR', 2, 1, length=n, seq1=fondo)
    blur.size_x = blur.size_y = 28; blur.color_multiply = 0.42
    juego = imagenes('Juego', 3, 'FIT'); juego.transform.offset_y = 40
else:
    juego = imagenes('Juego', 1, 'FIT')

sonido = ed.strips.new_sound('Sonido', audio, 4, 1)
sonido.volume = 1.0; sonido.keyframe_insert('volume', frame=n - 75)
sonido.volume = 0.0; sonido.keyframe_insert('volume', frame=n + COLA - 10)

def texto(nombre, canal, ini, fin, txt, tam, x, y, fuente, color, sombra=True):
    t = ed.strips.new_effect(nombre[:60], 'TEXT', canal, ini, length=max(1, fin - ini))
    t.text = txt; t.font = fuente; t.font_size = tam; t.location = (x, y)
    t.anchor_x = 'CENTER'; t.anchor_y = 'CENTER'; t.wrap_width = 0.9
    t.color = color; t.use_shadow = sombra; t.shadow_color = (0, 0, 0, 0.9)
    return t

def fundir(strip, ini, fin, entrada=12, salida=12):
    strip.blend_alpha = 0.0; strip.keyframe_insert('blend_alpha', frame=ini)
    strip.blend_alpha = 1.0; strip.keyframe_insert('blend_alpha', frame=ini + entrada); strip.keyframe_insert('blend_alpha', frame=fin - salida)
    strip.blend_alpha = 0.0; strip.keyframe_insert('blend_alpha', frame=fin)

# fundido de entrada desde negro
negro = ed.strips.new_effect('Entrada', 'COLOR', 8, 1, length=20); negro.color = (0, 0, 0)
negro.blend_alpha = 1.0; negro.keyframe_insert('blend_alpha', frame=1); negro.blend_alpha = 0.0; negro.keyframe_insert('blend_alpha', frame=20)

# frases en los momentos clave (las secciones las escribe la grabación)
FRASES = {'Camino al puesto del herrero': 'Visita al herrero espectral', 'La tienda': 'Compra y mejora tus armas',
          'Primera oleada': 'Sobrevive a la horda', 'Oleada 5': 'El Guardián de Ceniza despierta'}
marcas = [l.split('|', 1) for l in open(secciones, encoding='utf-8').read().splitlines() if '|' in l]
y_frase = 0.255 if vertical else 0.28
for ini, titulo in marcas:
    frase = next((v for k, v in FRASES.items() if titulo.startswith(k)), None)
    if not frase: continue
    a = int(ini) + 12; b = a + 105
    fundir(texto(frase, 6, a, b, frase, 50 if vertical else 58, 0.5, y_frase, negrita, (1, 0.94, 0.84, 1)), a, b)

# cierre: a negro sobre los últimos 2 s y el título
cierre = n - 50
fin = ed.strips.new_effect('Fin', 'COLOR', 7, cierre, length=n + COLA - cierre + 1); fin.color = (0.02, 0.012, 0.01)
fin.blend_alpha = 0.0; fin.keyframe_insert('blend_alpha', frame=cierre); fin.blend_alpha = 1.0; fin.keyframe_insert('blend_alpha', frame=cierre + 30)
t1 = texto('Titulo', 9, cierre + 20, n + COLA + 1, 'MIDNIGHT ASH', 94 if vertical else 150, 0.5, 0.54, titulo_f, (1.0, 0.62, 0.25, 1)); t1.wrap_width = 0.98
t2 = texto('Lema', 10, cierre + 35, n + COLA + 1, 'Mantén vivo el brasero', 46 if vertical else 52, 0.5, 0.45, negrita, (0.95, 0.9, 0.84, 1))
for t, a in ((t1, cierre + 20), (t2, cierre + 35)):
    t.blend_alpha = 0.0; t.keyframe_insert('blend_alpha', frame=a); t.blend_alpha = 1.0; t.keyframe_insert('blend_alpha', frame=a + 20)
if vertical:
    texto('TituloArriba', 11, 1, cierre, 'MIDNIGHT ASH', 100, 0.5, 0.81, titulo_f, (1.0, 0.6, 0.24, 1))

r = sc.render
if prueba:
    if hasattr(r.image_settings, 'media_type'): r.image_settings.media_type = 'IMAGE'
    r.image_settings.file_format = 'JPEG'; sc.frame_set(prueba); r.filepath = out; r.use_sequencer = True
    bpy.ops.render.render(write_still=True); print('PRUEBA', out); raise SystemExit
if hasattr(r.image_settings, 'media_type'): r.image_settings.media_type = 'VIDEO'
r.image_settings.file_format = 'FFMPEG'
f = r.ffmpeg; f.format = 'MPEG4'; f.codec = 'H264'
f.constant_rate_factor = 'NONE'; f.video_bitrate = int(kbps); f.maxrate = int(kbps) * 3 // 2; f.buffersize = 4000; f.gopsize = 30
f.audio_codec = 'AAC'; f.audio_bitrate = 160; f.audio_channels = 'STEREO'; f.audio_mixrate = 48000
r.filepath = out; r.use_sequencer = True
bpy.ops.render.render(animation=True)
print('TRAILER', out, n + COLA, 'cuadros')
