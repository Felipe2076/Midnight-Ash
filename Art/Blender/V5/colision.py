# Colisiones para la animación V4: regiones de malla, cápsulas de piernas, suelo y brazos.
# Nada debe atravesar nada: brazos contra cuerpo/cabeza/piernas/ropa, ropa y cola contra piernas, todo contra el suelo.
import bpy, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

SUELO_TOL = 0.01      # m de compresión admitida de la suela contra el suelo
MARGEN = 0.012        # m de holgura entre capas

def _region_of(name):
    if name.startswith(('UpperArm', 'Forearm', 'Hand', 'GiroBrazo', 'GiroAntebrazo', 'Index', 'Middle', 'Ring', 'Little', 'Thumb')):
        return 'brazo' + name[-2:]
    if name.startswith(('Thigh', 'Shin', 'Foot', 'Toe')): return 'pierna' + name[-2:]
    if name.startswith(('Faldon', 'Jiron')): return 'faldon'
    if name.startswith('Tail'): return 'cola'
    if name == 'Head' or name.startswith(('Pelo', 'Oreja', 'Mandibula')): return 'cabeza'
    if name in ('Hips', 'Spine', 'Chest', 'Neck') or name.startswith('Panza'): return 'tronco'
    if name.startswith('Cadena'): return 'cadena'
    if name.startswith('Cabo'): return 'cabo'
    return None  # hombros y raíz: zona de transición

class Cuerpo:
    """Regiones 'núcleo' (peso dominante > 0.75) para medir intersecciones reales, no los pliegues de las articulaciones."""
    def __init__(self, rig, mesh, extra_pares=()):
        self.rig, self.mesh = rig, mesh
        self.PARES = self.PARES + list(extra_pares)  # pares propios del personaje (barriga contra muslos, cadena...)
        me = mesh.data; N = len(me.vertices)
        gname = {g.index: g.name for g in mesh.vertex_groups}
        reg_w = {}
        for v in me.vertices:
            acc = {}
            for g in v.groups:
                r = _region_of(gname[g.group])
                if r: acc[r] = acc.get(r, 0) + g.weight
            reg_w[v.index] = acc
        self.vreg = np.array([max(a, key=a.get) if a and max(a.values()) > 0.75 else '' for a in (reg_w[i] for i in range(N))], dtype=object)
        dom = [gname[max(v.groups, key=lambda g: g.weight).group] if v.groups else '' for v in me.vertices]
        self.vpie = {s: np.array([d in ('Foot' + s, 'Toe' + s) for d in dom]) for s in ('.L', '.R')}
        self.polys = {}
        for p in me.polygons:
            rs = {self.vreg[i] for i in p.vertices}
            if len(rs) == 1 and '' not in rs:
                self.polys.setdefault(rs.pop(), []).append(tuple(p.vertices))
        self.N = N
        self.rest_pairs = None
        self.rest_pairs = self.pares(self.coords())

    def coords(self):
        dg = bpy.context.evaluated_depsgraph_get()
        me = self.mesh.evaluated_get(dg).data
        a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', a)
        return a.reshape(-1, 3)

    def trees(self, co, names):
        verts = [Vector(c) for c in co]
        return {n: BVHTree.FromPolygons(verts, self.polys[n]) for n in names if n in self.polys}

    PARES = [('brazo.L', 'tronco'), ('brazo.R', 'tronco'), ('brazo.L', 'cabeza'), ('brazo.R', 'cabeza'),
             ('brazo.L', 'pierna.L'), ('brazo.L', 'pierna.R'), ('brazo.R', 'pierna.L'), ('brazo.R', 'pierna.R'),
             ('brazo.L', 'faldon'), ('brazo.R', 'faldon'), ('brazo.L', 'brazo.R'), ('pierna.L', 'pierna.R'),
             ('faldon', 'pierna.L'), ('faldon', 'pierna.R'), ('cola', 'pierna.L'), ('cola', 'pierna.R'),
             ('brazo.L', 'cola'), ('brazo.R', 'cola')]

    def pares(self, co, only=None):
        names = {n for p in (only or self.PARES) for n in p}
        T = self.trees(co, names)
        out = {}
        for a, b in (only or self.PARES):
            if a in T and b in T:
                s = set(T[a].overlap(T[b]))
                if self.rest_pairs is not None: s -= self.rest_pairs.get((a, b), set())
                out[(a, b)] = s
        return out

    def suelo(self, co, excl=('faldon', 'cola')):
        """Penetración en el suelo (m, positiva = bajo el suelo) del cuerpo y de los pies por separado."""
        z = co[:, 2]
        feet = np.isin(self.vreg, ['pierna.L', 'pierna.R'])
        body = ~np.isin(self.vreg, list(excl))
        return float(max(0.0, -z[body & ~feet].min(initial=1))), float(max(0.0, -z[feet].min(initial=1)))

# ------------------------------------------------------------- cápsulas para la simulación secundaria
def capsulas(rig, mesh, cuerpo, bones, pct=85):
    co = np.array([v.co for v in mesh.data.vertices])
    gname = {g.index: g.name for g in mesh.vertex_groups}
    dom = {}
    for v in mesh.data.vertices:
        if v.groups:
            g = max(v.groups, key=lambda g: g.weight)
            if g.weight > 0.6: dom.setdefault(gname[g.group], []).append(v.index)
    out = []
    for b in bones:
        if b not in dom: continue
        bone = rig.data.bones[b]; h = np.array(bone.head_local); t = np.array(bone.tail_local)
        P = co[dom[b]]; ab = t - h
        u = np.clip(((P - h) @ ab) / (ab @ ab), 0, 1)
        d = np.linalg.norm(P - (h + u[:, None] * ab), axis=1)
        out.append((b, float(np.percentile(d, pct))))
    return out

def empujar_fuera(p, segs):
    """segs: [(a, b, radio)] en mundo. Saca el punto p de todas las cápsulas."""
    for a, b, r in segs:
        ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.dot(ab), 1e-12)))
        q = a + ab * t; d = p - q; L = d.length
        if L < r:
            p = q + (d.normalized() if L > 1e-9 else Vector((0, -1, 0))) * r
    return p

# ------------------------------------------------------------- pasadas de corrección sobre la acción
def _frames(act):
    return range(int(act.frame_range[0]), int(act.frame_range[1]) + 1)

def pasada_suelo(cuerpo, act, sc, loop):
    """Nada bajo el suelo: sube la cadera si entra el cuerpo o una rodilla, y el control del pie si entra el pie."""
    rig = cuerpo.rig; pb = rig.pose.bones; hips = pb['Hips']; fixed = 0
    excl = np.isin(cuerpo.vreg, ['faldon', 'cola', 'cadena', 'cabo'])  # lo que cuelga lo resuelven sus resortes
    for it in range(4):
        bad = 0
        for f in _frames(act):
            sc.frame_set(f)
            co = cuerpo.coords(); z = co[:, 2]
            legs = np.isin(cuerpo.vreg, ['pierna.L', 'pierna.R'])
            feet = cuerpo.vpie['.L'] | cuerpo.vpie['.R']
            need_hips = max(0.0, -z[~excl & ~legs].min(initial=1), -z[legs & ~feet].min(initial=1))
            moved = False
            if need_hips > 0.002:
                m = hips.matrix.copy(); m.translation.z += need_hips + 0.004
                hips.matrix = m; bpy.context.view_layer.update()
                hips.keyframe_insert('location', frame=f, group='Hips'); moved = True
            for s in ('.L', '.R'):
                need = -z[cuerpo.vpie[s]].min(initial=1) - SUELO_TOL
                if need > 0.002:
                    c = pb['CTRL_Pie' + s]; m = c.matrix.copy(); m.translation.z += need + 0.003
                    c.matrix = m; bpy.context.view_layer.update()
                    c.keyframe_insert('location', frame=f, group=c.name); moved = True
            if moved: bad += 1; fixed += 1
        if loop:
            for b in ('Hips', 'CTRL_Pie.L', 'CTRL_Pie.R'): _cerrar_bucle(act, b)
        if not bad: break
    return fixed

def _cerrar_bucle(act, bone):
    f0, f1 = act.frame_range
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    if fc.data_path.split('"')[1] == bone:
                        v = fc.evaluate(f0)
                        fc.keyframe_points.insert(f1, v); fc.update()  # sin REPLACE: esa opción solo sustituye claves existentes

def _rot_about(m, pivot, axis, ang):
    return Matrix.Translation(pivot) @ Matrix.Rotation(ang, 4, axis) @ Matrix.Translation(-pivot) @ m

def pasada_brazos(cuerpo, act, sc, loop, paso=math.radians(3), maximo=math.radians(24)):
    """Si un brazo atraviesa tronco, cabeza, piernas, ropa, cola o el otro brazo, lo separa girando el hombro."""
    rig = cuerpo.rig; pb = rig.pose.bones; fixed = 0
    eje, presupuesto = {}, {}  # el giro total por fotograma y brazo nunca supera 'maximo'
    obst = {'.L': ['tronco', 'cabeza', 'faldon', 'pierna.L', 'pierna.R', 'cola'],
            '.R': ['tronco', 'cabeza', 'faldon', 'pierna.L', 'pierna.R', 'cola', 'brazo.L']}
    for it in range(5):
        bad = 0
        for f in _frames(act):
            sc.frame_set(f)
            for s in ('.L', '.R'):
                arm = 'brazo' + s
                pairs = [(arm, o) for o in obst[s]]
                hits = {k: v for k, v in cuerpo.pares(cuerpo.coords(), pairs).items() if v}
                if not hits: continue
                ua = pb['UpperArm' + s]; fa = pb['Forearm' + s]
                key = (f, s)
                if key not in eje:  # dirección de empuje fija por fotograma: sin oscilar entre pasadas
                    co = cuerpo.coords()
                    arm_c = np.mean([np.mean([co[i] for i in cuerpo.polys[arm][a]], 0) for k, v in hits.items() for a, _ in v], 0)
                    obs_c = np.mean([np.mean([co[i] for i in cuerpo.polys[k[1]][b]], 0) for k, v in hits.items() for _, b in v], 0)
                    d = (ua.tail - ua.head).normalized()
                    push = Vector(arm_c - obs_c); push -= d * push.dot(d)
                    if push.length < 1e-4: push = Vector((1 if s == '.L' else -1, 0, 0))
                    eje[key] = d.cross(push.normalized()).normalized(); presupuesto[key] = maximo
                if presupuesto[key] <= 1e-6: continue  # giro total agotado: se informa como residuo
                axis = eje[key]; head = ua.head.copy()
                while presupuesto[key] > 1e-6:
                    step = min(paso, presupuesto[key])
                    prev = ua.matrix.copy()
                    ua.matrix = _rot_about(prev, head, axis, step); presupuesto[key] -= step
                    bpy.context.view_layer.update()
                    co_ = cuerpo.coords()
                    if co_[cuerpo.vreg == arm, 2].min() < -SUELO_TOL:  # el suelo también es obstáculo
                        ua.matrix = prev; bpy.context.view_layer.update(); presupuesto[key] = 0; break
                    if not any(cuerpo.pares(co_, pairs).values()): break
                else:  # si girar el hombro no basta, abrir también el codo (una sola vez)
                    for _ in range(6):
                        fa.matrix = _rot_about(fa.matrix.copy(), fa.head.copy(), axis, paso)
                        bpy.context.view_layer.update()
                        if not any(cuerpo.pares(cuerpo.coords(), pairs).values()): break
                    fa.keyframe_insert('rotation_quaternion', frame=f, group=fa.name)
                ua.keyframe_insert('rotation_quaternion', frame=f, group=ua.name)
                bad += 1; fixed += 1
        if loop:
            for s in ('.L', '.R'):
                _cerrar_bucle(act, 'UpperArm' + s); _cerrar_bucle(act, 'Forearm' + s)
        if not bad: break
    return fixed

def informe(cuerpo, act, sc, step=2):
    """Intersecciones nuevas (respecto al reposo) por par de regiones y penetración en el suelo."""
    worst = {}; ground = [0.0, 0.0]
    for f in list(_frames(act))[::step]:
        sc.frame_set(f); co = cuerpo.coords()
        for k, v in cuerpo.pares(co).items():
            if v: worst[k] = max(worst.get(k, 0), len(v))
        b, ft = cuerpo.suelo(co); ground = [max(ground[0], b), max(ground[1], ft)]
    return worst, ground

# ------------------------------------------------------------- armas empuñadas (rígidas en Hand.R)
class Armas:
    """Mallas de las armas en el marco del mango (Armas.blend) y su colocación en Hand.R (agarre.json).
    El mango solo se mide contra lo que no es la mano (la mano ya se comprobó al buscar el agarre); el resto del arma
    (guarda, pomo, hoja) contra todo el cuerpo, la mano incluida, y contra el suelo."""
    def __init__(self, cuerpo, blend, agarre, nombres=('Arma_Daga', 'Arma_Hoz', 'Arma_Espada'), hueso='Hand.R'):
        import json
        ag = json.load(open(agarre)); self.G = Matrix(ag['agarre_mano']); R, HL = ag['radio'], ag['largo'] / 2
        import os  # Blender resolvería una ruta relativa contra la raíz del disco
        with bpy.data.libraries.load(os.path.abspath(blend)) as (src, dst): dst.meshes = [n for n in src.meshes if n in nombres]
        self.cuerpo, self.hueso, self.armas = cuerpo, hueso, {}
        for me in dst.meshes:
            co = np.array([v.co for v in me.vertices])
            rad = np.linalg.norm(co[:, [0, 2]], axis=1)
            mango = (np.abs(co[:, 1]) <= HL + 1e-4) & (rad <= R + 1e-4)
            polys = [tuple(p.vertices) for p in me.polygons]
            self.armas[me.name] = (co, [p for p in polys if all(mango[i] for i in p)], [p for p in polys if not all(mango[i] for i in p)])
        for me in dst.meshes:  # solo hacían falta sus números: que no queden mallas ni materiales en el .blend que se guarde
            mats = [m for m in me.materials if m]; bpy.data.meshes.remove(me)
            for m in mats:
                if m.users == 0: bpy.data.materials.remove(m)
        me = cuerpo.mesh.data; gname = {g.index: g.name for g in cuerpo.mesh.vertex_groups}
        mano = np.array([bool(v.groups) and gname[max(v.groups, key=lambda g: g.weight).group].startswith(
            ('Hand' + hueso[-2:], 'Index', 'Middle', 'Ring', 'Little', 'Thumb')) and gname[max(v.groups, key=lambda g: g.weight).group].endswith(hueso[-2:])
            for v in me.vertices])
        self.p_todo = [tuple(p.vertices) for p in me.polygons]
        self.p_sin_mano = [tuple(p.vertices) for p in me.polygons if not any(mano[i] for i in p.vertices)]

    def colocadas(self):
        rig = self.cuerpo.rig
        M = np.array(rig.matrix_world @ rig.pose.bones[self.hueso].matrix @ self.G)
        return {n: (co @ M[:3, :3].T + M[:3, 3], pm, pr) for n, (co, pm, pr) in self.armas.items()}

    def choques(self, co=None):
        """{arma: (pares mango-cuerpo, pares resto-cuerpo, cm bajo el suelo)}"""
        co = self.cuerpo.coords() if co is None else co
        vs = [Vector(c) for c in co]
        todo, sin_mano = BVHTree.FromPolygons(vs, self.p_todo), BVHTree.FromPolygons(vs, self.p_sin_mano)
        out = {}
        for n, (w, pm, pr) in self.colocadas().items():
            wv = [Vector(c) for c in w]
            a = len(BVHTree.FromPolygons(wv, pm).overlap(sin_mano)) if pm else 0
            b = len(BVHTree.FromPolygons(wv, pr).overlap(todo)) if pr else 0
            out[n] = (a, b, max(0.0, -float(w[:, 2].min())) * 100)
        return out

    @staticmethod
    def total(ch, suelo_tol=0.3):
        return sum(a + b for a, b, _ in ch.values()) + sum(1 for *_, s in ch.values() if s > suelo_tol)

def pasada_armas(cuerpo, armas, act, sc, loop, paso=math.radians(6), maximo=math.radians(42)):
    """Si un arma atraviesa el cuerpo, la ropa o el suelo, gira la muñeca (flexión, desvío o giro) lo mínimo para sacarla,
    sin que el brazo atraviese más de lo que ya atravesaba."""
    rig = cuerpo.rig; hand = rig.pose.bones[armas.hueso]; fixed = 0; restos = {}
    brazo = [(p, o) for p, o in cuerpo.PARES if p == 'brazo' + armas.hueso[-2:]]
    for it in range(4):
        bad = 0
        for f in _frames(act):
            sc.frame_set(f); co = cuerpo.coords()
            if not Armas.total(armas.choques(co)): restos.pop(f, None); continue
            n_brazo = sum(len(v) for v in cuerpo.pares(co, brazo).values())
            base = hand.matrix.copy(); piv = hand.head.copy(); R3 = base.to_3x3()
            ejes = [(R3 @ Vector(e)).normalized() for e in ((1, 0, 0), (0, 0, 1), (0, 1, 0))]
            hecho = False; ang = paso
            while ang <= maximo + 1e-6 and not hecho:
                for ax in ejes:
                    for sg in (1, -1):
                        hand.matrix = _rot_about(base, piv, ax, sg * ang); bpy.context.view_layer.update()
                        co2 = cuerpo.coords()
                        if not Armas.total(armas.choques(co2)) and sum(len(v) for v in cuerpo.pares(co2, brazo).values()) <= n_brazo:
                            hecho = True; break
                    if hecho: break
                ang += paso
            if hecho:
                hand.keyframe_insert('rotation_quaternion', frame=f, group=hand.name); bad += 1; fixed += 1; restos.pop(f, None)
            else:
                hand.matrix = base; bpy.context.view_layer.update(); restos[f] = armas.choques(co)
        if loop: _cerrar_bucle(act, hand.name)
        if not bad: break
    return fixed, restos

def holgura_focos(cuerpo, armas, focos, co=None, hueso='Hand.L'):
    """Holgura (m) de cada arma mágica (sus esferas envolventes) con cuerpo, mano, armas empuñadas y suelo. Negativa: atraviesa."""
    co = cuerpo.coords() if co is None else co
    rig = cuerpo.rig; M = rig.matrix_world @ rig.pose.bones[hueso].matrix
    todo = BVHTree.FromPolygons([Vector(c) for c in co], armas.p_todo)
    otras = [BVHTree.FromPolygons([Vector(c) for c in w], pm + pr) for w, pm, pr in armas.colocadas().values()]
    out = {}
    for n, fo in focos.items():
        h = 1.0
        for c, r in fo['esferas']:
            v = M @ Matrix(fo['mano']) @ Vector(c); loc, nor, _, d = todo.find_nearest(v)
            d = -d if (v - loc).dot(nor) < 0 else d
            for t in otras:
                hit = t.find_nearest(v, d + r)
                if hit[0] is not None: d = min(d, hit[3])
            h = min(h, min(d, v.z) - r)
        out[n] = h
    return out
