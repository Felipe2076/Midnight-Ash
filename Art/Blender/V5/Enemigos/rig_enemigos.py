# Rig de los enemigos de Midnight Ash (Necrófago y Sombriente) con la nomenclatura del elfo,
# para animarlos con anim_lib (poses clave, IK de pies, resortes y pasadas de colisión).
# Uso: blender -b <modelo estático P.blend> --python rig_enemigos.py -- <Necrofago|Sombriente> <salida.blend>
# Pesos: cada vértice del cuerpo se etiqueta con la cápsula de volumen más cercana (distancia menos radio),
# la misma con la que se modeló, y se suaviza por la malla. La ropa y la cuerda copian el peso de la piel
# que tienen debajo (se deforman igual: no la atraviesan). Las piezas duras van rígidas a un hueso.
import bpy, sys, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

argv = sys.argv[sys.argv.index('--') + 1:]
TAG, OUT = argv[0], argv[1]
sc = bpy.context.scene
mo = next(o for o in sc.objects if o.type == 'MESH' and 'referencias' in o)
assert mo.matrix_world == Matrix.Identity(4)
P = {k: np.array(v, float) for k, v in mo['referencias'].to_dict().items()}
me = mo.data; NV = len(me.vertices)
co = np.empty(NV * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
ED = np.empty(len(me.edges) * 2, np.int64); me.edges.foreach_get('vertices', ED); ED = ED.reshape(-1, 2)
ALTURA = float(co[:, 2].max())

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def seg_dist(p, a, b):
    ab = b - a; t = np.clip(((p - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1), t

# ------------------------------------------------------------- islas de la malla
par = np.arange(NV)
def raiz(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
for a, b in ED:
    ra, rb = raiz(a), raiz(b)
    if ra != rb: par[ra] = rb
isla = np.array([raiz(i) for i in range(NV)])
ids, isla, cuenta = np.unique(isla, return_inverse=True, return_counts=True)
CUERPO = int(np.argmax(cuenta))
islas = [np.nonzero(isla == j)[0] for j in range(len(ids))]
print('ISLAS', len(islas), 'cuerpo', cuenta[CUERPO])

# ------------------------------------------------------------- desenredar la geometría en reposo
# Ninguna cara puede cortar a otra: cada capa sale hacia fuera (por la normal de la piel) en pasos de 0,6 mm
# hasta que deja de cortar a la de debajo, y la cadena se tensa eslabón a eslabón. Solo se admiten las raíces
# de dientes y garras metidas en la carne y los nudos que abrazan la cuerda.
MAPA_ISLAS = {'Necrofago': {11502: 'cuerpo', 3462: 'chaleco', 3352: 'lino', 2532: 'pantalon', 552: 'cuerda', 256: 'grillete',
                            96: 'nudo', 63: 'cabo', 84: 'cadena', 30: 'garra', 24: 'diente'},
              'Sombriente': {14: 'garra', 12: 'pua', 682: 'tira', 248: 'jiron', 4032: 'enagua'}}.get(TAG, {})
NOMBRE_ISLA = {j: ('cuerpo' if j == CUERPO else MAPA_ISLAS.get(int(cuenta[j]), 'otra')) for j in range(len(islas))}
PERMITIDOS = {('cuerpo', 'garra'), ('cuerpo', 'diente'), ('diente', 'diente'), ('cuerda', 'nudo'), ('cabo', 'nudo'), ('cabo', 'cuerda')}
CAPAS = {'cuerpo': 0, 'pantalon': 1, 'lino': 2, 'cuerda': 3, 'nudo': 3, 'cabo': 3, 'chaleco': 4}
POLYS = [tuple(pp.vertices) for pp in me.polygons]
PSET = [frozenset(pp) for pp in POLYS]
PIS = np.array([isla[pp[0]] for pp in POLYS])

def pares_cruce(c):
    t = BVHTree.FromPolygons([Vector(x) for x in c], POLYS, epsilon=0.0)
    return [(i, j) for i, j in t.overlap(t) if i < j and not (PSET[i] & PSET[j])]

def desenredar(max_it=40, paso=0.0005):
    """Donde una cara de tela corta la piel (triángulos grandes sobre el hombro), sus vértices salen por la normal de la
    piel en pasos de 0,5 mm (como mucho 12 mm). Igual con los dos cabos de la cuerda, que se cruzaban entre sí."""
    bpoly_ = [POLYS[i] for i in range(len(POLYS)) if PIS[i] == CUERPO]
    tb = BVHTree.FromPolygons([Vector(x) for x in co], bpoly_)
    nrm = np.zeros((NV, 3)); dist = np.zeros(NV)
    for j, ix in enumerate(islas):
        if NOMBRE_ISLA[j] in CAPAS and j != CUERPO:
            for i in ix:
                loc, n_, fi, d = tb.find_nearest(Vector(co[i])); nrm[i] = n_; dist[i] = d
    D = np.zeros(NV); base = co.copy(); lateral = {}
    for it in range(max_it):
        mover = set(); cat = {}
        for a_, b_ in pares_cruce(co):
            na, nb2 = NOMBRE_ISLA[PIS[a_]], NOMBRE_ISLA[PIS[b_]]
            if PIS[a_] == PIS[b_] or na not in CAPAS or nb2 not in CAPAS: continue
            kk = '/'.join(sorted((na, nb2)))
            if 'cuerpo' in (na, nb2): mover.update(POLYS[b_ if na == 'cuerpo' else a_])
            elif na == nb2 == 'cabo':  # los dos cabos se separan entre sí en horizontal
                ca_, cb_ = co[islas[PIS[a_]]].mean(0), co[islas[PIS[b_]]].mean(0); dv = cb_ - ca_; dv[2] = 0; dv /= max(np.linalg.norm(dv), 1e-9)
                for v in POLYS[a_]: lateral[v] = -dv
                for v in POLYS[b_]: lateral[v] = dv
            else: continue
            cat[kk] = cat.get(kk, 0) + 1
        if it % 5 == 0 or not (mover or lateral): print('DESENREDAR', it, sum(cat.values()), 'max_mm', round(D.max() * 1000, 1), cat)
        if not (mover or lateral): break
        if mover: idx = np.array(sorted(mover)); D[idx] = np.minimum(D[idx] + paso, 0.012)
        for v, dv in lateral.items(): base[v] += dv * paso
        lateral.clear()
        co[:] = base + nrm * D[:, None]
    return D

def tensar_cadena():
    """Cada eslabón se aleja del anterior (de medio en medio milímetro, arrastrando a los siguientes) hasta no tocarlo."""
    eslab = [j for j in range(len(islas)) if NOMBRE_ISLA[j] == 'cadena']
    if not eslab: return
    gr = next(j for j in range(len(islas)) if NOMBRE_ISLA[j] == 'grillete')
    cen_ = lambda j: co[islas[j]].mean(0)
    orden = [min(eslab, key=lambda j: np.linalg.norm(cen_(j) - cen_(gr)))]; resto = [j for j in eslab if j != orden[0]]
    while resto:
        nx = min(resto, key=lambda j: np.linalg.norm(cen_(j) - cen_(orden[-1]))); orden.append(nx); resto.remove(nx)
    def toca(a_, b_):
        ta = BVHTree.FromPolygons([Vector(x) for x in co], [POLYS[i] for i in np.nonzero(PIS == a_)[0]])
        tb2 = BVHTree.FromPolygons([Vector(x) for x in co], [POLYS[i] for i in np.nonzero(PIS == b_)[0]])
        return len(ta.overlap(tb2))
    # Dos eslabones enganchados se tocan cuando tiran uno del otro: primero se prueba darles holgura (acercar el
    # eslabón al anterior, arrastrando a los siguientes) y, si no basta, separarlos.
    total = 0.0; quedan = 0
    for k_ in range(1, len(orden)):
        if not toca(orden[k_ - 1], orden[k_]): continue
        d = cen_(orden[k_]) - cen_(orden[k_ - 1]); d /= np.linalg.norm(d)
        if co[islas[orden[k_]], 2].min() < 0.004: d[2] = 0.0; d /= np.linalg.norm(d)  # tendido: se mueve por el suelo
        guardado = co.copy(); hecho = False
        dirs = [-d, d] + [np.array(v, float) / np.linalg.norm(v) for v in
                          ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (1, 1, 1), (-1, 1, 1), (1, -1, 1), (-1, -1, 1))]
        for n_ in range(1, 17):  # el desplazamiento más pequeño, en cualquier dirección, que los suelte sin bajar del suelo
            for dv in dirs:
                co[:] = guardado
                for j in orden[k_:]: co[islas[j]] += dv * 0.0005 * (n_ + 1)  # medio milímetro de margen
                if co[np.concatenate([islas[j] for j in orden[k_:]]), 2].min() < 0.0005: continue
                if not toca(orden[k_ - 1], orden[k_]): hecho = True; total += (n_ + 1) * 0.5; break
            if hecho: break
        if not hecho: co[:] = guardado; quedan += 1
    print('CADENA holgura', total, 'mm en total; sin resolver', quedan)

if TAG == 'Necrofago':  # el velo del Sombriente nace dentro de la cadera a propósito: no se desenreda
    D = desenredar()
    tensar_cadena()
    me.vertices.foreach_set('co', co.ravel()); me.update()
    print('DESENREDO max_mm', round(D.max() * 1000, 1), 'vertices', int((D > 0).sum()))

# ------------------------------------------------------------- armadura
arm = bpy.data.armatures.new('Rig ' + TAG)
rig = bpy.data.objects.new('Rig ' + TAG, arm); sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
for o in sc.objects: o.select_set(False)
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.edit_bones
FRONT = Vector((0, -1, 0))

def nb(name, head, tail, parent, deform=True, connect=False, roll='x', z_hint=None):
    b = eb.new(name); b.head = Vector(head); b.tail = Vector(tail)
    b.parent = eb[parent] if parent else None; b.use_connect = connect; b.use_deform = deform
    y = b.vector.normalized()
    if z_hint is not None:
        z = Vector(z_hint) - y * y.dot(Vector(z_hint)); b.align_roll(z.normalized())
    elif roll == 'front':  # brazos: Z hacia delante, +X = flexión hacia delante (convención del elfo)
        z = FRONT - y * y.dot(FRONT); b.align_roll(z.normalized())
    else:  # tronco y piernas: X = +X mundial
        x = Vector((1, 0, 0)); x = (x - y * y.dot(x)).normalized(); b.align_roll(x.cross(y))
    return b

def V(*a): return Vector(a)
def p(n): return Vector(P[n])

SEGS = []      # (a, b, ra, rb, hueso o [(t_fin, hueso), ...]) cápsulas de volumen para etiquetar la piel
RIGIDAS = {}   # índice de isla -> hueso
EXTRA = {}     # TAG -> datos para pesos especiales

def lados():
    return (('L', '.L', 1), ('R', '.R', -1))

# =============================================================== NECRÓFAGO
def necrofago():
    k = float(P['pecho'][2] / 1.22)  # escala del modelado (alto exacto)
    HX = float(P['craneo'][0])
    nb('Root', (0, 0, 0), (0, 0, 0.14), None)
    nb('Hips', (0, 0.03 * k, 0.72 * k), (0, 0.035 * k, 0.86 * k), 'Root')
    nb('Spine', (0, 0.035 * k, 0.86 * k), (0, 0.045 * k, 1.10 * k), 'Hips', connect=True)
    nb('Chest', (0, 0.045 * k, 1.10 * k), (0, 0.06 * k, 1.42 * k), 'Spine', connect=True)
    nb('Neck', (0, 0.06 * k, 1.42 * k), (HX, -0.13 * k, 1.53 * k), 'Chest', connect=True)
    nb('Head', (HX, -0.13 * k, 1.53 * k), (HX, -0.20 * k, 1.76 * k), 'Neck', connect=True)
    nb('Mandibula', (HX, -0.205 * k, 1.515 * k), (HX, -0.29 * k, 1.395 * k), 'Head')
    # barriga: dos huesos que se hinchan (escala) y rebotan (resorte)
    nb('Panza', (0, 0.03 * k, 0.97 * k), (0, -0.30 * k, 0.97 * k), 'Spine', z_hint=(0, 0, 1))
    nb('PanzaBaja', (0, 0.03 * k, 0.80 * k), (0, -0.28 * k, 0.76 * k), 'Hips', z_hint=(0, 0, 1))
    for L, s_, sg in lados():
        c = np.array([HX + 0.10 * sg, -0.21, 1.56]) * k
        nb('Oreja' + s_, c - np.array([0.012 * sg, 0, 0.02]) * k, c + np.array([0.012 * sg, -0.01, 0.035]) * k, 'Head', z_hint=(sg, 0, 0))
        nb('Shoulder' + s_, (0.08 * sg * k, 0.07 * k, 1.44 * k), p('hombro' + L), 'Chest', roll='front')
        nb('UpperArm' + s_, p('hombro' + L), p('codo' + L), 'Shoulder' + s_, connect=True, roll='front')
        nb('Forearm' + s_, p('codo' + L), p('muneca' + L), 'UpperArm' + s_, connect=True, roll='front')
        kn = (p('Index0' + L) + p('Middle0' + L) + p('Ring0' + L) + p('Pinky0' + L)) / 4
        nb('Hand' + s_, p('muneca' + L), kn, 'Forearm' + s_, connect=True, roll='front')
        # palma hacia atrás: el dorso (Z del dedo) es lo contrario de la dirección de flexión
        for fn, src in (('Index', 'Index'), ('Middle', 'Middle'), ('Ring', 'Ring'), ('Little', 'Pinky'), ('Thumb', 'Thumb')):
            pts = [p(f'{src}{i}{L}') for i in range(4)]
            curl = (pts[3] - pts[1]) - (pts[1] - pts[0]).normalized() * (pts[3] - pts[1]).dot((pts[1] - pts[0]).normalized())
            dorsal = -curl.normalized() if curl.length > 1e-4 else Vector((-0.45 * sg, 0.9, 0)) * -1
            parent = 'Hand' + s_
            for i in range(3):
                nb(f'{fn}{i+1}{s_}', pts[i], pts[i + 1], parent, connect=i > 0, z_hint=dorsal); parent = f'{fn}{i+1}{s_}'
        ball = (p('antepie_in' + L) + p('antepie_ex' + L)) / 2 + V(0, 0, 0.004)
        tip = sum((p(f'dedo{i}t' + L) for i in range(5)), Vector()) / 5
        nb('Thigh' + s_, p('cadera' + L), p('rodilla' + L), 'Hips')
        nb('Shin' + s_, p('rodilla' + L), p('tobillo' + L), 'Thigh' + s_, connect=True)
        nb('Foot' + s_, p('tobillo' + L), ball, 'Shin' + s_, connect=True)
        nb('Toe' + s_, ball, Vector((tip.x, tip.y, ball.z * 0.5)), 'Foot' + s_, connect=True)

    # cápsulas de volumen (las cadenas de necrofago.py con sus radios) -> hueso
    r = lambda x: x * k
    def S(a, b, ra, rb, bone): SEGS.append((P[a], P[b], r(ra), r(rb), bone))
    S('pelvis', 'vientre_bajo', 0.20, 0.26, 'Hips'); S('vientre_bajo', 'vientre', 0.26, 0.33, 'Spine')
    S('vientre', 'pecho', 0.33, 0.27, [(0.55, 'Spine'), (1.0, 'Chest')]); S('pecho', 'espalda', 0.27, 0.25, 'Chest')
    S('espalda', 'nuca', 0.25, 0.15, 'Chest'); S('nuca', 'cuello', 0.15, 0.115, 'Neck')
    S('cuello', 'craneo', 0.115, 0.102, [(0.3, 'Neck'), (1.0, 'Head')]); S('craneo', 'boveda', 0.102, 0.094, 'Head')
    S('pelvis', 'espalda', 0.20, 0.25, [(0.22, 'Hips'), (0.5, 'Spine'), (1.0, 'Chest')])
    S('craneo', 'maxilar', 0.102, 0.046, 'Head')
    S('maxilar', 'mejillaL', 0.046, 0.018, 'Head'); S('maxilar', 'mejillaR', 0.046, 0.018, 'Head')
    S('menton', 'lengua', 0.03, 0.026, 'Mandibula'); S('lengua', 'cuello', 0.026, 0.115, [(0.45, 'Mandibula'), (1.0, 'Neck')])
    for L, s_, sg in lados():
        S('pecho', 'costado' + L, 0.27, 0.17, 'Chest')
        S('craneo', 'pomulo' + L, 0.102, 0.03, 'Head')
        S('craneo', 'rama' + L, 0.102, 0.029, [(0.6, 'Head'), (1.0, 'Mandibula')])
        S('rama' + L, 'angulo' + L, 0.029, 0.026, 'Mandibula'); S('angulo' + L, 'menton', 0.026, 0.03, 'Mandibula')
        S('mejilla' + L, 'angulo' + L, 0.018, 0.026, [(0.5, 'Head'), (1.0, 'Mandibula')])
        S('pelvis', 'cadera' + L, 0.20, 0.15, [(0.55, 'Hips'), (1.0, 'Thigh' + s_)])
        S('cadera' + L, 'muslo' + L, 0.15, 0.13, 'Thigh' + s_); S('muslo' + L, 'rodilla' + L, 0.13, 0.092, 'Thigh' + s_)
        S('rodilla' + L, 'gemelo' + L, 0.092, 0.085, 'Shin' + s_); S('gemelo' + L, 'tobillo' + L, 0.085, 0.06, 'Shin' + s_)
        S('tobillo' + L, 'planta' + L, 0.06, 0.062, 'Foot' + s_); S('planta' + L, 'antepie_in' + L, 0.062, 0.05, 'Foot' + s_)
        S('tobillo' + L, 'talon' + L, 0.06, 0.058, 'Foot' + s_); S('planta' + L, 'antepie_ex' + L, 0.062, 0.045, 'Foot' + s_)
        S('antepie_in' + L, 'antepie_ex' + L, 0.05, 0.045, 'Foot' + s_)
        for i, (rb, rt) in enumerate(((0.03, 0.025), (0.021, 0.018), (0.019, 0.016), (0.018, 0.015), (0.016, 0.013))):
            S('antepie_in' + L if i < 2 else 'antepie_ex' + L, f'dedo{i}b' + L, 0.045, rb, 'Toe' + s_)
            S(f'dedo{i}b' + L, f'dedo{i}t' + L, rb, rt, 'Toe' + s_)
        S('nuca', 'trapecio' + L, 0.15, 0.12, [(0.5, 'Chest'), (1.0, 'Shoulder' + s_)])
        S('trapecio' + L, 'hombro' + L, 0.12, 0.13, 'Shoulder' + s_); S('espalda', 'hombro' + L, 0.25, 0.13, [(0.6, 'Chest'), (1.0, 'Shoulder' + s_)])
        S('hombro' + L, 'biceps' + L, 0.13, 0.10, 'UpperArm' + s_); S('biceps' + L, 'codo' + L, 0.10, 0.078, 'UpperArm' + s_)
        S('codo' + L, 'antebrazo' + L, 0.078, 0.088, 'Forearm' + s_); S('antebrazo' + L, 'muneca' + L, 0.088, 0.058, 'Forearm' + s_)
        E = 1.25
        S('muneca' + L, 'palma' + L, 0.058, 0.03 * E, 'Hand' + s_); S('muneca' + L, 'palmaB' + L, 0.058, 0.027 * E, 'Hand' + s_)
        S('palma' + L, 'palmaB' + L, 0.03 * E, 0.027 * E, 'Hand' + s_)
        for fn, src, r0 in (('Index', 'Index', 0.019), ('Middle', 'Middle', 0.0195), ('Ring', 'Ring', 0.0185), ('Little', 'Pinky', 0.016)):
            r0 *= E * 1.18; rr = (r0, r0 * 0.86, r0 * 0.74, r0 * 0.62)
            S('palma' + L if fn in ('Index', 'Middle') else 'palmaB' + L, f'{src}0' + L, 0.03 * E, rr[0], 'Hand' + s_)
            for i in range(3): S(f'{src}{i}' + L, f'{src}{i+1}' + L, rr[i], rr[i + 1], f'{fn}{i+1}{s_}')
        rr = tuple(x * E for x in (0.024, 0.019, 0.016, 0.013))
        S('palma' + L, 'Thumb0' + L, 0.03 * E, rr[0], 'Hand' + s_)
        for i in range(3): S(f'Thumb{i}' + L, f'Thumb{i+1}' + L, rr[i], rr[i + 1], f'Thumb{i+1}{s_}')
    EXTRA['k'] = k; EXTRA['HX'] = HX

    # piezas duras y cadenas secundarias por isla
    cen = [co[ix].mean(0) for ix in islas]; n = [len(ix) for ix in islas]
    garras = [j for j in range(len(islas)) if n[j] == 30]
    dientes = [j for j in range(len(islas)) if n[j] == 24]
    eslabones = [j for j in range(len(islas)) if n[j] == 84]
    grillete = next(j for j in range(len(islas)) if n[j] == 256)
    cabos = [j for j in range(len(islas)) if n[j] == 63]
    puntas = {f'{fn}3{s_}': p(f'{src}3{L}') for L, s_, _ in lados() for fn, src in (('Index', 'Index'), ('Middle', 'Middle'), ('Ring', 'Ring'), ('Little', 'Pinky'), ('Thumb', 'Thumb'))}
    for j in garras:
        base = co[islas[j]][np.argmin([min((Vector(c) - t).length for t in puntas.values()) for c in co[islas[j]]])]
        RIGIDAS[j] = min(puntas, key=lambda b: (Vector(base) - puntas[b]).length)
    zcorte = (co[np.concatenate([islas[j] for j in dientes]), 2].min() + co[np.concatenate([islas[j] for j in dientes]), 2].max()) / 2
    for j in dientes: RIGIDAS[j] = 'Head' if cen[j][2] > zcorte else 'Mandibula'
    RIGIDAS[grillete] = 'Shin.L'
    # cadena: el ojal (el más cercano al grillete) va con el grillete; un hueso por eslabón, de contacto a contacto
    orden = sorted(eslabones, key=lambda j: np.linalg.norm(cen[j] - cen[grillete]))
    chain = [orden[0]]; rest_ = orden[1:]
    while rest_:  # recorrer la cadena de vecino en vecino
        nxt = min(rest_, key=lambda j: np.linalg.norm(cen[j] - cen[chain[-1]])); chain.append(nxt); rest_.remove(nxt)
    RIGIDAS[chain[0]] = 'Shin.L'
    # un hueso por eslabón colgante; el tramo que toca el suelo (eslabones 4 a 7) va en un solo hueso: la unión 4-5 solo
    # admite 4° sin cruzarse y el suelo la forzaba; la 3-4 admite 20°
    parent = 'Shin.L'; cadena = []; NC = 4
    for i, j in enumerate(chain[1:NC + 1], 1):
        a = (cen[chain[i - 1]] + cen[j]) / 2
        if i < NC: b = (cen[j] + cen[chain[i + 1]]) / 2
        else: b = cen[chain[-1]] + (cen[chain[-1]] - cen[chain[-2]]) / 2
        name = f'Cadena.{i}'; nb(name, a, b, parent, connect=i > 1, z_hint=(0, 0, 1)); parent = name
        cadena.append(name)
        for jj in (chain[i:i + 1] if i < NC else chain[NC:]): RIGIDAS[jj] = name
    EXTRA['cadena'] = cadena
    # los cabos de la cuerda descansan sobre el muslo: copian la piel de debajo como la ropa (sin hueso propio)
    EXTRA['zcorte_cabeza'] = float(P['menton'][2] - 0.035 * k)  # por debajo, la piel es del pecho aunque esté cerca de la barbilla

# =============================================================== SOMBRIENTE
VELO = {}      # isla del velo -> tipo ('tira', 'jiron', 'enagua'); sus pesos salen de las cadenas por ángulo
def sombriente():
    k = float(P['pecho'][2] / 1.55)
    nb('Root', (0, 0, 0), (0, 0, 0.14), None)
    nb('Hips', (0, 0.04 * k, 1.02 * k), (0, 0.06 * k, 1.24 * k), 'Root')
    nb('Spine', (0, 0.06 * k, 1.24 * k), (0, 0.08 * k, 1.40 * k), 'Hips', connect=True)
    nb('Chest', (0, 0.08 * k, 1.40 * k), (0, 0.11 * k, 1.70 * k), 'Spine', connect=True)
    nb('Neck', (0, 0.11 * k, 1.70 * k), (0, 0.02 * k, 1.80 * k), 'Chest', connect=True)
    nb('Head', (0, 0.02 * k, 1.80 * k), (0, 0.05 * k, 2.10 * k), 'Neck', connect=True)
    cen = [co[ix].mean(0) for ix in islas]; n = [len(ix) for ix in islas]
    garras = [j for j in range(len(islas)) if n[j] == 14]
    puas = [j for j in range(len(islas)) if n[j] == 12]
    def punta(j):  # la punta de la garra: el vértice más lejano de su base (el centro de los demás)
        pts = co[islas[j]]; c_ = pts.mean(0); return pts[np.argmax(np.linalg.norm(pts - c_, axis=1))]
    r = lambda x: x * k
    def S(a, b, ra, rb, bone): SEGS.append((P[a], P[b], r(ra), r(rb), bone))
    S('pelvis', 'cintura', 0.10, 0.095, 'Hips'); S('cintura', 'costillas', 0.095, 0.14, 'Spine')
    S('costillas', 'pecho', 0.14, 0.165, 'Chest'); S('pecho', 'joroba', 0.165, 0.15, 'Chest')
    S('joroba', 'cuello', 0.15, 0.055, [(0.5, 'Chest'), (1.0, 'Neck')]); S('cuello', 'cabeza0', 0.055, 0.075, [(0.4, 'Neck'), (1.0, 'Head')])
    S('cabeza0', 'cabeza1', 0.075, 0.068, 'Head'); S('cabeza1', 'cresta0', 0.068, 0.048, 'Head'); S('cresta0', 'cresta1', 0.048, 0.026, 'Head')
    S('cabeza0', 'menton', 0.075, 0.045, 'Head')
    for L, s_, sg in lados():
        nb('Shoulder' + s_, (0.06 * sg * k, 0.13 * k, 1.64 * k), p('hombroX' + L), 'Chest', roll='front')
        nb('UpperArm' + s_, p('hombroX' + L), p('codo' + L), 'Shoulder' + s_, connect=True, roll='front')
        nb('Forearm' + s_, p('codo' + L), p('muneca' + L), 'UpperArm' + s_, connect=True, roll='front')
        kn = (p('Index1' + L) + p('Middle1' + L) + p('Ring1' + L)) / 3
        nb('Hand' + s_, p('muneca' + L), kn, 'Forearm' + s_, connect=True, roll='front')
        mias = [j for j in garras if cen[j][0] * sg > 0]
        for fn, pts in (('Index', [p('Index1' + L), p('Index2' + L), p('Index3' + L)]), ('Middle', [p('Middle1' + L), p('Middle2' + L), p('Middle3' + L)]),
                        ('Ring', [p('Ring1' + L), p('Ring2' + L), p('Ring3' + L)]), ('Thumb', [p('palma' + L), p('Thumb1' + L), p('Thumb2' + L)])):
            j = min(mias, key=lambda j: np.linalg.norm(cen[j] - np.array(pts[-1])))
            pts = pts + [Vector(punta(j))]; mias.remove(j)
            curl = (pts[3] - pts[1]) - (pts[1] - pts[0]).normalized() * (pts[3] - pts[1]).dot((pts[1] - pts[0]).normalized())
            dorsal = -curl.normalized() if curl.length > 1e-4 else Vector((0, 1, 0))
            parent = 'Hand' + s_
            for i in range(3):
                nb(f'{fn}{i+1}{s_}', pts[i], pts[i + 1], parent, connect=i > 0, z_hint=dorsal); parent = f'{fn}{i+1}{s_}'
            RIGIDAS[j] = f'{fn}3{s_}'
        S('pecho', 'hombro' + L, 0.165, 0.075, [(0.5, 'Chest'), (1.0, 'Shoulder' + s_)]); S('hombro' + L, 'hombroX' + L, 0.075, 0.066, 'Shoulder' + s_)
        S('hombroX' + L, 'brazo' + L, 0.066, 0.05, 'UpperArm' + s_); S('brazo' + L, 'codo' + L, 0.05, 0.056, 'UpperArm' + s_)
        S('codo' + L, 'antebrazo' + L, 0.056, 0.042, 'Forearm' + s_); S('antebrazo' + L, 'muneca' + L, 0.042, 0.032, 'Forearm' + s_)
        S('muneca' + L, 'palma' + L, 0.032, 0.036, 'Hand' + s_)
        for fn in ('Index', 'Middle', 'Ring'):
            S('palma' + L, fn + '1' + L, 0.036, 0.015, 'Hand' + s_)
            S(fn + '1' + L, fn + '2' + L, 0.015, 0.0135, f'{fn}1{s_}'); S(fn + '2' + L, fn + '3' + L, 0.0135, 0.012, f'{fn}2{s_}')
        S('palma' + L, 'Thumb1' + L, 0.036, 0.014, 'Thumb1' + s_); S('Thumb1' + L, 'Thumb2' + L, 0.014, 0.012, 'Thumb2' + s_)
    # púas: rígidas al hueso más cercano (la del codo, con el antebrazo)
    segs_h = {b.name: (np.array(b.head), np.array(b.tail)) for b in eb if b.use_deform and b.name != 'Root'}
    for j in puas:
        base = co[islas[j]][np.argsort(np.linalg.norm(co[islas[j]] - cen[j], axis=1))[:6]].mean(0)
        if min(np.linalg.norm(base - P['codo' + L]) for L in 'LR') < 0.06 * k:
            RIGIDAS[j] = 'Forearm' + ('.L' if base[0] > 0 else '.R'); continue
        RIGIDAS[j] = min(segs_h, key=lambda bn: seg_dist(base[None], *segs_h[bn])[0][0])
    # velo: una cadena de 4 tramos por tira, por su línea central (de la cadera al suelo)
    ZT = 1.30 * k
    for j in range(len(islas)):
        if n[j] in (682, 248, 4032): VELO[j] = {682: 'tira', 248: 'jiron', 4032: 'enagua'}[n[j]]
    tiras = sorted([j for j, t in VELO.items() if t == 'tira'], key=lambda j: math.atan2(cen[j][0], cen[j][1] - 0.05 * k))
    cadenas = []
    def progreso(pts, rf):  # recorrido desde la cadera: lo que cae más lo que se arrastra por el suelo
        rr = np.hypot(pts[:, 0], pts[:, 1] - 0.05 * k)
        return (ZT - pts[:, 2]) + np.where(pts[:, 2] < 0.04, np.maximum(rr - rf, 0), 0)
    for i, j in enumerate(tiras):
        pts = co[islas[j]]
        ang = np.arctan2(pts[:, 0], pts[:, 1] - 0.05 * k); a0 = math.atan2(np.sin(ang).mean(), np.cos(ang).mean())
        cerca = np.abs((ang - a0 + np.pi) % (2 * np.pi) - np.pi) < 0.12
        suelo = pts[cerca & (pts[:, 2] < 0.04)]
        rf = float(np.hypot(suelo[:, 0], suelo[:, 1] - 0.05 * k).min()) if len(suelo) else 1.0
        s = progreso(pts, rf); smax = float(s[cerca].max())
        nodos = []
        for q in (0.0, 0.25, 0.5, 0.75, 1.0):
            sel = cerca & (np.abs(s - q * smax) < 0.04 * k)
            if sel.sum() < 2: sel = cerca & (np.abs(s - q * smax) < 0.10 * k)
            nodos.append(pts[sel].mean(0))
        nodos[0] = np.array([nodos[0][0] * 0.6, 0.05 * k + (nodos[0][1] - 0.05 * k) * 0.6, ZT])  # nace dentro de la cadera
        key = f'V{i}'; parent = 'Hips'
        for sg_ in range(4):
            out = Vector((nodos[sg_][0], nodos[sg_][1] - 0.05 * k, 0)).normalized()
            nb(f'Faldon.{key}.{sg_+1}', nodos[sg_], nodos[sg_ + 1], parent, connect=sg_ > 0, z_hint=out); parent = f'Faldon.{key}.{sg_+1}'
        cadenas.append((key, a0, rf, smax))
    EXTRA['velo'] = cadenas; EXTRA['k'] = k; EXTRA['progreso'] = progreso

# =============================================================== IK de pies (igual que el elfo)
def pies_ik():
    for s in ('.L', '.R'):
        ank, ball, tip = eb['Foot' + s].head.copy(), eb['Toe' + s].head.copy(), eb['Toe' + s].tail.copy()
        heel = Vector((ank.x, ank.y + 0.04, 0.0)); fwd = Vector((tip.x, tip.y, 0.0))
        c = nb('CTRL_Pie' + s, heel, fwd, 'Root', False, z_hint=(0, 0, 1))
        bb = nb('CTRL_PieBola' + s, ball, ball + (ank - ball).normalized() * 0.08, c.name, False, z_hint=(0, 0, 1))
        nb('MCH_Tobillo' + s, ank, ank + Vector((0, 0, 0.05)), bb.name, False, z_hint=(0, -1, 0))
        t = eb['Toe' + s]
        d = nb('CTRL_Dedos' + s, t.head, t.tail, c.name, False); d.roll = t.roll
        knee = eb['Shin' + s].head.copy(); leg = (eb['Thigh' + s].head - ank).length
        nb('CTRL_Rodilla' + s, knee + Vector((0, -leg * 0.8, 0)), knee + Vector((0, -leg * 0.8 - 0.06, 0)), c.name, False)

{'Necrofago': necrofago, 'Sombriente': sombriente}[TAG]()
if 'Thigh.L' in eb: pies_ik()
REST = {b.name: (np.array(b.head), np.array(b.tail)) for b in eb}
DEFORM = [b.name for b in eb if b.use_deform and b.name != 'Root']
bpy.ops.object.mode_set(mode='OBJECT')

# ------------------------------------------------------------- pesos del cuerpo: cápsula más cercana + difusión
body = islas[CUERPO]
W = {n: np.zeros(NV) for n in DEFORM}
pc = co[body]
best = np.full(len(body), np.inf); lab = np.empty(len(body), object)
ZC = EXTRA.get('zcorte_cabeza')
for a, b, ra, rb, bone in SEGS:
    d, t = seg_dist(pc, a, b); d = d - (ra + (rb - ra) * t)
    if isinstance(bone, str): names = np.full(len(body), bone, object)
    else:
        names = np.empty(len(body), object); lo = 0.0
        for t_end, bn in bone: names[(t >= lo) & (t <= t_end + 1e-9)] = bn; lo = t_end
    if ZC is not None and ({bone} if isinstance(bone, str) else {bn for _, bn in bone}) & {'Head', 'Mandibula'}:
        d = np.where(pc[:, 2] < ZC, np.inf, d)
    m = d < best; best[m] = d[m]; lab[m] = names[m]
for n in set(lab): W[n][body[lab == n]] = 1.0

# vecinos por arista (solo dentro del cuerpo) para difundir
def difundir(arrs, iters, mask=None):
    deg = np.zeros(NV); np.add.at(deg, ED[:, 0], 1); np.add.at(deg, ED[:, 1], 1)
    for _ in range(iters):
        for n, w in arrs.items():
            acc = np.zeros(NV); np.add.at(acc, ED[:, 0], w[ED[:, 1]]); np.add.at(acc, ED[:, 1], w[ED[:, 0]])
            nw = 0.5 * w + 0.5 * acc / np.maximum(deg, 1)
            arrs[n] = nw if mask is None else np.where(mask, nw, w)

if TAG == 'Necrofago':
    k = EXTRA['k']; HX = EXTRA['HX']
    # barriga: una parte del tronco sigue a Panza / PanzaBaja con caída elipsoidal desde su centro
    torso = W['Hips'] + W['Spine'] + W['Chest']
    for bn, c, rad in (('Panza', np.array([0, -0.16, 0.97]) * k, np.array([0.40, 0.36, 0.30]) * k),
                       ('PanzaBaja', np.array([0, -0.18, 0.76]) * k, np.array([0.34, 0.30, 0.16]) * k)):
        e = np.linalg.norm((co - c) / rad, axis=1)
        f = (1 - smooth(0.6, 1.25, e)) * smooth(0.06, -0.08, co[:, 1] - 0.03 * k)  # mitad delantera y costados
        moved = torso * f
        for t in ('Hips', 'Spine', 'Chest'):
            share = np.where(torso > 0, W[t] / np.maximum(torso, 1e-9), 0); W[t] = W[t] - moved * share
        W[bn] = W[bn] + moved; torso = W['Hips'] + W['Spine'] + W['Chest']
difundir(W, 7, mask=np.isin(np.arange(NV), body))

if TAG == 'Necrofago':
    # tejido blando de la ingle: la panza descansa sobre los muslos y la ropa, la cuerda y la piel se tocan.
    # Promedio espacial (no por la malla) de cadera, barriga y muslos, sin mezclar un lado con el otro:
    # lo que está pegado se mueve junto y ninguna capa atraviesa a la de al lado al levantar la pierna.
    from mathutils.kdtree import KDTree
    BL = [n for n in ('Hips', 'Spine', 'PanzaBaja', 'Panza', 'Thigh.L', 'Thigh.R') if n in W]
    zona = body[(co[body, 2] > 0.36 * k) & (co[body, 2] < 0.98 * k) & (np.abs(co[body, 0]) < 0.46 * k)]
    kd = KDTree(len(body))
    for i in body: kd.insert(co[i], int(i))
    kd.balance()
    RAD = 0.11 * k
    for _ in range(3):
        Wb = np.stack([W[n] for n in BL], 1); new = Wb.copy()
        for i in zona:
            nb_ = kd.find_range(co[i], RAD)
            js = np.array([j for _, j, _ in nb_]); ds = np.array([d for _, _, d in nb_])
            same = (co[js, 0] * co[i, 0] >= 0) | (np.abs(co[js, 0]) < 0.03 * k) | (abs(co[i, 0]) < 0.03 * k)
            g = np.exp(-(ds[same] / (0.5 * RAD)) ** 2)
            v = (Wb[js[same]] * g[:, None]).sum(0) / g.sum()
            tot = Wb[i].sum(); new[i] = v * (tot / max(v.sum(), 1e-9))
        for j_, n in enumerate(BL): W[n] = new[:, j_]

if TAG == 'Necrofago':
    # orejas: lo que sobresale del cráneo dentro del elipsoide de cada oreja, con degradado desde la raíz
    for L, s_, sg in lados():
        c = np.array([HX + 0.10 * sg, -0.21, 1.56]) * k
        ang = math.radians(-28 * sg); R_ = np.array([[math.cos(ang), -math.sin(ang), 0], [math.sin(ang), math.cos(ang), 0], [0, 0, 1]])
        loc = (co - c) @ R_  # al marco del elipsoide
        e = np.linalg.norm(loc / (np.array([0.013, 0.03, 0.044]) * k * 1.25), axis=1)
        out = sg * (co[:, 0] - HX) - 0.083 * k
        f = (1 - smooth(0.8, 1.0, e)) * smooth(0.0, 0.025 * k, out)
        f[~np.isin(np.arange(NV), body)] = 0
        moved = W['Head'] * f; W['Head'] -= moved; W['Oreja' + s_] = W['Oreja' + s_] + moved

# ------------------------------------------------------------- campo de pesos suave: piel y capas leen lo mismo
# Las capas (pantalón, lino, chaleco, cuerda) están a 3-25 mm de la piel. Si en un punto la piel y cada capa
# tienen los mismos pesos, el skinning las mueve con la misma transformación y el orden de las capas se conserva:
# ninguna atraviesa a otra. El campo es un promedio gaussiano (R = 6 cm) de los pesos de la piel cercana que mira
# hacia el mismo lado (no mezcla el brazo con el costado ni un lado con el otro).
from mathutils.kdtree import KDTree
bpoly = [tuple(pp.vertices) for pp in me.polygons if isla[pp.vertices[0]] == CUERPO]
tree = BVHTree.FromPolygons([Vector(c) for c in co], bpoly)
Wraw = np.stack([W[n] for n in DEFORM], 1)
vn = np.array([v.normal for v in me.vertices])
kdb = KDTree(len(body))
for i in body: kdb.insert(co[i], int(i))
kdb.balance()
SUAVE = {'Hips', 'Spine', 'Chest', 'Neck', 'Panza', 'PanzaBaja', 'Shoulder.L', 'Shoulder.R', 'UpperArm.L', 'UpperArm.R',
         'Thigh.L', 'Thigh.R', 'Shin.L', 'Shin.R'}
RS = 0.06 * EXTRA.get('k', 1.0)
def campo(x, n_ref, r=RS):
    nb_ = kdb.find_range(x, r)
    js = np.array([j for _, j, _ in nb_]); ds = np.array([d for _, _, d in nb_])
    ok = (vn[js] @ n_ref > 0.25) & ((co[js, 0] * x[0] >= 0) | (np.abs(co[js, 0]) < 0.04) | (abs(x[0]) < 0.04))
    if ok.sum() < 3: return None
    g = np.exp(-(ds[ok] / (0.5 * RS)) ** 2)
    return (Wraw[js[ok]] * g[:, None]).sum(0) / g.sum()
dom = np.array(DEFORM, object)[np.argmax(Wraw, 1)]
Wm = Wraw.copy()
zona_s = [i for i in body if dom[i] in SUAVE and Wraw[i][[DEFORM.index(n) for n in SUAVE if n in DEFORM]].sum() > 0.6]
for i in zona_s:
    v = campo(co[i], vn[i])
    if v is not None: Wm[i] = v
for j, ix in enumerate(islas):
    if j == CUERPO or j in VELO: continue
    if j in RIGIDAS:
        Wm[ix] = 0; Wm[ix, DEFORM.index(RIGIDAS[j])] = 1; continue
    for i in ix:  # la tela copia, por coordenadas baricéntricas, los pesos (ya suavizados) de la piel que tiene debajo
        loc, nrm_, fi, d = tree.find_nearest(Vector(co[i]))
        vs = list(bpoly[fi]); P3 = co[vs]
        if len(vs) == 3:
            w = np.array(barycentric_transform(loc, *[Vector(x) for x in P3], Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))))
            w = np.clip(w, 0, None); w /= max(w.sum(), 1e-9)
        else:
            dd = np.linalg.norm(P3 - np.array(loc), axis=1); w = 1 / np.maximum(dd, 1e-6); w /= w.sum()
        Wm[i] = (Wm[vs] * w[:, None]).sum(0)
print('CAMPO suave', len(zona_s), 'vertices de piel')
# velo: cada vértice (tiras, jirones, enagua) mezcla las dos cadenas vecinas por ángulo y los tramos por recorrido;
# lo que se solapa en un mismo ángulo pesa igual y se mueve igual (las capas del velo no se atraviesan)
if VELO:
    k = EXTRA['k']; cads = sorted(EXTRA['velo'], key=lambda c: c[1]); angs = np.array([c[1] for c in cads])
    for j, tipo_ in VELO.items():
        ix = islas[j]; pts = co[ix]
        a_v = np.arctan2(pts[:, 0], pts[:, 1] - 0.05 * k)
        rel = (a_v[:, None] - angs[None, :]) % (2 * np.pi)
        i0 = rel.argmin(1); i1 = (i0 + 1) % len(cads)
        gap = (angs[i1] - angs[i0]) % (2 * np.pi); u = rel[np.arange(len(ix)), i0] / np.maximum(gap, 1e-6)
        u = u * u * (3 - 2 * u)
        Wm[ix] = 0
        for ci, wc in ((i0, 1 - u), (i1, u)):
            for q in range(len(ix)):
                key, a0, rf, smax = cads[ci[q]]
                t = float(EXTRA['progreso'](pts[q:q + 1], rf)[0] / smax)
                hip = 1 - smooth(0.02, 0.10, t)
                segw = [1 - smooth(0.19, 0.31, t), smooth(0.19, 0.31, t) - smooth(0.44, 0.56, t),
                        smooth(0.44, 0.56, t) - smooth(0.69, 0.81, t), smooth(0.69, 0.81, t)]
                if hip > 0:  # la raíz del velo nace dentro de la cintura: pesa como la piel que la rodea
                    loc, nrm_, fi, d = tree.find_nearest(Vector(pts[q]))
                    v = campo(np.array(loc), np.array(nrm_), max(RS, d + 0.02))
                    if v is None: v = np.eye(len(DEFORM))[DEFORM.index('Hips')]
                    Wm[ix[q]] += wc[q] * hip * v
                for sg_ in range(4): Wm[ix[q], DEFORM.index(f'Faldon.{key}.{sg_+1}')] += wc[q] * (1 - hip) * segw[sg_]
    print('VELO', len(VELO), 'islas con', len(cads), 'cadenas')
# dientes y garras van metidos en la carne: la carne que los rodea se mueve rígida con ellos
for j, bone in RIGIDAS.items():
    if NOMBRE_ISLA.get(j) not in ('diente', 'garra'): continue  # (el Sombriente: sus garras salen de la yema)
    pts = co[islas[j]]
    d = np.min(np.linalg.norm(co[body][:, None, :] - pts[None, ::3, :], axis=2), axis=1) if len(body) * len(pts[::3]) < 4e6 else None
    f = 1 - smooth(0.012, 0.024, d) if NOMBRE_ISLA[j] == 'diente' else 1 - smooth(0.008, 0.016, d)
    sel = f > 0
    Wm[body[sel]] *= (1 - f[sel])[:, None]; Wm[body[sel], DEFORM.index(bone)] += f[sel]

# 4 influencias y normalizar
Wm[Wm < 0.01] = 0
keep = np.argsort(-Wm, 1)[:, :4]
mask = np.zeros_like(Wm, bool); np.put_along_axis(mask, keep, True, 1)
Wm = np.where(mask, Wm, 0); Wm /= Wm.sum(1, keepdims=True).clip(1e-9)
assert (Wm.sum(1) > 0.999).all(), 'vértices sin peso'
for g in list(mo.vertex_groups): mo.vertex_groups.remove(g)
for jx, n in enumerate(DEFORM):
    col = Wm[:, jx]; nz = np.nonzero(col > 0)[0]
    g = mo.vertex_groups.new(name=n)
    for w_ in np.unique(np.round(col[nz], 4)):
        sel = nz[np.round(col[nz], 4) == w_]; g.add(sel.tolist(), float(w_), 'REPLACE')
print('PESOS', 'influencias', int((Wm > 0).sum(1).max()), 'grupos', len(mo.vertex_groups))
mo.parent = rig
md = mo.modifiers.new('Deformación', 'ARMATURE'); md.object = rig
bpy.ops.object.mode_set(mode='OBJECT')

# ------------------------------------------------------------- IK y calibración del polo (el reposo no cambia)
pb = rig.pose.bones
for b in pb: b.rotation_mode = 'QUATERNION'
if 'Thigh.L' in pb:
    for s in ('.L', '.R'):
        ik = pb['Shin' + s].constraints.new('IK'); ik.name = 'IK pierna'
        ik.target = rig; ik.subtarget = 'MCH_Tobillo' + s; ik.pole_target = rig; ik.pole_subtarget = 'CTRL_Rodilla' + s
        ik.chain_count = 2; ik.use_stretch = False
        dt = pb['Foot' + s].constraints.new('DAMPED_TRACK'); dt.name = 'Apuntar a la bola'
        dt.target = rig; dt.subtarget = 'CTRL_PieBola' + s
        cr = pb['Toe' + s].constraints.new('COPY_ROTATION'); cr.name = 'Dedos del pie'
        cr.target = rig; cr.subtarget = 'CTRL_Dedos' + s
        rest = {n: pb[n].matrix.copy() for n in ('Thigh' + s, 'Shin' + s)}
        def err(a):
            ik.pole_angle = math.radians(a); bpy.context.view_layer.update()
            return sum(sum(abs(x) for row in (pb[n].matrix - rest[n]) for x in row) for n in rest)
        best_a = min(range(-180, 181, 2), key=err)
        best_a = min(np.arange(best_a - 2, best_a + 2, 0.1), key=err)
        ik.pole_angle = math.radians(best_a); bpy.context.view_layer.update()
        print('POLE', s, round(float(best_a), 1), 'err', round(err(best_a), 5))

# ------------------------------------------------------------- colecciones y formas de control
for c in list(arm.collections_all): arm.collections.remove(c)
cols = {n: arm.collections.new(n) for n in ('Deformación', 'Dedos', 'Secundarios', 'Controles', 'Mecanismo')}
for b in arm.bones:
    n = b.name
    if n.startswith('MCH_'): cols['Mecanismo'].assign(b)
    elif n.startswith('CTRL_') or n == 'Root': cols['Controles'].assign(b)
    elif n.startswith(('Index', 'Middle', 'Ring', 'Little', 'Thumb')): cols['Dedos'].assign(b)
    elif n.startswith(('Oreja', 'Cadena', 'Cabo', 'Panza', 'Faldon', 'Velo', 'Jiron')): cols['Secundarios'].assign(b)
    else: cols['Deformación'].assign(b)
cols['Mecanismo'].is_visible = False
arm.bones['Root'].use_deform = True  # sin grupo: para que el FBX "solo deformación" conserve la raíz
wc = bpy.data.collections.new('Formas de control'); sc.collection.children.link(wc); wc.hide_render = wc.hide_viewport = True
def widget(name, verts, edges):
    m = bpy.data.meshes.new(name); m.from_pydata(verts, edges, []); o = bpy.data.objects.new(name, m); wc.objects.link(o); return o
circ = widget('WGT_Circulo', [(math.cos(a) * 0.5, 0, math.sin(a) * 0.5) for a in np.linspace(0, 2 * math.pi, 25)[:-1]], [(i, (i + 1) % 24) for i in range(24)])
cube = widget('WGT_Cubo', [(x, y, z) for x in (-.5, .5) for y in (0, 1) for z in (-.5, .5)], [(0, 1), (1, 3), (3, 2), (2, 0), (4, 5), (5, 7), (7, 6), (6, 4), (0, 4), (1, 5), (2, 6), (3, 7)])
for b in pb:
    if b.name.startswith('CTRL_Pie') and 'Bola' not in b.name:
        b.custom_shape = cube; b.custom_shape_scale_xyz = (1.2, 1, 0.3); b.color.palette = 'THEME01' if b.name.endswith('.R') else 'THEME04'
    elif b.name.startswith('CTRL_'): b.custom_shape = circ
arm.display_type = 'OCTAHEDRAL'
mo['segs_pesos'] = len(SEGS)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('GUARDADO', OUT, 'huesos', len(arm.bones), 'deform', len(DEFORM))
