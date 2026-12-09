# Clips V4 de Midnight Ash: poses clave por personaje.
import math
from anim_lib import Clip
from personajes import CFG, pie0

def add(a, b): return tuple(x + y for x, y in zip(a, b))

# ------------------------------------------------------------- guardias de combate
def guardia(tag):
    b = dict(CFG[tag]['base'])
    if tag == 'Elfo':
        return {**b,
                'cad': (0.004, 0, -0.018, 3, -16, 0), 'col': (2, 6, 0), 'pec': (-2, 7, 0), 'cue': (1, 2, 0), 'cab': (0, 3, 0),
                'pie.L': pie0(x=-0.005, y=0.045, yaw=4), 'pie.R': pie0(x=0.012, y=-0.04, yaw=28),
                'bra.L': (40, -14, 0), 'ant.L': (78, -30), 'mun.L': (-18, 0, 0), 'mano.L': {'conjuro': 1},
                'bra.R': (16, -12, 0), 'ant.R': (52, -20), 'mun.R': (-6, 6, 0),  # la mano no roza el abrigo 'mano.R': {'conjuro': 0.5, 'relajada': 0.5},
                'hom.L': (4, 0), 'hom.R': (0, -2)}
    return {**b,
            'cad': (0, -0.01, -0.05, 14, -10, 0), 'col': (8, 4, 0), 'pec': (6, 6, 0), 'cue': (-12, 0, 0), 'cab': (-12, 0, 0),
            'pie.L': pie0(x=0.015, y=0.04, yaw=6), 'pie.R': pie0(x=0.02, y=-0.035, yaw=18, t=6),
            'bra.L': (42, -6, 0), 'ant.L': (72, 0), 'mun.L': (-12, 0, 0), 'mano.L': {'garra': 1},
            'bra.R': (30, -12, 0), 'ant.R': (62, 0), 'mun.R': (-6, 0, 0), 'mano.R': {'garra': 1},
            'hom.L': (10, 4), 'hom.R': (8, 2), 'cola': (10, 0)}

def lags_std(clip, arms=2, head=2, chest=1, hands=1):
    for s in ('.L', '.R'):
        clip.lags.update({'bra' + s: arms, 'ant' + s: arms + 1, 'mun' + s: arms + 1, 'mano' + s: hands, 'hom' + s: max(arms - 1, 0)})
    clip.lags.update({'col': chest * 0.5, 'pec': chest, 'cue': head, 'cab': head + 1, 'cola': 2})  # el tronco ondula de abajo arriba

# ------------------------------------------------------------- guardia (reposo de combate)
def clip_guardia(tag):
    c = Clip(f'{tag}_Guardia', 48, loop=True)
    G = guardia(tag); big = 1.0 if tag == 'Elfo' else 1.6
    seq = []
    for f, ph in ((1, 0), (13, 0.25), (25, 0.5), (37, 0.75), (49, 1.0)):
        br = math.sin(ph * 2 * math.pi)        # respiración
        sw = math.sin(ph * 2 * math.pi + 1.2)  # balanceo de peso, desfasado
        p = {'cad': add(G['cad'], (0.004 * sw, 0, -0.004 * big * (1 - br) / 2, 0.6 * br, 1.5 * sw, 0.8 * sw)),
             'pec': add(G['pec'], (-1.4 * big * br, -1.2 * sw, 0)),
             'cab': add(G['cab'], (0.8 * br, 2.0 * math.sin(ph * 2 * math.pi + 2.2), 0)),
             'hom.L': add(G['hom.L'], (0, 1.6 * big * br)), 'hom.R': add(G['hom.R'], (0, 1.6 * big * br)),
             'ant.L': add(G['ant.L'], (3 * sw, 0)), 'ant.R': add(G['ant.R'], (-3 * sw, 0)),
             'mun.L': add(G['mun.L'], (4 * br, 0, 0)), 'mun.R': add(G['mun.R'], (-3 * br, 0, 0))}
        if tag == 'Elfo':
            p['mano.L'] = {'conjuro': 0.75 + 0.25 * br, 'relajada': 0.25 - 0.25 * br + 1e-3}
            p['mano.R'] = {'conjuro': 0.5 + 0.2 * sw, 'relajada': 0.5 - 0.2 * sw}  # los dedos respiran a otro ritmo
        else:
            p['cola'] = add(G['cola'], (2 * br, 9 * sw))
            p['mano.L'] = {'garra': 1, 'puño': 0.12 + 0.12 * br}; p['mano.R'] = {'garra': 1, 'puño': 0.12 - 0.1 * sw}  # garras tensas que laten
        seq.append((f, p))
    c.poses(G, seq)
    lags_std(c, arms=3, head=3)
    return c

# ------------------------------------------------------------- locomoción
def gait(tag, name, C, speed, direction, stance=0.6, lift=0.035, run=False, back=False):
    """Ciclo en el sitio. direction: (dx, dy) en el plano (dy + = adelante). speed en m/s."""
    cfg = CFG[tag]; H = cfg['altura']; elf = tag == 'Elfo'
    c = Clip(f'{tag}_{name}', C, loop=True)
    S = speed * C / 30 / H                      # avance por ciclo (en alturas)
    stance = round(stance * C) / C              # el despegue cae en un fotograma exacto
    dx, dy = direction
    lateral = abs(dx) > 0
    B = dict(cfg['base'])
    if lateral: B = guardia(tag)
    half = C // 2
    for side, off in (('.L', 0), ('.R', half)):
        base = B['pie' + side]
        bx = base[0] + (0.012 if lateral and elf else 0)
        sgn = 1 if side == '.L' else -1        # el valor x es "hacia fuera"
        def at(u, along, z=0.0, p=0.0, t=0.0, d=0.0, interp='BEZIER'):
            u = round(u * C) / C  # fase del fotograma real
            if interp == 'LINEAR' or abs(u - stance) < 1e-9:  # en apoyo la posición sale de la fase real: velocidad constante
                along = (-1 if back else 1) * (0.5 * stance * S - u * S)
            f = 1 + ((round(off + u * C)) % C)
            ax = dx * along * sgn; ay = along if back else dy * along  # en retroceso along ya es absoluto
            v = (bx + ax, base[1] + ay, z, p, base[4], base[5], t, d)
            c.key('pie' + side, f, v, interp)
            if f == 1: c.key('pie' + side, C + 1, v, interp)
        if run:
            at(0.00, +0.5 * stance * S, p=6, interp='LINEAR')
            at(stance / 2, 0.0, p=0, interp='LINEAR')
            at(stance, -0.5 * stance * S, t=42)
            kz = 0.03 if elf else 0.065  # con abrigo largo el elfo recoge menos la pierna
            at(0.52, -0.36 * S, z=kz, p=-16 if elf else -22, t=22)
            at(0.72, +0.10 * S, z=0.05 if elf else 0.10, p=-12, t=10)
            at(0.90, +0.26 * S, z=0.035, p=6)
        elif back:  # retroceso: apoya la punta primero, sale levantando la punta
            at(0.00, -0.5 * stance * S, t=18, interp='LINEAR')
            at(0.10, -0.5 * stance * S + 0.10 * S, t=0, interp='LINEAR')
            at(0.45, -0.5 * stance * S + 0.45 * S, interp='LINEAR')
            at(stance, +0.5 * stance * S, p=12)
            at(0.72, +0.12 * S, z=lift * 0.9, p=4, t=8)
            at(0.86, -0.15 * S, z=lift, p=-6, t=14)
            at(0.95, -0.27 * S, z=lift * 0.35, t=18)
        elif lateral:
            at(0.00, +0.5 * stance * S, interp='LINEAR')
            at(0.50 * stance, 0.0, interp='LINEAR')
            at(stance, -0.5 * stance * S, t=14)
            at(0.78, 0.0, z=lift, t=6)
            at(0.93, +0.42 * stance * S, z=lift * 0.3)
        else:
            at(0.00, +0.5 * stance * S, p=16, interp='LINEAR')
            at(0.08, +0.5 * stance * S - 0.08 * S, interp='LINEAR')
            at(0.32, +0.5 * stance * S - 0.32 * S, interp='LINEAR')
            at(0.46, +0.5 * stance * S - 0.46 * S, t=12, interp='LINEAR')
            at(stance, -0.5 * stance * S, t=40)
            at(0.70, -0.20 * S, z=lift, p=-16, t=16)
            at(0.82, +0.04 * S, z=lift * 0.9, p=-3)
            at(0.94, +0.27 * S, z=lift * 0.3, p=14)
    # cuerpo: claves en contacto, recepción, paso y subida de cada medio ciclo
    P = guardia(tag) if lateral else B
    amp = dict(bob=0.010 if elf else 0.014, sway=0.010 if elf else 0.016, yaw=6 if elf else 7, roll=3.5 if elf else 5,
               arm=14 if elf else 16, lean=3 if elf else 8)
    if run: amp.update(bob=0.02 if elf else 0.022, yaw=8 if elf else 10, roll=4, arm=30 if elf else 40, lean=10 if elf else 18)
    if back: amp.update(arm=8, yaw=4, lean=-2)
    if lateral: amp.update(arm=3, yaw=2, roll=2, lean=0)
    keys_u = (0.0, 0.08, 0.25, 0.38, 0.5, 0.58, 0.75, 0.88) if not run else (0.0, 0.1, 0.25, 0.4, 0.5, 0.6, 0.75, 0.9)
    zcurve = {0.0: -0.4, 0.08: -1.0, 0.25: 0.15, 0.38: 0.35} if not run else {0.0: -0.5, 0.1: -1.0, 0.25: 0.2, 0.4: 0.5}
    seq = []
    for u in keys_u:
        hu = u % 0.5; s = 1 if u < 0.5 else -1          # s = +1 cuando apoya el pie izquierdo
        ph = 2 * math.pi * u
        z = amp['bob'] * zcurve[round(hu, 2)]
        x = amp['sway'] * math.sin(ph) * (0.3 if run else 1.0)
        yaw = -amp['yaw'] * math.cos(ph) * (dy if not lateral else 0.3)
        roll = amp['roll'] * math.sin(ph)
        if lateral: x += 0.0
        cad = add(P['cad'], (x, 0, z - (0.02 if run else (0.006 if elf else 0)), amp['lean'] * 0.5 + (1.5 if hu == 0.08 else 0), yaw, roll))  # la cadera baja un poco: la pierna alcanza el apoyo sin estirarse del todo
        arm_ph = math.cos(ph) * (dy if not lateral else 1)
        pose = {'cad': cad,
                'col': add(P['col'], (amp['lean'] * 0.5, -yaw * 0.4, -roll * 0.5)),
                'pec': add(P['pec'], (0, -yaw * 0.9, -roll * 0.3)),
                'cab': add(P['cab'], (-z * 120, yaw * 0.4, roll * 0.3)),
                'bra.L': add(P['bra.L'], (-amp['arm'] * arm_ph, 7 * max(0, arm_ph), 0)),  # al ir atrás el brazo se separa del cuerpo
                'bra.R': add(P['bra.R'], (amp['arm'] * arm_ph, 7 * max(0, -arm_ph), 0)),
                'ant.L': add(P['ant.L'], (max(0, -arm_ph) * amp['arm'] * 0.8, 0)),
                'ant.R': add(P['ant.R'], (max(0, arm_ph) * amp['arm'] * 0.8, 0)),
                'hom.L': add(P['hom.L'], (-3 * arm_ph * (2 if not elf else 1), 0)),
                'hom.R': add(P['hom.R'], (3 * arm_ph * (2 if not elf else 1), 0)),
                # la muñeca se deja arrastrar por el braceo y los dedos se aflojan al ir adelante
                'mun.L': add(P['mun.L'], (0, 6 * arm_ph, 0)), 'mun.R': add(P['mun.R'], (0, -6 * arm_ph, 0))}
        if not run and not lateral:
            pose['mano.L'] = {**P['mano.L'], 'abierta': 0.3 * max(0.0, -arm_ph) + 1e-3}
            pose['mano.R'] = {**P['mano.R'], 'abierta': 0.3 * max(0.0, arm_ph) + 1e-3}
        if run:
            for sd in ('.L', '.R'):
                pose['ant' + sd] = add(pose['ant' + sd], (60, 0))
                pose['bra' + sd] = add(pose['bra' + sd], (2, 16 if elf else 6, 0))  # codos algo abiertos: no rozan el tronco
                pose['mano' + sd] = {'puño': 0.5, 'relajada': 0.5} if elf else {'garra': 1}
        if 'cola' in P:
            pose['cola'] = add(P['cola'], (2 * math.cos(2 * ph), -9 * math.sin(ph)))
        f = 1 + round(u * C)
        seq.append((f, pose))
    seq.append((C + 1, dict(seq[0][1])))
    for f, p in seq:
        for ch, v in p.items(): c.key(ch, f, v)
    for ch in ('cue', 'mun.L', 'mun.R', 'mano.L', 'mano.R'):
        if ch in P and ch not in seq[0][1]:
            c.key(ch, 1, P[ch]); c.key(ch, C + 1, P[ch])
    lags_std(c, arms=2, head=1, chest=1)
    return c

def clip_avance(tag): return gait(tag, 'Avance', 32, 0.95 if tag == 'Elfo' else 1.05, (0, 1))
def clip_carrera(tag): return gait(tag, 'Carrera', 20, 2.0 if tag == 'Elfo' else 2.8, (0, 1), stance=0.38, run=True)
def clip_retroceso(tag): return gait(tag, 'Retroceso', 32, 0.6 if tag == 'Elfo' else 0.7, (0, -1), back=True, lift=0.03)
def clip_lateral(tag): return gait(tag, 'PasoLateral', 24, 0.42 if tag == 'Elfo' else 0.7, (1, 0), stance=0.55, lift=0.03)


