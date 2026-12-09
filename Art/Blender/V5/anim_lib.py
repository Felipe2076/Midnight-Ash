# Librería de animación por poses clave para los rigs V4 de Midnight Ash.
# Convenciones (espacio armadura, el personaje mira a -Y, Z arriba, +X = su izquierda):
#   cad  (lx, ly, lz, p, y, r): desplazamiento de cadera en m (ly + = adelante) y giro (p + = inclinarse
#        adelante, y + = girar a su izquierda, r + = ladearse a su derecha).
#   col/pec/cue/cab (p, y, r): columna, pecho, cuello, cabeza con el mismo criterio.
#   hom.S (adelante, arriba) · bra.S (adelante, abrir, giro) · ant.S (flexión, giro) · mun.S (flexión, desvío, giro)
#   mano.S {forma: cantidad} · pie.S (afuera, adelante, arriba, punta, giro, alabeo, talón, dedos)
#   cola (alzar, barrer). Los valores del lado R se escriben como el L y se reflejan.
import bpy, math
import colision
import numpy as np
from mathutils import Vector, Quaternion, Euler, Matrix

R2D = math.pi / 180

def E(x=0, y=0, z=0):
    return Euler((x * R2D, y * R2D, z * R2D), 'XYZ').to_quaternion()

class Rig:
    def __init__(self, rig, cfg):
        self.ob = rig; self.pb = rig.pose.bones; self.cfg = cfg
        self.names = {b.name for b in self.pb}
        self.fingers = [n for n in ('Index', 'Middle', 'Ring', 'Little') if n + '1.L' in self.names]
        self.tail = [n for n in ('TailBase', 'TailMid', 'TailTip') if n in self.names]
        self.skirts = sorted({b.name.rsplit('.', 1)[0] for b in self.pb if b.name.startswith('Faldon.')})
        hc = self.pb['Hips'].bone.head_local  # ángulo de cada cadena alrededor de la cadera (0 = frente, + = izquierda)
        self.skirt_ang = {s: math.atan2(self.pb[s + '.1'].bone.tail_local.x - hc.x, -(self.pb[s + '.1'].bone.tail_local.y - hc.y)) for s in self.skirts}
        self.ears = [n for n in ('Oreja.L', 'Oreja.R') if n in self.names]
        self.hair = [n for n in ('Pelo.L', 'Pelo.B', 'Pelo.R') if n in self.names]
        for b in self.pb: b.rotation_mode = 'QUATERNION'
        self.rest = {b.name: b.bone.matrix_local.copy() for b in self.pb}

    # ------------------------------------------------------------- canal -> transformaciones de hueso
    def arm_delta(self, bone, q):
        r = self.rest[bone].to_quaternion(); return r.inverted() @ q @ r

    def loc_local(self, bone, v):
        return self.rest[bone].to_3x3().inverted() @ Vector(v)

    def mirror(self, side, x, y, z):
        return (x, y, z) if side == '.L' else (x, -y, -z)

    def hand_shape(self, side, shape):
        shapes = self.cfg['manos']
        acc = {}
        total = sum(shape.values())
        for name, amount in shape.items():
            s = shapes[name]
            for i, f in enumerate(self.fingers):
                c = s['dedos'][f] if isinstance(s['dedos'], dict) else s['dedos']
                for j in range(3):
                    k = f'{f}{j+1}'
                    sp = (s.get('abrir', 0) * (i - (len(self.fingers) - 1) / 2)) if j == 0 else 0
                    v = acc.setdefault(k, [0, 0]); v[0] += c[j] * amount / total; v[1] += sp * amount / total
            for j in range(3):
                v = acc.setdefault(f'Thumb{j+1}', [0, 0]); v[0] += s['pulgar'][j] * amount / total
                if j == 0: v[1] += s.get('pulgar_abrir', 0) * amount / total
        out = {}
        for k, (curl, sp) in acc.items():
            out[k + side] = (None, E(*self.mirror(side, curl, 0, sp)))
        return out

    def channel(self, ch, val):
        """Devuelve {hueso: (loc|None, quat)} para un canal."""
        cfg = self.cfg; H = cfg['altura']
        if ch == 'cad':
            lx, ly, lz, p, y, r = val
            return {'Hips': (self.loc_local('Hips', (lx * H, -ly * H, lz * H)), E(p, y, r))}
        if ch in ('col', 'pec', 'cue', 'cab'):
            return {{'col': 'Spine', 'pec': 'Chest', 'cue': 'Neck', 'cab': 'Head'}[ch]: (None, E(*val))}
        part, side = ch.split('.') if '.' in ch else (ch, None)
        side = '.' + side if side else None
        if part == 'hom':
            return {'Shoulder' + side: (None, E(*self.mirror(side, val[0], 0, val[1])))}
        if part == 'bra':
            return {'UpperArm' + side: (None, E(*self.mirror(side, val[0], val[2], val[1])))}
        if part == 'ant':
            return {'Forearm' + side: (None, E(*self.mirror(side, val[0], val[1], 0)))}
        if part == 'mun':
            return {'Hand' + side: (None, E(*self.mirror(side, val[1], val[2], -val[0])))}  # X = desvío, Z = flexión (palma)
        if part == 'mano':
            return self.hand_shape(side, val)
        if part == 'pie':
            x, fy, z, pitch, yaw, roll, talon, dedos = val
            sx = 1 if side == '.L' else -1
            ctrl = 'CTRL_Pie' + side
            # giros en ejes de armadura: punta (X), giro (Z), alabeo (Y); reflejados para R
            qa = E(0, 0, sx * yaw) @ E(0, -sx * roll, 0) @ E(-pitch, 0, 0)
            return {ctrl: (self.loc_local(ctrl, (sx * x * H, -fy * H, z * H)), self.arm_delta(ctrl, qa)),
                    'CTRL_PieBola' + side: (None, E(talon, 0, 0)),
                    'CTRL_Dedos' + side: (None, E(dedos, 0, 0))}
        if part == 'mand':  # mandíbula (abrir +, desvío)
            return {'Mandibula': (None, E(val[0], 0, val[1]))}
        if part in ('panza', 'panzab'):  # barriga que se hincha: (escala, caída); empuja más hacia delante
            s, caida = val
            return {('Panza' if part == 'panza' else 'PanzaBaja'): (None, E(caida, 0, 0), (s, 1 + (s - 1) * 1.3, s))}
        if part == 'velo':  # el velo ondea: (atrás +, a su izquierda +), repartido por los tramos de cada cadena
            atras, lado = val; out = {}
            for sk in self.skirts:
                for i, fr in enumerate((0.4, 0.25, 0.2, 0.15)):
                    bn = f'{sk}.{i+1}'
                    if bn in self.names: out[bn] = (None, self.arm_delta(bn, E(atras * fr, 0, lado * fr)))
            return out
        if part == 'cola':
            lift, wag = val
            out = {}
            for b, k in zip(self.tail, (0.45, 0.33, 0.22)):
                out[b] = (None, E(lift * k, 0, wag * k))
            return out
        raise KeyError(ch)

# ------------------------------------------------------------- clip
class Clip:
    def __init__(self, name, length, loop=False):
        self.name, self.length, self.loop = name, length, loop
        self.keys = {}      # canal -> [(frame, valor, interp)]
        self.lags = {}

    def key(self, ch, frame, val, interp='BEZIER'):
        self.keys.setdefault(ch, []).append((frame, val, interp))

    def poses(self, base, seq, mira=None):
        """seq: [(frame, {canal: valor}), ...]; cada pose se mezcla sobre la anterior (y la base).
        mira=(giro, inclinación): la cabeza compensa el tronco para seguir mirando al rival
        (una pose puede fijar '_mira' propio o None para soltar la cabeza)."""
        cur = dict(base)
        for frame, pose in seq:
            pose = dict(pose)
            interp = pose.pop('_interp', 'BEZIER')
            look = pose.pop('_mira', mira)
            cur = {**cur, **pose}
            if look is not None and 'cab' not in pose:
                yaw = sum(cur[k][i] for k, i in (('cad', 4), ('col', 1), ('pec', 1), ('cue', 1)) if k in cur)
                pit = sum(cur[k][i] for k, i in (('cad', 3), ('col', 0), ('pec', 0), ('cue', 0)) if k in cur)
                cur['cab'] = (max(-35, min(35, 0.75 * (look[1] - pit))), max(-60, min(60, look[0] - yaw)), cur.get('cab', (0, 0, 0))[2])
            for ch, v in cur.items():
                self.key(ch, frame, v, interp)
        return cur

# ------------------------------------------------------------- escritura de acciones
def fcurves_of(action):
    out = []
    for layer in action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags: out.extend(cb.fcurves)
    return out

def _twist_a_mano(clip):
    """La mitad de la pronación pedida al antebrazo pasa a la mano: el driver de GiroAntebrazo la reparte por el antebrazo
    y el codo se retuerce la mitad. La otra mitad se queda en el antebrazo para que las mangas acampanadas conserven
    su orientación (con toda la torsión en la mano los puños de las mangas chocaban entre sí)."""
    def at(keys, f):
        ks = sorted(keys, key=lambda k: k[0])
        if f <= ks[0][0]: return ks[0][1]
        for (f0, v0, _), (f1, v1, _) in zip(ks, ks[1:]):
            if f0 <= f <= f1:
                t = (f - f0) / max(f1 - f0, 1e-9); return tuple(a + (b - a) * t for a, b in zip(v0, v1))
        return ks[-1][1]
    for s in ('.L', '.R'):
        ak = clip.keys.get('ant' + s); mk = clip.keys.get('mun' + s)
        if not ak or not any(abs(v[1]) > 1e-6 for _, v, _ in ak): continue
        mk = mk or [(ak[0][0], (0, 0, 0), 'BEZIER')]
        interp = {f: i for f, _, i in ak + mk}
        frames = sorted({f for f, _, _ in ak} | {f for f, _, _ in mk})
        clip.keys['mun' + s] = [(f, tuple(m + d for m, d in zip(at(mk, f), (0, 0, 0.5 * at(ak, f)[1]))), interp.get(f, 'BEZIER')) for f in frames]
        clip.keys['ant' + s] = [(f, (v[0], 0.5 * v[1]), i) for f, v, i in ak]
    clip.lags['mun.L'] = clip.lags.get('ant.L', clip.lags.get('mun.L', 0)); clip.lags['mun.R'] = clip.lags.get('ant.R', clip.lags.get('mun.R', 0))

# Fluidez: los dedos no se mueven en bloque (el índice guía, el meñique y las falanges distales llegan después)
DEDO_RETRASO = {'Thumb': -0.5, 'Index': 0.0, 'Middle': 0.6, 'Ring': 1.2, 'Little': 1.8}
FALANGE_RETRASO = {'1': 0.0, '2': 0.4, '3': 0.8}
# tronco, cabeza, hombros, cola y dedos pasan a través de las poses (tangentes continuas);
# brazos y pies conservan tangentes con tope para no pasarse de la pose (colisiones y apoyo)
CANALES_FLUIDOS = ('cad', 'col', 'pec', 'cue', 'cab', 'cola', 'hom.L', 'hom.R', 'mano.L', 'mano.R')

def build(rig: Rig, clip: Clip):
    _twist_a_mano(clip)
    ob = rig.ob
    act = bpy.data.actions.new(clip.name)
    ad = ob.animation_data or ob.animation_data_create()
    ad.action = act
    if act.slots: ad.action_slot = act.slots[0]
    for b in rig.pb: b.matrix_basis.identity()
    prev_q = {}
    interp_at = {}
    handle = {}
    C = clip.length
    for ch, keys in clip.keys.items():
        lag = clip.lags.get(ch, 0)
        # quitar duplicados de fotograma (el último manda); en bucles, el fotograma C+1 equivale al 1
        dedup = {}
        for frame, val, interp in keys:
            f = frame + lag
            f = (f - 1) % C + 1 if clip.loop else min(max(f, 1), C + 1)
            dedup[f] = (f, val, interp)
        items = sorted(dedup.values(), key=lambda k: k[0])
        if clip.loop:  # copias desplazadas ±C: curva periódica exacta dentro de [1, C+1] sin modificador Cycles
            items = [(f + k * C, v, i) for k in (-1, 0, 1) for f, v, i in items]
        f_ultimo = items[-1][0]
        for f, val, interp in items:
            for bone, tr in rig.channel(ch, val).items():
                loc, q = tr[0], tr[1]
                fb = f
                if ch.startswith('mano'):  # cascada de dedos
                    retraso = DEDO_RETRASO.get(bone[:-3], 0) + FALANGE_RETRASO.get(bone[-3], 0)
                    if not clip.loop:   # al final del clip el retraso se acorta para todas las claves del dedo: si se recortara solo
                        retraso = min(retraso, max(0.0, C + 1 - f_ultimo))   # la última, dos claves quedarían juntas y el dedo saltaría
                    fb = f + retraso
                    if not clip.loop: fb = min(max(fb, 1), C + 1)
                pbn = rig.pb[bone]
                pq = prev_q.get(bone)
                if pq is not None and pq.dot(q) < 0: q = -q
                prev_q[bone] = q
                pbn.rotation_quaternion = q
                pbn.keyframe_insert('rotation_quaternion', frame=fb, group=bone)
                if loc is not None:
                    pbn.location = loc
                    pbn.keyframe_insert('location', frame=fb, group=bone)
                if len(tr) > 2:
                    pbn.scale = tr[2]
                    pbn.keyframe_insert('scale', frame=fb, group=bone)
                interp_at[(bone, round(fb, 3))] = interp
                handle[bone] = 'AUTO' if ch in CANALES_FLUIDOS else 'AUTO_CLAMPED'
    for fc in fcurves_of(act):
        bone = fc.data_path.split('"')[1]
        for kp in fc.keyframe_points:
            it = interp_at.get((bone, round(kp.co.x, 3)), 'BEZIER')
            kp.interpolation = it
            kp.handle_left_type = kp.handle_right_type = handle.get(bone, 'AUTO_CLAMPED')
        fc.update()
    act.use_frame_range = True
    act.frame_start, act.frame_end = 1, clip.length + 1
    act.use_cyclic = clip.loop
    return act

# ------------------------------------------------------------- simulación secundaria (resortes)
GRAVEDAD = {'faldon': (0.0, 0.55, 0.75, 0.75)}  # por segmento: cuánto cuelga cada tramo hacia su dirección de reposo
def simulate_secondary(rig: Rig, clip: Clip, act, sc, col=None):
    """col: {'faldon': [(hueso, radio)], 'cola': [...], 'suelo': {'faldon': z, 'cola': z}} para que ropa y cola no atraviesen piernas ni suelo."""
    pb = rig.pb
    chains = []
    for s in rig.skirts: chains.append(('faldon', [s + f'.{i}' for i in range(1, 6) if s + f'.{i}' in rig.names]))
    if rig.tail: chains.append(('cola', rig.tail))
    for b in rig.ears: chains.append(('oreja', [b]))
    for b in rig.hair: chains.append(('pelo', [b]))
    for kind, lst in rig.cfg.get('cadenas', {}).items():  # cadenas propias del personaje (cadena, cabos, barriga...)
        for bones in lst: chains.append((kind, [b for b in bones if b in rig.names]))
    if not chains: return
    gravedad = {**GRAVEDAD, **rig.cfg.get('gravedad', {})}
    piernas = 'Thigh.L' in rig.names
    L = clip.length
    frames = list(range(1, L + 2))
    seq = frames[:-1] * 3 if clip.loop else [1] * 6 + frames  # calentar el estado
    rest = rig.rest
    def rel(b):
        return rest[pb[b].parent.name].inverted() @ rest[b]
    # objetivos (lo animado a mano) por fotograma
    targets, hips, thighs, mats, parents = {}, {}, {}, {}, {}
    col = col or {}
    col_bones = {b for k, v in col.items() if k not in ('suelo', 'muestras') for b, _ in v}
    for f in frames:
        sc.frame_set(f)
        for b in col_bones: mats[(b, f)] = pb[b].matrix.copy()
        for _, bones in chains:
            for b in bones: targets[(b, f)] = pb[b].rotation_quaternion.copy()
        hips[f] = pb['Hips'].matrix.copy()
        for _, bones in chains: parents[(bones[0], f)] = pb[bones[0]].parent.matrix.copy()
        for s in (('.L', '.R') if piernas else ()):  # giro del muslo respecto a la cadera (lo resuelve el IK, no matrix_basis)
            rel_rest = rest['Hips'].inverted() @ rest['Thigh' + s]
            rel_pose = hips[f].inverted() @ pb['Thigh' + s].matrix
            thighs[(s, f)] = (rel_rest.inverted() @ rel_pose).to_quaternion()
    params = rig.cfg['resortes']
    state = {}
    dt = 1 / sc.render.fps; sub = 6
    result = {}
    hipj = {s: Vector(rest['Thigh' + s].translation) for s in ('.L', '.R') if piernas}
    knee = {s: Vector(rest['Shin' + s].translation) for s in ('.L', '.R') if piernas}
    # radio efectivo por tramo: nunca mayor que la holgura que ya había en reposo (si no, la tela se abre en campana)
    SAMPLES = (0.25, 0.5, 0.75, 1.0)
    muestras = col.get('muestras', {})
    def seg_d(x, a, b):
        ab = b - a; t = max(0.0, min(1.0, (x - a).dot(ab) / max(ab.dot(ab), 1e-12))); return (x - (a + ab * t)).length
    rad_eff = {}
    for kind, bones in chains:
        for b in bones:
            h0 = rest[b].translation; t0 = rest[b] @ Vector((0, pb[b].bone.length, 0))
            for cb_, r_ in col.get(kind, []):
                a0 = rest[cb_].translation; b0 = rest[cb_] @ Vector((0, pb[cb_].bone.length, 0))
                for s_ in SAMPLES:
                    rad_eff[(b, cb_, s_)] = min(r_, max(seg_d(h0 + (t0 - h0) * s_, a0, b0) - 0.004, 0.0))
    for f in seq:
        for kind, bones in chains:
            parent_m = parents[(bones[0], f)]
            for i, b in enumerate(bones):
                k, c = params[kind][min(i, len(params[kind]) - 1)]
                tq = targets[(b, f)]
                if kind == 'faldon' and i == 0 and piernas:
                    ang = rig.skirt_ang[b.rsplit('.', 1)[0]]
                    out = Vector((math.sin(ang), -math.cos(ang), 0))
                    acc = Quaternion()
                    for s, sg in (('.L', 1), ('.R', -1)):
                        rq = rest['Thigh' + s].to_quaternion()
                        D = rq @ thighs[(s, f)] @ rq.inverted()
                        disp = D @ (knee[s] - hipj[s]) - (knee[s] - hipj[s])
                        disp.z = 0
                        prox = min(max(0.5 + 0.5 * math.sin(ang) * sg, 0.15), 1.0)
                        push = disp.length > 1e-5 and disp.normalized().dot(out) > 0
                        w = prox * (0.6 if push else 0.2)  # la colisión de superficie hace el resto: sin tablas rígidas
                        acc = Quaternion().slerp(D, w) @ acc
                    rb = rest[b].to_quaternion()
                    tq = rb.inverted() @ acc @ rb @ tq
                base_m = parent_m @ rel(b)
                head = base_m.translation.copy()
                length = pb[b].bone.length
                tgt_tip = (base_m @ tq.to_matrix().to_4x4()) @ Vector((0, length, 0))
                g = gravedad.get(kind, (0,) * 4)[min(i, len(gravedad.get(kind, (0,))) - 1)]
                if g > 0:  # la tela cuelga hacia su dirección de reposo en el mundo: drapea en lugar de girar rígida
                    hang = (rest[b].to_3x3() @ Vector((0, 1, 0))).normalized()
                    rig_dir = (tgt_tip - head).normalized()
                    tgt_tip = head + rig_dir.slerp(hang, g) * length
                st = state.setdefault(b, [tgt_tip.copy(), Vector()])
                p, v = st
                segs = []
                for cb_, r_ in col.get(kind, []):
                    m_ = mats[(cb_, f)]; segs.append((m_.translation.copy(), m_ @ Vector((0, pb[cb_].bone.length, 0)), cb_))
                zmin = col.get('suelo', {}).get(kind)
                lim = rig.cfg.get('limite', {}).get(kind)
                amax = math.radians(lim[min(i, len(lim) - 1)]) if lim else None
                ty0 = tq @ Vector((0, 1, 0)); B3 = base_m.to_3x3(); B3i = B3.inverted()
                for _ in range(sub):
                    a = (tgt_tip - p) * k - v * c
                    v = v + a * (dt / sub); p = p + v * (dt / sub)
                    p = head + (p - head).normalized() * length
                    if amax is not None:  # giro máximo respecto al padre (eslabones enlazados), antes de suelo y choques
                        d_l = B3i @ (p - head); ang = ty0.angle(d_l, 0.0)
                        if ang > amax:
                            p = head + (B3 @ ty0.slerp(d_l.normalized(), amax / ang)).normalized() * length; v = v * 0.5
                    if segs or zmin is not None:
                        p0 = p.copy()
                        for s_ in SAMPLES:  # también el tramo medio: la rodilla empuja el faldón
                            x = head + (p - head) * s_
                            x2 = colision.empujar_fuera(x, [(a_, b_, rad_eff[(b, c_, s_)]) for a_, b_, c_ in segs])
                            if zmin is not None and x2.z < zmin: x2.z = zmin
                            if (x2 - x).length > 1e-6:
                                p = p + (x2 - x) / s_  # palanca: mover la punta para que ese tramo salga
                                p = head + (p - head).normalized() * length
                        for _rep in range(2):  # puntos reales de la superficie de la tela contra las piernas
                            moved = False
                            for local, s_frac, caps in muestras.get(b, ()):
                                d_l = base_m.to_3x3().inverted() @ (p - head)
                                q_ = (tq @ Vector((0, 1, 0))).rotation_difference(d_l.normalized()) @ tq
                                x = (base_m @ q_.to_matrix().to_4x4()) @ local
                                for cb_, r_ in caps:
                                    m_ = mats[(cb_, f)]; a_ = m_.translation; b_ = m_ @ Vector((0, pb[cb_].bone.length, 0))
                                    ab = b_ - a_; tt = max(0.0, min(1.0, (x - a_).dot(ab) / max(ab.dot(ab), 1e-12)))
                                    dv = x - (a_ + ab * tt); dist = dv.length
                                    if dist < r_ and dist > 1e-9:
                                        p = p + dv.normalized() * ((r_ - dist) / s_frac); moved = True
                                        p = head + (p - head).normalized() * length
                            if not moved: break
                        if zmin is not None:  # el suelo manda al final: nada queda por debajo
                            for s_ in SAMPLES:
                                x = head + (p - head) * s_
                                if x.z < zmin:
                                    p = p + Vector((0, 0, zmin - x.z)) / s_; p = head + (p - head).normalized() * length
                        if (p - p0).length > 1e-6: v = v * 0.4
                st[0], st[1] = p, v
                d_local = base_m.to_3x3().inverted() @ (p - head)
                ty = tq @ Vector((0, 1, 0))
                q = ty.rotation_difference(d_local.normalized()) @ tq
                result[(b, f)] = q
                parent_m = base_m @ q.to_matrix().to_4x4()
    # reescribir claves densas de esos huesos
    bones_all = [b for _, bs in chains for b in bs]
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in list(cb.fcurves):
                    if fc.data_path.split('"')[1] in bones_all and fc.data_path.endswith('rotation_quaternion'): cb.fcurves.remove(fc)
    for b in bones_all:
        prev = None
        for f in frames:
            q = result[(b, frames[0] if clip.loop and f == frames[-1] else f)]
            if prev is not None and prev.dot(q) < 0: q = -q
            prev = q
            pb[b].rotation_quaternion = q
            pb[b].keyframe_insert('rotation_quaternion', frame=f, group=b)
