# Mejora del rig de Midnight Ash (Fase 4).
# Uso: blender -b Personajes/<P>/<P>.blend --python mejorar_rig.py -- <Elfo|Lobo> <salida.blend>
# Añade dedos con pesos, faldones, pies IK con controles, rolls coherentes y limita a 4 influencias.
import bpy, sys, math
import numpy as np
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
TAG, OUT = argv[0], argv[1]
sc = bpy.context.scene
rig = next(o for o in sc.objects if o.type == 'ARMATURE')
mo = next(o for o in sc.objects if o.type == 'MESH' and o.parent == rig)
assert rig.matrix_world == Matrix.Identity(4) and mo.matrix_world == Matrix.Identity(4)
arm = rig.data
rig.animation_data.action = None
for pb in rig.pose.bones: pb.matrix_basis.identity()

CFG = {
    'Elfo': dict(dedos=['Index', 'Middle', 'Ring', 'Little'], thr=0.10, thr_pulgar=0.06,
                 faldon=dict(angulos={'F.L': 16, 'D.L': 60, 'L.L': 105, 'B.L': 140, 'B.C': 180, 'B.R': -140, 'L.R': -105, 'D.R': -60, 'F.R': -16},
                             z_top=0.80, z_hem=0.32, r_in=0.085, r_out=0.115, costura=0),
                 pelo=dict(z_top=1.72, z_bajo=1.58, y_cara=-0.035, x_oreja=0.125)),
    'Lobo': dict(dedos=['Index', 'Middle', 'Ring'], thr=0.10, thr_pulgar=0.06,
                 faldon=dict(angulos={'F.L': 18, 'F.R': -18}, z_top=0.97, z_hem=0.52, r_in=0.13, r_out=0.17, costura=None),
                 orejas=dict(z_min=1.99, x_min=0.04)),
}[TAG]

# ---------------------------------------------------------------- datos de malla
me = mo.data; N = len(me.vertices)
co = np.empty(N * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2)
W = {g.name: np.zeros(N) for g in mo.vertex_groups}
gname = {g.index: g.name for g in mo.vertex_groups}
for v in me.vertices:
    for g in v.groups: W[gname[g.group]][v.index] = g.weight

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def components(mask):
    idx = np.nonzero(mask)[0]; remap = -np.ones(N, int); remap[idx] = np.arange(len(idx))
    ee = remap[E[mask[E[:, 0]] & mask[E[:, 1]]]]
    par = np.arange(len(idx))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for a, b in ee:
        ra, rb = find(a), find(b)
        if ra != rb: par[ra] = rb
    lab = np.array([find(i) for i in range(len(idx))])
    out = -np.ones(N, int); out[idx] = np.unique(lab, return_inverse=True)[1]
    return out

def seg_dist(p, a, b):
    ab = b - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)

H = lambda n: np.array(arm.bones[n].head_local)
T = lambda n: np.array(arm.bones[n].tail_local)

# ---------------------------------------------------------------- dedos
def detectar_dedos(side):
    hn = 'Hand' + side
    wh = W[hn]; h, t = H(hn), T(hn); ax = (t - h) / np.linalg.norm(t - h)
    proj = (co - h) @ ax
    region = wh > 0.05
    lab = components(region & (proj > CFG['thr']))
    sizes = np.bincount(lab[lab >= 0])
    nd = len(CFG['dedos'])
    seeds = [np.nonzero(lab == k)[0] for k in np.argsort(-sizes)[:nd]]
    lab_t = components(region & (proj > CFG['thr_pulgar']))
    seed_all = np.concatenate(seeds)
    cand = [k for k in np.unique(lab_t[lab_t >= 0]) if not np.isin(np.nonzero(lab_t == k)[0], seed_all).any()]
    k_t = max(cand, key=lambda k: (lab_t == k).sum())
    seeds.append(np.nonzero(lab_t == k_t)[0])
    # ordenar dedos de índice a meñique: el índice es el más cercano al pulgar
    tc = co[seeds[-1]].mean(0)
    fingers = sorted(seeds[:-1], key=lambda s: np.linalg.norm(co[s].mean(0) - tc)) + [seeds[-1]]
    names = CFG['dedos'] + ['Thumb']
    res = {}
    for i, (name, seed) in enumerate(zip(names, fingers)):
        others = np.concatenate([s for j, s in enumerate(fingers) if j != i])
        start = CFG['thr_pulgar'] if name == 'Thumb' else CFG['thr']
        level, members = start, seed
        for lv in np.arange(start, -0.03, -0.003):
            l2 = components(region & (proj > lv))
            ks = np.unique(l2[seed]); ks = ks[ks >= 0]
            comp = np.nonzero(np.isin(l2, ks))[0]
            if np.isin(comp, others).any() or len(comp) > 6 * len(seed) + 400: break
            level, members = lv, comp
        P = co[members]
        c = P.mean(0)
        u, s_, vt = np.linalg.svd(P - c, full_matrices=False); a = vt[0]
        ref = ax if name != 'Thumb' else (c - co[region].mean(0))
        if a @ ref < 0: a = -a
        s = (P - c) @ a
        tip = c + a * s.max()
        base_pts = P[s < s.min() + 0.2 * (s.max() - s.min())]
        base = base_pts.mean(0)
        a = (tip - base) / np.linalg.norm(tip - base)
        vis = np.linalg.norm(tip - base)
        k_back = (0.75 if name == 'Thumb' else 0.22) * vis
        knuckle = base - a * k_back
        res[name] = dict(members=members, base=base, tip=tip, knuckle=knuckle, axis=a, level=level, web=k_back)
        print(f'DEDO {side} {name}: verts={len(members)} nivel={level:.3f} largo={np.linalg.norm(tip-knuckle):.3f}')
    # dorso de la mano
    spread = res[CFG['dedos'][-1]]['base'] - res[CFG['dedos'][0]]['base']
    dorsal = np.cross(ax, spread) if side == '.L' else np.cross(spread, ax)
    dorsal /= np.linalg.norm(dorsal)
    return res, dorsal

RATIOS = {'Thumb': (0.40, 0.33, 0.27)}
dedos = {}
for side in ('.L', '.R'):
    dedos[side] = detectar_dedos(side)

# ---------------------------------------------------------------- edición del esqueleto
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.edit_bones
front = Vector((0, -1, 0))

def ortho_roll(b, z_hint):
    y = b.vector.normalized(); z = Vector(z_hint) - y * y.dot(Vector(z_hint))
    b.align_roll(z.normalized())

# rolls coherentes: X = bisagra; +X = flexión hacia delante (tronco, brazos) o hacia atrás (piernas)
for b in eb:
    n = b.name
    if n.startswith(('UpperArm', 'Forearm', 'Hand', 'GiroBrazo', 'GiroAntebrazo', 'Shoulder')):
        ortho_roll(b, front)
    elif n in ('Hips', 'Spine', 'Chest', 'Neck', 'Head') or n.startswith(('Thigh', 'Shin', 'Foot', 'Toe', 'Tail')):
        y = b.vector.normalized(); x = Vector((1, 0, 0)); x = (x - y * y.dot(x)).normalized()
        b.align_roll(x.cross(y))  # Z = X × Y con X = +X mundial

def nb(name, head, tail, parent, deform, connect=False, z_hint=None):
    b = eb.new(name); b.head = Vector(head); b.tail = Vector(tail)
    b.parent = eb[parent] if parent else None; b.use_connect = connect; b.use_deform = deform
    if z_hint is not None: ortho_roll(b, z_hint)
    return b

finger_bones = {}
for side, (res, dorsal) in dedos.items():
    for name, d in res.items():
        r = RATIOS.get(name, (0.42, 0.31, 0.27))
        L = np.linalg.norm(d['tip'] - d['knuckle']); a = d['axis']
        pts = [d['knuckle']]
        for k in r: pts.append(pts[-1] + a * L * k)
        parent = 'Hand' + side
        for i in range(3):
            bn = f'{name}{i+1}{side}'
            nb(bn, pts[i], pts[i + 1], parent, True, connect=i > 0, z_hint=dorsal)
            parent = bn
        finger_bones[(side, name)] = (pts, a)

# faldones: cadenas de 2 segmentos repartidas por ángulo
F = CFG['faldon']
hip_c = np.array([0.0, H('Hips')[1]])
legd = np.minimum.reduce([np.minimum(seg_dist(co, H('Thigh' + s), T('Thigh' + s)), seg_dist(co, H('Shin' + s), T('Shin' + s))) for s in ('.L', '.R')])
excl = sum(W.get(n, 0) for n in W if n.startswith(('Hand', 'Forearm', 'GiroAnte', 'Tail'))) > 0.01
ang_v = np.degrees(np.arctan2(co[:, 0] - hip_c[0], -(co[:, 1] - hip_c[1])))  # 0 = frente, + = izquierda
rad_v = np.hypot(co[:, 0] - hip_c[0], co[:, 1] - hip_c[1])
zr = (co[:, 2] > F['z_hem'] - 0.03) & (co[:, 2] < F['z_top'] + 0.02)
skirt_s = smooth(F['r_in'], F['r_out'], legd) * zr * (~excl)
if TAG == 'Lobo':  # el taparrabos cuelga delante entre los muslos
    skirt_s *= smooth(0.0, 0.04, -(co[:, 1] - hip_c[1]) - 0.06) * (1 - smooth(0.15, 0.2, np.abs(co[:, 0])))
r_leg = float(np.percentile(legd[((W['Thigh.L'] > 0.6) | (W['Shin.L'] > 0.6)) & (skirt_s < 0.05)], 85))  # sin la tela
print('RADIO_PIERNA', round(r_leg, 3))
FRAC = (0.0, 0.36, 0.68, 1.0)  # tres segmentos: pliega como tela
def hem_at(ang):
    m = (np.abs(((ang_v - ang + 180) % 360) - 180) < 12) & (skirt_s > 0.3)
    return float(co[m, 2].min()) if m.sum() > 3 else F['z_hem']
chains = {}
for key, ang in F['angulos'].items():
    th = math.radians(ang); d2 = np.array([math.sin(th), -math.cos(th)])
    zh = hem_at(ang) + 0.03
    pts = []
    for fr in FRAC:
        z = F['z_top'] + (zh - F['z_top']) * fr
        aw = np.abs(((ang_v - ang + 180) % 360) - 180) < 15
        r = 0.12
        for thr_s, zw in ((0.5, 0.04), (0.15, 0.08), (0.0, 0.10)):
            m = aw & (np.abs(co[:, 2] - z) < zw) & (skirt_s > thr_s)
            if m.sum() > 5: r = np.percentile(rad_v[m], 80) * 0.82; break
        while True:  # el hueso del faldón debe quedar fuera de las piernas
            pnt = np.array([hip_c[0] + d2[0] * r, hip_c[1] + d2[1] * r, z])
            dleg = min(float(seg_dist(pnt[None], H(n), T(n))[0]) for s_ in ('.L', '.R') for n in ('Thigh' + s_, 'Shin' + s_))
            if dleg > r_leg + 0.02 or r > 0.4: break
            r += 0.005
        pts.append(Vector((pnt[0], pnt[1], z)))
    out = Vector((d2[0], d2[1], 0))
    parent = 'Hips'
    for i in range(len(FRAC) - 1):
        b = nb(f'Faldon.{key}.{i+1}', pts[i], pts[i + 1], parent, True, connect=i > 0, z_hint=out); parent = b.name
    chains[key] = (ang, zh)
    print('FALDON', key, 'dobladillo', round(zh, 3), [tuple(round(c, 3) for c in p) for p in pts])

# orejas (lobo) y pelo (elfo): huesos secundarios que cuelgan de la cabeza
head_w = W['Head']
sec = {}
if 'orejas' in CFG:
    O = CFG['orejas']
    for s_, sg in (('.L', 1), ('.R', -1)):
        m = (head_w > 0.5) & (co[:, 2] > O['z_min']) & (sg * co[:, 0] > O['x_min'])
        tip = co[m][co[m, 2].argmax()]; base = co[m & (co[:, 2] < O['z_min'] + 0.025)].mean(0)
        nb('Oreja' + s_, base, tip, 'Head', True, z_hint=(0, -1, 0))
        sec['Oreja' + s_] = (m, base, tip)
        print('OREJA', s_, base.round(3), tip.round(3), int(m.sum()))
if 'pelo' in CFG:
    Pc = CFG['pelo']; hx, hy = H('Head')[0], H('Head')[1]
    hair = (head_w > 0.5) & (co[:, 2] < Pc['z_top']) & (co[:, 2] > Pc['z_bajo'] - 0.04) & (np.abs(co[:, 0]) < Pc['x_oreja'])
    for key, ang in (('L', 90), ('B', 180), ('R', -90)):
        th = math.radians(ang); d2 = np.array([math.sin(th), -math.cos(th)])
        aw = hair & (np.abs(((np.degrees(np.arctan2(co[:, 0] - hx, -(co[:, 1] - hy))) - ang + 180) % 360) - 180) < 35)
        r = np.percentile(np.hypot(co[aw, 0] - hx, co[aw, 1] - hy), 70) * 0.75
        top = Vector((hx + d2[0] * r * 0.8, hy + d2[1] * r * 0.8, Pc['z_top']))
        bot = Vector((hx + d2[0] * r, hy + d2[1] * r, Pc['z_bajo']))
        nb('Pelo.' + key, top, bot, 'Head', True, z_hint=(d2[0], d2[1], 0))
    sec['pelo'] = hair
    print('PELO', int(hair.sum()))
# pies IK (pie inverso): CTRL_Pie (talón/bola en el suelo) > CTRL_PieBola (pivote bola) > MCH_Tobillo
for s in ('.L', '.R'):
    ank, ball, tip = Vector(H('Foot' + s)), Vector(H('Toe' + s)), Vector(T('Toe' + s))
    heel = Vector((ank.x, ank.y + 0.03, 0.0)) if TAG == 'Elfo' else Vector((ball.x, ball.y, 0.0))
    fwd = Vector((tip.x, tip.y, 0.0))
    c = nb('CTRL_Pie' + s, heel, fwd, 'Root', False, z_hint=(0, 0, 1))
    bb = nb('CTRL_PieBola' + s, ball, ball + (ank - ball).normalized() * 0.08, c.name, False, z_hint=(0, 0, 1))
    nb('MCH_Tobillo' + s, ank, ank + Vector((0, 0, 0.05)), bb.name, False, z_hint=(0, -1, 0))
    t = eb['Toe' + s]
    d = nb('CTRL_Dedos' + s, t.head, t.tail, c.name, False); d.roll = t.roll
    knee = Vector(H('Shin' + s)); leg = (Vector(H('Thigh' + s)) - ank).length
    nb('CTRL_Rodilla' + s, knee + Vector((0, -leg * 0.8, 0)), knee + Vector((0, -leg * 0.8 - 0.06, 0)), c.name, False)
eb['Root'].use_deform = True  # sin grupo de vértices: solo para que el FBX "solo deformación" conserve la raíz
bpy.ops.object.mode_set(mode='OBJECT')

# ---------------------------------------------------------------- pesos
def add_w(name, arr):
    W[name] = W.get(name, np.zeros(N)) + arr

# dedos
for side, (res, dorsal) in dedos.items():
    hn = 'Hand' + side; wh = W[hn].copy()
    region = wh > 0
    names = list(res)
    in_finger = np.zeros(N, bool)
    M = {}
    for name in names:
        d = res[name]; a = d['axis']; K = d['knuckle']
        s = (co - K) @ a
        r = seg_dist(co, K - a * 0.01, d['tip'])
        sig = 0.006 if TAG == 'Elfo' else 0.009
        m = smooth(-0.5 * d['web'], 0.5 * d['web'], s) * np.exp(-r / sig)
        M[name] = [m, s]
    tot = sum(v[0] for v in M.values())
    # normalización tipo soft-min, con la palma compitiendo (peso 1) para que no robe pesos lejos
    for name in names:
        M[name][0] = M[name][0] / np.maximum(tot, 1e-9) * np.clip(tot, 0, 1)
    for name in names:
        mem = res[name]['members']
        for other in names: M[other][0][mem] = 0
        M[name][0][mem] = 1
    used = np.zeros(N)
    for name in names:
        m, s = M[name]; m = m * wh
        pts, a = finger_bones[(side, name)]
        j = [np.linalg.norm(np.array(p) - np.array(pts[0])) for p in pts[1:3]]
        dl = 0.18 * (j[1] - j[0])
        f2 = smooth(j[0] - dl, j[0] + dl, s); f3 = smooth(j[1] - dl, j[1] + dl, s)
        add_w(f'{name}1{side}', m * (1 - f2)); add_w(f'{name}2{side}', m * (f2 - f3)); add_w(f'{name}3{side}', m * f3)
        used += m
    W[hn] = wh - used

# faldones: interpolación lineal entre las dos cadenas vecinas; nunca a través de la abertura frontal
keys = sorted(chains, key=lambda k: chains[k][0])
angs = np.array([chains[k][0] for k in keys], float); hems = np.array([chains[k][1] for k in keys])
nk = len(keys)
chain_w = np.zeros((N, nk)); hem_v = np.full(N, F['z_hem'])
rel = (ang_v[:, None] - angs[None, :]) % 360            # cuánto hay que girar desde cada cadena hasta el vértice
i0 = rel.argmin(1); i1 = (i0 + 1) % nk
gap = (angs[i1] - angs[i0]) % 360; gap = np.where(gap == 0, 360, gap)
t = np.clip(rel[np.arange(N), i0] / gap, 0, 1)
cut = gap > 150  # hueco grande (lobo: sin tela detrás) -> la cadena más cercana
if F.get('costura') is not None:  # el arco entre las dos cadenas contiene la abertura -> sin mezcla entre paneles
    seam_rel = (F['costura'] - angs[i0]) % 360
    cut |= seam_rel < gap
t = np.where(cut, (t > 0.5).astype(float), t)
chain_w[np.arange(N), i0] = 1 - t; chain_w[np.arange(N), i1] += t
hem_v = (1 - t) * hems[i0] + t * hems[i1]
u = np.clip((F['z_top'] - co[:, 2]) / np.maximum(F['z_top'] - hem_v, 0.05), 0, 1)
hips_w = 1 - smooth(0.0, 0.15, u)
s2 = smooth(0.29, 0.43, u); s3 = smooth(0.61, 0.75, u)
segw = [1 - s2, s2 - s3, s3]
old_keys = [k for k in W]
for k in old_keys: W[k] = W[k] * (1 - skirt_s)
add_w('Hips', skirt_s * hips_w)
for i, k in enumerate(keys):
    for j in range(3):
        add_w(f'Faldon.{k}.{j+1}', skirt_s * (1 - hips_w) * chain_w[:, i] * segw[j])

# orejas y pelo: degradado desde la raíz para que la cabeza no se deforme
for name, val in sec.items():
    if name.startswith('Oreja'):
        m, base, tip = val
        f = smooth(0.0, 0.35, (co[:, 2] - base[2]) / max(tip[2] - base[2], 1e-3)) * m
        moved = W['Head'] * f; W['Head'] -= moved; add_w(name, moved)
if 'pelo' in sec:
    Pc = CFG['pelo']; hx, hy = H('Head')[0], H('Head')[1]
    f = smooth(Pc['z_top'] - 0.02, Pc['z_bajo'] + 0.04, co[:, 2]) * smooth(Pc['y_cara'] - 0.02, Pc['y_cara'] + 0.03, co[:, 1]) * sec['pelo']
    a_h = np.degrees(np.arctan2(co[:, 0] - hx, -(co[:, 1] - hy)))
    wl = np.clip(1 - np.abs(((a_h - 90 + 180) % 360) - 180) / 90, 0, 1)
    wb = np.clip(1 - np.abs(((a_h - 180 + 180) % 360) - 180) / 90, 0, 1)
    wr = np.clip(1 - np.abs(((a_h + 90 + 180) % 360) - 180) / 90, 0, 1)
    tot = np.maximum(wl + wb + wr, 1e-6)
    moved = W['Head'] * f; W['Head'] -= moved
    for key, w_ in (('L', wl), ('B', wb), ('R', wr)): add_w('Pelo.' + key, moved * w_ / tot)

# tela empujada por la pierna: los vértices del faldón muy cercanos a una pierna la siguen en parte,
# como la tela que la rodilla empuja (evita que el pantalón asome a través del abrigo)
dsurf = {}
for s_ in ('.L', '.R'):  # solo el muslo: la espinilla se dobla 90° y arrugaría la tela
    dsurf['Thigh' + s_] = np.minimum(seg_dist(co, H('Thigh' + s_), T('Thigh' + s_)), seg_dist(co, H('Shin' + s_), T('Shin' + s_))) - r_leg

D = np.stack([dsurf[n] for n in dsurf], 1); nearest = np.array(list(dsurf))[D.argmin(1)]; dmin = D.min(1)
f_push = 0.6 * smooth(0.07, 0.0, dmin) * skirt_s
for k in [k for k in W if k.startswith('Faldon')]:
    moved = W[k] * f_push
    W[k] = W[k] - moved
    for n in dsurf:
        sel = nearest == n
        add_w(n, np.where(sel, moved, 0))
print('TELA_EMPUJADA', int((f_push > 0.05).sum()))

# limitar a 4 influencias y normalizar
names = list(W); Wm = np.stack([W[n] for n in names], 1)
Wm[Wm < 0.008] = 0
keep = np.argsort(-Wm, 1)[:, :4]
mask = np.zeros_like(Wm, bool); np.put_along_axis(mask, keep, True, 1)
Wm = np.where(mask, Wm, 0); Wm /= Wm.sum(1, keepdims=True).clip(1e-9)
assert (Wm.sum(1) > 0.999).all(), 'vértices sin peso'
for g in list(mo.vertex_groups): mo.vertex_groups.remove(g)
for j, n in enumerate(names):
    col = Wm[:, j]; nz = np.nonzero(col > 0)[0]
    if len(nz) == 0 and n not in arm.bones: continue
    g = mo.vertex_groups.new(name=n)
    for i in nz: g.add([int(i)], float(col[i]), 'REPLACE')
print('PESOS max_influencias', int((Wm > 0).sum(1).max()), 'grupos', len(mo.vertex_groups))

# ---------------------------------------------------------------- geometría oculta bajo la ropa
# El pantalón (elfo) o el pelaje de los muslos (lobo) que queda tapado por el faldón se retrae hacia el hueso:
# no se ve en reposo y deja holgura para que la pierna no asome a través de la tela al moverse.
from mathutils.bvhtree import BVHTree
skirt_tot = sum(Wm[:, j] for j, n in enumerate(names) if n.startswith('Faldon'))
leg_tot = sum(Wm[:, j] for j, n in enumerate(names) if n.startswith(('Thigh', 'Shin')))
cloth = skirt_tot > 0.5
cpolys = [tuple(p.vertices) for p in me.polygons if all(cloth[i] for i in p.vertices)]
tree = BVHTree.FromPolygons([Vector(c) for c in co], cpolys)
nrm = np.array([v.normal for v in me.vertices])
cand = np.nonzero((leg_tot > 0.5) & (skirt_tot < 0.05) & (co[:, 2] > F['z_hem'] - 0.10) & (co[:, 2] < F['z_top'] + 0.04))[0]
disp = np.zeros(N)
amount = 0.028 if TAG == 'Elfo' else 0.03
for i in cand:
    for d_ in (nrm[i], nrm[i] * 0.5 + np.array([0, 0, 0.6])):  # hacia fuera y hacia arriba (bajo el dobladillo)
        d_ = Vector(d_).normalized()
        hit = tree.ray_cast(Vector(co[i]) + d_ * 0.002, d_, 0.15)
        if hit[0] is not None:
            disp[i] = amount; break
for _ in range(4):  # suavizar el borde entre lo tapado y lo visible
    acc = np.zeros(N); cnt = np.zeros(N)
    np.add.at(acc, E[:, 0], disp[E[:, 1]]); np.add.at(acc, E[:, 1], disp[E[:, 0]])
    np.add.at(cnt, E[:, 0], 1); np.add.at(cnt, E[:, 1], 1)
    avg = acc / np.maximum(cnt, 1)
    disp = np.where(leg_tot > 0.5, np.maximum(disp * (disp > 0) * 0.5 + avg * 0.5, 0), 0)
disp = np.minimum(disp, 0.35 * legd)  # nunca más allá del eje del hueso
moved = co - nrm * disp[:, None]
me.vertices.foreach_set('co', moved.astype(np.float32).ravel()); me.update()
print('OCULTA retraidos', int((disp > 0.001).sum()), 'max_mm', round(float(disp.max()) * 1000, 1))

# ---------------------------------------------------------------- restricciones IK
pb = rig.pose.bones
for b in pb: b.rotation_mode = 'QUATERNION'
for s in ('.L', '.R'):
    ik = pb['Shin' + s].constraints.new('IK'); ik.name = 'IK pierna'
    ik.target = rig; ik.subtarget = 'MCH_Tobillo' + s; ik.pole_target = rig; ik.pole_subtarget = 'CTRL_Rodilla' + s
    ik.chain_count = 2; ik.use_stretch = False
    dt = pb['Foot' + s].constraints.new('DAMPED_TRACK'); dt.name = 'Apuntar a la bola'
    dt.target = rig; dt.subtarget = 'CTRL_PieBola' + s
    cr = pb['Toe' + s].constraints.new('COPY_ROTATION'); cr.name = 'Dedos del pie'
    cr.target = rig; cr.subtarget = 'CTRL_Dedos' + s
    # calibrar pole_angle para que el reposo no cambie
    rest = {n: pb[n].matrix.copy() for n in ('Thigh' + s, 'Shin' + s)}
    def err(a):
        ik.pole_angle = math.radians(a); bpy.context.view_layer.update()
        return sum(sum(abs(x) for row in (pb[n].matrix - rest[n]) for x in row) for n in rest)
    best = min(range(-180, 181, 2), key=err)
    best = min(np.arange(best - 2, best + 2, 0.1), key=err)
    ik.pole_angle = math.radians(best); bpy.context.view_layer.update()
    print('POLE', s, round(float(best), 1), 'err', round(err(best), 5))

# ---------------------------------------------------------------- colecciones y formas
for c in list(arm.collections_all): arm.collections.remove(c)
cols = {n: arm.collections.new(n) for n in ('Deformación', 'Dedos', 'Faldones', 'Secundarios', 'Controles', 'Mecanismo')}
for b in arm.bones:
    n = b.name
    if n.startswith('MCH_'): cols['Mecanismo'].assign(b)
    elif n.startswith('CTRL_') or n == 'Root': cols['Controles'].assign(b)
    elif n.startswith(tuple(CFG['dedos'] + ['Thumb'])): cols['Dedos'].assign(b)
    elif n.startswith('Faldon'): cols['Faldones'].assign(b)
    elif n.startswith(('Pelo', 'Oreja', 'Tail')): cols['Secundarios'].assign(b)
    else: cols['Deformación'].assign(b)
cols['Mecanismo'].is_visible = False

wc = bpy.data.collections.get('Formas de control') or bpy.data.collections.new('Formas de control')
if wc.name not in sc.collection.children: sc.collection.children.link(wc)
wc.hide_render = True; wc.hide_viewport = True
def widget(name, verts, edges):
    m = bpy.data.meshes.new(name); m.from_pydata(verts, edges, []); o = bpy.data.objects.new(name, m); wc.objects.link(o); return o
circ = widget('WGT_Circulo', [(math.cos(a) * 0.5, 0, math.sin(a) * 0.5) for a in np.linspace(0, 2 * math.pi, 25)[:-1]], [(i, (i + 1) % 24) for i in range(24)])
cube = widget('WGT_Cubo', [(x, y, z) for x in (-.5, .5) for y in (0, 1) for z in (-.5, .5)], [(0, 1), (1, 3), (3, 2), (2, 0), (4, 5), (5, 7), (7, 6), (6, 4), (0, 4), (1, 5), (2, 6), (3, 7)])
for b in pb:
    if b.name.startswith('CTRL_Pie') and 'Bola' not in b.name: b.custom_shape = cube; b.custom_shape_scale_xyz = (1.2, 1, 0.3)
    elif b.name.startswith('CTRL_'): b.custom_shape = circ
    if b.name.startswith('CTRL_Pie') and 'Bola' not in b.name: b.color.palette = 'THEME01' if b.name.endswith('.R') else 'THEME04'

bpy.context.view_layer.objects.active = mo
for o in bpy.context.selected_objects: o.select_set(False)
mo.select_set(True)
wn = mo.modifiers.new('Normales ponderadas', 'WEIGHTED_NORMAL'); wn.mode = 'FACE_AREA'; wn.weight = 50; wn.keep_sharp = True
bpy.ops.object.modifier_move_to_index(modifier=wn.name, index=0)
bpy.ops.object.modifier_apply(modifier=wn.name)
print('NORMALES', 'personalizadas' if mo.data.has_custom_normals else 'sin cambio')
rig.data.display_type = 'OCTAHEDRAL'
mo.modifiers['Volumen de hombros y codos'].show_render = True
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('GUARDADO', OUT)
