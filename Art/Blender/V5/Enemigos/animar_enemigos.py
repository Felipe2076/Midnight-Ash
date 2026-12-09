# blender -b <P>_rig.blend --python animar_enemigos.py -- <Necrofago|Sombriente> <salida.blend> [clip ...]
# Igual que animar_v4.py para el elfo y el lobo: poses clave -> suelo -> resortes -> brazos -> cierre del bucle.
import bpy, sys, os, time
REPO = os.environ.get('MA_REPO', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..')))
sys.path[:0] = [os.path.join(REPO, 'Art/Blender/V5'), os.path.dirname(os.path.abspath(__file__))]
import anim_lib, colision, enemigos_cfg, clips_enemigos

argv = sys.argv[sys.argv.index('--') + 1:]
TAG, OUT = argv[0], os.path.abspath(argv[1])
only = set(argv[2:])
sc = bpy.context.scene
sc.render.fps = 30
ob = next(o for o in sc.objects if o.type == 'ARMATURE')
mesh = next(o for o in sc.objects if o.type == 'MESH' and o.parent == ob)
cfg = enemigos_cfg.CFG[TAG]
rig = anim_lib.Rig(ob, cfg)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
if ob.animation_data: ob.animation_data.action = None
for b in ob.pose.bones: b.matrix_basis.identity()
bpy.context.view_layer.update()
colision.SUELO_TOL = 0.005  # los enemigos, más estrictos que el elfo y el lobo: la suela se hunde como mucho 5 mm
cuerpo = colision.Cuerpo(ob, mesh, enemigos_cfg.EXTRA_PARES.get(TAG, ()))  # referencia en reposo: solo cuentan las intersecciones nuevas
col = {'suelo': {}}
if 'Thigh.L' in rig.names:
    piernas = colision.capsulas(ob, mesh, cuerpo, ['Thigh.L', 'Shin.L', 'Thigh.R', 'Shin.R', 'Foot.L', 'Foot.R'], pct=90)
    R = dict(piernas)
    print('CAPSULAS', [(b, round(r, 3)) for b, r in piernas])
    # cadena (eslabones de ~2 cm de radio) contra las piernas y pies; los cabos contra el muslo derecho
    col['cadena'] = [(b, R[b] + 0.022) for b in ('Shin.R', 'Foot.R', 'Foot.L', 'Shin.L') if b in R]
    col['cabo'] = [(b, R[b] + 0.012) for b in ('Thigh.R', 'Shin.R') if b in R]
    col['suelo'].update({'cadena': 0.046})
col['suelo'].update({'oreja': 0.03, 'panza': 0.0, 'faldon': 0.045})  # el velo de la Sombra flota a ras de suelo
import numpy as np
from mathutils import Matrix, Vector
_gn = {g.index: g.name for g in mesh.vertex_groups}
_dom = np.array([_gn[max(v.groups, key=lambda g: g.weight).group] if v.groups else '' for v in mesh.data.vertices], object)
_velo = {sk: np.nonzero([d.startswith(sk + '.') for d in _dom])[0] for sk in rig.skirts}

def pasada_velo_suelo(act, loop):
    """Ninguna tira del velo bajo el suelo: si una tira entra, sus dos últimos tramos giran hacia arriba (3° por paso)."""
    pb = ob.pose.bones; n = 0
    for f in range(int(act.frame_range[0]), int(act.frame_range[1]) + 1):
        sc.frame_set(f)
        for sk, idx in _velo.items():
            for _ in range(12):
                co = cuerpo.coords()
                if co[idx, 2].min() >= 0.002: break
                for seg in (4, 3):
                    b = pb[f'{sk}.{seg}']; d = (b.tail - b.head).normalized()
                    axis = d.cross(Vector((0, 0, 1)))
                    if axis.length < 1e-4: continue
                    m = b.matrix.copy(); h = b.head.copy()
                    b.matrix = Matrix.Translation(h) @ Matrix.Rotation(0.052, 4, axis.normalized()) @ Matrix.Translation(-h) @ m
                    bpy.context.view_layer.update(); b.keyframe_insert('rotation_quaternion', frame=f, group=b.name)
                n += 1
    if loop:
        for fc in anim_lib.fcurves_of(act):
            if 'Faldon' in fc.data_path: fc.keyframe_points.insert(act.frame_range[1], fc.evaluate(act.frame_range[0])); fc.update()
    return n

made = []
for fn in clips_enemigos.CLIPS[TAG]:
    clip = fn()
    if only and clip.name.split('_', 1)[1] not in only: continue
    t = time.time()
    act = anim_lib.build(rig, clip)
    pies = [fc for fc in anim_lib.fcurves_of(act) if 'CTRL_Pie' in fc.data_path and fc.data_path.endswith('location')]
    antes = {id(fc): {round(k.co.x, 3) for k in fc.keyframe_points} for fc in pies}
    n_suelo = colision.pasada_suelo(cuerpo, act, sc, clip.loop) if 'Thigh.L' in rig.names else 0
    for fc in pies:  # las claves que añade la pasada dentro de un apoyo siguen lineales: el pie no patina
        kps = sorted(fc.keyframe_points, key=lambda k: k.co.x); prev = None
        for kp in kps:
            if round(kp.co.x, 3) in antes[id(fc)]: prev = kp
            elif prev is not None and prev.interpolation == 'LINEAR': kp.interpolation = 'LINEAR'
        fc.update()
    bajo = clip.name.split('_', 1)[1] in getattr(clips_enemigos, 'BAJO_SUELO', ())  # sale o se hunde en su charco de sombra
    if not (bajo and TAG == 'Sombriente'):  # al entrar o salir del charco el velo va firme con el cuerpo (sin resortes que se queden atrás)
        anim_lib.simulate_secondary(rig, clip, act, sc, {**col, 'suelo': {} if bajo else col['suelo']})
    n_brazos = colision.pasada_brazos(cuerpo, act, sc, clip.loop)
    if _velo and not bajo: n_velo = pasada_velo_suelo(act, clip.loop); print('  VELO_SUELO correcciones', n_velo)
    if clip.loop:  # cierre exacto del bucle en todas las curvas
        for fc in anim_lib.fcurves_of(act):
            fc.keyframe_points.insert(clip.length + 1, fc.evaluate(1)); fc.update()
    worst, ground = colision.informe(cuerpo, act, sc)
    print(f'  COLISION {clip.name}: suelo={n_suelo} brazos={n_brazos} restantes={ {"/".join(k): v for k, v in worst.items()} } '
          f'suelo_cuerpo={ground[0]*100:.1f}cm suela={ground[1]*100:.1f}cm', flush=True)
    act.use_fake_user = True
    made.append(act)
    print(f'CLIP {act.name} {clip.length}f bucle={clip.loop} {time.time()-t:.1f}s', flush=True)
ob.animation_data.action = made[0]
ob.animation_data.action_slot = made[0].slots[0]
sc.frame_start, sc.frame_end = 1, int(made[0].frame_range[1])
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('GUARDADO', OUT, len(made))
