# blender -b <P>_anim.blend --python verificar_enemigos.py -- [clip ...]
# "Nada atraviesa nada", fotograma a fotograma:
#  1. Zonas del cuerpo (brazos, piernas, cabeza, tronco, cadena): ningún triángulo de una cruza a otra que no
#     se cruzara ya en reposo (el mismo criterio que el elfo y el lobo, con los pares propios del enemigo).
#  2. Piezas cerradas: ningún vértice de una pieza (piel, pantalón, lino, chaleco, cuerda, nudos, cabos, grillete, eslabones)
#     entra en otra pieza más de 3 mm (la tela tiene 4-5 mm de grosor: hasta ahí no asoma). Se informan todos los
#     que entran más de 0,5 mm. Dientes, garras y púas se exceptúan contra la piel: su raíz va metida.
#     Láminas abiertas (túnica, tiras): se cuentan las caras que se cruzan y no se cruzaban en reposo, y ningún
#     vértice pasa más de 3 mm al otro lado de la pieza que tenía junto (por su perpendicular, como la tela de 3 mm).
#  3. Suelo por pieza (la suela admite 1 cm de compresión, como el elfo y el lobo), deslizamiento del pie
#     apoyado y cierre de los bucles.
import bpy, sys, os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
REPO = os.environ.get('MA_REPO', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..')))
sys.path[:0] = [os.path.join(REPO, 'Art/Blender/V5'), os.path.dirname(os.path.abspath(__file__))]
import colision, enemigos_cfg, clips_enemigos
only = set(sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else set()
sc = bpy.context.scene
rig = next(o for o in sc.objects if o.type == 'ARMATURE')
mo = next(o for o in sc.objects if o.type == 'MESH' and o.parent == rig)
TAG = rig.name.replace('Rig ', '')
pb = rig.pose.bones
me = mo.data; NV = len(me.vertices)
polys = [tuple(p.vertices) for p in me.polygons]
ED = np.array([e.vertices for e in me.edges]); par = np.arange(NV)
def raiz(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
for a, b in ED:
    ra, rb = raiz(a), raiz(b)
    if ra != rb: par[ra] = rb
_, isla, cnt = np.unique([raiz(i) for i in range(NV)], return_inverse=True, return_counts=True)
NI = len(cnt)
MAPA = enemigos_cfg.ISLAS.get(TAG, {})
NOM = {j: ('cuerpo' if cnt[j] == cnt.max() else MAPA.get(int(cnt[j]), f'isla{cnt[j]}')) + f'#{j}' for j in range(NI)}
if 'pieza' in me.attributes and 'piezas' in mo:   # modelo hecho de piezas con nombre (la Sombra refinada)
    _pz = np.empty(NV, np.int64); me.attributes['pieza'].data.foreach_get('value', _pz); _pn = list(mo['piezas'])
    NOM = {j: _pn[_pz[np.nonzero(isla == j)[0][0]]].split(' | ')[0] + f'#{j}' for j in range(NI)}
tipo = lambda j: NOM[j].split('#')[0]
EXENTOS = {('cuerpo', 'diente'), ('cuerpo', 'garra'), ('diente', 'diente'), ('cuerda', 'nudo'), ('cabo', 'nudo'), ('cabo', 'cuerda'), ('cadena', 'grillete'),
           ('cuerpo', 'pua')}  # raíces metidas en la carne a propósito
ipolys = {j: [p for p in polys if isla[p[0]] == j] for j in range(NI)}
# La paridad de rayos solo define "dentro" en un volumen cerrado. Las láminas abiertas (túnica, tiras del velo) se
# comprueban cara contra cara: ningún triángulo cruza a otro de otra pieza que no lo cruzara ya en reposo.
from collections import Counter
_ec = Counter(tuple(sorted((p[k], p[(k + 1) % len(p)]))) for p in polys for k in range(len(p)))
ABIERTA = {int(isla[a]) for (a, b), n in _ec.items() if n != 2}
print('PIEZAS', NI, 'abiertas', len(ABIERTA))
iverts = {j: np.nonzero(isla == j)[0] for j in range(NI)}

def coords():
    dg = bpy.context.evaluated_depsgraph_get(); m = mo.evaluated_get(dg).data
    a = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', a); return a.reshape(-1, 3)

def arboles(co):
    V = [Vector(c) for c in co]
    return {j: BVHTree.FromPolygons(V, ipolys[j]) for j in range(NI)}

def dentro(T, j, p):
    """Paridad de cortes en dos direcciones: el punto está dentro del volumen cerrado de la pieza j."""
    votes = 0
    for d in (Vector((0.31, 0.57, 0.76)), Vector((-0.62, 0.21, -0.75))):
        n, o = 0, Vector(p)
        for _ in range(40):
            hit = T[j].ray_cast(o, d)
            if hit[0] is None: break
            n += 1; o = hit[0] + d * 1e-5
        votes += n % 2
    return votes == 2

def profundos(co, T, cand):
    """Vértices candidatos (i, pieza j) que están dentro de j a más de 0,5 mm de su superficie."""
    out = []
    for i, j in cand:
        loc, n_, fi, d = T[j].find_nearest(Vector(co[i]))
        if loc is None or d < 0.0005: continue
        if (Vector(co[i]) - loc).dot(n_) < 0 and dentro(T, j, co[i]): out.append((i, j, d))
    return out

rig.animation_data.action = None
for b in pb: b.matrix_basis.identity()
bpy.context.view_layer.update()
co0 = coords(); T0 = arboles(co0)
cuerpo_reg = colision.Cuerpo(rig, mo, enemigos_cfg.EXTRA_PARES.get(TAG, ()))
# candidatos: vértice i de la pieza a cerca (4 cm) de otra pieza j en reposo
cand, PARES_LAM = [], set()
for a in range(NI):
    for j in range(NI):
        if a == j or tuple(sorted((tipo(a), tipo(j)))) in EXENTOS: continue
        lam = a in ABIERTA or j in ABIERTA
        for i in iverts[a]:
            loc, _, _, d = T0[j].find_nearest(Vector(co0[i]), 0.04)
            if loc is None: continue
            if lam: PARES_LAM.add((min(a, j), max(a, j)))
            if j not in ABIERTA: cand.append((i, j))
            elif lam: break   # contra una lámina basta saber que están cerca
base = {(i, j) for i, j, _ in profundos(co0, T0, cand)}
base_lam = {pr: set(T0[pr[0]].overlap(T0[pr[1]])) for pr in PARES_LAM}
# profundidad del roce entre láminas: un vértice que en reposo está a un lado de la otra pieza y pasa al otro lado
# (proyección perpendicular dentro de una cara, no por el borde), en mm
cand_lam = []
for a_, j_ in PARES_LAM:
    for x, y in ((a_, j_), (j_, a_)):
        for i in iverts[x]:
            loc, n_, _, d = T0[y].find_nearest(Vector(co0[i]), 0.04)
            if loc is None: continue
            s0 = (Vector(co0[i]) - loc).dot(n_)
            if abs(s0) > 0.0003 and d - abs(s0) < 0.0002: cand_lam.append((i, y, s0 > 0))
def cruces_lam(co, T):
    out = []
    for i, y, lado in cand_lam:
        loc, n_, _, d = T[y].find_nearest(Vector(co[i]), 0.04)
        if loc is None: continue
        s_ = (Vector(co[i]) - loc).dot(n_)
        if (s_ > 0) != lado and abs(s_) > 0.0005 and d - abs(s_) < 0.0002: out.append((i, y, abs(s_)))
    return out
print('LAMINAS: vértices junto a otra pieza', len(cand_lam))
print('CANDIDATOS', len(cand), 'ya dentro en reposo', len(base), 'pares con lámina', len(PARES_LAM))
vel = getattr(clips_enemigos, 'VELOCIDAD', {})
fails = []
for a in sorted(bpy.data.actions, key=lambda a: a.name):
    clip = a.name.split('_', 1)[1]
    if only and clip not in only: continue
    rig.animation_data.action = a; rig.animation_data.action_slot = a.slots[0]
    f0, f1 = int(a.frame_range[0]), int(a.frame_range[1])
    peor_r, peor_v, det_r, det_v, suelo, mats, hondo = 0, 0, {}, {}, {}, [], 0.0
    peor_l, det_l, hondo_l = 0, {}, 0.0
    ctrl = {s: [] for s in ('.L', '.R') if 'CTRL_Pie' + s in pb}
    for f in range(f0, f1 + 1):
        sc.frame_set(f); co = coords()
        bajo_c = clip in getattr(clips_enemigos, 'BAJO_SUELO', ())  # en su charco: lo que queda bajo el suelo no se ve
        reg = {}
        for k_, v_ in cuerpo_reg.pares(co).items():
            if bajo_c: v_ = {(i_, j_) for i_, j_ in v_ if co[list(cuerpo_reg.polys[k_[0]][i_]), 2].max() > 0}
            if v_: reg['/'.join(k_)] = len(v_)
        if sum(reg.values()) > peor_r: peor_r = sum(reg.values()); det_r = {**reg, '_f': f}
        T = arboles(co)
        dv = [x for x in profundos(co, T, cand) if (x[0], x[1]) not in base and not (bajo_c and co[x[0], 2] < 0)]
        hondo = max([hondo] + [d for _, _, d in dv])
        lam = Counter()
        for a_, j_ in PARES_LAM:
            x = set(T[a_].overlap(T[j_])) - base_lam[(a_, j_)]
            if bajo_c: x = {(fa, fb) for fa, fb in x if max(co[list(ipolys[a_][fa]), 2].max(), co[list(ipolys[j_][fb]), 2].max()) > 0}
            if x: lam['/'.join(sorted((tipo(a_), tipo(j_))))] += len(x)
        if sum(lam.values()) > peor_l: peor_l = sum(lam.values()); det_l = {**dict(lam.most_common(6)), '_f': f}
        for i, y, d in cruces_lam(co, T):
            if bajo_c and co[i, 2] < 0: continue
            if d > hondo_l: hondo_l = d; det_l['_hondo'] = (f'{tipo(isla[i])}>{tipo(y)}', f, tuple(np.round(co[i], 2).tolist()))
        if len(dv) > peor_v:
            peor_v = len(dv); det_v = {'_f': f}
            for i, j, d in dv:
                k = f'{tipo(isla[i])}>{tipo(j)}'; e = det_v.setdefault(k, [0, np.zeros(3), 0.0]); e[0] += 1; e[1] += co[i]; e[2] = max(e[2], d)
            det_v = {k: (v[0], tuple(np.round(v[1] / v[0], 2).tolist()), f'{v[2]*1000:.1f}mm') if k != '_f' else v for k, v in det_v.items()}
        for j in range(NI):
            z = co[iverts[j], 2].min(); t_ = tipo(j); suelo[t_] = min(suelo.get(t_, 1), z)
        for s in ctrl: ctrl[s].append(np.array(pb['CTRL_Pie' + s].head))
        mats.append(np.array([np.array(pb[n].matrix) for n in ('Hips', 'Head', 'Hand.L', 'Hand.R')]))
    exp = np.array([0.0, vel.get(clip, 0.0)])  # mira a -Y: el pie apoyado va hacia +Y a la velocidad del clip
    slide = 0.0
    for s, P in ctrl.items():
        P = np.array(P)
        for i in range(1, len(P)):
            if P[i, 2] < 0.0005 and P[i - 1, 2] < 0.0005:
                slide = max(slide, float(np.linalg.norm((P[i, :2] - P[i - 1, :2]) * sc.render.fps - exp)))
    gap = float(np.abs(mats[0] - mats[-1]).max()) if a.use_cyclic else 0.0
    bajo = {} if clip in getattr(clips_enemigos, 'BAJO_SUELO', ()) else         {k: round(float(-v) * 100, 1) for k, v in suelo.items() if v < (-0.0075 if k == 'cuerpo' else -0.003)}  # suela: 5 mm de compresión (+2,5 de margen); el charco de la Sombra, aparte
    ok = peor_r == 0 and hondo_l <= 0.003 and hondo <= 0.003 and gap < 1e-3 and slide < 0.05 and not bajo
    print(f'{"OK " if ok else "MAL"} {a.name:26s} f={f1 - f0}{"b" if a.use_cyclic else " "} zonas={peor_r} {det_r if peor_r else ""} '
          f'laminas={peor_l} roce_max={hondo_l*1000:.1f}mm {det_l if peor_l else ""} max_dentro={hondo*1000:.1f}mm vertices_dentro={peor_v} {det_v if peor_v else ""} desliz={slide:.3f}m/s cierre={gap:.4f} bajo_suelo_cm={bajo}', flush=True)
    if not ok: fails.append(a.name)
print('RESULTADO', 'OK' if not fails else 'FALLOS ' + ', '.join(fails))
