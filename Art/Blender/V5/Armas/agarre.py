# blender -b Personajes/Elfo/Elfo.blend --python Art/Blender/V5/Armas/agarre.py -- <agarre.json>
# Mano 'empuñe' del elfo: el puño de los clips se abre lo justo para que quede un túnel donde cabe un mango de radio R.
# Para cada apertura se busca el eje que más se aleja de la piel (distancia exacta a los triángulos, no a los vértices)
# dentro del puño cerrado; se elige el puño más cerrado en el que el mango cabe sin tocar. Se guarda el marco del
# mango en el espacio del hueso Hand.R (Y = hacia la hoja, Z = hacia los nudillos, origen en el centro del mango).
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import anim_lib, personajes

OUT = sys.argv[sys.argv.index('--') + 1]
R, L = 0.0140, 0.16          # radio y largo del mango (m): cubre toda la mano, del pulgar al talón
MARGEN = 0.0008              # holgura piel-mango: toca sin entrar
DEDOS = ('Index', 'Middle', 'Ring', 'Little')
PUNO = personajes.MANOS_ELFO['puño']

sc = bpy.context.scene
ob = next(o for o in sc.objects if o.type == 'ARMATURE')
mo = next(o for o in sc.objects if o.type == 'MESH' and o.parent == ob)
for m in mo.modifiers:
    if m.type == 'CORRECTIVE_SMOOTH': m.show_viewport = False
ob.animation_data.action = None
pb = ob.pose.bones
for b in pb: b.rotation_mode = 'QUATERNION'; b.matrix_basis.identity()
bpy.context.view_layer.update()
gname = {g.index: g.name for g in mo.vertex_groups}
dom = np.array([gname[max(v.groups, key=lambda g: g.weight).group] if v.groups else '' for v in mo.data.vertices], dtype=object)
rig = anim_lib.Rig(ob, personajes.CFG['Elfo'])

def coords():
    me = mo.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', a)
    a = a.reshape(-1, 3); M = np.array(mo.matrix_world)
    return a @ M[:3, :3].T + M[:3, 3]

def sel(*names): return np.isin(dom, [n + '.R' for n in names])
def phal(f): return [f'{f}{j}' for j in (1, 2, 3)]
def head(b): return Vector(ob.matrix_world @ pb[b + '.R'].head)
def tail(b): return Vector(ob.matrix_world @ pb[b + '.R'].tail)

def forma(s, sp):
    """Puño escalado: dedos s, pulgar s (y su apertura sp), separación de los dedos como el puño."""
    return dict(dedos=tuple(round(c * s, 1) for c in PUNO['dedos']), pulgar=tuple(round(c * s, 1) for c in PUNO['pulgar']),
                abrir=PUNO['abrir'], pulgar_abrir=sp)

def poner(shape):
    personajes.MANOS_ELFO['_prueba'] = shape
    for bn, (_, q) in rig.hand_shape('.R', {'_prueba': 1}).items(): pb[bn].rotation_quaternion = q
    bpy.context.view_layer.update()

MANO = sel('Hand', 'Thumb1', 'Thumb2', 'Thumb3', *[p for f in DEDOS for p in phal(f)])
POLYS = [tuple(p.vertices) for p in mo.data.polygons if all(MANO[i] for i in p.vertices)]

# marco de la mano: los dedos flexionan en su X negativa, la punta va hacia -Z del hueso (la palma)
poner(forma(0, 0))
yp = sum(((ob.matrix_world @ pb[f + '1.R'].matrix).to_3x3() @ Vector((0, 1, 0)) for f in DEDOS), Vector()).normalized()
n = -sum(((ob.matrix_world @ pb[f + '1.R'].matrix).to_3x3() @ Vector((0, 0, 1)) for f in DEDOS), Vector())
n = (n - yp * n.dot(yp)).normalized()
d0 = head('Little1') - head('Index1'); d0 = (d0 - n * d0.dot(n)).normalized()
M0 = sum((head(f + '1') for f in DEDOS), Vector()) / 4

def cilindro(C, d, r, seg=40):
    """Mango cerrado de triángulos (con tapas) para medir cruces exactos."""
    x = d.cross(n).normalized(); z = d.cross(x)
    vc = [C + d * w + (x * math.cos(2 * math.pi * i / seg) + z * math.sin(2 * math.pi * i / seg)) * r for w in (-L / 2, L / 2) for i in range(seg)]
    fc = [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)] + [tuple(range(seg))[::-1], tuple(range(seg, 2 * seg))]
    return BVHTree.FromPolygons(vc, fc)

def polys_de(*bones, alguno=False):
    m = sel(*bones); f = any if alguno else all
    return [tuple(p.vertices) for p in mo.data.polygons if f(m[i] for i in p.vertices)]
NUCLEO = {f"{f}{k}": polys_de(f"{f}{k}", alguno=True) for f in DEDOS + ("Thumb",) for k in (1, 2, 3)}  # también los triángulos del pliegue

def bvh(co, polys): return BVHTree.FromPolygons([Vector(c) for c in co], polys)

def eje(s_off, incl, cab=0.0, holg=0.003):
    """El mango cruza la palma en diagonal, a 'holg' de la palma y de los dedos abiertos (la piel del pliegue no se aplasta)."""
    d = (d0 * math.cos(incl) - yp * math.sin(incl)).normalized()
    d = (d * math.cos(cab) + n * math.sin(cab)).normalized()          # cabeceo: el lado del meñique más hondo o más alto
    poner(forma(0, 0)); bm = bvh(coords(), POLYS)
    lo, hi = 0.0, 0.08
    for _ in range(25):
        t = (lo + hi) / 2
        if cilindro(M0 + yp * s_off + n * t, d, R + holg).overlap(bm): lo = t
        else: hi = t
    return M0 + yp * s_off + n * hi, d

def gap(co, bone, C, d):
    m = dom == bone + '.R'; v = co[m] - np.array(C); ax = v @ np.array(d)
    rad = np.linalg.norm(v - ax[:, None] * np.array(d), axis=1); k = np.abs(ax) <= L / 2
    return float((rad[k] - R).min()) if k.any() else 0.05

# Los dedos se cierran a la vez; cada falange que toca el mango (cruce exacto de triángulos contra el mango
# engordado MARGEN) se detiene con las anteriores, y las siguientes siguen cerrando hasta tocar.
PASO = 1.5
RATE = (1.0, 0.85, 0.65)
def cerrar(C, d):
    cil = cilindro(C, d, R + MARGEN)
    ang = {f: [0.0, 0.0, 0.0] for f in DEDOS}; libre = {f: [True, True, True] for f in DEDOS}
    for f in DEDOS:
        for j in range(3): girar(f'{f}{j+1}', 0)
    for it in range(200):
        if not any(any(v) for v in libre.values()): break
        for f in DEDOS:
            for j in range(3):
                if libre[f][j]:
                    ang[f][j] = max(MAX[j], ang[f][j] - PASO * RATE[j])
                    if ang[f][j] <= MAX[j]: libre[f][j] = False
                girar(f'{f}{j+1}', ang[f][j])
        upd(); co = coords()
        for f in DEDOS:
            for k in range(3):
                if any(libre[f][:k + 1]) and bvh(co, NUCLEO[f'{f}{k+1}']).overlap(cil):
                    for j in range(k + 1):
                        if libre[f][j]: ang[f][j] += PASO * RATE[j]; libre[f][j] = False
                        girar(f'{f}{j+1}', ang[f][j])
        upd()
    co = coords()
    return ang, {f: [gap(co, f'{f}{k}', C, d) for k in (1, 2, 3)] for f in DEDOS}

def girar(b, curl, sp=0.0):
    pb[b + '.R'].rotation_quaternion = anim_lib.E(curl, 0, -sp)
def upd(): bpy.context.view_layer.update()
MAX = (-95, -110, -85)

mejor = None
for s_off in (0.004, 0.012):
    for incl in (6, 12, 18):
        for cab in (-12, -8, -4):
            C, d = eje(s_off, math.radians(incl), math.radians(cab)); ang, gaps = cerrar(C, d)
            score = sum(max(0.0, g) for v in gaps.values() for g in v)
            print('PRUEBA', s_off, incl, cab, 'hueco_total', round(score * 1000, 1), 'mm', {f: [round(a) for a in ang[f]] for f in DEDOS}, flush=True)
            if mejor is None or score < mejor[0]: mejor = (score, s_off, incl, cab)
_, S_OFF, INC, CAB = mejor
C, d = eje(S_OFF, math.radians(INC), math.radians(CAB)); ang, gaps = cerrar(C, d)
print('EJE', S_OFF, INC, CAB)
for f in DEDOS: print('DEDO', f, [round(a, 1) for a in ang[f]], 'hueco', [round(g * 1000, 1) for g in gaps[f]], 'mm')

# pulgar: se cierra por encima de los dedos hasta tocar el mango o los dedos (pares nuevos respecto a la mano abierta)
co = coords(); cil = cilindro(C, d, R + MARGEN)
DED = bvh(co, polys_de(*[p for f in DEDOS for p in phal(f)]))
meta = (head('Index2') + tail('Index2')) / 2
def toca(co, k):
    t = bvh(co, NUCLEO[f'Thumb{k}'])
    return bool(t.overlap(cil)) or (k > 1 and bool(t.overlap(DED)))
best = None
for sg in (1,):
    for sp in (10, 20, 30, 40, 50):
        t = [0.0, 0.0, 0.0]; lib = [True, True, True]
        for j in range(3): girar(f'Thumb{j+1}', 0, sp if j == 0 else 0)
        upd(); co = coords()
        if any(toca(co, k) for k in (1, 2, 3)): print('PULGAR', sg, sp, 'toca de partida'); continue
        for it in range(70):
            if not any(lib): break
            for j in range(3):
                if lib[j]:
                    t[j] += sg * PASO * (0.6, 1.0, 1.0)[j]
                    if abs(t[j]) >= (60, 80, 80)[j]: lib[j] = False
                girar(f'Thumb{j+1}', t[j], sp if j == 0 else 0)
            upd(); co = coords()
            for k in (1, 2, 3):
                if any(lib[:k]) and toca(co, k):
                    for j in range(k):
                        if lib[j]: t[j] -= sg * PASO * (0.6, 1.0, 1.0)[j]; lib[j] = False
                        girar(f'Thumb{j+1}', t[j], sp if j == 0 else 0)
            upd()
        score = (tail('Thumb3') - meta).length
        print('PULGAR', sg, sp, [round(x, 1) for x in t], 'punta-indice', round(score * 100, 2), 'cm', flush=True)
        if best is None or score < best[0]: best = (score, sp, list(t))
_, SP, T = best
for j in range(3): girar(f'Thumb{j+1}', T[j], SP if j == 0 else 0)
upd(); co = coords()
FORMA = dict(dedos={f: tuple(round(a, 1) for a in ang[f]) for f in DEDOS}, pulgar=tuple(round(v, 1) for v in T), abrir=0, pulgar_abrir=SP)
H = min(g for v in gaps.values() for g in v)

# ---------------------------------------------------------------- comprobación: mango de triángulos contra la mano
ov = cilindro(C, d, R).overlap(bvh(co, POLYS)); cruces = len(ov)
from collections import Counter
print('CRUCES_POR_HUESO', dict(Counter(dom[POLYS[j][0]] for _, j in ov)))
def pares_dedos(co):
    grupos = {f: phal(f) for f in DEDOS}; grupos['Thumb'] = ['Thumb2', 'Thumb3']
    T = {g: BVHTree.FromPolygons([Vector(c) for c in co], [tuple(p.vertices) for p in mo.data.polygons if all(sel(*b)[i] for i in p.vertices)])
         for g, b in grupos.items()}
    ks = list(T); return {f'{a}/{b}': len(T[a].overlap(T[b])) for i, a in enumerate(ks) for b in ks[i + 1:]}
poner(forma(0, 0)); reposo = pares_dedos(coords())
poner(FORMA); cierre = pares_dedos(coords())
nuevos = {k: v - reposo[k] for k, v in cierre.items() if v > reposo[k]}
print('COMPROBACION mango-mano', cruces, 'dedos (nuevos)', nuevos)

e = ((head('Middle2') + tail('Middle2')) / 2 - C); e = (e - d * e.dot(d)).normalized()   # filo hacia los nudillos
Y = -d; Z = e; X = Y.cross(Z).normalized(); Z = X.cross(Y)
G = Matrix((X, Y, Z)).transposed().to_4x4(); G.translation = C
Gh = (ob.matrix_world @ pb['Hand.R'].matrix).inverted() @ G
json.dump({'radio': R, 'largo': L, 'holgura_mm': round(H * 1000, 2), 'forma': FORMA, 'agarre_mano': [list(r) for r in Gh],
           'cruces_mango': cruces, 'cruces_dedos_nuevos': nuevos}, open(OUT, 'w'), indent=1)
print('GUARDADO', OUT)
