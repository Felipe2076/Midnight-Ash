# blender -b <P>_rig.blend --python animar_v4.py -- <Elfo|Lobo> <salida.blend> [clip ...]
import bpy, sys, os, time
sys.path.insert(0, os.path.dirname(__file__))
import anim_lib, personajes, clips_combate, colision

argv = sys.argv[sys.argv.index('--') + 1:]
TAG, OUT = argv[0], argv[1]
only = set(argv[2:])
sc = bpy.context.scene
sc.render.fps = 30
ob = next(o for o in sc.objects if o.type == 'ARMATURE')
rig = anim_lib.Rig(ob, personajes.CFG[TAG])
RL = rig.rest
personajes.CFG[TAG]["rest"] = {"hips": RL["Hips"].translation.copy(), "hips_q": RL["Hips"].to_quaternion(),
                               "pie.L": RL["CTRL_Pie.L"].translation.copy(), "pie.R": RL["CTRL_Pie.R"].translation.copy()}
for a in list(bpy.data.actions): bpy.data.actions.remove(a)  # las acciones V3 usan los rolls antiguos
mesh = next(o for o in sc.objects if o.type == 'MESH' and o.parent == ob)
for m in mesh.modifiers:  # Unity no tiene Corrective Smooth: lo que se ve y se comprueba aquí es lo que llega al juego
    if m.type == 'CORRECTIVE_SMOOTH': m.show_viewport = m.show_render = False
ob.animation_data.action = None  # no animation_data_clear(): borraría también los drivers de torsión
for b in ob.pose.bones: b.matrix_basis.identity()
bpy.context.view_layer.update()
cuerpo = colision.Cuerpo(ob, mesh)  # referencia en reposo: solo cuentan las intersecciones nuevas
piernas = colision.capsulas(ob, mesh, cuerpo, ['Thigh.L', 'Shin.L', 'Thigh.R', 'Shin.R', 'Foot.L', 'Foot.R'], pct=95)
cola_r = [r for _, r in colision.capsulas(ob, mesh, cuerpo, rig.tail, pct=60)]
cola_r = sum(cola_r) / len(cola_r) if cola_r else 0.0
col = {'faldon': [(b, r + 0.055) for b, r in piernas if not b.startswith('Foot')],  # el hueso va ~4 cm por dentro de la tela
       'cola': [(b, r + cola_r) for b, r in piernas],
       'suelo': {'faldon': 0.02, 'cola': cola_r, 'pelo': 0.03, 'oreja': 0.03}}  # nada bajo el suelo, tampoco pelo y orejas
print('CAPSULAS', [(b, round(r, 3)) for b, r in piernas], 'cola', round(cola_r, 3))
# muestras de la superficie de la tela por hueso de faldón: nunca más cerca de la pierna que en reposo
import numpy as np
from mathutils import Vector
co_r = np.array([v.co for v in mesh.data.vertices]); gname = {g.index: g.name for g in mesh.vertex_groups}
leg_caps = [(b, r) for b, r in piernas if not b.startswith('Foot')]
def seg_d(x, a, b):
    ab = b - a; t = np.clip(((x - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(x - (a + t[..., None] * ab), axis=-1)
muestras = {}
for bn in [b.name for b in ob.pose.bones if b.name.startswith('Faldon.')]:
    gi = mesh.vertex_groups.get(bn)
    if gi is None: continue
    w = np.array([sum(g.weight for g in v.groups if g.group == gi.index) for v in mesh.data.vertices])
    idx = np.nonzero(w > 0.45)[0]
    if len(idx) == 0: continue
    dl = np.min([seg_d(co_r[idx], np.array(rig.rest[c].translation), np.array(rig.rest[c] @ Vector((0, ob.pose.bones[c].bone.length, 0)))) - r for c, r in leg_caps], axis=0)
    pick = list(dict.fromkeys(list(idx[np.argsort(dl)[:6]]) + list(idx[np.argsort(co_r[idx, 2])[:3]])))
    inv = rig.rest[bn].inverted(); L = ob.pose.bones[bn].bone.length
    lst = []
    for i in pick:
        local = inv @ Vector(co_r[i])
        caps = []
        for c, r in leg_caps:
            a = np.array(rig.rest[c].translation); b2 = np.array(rig.rest[c] @ Vector((0, ob.pose.bones[c].bone.length, 0)))
            d0 = float(seg_d(co_r[i][None], a, b2)[0])
            caps.append((c, min(r + 0.006, d0 - 0.003)))
        lst.append((local, max(local.y / L, 0.3), caps))
    muestras[bn] = lst
col['muestras'] = muestras
print('MUESTRAS_TELA', sum(len(v) for v in muestras.values()))
# el elfo empuña con la derecha: mano 'empuñe' en todos los clips y las armas no atraviesan cuerpo, ropa ni suelo
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
ARMAS = (os.path.join(REPO, 'Personajes', 'Armas', 'Armas.blend'), os.path.join(os.path.dirname(__file__), 'Armas', 'agarre.json'))
AGARRE = personajes.CFG[TAG].get('agarre')
armas = colision.Armas(cuerpo, *ARMAS) if AGARRE and all(os.path.exists(f) for f in ARMAS) else None
print('ARMAS', sorted(armas.armas) if armas else 'sin armas')
made = []
for fn in clips_combate.CLIPS:
    clip = fn(TAG)
    if clip is not None and AGARRE:
        clip.keys[AGARRE] = [(f, {'empuñe': 1}, i) for f, _, i in clip.keys.get(AGARRE, [])]
    if clip is None or (only and clip.name.split('_', 1)[1] not in only): continue
    t = time.time()
    act = anim_lib.build(rig, clip)
    n_suelo = colision.pasada_suelo(cuerpo, act, sc, clip.loop)
    anim_lib.simulate_secondary(rig, clip, act, sc, col)
    n_brazos = colision.pasada_brazos(cuerpo, act, sc, clip.loop)
    n_armas, restos_armas = colision.pasada_armas(cuerpo, armas, act, sc, clip.loop) if armas else (0, {})
    if clip.loop:  # cierre exacto del bucle en todas las curvas, también las corregidas por las pasadas
        for fc in anim_lib.fcurves_of(act):
            fc.keyframe_points.insert(clip.length + 1, fc.evaluate(1)); fc.update()
    worst, ground = colision.informe(cuerpo, act, sc)
    print(f'  COLISION {clip.name}: correcciones suelo={n_suelo} brazos={n_brazos} restantes={ {"/".join(k): v for k, v in worst.items()} } suelo_cuerpo={ground[0]*100:.1f}cm suela={ground[1]*100:.1f}cm armas={n_armas} armas_restantes={len(restos_armas)}f', flush=True)
    act.use_fake_user = True
    made.append(act)
    print(f'CLIP {act.name} {clip.length}f bucle={clip.loop} curvas={len(anim_lib.fcurves_of(act))} {time.time()-t:.1f}s', flush=True)
ob.animation_data.action = made[0]
ob.animation_data.action_slot = made[0].slots[0]
sc.frame_start, sc.frame_end = 1, int(made[0].frame_range[1])
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('GUARDADO', OUT, len(made))
