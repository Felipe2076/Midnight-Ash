# El Necrófago: carroñero hinchado que come cadáveres y revienta (Docs/Enemigos.md).
# Modelado sobre el concepto del usuario (frente y perfil): panza enorme con tajo cosido y tres pústulas,
# cabeza calva hundida entre los hombros con la boca abierta, brazos hasta las rodillas con garras,
# chaleco abierto con capa de lino, pantalón corto rasgado, cuerda, pies vendados y grillete con cadena.
# Uso: blender -b --python necrofago.py -- <salida> [bloque]
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
import modelado as M

T0 = time.time()
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(ARGS[0] if ARGS else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out'))
ETAPA = ARGS[1] if len(ARGS) > 1 else 'todo'
CONCEPTO = os.path.join(OUT, 'necrofago_concepto.webp')
if not os.path.exists(CONCEPTO):                                       # en el repositorio: Docs/Capturas
    CONCEPTO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'Docs', 'Capturas', 'Necrofago_Concepto.webp')
os.makedirs(OUT, exist_ok=True)
ALTO = 1.75
rng = np.random.default_rng(11)
M.limpiar()

# ------------------------------------------------------------- esqueleto de volúmenes (medido sobre el concepto)
N, CAD, P, R, NOM = [], [], {}, {}, []
def nodo(nombre, p, r):
    N.append((*p, r)); P[nombre] = np.array(p, float); R[nombre] = r; NOM.append(nombre); return len(N) - 1
def cadena(ids): CAD.append(list(ids))
def nrm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)

HX = -0.025                                                   # la cabeza, un poco hacia su derecha
pelvis = nodo('pelvis', (0, 0.03, 0.70), 0.20)
vb = nodo('vientre_bajo', (0, -0.10, 0.80), 0.26)
vi = nodo('vientre', (0, -0.09, 0.97), 0.33)
pe = nodo('pecho', (0, 0.0, 1.22), 0.27)
es = nodo('espalda', (0, 0.10, 1.45), 0.25)                   # joroba
nu = nodo('nuca', (0, 0.05, 1.58), 0.15)
cu = nodo('cuello', (HX + 0.005, -0.11, 1.53), 0.115)
cr = nodo('craneo', (HX, -0.235, 1.595), 0.102)
bo = nodo('boveda', (HX, -0.21, 1.65), 0.094)
cadena([pelvis, vb, vi, pe, es, nu, cu, cr, bo]); cadena([pelvis, es])
for s in (1, -1): cadena([pe, nodo('costado' + ('L' if s > 0 else 'R'), (0.20 * s, 0.03, 1.28), 0.17)])     # tórax ancho bajo los hombros
# mandíbula abierta y colgando: maxilar, ramas, ángulos, mentón; mejillas que cierran los lados
mx = nodo('maxilar', (HX, -0.29, 1.525), 0.046)
cadena([cr, mx])
for s in (1, -1): cadena([cr, nodo('pomulo' + ('L' if s > 0 else 'R'), (HX + 0.06 * s, -0.29, 1.56), 0.03)])
me_ = nodo('menton', (HX, -0.285, 1.385), 0.03)
for s, L in ((1, 'L'), (-1, 'R')):
    ra = nodo('rama' + L, (HX + 0.072 * s, -0.235, 1.50), 0.029)
    an = nodo('angulo' + L, (HX + 0.062 * s, -0.255, 1.425), 0.026)
    mj = nodo('mejilla' + L, (HX + 0.045 * s, -0.275, 1.475), 0.018)
    cadena([cr, ra, an, me_]); cadena([mx, mj, an])
lengua = nodo('lengua', (HX, -0.262, 1.41), 0.026); cadena([me_, lengua, cu])

PUNTAS, GARRAS = [], []           # yemas de los dedos y garras (base, dirección, largo, radio)
for s, L in ((1, 'L'), (-1, 'R')):
    # piernas cortas y gruesas, separadas; pies grandes con cinco dedos
    ca = nodo('cadera' + L, (0.16 * s, 0.03, 0.72), 0.15)
    mu = nodo('muslo' + L, (0.21 * s, 0.0, 0.58), 0.13)
    ro = nodo('rodilla' + L, (0.235 * s, -0.02, 0.44), 0.092)
    ge = nodo('gemelo' + L, (0.24 * s, 0.03, 0.31), 0.085)
    to = nodo('tobillo' + L, (0.245 * s, 0.02, 0.12), 0.06)
    ta = nodo('talon' + L, (0.25 * s, 0.07, 0.052), 0.058)
    pl = nodo('planta' + L, (0.258 * s, -0.05, 0.056), 0.062)
    ai = nodo('antepie_in' + L, (0.225 * s, -0.13, 0.044), 0.05)
    ae = nodo('antepie_ex' + L, (0.30 * s, -0.12, 0.039), 0.045)
    cadena([pelvis, ca, mu, ro, ge, to, pl, ai]); cadena([to, ta]); cadena([pl, ae]); cadena([ai, ae])
    for i, (b, t, rb, rt) in enumerate((((0.205, -0.17, 0.034), (0.198, -0.222, 0.023), 0.03, 0.025),
                                         ((0.245, -0.172, 0.031), (0.247, -0.212, 0.016), 0.021, 0.018),
                                         ((0.274, -0.165, 0.029), (0.279, -0.203, 0.014), 0.019, 0.016),
                                         ((0.30, -0.155, 0.027), (0.308, -0.19, 0.013), 0.018, 0.015),
                                         ((0.322, -0.142, 0.025), (0.333, -0.172, 0.011), 0.016, 0.013))):
        b0 = nodo(f'dedo{i}b' + L, (b[0] * s, b[1], b[2]), rb); t0 = nodo(f'dedo{i}t' + L, (t[0] * s, t[1], t[2]), rt)
        cadena([ai if i < 2 else ae, b0, t0])
    # brazos larguísimos colgando hacia fuera (pose A cerrada, sin tocar la panza ni los muslos)
    tr = nodo('trapecio' + L, (0.22 * s, 0.08, 1.57), 0.12)
    ho = nodo('hombro' + L, (0.42 * s, 0.05, 1.42), 0.13)
    bi = nodo('biceps' + L, (0.50 * s, 0.07, 1.24), 0.10)
    co = nodo('codo' + L, (0.58 * s, 0.10, 1.04), 0.078)
    ab = nodo('antebrazo' + L, (0.62 * s, 0.06, 0.88), 0.088)
    mu_ = nodo('muneca' + L, (0.66 * s, 0.02, 0.70), 0.058)
    cadena([nu, tr, ho, bi, co, ab, mu_]); cadena([es, ho])
    # mano enorme: palma de metacarpos, dedos largos y huesudos algo cerrados, garras
    W = P['muneca' + L]; d = nrm((0.12 * s, -0.10, -1.0)); E = 1.25           # E: escala de la mano
    pv = np.array([-0.45 * s, 0.9, 0.0])                                 # la palma mira atrás: de frente se ve el dorso
    cv = nrm(pv - d * d.dot(pv))
    fw = nrm(np.cross(cv, d)); fw = -fw if fw[0] * s > 0 else fw          # el pulgar, hacia el cuerpo
    p0 = nodo('palma' + L, W + (d * 0.035 + fw * 0.012) * E, 0.03 * E); cadena([mu_, p0])
    p1 = nodo('palmaB' + L, W + (d * 0.04 - fw * 0.022) * E, 0.027 * E); cadena([mu_, p1]); cadena([p0, p1])
    for nombre, off, esc, r0, sp in (('Index', 0.036, 1.0, 0.019, 0.22), ('Middle', 0.012, 1.1, 0.0195, 0.07), ('Ring', -0.012, 1.0, 0.0185, -0.08), ('Pinky', -0.034, 0.82, 0.016, -0.24)):
        esc *= E * 0.88; r0 *= E * 1.18                               # dedos nudosos, no ganchos
        k = W + (d * (0.115 - (0.012 if nombre == 'Pinky' else 0)) + fw * off) * E
        q1 = k + nrm(d + cv * 0.25 + fw * sp) * 0.060 * esc            # dedos abiertos en abanico
        q2 = q1 + nrm(d + cv * 0.55 + fw * sp) * 0.045 * esc
        q3 = q2 + nrm(d + cv * 0.95 + fw * sp * 0.8) * 0.034 * esc
        ids = [nodo(nombre + '0' + L, k, r0), nodo(nombre + '1' + L, q1, r0 * 0.86), nodo(nombre + '2' + L, q2, r0 * 0.74), nodo(nombre + '3' + L, q3, r0 * 0.62)]
        cadena([p0 if off > 0 else p1] + ids); PUNTAS.append(q3)
        GARRAS.append((q3, nrm(d + cv * 0.5 + fw * sp * 0.6), 0.05 * esc, r0 * 0.56, cv * 0.6))
    t0 = W + (d * 0.03 + fw * 0.035 + cv * 0.012) * E
    t1 = t0 + nrm(fw * 0.6 + d * 0.7 + cv * 0.3) * 0.05 * E
    t2 = t1 + nrm(d * 0.8 + cv * 0.5 + fw * 0.2) * 0.04 * E
    t3 = t2 + nrm(d * 0.6 + cv * 0.8) * 0.03 * E
    ids = [nodo('Thumb0' + L, t0, 0.024 * E), nodo('Thumb1' + L, t1, 0.019 * E), nodo('Thumb2' + L, t2, 0.016 * E), nodo('Thumb3' + L, t3, 0.013 * E)]
    cadena([p0] + ids); PUNTAS.append(t3); GARRAS.append((t3, nrm(d * 0.5 + cv * 1.0), 0.03 * E, 0.0075 * E, cv))

# orejas grandes: elipsoides planos pegados al cráneo (se funden con él)
OREJAS = []
for s in (1, -1):
    c = np.array([HX + 0.10 * s, -0.21, 1.56])
    OREJAS.append((c, (0.013, 0.03, 0.044), (0, 0, math.radians(-28 * s))))

cuerpo = M.esqueleto('Necrofago_alta', N, CAD)
# formas grandes: panza que se ensancha hacia los lados y cuelga, pecho caído, joroba y trapecios
M.inflar(cuerpo, (0, -0.16, 0.95), 0.42, 0.045, eje=(0.8, 1.0, 1.1))
M.inflar(cuerpo, (0, -0.20, 0.78), 0.22, 0.03)
M.inflar(cuerpo, (0, 0.24, 1.48), 0.22, 0.025)

if ETAPA == 'bloque':
    orejas = [M.primitiva('uv_sphere', 'Oreja', tuple(c), escala=e, rot=r, radius=1, segments=16, ring_count=8) for c, e, r in OREJAS]
    alta = M.unir([cuerpo] + orejas, 'Necrofago_bloque')
    k = ALTO / M.coords(alta)[:, 2].max(); M.poner(alta, M.coords(alta) * k)
    print(f'escala {k:.3f}')
    M.comparar([alta], CONCEPTO, os.path.join(OUT, 'Necrofago_bloque.png'), m_px=ALTO / 961, frente=(423, 1001), lado=(1180, 0.02, 1003))
    sys.exit(0)

# ------------------------------------------------------------- pústulas donde las pinta el concepto
from mathutils import noise as mnoise
from mathutils.kdtree import KDTree
_bv = M.bvh(cuerpo)
def sobre(q, dirv, r, hundir=0.2):
    dirv = nrm(dirv); hit, nn, _, _ = _bv.ray_cast(Vector(np.asarray(q, float) + dirv * 1.2), Vector(-dirv))
    return np.array(hit) + np.array(nn) * r * hundir
F = (0, -1, 0)
PUS = [(sobre((x, 0, z), d, r), r) for x, z, d, r in (
    (-0.15, 1.24, F, 0.052), (-0.235, 0.98, (-0.45, -1, 0), 0.048), (0.205, 0.99, (0.3, -1, 0), 0.06),      # tres grandes
    (-0.10, 1.30, F, 0.018), (-0.195, 1.30, F, 0.014), (-0.135, 1.16, F, 0.012), (0.27, 1.06, (0.6, -1, 0), 0.017),
    (0.15, 0.92, F, 0.013), (-0.285, 1.06, (-0.7, -1, 0), 0.015), (0.27, 0.93, (0.6, -1, 0), 0.011))]
for q, d, r in (((-0.46, 0.0, 1.33), (-0.6, -0.8, 0.1), 0.024), ((-0.49, 0.03, 1.29), (-0.7, -0.7, 0.1), 0.012),   # hombros
                ((0.44, 0.05, 1.50), (0.35, -0.3, 0.9), 0.022), ((0.40, 0.05, 1.54), (0.3, -0.2, 0.9), 0.013),
                ((0.50, 0.08, 1.36), (1, 0.1, 0.2), 0.02), ((0.52, 0.12, 1.30), (1, 0.3, 0.1), 0.013),
                ((0.10, 0.25, 1.62), (0.2, 0.7, 0.7), 0.026), ((0.18, 0.2, 1.66), (0.3, 0.5, 0.8), 0.016),     # joroba
                ((-0.13, 0.22, 1.63), (-0.3, 0.6, 0.75), 0.02)):
    PUS.append((sobre(q, d, r), r))
for c, r in list(PUS):
    if r < 0.04: continue
    for a in (0.4, 2.5, 4.4):                                                 # racimo: burbujas sobre las grandes
        dd = nrm(c - np.array([0, -0.09, c[2]]) + np.array([math.cos(a), 0, math.sin(a)]) * 0.9)
        PUS.append((c + dd * r * 0.8, r * 0.32))
orejas = [M.primitiva('uv_sphere', 'Oreja', tuple(c), escala=e, rot=r, radius=1, segments=16, ring_count=8) for c, e, r in OREJAS]
bolas = [M.primitiva('uv_sphere', f'Pus{i}', tuple(c), radius=r, segments=20, ring_count=10) for i, (c, r) in enumerate(PUS)]
alta = M.unir([cuerpo] + orejas + bolas, 'Necrofago_alta')

# altura exacta y todos los puntos de referencia a la misma escala
k = ALTO / M.coords(alta)[:, 2].max()
M.poner(alta, M.coords(alta) * k)
P = {a: b * k for a, b in P.items()}; R = {a: b * k for a, b in R.items()}
N = [(x * k, y * k, z * k, r * k) for x, y, z, r in N]
PUS = [(c * k, r * k) for c, r in PUS]; PUNTAS = [p * k for p in PUNTAS]
GARRAS = [(b * k, dv, lg * k, r * k, cv) for b, dv, lg, r, cv in GARRAS]
OREJAS = [(c * k, e, r) for c, e, r in OREJAS]
def S(*p): return np.array(p, float) * k

def kd(puntos):
    t = KDTree(len(puntos))
    for i, q in enumerate(puntos): t.insert(Vector(q), i)
    t.balance(); return t
def dist_a(puntos, co):
    t = kd(puntos); return np.array([t.find(Vector(q))[2] for q in co])

M.fundir(alta, 0.006)
co = M.coords(alta)
DEDOS = ('palma', 'Index', 'Middle', 'Ring', 'Pinky', 'Thumb', 'dedo')
CARA = ('craneo', 'maxilar', 'menton', 'rama', 'angulo', 'mejilla', 'lengua', 'pomulo')
w = M.suave(0.03, 0.08, dist_a([b for a, b in P.items() if a.startswith(DEDOS)], co))
w = np.minimum(w, 0.25 + 0.75 * M.suave(0.06, 0.12, dist_a([b for a, b in P.items() if a.startswith(CARA)], co)))
for c, e, r in OREJAS: w = np.minimum(w, M.suave(0.05, 0.08, np.linalg.norm(co - c, axis=1)))
for p, r in PUS: w = np.minimum(w, M.suave(r * 1.3, r * 2.4, np.linalg.norm(co - p, axis=1)))
M.mezclar_uniones(alta, 14, 0.7, proteger=w)
for p, r in PUS:
    if r > 0.03: M.inflar(alta, p, r * 2.3, r * 0.22)                       # piel hinchada alrededor
M.facetar(alta, 2200, 0.8, proteger=w)                                       # planos marcados
co = M.coords(alta); co[:, 2] = np.maximum(co[:, 2], 0.0); M.poner(alta, co)  # planta plana sobre el suelo
print(f'fundido: {len(alta.data.vertices)} vértices, escala {k:.3f}, {time.time() - T0:.0f} s')

# ------------------------------------------------------------- rostro de calavera: ceño, cuencas, pómulos, boca abierta
M.inflar(alta, S(HX, -0.335, 1.607), 0.06 * k, 0.012 * k, eje=(0.75, 1, 1.9))
OJOS = [S(HX + 0.038 * sg, -0.325, 1.582) for sg in (1, -1)]
for o in OJOS: M.inflar(alta, o, 0.03 * k, -0.02 * k)
for sg in (1, -1):
    M.inflar(alta, S(HX + 0.062 * sg, -0.31, 1.552), 0.028 * k, 0.006 * k)       # pómulos
    M.inflar(alta, S(HX + 0.064 * sg, -0.285, 1.505), 0.03 * k, -0.01 * k)       # mejillas chupadas
    M.inflar(alta, S(HX + 0.092 * sg, -0.27, 1.60), 0.03 * k, -0.006 * k)        # sienes
NARIZ = S(HX, -0.34, 1.556)
M.inflar(alta, NARIZ + S(0, 0, 0.012), 0.02 * k, 0.006 * k)
for sg in (1, -1): M.inflar(alta, NARIZ + S(0.008 * sg, -0.004, -0.014), 0.011 * k, -0.007 * k)
BOCA = S(HX, -0.30, 1.452)
M.inflar(alta, BOCA, 0.045 * k, -0.022 * k, eje=(0.8, 1, 1.2))
# cuerpo: ombligo, tajo cosido, codos y gemelos
_ba = M.bvh(alta)
OMB = np.array(_ba.ray_cast(Vector(S(0.015, -1.5, 0.86)), Vector((0, 1, 0)))[0])
M.inflar(alta, OMB, 0.02 * k, -0.012 * k); M.inflar(alta, OMB + S(0, 0, 0.02), 0.022 * k, 0.004 * k)
for L in 'LR':
    M.inflar(alta, P['codo' + L] + S(0, 0.07, 0), 0.04 * k, 0.01 * k)
    M.inflar(alta, P['gemelo' + L] + S(0, 0.07, 0.02), 0.07 * k, 0.01 * k)
A2, B2 = np.array([0.19, 1.21]) * k, np.array([-0.24, 0.875]) * k
def tajo_d(c):
    p = c[:, [0, 2]]; ab = B2 - A2; t = np.clip((p - A2) @ ab / ab.dot(ab), 0, 1)
    return np.linalg.norm(p - (A2 + t[:, None] * ab), axis=1), t
co, n = M.coords(alta), M.normales(alta)
dt, _ = tajo_d(co); fr_ = (co[:, 1] < -0.15 * k) & (n[:, 1] < -0.3)
surco = fr_ * (-0.004 * M.suave(0.007 * k, 0.0, dt) + 0.0018 * M.suave(0.004 * k, 0.009 * k, dt) * M.suave(0.02 * k, 0.011 * k, dt)) * k
M.poner(alta, co + n * surco[:, None])
M.ruido(alta, 6.0, 0.0035 * k)                                               # bultos de carne

# ------------------------------------------------------------- zonas por hueso más cercano
CEN = np.array([q[:3] for q in N]); RAD = np.array([q[3] for q in N])
def etiquetas(c):
    lab = np.empty(len(c), np.int64)
    for i in range(0, len(c), 20000):
        lab[i:i + 20000] = (np.linalg.norm(c[i:i + 20000, None, :] - CEN[None], axis=2) - RAD[None]).argmin(1)
    return lab
def grupo(lab, *pref): return np.isin(lab, [i for i, a in enumerate(NOM) if a.startswith(pref)])

co, n = M.coords(alta), M.normales(alta); LAB = etiquetas(co)
x, y, z = co.T
pierna = grupo(LAB, 'cadera', 'muslo', 'rodilla', 'gemelo', 'tobillo', 'talon', 'planta', 'antepie', 'dedo')
rasg = M.ruido_np(co, 9.0, 1.7) * 0.035 + M.ruido_np(co, 23.0, 4.2) * 0.003
ARISTAS = M.vecinos(alta)
def limpia(m): return M.difundir(alta, m.astype(float), 8, ARISTAS) > 0.5
# pies vendados en espiral (cada vuelta pisa a la anterior); los dedos asoman
VENDA = pierna & (z < (0.245 + rasg * 0.4) * k) & ~grupo(LAB, 'dedo')
xs = np.where(x > 0, 0.25, -0.25) * k
fase_t = z / (0.028 * k) + np.arctan2(x - xs, y - 0.02 * k) / (2 * np.pi) * 0.6
fase_p = -y / (0.03 * k) + np.arctan2(x - xs, z - 0.05 * k) / (2 * np.pi) * 0.6
wp = M.suave(-0.03 * k, -0.08 * k, y)
FASE_V = (1 - wp) * fase_t + wp * fase_p + M.ruido_np(co, 5.0, 3.0) * 0.25
desp = VENDA * (0.005 * k + 0.0035 * k * np.sqrt(FASE_V % 1.0)) * (n[:, 2] > -0.6)
M.poner(alta, co + n * desp[:, None])
co, n = M.coords(alta), M.normales(alta)
x, y, z = co.T
cabeza = grupo(LAB, *CARA, 'boveda', 'cuello')
brazo = grupo(LAB, 'biceps', 'codo', 'antebrazo', 'muneca', *DEDOS[:-1])
hombro = grupo(LAB, 'hombro')
ath = np.abs(np.arctan2(x, -(y - 0.0)))                                        # 0 delante, pi detrás
th0 = np.interp(z / k, [0.7, 1.05, 1.3, 1.5, 1.75], [1.28, 1.15, 0.9, 0.62, 0.5]) + rasg * 3.0
hem_v = (0.76 - 0.06 * M.suave(1.5, 2.7, ath) + rasg * 1.3) * k                # cuelga por los lados de la panza
cerca_pus = np.zeros(len(co))
for p, r in PUS: cerca_pus = np.maximum(cerca_pus, M.suave(r * 1.8, r * 1.4, np.linalg.norm(co - p, axis=1)))
CHALECO = ~cabeza & ~brazo & ~pierna & (z > hem_v) & (ath > th0) & (~hombro | (np.abs(x) < (0.41 + rasg) * k))
CHALECO &= ~((M.ruido_np(co, 6.0, 13.0) > 0.55) & (ath < 1.9)) & (cerca_pus < 0.5)     # sin rotos en la capa que cae por detrás
LINO = ~cabeza & ~pierna & (z > hem_v - (0.06 + rasg * 0.5) * k) & (ath > th0 - 0.14)
LINO &= (~brazo | (grupo(LAB, 'biceps') & (z > (1.33 + rasg) * k))) & (~hombro | (np.abs(x) < (0.53 + rasg * 1.5) * k))
LINO &= ~((M.ruido_np(co, 7.5, 21.0) > 0.58) & (ath < 1.9)) & (cerca_pus < 0.5)
hem_s = (0.47 - 0.02 * np.sign(x) * -1 + rasg) * k
CORTO = grupo(LAB, 'pelvis', 'cadera', 'muslo', 'rodilla') & (z > hem_s) & (z < 0.90 * k)
CHALECO, LINO, CORTO = limpia(CHALECO), limpia(LINO), limpia(CORTO)

# ------------------------------------------------------------- tela de verdad: capas separadas de la piel
bv_c = M.bvh(alta)
def ruido1(c, esc, sem): return abs(mnoise.noise(Vector(np.asarray(c) * esc + sem)))
def jirones(c, eje, radio, ancho, base, amp, sem):
    """Largo del dobladillo en dientes de sierra (jirones de 'ancho' m) que varían por zonas."""
    th = math.atan2(c[0] - eje[0], c[1] - eje[1]); f = th * radio / ancho + mnoise.noise(Vector(np.asarray(c) * 6 + sem)) * 0.6
    tri = 1 - 2 * abs(f % 1.0 - 0.5)
    return (base + amp * tri * (0.5 + 0.8 * ruido1(c, 7, sem + 3))) * k
pant = M.capa(alta, CORTO, 0.008 * k, 'Pantalon', 1400)
def dir_pant(c):
    rad = np.array([c[0] - math.copysign(0.235 * k, c[0]), c[1], 0.0]); rad /= np.linalg.norm(rad) + 1e-9
    return nrm(rad * 0.6 + np.array([0, 0, -1.0]))
M.colgar(pant, lambda c: jirones(c, (math.copysign(0.235 * k, c[0]), 0.0), 0.15, 0.05, 0.015, 0.06, 1.0) if c[2] < 0.56 * k else 0.0, dir_pant)
M.separar(pant, [bv_c], 0.006 * k); B_PANT = M.bordes(pant); M.solidificar(pant, 0.004 * k); M.separar(pant, [bv_c], 0.003 * k, 1)
bv_p = M.bvh(pant)

# cuerda: rodea la cadera por encima del pantalón y por debajo de la panza
RC = 0.021 * k
zb = z[grupo(LAB, 'vientre_bajo', 'vientre') & (np.abs(x) < 0.12 * k) & (y < -0.15 * k)].min()
ZF, ZB = 0.56 * k, 0.84 * k                                   # delante pasa bajo la panza, por el pliegue
def impacto(o, d, arboles):
    best = None
    for t in arboles:
        h, nn, _, dd = t.ray_cast(Vector(o), Vector(d))
        if h is not None and (best is None or dd < best[2]): best = (np.array(h), np.array(nn), dd)
    return best
def apartar(pts, arboles, hueco):
    out = []
    for q in pts:
        v = Vector(q)
        for t in arboles:
            p_, nn, _, _ = t.find_nearest(v)
            s_ = (v - p_).dot(nn)
            if s_ < hueco: v = v + nn * (hueco - s_)
        out.append(np.array(v))
    return np.array(out)
def alisar(pts, it=3, cerrado=True):
    for _ in range(it):
        if cerrado: pts = (np.roll(pts, 1, 0) + pts * 2 + np.roll(pts, -1, 0)) / 4
        else: pts[1:-1] = (pts[:-2] + pts[1:-1] * 2 + pts[2:]) / 4
    return pts
cam = []
for ph in np.linspace(0, 2 * np.pi, 160, endpoint=False):
    h = np.array([math.sin(ph), -math.cos(ph), 0.0]); zz = ZF + (ZB - ZF) * (1 - math.cos(ph)) / 2
    hb, nb, _, _ = bv_c.ray_cast(Vector((0, 0.02 * k, zz)), Vector(h)); cam.append(np.array(hb) + np.array(nb) * (0.016 * k + RC))
cam = np.array(cam)
for _ in range(4): cam = apartar(alisar(cam), [bv_c, bv_p], RC + 0.006 * k)
ik = int(round((2 * np.pi - 1.25) / (2 * np.pi) * 160)) % 160               # nudo en la cadera derecha
for i in range(160):                                                         # el nudo abulta: la cuerda se separa ahí
    di = min(abs(i - ik), 160 - abs(i - ik)); cam[i] += nrm(np.array([cam[i][0], cam[i][1] - 0.02 * k, 0])) * RC * 1.25 * math.exp(-(di / 5.0) ** 2)
def liberar(pts, arboles, radio, it=25, cerrado=True):
    """El tubo entero, no solo su eje, queda fuera: si un punto del contorno del tubo cae dentro de otra pieza,
    el eje se aparta en sentido contrario (en un pliegue se sale de los dos lados a la vez)."""
    pts = pts.copy(); n = len(pts)
    def empujar():
        mov = False
        for i in range(n):
            a_, b_ = pts[(i + 1) % n if cerrado else min(i + 1, n - 1)], pts[i - 1 if cerrado else max(i - 1, 0)]
            t = nrm(a_ - b_); u = nrm(np.cross(t, [0, 0, 1.0]) if abs(t[2]) < 0.9 else np.cross(t, [1.0, 0, 0])); v = np.cross(t, u)
            emp = np.zeros(3)
            for ang in np.linspace(0, 2 * np.pi, 12, endpoint=False):
                dv = u * math.cos(ang) + v * math.sin(ang)
                if any(M.interior(tr, pts[i] + dv * radio) for tr in arboles): emp -= dv
            if emp.any(): pts[i] = pts[i] + nrm(emp) * 0.003 * k; mov = True
        return mov
    for _ in range(it):
        if not empujar(): break
        if cerrado: pts[:] = alisar(pts, 1)
    for _ in range(10):
        if not empujar(): break
    return pts
cam = liberar(cam, [bv_c, bv_p], RC * 1.04 + 0.003 * k)
def remuestrear(pts, paso, cerrado=True):
    q = np.vstack([pts, pts[:1]]) if cerrado else pts
    s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    t = np.arange(0, s_[-1] - (paso * 0.5 if cerrado else 0), paso)
    return np.stack([np.interp(t, s_, q[:, i]) for i in range(3)], 1), t
tg = nrm(cam[(ik + 1) % 160] - cam[ik - 1]); fuera = nrm(np.array([cam[ik][0], cam[ik][1], 0.0]))
def cuerda(alta_res):
    bm = bmesh.new()
    pts, s_ = remuestrear(cam, 0.006 * k if alta_res else 0.03 * k)
    trenza = (lambda i, a: 1 + 0.13 * math.cos(3 * (a - 2 * math.pi * s_[i] / (0.065 * k)))) if alta_res else None
    M.tubo(bm, pts, RC * (1.0 if alta_res else 1.04), 12 if alta_res else 8, cerrado=True, perfil=trenza)
    for sg in (-1, 1):                                                       # dos vueltas del nudo
        c0 = cam[ik] + tg * sg * 0.022 * k; u_ = fuera; v_ = np.cross(tg, u_)
        anillo = [c0 + (u_ * math.cos(a) + v_ * math.sin(a)) * RC * 1.25 for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)]
        M.tubo(bm, anillo, RC * 0.7, 8, cerrado=True)
    for sg, lg in ((-1, 0.15), (1, 0.12)):                                   # cabos que cuelgan, deshilachados
        p0 = cam[ik] + fuera * RC * 0.6 - np.array([0, 0, RC])
        cab = np.array([p0 + (fuera * 0.025 * t + tg * sg * 0.03 * t - np.array([0, 0, lg]) * t) * k for t in np.linspace(0, 1, 9)])
        cab = liberar(apartar(cab, [bv_c, bv_p], 0.027 * k), [bv_c, bv_p], 0.024 * k, cerrado=False)
        rr = [0.016 * k] * 8 + [0.021 * k]
        M.tubo(bm, cab, rr, 10 if alta_res else 7, perfil=(lambda i, a: 1 + 0.12 * math.cos(3 * a - i * 2.2)) if alta_res else None)
    return M.malla('Cuerda_alta' if alta_res else 'Cuerda', bm)
cuerda_alta, cuerda_baja = cuerda(True), cuerda(False)
bv_r = M.bvh(cuerda_baja)

# capa de lino (debajo) y chaleco de cuero (encima), con el dobladillo colgando en jirones
TABLA_R = None
def cortina(ob, extra, desde=1.7, todo=2.3):
    """Por detrás, la tela no se mete bajo la joroba: cae recta (y algo abierta) desde el punto más saliente
    de la espalda que tiene encima, como una cortina. Solo se aleja del cuerpo: no puede atravesarlo."""
    global TABLA_R
    if TABLA_R is None:
        tor = ~(cabeza | brazo | hombro | pierna)
        th_b = ((np.arctan2(x[tor], -y[tor]) + np.pi) / (2 * np.pi) * 72).astype(int) % 72
        zb_ = np.clip((z[tor] / (0.01 * k)).astype(int), 0, 199)
        T = np.zeros((72, 200)); np.maximum.at(T, (th_b, zb_), np.hypot(x[tor], y[tor]))
        for _ in range(3): T = np.maximum(T, (np.roll(T, 1, 0) + np.roll(T, -1, 0)) / 2)      # sin escalones entre sectores
        TABLA_R = np.maximum.accumulate(T[:, ::-1], axis=1)[:, ::-1]                       # máximo de lo que hay encima
        for _ in range(4): TABLA_R = (np.roll(TABLA_R, 1, 0) + TABLA_R * 2 + np.roll(TABLA_R, -1, 0)) / 4
    c_ = M.coords(ob); th = np.arctan2(c_[:, 0], -c_[:, 1]); r = np.hypot(c_[:, 0], c_[:, 1])
    ti = ((th + np.pi) / (2 * np.pi) * 72).astype(int) % 72; zi = np.clip((c_[:, 2] / (0.01 * k)).astype(int), 0, 199)
    zt = np.array([np.argmax(TABLA_R[t] == TABLA_R[t, 0]) for t in ti]) * 0.01 * k      # altura del punto más saliente
    objetivo = TABLA_R[ti, zi] + extra + np.clip(zt - c_[:, 2], 0, None) * 0.07
    w = M.suave(desde, todo, np.abs(th)) * M.suave(1.55 * k, 1.35 * k, c_[:, 2])
    f = 1 + w * (np.maximum(r, objetivo) / np.maximum(r, 1e-6) - 1)
    c_[:, 0] *= f; c_[:, 1] *= f; M.poner(ob, c_); M.suavizar(ob, 2, 0.4)

def dir_torso(c):
    rad = np.array([c[0], c[1] - 0.02 * k, 0.0]); rad /= np.linalg.norm(rad) + 1e-9
    return nrm(rad * 0.35 + np.array([0, 0, -1.0]))
lino = M.capa(alta, LINO, 0.014 * k, 'Lino', 1500)
M.colgar(lino, lambda c: jirones(c, (0.0, 0.02 * k), 0.35, 0.065, 0.015, 0.09, 3.1), dir_torso)
M.separar(lino, [bv_c, bv_p, bv_r], 0.005 * k); cortina(lino, 0.018 * k); B_LINO = M.bordes(lino); M.solidificar(lino, 0.004 * k); M.separar(lino, [bv_c, bv_p, bv_r], 0.003 * k, 1)
bv_l = M.bvh(lino)
chal = M.capa(alta, CHALECO, 0.024 * k, 'Chaleco', 1500)
M.colgar(chal, lambda c: jirones(c, (0.0, 0.02 * k), 0.35, 0.08, 0.01, 0.07, 7.7), dir_torso)
M.separar(chal, [bv_c, bv_p, bv_r, bv_l], 0.005 * k); cortina(chal, 0.03 * k); M.separar(chal, [bv_c, bv_p, bv_r, bv_l], 0.005 * k, 1); B_CHAL = M.bordes(chal); M.solidificar(chal, 0.005 * k); M.separar(chal, [bv_c, bv_p, bv_r, bv_l], 0.003 * k, 1)
print(f'tela y cuerda: {time.time() - T0:.0f} s')

# ------------------------------------------------------------- piezas duras: dientes, garras, grillete y cadena
_ba = M.bvh(alta)
dur = bmesh.new()
def diente(phi, rho, yc, largo, r, arriba):
    ph = math.radians(phi); d = np.array([0, 0, 1.0 if arriba else -1.0])
    q = S(HX + rho * math.sin(ph), yc - rho * math.cos(ph), 1.45)
    hit = _ba.ray_cast(Vector(q), Vector(d))[0]
    if hit is None: return
    M.cono_curvo(dur, np.array(hit) + d * 0.004 * k, nrm(-d + np.array([0, 0.18, 0])), (0, 0.1, 0), largo * k, r * k, 6, 3)
for phi, lg in ((-60, 0.014), (-40, 0.03), (-22, 0.016), (-8, 0.014), (8, 0.013), (40, 0.03), (60, 0.013)):   # falta uno
    diente(phi, 0.038, -0.29, lg, 0.0075 if lg > 0.02 else 0.0062, True)
for phi, lg in ((-50, 0.012), (-30, 0.024), (-12, 0.012), (12, 0.011), (30, 0.024), (50, 0.012)):   # sobre el mentón, dentro de la boca
    diente(phi, 0.026, -0.27, lg, 0.007 if lg > 0.02 else 0.0058, False)
for b, dv, lg, r, cv in GARRAS:
    M.cono_curvo(dur, b + dv * r * 0.3, dv, cv, lg, r * 1.05, 6, 4)
# grillete en el tobillo izquierdo, por encima de las vendas
zg = 0.288 * k
sl = (np.abs(z - zg) < 0.03 * k) & (x > 0.1 * k) & pierna
cg = co[sl][:, :2].mean(0); Ri = np.linalg.norm(co[sl][:, :2] - cg, axis=1).max() + 0.005 * k
tg_, hg, bg = 0.02 * k, 0.046 * k, 0.004 * k
prof = [(-tg_ / 2, -hg / 2 + bg), (-tg_ / 2 + bg, -hg / 2), (tg_ / 2 - bg, -hg / 2), (tg_ / 2, -hg / 2 + bg),
        (tg_ / 2, hg / 2 - bg), (tg_ / 2 - bg, hg / 2), (-tg_ / 2 + bg, hg / 2), (-tg_ / 2, hg / 2 - bg)]
an_ = []
for i in range(32):
    a = 2 * math.pi * i / 32; rd = Vector((math.cos(a), math.sin(a), 0)); Rm = Ri + tg_ / 2 + 0.0015 * k * math.sin(a * 5 + 1)
    an_.append([dur.verts.new(Vector((cg[0], cg[1], zg)) + rd * (Rm + pr) + Vector((0, 0, pz))) for pr, pz in prof])
fg = []
for i in range(32):
    a_, b_ = an_[i], an_[(i + 1) % 32]
    for j in range(8): fg.append(dur.faces.new((a_[j], a_[(j + 1) % 8], b_[(j + 1) % 8], b_[j])))
bmesh.ops.recalc_face_normals(dur, faces=fg)
# argolla soldada detrás y por fuera; de ella cuelga la cadena hasta el suelo
dg = nrm(np.array([0.6, 0.8, 0.0])); ne = nrm(np.cross([0, 0, 1.0], dg)); bE = 0.02 * k
E = np.array([cg[0], cg[1], zg - 0.005 * k]) + dg * (Ri + tg_ + bE - 0.004 * k)
M.tubo(dur, [E + (dg * math.cos(a) + np.array([0, 0, 1.0]) * math.sin(a)) * bE for a in np.linspace(0, 2 * np.pi, 14, endpoint=False)], 0.007 * k, 6, cerrado=True)
a_l, b_l, r_l = 0.018 * k, bE, 0.008 * k
def eslabon(Sn, t, q):
    Sf = Sn + t * 2 * a_l; pts = []
    for ang in np.radians(np.linspace(-90, 90, 7)): pts.append(Sf + t * b_l * math.cos(ang) + q * b_l * math.sin(ang))
    for ang in np.radians(np.linspace(90, 270, 7)): pts.append(Sn + t * b_l * math.cos(ang) + q * b_l * math.sin(ang))
    M.tubo(dur, pts, r_l, 6, cerrado=True); return Sf
Sf, q, en_suelo = E, ne, 0
t = nrm(dg * 0.35 - np.array([0, 0, 1.0]))
dsuelo = nrm(np.array([0.3, 1.0, 0.0])); zc = b_l + r_l + 0.012 * k
while en_suelo < 3:
    if Sf[2] < 0.12 * k:
        en_suelo += 1; t = nrm(dsuelo * (2 * a_l + b_l) + np.array([0, 0, zc - Sf[2]]))
    Sn = Sf + t * b_l; Sf_n = eslabon(Sn, t, q)
    q = nrm(np.cross(t, q)); Sf = Sf_n
duro = M.malla('Duro', dur)
print(f'piezas duras: {time.time() - T0:.0f} s')

# comprobación: nada atraviesa la piel (las raíces de dientes y garras van metidas a propósito)
def dentro(ob, arboles, umbral=None):
    c_ = M.coords(ob)
    return sum(any(M.interior(t_, q_) for t_ in arboles) for q_ in c_), len(c_)
for nom, ob, arb in (('pantalón', pant, [bv_c]), ('lino', lino, [bv_c, bv_p, bv_r]), ('chaleco', chal, [bv_c, bv_p, bv_r, bv_l]), ('cuerda', cuerda_baja, [bv_c, bv_p])):
    print('dentro de otra pieza:', nom, *dentro(ob, arb))
_cad = M.copia(duro, 'tmp'); _c = M.coords(_cad); _sel = (_c[:, 2] < 0.4 * k) & (np.array([kd(PUNTAS).find(Vector(q_))[2] for q_ in _c]) > 0.09 * k)
print('cadena/grillete: z mín %.4f, vértices dentro de la piel %d' % (_c[_sel, 2].min(), sum(M.interior(_ba, q_) for q_ in _c[_sel])))
bpy.data.objects.remove(_cad, do_unlink=True)

if ETAPA == 'malla':
    M.comparar([alta, pant, lino, chal, cuerda_baja, duro], CONCEPTO, os.path.join(OUT, 'Necrofago_malla.png'), m_px=ALTO / 961, frente=(423, 1001), lado=(1180, 0.02, 1003))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'Necrofago_malla.blend'))
    M.revisar([alta, pant, lino, chal, cuerda_baja, duro], os.path.join(OUT, 'Necrofago_malla_rev.png'), vistas=('3q', 'back', 'cara'), alto=ALTO, color='SINGLE')
    sys.exit(0)

# ------------------------------------------------------------- pintura (paleta del concepto)
C = {a: M.hex2lin(b) for a, b in dict(
    piel='#8F8763', piel_clara='#ADA27E', piel_osc='#645D45', verdoso='#7B7957', moraton='#6E5848',
    vena='#5E2F37', tajo='#7A3B34', costura='#2A1C16', pus='#C9DA4A', pus_luz='#F4F7A6', pus_borde='#C98A3A',
    boca='#1C0D0B', labio='#5A3F33', cuenca='#3A3224', ojo='#D8CC6A', una='#7A6A42',
    venda='#A8956E', venda_osc='#6F5E45', barro='#4B3E2D',
    chaleco='#5E4636', chaleco_osc='#3B2C22', chaleco_claro='#82664C',
    lino='#B6A17A', lino_osc='#86724F', lino_claro='#CDBB93',
    pantalon='#4F3B2B', pantalon_osc='#33261C', pantalon_claro='#6B5440',
    cuerda='#9E8659', cuerda_osc='#5F4D33', hueso='#CDBE8E', raiz='#6E5536', garra='#9C8754', garra_osc='#2E241A',
    hierro='#3B3734', oxido='#7C4524', oxido_claro='#A0602F').items()}
def mezcla(col, color, f):
    f = np.clip(f, 0, 1)[:, None]; return col * (1 - f) + color * f
PANZA = grupo(LAB, 'vientre', 'vientre_bajo', 'pecho')

def pintura_cuerpo(c, nn):
    global VENA
    x, y, z = c.T
    g = M.ruido_np(c, 3.0, 0.5)
    col = np.tile(C['piel'], (len(c), 1)) * (1 + 0.07 * g[:, None])
    col = mezcla(col, C['piel_clara'], PANZA * M.suave(-0.1 * k, -0.35 * k, y) * 0.55)
    col = mezcla(col, C['verdoso'], M.suave(0.1, 0.5, M.ruido_np(c, 2.5, 7.0)) * 0.25)
    col = mezcla(col, C['moraton'], M.suave(0.3, 0.6, M.ruido_np(c, 4.5, 3.0)) * 0.4)
    col = mezcla(col, C['piel_osc'], M.suave(0.3, 0.6, M.ruido_np(c, 16.0, 5.0)) * 0.3)              # piel moteada
    ext = M.difundir(alta, grupo(LAB, *DEDOS[:-1], 'muneca', 'dedo', 'tobillo', 'talon', 'planta', 'antepie').astype(float), 10, ARISTAS)
    col = mezcla(col, C['piel_osc'], ext * 0.7)
    cerca = np.zeros(len(c)); pus = np.zeros(len(c)); borde = np.zeros(len(c)); brillo = np.zeros(len(c))
    for p, r in PUS:
        d = np.linalg.norm(c - p, axis=1)
        de = np.einsum('ij,ij->i', nn, (c - p) / np.maximum(d, 1e-9)[:, None])           # cara de la bola, no la piel de la base
        cerca = np.maximum(cerca, M.suave(r * 4.5, r * 1.2, d)); pus = np.maximum(pus, M.suave(r * 1.4, r * 1.18, d) * M.suave(0.5, 0.8, de))
        borde = np.maximum(borde, M.suave(r * 1.9, r * 1.05, d))
        brillo = np.maximum(brillo, M.suave(r * 0.6, r * 0.12, np.linalg.norm(c - (p + np.array([0.3 * r, -0.4 * r, 0.6 * r])), axis=1)))
    red_v = (np.abs(M.ruido_np(c, 11.0, 6.6)) < 0.017) | (np.abs(M.ruido_np(c, 23.0, 1.3)) < 0.011)
    VENA = red_v * np.clip(PANZA * M.suave(-0.05 * k, -0.25 * k, y) * 0.6 + grupo(LAB, 'biceps', 'codo', 'antebrazo') * 0.35 + cerca, 0, 1)
    col = mezcla(col, C['vena'], VENA * 0.6)
    dt, ut = tajo_d(c); fr = (y < -0.15 * k) & (nn[:, 1] < -0.3)                                  # tajo cosido
    col = mezcla(col, C['tajo'], fr * M.suave(0.016 * k, 0.006 * k, dt) * 0.45)
    col = mezcla(col, C['tajo'] * 0.6, fr * (dt < 0.004 * k))
    s_ = ut * np.linalg.norm(B2 - A2)
    puntada = fr * (np.abs((s_ % (0.03 * k)) - 0.015 * k) < 0.0024 * k) * (dt < 0.019 * k) * (ut > 0.01) * (ut < 0.99)
    col = mezcla(col, C['costura'], puntada * 0.95)
    col = mezcla(col, C['pus_borde'], borde * 0.75); col = mezcla(col, C['pus'], pus); col = mezcla(col, C['pus_luz'], brillo * pus)
    col = mezcla(col, C['boca'], M.suave(0.014 * k, 0.006 * k, np.linalg.norm(c - OMB, axis=1)) * 0.8)
    for o in OJOS:
        d = np.linalg.norm(c - o, axis=1)
        col = mezcla(col, C['cuenca'], M.suave(0.034 * k, 0.016 * k, d) * 0.8)
        col = mezcla(col, C['ojo'], M.suave(0.0085 * k, 0.005 * k, np.linalg.norm(c - (o + S(0, -0.006, 0)), axis=1)))
    bo = np.linalg.norm((c - S(HX, -0.275, 1.45)) / (np.array([0.058, 0.07, 0.048]) * k), axis=1)
    interior = M.suave(1.1, 0.85, bo) * (y > -0.318 * k)
    col = mezcla(col, C['boca'], interior * 0.95)
    col = mezcla(col, C['labio'], M.suave(1.25, 1.0, bo) * (1 - interior) * 0.6)
    for sg in (1, -1): col = mezcla(col, C['boca'], M.suave(0.011 * k, 0.005 * k, np.linalg.norm(c - (NARIZ + S(0.008 * sg, -0.004, -0.014)), axis=1)))
    frente = (z > 1.615 * k) & (z < 1.70 * k) & (y < -0.27 * k) & (np.abs(x - HX * k) < 0.075 * k)
    col = mezcla(col, C['piel_osc'], frente * (np.abs(np.sin(z / (0.0085 * k) + np.sin(x * 40) * 0.6)) < 0.18) * 0.5)
    fv = FASE_V % 1.0                                                                             # vendas
    tv = mezcla(np.tile(C['venda'], (len(c), 1)) * (1 + 0.06 * g[:, None]), C['venda_osc'], M.suave(0.2, 0.0, fv) * 0.9 + M.suave(0.14 * k, 0.0, z) * 0.6)
    tv = mezcla(tv, C['barro'], M.suave(0.2, 0.6, M.ruido_np(c, 6.0, 9.0)) * 0.5)
    col = np.where(VENDA[:, None], tv, col)
    for L in 'LR':
        for i in range(5):
            tp, rr = P[f'dedo{i}t{L}'], R[f'dedo{i}t{L}']
            col = mezcla(col, C['una'], M.suave(rr * 0.75, rr * 0.45, np.linalg.norm(c - (tp + np.array([0, -rr * 0.3, rr * 0.75])), axis=1)))
    col = mezcla(col, C['barro'], M.suave(0.06 * k, 0.0, z) * 0.6)
    return col

def emision_cuerpo(c, nn):
    e = np.zeros((len(c), 4)); e[:, 3] = 1
    for p, r in PUS:
        f = M.suave(r * 1.1, r * 0.7, np.linalg.norm(c - p, axis=1)); e[:, :3] = np.maximum(e[:, :3], f[:, None] * C['pus'][:3])
    e[:, :3] = np.maximum(e[:, :3], (VENA * PANZA * M.suave(-0.1 * k, -0.25 * k, c[:, 1]) * 0.12)[:, None] * C['pus'][:3])   # tenues en reposo; el juego las sube con la mecha
    for o in OJOS:
        f = M.suave(0.009 * k, 0.005 * k, np.linalg.norm(c - (o + S(0, -0.006, 0)), axis=1)) * 0.6
        e[:, :3] = np.maximum(e[:, :3], f[:, None] * C['ojo'][:3])
    return e

def tela(base, osc, claro, borde_pts, sem, flecos=False):
    tb = kd(borde_pts)
    def fn(c, nn):
        z = c[:, 2]; db = np.array([tb.find(Vector(q))[2] for q in c])
        g = M.ruido_np(c, 3.5, sem)
        col = np.tile(C[base], (len(c), 1)) * (1 + 0.08 * g[:, None])
        col = mezcla(col, C[osc], M.suave(0.1, 0.5, M.ruido_np(c, 5.0, sem + 4)) * 0.45)
        col = mezcla(col, C[osc], M.suave(0.2, 0.6, M.ruido_np(c * np.array([1, 1, 0.25]), 16, sem + 2)) * 0.35)   # pliegues
        col = mezcla(col, C[claro], M.suave(0.3, 0.6, M.ruido_np(c, 8.0, sem + 7)) * 0.35)                          # desgaste
        col = mezcla(col, C['barro'], M.suave(1.0 * k, 0.55 * k, z) * 0.3)
        if flecos:                                                   # jirones de lino bajo el dobladillo del pantalón
            col = mezcla(col, C['lino_osc'], (z < 0.5 * k) * (M.ruido_np(c * np.array([1, 1, 0.15]), 22, sem) > 0.05) * 0.85)
        col = mezcla(col, C[osc] * 0.7, M.suave(0.014 * k, 0.0, db) * 0.7)                                          # borde roto
        col = mezcla(col, C[claro], M.suave(0.004 * k, 0.0, db) * (M.ruido_np(c, 60, sem) > 0) * 0.6)                # hilos sueltos
        return col
    return fn

TC = kd(remuestrear(cam, 0.004 * k)[0])
def pintura_cuerda(c, nn):
    g = M.ruido_np(c, 4.0, 1.0)
    col = np.tile(C['cuerda'], (len(c), 1)) * (1 + 0.1 * g[:, None])
    f = np.array([TC.find(Vector(q))[2] for q in c]) / RC
    col = mezcla(col, C['cuerda_osc'] * 0.7, M.suave(0.99, 0.9, f) * (f > 0.8) * 0.75)
    col = mezcla(col, C['cuerda_osc'], M.suave(0.15, 0.55, M.ruido_np(c, 9.0, 3.0)) * 0.5)
    return mezcla(col, C['barro'], M.suave(0.2, 0.6, M.ruido_np(c, 3.0, 8.0)) * 0.3)

TP = kd(PUNTAS)
def pintura_duro(c, nn):
    ds = np.array([(Vector(q) - _ba.find_nearest(Vector(q))[0]).length for q in c])
    garra = np.array([TP.find(Vector(q))[2] for q in c]) < 0.08 * k
    diente = c[:, 2] > 1.2 * k
    col = np.tile(C['hierro'], (len(c), 1)) * (1 + 0.1 * M.ruido_np(c, 20, 2.0)[:, None])
    col = mezcla(col, C['oxido'], M.suave(-0.15, 0.35, M.ruido_np(c, 25.0, 1.1)))
    col = mezcla(col, C['oxido_claro'], (M.ruido_np(c, 70.0, 4.0) > 0.35) * 0.6)
    tg_c = mezcla(np.tile(C['garra'], (len(c), 1)), C['garra_osc'], M.suave(0.016 * k, 0.003 * k, ds))
    tg_c = mezcla(tg_c, C['garra_osc'], (np.abs(M.ruido_np(c * np.array([3, 3, 3]), 40, 5.0)) < 0.05) * 0.5)          # vetas
    td = mezcla(np.tile(C['hueso'], (len(c), 1)), C['raiz'], M.suave(0.009 * k, 0.002 * k, ds))
    col = np.where(garra[:, None], tg_c, col); col = np.where(diente[:, None], td, col)
    return col

pant_a, lino_a, chal_a = M.copia(pant, 'Pantalon_alta', 2), M.copia(lino, 'Lino_alta', 2), M.copia(chal, 'Chaleco_alta', 2)
duro_a = M.copia(duro, 'Duro_alta', 1)
M.pintar(alta, pintura_cuerpo); M.pintar(alta, emision_cuerpo, 'Emision')
M.pintar(pant_a, tela('pantalon', 'pantalon_osc', 'pantalon_claro', B_PANT, 1.0, flecos=True))
M.pintar(lino_a, tela('lino', 'lino_osc', 'lino_claro', B_LINO, 2.0))
M.pintar(chal_a, tela('chaleco', 'chaleco_osc', 'chaleco_claro', B_CHAL, 3.0))
M.pintar(cuerda_alta, pintura_cuerda); M.pintar(duro_a, pintura_duro)
print(f'pintado: {time.time() - T0:.0f} s')

# ------------------------------------------------------------- malla de juego: una sola malla, cada pieza horneada desde su fuente
baja = M.copia(alta, 'Necrofago')
for a in list(baja.data.color_attributes): baja.data.color_attributes.remove(a)
M.reducir(baja, 23000)
piezas = [baja, pant, lino, chal, cuerda_baja, duro]
print('triángulos por pieza:', [(o.name, sum(len(p.vertices) - 2 for p in o.data.polygons)) for o in piezas])
for i, o in enumerate(piezas):
    at = o.data.attributes.new('parte', 'INT', 'FACE'); at.data.foreach_set('value', np.full(len(o.data.polygons), i, np.int32))
baja = M.unir(piezas, 'Necrofago')
M.hornear_partes(baja, [(alta, 0.012 * k, 0.03 * k), (pant_a, 0.003, 0.008), (lino_a, 0.003, 0.008), (chal_a, 0.003, 0.008),
                        (cuerda_alta, 0.006, 0.014), (duro_a, 0.002, 0.006)],
                 os.path.join(OUT, 'Necrofago_Color.png'), os.path.join(OUT, 'Necrofago_Emision.png'), peso_uv=[1.0, 0.75, 0.75, 0.75, 0.5, 0.7])
baja.data.attributes.remove(baja.data.attributes['parte'])
M.normales_ponderadas(baja)
for o in (alta, pant_a, lino_a, chal_a, cuerda_alta, duro_a): bpy.data.objects.remove(o, do_unlink=True)
tri = sum(len(p.vertices) - 2 for p in baja.data.polygons); dims = baja.dimensions
print(f'malla de juego: {tri} triángulos, {dims.x:.2f} × {dims.y:.2f} × {dims.z:.2f} m, {time.time() - T0:.0f} s')
baja['referencias'] = {a: list(map(float, b)) for a, b in P.items()}
baja['pustulas'] = [list(map(float, list(c) + [r])) for c, r in PUS]
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'Necrofago_modelo.blend'))
M.revisar([baja], os.path.join(OUT, 'Necrofago_revision.png'), vistas=('front', '3q', 'side', 'back', 'cara'), alto=ALTO)
M.comparar([baja], CONCEPTO, os.path.join(OUT, 'Necrofago_concepto_vs.png'), m_px=ALTO / 961, frente=(423, 1001), lado=(1180, 0.02, 1003), textura=True)
print(f'listo en {time.time() - T0:.0f} s')
