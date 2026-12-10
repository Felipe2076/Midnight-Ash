# Clips de los enemigos de Midnight Ash: poses clave según la personalidad de cada uno.
# Necrófago: un cadáver hinchado, hambriento y sin mente. Cojea porque arrastra el grillete del tobillo izquierdo,
# la cabeza le cuelga ladeada con la mandíbula floja y la barriga rebota a cada paso. Cuando ve al jugador grita,
# corre a trompicones y se hincha hasta reventar.
import math
from anim_lib import Clip
from personajes import pie0
from enemigos_cfg import CFG

def add(a, b): return tuple(x + y for x, y in zip(a, b))
def both(d, **kw):
    out = dict(d)
    for k, v in kw.items(): out[k + '.L'] = v; out[k + '.R'] = v
    return out
def temblor(i, amp, fase=0.0):
    """Ruido determinista para temblores (distinto en cada canal por la fase)."""
    return amp * (math.sin(i * 2.7 + fase) * 0.6 + math.sin(i * 5.3 + fase * 1.7) * 0.4)

def lags(c, arms=3, head=3, chest=1, hands=2, jaw=2):
    for s in ('.L', '.R'):
        c.lags.update({'bra' + s: arms, 'ant' + s: arms + 2, 'mun' + s: arms + 3, 'mano' + s: hands, 'hom' + s: max(arms - 1, 0)})
    c.lags.update({'col': chest * 0.5, 'pec': chest, 'cue': head, 'cab': head + 1, 'mand': head + jaw})

N = CFG['Necrofago']; H = N['altura']; BN = N['base']

# ------------------------------------------------------------- locomoción con cojera
def pie_ciclo(c, side, C, S, off, st, swing, base, strike_p=12, toeoff_t=34):
    """Un pie en un ciclo en el sitio. off: fase del apoyo del talón; st: fracción de apoyo; S: zancada (alturas).
    En apoyo el control se mueve hacia atrás a velocidad constante (no patina). swing: [(u, frac_avance, z, p, t, dx)]."""
    st = round(st * C) / C; off = round(off * C) / C  # despegue y apoyo en fotogramas exactos: velocidad constante
    R = st * S
    def key(u, along, z=0.0, p=0.0, t=0.0, dx=0.0, interp='BEZIER'):
        f = 1 + (round(off * C + u * C)) % C
        v = (base[0] + dx, base[1] + along, z, p, base[4], base[5], t, 0)
        c.key('pie' + side, f, v, interp)
        if f == 1: c.key('pie' + side, C + 1, v, interp)
    key(0.0, R / 2, p=strike_p, interp='LINEAR')
    for k in (0.12, 0.45, 0.72):
        u = round(k * st * C) / C
        key(u, R / 2 - u * S, t=toeoff_t * 0.3 if k == 0.72 else 0, interp='LINEAR')
    key(st, -R / 2, t=toeoff_t)
    for u, a, z, p, t, dx in swing:
        key(st + u * (1 - st), -R / 2 + a * R, z, p, t, dx)

def clip_deambular():
    """Cojera lenta: la pierna derecha (sana) apoya mucho, la izquierda (grillete) apoya poco y se arrastra
    rozando el suelo con la punta y abriéndose en arco; la cadera se levanta para que pase y el tronco
    se vuelca sobre la pierna sana. Brazos muertos que se balancean con retraso."""
    C, v = 44, 0.36
    c = Clip('Necrofago_Deambular', C, loop=True)
    S = v * C / 30 / H
    stR, stL, offL = 0.66, 0.52, 0.56
    pie_ciclo(c, '.R', C, S, 0.0, stR, [(0.3, 0.25, 0.022, -10, 18, 0), (0.6, 0.65, 0.03, -2, 4, 0), (0.88, 0.95, 0.01, 10, 0, 0)], BN['pie.R'])
    pie_ciclo(c, '.L', C, S, offL, stL, [(0.18, 0.12, 0.006, -14, 26, 0.012), (0.5, 0.5, 0.009, -10, 22, 0.024),
                                       (0.84, 0.9, 0.008, -2, 8, 0.012), (0.94, 0.97, 0.004, 2, 4, 0.006)], BN['pie.L'], strike_p=4, toeoff_t=26)  # se posa justo al apoyar
    # cuerpo por fases (u en el ciclo): 0 talón der., 0.33 sobre la sana, 0.56 talón izq., 0.62 cae sobre la mala, 0.85 la mala aguanta
    keys = [  # u, bajada(alturas), lx, pitch, yaw, roll de cadera, roll del tronco, mandíbula, panza caída
        (0.00, -0.010, -0.004, 6, 3, -1, 0, 4, 2),
        (0.10, -0.016, -0.008, 7, 1, -2, -1, 6, 3),
        (0.33, +0.004, -0.012, 5, -2, 5, 4, 3, 0),
        (0.50, -0.002, -0.006, 5, -4, 6, 5, 3, 0),
        (0.62, -0.022, +0.004, 8, -3, -3, -2, 6, 4),
        (0.80, -0.012, +0.006, 7, 0, -4, -3, 5, 2),
        (0.92, -0.008, +0.000, 6, 2, -2, -1, 4, 1)]
    seq = []
    for u, z, lx, pit, yaw, roll, troll, mand, caida in keys:
        armR = math.cos(2 * math.pi * (u - 0.56))   # +1: brazo der. adelante (cuando la pierna izq. adelanta)
        armL = -armR
        pose = {'cad': add(BN['cad'], (lx, 0, z, pit - BN['cad'][3], yaw, roll)),
                'col': add(BN['col'], (0, -yaw * 0.4, troll)), 'pec': add(BN['pec'], (z * -60, -yaw * 0.8, troll * 0.6)),
                'cab': add(BN['cab'], (-z * 80, yaw * 0.5, troll * 1.6)),
                'bra.R': add(BN['bra.R'], (14 * armR, 5 * max(0, -armR), 0)), 'bra.L': add(BN['bra.L'], (8 * armL, 4 * max(0, -armL), 0)),
                'ant.R': add(BN['ant.R'], (10 * max(0, armR), 0)), 'ant.L': add(BN['ant.L'], (6 * max(0, armL), 0)),
                'hom.R': add(BN['hom.R'], (3 * armR, 0)), 'hom.L': add(BN['hom.L'], (2 * armL, -2 * (roll > 3))),
                'mun.R': add(BN['mun.R'], (0, 8 * armR, 0)), 'mun.L': add(BN['mun.L'], (0, 6 * armL, 0)),
                'mand': (mand, -2), 'panza': (1.0, caida), 'panzab': (1.0, caida * 0.8)}
        seq.append((1 + round(u * C), pose))
    seq.append((C + 1, seq[0][1]))
    for f, p in seq:
        for ch, val in p.items(): c.key(ch, f, val)
    for ch in ('cue', 'mano.L', 'mano.R'):
        c.key(ch, 1, BN[ch]); c.key(ch, C + 1, BN[ch])
    lags(c, arms=4, head=3, chest=1, jaw=2)
    return c

def clip_carrera():
    """Carrera torpe: zancadas cortas y rápidas con un saltito, el cuerpo echado adelante a punto de caerse,
    los brazos colgando por delante como si fuera a agarrar y la pierna del grillete que sigue cojeando."""
    C, v = 20, 1.45
    c = Clip('Necrofago_CarreraTorpe', C, loop=True)
    S = v * C / 30 / H
    stR, stL, offL = 0.44, 0.36, 0.52
    pie_ciclo(c, '.R', C, S, 0.0, stR, [(0.25, 0.16, 0.026, -14, 16, 0), (0.55, 0.56, 0.03, -6, 8, 0), (0.85, 0.92, 0.014, 8, 0, 0)],
              BN['pie.R'], strike_p=10, toeoff_t=30)
    pie_ciclo(c, '.L', C, S, offL, stL, [(0.25, 0.16, 0.018, -18, 24, 0.02), (0.55, 0.5, 0.024, -10, 12, 0.03), (0.85, 0.9, 0.01, 2, 4, 0.012)],
              BN['pie.L'], strike_p=6, toeoff_t=34)
    # la cadera baja poco (agacharse doblaba rodillas y caderas hasta 90°: la tela de la corva y la ingle se cruzaba)
    keys = [(0.00, -0.016, -0.006, 18, 6, -2, 8, 3), (0.12, -0.024, -0.008, 20, 4, -3, 13, 5), (0.30, -0.004, -0.01, 17, -2, 4, 6, 0),
            (0.52, -0.014, 0.006, 18, -6, 3, 9, 3), (0.62, -0.026, 0.008, 21, -4, -4, 14, 6), (0.82, -0.006, 0.004, 17, 2, -3, 7, 1)]
    seq = []
    for u, z, lx, pit, yaw, roll, mand, caida in keys:
        armR = math.cos(2 * math.pi * (u - 0.52)); armL = -armR
        pose = {'cad': add(BN['cad'], (lx, 0.01, z, pit * 0.15 - BN['cad'][3], yaw, roll)),
                'col': (13, -yaw * 0.5, roll * 0.6), 'pec': (15 + z * -80, -yaw, roll * 0.4), 'cue': (-6, 0, 2),
                'cab': (-8 - z * 100, yaw * 0.4, 8 + roll), 'mand': (mand, 0), 'panza': (1.0, caida * 0.5), 'panzab': (1.0, caida * 0.5),
                'bra.R': (30 + 12 * armR, 18, 0), 'bra.L': (28 + 11 * armL, 16, 0),  # codos abiertos: el brazo no barre el costado
                'ant.R': (34 + 14 * max(0, armR), 0), 'ant.L': (30 + 10 * max(0, armL), 0),
                'hom.R': (6 + 4 * armR, 2), 'hom.L': (4 + 4 * armL, 0),
                'mun.R': (-10, 6 * armR, 0), 'mun.L': (-8, 6 * armL, 0),
                'mano.R': {'garra': 1}, 'mano.L': {'garra': 0.6, 'abierta': 0.4}}
        seq.append((1 + round(u * C), pose))
    seq.append((C + 1, seq[0][1]))
    for f, p in seq:
        for ch, val in p.items(): c.key(ch, f, val)
    lags(c, arms=2, head=2, chest=1, jaw=1)
    return c

# ------------------------------------------------------------- reposo y reacciones
def clip_reposo():
    """De pie sin rumbo: respira pesado con la barriga, se mece sobre la pierna sana, la cabeza cuelga y rueda
    despacio, la mandíbula mastica en el vacío y los dedos de la mano izquierda se crispan."""
    C = 90
    c = Clip('Necrofago_Reposo', C, loop=True)
    seq = []
    for i, u in enumerate((0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0)):
        br = math.sin(2 * math.pi * u * 2)             # dos respiraciones por ciclo
        sw = math.sin(2 * math.pi * u + 0.6)            # balanceo lento
        ro = math.sin(2 * math.pi * u + 2.0)            # la cabeza rueda
        chew = max(0.0, math.sin(2 * math.pi * u * 3 + 0.4))
        pose = {'cad': add(BN['cad'], (0.006 * sw, 0, -0.004 * (1 - br) / 2, 0.8 * br, 2.5 * sw, 1.5 * sw)),
                'col': add(BN['col'], (0.6 * br, -1.2 * sw, -0.8 * sw)), 'pec': add(BN['pec'], (-1.8 * br, -1.5 * sw, 0)),
                'cue': add(BN['cue'], (1.0 * br - 1, 2 * ro, 2 * ro)), 'cab': add(BN['cab'], (2 * math.sin(2 * math.pi * u + 1) - 1, 7 * ro, 7 * math.cos(2 * math.pi * u + 2.0))),
                'mand': (3 + 4 * chew, -2 + 2 * ro), 'panza': (1.0 + 0.035 * (br + 1) / 2, 2 * br), 'panzab': (1.0 + 0.025 * (br + 1) / 2, br),
                'hom.L': add(BN['hom.L'], (0, 2.2 * br)), 'hom.R': add(BN['hom.R'], (0, 2.2 * br)),
                'bra.L': add(BN['bra.L'], (2 * sw, 0, 0)), 'bra.R': add(BN['bra.R'], (-3 * sw, 0, 0)),
                'mano.L': {'colgando': 1, 'garra': 0.35 if i in (3, 6) else 0.0001}, 'mano.R': BN['mano.R']}
        seq.append((1 + round(u * C), pose))
    c.poses(BN, seq)
    lags(c, arms=4, head=4, jaw=2)
    return c

def clip_grito():
    """Te ve: se encoge y traga aire (la barriga se infla), echa la cabeza arriba con la boca abierta del todo
    y los brazos atrás, tiembla el grito un segundo y se lanza hacia delante, listo para correr."""
    C = 40
    c = Clip('Necrofago_Grito', C)
    seq = [(1, {}),
           (7, {'cad': add(BN['cad'], (0, -0.01, -0.012, 2, 0, 0)), 'col': (8, 0, 0), 'pec': (10, 0, 0), 'cue': (3, 0, 0), 'cab': (2, 0, 4),
                'mand': (0, 0), 'panza': (1.06, 0), 'panzab': (1.04, 0), **both({}, bra=(18, 6, 0), ant=(40, 0), mano={'garra': 1}), 'hom.L': (8, 6), 'hom.R': (8, 6)}),
           (12, {'cad': add(BN['cad'], (0, -0.015, 0.012, -12, 0, 0)), 'col': (-10, 0, 0), 'pec': (-18, 0, 0), 'cue': (-6, 0, 0), 'cab': (-10, 0, -4),
                 'mand': (18, 0), 'panza': (1.03, -4), 'panzab': (1.02, -3), **both({}, bra=(-22, 28, 0), ant=(18, 0), mun=(-20, 0, 0), mano={'abierta': 1}),
                 'hom.L': (-6, 10), 'hom.R': (-6, 10), 'pie.L': pie0(x=0.012, y=0.03, yaw=14, t=10), 'pie.R': pie0(y=-0.02, yaw=6, t=8)})]
    for k, f in enumerate(range(14, 31, 2)):  # el grito vibra
        seq.append((f, {'cab': (-10 + temblor(k, 2), temblor(k, 4, 1), -4 + temblor(k, 4, 2)), 'mand': (17 + temblor(k, 2, 3), temblor(k, 2, 4)),
                        'pec': (-18 + temblor(k, 1.5, 5), 0, temblor(k, 1.5, 6)), 'bra.L': (-22, 28 + temblor(k, 3, 7), 0), 'bra.R': (-22, 28 + temblor(k, 3, 8), 0)}))
    seq += [(35, {'cad': add(BN['cad'], (0, 0.02, -0.04, 14, 0, 0)), 'col': (8, 0, 0), 'pec': (10, 0, 0), 'cue': (-4, 0, 2), 'cab': (-8, 0, 8),
                  'mand': (10, 0), 'panza': (1.0, 3), 'panzab': (1.0, 3), **both({}, bra=(36, 12, 0), ant=(34, 0), mun=(-10, 0, 0)),
                  'mano.R': {'garra': 1}, 'mano.L': {'garra': 0.6, 'abierta': 0.4}, 'hom.L': (5, 1), 'hom.R': (6, 2),
                  'pie.L': BN['pie.L'], 'pie.R': BN['pie.R']}),
            (41, {})]
    c.poses(BN, seq)
    lags(c, arms=2, head=2, jaw=1)
    return c

def mecha_poses(C):
    """La mecha: planta los pies, se hincha a sacudidas, la piel tiembla, abre los brazos y echa la cabeza atrás."""
    seq = [(1, {})]
    for k, f in enumerate(range(4, C + 1, 3)):
        a = (f - 1) / (C - 1)                     # 0 → 1 a lo largo de la mecha
        sw = 1.0 + 0.36 * a ** 1.3 + temblor(k, 0.012 + 0.02 * a, 9)
        tr = 0.5 + 2.5 * a                        # el temblor crece
        seq.append((f, {'cad': add(BN['cad'], (temblor(k, 0.002 * tr), -0.008 * a, 0.01 * a + temblor(k, 0.002 * tr, 1), -BN['cad'][3] * a - 3 * a, temblor(k, tr, 2), temblor(k, tr, 3))),
                        'col': (4 - 12 * a, temblor(k, tr, 4), temblor(k, tr * 0.6, 5)), 'pec': (6 - 22 * a, 0, temblor(k, tr * 0.6, 6)),
                        'cue': (0 - 6 * a, 0, 4 - 4 * a), 'cab': (2 - 12 * a + temblor(k, tr * 0.5, 7), temblor(k, 2 * tr, 8), 12 - 14 * a),
                        'mand': (4 + 12 * a + temblor(k, 2, 10), temblor(k, 3, 11)),
                        'panza': (sw, -2 * a), 'panzab': (1.0 + 0.3 * a ** 1.3 + temblor(k, 0.012 + 0.015 * a, 12), -2 * a),
                        'bra.L': (6 - 8 * a, 9 + 24 * a + temblor(k, tr, 13), 0), 'bra.R': (8 - 8 * a, 8 + 24 * a + temblor(k, tr, 14), 0),
                        'ant.L': (14 + 20 * a, 0), 'ant.R': (16 + 20 * a, 0), 'mun.L': (-14 * a, 0, 0), 'mun.R': (-14 * a, 0, 0),
                        'hom.L': (2, -3 + 9 * a), 'hom.R': (4, -1 + 9 * a),
                        'mano.L': {'colgando': 1 - a + 1e-3, 'abierta': a + 1e-3}, 'mano.R': {'relajada': 1 - a + 1e-3, 'abierta': a + 1e-3},
                        'pie.L': BN['pie.L'], 'pie.R': BN['pie.R']}))  # los pies plantados no se mueven
    return seq

def clip_mecha():
    C = 36
    c = Clip('Necrofago_Mecha', C)
    c.poses(BN, mecha_poses(C))
    lags(c, arms=1, head=1, jaw=0, hands=1)
    return c

def clip_explosion():
    """El último segundo: se encoge una vez, aprieta la barriga y revienta con los brazos abiertos y la cabeza atrás.
    El último fotograma es el estallido: el juego oculta la malla y lanza el efecto."""
    C = 14
    c = Clip('Necrofago_Explosion', C)
    fin = mecha_poses(36)[-1][1]
    seq = [(1, fin),
           (5, {'cad': add(fin['cad'], (0, 0.004, -0.03, 10, 0, 0)), 'pec': (4, 0, 0), 'cab': (6, 0, 4), 'mand': (4, 0),
                'panza': (1.3, 4), 'panzab': (1.26, 3), **both({}, bra=(22, 32, 0), ant=(34, 0), mano={'garra': 1})}),  # garra crispada: en puño las garras se cruzan
           (10, {'cad': add(fin['cad'], (0, -0.01, 0.03, -8, 0, 0)), 'col': (-14, 0, 0), 'pec': (-24, 0, 0), 'cue': (-6, 0, 0), 'cab': (-12, 0, 0),
                 'mand': (18, 0), 'panza': (1.5, -4), 'panzab': (1.42, -3), **both({}, bra=(-12, 36, 0), ant=(14, 0), mun=(-25, 0, 0), mano={'abierta': 1}),
                 'pie.L': add(BN['pie.L'], (0, 0, 0, 0, 0, 0, 22, 0)), 'pie.R': add(BN['pie.R'], (0, 0, 0, 0, 0, 0, 22, 0))}),
           (15, {'panza': (1.55, -5), 'panzab': (1.46, -4), 'bra.L': (-14, 38, 0), 'bra.R': (-14, 38, 0)})]
    c.poses(BN, seq)
    lags(c, arms=1, head=1, jaw=0, hands=0)
    return c

def clip_golpe():
    """Encaja el golpe: el tronco y la cabeza salen hacia atrás, la barriga bambolea, la pierna mala cede un poco
    y vuelve a su postura colgante."""
    C = 22
    c = Clip('Necrofago_Golpe', C)
    seq = [(1, {}),
           (4, {'cad': add(BN['cad'], (0.01, -0.02, -0.012, -6, -6, -4)), 'col': (-8, -4, -3), 'pec': (-12, -6, -2), 'cue': (-4, 0, 0),
                'cab': (-10, -14, 22), 'mand': (12, 6), **both({}, bra=(-10, 10, 0), ant=(24, 0), mano={'abierta': 1})}),
           (8, {'cad': add(BN['cad'], (0.008, -0.01, -0.025, 2, -2, -5)), 'col': (8, 0, 2), 'pec': (10, 2, 2), 'cab': (7, 8, 18), 'mand': (6, 0),
                'bra.L': (12, 9, 0), 'bra.R': (16, 8, 0), 'mano.L': BN['mano.L'], 'mano.R': BN['mano.R'],
                'pie.L': pie0(x=0.01, y=0.03, yaw=14, t=6)}),
           (13, {'cad': add(BN['cad'], (0.0, 0.0, -0.016, 0, 0, -1)), 'col': BN['col'], 'pec': BN['pec'], 'cab': (4, 4, 14), 'pie.L': BN['pie.L']}),
           (23, {})]
    c.poses(BN, seq)
    lags(c, arms=2, head=1, jaw=1)
    return c

def clip_muerte():
    """Muere sin mecha: encaja el último golpe, se tambalea hacia atrás y se desploma de espaldas en bloque, girando
    sobre los talones como un saco (la cadera describe un arco del largo de la pierna y la cadera no se dobla contra
    la panza). La joroba y el culo tocan el suelo, la barriga rebota, los brazos caen abiertos y la cabeza rueda a un lado."""
    C = 64
    c = Clip('Necrofago_Muerte', C)
    pl, pr = BN['pie.L'], BN['pie.R']
    Lh = 0.72 / H                                   # talón -> cadera, en alturas
    def caida(th, extra=0.0):                        # cadera para una inclinación th (grados) girando sobre el talón
        r = math.radians(th); return (0.0, -Lh * math.sin(r), Lh * (math.cos(r) - 1) - extra, -th)
    def cad(th, extra=0.0, y=6, rr=3):
        lx, ly, lz, p = caida(th, extra); return (lx, ly, lz, p + BN['cad'][3] * 0.3, y, rr)
    tal = lambda pie, th: add(pie, (0, 0, 0, th, 0, 0, 0, 0))
    seq = [(1, {}),
           (6, {'cad': add(BN['cad'], (0.0, -0.01, 0.0, -8, 0, -2)), 'pec': (-10, 0, 0), 'cue': (-4, 0, 0), 'cab': (-8, 0, 6), 'mand': (12, 0),
                **both({}, bra=(-6, 18, 0), ant=(24, 0), mano={'abierta': 1})}),
           (14, {'cad': cad(12, 0.01), 'col': (-2, 0, 3), 'pec': (-4, 0, 2), 'cue': (0, 0, 0), 'cab': (2, 8, 16), 'mand': (6, 0),
                 **both({}, bra=(8, 20, 0), ant=(30, 0)), 'pie.L': tal(pl, 12), 'pie.R': tal(pr, 12)}),
           (22, {'cad': cad(42), 'col': (-4, 0, 2), 'pec': (-6, 0, 0), 'cue': (0, 0, 0), 'cab': (0, 6, 12), 'mand': (6, 0),
                 **both({}, bra=(24, 36, 0), ant=(28, 0)), 'pie.L': tal(pl, 42), 'pie.R': tal(pr, 42)}),
           (29, {'cad': cad(86, 0.02), 'col': (-2, 0, 0), 'pec': (-2, 0, 0), 'cue': (-2, 0, 0), 'cab': (-6, 8, 6),
                 'mand': (14, 0), 'panza': (1.0, -8), 'panzab': (1.0, -6), **both({}, bra=(6, 40, 0), ant=(20, 0), mano={'colgando': 1}),
                 'pie.L': tal(pl, 86), 'pie.R': tal(pr, 86)}),
           (33, {'cad': cad(82, 0.0), 'panza': (1.0, 6), 'panzab': (1.0, 5), 'cab': (-4, 12, 8)}),
           (38, {'cad': cad(87, 0.02), 'panza': (1.0, -3), 'panzab': (1.0, -2), **both({}, bra=(-22, 34, 0), ant=(16, 0))}),
           (48, {'cab': (-6, 30, 10), 'mand': (16, 6), 'panza': (1.0, 0), 'panzab': (1.0, 0)}),
           (65, {'cad': cad(87, 0.02), 'cab': (-6, 36, 12), 'mand': (16, 6), **both({}, bra=(-26, 34, 0), ant=(14, 0), mano={'colgando': 1}),
                 'pie.L': tal(pl, 87), 'pie.R': tal(pr, 87)})]
    c.poses(BN, seq)
    lags(c, arms=2, head=2, jaw=1)
    return c

# ============================================================= LA SOMBRA (Sombriente)
# Un cazador de oscuridad: no tiene piernas y flota; se mueve en silencio, como una serpiente, y ladea la cabeza
# como un depredador que escucha. La luz le duele: al recibir un golpe se tapa la cara. Sale de los charcos de sombra
# y vuelve a hundirse en ellos (esos clips atraviesan el suelo a propósito: el charco es la puerta).
SB = CFG['Sombriente']['base']; HS = CFG['Sombriente']['altura']

def lags_s(c, arms=3, head=3, chest=1, hands=2):
    for s_ in ('.L', '.R'):
        c.lags.update({'bra' + s_: arms, 'ant' + s_: arms + 2, 'mun' + s_: arms + 3, 'mano' + s_: hands, 'hom' + s_: max(arms - 1, 0)})
    c.lags.update({'col': chest * 0.5, 'pec': chest, 'cue': head, 'cab': head + 1, 'velo': 4})

def clip_flotar():
    """Flota en el sitio: sube y baja despacio, el torso ondula de abajo arriba como una serpiente, la cabeza se ladea
    escuchando y mira a un lado y a otro, las garras se crispan y el velo respira."""
    C = 80
    c = Clip('Sombriente_Flotar', C, loop=True)
    seq = []
    for i, u in enumerate((0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0)):
        ph = 2 * math.pi * u
        b = math.sin(ph); w = math.sin(ph + 1.1); w2 = math.sin(2 * ph + 0.4)
        seq.append((1 + round(u * C), {
            'cad': add(SB['cad'], (0.004 * w, 0, 0.010 * b, 1.5 * b, 4 * w, 2 * w2)),
            'col': add(SB['col'], (1.5 * math.sin(ph + 0.5), -3 * w, -2 * w2)), 'pec': add(SB['pec'], (2 * math.sin(ph + 1.0), -4 * w, 2 * w2)),
            'cue': add(SB['cue'], (2 * math.sin(ph + 1.6), 6 * math.sin(ph + 2.0), 0)),
            'cab': add(SB['cab'], (3 * math.sin(ph + 2.2), 14 * math.sin(ph + 2.6), 12 * math.sin(ph + 0.8))),
            'bra.L': add(SB['bra.L'], (3 * math.sin(ph + 1.5), 2 * b, 0)), 'bra.R': add(SB['bra.R'], (-3 * math.sin(ph + 1.5), 2 * b, 0)),
            'ant.L': add(SB['ant.L'], (4 * math.sin(ph + 2), 0)), 'ant.R': add(SB['ant.R'], (-4 * math.sin(ph + 2), 0)),
            'mano.L': {'relajada': 0.6, 'garra': 0.4 + 0.4 * max(0, math.sin(2 * ph))}, 'mano.R': {'relajada': 0.6, 'garra': 0.4 + 0.4 * max(0, math.sin(2 * ph + 2))},
            'velo': (3 + 3 * math.sin(ph + 2.5), 4 * math.sin(ph + 1.2))}))
    c.poses(SB, seq)
    lags_s(c, arms=4, head=3)
    return c

def clip_deslizarse():
    """Se desliza a ras de suelo: echado adelante, la cabeza baja y fija en la presa, los brazos a la zaga con las garras
    abiertas, ondulando a un lado y a otro como una serpiente; el velo ondea hacia atrás."""
    C = 30
    c = Clip('Sombriente_Deslizarse', C, loop=True)
    seq = []
    for u in (0, 0.25, 0.5, 0.75, 1.0):
        ph = 2 * math.pi * u; w = math.sin(ph); b2 = math.sin(2 * ph)
        seq.append((1 + round(u * C), {
            'cad': (0, 0.01, 0.005 + 0.006 * b2, 18, 7 * w, 4 * w), 'col': (10, -5 * w, -3 * w), 'pec': (8, -6 * w, -2 * w),
            'cue': (-12, 4 * w, 0), 'cab': (-16, 6 * w, -3 * w),
            'bra.L': (-30 + 6 * w, 16, 0), 'bra.R': (-30 - 6 * w, 16, 0), 'ant.L': (24, 0), 'ant.R': (24, 0),
            'mun.L': (-10, 0, 0), 'mun.R': (-10, 0, 0), 'hom.L': (-4, 2), 'hom.R': (-4, 2),
            'mano.L': {'garra': 0.6, 'abierta': 0.4}, 'mano.R': {'garra': 0.6, 'abierta': 0.4},
            'velo': (34 + 4 * b2, -10 * w)}))
    c.poses(SB, seq)
    lags_s(c, arms=3, head=2)
    return c

def clip_zarpazo():
    """Zarpazo doble: se alza y abre los brazos atrás, cruza un zarpazo diagonal con la derecha girando el torso y,
    sin pausa, el revés con la izquierda; acaba bajo y recupera la flotación."""
    C = 36
    c = Clip('Sombriente_ZarpazoDoble', C)
    seq = [(1, {}),
           (8, {'cad': (0, -0.01, 0.03, -6, -10, 0), 'col': (-4, -6, 0), 'pec': (-6, -8, 0), 'cue': (-4, 0, 0), 'cab': (-8, 8, 0),
                'bra.R': (30, 62, 0), 'ant.R': (40, 0), 'mun.R': (20, 0, 0), 'bra.L': (20, 46, 0), 'ant.L': (50, 0), 'mun.L': (10, 0, 0),
                'mano.R': {'abierta': 1}, 'mano.L': {'abierta': 1}, 'velo': (-6, 4)}),
           (12, {'cad': (0, 0.03, 0.0, 14, 24, 0), 'col': (10, 12, 0), 'pec': (12, 14, 0), 'cab': (-10, -16, 0),
                 'bra.R': (78, 8, 0), 'ant.R': (12, 0), 'mun.R': (-20, 0, 0), 'mano.R': {'garra': 1}, 'velo': (8, -14)}),
           (15, {'cad': (0, 0.035, -0.005, 16, 28, 0), 'bra.R': (62, -2, 0), 'ant.R': (30, 0)}),
           (19, {'cad': (0, 0.04, -0.005, 16, -22, 0), 'col': (10, -12, 0), 'pec': (12, -14, 0), 'cab': (-10, 14, 0),
                 'bra.L': (78, 8, 0), 'ant.L': (12, 0), 'mun.L': (-20, 0, 0), 'mano.L': {'garra': 1},
                 'bra.R': (30, 20, 0), 'ant.R': (40, 0), 'velo': (10, 14)}),
           (23, {'cad': (0, 0.04, -0.01, 18, -26, 0), 'bra.L': (62, -2, 0), 'ant.L': (30, 0)}),
           (29, {'cad': (0, 0.02, 0.0, 10, -6, 0), 'col': (8, -2, 0), 'pec': (10, -2, 0), 'cab': (-6, 4, 0),
                 'bra.L': (24, 10, 0), 'ant.L': (30, 0), 'bra.R': (20, 10, 0), 'ant.R': (26, 0),
                 'mano.L': {'relajada': 0.5, 'garra': 0.5}, 'mano.R': {'relajada': 0.5, 'garra': 0.5}, 'velo': (4, 0)}),
           (37, {})]
    c.poses(SB, seq)
    lags_s(c, arms=1, head=1, hands=0)
    return c

def clip_agarre():
    """Agarre desde el suelo: sube del charco bajo el jugador con los brazos estirados hacia arriba, cierra las garras
    de golpe, sacude a la presa y se hunde arrastrándola."""
    C = 46
    c = Clip('Sombriente_Agarre', C)
    hundido = {'cad': (0, 0, -1.0, 0, 0, 0), 'col': (0, 0, 0), 'pec': (0, 0, 0), 'cue': (-10, 0, 0), 'cab': (-20, 0, 0),
               **both({}, bra=(20, 10, 0), ant=(40, 0), mano={'relajada': 1}), 'velo': (0, 0)}
    seq = [(1, hundido),
           (7, {'cad': (0, 0, -0.62, -6, 0, 0), 'cab': (-24, 0, 0), 'cue': (-10, 0, 0), **both({}, bra=(60, 32, 0), ant=(16, 0), mun=(10, 0, 0), mano={'abierta': 1})}),
           (11, {'cad': (0, 0, -0.5, -4, 0, 0), **both({}, bra=(76, 28, 0), ant=(10, 0))}),   # brazos en alto sin juntar las garras
           (13, {'cad': (0, 0, -0.52, 6, 0, 0), 'cab': (-10, 0, 0), **both({}, bra=(56, 26, 0), ant=(50, 0), mun=(-15, 0, 0), mano={'garra': 1})}),
           (18, {'cad': (0, 0, -0.5, 4, 8, 4), 'cab': (-8, -10, 8)}), (23, {'cad': (0, 0, -0.51, 6, -8, -4), 'cab': (-8, 10, -8)}),
           (28, {'cad': (0, 0, -0.5, 4, 6, 2), 'cab': (-10, -6, 4)}),
           (36, {'cad': (0, 0, -0.72, 10, 0, 0), 'cab': (-14, 0, 0), **both({}, bra=(40, 24, 0), ant=(52, 0))}),   # codos menos cerrados: las garras largas no se entrelazan
           (47, {**hundido, **both({}, bra=(34, 22, 0), ant=(46, 0), mano={'garra': 1})})]
    c.poses(SB, seq)
    lags_s(c, arms=1, head=1, hands=0)
    return c

def clip_emerger():
    """Emerge del charco de sombra: asoma la cresta, la cabeza sube mirando al suelo, los hombros se despliegan, los
    brazos se abren como alas y el velo sale el último; un leve rebote al quedar flotando."""
    C = 36
    c = Clip('Sombriente_Emerger', C)
    seq = [(1, {'cad': (0, 0, -1.0, 16, 0, 0), 'col': (12, 0, 0), 'pec': (14, 0, 0), 'cue': (6, 0, 0), 'cab': (8, 0, 0),
                **both({}, bra=(2, 14, 0), ant=(16, 0), mano={'garra': 1}), 'velo': (-10, 0)}),   # garras fuera del velo al inclinarse
           (10, {'cad': (0, 0, -0.62, 14, 0, 0), 'cab': (4, 0, 0), **both({}, bra=(4, 16, 0))}),
           (18, {'cad': (0, 0, -0.3, 12, 0, 0), 'col': (10, 0, 0), 'pec': (12, 0, 0), 'cue': (-2, 0, 0), 'cab': (-6, 0, 0),
                 **both({}, bra=(10, 30, 0), ant=(50, 0), mano={'abierta': 1})}),
           (26, {'cad': (0, 0, -0.02, 2, 0, 0), 'col': (2, 0, 0), 'pec': (2, 0, 0), 'cab': (-10, 0, 0), **both({}, bra=(0, 42, 0), ant=(24, 0)), 'velo': (-4, 0)}),
           (30, {'cad': (0, 0, 0.022, 3, 0, 0), **both({}, bra=(4, 30, 0), ant=(20, 0))}),
           (37, {})]
    c.poses(SB, seq)
    lags_s(c, arms=2, head=2)
    return c

def clip_desvanecer():
    """Se desvanece: se encoge un instante y se hunde de golpe en su charco con los brazos alzados, que son lo último
    en desaparecer, como si la sombra se lo tragara."""
    C = 20
    c = Clip('Sombriente_Desvanecer', C)
    seq = [(1, {}),
           (5, {'cad': (0, 0, -0.03, 10, 0, 0), 'col': (8, 0, 0), 'pec': (10, 0, 0), 'cue': (2, 0, 0), 'cab': (2, 0, 0),
                **both({}, bra=(12, 30, 0), ant=(30, 0), mun=(-10, 0, 0), mano={'abierta': 1}), 'velo': (-8, 0)}),
           (21, {'cad': (0, 0, -1.0, 4, 0, 0), 'col': (2, 0, 0), 'pec': (2, 0, 0), 'cue': (-4, 0, 0), 'cab': (-8, 0, 0),
                 **both({}, bra=(4, 58, 0), ant=(12, 0), mano={'abierta': 1}), 'velo': (-14, 0)})]
    c.poses(SB, seq)
    lags_s(c, arms=2, head=1)
    return c

def clip_golpe_s():
    """La luz le duele: retrocede, se tapa la cara con un brazo, aparta la cabeza y el velo se agita hacia delante."""
    C = 20
    c = Clip('Sombriente_Golpe', C)
    seq = [(1, {}),
           (4, {'cad': (0, -0.03, 0.02, -14, -10, 4), 'col': (-8, -6, 0), 'pec': (-10, -8, 0), 'cue': (-4, 0, 0), 'cab': (-12, 26, -14),
                'bra.R': (64, 14, 0), 'ant.R': (104, 0), 'mun.R': (-20, 0, 0), 'mano.R': {'abierta': 1},
                'bra.L': (-12, 30, 0), 'ant.L': (30, 0), 'mano.L': {'abierta': 1}, 'velo': (-18, 6)}),
           (9, {'cad': (0, -0.01, 0.0, 10, -4, 2), 'col': (10, -2, 0), 'pec': (12, -2, 0), 'cab': (4, 12, -6),
                'bra.R': (30, 12, 0), 'ant.R': (60, 0), 'bra.L': (10, 12, 0), 'ant.L': (24, 0), 'velo': (10, -4)}),
           (14, {'cad': add(SB['cad'], (0, 0, 0, 2, 0, 0)), 'col': SB['col'], 'pec': SB['pec'], 'cab': (-6, 4, 0), 'velo': (2, 0)}),
           (21, {})]
    c.poses(SB, seq)
    lags_s(c, arms=1, head=1)
    return c

def clip_disolverse():
    """Muere: se arquea con los brazos al cielo como si lo quemara la luz, tiembla, se desploma hacia delante y se
    hunde despacio en el suelo encogiéndose (el juego lo disuelve en humo)."""
    C = 54
    c = Clip('Sombriente_Disolverse', C)
    seq = [(1, {}),
           (7, {'cad': (0, -0.02, 0.03, -12, 0, 0), 'col': (-8, 0, 0), 'pec': (-12, 0, 0), 'cue': (-6, 0, 0), 'cab': (-16, 0, 0),
                **both({}, bra=(30, 52, 0), ant=(20, 0), mun=(-20, 0, 0), mano={'abierta': 1}), 'velo': (-10, 0)})]
    for k_, f in enumerate(range(9, 21, 2)):
        seq.append((f, {'cab': (-16 + temblor(k_, 4), temblor(k_, 6, 1), temblor(k_, 6, 2)), 'pec': (-12 + temblor(k_, 3, 3), temblor(k_, 3, 4), 0),
                        'bra.L': (30, 52 + temblor(k_, 5, 5), 0), 'bra.R': (30, 52 + temblor(k_, 5, 6), 0)}))
    seq += [(28, {'cad': (0, 0.02, -0.06, 16, 0, 0), 'col': (12, 0, 0), 'pec': (12, 0, 0), 'cue': (4, 0, 0), 'cab': (6, 0, 0),
                  **both({}, bra=(24, 40, 0), ant=(30, 0), mano={'abierta': 1}), 'velo': (6, 0)}),
            (40, {'cad': (0, 0.02, -0.45, 18, 0, 0), 'col': (14, 0, 0), 'pec': (14, 0, 0), **both({}, bra=(14, 52, 0), ant=(20, 0), mano={'abierta': 1})}),
            (55, {'cad': (0, 0.02, -1.0, 18, 0, 0), 'col': (14, 0, 0), 'pec': (14, 0, 0), 'cue': (6, 0, 0), 'cab': (8, 0, 0),
                  **both({}, bra=(8, 60, 0), ant=(14, 0), mano={'relajada': 1}), 'velo': (-6, 0)})]
    c.poses(SB, seq)
    lags_s(c, arms=1, head=1)
    return c

CLIPS = {'Necrofago': [clip_reposo, clip_deambular, clip_grito, clip_carrera, clip_mecha, clip_explosion, clip_golpe, clip_muerte],
         'Sombriente': [clip_flotar, clip_deslizarse, clip_zarpazo, clip_agarre, clip_emerger, clip_desvanecer, clip_golpe_s, clip_disolverse]}
# clips que entran o salen del charco de sombra: atraviesan el suelo a propósito
BAJO_SUELO = {'Agarre', 'Emerger', 'Desvanecer', 'Disolverse'}
# velocidad de cada clip en el sitio (m/s, hacia delante) para comprobar que el pie apoyado no patina
VELOCIDAD = {'Deambular': 0.36, 'CarreraTorpe': 1.45, 'Deslizarse': 3.2}
