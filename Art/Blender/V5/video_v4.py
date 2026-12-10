# blender -b <P>_anim.blend --python video_v4.py -- <salida.mp4>
# Encadena todas las acciones con NLA y renderiza un MP4 de revisión con el nombre de cada clip.
import bpy, sys, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
out = argv[0]
sc = bpy.context.scene; sc.render.fps = 30
rig = next(o for o in sc.objects if o.type == 'ARMATURE')
mesh = next(o for o in sc.objects if o.type == 'MESH' and o.parent == rig)
ad = rig.animation_data; ad.action = None
for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
track = ad.nla_tracks.new(); track.name = 'Revision'
f = 1; labels = []
for a in sorted(bpy.data.actions, key=lambda a: a.name):
    reps = 2 if a.use_cyclic else 1
    st = track.strips.new(a.name, f, a)
    st.action_frame_start, st.action_frame_end = a.frame_range
    st.repeat = reps; st.blend_in = st.blend_out = 0; st.extrapolation = 'HOLD_FORWARD'
    length = (a.frame_range[1] - a.frame_range[0]) * reps
    labels.append((a.name.replace('_', ' · '), f, f + length))
    f += int(length) + 8
sc.frame_start, sc.frame_end = 1, f
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = True; sh.show_shadows = True
sc.render.resolution_x, sc.render.resolution_y = 720, 720
h = mesh.dimensions.z
cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.lens = 50
tgt = Vector((0, 0, h * 0.5)); cam.location = tgt + Vector((2.2, -3.6, 0.9)).normalized() * h * 2.6
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, 0))
for text, a, b in labels:
    cu = bpy.data.curves.new(text, 'FONT'); cu.body = text; cu.size = h * 0.07
    o = bpy.data.objects.new(text, cu); sc.collection.objects.link(o); o.parent = cam
    o.location = (-h * 0.42, h * 0.42, -h * 2.0)
    o.display.show_shadows = False  # el rótulo no proyecta sombra en el suelo
    for fr, hide in ((1, True), (a, False), (b, True)):
        o.hide_render = hide; o.keyframe_insert('hide_render', frame=fr)
ims = sc.render.image_settings
try:
    ims.media_type = 'VIDEO'
except Exception:
    pass
try:
    ims.file_format = 'FFMPEG'
except Exception:
    pass
sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'; sc.render.ffmpeg.constant_rate_factor = 'MEDIUM'
sc.render.filepath = out
bpy.ops.render.render(animation=True)
print('VIDEO', out, f)
