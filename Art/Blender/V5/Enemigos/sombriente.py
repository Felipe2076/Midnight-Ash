# El Sombriente: ser de oscuridad que sale de las sombras (Docs/Enemigos.md).
# Silueta gráfica de shooter de héroes (cabeza en cresta, hombros con púas, brazos larguísimos con tres garras)
# y aire gótico de soulslike (cuerpo enjuto con costillas, velo de jirones que se arrastra). Diseño original.
# Uso: blender -b --python sombriente.py
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
import modelado as M

T0 = time.time()
OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out'))
os.makedirs(OUT, exist_ok=True)
ALTO = 2.2
rng = np.random.default_rng(11)
M.limpiar()

N, CAD, P = [], [], {}
def nodo(nombre, p, r):
    N.append((*p, r)); P[nombre] = np.array(p, float); return len(N) - 1
def cadena(ids): CAD.append(list(ids))
def nrm(v): return v / np.linalg.norm(v)

# ------------------------------------------------------------- cuerpo enjuto y encorvado
pelvis = nodo('pelvis', (0, 0.04, 1.08), 0.10)
ci = nodo('cintura', (0, 0.06, 1.24), 0.095)
cb = nodo('costillas', (0, 0.08, 1.40), 0.14)
pe = nodo('pecho', (0, 0.10, 1.55), 0.165)
jo = nodo('joroba', (0, 0.17, 1.68), 0.15)
cu = nodo('cuello', (0, 0.05, 1.78), 0.055)
h0 = nodo('cabeza0', (0, -0.06, 1.83), 0.075)
h1 = nodo('cabeza1', (0, -0.04, 1.95), 0.068)
k0 = nodo('cresta0', (0, 0.03, 2.06), 0.048)
k1 = nodo('cresta1', (0, 0.12, 2.14), 0.026)            # cabeza alargada hacia atrás, sin rostro
me = nodo('menton', (0, -0.10, 1.755), 0.045)
cadena([pelvis, ci, cb, pe, jo, cu, h0, h1, k0, k1]); cadena([h0, me])

GARRAS, PUNTAS = [], []            # conos afilados (no pasan por los vóxeles: conservan la punta)
for s, L in ((1, 'L'), (-1, 'R')):
    ho = nodo('hombro' + L, (0.21 * s, 0.14, 1.66), 0.075)
    hx = nodo('hombroX' + L, (0.27 * s, 0.13, 1.64), 0.066)
    br = nodo('brazo' + L, (0.32 * s, 0.11, 1.45), 0.05)
    co = nodo('codo' + L, (0.37 * s, 0.08, 1.24), 0.056)            # codo huesudo
    an = nodo('antebrazo' + L, (0.42 * s, 0.04, 1.03), 0.042)
    mu = nodo('muneca' + L, (0.47 * s, 0.0, 0.83), 0.032)
    cadena([pe, ho, hx, br, co, an, mu])
    d = nrm(P['muneca' + L] - P['antebrazo' + L]); fw = nrm(np.array([0, -1.0, 0]) - d * -d[1])
    cv = nrm(np.cross(fw, d)); cv = cv if cv[0] * s < 0 else -cv          # palma hacia el cuerpo
    pa = nodo('palma' + L, P['muneca' + L] + d * 0.045, 0.036); cadena([mu, pa])
    for nombre, off in (('Index', 0.022), ('Middle', 0.0), ('Ring', -0.022)):
        kk = P['palma' + L] + d * 0.035 + fw * off
        f1 = kk + d * 0.06 + cv * 0.01; f2 = f1 + d * 0.05 + cv * 0.016
        cadena([pa, nodo(nombre + '1' + L, kk, 0.015), nodo(nombre + '2' + L, f1, 0.0135), nodo(nombre + '3' + L, f2, 0.012)])
        GARRAS.append((f2 - nrm(d + cv * 0.5) * 0.012, nrm(d + cv * 0.55), 0.135, 0.0135)); PUNTAS.append(f2)
    t0 = P['palma' + L] + fw * 0.03 + cv * 0.012
    t1 = t0 + nrm(fw * 0.7 + d * 0.5) * 0.04
    cadena([pa, nodo('Thumb1' + L, t0, 0.014), nodo('Thumb2' + L, t1, 0.012)])
    GARRAS.append((t1 - nrm(fw * 0.5 + d * 0.6) * 0.01, nrm(fw * 0.5 + d * 0.6 + cv * 0.3), 0.075, 0.012)); PUNTAS.append(t1)

cuerpo = M.esqueleto('Sombriente_alta', N, CAD)
M.inflar(cuerpo, P['pecho'] + (0, -0.12, 0.02), 0.16, 0.025, eje=(0.8, 1, 1))      # esternón marcado
M.inflar(cuerpo, P['cintura'] + (0, -0.06, 0), 0.12, -0.02)                         # vientre hundido

# ------------------------------------------------------------- púas (columna, hombros, codos)
from mathutils.bvhtree import BVHTree
_bvh = BVHTree.FromPolygons([Vector(v) for v in M.coords(cuerpo)], [tuple(p.vertices) for p in cuerpo.data.polygons])
def asentar(semilla, dirv, hundir=0.018):
    hit = _bvh.ray_cast(Vector(semilla + dirv * 0.6), Vector(-dirv))[0]
    return np.array(hit) - dirv * hundir
def puas_def():
    lista = []
    for zc, ang, lg, r in ((1.80, 0.45, 0.19, 0.036), (1.70, 0.75, 0.16, 0.033), (1.58, 1.0, 0.13, 0.028), (1.46, 1.2, 0.10, 0.024)):
        dirv = nrm(np.array([0, math.sin(ang), math.cos(ang)]))                # hacia atrás y arriba
        lista.append((asentar(np.array([0, P['joroba'][1] - 0.04, zc]), dirv), dirv, lg, r))
    for s, L in ((1, 'L'), (-1, 'R')):
        c = P['hombroX' + L]
        for dv, lg, r in (((0.45 * s, 0.25, 0.85), 0.15, 0.03), ((0.85 * s, 0.35, 0.40), 0.11, 0.025), ((0.15 * s, 0.6, 0.78), 0.09, 0.021)):
            dv = nrm(np.array(dv)); lista.append((asentar(c, dv), dv, lg, r))
        dv = nrm(np.array([0.25 * s, 0.95, 0.05])); lista.append((asentar(P['codo' + L], dv), dv, 0.09, 0.02))
    return lista
PUAS = puas_def()

def cono(bm, base, dirv, largo, radio, lados=6):
    m = Matrix.Translation(Vector(base) + Vector(dirv) * largo / 2) @ Vector(dirv).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=lados, radius1=radio, radius2=radio * 0.04, depth=largo, matrix=m)

# ------------------------------------------------------------- velo de jirones (8 tiras + enagua interior)
TIRAS = 8
def velo():
    bm = bmesh.new()
    def tira(th0, ancho, z0, r0, r1, largo, capa, nu, nv, semilla, cerrada=False):
        filas = []
        for iu in range(nu + (0 if cerrada else 1)):
            sx = iu / nu; th = th0 + (sx - 0.5) * ancho
            jag = 0.5 + 0.5 * math.sin(sx * math.pi * (3 if not cerrada else 14) + semilla) + 0.25 * math.sin(sx * 23 + semilla * 3)
            Lc = largo * (1 - 0.22 * max(0, jag))
            col = []
            for iv in range(nv + 1):
                t = iv / nv * Lc
                z = z0 - (z0 - 0.0) * t
                r = r0 + (r1 - r0) * min(t, 1) ** 0.85 + capa
                r += 0.018 * math.sin(sx * math.pi * 2 * (1 if not cerrada else 9) + semilla) * min(t * 2, 1)   # pliegues
                r += 0.03 * math.sin(t * 7 + semilla * 2.3) * t                 # ondea al caer
                th += 0.12 * math.sin(t * 4 + semilla) * t                     # se tuerce
                if z < 0.015: r += (0.015 - z) * 1.0; z = 0.015                 # lo que sobra se arrastra por el suelo
                if not cerrada: th_c = th0 + (th - th0) * (1 - 0.35 * t)        # la tira se estrecha hacia la punta
                else: th_c = th
                col.append(bm.verts.new((r * math.sin(th_c), r * math.cos(th_c), z)))
            filas.append(col)
        if cerrada: filas.append(filas[0])
        for a, b in zip(filas, filas[1:]):
            for j in range(nv): bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    al = np.random.default_rng(5)
    for i in range(TIRAS):
        th = (i + 0.5) * 2 * math.pi / TIRAS + al.uniform(-0.12, 0.12)   # 0 = espalda (+Y), pi = delante
        atras = math.cos(th)                                        # 1 detrás, -1 delante
        largo = (1.05 + 0.18 * atras) * al.uniform(0.88, 1.08)      # delante más cortas (no hay piernas), detrás se arrastran
        ancho = 2 * math.pi / TIRAS * al.uniform(1.05, 1.4)
        tira(th, ancho, 1.32, 0.085, (0.42 + 0.06 * atras) * al.uniform(0.85, 1.15), largo, 0.012 * (i % 2), 10, 30, i * 1.7 + al.uniform(0, 3))
    for i in range(6):                                              # jirones sueltos, largos y estrechos
        th = al.uniform(0, 2 * math.pi)
        tira(th, al.uniform(0.15, 0.25), 1.2, 0.1, al.uniform(0.33, 0.45), al.uniform(0.95, 1.12), 0.024, 3, 30, al.uniform(0, 6))
    tira(0.0, 2 * math.pi, 1.22, 0.08, 0.30, 0.78, -0.03, 96, 20, 0.4, cerrada=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new('Velo'); bm.to_mesh(mesh); bm.free()
    ob = bpy.data.objects.new('Velo', mesh); bpy.context.scene.collection.objects.link(ob)
    so = ob.modifiers.new('Grosor', 'SOLIDIFY'); so.thickness = 0.012; so.offset = 0
    M.aplicar(ob)
    return ob

bm = bmesh.new()
for b, dv, lg, r in PUAS: cono(bm, b, dv, lg, r, 6)
for b, dv, lg, r in GARRAS: cono(bm, b, dv, lg, r, 7)
mesh = bpy.data.meshes.new('Puas'); bm.to_mesh(mesh); bm.free()
puas = bpy.data.objects.new('Puas', mesh); bpy.context.scene.collection.objects.link(puas)
vel = velo()

# altura exacta (la punta de la cresta) y todo a la misma escala
k = ALTO / max(M.coords(cuerpo)[:, 2].max(), M.coords(puas)[:, 2].max())
for o in (cuerpo, puas, vel): M.poner(o, M.coords(o) * k)
P = {a: b * k for a, b in P.items()}; PUNTAS = [p * k for p in PUNTAS]
PUAS = [(b * k, dv, lg * k, r * k) for b, dv, lg, r in PUAS]; GARRAS = [(b * k, dv, lg * k, r * k) for b, dv, lg, r in GARRAS]

alta = cuerpo
M.fundir(alta, 0.0045)
_c = M.coords(alta)
from mathutils.kdtree import KDTree
_mano = np.array([b for a, b in P.items() if a.startswith(('palma', 'Index', 'Middle', 'Ring', 'Thumb'))])
_kd = KDTree(len(_mano))
for _i, _q in enumerate(_mano): _kd.insert(_q, _i)
_kd.balance()
_w = M.suave(0.025, 0.07, np.array([_kd.find(q)[2] for q in _c]))
M.mezclar_uniones(alta, 12, 0.7, proteger=_w)
M.facetar(alta, 1600, 0.8, proteger=_w)
print(f'fundido: {len(alta.data.vertices)} vértices, escala {k:.3f}, {time.time() - T0:.0f} s')

# ------------------------------------------------------------- rostro sin facciones: dos ojos y una grieta
u = nrm(P['cabeza1'] - P['cabeza0']); fr = nrm(np.array([0, -1.0, 0]) - u * -u[1]); lado = nrm(np.cross(u, fr))
CARA = P['cabeza0'] + u * 0.02 * k + fr * 0.072 * k
OJOS = [CARA + u * 0.022 * k + lado * sg * 0.03 * k for sg in (1, -1)]
BOCA = CARA - u * 0.04 * k
for o in OJOS: M.inflar(alta, o, 0.02 * k, -0.006 * k)
M.inflar(alta, CARA + u * 0.045 * k, 0.05 * k, 0.008 * k, eje=(0.7, 1, 1.8))            # ceja corrida, frente dura
# costillas: surcos sobre el pecho y los costados
co, n = M.coords(alta), M.normales(alta)
x, y, z = co.T
zona_c = M.suave(0.30 * k, 0.12 * k, np.linalg.norm((co - P['costillas'] - (0, 0, 0.06 * k)) * [1, 1.6, 0.8], axis=1))
costilla = np.sin((z - 0.9 * np.abs(x) * 0.45) * 62 / k) * zona_c * (y < P['costillas'][1] + 0.04 * k)
M.poner(alta, co + n * (costilla * 0.0045)[:, None])
M.ruido(alta, 9.0, 0.0025)

# ------------------------------------------------------------- pintura
C = {a: M.hex2lin(b) for a, b in dict(
    negro='#14121C', morado='#2B1F3D', morado_luz='#4A3866', acento='#9A6CFF', acento_luz='#D4C2FF',
    hueso='#5C4E74', hueso_luz='#9C8EC0', vacio='#08070B', velo='#231A33', velo_osc='#0D0B13').items()}
def mezcla(col, color, f):
    f = np.clip(f, 0, 1)[:, None]; return col * (1 - f) + color * f

def local_cara(c):
    d = c - CARA; return d @ lado, d @ u, d @ fr

def campos_cuerpo(c):
    x, y, z = c.T
    a, b, f = local_cara(c)
    nucleo = P['pecho'] + (0, -0.15 * k, 0.0)
    fuerza = np.maximum(M.suave(0.42 * k, 0.04 * k, np.linalg.norm(c - nucleo, axis=1)),
                        M.suave(0.16 * k, 0.02 * k, np.min([np.linalg.norm(c - o, axis=1) for o in OJOS], axis=0)) * 0.9)
    grieta = np.abs(M.ruido_np(c, 6.0, 2.2)) < 0.03 * fuerza                             # más anchas cerca del origen
    grieta |= (np.linalg.norm((c - nucleo) * [1, 3, 0.45], axis=1) < 0.05 * k) & (np.abs(x) < 0.012 * k)   # tajo del esternón
    ojo = np.zeros(len(c))
    for sg in (1, -1):
        aa = a - sg * 0.03 * k; bb = b - 0.022 * k + aa * sg * 0.35                       # ojos rasgados hacia arriba
        ojo = np.maximum(ojo, M.suave(1.2, 0.7, np.hypot(aa / (0.025 * k), bb / (0.0095 * k))) * (f > -0.03 * k))
    boca_b = -0.04 * k + 0.004 * k * np.sin(a / k * 260) + 0.002 * k * np.sin(a / k * 610)
    boca = (np.abs(b - boca_b) < 0.0022 * k) & (np.abs(a) < 0.04 * k) & (f > -0.03 * k)
    return grieta, ojo, boca

def pintura_cuerpo(c, nn):
    x, y, z = c.T
    grieta, ojo, boca = campos_cuerpo(c)
    col = np.tile(C['negro'], (len(c), 1))
    col = mezcla(col, C['morado'], M.suave(-0.2, 0.8, nn[:, 2]) * 0.8 + M.suave(0.0, 0.5, M.ruido_np(c, 3.0, 1.0)) * 0.3)
    col = mezcla(col, C['morado_luz'], (costillas_luz(c, nn)) * 0.6)
    col = mezcla(col, C['vacio'], M.suave(1.30 * k, 1.10 * k, z) * 0.9)                    # se deshace hacia el velo
    col = mezcla(col, C['acento'], grieta * 0.9)
    a, b, f = local_cara(c)
    col = mezcla(col, C['vacio'], M.suave(0.07 * k, 0.03 * k, np.hypot(a, b - 0.0)) * (f > -0.02 * k) * 0.7)   # máscara oscura
    col = mezcla(col, C['acento'], ojo); col = mezcla(col, C['acento_luz'], ojo ** 6 * 0.7)
    col = mezcla(col, C['acento'], boca * 0.8)
    for t in PUNTAS: col = mezcla(col, C['hueso'], M.suave(0.02 * k, 0.012 * k, np.linalg.norm(c - t, axis=1)))
    return col

def costillas_luz(c, nn):
    x, y, z = c.T
    zona = M.suave(0.30 * k, 0.12 * k, np.linalg.norm((c - P['costillas'] - (0, 0, 0.06 * k)) * [1, 1.6, 0.8], axis=1))
    return np.clip(np.sin((z - 0.9 * np.abs(x) * 0.45) * 62 / k), 0, 1) ** 2 * zona * (y < P['costillas'][1] + 0.04 * k)

def emision_cuerpo(c, nn):
    grieta, ojo, boca = campos_cuerpo(c)
    e = np.zeros((len(c), 4)); e[:, 3] = 1
    f = np.maximum.reduce([grieta * 0.55, ojo * 1.0, boca * 0.6])
    e[:, :3] = f[:, None] * C['acento'][:3]
    return e

def pintura_puas(c, nn):
    # púas y garras de hueso violáceo, más claras hacia la punta (se leen en la oscuridad)
    t = np.zeros(len(c))
    for b, dv, lg, r in PUAS + GARRAS:
        rel = c - b; s_ = rel @ dv; dist = np.linalg.norm(rel - np.outer(s_, dv), axis=1)
        dentro = (s_ > -0.01) & (s_ < lg + 0.01) & (dist < r * 1.4)
        t = np.where(dentro, np.clip(s_ / lg, 0, 1), t)
    col = mezcla(np.tile(C['hueso'], (len(c), 1)), C['hueso_luz'], t ** 1.5)
    return mezcla(col, C['negro'], M.suave(0.25, 0.0, t) * 0.8)

def pintura_velo(c, nn):
    x, y, z = c.T
    col = mezcla(np.tile(C['velo'], (len(c), 1)), C['velo_osc'], M.suave(1.1 * k, 0.2 * k, z))
    col = mezcla(col, C['morado'], M.suave(0.2, 0.6, M.ruido_np(c * [1, 1, 0.3], 5.0, 7.0)) * 0.5 * M.suave(0.3 * k, 1.0 * k, z))
    jiron = M.suave(0.35, 0.1, np.abs(M.ruido_np(c * [1, 1, 0.25], 9.0, 3.0)))               # vetas verticales del tejido
    col = mezcla(col, C['velo_osc'], jiron * 0.35)
    col = mezcla(col, C['vacio'], M.suave(0.35 * k, 0.03 * k, z) * 0.8)                        # se funde con la sombra
    return col

def emision_velo(c, nn):
    z = c[:, 2]; e = np.zeros((len(c), 4)); e[:, 3] = 1
    humo = M.suave(0.30 * k, 0.02 * k, z) * M.suave(0.25, 0.55, M.ruido_np(c, 6.0, 4.4)) * 0.18   # humo violeta a ras de suelo
    e[:, :3] = humo[:, None] * C['acento'][:3]
    return e

def vacio(c, nn):
    e = np.zeros((len(c), 4)); e[:, 3] = 1; return e

M.pintar(alta, pintura_cuerpo); M.pintar(alta, emision_cuerpo, 'Emision')
M.pintar(puas, pintura_puas); M.pintar(puas, vacio, 'Emision')
M.pintar(vel, pintura_velo); M.pintar(vel, emision_velo, 'Emision')
print(f'pintado: {time.time() - T0:.0f} s')

# ------------------------------------------------------------- malla de juego y textura
M.activar(alta); bpy.ops.object.duplicate(); baja = bpy.context.active_object; baja.name = 'Sombriente'
for a in list(baja.data.color_attributes): baja.data.color_attributes.remove(a)
M.reducir(baja, 30000)
copias = []
for o in (puas, vel):
    cp = o.copy(); cp.data = o.data.copy(); bpy.context.scene.collection.objects.link(cp)
    for a in list(cp.data.color_attributes): cp.data.color_attributes.remove(a)
    copias.append(cp)
n_cuerpo = len(baja.data.polygons); n_puas = len(copias[0].data.polygons)
baja = M.unir([baja] + copias, 'Sombriente')
peso = np.ones(len(baja.data.polygons)); peso[n_cuerpo + n_puas:] = 0.5        # el velo, oscuro y liso, con menos resolución
M.hornear(baja, os.path.join(OUT, 'Sombriente_Color.png'), os.path.join(OUT, 'Sombriente_Emision.png'), alta=[alta, puas, vel], peso_uv=peso)
M.normales_ponderadas(baja)
for o in (alta, puas, vel): bpy.data.objects.remove(o, do_unlink=True)
tri = sum(len(p.vertices) - 2 for p in baja.data.polygons)
dims = baja.dimensions
print(f'malla de juego: {tri} triángulos, {dims.x:.2f} × {dims.y:.2f} × {dims.z:.2f} m, {time.time() - T0:.0f} s')
baja['referencias'] = {a: list(map(float, b)) for a, b in P.items()}
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'Sombriente_modelo.blend'))
M.revisar([baja], os.path.join(OUT, 'Sombriente_revision.png'), vistas=('front', '3q', 'side', 'back', 'cara'), alto=ALTO)
print(f'listo en {time.time() - T0:.0f} s')
