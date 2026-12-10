# blender -b <P>_anim.blend --python verificar_v4.py -- <Elfo|Lobo>
# Por acción: deslizamiento del pie apoyado, alcance del IK, bucle cerrado, suelo e intersecciones entre capas.
import bpy, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import colision
argv = sys.argv[sys.argv.index('--') + 1:]
TAG = argv[0]
sc = bpy.context.scene
rig = next(o for o in sc.objects if o.type == 'ARMATURE')
mo = next(o for o in sc.objects if o.type == 'MESH' and o.parent == rig)
pb = rig.pose.bones
for m in mo.modifiers:
    if m.type == 'CORRECTIVE_SMOOTH': m.show_viewport = m.show_render = False
VEL = {'Avance': (0, 1), 'Carrera': (0, 1), 'Retroceso': (0, -1), 'PasoLateral': (1, 0)}
SPEED = {'Elfo': {'Avance': 0.95, 'Carrera': 2.0, 'Retroceso': 0.6, 'PasoLateral': 0.42},
         'Lobo': {'Avance': 1.05, 'Carrera': 2.8, 'Retroceso': 0.7, 'PasoLateral': 0.7}}[TAG]
infl = max(sum(1 for g in v.groups if g.weight > 0) for v in mo.data.vertices)
# referencia de intersecciones en reposo
keep = rig.animation_data.action
rig.animation_data.action = None
for b in pb: b.matrix_basis.identity()
bpy.context.view_layer.update()
cuerpo = colision.Cuerpo(rig, mo)
fails = []
import json
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
ARMAS = (os.path.join(REPO, 'Personajes', 'Armas', 'Armas.blend'), os.path.join(os.path.dirname(__file__), 'Armas', 'agarre.json'))
FOCOS = os.path.join(os.path.dirname(__file__), 'Armas', 'focos.json')
armas = colision.Armas(cuerpo, *ARMAS) if TAG == 'Elfo' and all(os.path.exists(f) for f in ARMAS) else None
focos = json.load(open(FOCOS)) if armas and os.path.exists(FOCOS) else {}
for a in sorted(bpy.data.actions, key=lambda a: a.name):
    clip = a.name.split('_', 1)[1]
    rig.animation_data.action = a; rig.animation_data.action_slot = a.slots[0]
    f0, f1 = int(a.frame_range[0]), int(a.frame_range[1])
    ctrl = {s: [] for s in ('.L', '.R')}; reach = 0.0; mats = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        for s in ctrl:
            ctrl[s].append(np.array(pb['CTRL_Pie' + s].head))
            reach = max(reach, (pb['Foot' + s].head - pb['MCH_Tobillo' + s].head).length)
        mats.append(np.array([np.array(pb[n].matrix) for n in ('Hips', 'Head', 'Hand.L', 'Hand.R', 'Foot.L', 'Foot.R')]))
    exp = np.array(VEL.get(clip, (0, 0)), float) * -SPEED.get(clip, 0)
    exp_xy = np.array([exp[0], -exp[1]])
    slide = 0.0
    for s, P in ctrl.items():
        P = np.array(P)
        for i in range(1, len(P)):
            if P[i, 2] < 0.0005 and P[i - 1, 2] < 0.0005:  # control del pie en el suelo = apoyado (no 1-2 mm antes del contacto)
                v = (P[i, :2] - P[i - 1, :2]) * sc.render.fps
                slide = max(slide, float(np.linalg.norm(v - exp_xy)))
    gap = float(np.abs(mats[0] - mats[-1]).max()) if a.use_cyclic else 0.0
    worst, ground = colision.informe(cuerpo, a, sc, step=1)
    arm_pares = arm_f = 0; arm_suelo = 0.0; foco_min = {n: 1.0 for n in focos}
    if armas:  # armas empuñadas (cruces de triángulos, cualquier par cuenta) y mágicas (holgura de sus esferas)
        for f in range(f0, f1 + 1):
            sc.frame_set(f); co = cuerpo.coords(); ch = armas.choques(co); t = sum(x + y for x, y, _ in ch.values())
            arm_pares = max(arm_pares, t); arm_f += t > 0; arm_suelo = max([arm_suelo] + [s for *_, s in ch.values()])
            for n, h in colision.holgura_focos(cuerpo, armas, focos, co).items(): foco_min[n] = min(foco_min[n], h)
    inter = sum(worst.values())
    ok = slide < 0.05 and reach < 0.01 and gap < 1e-3 and ground[0] < 0.004 and ground[1] < colision.SUELO_TOL + 0.004 and inter == 0
    ok = ok and arm_pares == 0 and arm_suelo <= 0.3 and all(h >= 0 for h in foco_min.values())
    det = ' '.join(f'{"/".join(k)}:{v}' for k, v in worst.items())
    print(f'{"OK " if ok else "MAL"} {a.name:20s} f={f1 - f0:2d}{"b" if a.use_cyclic else " "} desliz={slide:.3f}m/s ik={reach*100:.1f}cm '
          f'cierre={gap:.4f} suelo={ground[0]*100:.1f}/{ground[1]*100:.1f}cm cruces={inter} {det}'
          + (f' armas={arm_pares}({arm_f}f) armas_suelo={arm_suelo:.1f}cm focos=' + ','.join(f'{n[5:]}:{h*100:.1f}cm' for n, h in foco_min.items()) if armas else ''))
    if not ok: fails.append(a.name)
print('INFLUENCIAS_MAX', infl)
print('RESULTADO', 'OK' if not fails and infl <= 4 else 'FALLOS ' + ', '.join(fails))
