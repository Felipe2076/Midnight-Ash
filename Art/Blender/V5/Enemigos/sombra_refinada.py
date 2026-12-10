# La Sombra refinada (94 piezas esculpidas) sobre el rig del Sombriente: une las piezas, hornea sus materiales
# procedurales a un atlas (color + emisión, como el resto de personajes en Unity), ajusta los huesos a su anatomía
# y la pesa. Después se anima con animar_enemigos.py igual que antes.
# Uso: blender -b <scratch>/Sombriente_rig.blend --python sombra_refinada.py -- <Sombra_Refinada.blend> <salida_rig.blend> <carpeta Texturas>
# Pesos: las placas duras van rígidas a su hueso; la túnica y el velo comparten una función suave de la posición
# (dos cadenas del faldón más cercanas en ángulo y tramo por altura), así capas vecinas se deforman igual y no se cruzan.
import bpy, sys, os, math
import numpy as np
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
REF, OUT, TEX = argv[0], os.path.abspath(argv[1]), os.path.abspath(argv[2])
sc = bpy.context.scene; vl = bpy.context.view_layer
rig = next(o for o in sc.objects if o.type == 'ARMATURE')
assert rig.matrix_world.is_identity if hasattr(rig.matrix_world, 'is_identity') else True
for o in [o for o in sc.objects if o.type == 'MESH']: bpy.data.objects.remove(o)

# ------------------------------------------------------------- piezas -> una malla
with bpy.data.libraries.load(REF) as (src, dst): dst.objects = list(src.objects)
partes = [o for o in dst.objects if o and o.type == 'MESH']
nombres = [o.name for o in partes]
for i, o in enumerate(partes):
    sc.collection.objects.link(o); o.data = o.data.copy()
    a = o.data.attributes.new('pieza', 'INT', 'POINT'); a.data.foreach_set('value', [i] * len(o.data.vertices))
for o in sc.objects: o.select_set(False)
for o in partes:
    vl.objects.active = o; o.select_set(True)
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
vl.objects.active = partes[0]; bpy.ops.object.join()
mo = vl.objects.active; mo.name = 'Sombriente'; me = mo.data; me.name = 'Sombriente'
mo['piezas'] = nombres
NV = len(me.vertices)
co = np.empty(NV * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
pz = np.empty(NV, np.int64); me.attributes['pieza'].data.foreach_get('value', pz)
cat = np.array([nombres[i].split(' | ')[0] for i in pz])
print('MALLA', NV, 'vertices', len(me.polygons), 'caras', len(nombres), 'piezas')

# ------------------------------------------------------------- atlas y horneado
for l in me.uv_layers: l.active_render = l.name == me.uv_layers[0].name
uv = me.uv_layers.new(name='Atlas'); me.uv_layers.active = uv
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.002, correct_aspect=True)
bpy.ops.object.mode_set(mode='OBJECT')
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 4
mo.hide_render = mo.hide_viewport = False; mo.hide_set(False); mo.select_set(True); vl.objects.active = mo
imgs = {'Color': bpy.data.images.new('Sombriente_Color', 2048, 2048, alpha=False),
        'Emision': bpy.data.images.new('Sombriente_Emision', 1024, 1024, alpha=False)}
for clave, tipo, filtro in (('Color', 'DIFFUSE', {'COLOR'}), ('Emision', 'EMIT', set())):
    for mat in me.materials:
        nt = mat.node_tree; n = nt.nodes.get('_hornear') or nt.nodes.new('ShaderNodeTexImage'); n.name = '_hornear'
        n.image = imgs[clave]; nt.nodes.active = n
    with bpy.context.temp_override(selected_editable_objects=[mo], selected_objects=[mo], active_object=mo, object=mo):  # en -b el contexto no da objetos editables
        bpy.ops.object.bake(type=tipo, pass_filter=filtro, margin=6, use_clear=True, use_selected_to_active=False, target="IMAGE_TEXTURES")
    os.makedirs(TEX, exist_ok=True)
    im = imgs[clave]; im.filepath_raw = os.path.join(TEX, im.name + '.png'); im.file_format = 'PNG'; im.save()
    print('HORNEADO', clave, im.filepath_raw)
mat = bpy.data.materials.new('Sombriente'); mat.use_nodes = True
nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']
t_c = nt.nodes.new('ShaderNodeTexImage'); t_c.image = imgs['Color']
t_e = nt.nodes.new('ShaderNodeTexImage'); t_e.image = imgs['Emision']
nt.links.new(t_c.outputs['Color'], bsdf.inputs['Base Color']); nt.links.new(t_e.outputs['Color'], bsdf.inputs['Emission Color'])
bsdf.inputs['Emission Strength'].default_value = 1.0; bsdf.inputs['Roughness'].default_value = 0.85
me.materials.clear(); me.materials.append(mat)
for l in [l for l in me.uv_layers if l.name != 'Atlas']: me.uv_layers.remove(l)
me.uv_layers['Atlas'].name = 'UVMap'
sc.render.engine = 'BLENDER_EEVEE'

# ------------------------------------------------------------- huesos ajustados a la anatomía
def pieza(nombre): return co[pz == nombres.index(nombre)]
def extremos(p):
    c = p.mean(0); u = np.linalg.svd(p - c, full_matrices=False)[2][0]; t = (p - c) @ u
    a, b = c + u * t.min(), c + u * t.max()
    return (a, b) if a[2] > b[2] else (b, a)   # (arriba, abajo)
def polilinea(p, fr=(0.0, 0.38, 0.72, 1.0)):
    arr, aba = extremos(p); u = (aba - arr) / np.linalg.norm(aba - arr); t = (p - arr) @ u; L = t.max()
    out = []
    for f in fr:
        sel = np.abs(t - f * L) < 0.08 * L
        out.append(p[sel].mean(0) if f not in (0.0, 1.0) else (arr if f == 0 else p[t > 0.95 * L].mean(0)))
    return out

J = {}
for s, lado in (('L', 1), ('R', -1)):
    suf = '.001' if lado > 0 else ''
    hu_a, hu_b = extremos(pieza('Húmero | huso' + suf)); an_a, an_b = extremos(pieza('Antebrazo | radio y cúbito' + suf))
    codo = (hu_b + an_a) / 2; muneca = (an_b + extremos(pieza('Mano | nudillos' + suf))[0]) / 2
    garras = sorted([n for n in nombres if n.startswith('Garra') and np.sign(pieza(n)[:, 0].mean()) == lado],
                    key=lambda n: abs(pieza(n)[:, 0].mean()))   # índice = la más interior y adelantada
    J[s] = dict(hombro=np.array([0.04 * lado, -0.01, 1.79]), brazo=hu_a, codo=codo, muneca=muneca,
                dedos={d: polilinea(pieza(n)) for d, n in zip(('Index', 'Middle', 'Ring'), garras)},
                garra=dict(zip(('Index', 'Middle', 'Ring'), garras)))
    J[s]['mano'] = np.mean([J[s]['dedos'][d][0] for d in J[s]['dedos']], 0)

ROBE = np.isin(cat, ['Sombriente', 'Velo'])
th = np.arctan2(co[:, 1], co[:, 0]); rr = np.hypot(co[:, 0], co[:, 1])
ZF = (1.32, 1.00, 0.68, 0.36, 0.04)
bpy.ops.object.select_all(action='DESELECT'); vl.objects.active = rig; rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); eb = rig.data.edit_bones
FALDONES = sorted({b.name.rsplit('.', 1)[0] for b in eb if b.name.startswith('Faldon.')})
ang = {f: math.atan2(eb[f + '.4'].tail.y, eb[f + '.4'].tail.x) for f in FALDONES}
# repartidas cada 45° (en el rig anterior dos iban casi juntas delante y la cola de la túnica quedaba sin cadena)
orden = sorted(FALDONES, key=lambda f: (ang[f] - ang[FALDONES[0]]) % (2 * math.pi))
ang = {f: ang[FALDONES[0]] + i * 2 * math.pi / len(orden) for i, f in enumerate(orden)}
def put(n, h, t):
    b = eb[n]; z = b.z_axis.copy(); b.head = Vector(h); b.tail = Vector(t); b.align_roll(z)
put('Hips', (0, 0.02, 1.04), (0, 0.02, 1.26)); put('Spine', (0, 0.02, 1.26), (0, 0.01, 1.42))
put('Chest', (0, 0.01, 1.42), (0, -0.02, 1.80)); put('Neck', (0, -0.02, 1.80), (0, -0.06, 1.87)); put('Head', (0, -0.06, 1.87), (0, -0.05, 2.17))
for s, j in J.items():
    put(f'Shoulder.{s}', j['hombro'], j['brazo']); put(f'UpperArm.{s}', j['brazo'], j['codo'])
    put(f'Forearm.{s}', j['codo'], j['muneca']); put(f'Hand.{s}', j['muneca'], j['mano'])
    for d, pts in j['dedos'].items():
        for k in range(3): put(f'{d}{k + 1}.{s}', pts[k], pts[k + 1])
    base = j['muneca'] * 0.5 + j['mano'] * 0.5 + np.array([0, -0.02, 0])   # sin pulgar en el modelo: huesos sin peso
    for k in range(3): put(f'Thumb{k + 1}.{s}', base + np.array([0, -0.012 * k, -0.025 * k]), base + np.array([0, -0.012 * (k + 1), -0.025 * (k + 1)]))
for f in FALDONES:
    a = ang[f]; d = np.array([math.cos(a), math.sin(a)]); pts = []
    for k, z in enumerate(ZF):
        if k == 0: r = 0.04
        else:
            dz = np.abs(co[:, 2] - z) < (0.06 if k < 4 else 0.08); da = np.abs((th - a + np.pi) % (2 * np.pi) - np.pi) < math.radians(25)
            r = float(np.median(rr[ROBE & dz & da]))   # sobre la túnica: las capas quedan pegadas a la cadena y el skinning lineal no las cruza al doblar
        pts.append((d[0] * r, d[1] * r, z))
    for k in range(4): put(f'{f}.{k + 1}', pts[k], pts[k + 1])
bpy.ops.object.mode_set(mode='OBJECT')
bones = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in rig.data.bones}

# ------------------------------------------------------------- pesos
W = {}  # hueso -> array de pesos
def add(b, idx, w):
    W.setdefault(b, np.zeros(NV))[idx] += w
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
RIGIDO = {'Cresta': 'Head', 'Mirada': 'Head', 'Nuca': 'Head', 'Cuello': 'Neck', 'Gorguera': 'Chest', 'Costillar': 'Chest',
          'Lumbre': 'Chest', 'Tórax': 'Chest', 'Ojiva': 'Chest',
          'Codo': 'Forearm', 'Antebrazo': 'Forearm', 'Mano': 'Hand'}
lado = np.where(co[:, 0] >= 0, 'L', 'R')
for c, b in RIGIDO.items():
    if b in ('UpperArm', 'Forearm', 'Hand'):
        for s in ('L', 'R'): add(f'{b}.{s}', np.nonzero((cat == c) & (lado == s))[0], 1.0)
    else: add(b, np.nonzero(cat == c)[0], 1.0)
# húmero y su tendón: la cabeza del hueso queda unida al hombro bajo la gorguera (la articulación se dobla, no la atraviesa)
for s in ('L', 'R'):
    idx = np.nonzero(np.isin(cat, ['Húmero', 'Tendón']) & (lado == s))[0]
    h, t = bones[f'UpperArm.{s}']; d = (t - h) / np.linalg.norm(t - h); w = ss(0.02, 0.11, (co[idx] - h) @ d)
    add(f'UpperArm.{s}', idx, w); add(f'Shoulder.{s}', idx, 1 - w)
# hombreras: faldón articulado, de la clavícula (arriba) al húmero (abajo)
for s in ('L', 'R'):
    for i in sorted(set(pz[(cat == 'Hombrera') & (lado == s)])):
        idx = np.nonzero(pz == i)[0]; z = co[idx, 2]; w = 0.7 * ss(z.max(), z.min(), z)
        add(f'UpperArm.{s}', idx, w); add(f'Shoulder.{s}', idx, 1 - w)
# garras: tramo de falange por su posición a lo largo de la garra (fundido de 6 mm en cada nudillo)
for s in ('L', 'R'):
    for d in ('Index', 'Middle', 'Ring'):
        segs = [bones[f'{d}{k}.{s}'] for k in (1, 2, 3)]
        for i in [nombres.index(J[s]['garra'][d])]:
            idx = np.nonzero(pz == i)[0]
            L = [np.linalg.norm(t - h) for h, t in segs]; cum = np.concatenate([[0], np.cumsum(L)])
            best = np.full(len(idx), 1e9); u = np.zeros(len(idx))
            for k, (h, t) in enumerate(segs):
                ab = t - h; tt = np.clip(((co[idx] - h) @ ab) / (ab @ ab), 0, 1); dist = np.linalg.norm(co[idx] - (h + tt[:, None] * ab), axis=1)
                m = dist < best; best[m] = dist[m]; u[m] = cum[k] + tt[m] * L[k]
            w2 = ss(cum[1] - 0.006, cum[1] + 0.006, u); w3 = ss(cum[2] - 0.006, cum[2] + 0.006, u)
            add(f'{d}1.{s}', idx, 1 - w2); add(f'{d}2.{s}', idx, w2 - w3); add(f'{d}3.{s}', idx, w3)
# túnica, capucha y velo: cuerpo por altura + faldón por ángulo y altura
idx = np.nonzero(ROBE)[0]; z = co[idx, 2]
arriba = ss(1.18, 1.32, z)
w_head = ss(1.80, 1.87, z); w_neck = ss(1.74, 1.80, z) - w_head
w_chest = ss(1.30, 1.40, z) - ss(1.74, 1.80, z); w_spine = ss(1.12, 1.26, z) - ss(1.30, 1.40, z); w_hips = 1 - ss(1.12, 1.26, z)
for b, w in (('Head', w_head), ('Neck', w_neck), ('Chest', w_chest), ('Spine', w_spine), ('Hips', w_hips)): add(b, idx, arriba * w)
A = np.array([ang[f] for f in FALDONES]); dif = np.abs((th[idx, None] - A[None, :] + np.pi) % (2 * np.pi) - np.pi)
paso = 2 * np.pi / len(FALDONES); wa = np.clip(1 - dif / paso, 0, None); wa /= wa.sum(1, keepdims=True)
eje = ss(0.04, 0.10, rr[idx])[:, None]; wa = eje * wa + (1 - eje) / len(FALDONES)   # junto al eje el ángulo no significa nada: reparto parejo
zt = np.array([[bones[f'{f}.{k}'][0][2] for k in (1, 2, 3, 4)] for f in FALDONES]).mean(0)   # alturas de los nudos
enc = [np.zeros_like(z)] + [ss(zt[k] - 0.10, zt[k] + 0.10, z) for k in (1, 2, 3)] + [np.ones_like(z)]  # 1 = por encima del nudo k
for k in range(4):   # tramo k+1 entre los nudos k y k+1 (fundido de 10 cm en cada nudo: curva suave)
    wk = enc[k + 1] - enc[k]
    for fi, f in enumerate(FALDONES): add(f'{f}.{k + 1}', idx, (1 - arriba) * wk * wa[:, fi])
tot = sum(W.values()); assert (tot > 0.999).all(), ('vértices sin peso', int((tot <= 0.999).sum()), set(cat[tot <= 0.999]))
for b in W: W[b] /= tot
# capas: lo que va encima copia el peso de lo que tiene debajo (se mueve igual y no lo cruza)
from mathutils.bvhtree import BVHTree
nombres_h = list(W); M = np.stack([W[b] for b in nombres_h], 1); col = {b: i for i, b in enumerate(nombres_h)}
POLY = [tuple(p.vertices) for p in me.polygons]; VEC = [Vector(c) for c in co]
def arbol(mask):
    ps = [p for p in POLY if mask[p[0]]]; return BVHTree.FromPolygons(VEC, ps), ps
# (el velo no copia de la túnica: ella misma son varias capas y la tira se rasgaría; comparte su función de pesos)
PLACAS = {'Tórax': 'Chest', 'Costillar': 'Chest', 'Gorguera': 'Chest', 'Ojiva': 'Chest', 'Lumbre': 'Chest',
          'Cuello': 'Neck', 'Nuca': 'Head', 'Cresta': 'Head', 'Mirada': 'Head'}
T, ps = arbol(np.isin(cat, list(PLACAS)))   # la malla oscura bajo las placas, del hueso de la placa que la cubre
for i in np.nonzero((cat == 'Sombriente') & (co[:, 2] > 1.3))[0]:
    loc, n_, fi, d = T.find_nearest(VEC[i], 0.06)
    if loc is None: continue
    f = 1.0 if (VEC[i] - loc).dot(n_) < 0 else 1 - ss(0.01, 0.05, d)   # dentro de la placa (cerrada) o cerca
    M[i] *= 1 - f; M[i, col[PLACAS[cat[ps[fi][0]]]]] += f
W = {b: M[:, k] for b, k in col.items()}
mo.vertex_groups.clear()
for b, w in W.items():
    g = mo.vertex_groups.new(name=b); nz = np.nonzero(w > 1e-4)[0]
    for i in nz: g.add([int(i)], float(w[i]), 'REPLACE')
# flota: todo sube 4 cm y la cola de la túnica deja de apoyarse (si no, la pasada de suelo alza cadenas sueltas y las tiras se cruzan)
ELEV = 0.04
me.transform(Matrix.Translation((0, 0, ELEV)))
bpy.ops.object.select_all(action='DESELECT'); vl.objects.active = rig; rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for b in rig.data.edit_bones:
    if b.name != 'Root': b.head.z += ELEV; b.tail.z += ELEV
bpy.ops.object.mode_set(mode='OBJECT')
mo.parent = rig; mo.matrix_parent_inverse.identity()
mod = mo.modifiers.new('Armature', 'ARMATURE'); mod.object = rig
print('PESOS', len(W), 'grupos', {b: int((w > 0.5).sum()) for b, w in W.items() if (w > 0.5).sum()})
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('GUARDADO', OUT)
