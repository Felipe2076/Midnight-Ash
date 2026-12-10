# blender -b --python muestra_video.py -- <salida.mp4> <titulo> <izq_carpeta> <izq_rotulo> [<der_carpeta> <der_rotulo>]
# Compone una o dos secuencias PNG (lado a lado) con rótulos en un MP4, con el editor de video de Blender.
import bpy, sys, os, glob
argv = sys.argv[sys.argv.index('--') + 1:]
out, title = argv[0], argv[1]
pairs = [(argv[i], argv[i + 1]) for i in range(2, len(argv), 2)]
sc = bpy.context.scene; sc.render.fps = 30
W = 640 * len(pairs); sc.render.resolution_x, sc.render.resolution_y = W, 640 + 60
sc.render.resolution_percentage = 100
se = sc.sequence_editor_create()
seqs = se.strips if hasattr(se, 'strips') else se.sequences
length = 0
def centrar(t):  # el nombre de la propiedad cambió entre versiones de Blender
    for attr in ('anchor_x', 'align_x', 'alignment_x'):
        if hasattr(t, attr):
            try: setattr(t, attr, 'CENTER'); return
            except Exception: pass
for i, (folder, label) in enumerate(pairs):
    files = sorted(glob.glob(os.path.join(folder, '*.png')))
    st = seqs.new_image(name=f'img{i}', filepath=files[0], channel=1 + i, frame_start=1)
    for f in files[1:]: st.elements.append(os.path.basename(f))
    st.transform.offset_x = (i - (len(pairs) - 1) / 2) * 640
    st.transform.offset_y = -30
    st.blend_type = 'ALPHA_OVER'
    length = max(length, len(files))
    tx = seqs.new_effect(name=f'txt{i}', type='TEXT', channel=5 + i, frame_start=1, length=len(files))
    tx.text = label; tx.font_size = 30; tx.location = ((i + 0.5) / len(pairs), 0.955); centrar(tx)
    tx.color = (1, 1, 1, 1); tx.use_shadow = True
tt = seqs.new_effect(name='titulo', type='TEXT', channel=9, frame_start=1, length=length)
tt.text = title; tt.font_size = 22; tt.location = (0.5, 0.02); centrar(tt); tt.color = (0.9, 0.9, 0.9, 1)
sc.frame_start, sc.frame_end = 1, length
ims = sc.render.image_settings
try: ims.media_type = 'VIDEO'
except Exception: pass
try: ims.file_format = 'FFMPEG'
except Exception: pass
sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'; sc.render.ffmpeg.constant_rate_factor = 'HIGH'
sc.render.filepath = out
bpy.ops.render.render(animation=True)
print('VIDEO', out, length)
