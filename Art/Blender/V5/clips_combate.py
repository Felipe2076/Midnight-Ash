# Clips de combate, defensa, esquiva, golpe y muerte (V4). Poses clave sobre la guardia de cada personaje.
import math
from anim_lib import Clip, E
from personajes import CFG, pie0
from clips_v4 import guardia, lags_std, add, clip_guardia, clip_avance, clip_carrera, clip_retroceso, clip_lateral

def both(d, **kw):
    """Copia un valor del lado L al R (ya en convención reflejada)."""
    out = dict(d)
    for k, v in kw.items(): out[k + '.L'] = v; out[k + '.R'] = v
    return out

# ------------------------------------------------------------- ataques
def clip_ataque(tag):
    G = guardia(tag); c = Clip(f'{tag}_Ataque', 26)
    if tag == 'Elfo':
        seq = [(1, {}),
               (7, {'cad': (-0.01, -0.015, -0.03, 2, -32, -2), 'col': (0, -6, 2), 'pec': (2, -10, 0),
                    'bra.R': (-12, -8, -20), 'ant.R': (115, -40), 'mun.R': (-30, 0, 0), 'mano.R': {'garra': 1},
                    'bra.L': (52, -6, 0), 'ant.L': (62, -20), 'mano.L': {'abierta': 1}, 'pie.R': pie0(x=0.012, y=-0.04, yaw=28, t=10)}),
               (10, {'cad': (0.0, 0.03, -0.035, 6, 14, 2), 'col': (5, 8, 0), 'pec': (4, 14, 0),
                     'bra.R': (82, 8, 0), 'ant.R': (8, 0), 'mun.R': (-38, 0, 0), 'mano.R': {'abierta': 1},
                     'bra.L': (22, -22, 0), 'ant.L': (112, -30), 'mun.L': (0, 0, 0), 'mano.L': {'puño': 0.7, 'relajada': 0.3},
                     'pie.R': pie0(x=0.012, y=-0.04, yaw=40, t=32)}),
               (13, {'cad': (0.0, 0.04, -0.038, 7, 18, 2), 'pec': (5, 18, 0), 'bra.R': (86, 10, 0), 'ant.R': (4, 0), 'mun.R': (-44, 0, 0)}),
               (18, {'cad': (0.0, 0.025, -0.03, 5, 8, 1), 'pec': (3, 12, 0), 'bra.R': (74, 4, 0), 'ant.R': (24, -10), 'mun.R': (-20, 0, 0),
                     'mano.R': {'conjuro': 1}, 'pie.R': pie0(x=0.012, y=-0.04, yaw=34, t=16)}),
               (27, G)]
    else:
        seq = [(1, {}),
               (7, {'cad': (-0.01, -0.02, -0.07, 16, -30, 0), 'col': (10, -8, 0), 'pec': (8, -14, 0),
                    'bra.R': (20, 55, 20), 'ant.R': (55, 0), 'mun.R': (15, 0, 0), 'mano.R': {'garra': 1, 'abierta': 0.4},
                    'bra.L': (55, -5, -10), 'ant.L': (60, 0), 'pie.R': pie0(x=0.02, y=-0.035, yaw=18, t=14), 'cola': (4, 14)}),
               (10, {'cad': (0.0, 0.02, -0.08, 20, 0, 0), 'pec': (10, 6, 0), 'bra.R': (70, 35, 0), 'ant.R': (25, 0), 'mun.R': (0, 0, 0)}),
               (12, {'cad': (0.01, 0.05, -0.085, 22, 18, 0), 'col': (12, 10, 0), 'pec': (10, 18, 0),
                     'bra.R': (60, -25, -25), 'ant.R': (30, 0), 'mun.R': (-10, 25, 0), 'mano.R': {'garra': 1},
                     'bra.L': (10, -15, 0), 'ant.L': (90, 0), 'pie.R': pie0(x=0.02, y=-0.035, yaw=35, t=30), 'cola': (2, -18)}),
               (16, {'cad': (0.01, 0.05, -0.085, 22, 22, 0), 'pec': (10, 22, 0), 'bra.R': (50, -35, -30), 'ant.R': (40, 0)}),
               (20, {'cad': (0, 0.02, -0.06, 16, 4, 0), 'col': (9, 4, 0), 'pec': (7, 8, 0), 'bra.R': (35, -15, 0), 'ant.R': (55, 0),
                     'pie.R': pie0(x=0.02, y=-0.035, yaw=22, t=10)}),
               (27, G)]
    c.poses(G, seq, mira=(0, 0)); lags_std(c, arms=0, head=1, hands=0)
    return c

def clip_clase(tag):
    """Elfo: conjuro a dos manos. Lobo: zarpazo doble por encima de la cabeza con pisotón."""
    G = guardia(tag)
    if tag == 'Elfo':
        c = Clip('Elfo_Conjuro', 40)
        gather = both({}, bra=(42, -6, 22), ant=(92, -40), mun=(-10, 0, 0), mano={'conjuro': 1})  # sostiene un orbe: las manos no se tocan
        up = both({}, bra=(-4, 114, -30), ant=(20, -20), mun=(-20, 0, 0), mano={'abierta': 1})  # brazos arriba en V (ángulos buscados numéricamente)
        cast = both({}, bra=(80, 55, 0), ant=(6, 0), mun=(-42, 0, 0), mano={'abierta': 1})  # cada mano frente a su hombro
        seq = [(1, {}),
               (8, {**gather, 'cad': (0, -0.01, -0.035, 6, -8, 0), 'col': (6, 2, 0), 'pec': (8, 4, 0), '_mira': (0, 14)}),
               (12, {**both({}, bra=(-8, 58, 15), ant=(35, -20), mun=(-15, 0, 0), mano={'abierta': 0.6, 'conjuro': 0.4}), 'cad': (0, -0.015, -0.02, 2, -7, 0), '_mira': (0, 4)}),  # se abren hacia los lados antes de subir
               (15, {**up, 'cad': (0, -0.02, 0.0, -4, -6, 0), 'col': (-6, 2, 0), 'pec': (-10, 2, 0), '_mira': (0, -18),
                     'pie.R': pie0(x=0.012, y=-0.04, yaw=28, t=8)}),
               (19, {**both({}, bra=(-6, 120, -30)), 'cad': (0, -0.022, 0.006, -5, -6, 0), 'pec': (-12, 2, 0), '_mira': (0, -20)}),
               (23, {**cast, 'cad': (0, 0.06, -0.05, 12, -4, 0), 'col': (10, 0, 0), 'pec': (12, 0, 0), 'pie.R': pie0(x=0.012, y=-0.04, yaw=32, t=28)}),
               (27, {**both({}, bra=(84, 58, 0), mun=(-48, 0, 0)), 'cad': (0, 0.07, -0.055, 14, -4, 0), 'pec': (15, 0, 0)}),
               (33, {'cad': (0, 0.03, -0.035, 7, -10, 0), 'col': (4, 4, 0), 'pec': (2, 4, 0), 'bra.L': (60, -10, 0), 'ant.L': (50, -20),
                     'bra.R': (40, -18, 0), 'ant.R': (50, -20), 'mun.L': (-20, 0, 0), 'mun.R': (-10, 0, 0),
                     'mano.L': {'conjuro': 1}, 'mano.R': {'relajada': 1}, 'pie.R': pie0(x=0.012, y=-0.04, yaw=28, t=10)}),
               (41, G)]
    else:
        c = Clip('Lobo_Zarpazo', 38)
        L0 = G['pie.L']
        seq = [(1, {}),
               (6, {'cad': (0, -0.02, -0.09, 18, -6, 0), 'pec': (12, 0, 0), **both({}, bra=(20, -10, 0), ant=(80, 0)), 'cola': (-8, 0)}),
               (11, {'cad': (0, -0.03, 0.01, -6, -4, 0), 'col': (-8, 0, 0), 'pec': (-14, 0, 0), 'cue': (-6, 0, 0),
                     **both({}, bra=(-16, 134, 0), ant=(32, 0), mun=(20, 0, 0), mano={'garra': 1, 'abierta': 0.5}),  # brazos por encima de la cabeza
                     'pie.L': pie0(x=0.015, y=0.06, z=0.05, p=-10, yaw=6), 'cola': (25, 0), '_mira': (0, -10)}),
               (13, {'cad': (0, -0.03, 0.016, -7, -4, 0), **both({}, bra=(-18, 140, -5), ant=(25, 0)), '_mira': (0, -10)}),
               (16, {'cad': (0, 0.06, -0.12, 30, -4, 0), 'col': (16, 0, 0), 'pec': (18, 0, 0),
                     **both({}, bra=(62, -2, 0), ant=(14, 0), mun=(-25, 0, 0), mano={'garra': 1}),
                     'pie.L': pie0(x=0.015, y=0.09, yaw=6), 'pie.R': pie0(x=0.02, y=-0.035, yaw=18, t=22), 'cola': (-15, 0)}),
               (20, {'cad': (0, 0.06, -0.13, 31, -4, 0), 'pec': (20, 0, 0), **both({}, bra=(55, -4, 0), ant=(20, 0))}),
               (28, {'cad': (0, 0.03, -0.08, 20, -8, 0), 'col': (10, 2, 0), 'pec': (8, 4, 0), **both({}, bra=(40, -8, 0), ant=(60, 0), mun=(-6, 0, 0)),
                     'pie.R': pie0(x=0.02, y=-0.035, yaw=18, t=8)}),
               (31, {'pie.L': pie0(x=0.015, y=0.065, z=0.04, yaw=6)}),
               (35, {'pie.L': L0}),
               (39, G)]
    c.poses(G, seq, mira=(0, 0)); lags_std(c, arms=0, head=1, hands=0)
    return c

# ------------------------------------------------------------- defensa
def parry_pose(tag):
    if tag == 'Elfo':
        return {'cad': (0, -0.02, -0.04, 0, -26, -2), 'pec': (-2, -6, 0), 'bra.L': (82, 24, 0), 'ant.L': (52, -10),
                'mun.L': (-55, 0, 0), 'mano.L': {'abierta': 1}, 'bra.R': (24, -20, 0), 'ant.R': (70, -20),
                'pie.R': pie0(x=0.012, y=-0.04, yaw=28, t=6)}
    return {'cad': (0, -0.03, -0.09, 20, -8, 0), 'pec': (12, 0, 0), 'cue': (-4, 0, 0),
            **both({}, bra=(84, 2, -32), ant=(118, 0), mun=(0, 0, 0), mano={'puño': 1}), 'cola': (-6, 0)}

def clip_parry(tag):
    G = guardia(tag); P = parry_pose(tag)
    if tag == 'Elfo':
        c = Clip('Elfo_Parry', 18)
        seq = [(1, {}), (4, {**P, 'cad': (0, -0.015, -0.035, 0, -24, -2), 'bra.L': (78, 22, 0), 'ant.L': (58, -10), 'mun.L': (-50, 0, 0)}),
               (7, P), (10, {'bra.L': (78, 20, 0), 'cad': (0, -0.018, -0.038, 0, -24, -2)}), (19, G)]
    else:
        c = Clip('Lobo_Parry', 21)
        seq = [(1, {}), (5, {**P, 'cad': (0, -0.02, -0.08, 18, -8, 0), **both({}, bra=(80, 0, -30), ant=(114, 0))}),
               (8, P), (11, {'cad': (0, -0.028, -0.085, 19, -8, 0)}), (22, G)]
    c.poses(G, seq, mira=(0, 6)); lags_std(c, arms=0, head=1, hands=0)
    return c

def clip_desvio(tag):
    G = guardia(tag); c = Clip(f'{tag}_Desvio', 24)
    if tag == 'Elfo':
        seq = [(1, {}),
               (6, {'cad': (-0.01, 0, -0.03, 2, -24, 0), 'bra.R': (62, 10, -40), 'ant.R': (70, -30), 'mun.R': (-30, -10, 0),
                    'mano.R': {'abierta': 1}, 'bra.L': (30, -25, 0), 'ant.L': (90, -30)}),
               (10, {'cad': (0.03, -0.01, -0.04, 2, 4, -6), 'col': (2, 6, -4), 'bra.R': (58, 38, 25), 'ant.R': (35, -20), 'mun.R': (-30, 20, 0)}),
               (14, {'cad': (0.035, -0.01, -0.04, 2, 6, -6), 'bra.R': (50, 42, 30)}),
               (25, G)]
    else:
        seq = [(1, {}),
               (6, {'cad': (-0.01, 0, -0.07, 14, 6, 0), 'bra.L': (60, -20, 40), 'ant.L': (80, 0)}),
               (10, {'cad': (-0.03, -0.01, -0.08, 16, -20, 6), 'col': (9, -6, 4), 'bra.L': (55, 45, -10), 'ant.L': (40, 0),
                     'mun.L': (-10, -20, 0), 'mano.L': {'garra': 1, 'abierta': 0.5}, 'cola': (8, 15)}),
               (14, {'cad': (-0.035, -0.01, -0.08, 16, -22, 6), 'bra.L': (50, 50, -12)}),
               (25, G)]
    c.poses(G, seq, mira=(0, 0)); lags_std(c, arms=0, head=1, hands=0)
    return c

def clip_replica(tag):
    """Respuesta tras el parry: empieza en la pose activa del parry (fotograma 7 elfo / 8 lobo)."""
    G = guardia(tag); P = {**G, **parry_pose(tag)}; c = Clip(f'{tag}_Replica', 22)
    if tag == 'Elfo':
        seq = [(1, {}),
               (4, {'bra.L': (70, 15, 0), 'ant.L': (85, -10), 'mun.L': (-30, 0, 0), 'cad': (0, -0.025, -0.045, 0, -30, -2)}),
               (7, {'cad': (0, 0.04, -0.04, 6, 6, 0), 'pec': (4, 8, 0), 'bra.L': (88, 2, 0), 'ant.L': (4, 0), 'mun.L': (-45, 0, 0),
                    'mano.L': {'abierta': 1}, 'bra.R': (10, -25, 0), 'ant.R': (90, -30), 'mano.R': {'puño': 1},
                    'pie.R': pie0(x=0.012, y=-0.04, yaw=36, t=25)}),
               (10, {'cad': (0, 0.05, -0.042, 7, 8, 0), 'bra.L': (90, 4, 0)}),
               (15, {'bra.L': (70, -5, 0), 'ant.L': (40, -20), 'cad': (0, 0.02, -0.03, 4, -6, 0), 'pie.R': pie0(x=0.012, y=-0.04, yaw=28, t=8)}),
               (23, G)]
    else:
        seq = [(1, {}),
               (4, {'cad': (0, -0.03, -0.1, 22, -8, 0)}),
               (7, {**both({}, bra=(70, 50, 20), ant=(20, 0), mun=(0, 0, 0), mano={'garra': 1, 'abierta': 0.6}),
                    'cad': (0, 0.04, -0.07, 12, -6, 0), 'pec': (-6, 0, 0), 'cola': (18, 0), '_mira': (0, -5)}),
               (10, {**both({}, bra=(60, 60, 25)), 'cad': (0, 0.05, -0.07, 11, -6, 0)}),
               (15, {**both({}, bra=(45, 20, 0), ant=(50, 0)), 'cad': (0, 0.02, -0.06, 14, -8, 0), 'pec': (4, 4, 0)}),
               (23, G)]
    c.poses(P, seq, mira=(0, 0)); lags_std(c, arms=0, head=1, hands=0)
    return c

def clip_contra(tag):
    G = guardia(tag); c = Clip(f'{tag}_Contraataque', 28 if tag == 'Elfo' else 30)
    if tag == 'Elfo':
        R0 = G['pie.R']
        seq = [(1, {}),
               (5, {'cad': (0, -0.02, -0.04, 4, -28, 0), 'bra.R': (-5, -10, -10), 'ant.R': (110, -40), 'mano.R': {'garra': 1},
                    'pie.R': pie0(x=0.012, y=-0.04, yaw=28, t=12)}),
               (8, {'pie.R': pie0(x=0.0, y=0.02, z=0.03, yaw=20, t=8), 'cad': (0, 0.02, -0.03, 5, -10, 0)}),
               (11, {'pie.R': pie0(x=0.0, y=0.09, yaw=12), 'pie.L': pie0(x=-0.005, y=0.045, yaw=4, t=22),
                     'cad': (0, 0.06, -0.05, 8, 18, 0), 'pec': (4, 16, 0), 'bra.R': (84, 6, 0), 'ant.R': (6, 0), 'mun.R': (-45, 0, 0),
                     'mano.R': {'abierta': 1}, 'bra.L': (18, -22, 0), 'ant.L': (115, -30), 'mano.L': {'puño': 1}}),
               (14, {'cad': (0, 0.07, -0.055, 9, 21, 0), 'bra.R': (88, 8, 0), 'ant.R': (3, 0), 'mun.R': (-50, 0, 0)}),
               (19, {'cad': (0, 0.05, -0.045, 6, 10, 0), 'bra.R': (70, 0, 0), 'ant.R': (30, -20), 'mano.R': {'conjuro': 1},
                     'pie.L': pie0(x=-0.005, y=0.045, yaw=4, t=8)}),
               (23, {'pie.R': pie0(x=0.006, y=0.02, z=0.028, yaw=22, t=6), 'cad': (0, 0.01, -0.03, 4, -8, 0)}),
               (26, {'pie.R': R0, 'pie.L': G['pie.L']}),
               (29, G)]
    else:
        L0 = G['pie.L']
        seq = [(1, {}),
               (6, {'cad': (0, -0.02, -0.11, 22, -20, 0), 'bra.R': (0, 10, 0), 'ant.R': (100, 0), 'mun.R': (20, 0, 0), 'cola': (-6, -8)}),
               (9, {'pie.L': pie0(x=0.015, y=0.08, z=0.04, yaw=6), 'cad': (0, 0.02, -0.09, 18, -10, 0)}),
               (12, {'pie.L': pie0(x=0.015, y=0.13, yaw=6), 'pie.R': pie0(x=0.02, y=-0.035, yaw=22, t=35),
                     'cad': (0, 0.08, -0.07, 10, 16, 0), 'pec': (-4, 14, 0), 'bra.R': (112, 26, 0), 'ant.R': (40, 0), 'mun.R': (-20, 0, 0),
                     'bra.L': (20, -15, 0), 'ant.L': (90, 0), 'cola': (14, 10)}),
               (15, {'cad': (0, 0.085, -0.06, 6, 18, 0), 'pec': (-8, 16, 0), 'bra.R': (122, 30, 0)}),
               (21, {'cad': (0, 0.04, -0.07, 14, 0, 0), 'pec': (4, 6, 0), 'bra.R': (50, -10, 0), 'ant.R': (60, 0),
                     'pie.R': pie0(x=0.02, y=-0.035, yaw=18, t=8)}),
               (24, {'pie.L': pie0(x=0.015, y=0.08, z=0.04, yaw=6)}),
               (28, {'pie.L': L0}),
               (31, G)]
    c.poses(G, seq, mira=(0, 0)); lags_std(c, arms=0, head=1, hands=0)
    return c

def clip_postura(tag, kind):
    """Bucles de 48 f: Barrera / Canalización (elfo), Amenaza / Protección (lobo)."""
    G = guardia(tag); name = {('Elfo', 0): 'Barrera', ('Elfo', 1): 'Canalizacion', ('Lobo', 0): 'Amenaza', ('Lobo', 1): 'Proteccion'}[(tag, kind)]
    c = Clip(f'{tag}_{name}', 48, loop=True)
    if name == 'Barrera':
        B = {**G, 'cad': (0, -0.01, -0.04, 4, -4, 0), 'col': (4, 2, 0), 'pec': (4, 2, 0),
             'pie.L': pie0(x=0.01, y=0.05, yaw=6), 'pie.R': pie0(x=0.025, y=-0.05, yaw=22),
             **both({}, bra=(78, 60, 0), ant=(8, -10), mun=(-55, 0, 0), mano={'abierta': 1}, hom=(8, 2))}  # cada mano frente a su hombro (~30 cm entre manos)
        var = lambda s, w: {'ant.L': add(B['ant.L'], (3 * s, 0)), 'ant.R': add(B['ant.R'], (3 * w, 0)), 'mun.L': add(B['mun.L'], (4 * w, 0, 0)),
                            'mun.R': add(B['mun.R'], (4 * s, 0, 0)), 'pec': add(B['pec'], (1.5 * s, 0, 0)), 'cad': add(B['cad'], (0, 0.004 * s, -0.004 * w, 0, 0, 0)),
                            'mano.L': {'abierta': 0.8 + 0.2 * s, 'conjuro': 0.2 - 0.2 * s + 1e-3}}
    elif name == 'Canalizacion':
        B = {**G, 'cad': (0, 0, -0.025, 4, -10, 0), 'col': (4, 3, 0), 'pec': (6, 3, 0),
             **both({}, bra=(40, 10, 35), ant=(95, -60), mun=(-5, 15, 0), mano={'conjuro': 1})}  # mangas separadas del tronco  # orbe más ancho: las manos no se tocan
        var = lambda s, w: {'bra.L': add(B['bra.L'], (4 * s, 0, 3 * w)), 'bra.R': add(B['bra.R'], (-4 * s, 0, -3 * w)),
                            'mano.L': {'conjuro': 0.7 + 0.3 * s, 'garra': 0.3 - 0.3 * s + 1e-3}, 'mano.R': {'conjuro': 0.7 + 0.3 * w, 'garra': 0.3 - 0.3 * w + 1e-3},
                            'cad': add(B['cad'], (0.004 * w, 0, -0.004 * s, 0, 2 * w, 0)), 'pec': add(B['pec'], (-1.2 * s, 0, 0))}
    elif name == 'Amenaza':
        B = {**G, 'cad': (0, -0.01, -0.06, 10, 0, 0), 'col': (2, 0, 0), 'pec': (-10, 0, 0), 'cue': (-18, 0, 0), 'cab': (-6, 0, 0),
             'pie.L': pie0(x=0.035, y=0.03, yaw=8), 'pie.R': pie0(x=0.035, y=-0.03, yaw=14),
             **both({}, bra=(35, 35, 10), ant=(55, 0), mun=(10, 0, 0), mano={'garra': 1, 'abierta': 0.4}, hom=(-6, 8)), 'cola': (20, 0)}
        var = lambda s, w: {'cab': add(B['cab'], (2 * s, 5 * math.copysign(abs(w) ** 0.5, w), 0)), 'pec': add(B['pec'], (-3 * s, 0, 0)),
                            'ant.L': add(B['ant.L'], (5 * w, 0)), 'ant.R': add(B['ant.R'], (-5 * w, 0)), 'cola': add(B['cola'], (3 * s, 10 * w)),
                            'hom.L': add(B['hom.L'], (0, 3 * s)), 'hom.R': add(B['hom.R'], (0, 3 * s)),
                            'mano.L': {'garra': 1, 'abierta': 0.4 + 0.25 * w}, 'mano.R': {'garra': 1, 'abierta': 0.4 - 0.25 * w}}
    else:
        B = {**G, 'cad': (0, -0.03, -0.10, 22, -6, 0), 'col': (14, 0, 0), 'pec': (12, 0, 0), 'cue': (-8, 0, 0), 'cab': (6, 0, 0),
             'pie.L': pie0(x=0.03, y=0.035, yaw=8), 'pie.R': pie0(x=0.03, y=-0.035, yaw=16),
             'bra.L': (95, 0, -35), 'ant.L': (125, 0), 'mun.L': (10, 0, 0), 'mano.L': {'puño': 1},
             'bra.R': (85, -5, -30), 'ant.R': (120, 0), 'mun.R': (10, 0, 0), 'mano.R': {'puño': 1}, 'cola': (-25, 10)}
        var = lambda s, w: {'pec': add(B['pec'], (3 * s, 0, 0)), 'hom.L': add(B['hom.L'], (0, 4 * s)), 'hom.R': add(B['hom.R'], (0, 4 * s)),
                            'cab': add(B['cab'], (0, 5 * w, 0)), 'cad': add(B['cad'], (0, 0, -0.006 * s, 0, 0, 0)),
                            'ant.L': add(B['ant.L'], (2 * w, 0)), 'cola': add(B['cola'], (0, 6 * w)),
                            'mano.L': {'puño': 1, 'garra': 0.15 + 0.15 * s}, 'mano.R': {'puño': 1, 'garra': 0.15 - 0.12 * w}}
    seq = []
    for i, f in enumerate(range(1, 50, 6 if name == 'Amenaza' else 12)):
        ph = (f - 1) / 48 * 2 * math.pi
        s = math.sin(ph); w = math.sin(ph * (4 if name == 'Amenaza' else 1) + 1.3)
        if name == 'Amenaza': s = math.sin(ph)
        seq.append((f, var(s, w)))
    c.poses(B, seq); lags_std(c, arms=2, head=2)
    return c

def clip_barrera(tag): return clip_postura(tag, 0)
def clip_canal(tag): return clip_postura(tag, 1)

# ------------------------------------------------------------- esquiva y rodada
def clip_esquiva(tag):
    """Esquiva lateral en el sitio (hacia la izquierda); el desplazamiento lo aporta el controlador."""
    G = guardia(tag); c = Clip(f'{tag}_Esquiva', 22); y0 = G['cad'][4]
    L, R = G['pie.L'], G['pie.R']
    seq = [(1, {}),
           (4, {'cad': add(G['cad'], (-0.01, 0, -0.04, 4, 0, 4)), 'pie.R': add(R, (0, 0, 0, 0, 0, 0, 10, 0))}),
           (7, {'cad': add(G['cad'], (0.015, 0, 0.012, -2, -6, -14)), 'col': add(G['col'], (0, 0, -4)),
                'pie.L': add(L, (0.01, 0, 0.03, 5, 0, 0, 0, 0)), 'pie.R': add(R, (-0.01, 0, 0.05, -10, 0, 0, 14, 0)),
                'bra.L': (20, 35, 0), 'ant.L': (30, -10), 'bra.R': (55, -10, 0), 'ant.R': (80, -20)}),
           (10, {'cad': add(G['cad'], (0.012, 0, 0.018, -2, -8, -16)), 'pie.L': add(L, (0.012, 0, 0.045, 0, 0, 0, 0, 0)),
                 'pie.R': add(R, (-0.012, 0, 0.06, -10, 0, 0, 12, 0))}),
           (13, {'cad': add(G['cad'], (0.01, 0, -0.06, 8, -4, -6)), 'pie.L': L, 'pie.R': add(R, (0, 0, 0, 0, 0, 0, 8, 0)),
                 'bra.L': (30, 10, 0), 'ant.L': (50, -20)}),
           (17, {'cad': add(G['cad'], (0.004, 0, -0.03, 4, 0, -2)), 'pie.R': R}),
           (23, G)]
    c.poses(G, seq, mira=(0, 0)); lags_std(c, arms=0, head=1, hands=0)
    return c

def clip_salto_atras(tag):
    """Esquiva hacia atrás en el sitio (sustituye a la rodada: una voltereta con capa larga se atraviesa a sí misma).
    El controlador aporta el desplazamiento hacia atrás entre los fotogramas 8 y 15."""
    G = guardia(tag); c = Clip(f'{tag}_SaltoAtras', 24)
    L, R = G['pie.L'], G['pie.R']
    def pies(z=0.0, p=0.0, t=0.0, y=0.0):
        return {'pie.L': add(L, (0, y, z, p, 0, 0, t, 0)), 'pie.R': add(R, (0, y, z, p, 0, 0, t, 0))}
    seq = [(1, {}),
           (5, {'cad': add(G['cad'], (0, 0.01, -0.07, 10, 0, 0)), 'col': add(G['col'], (6, 0, 0)), **pies(t=12),
                **both({}, bra=(35, 30, 0), ant=(50, -20))}),
           (8, {'cad': add(G['cad'], (0, -0.02, 0.02, -8, 0, 0)), 'col': add(G['col'], (-4, 0, 0)), **pies(t=36)}),
           (11, {'cad': add(G['cad'], (0, -0.03, 0.045, -10, 0, 0)), **pies(z=0.05, p=10, y=0.02),
                 **both({}, bra=(55, 40, 0), ant=(40, -20)), 'cola': add(G.get('cola', (0, 0)), (14, 0))}),
           (15, {'cad': add(G['cad'], (0, -0.01, -0.085, 12, 0, 0)), 'col': add(G['col'], (8, 0, 0)), **pies(),
                 **both({}, bra=(40, 25, 0), ant=(55, -20))}),
           (19, {'cad': add(G['cad'], (0, 0, -0.03, 6, 0, 0)), 'col': G['col'], 'bra.L': G['bra.L'], 'bra.R': G['bra.R'],
                 'ant.L': G['ant.L'], 'ant.R': G['ant.R']}),
           (25, G)]
    if 'cola' not in G:
        for _, p in seq: p.pop('cola', None)
    c.poses(G, seq, mira=(0, 0)); lags_std(c, arms=1, head=1)
    return c

# ------------------------------------------------------------- golpe y muerte
def clip_golpe(tag):
    G = guardia(tag); c = Clip(f'{tag}_Golpe', 20); R0 = G['pie.R']; k = 1.0 if tag == 'Elfo' else 0.8
    seq = [(1, {}),
           (3, {'cad': add(G['cad'], (0, -0.04 * k, 0.01, -8 * k, -6, 4)), 'col': add(G['col'], (-4, -4, 0)), 'pec': add(G['pec'], (-6, -6, 4)),
                'cab': (-8, 14, 4), 'bra.L': add(G['bra.L'], (-15, 22, 0)), 'ant.L': add(G['ant.L'], (-30, 0)), 'mano.L': {'abierta': 1},
                'bra.R': add(G['bra.R'], (-5, 18, 0)), 'ant.R': add(G['ant.R'], (-20, 0)), 'mano.R': {'abierta': 1}, '_mira': None}),
           (5, {'pie.R': add(R0, (0, -0.03, 0.03, -6, 0, 0, 0, 0)), '_mira': None}),
           (7, {'cad': add(G['cad'], (0, -0.06 * k, -0.035, -4 * k, -8, 3)), 'col': add(G['col'], (-3, -2, 0)), 'pec': add(G['pec'], (-4, -3, 2)),
                'cab': (-6, 6, 2), 'pie.R': add(R0, (0, -0.05, 0, 0, 0, 0, 6, 0)), '_mira': None}),
           (11, {'cad': add(G['cad'], (0, -0.04 * k, -0.035, 6, -2, 0)), 'col': add(G['col'], (3, 0, 0)), 'pec': add(G['pec'], (4, 2, 0)),
                 'bra.L': G['bra.L'], 'ant.L': G['ant.L'], 'bra.R': G['bra.R'], 'ant.R': G['ant.R'], 'mano.L': G['mano.L'], 'mano.R': G['mano.R']}),
           (13, {'pie.R': add(R0, (0, -0.03, 0.025, 0, 0, 0, 4, 0))}),
           (16, {'pie.R': R0, 'cad': add(G['cad'], (0, -0.01, -0.01, 2, 0, 0))}),
           (21, G)]
    c.poses(G, seq, mira=(0, 0)); lags_std(c, arms=1, head=0)
    return c

def pie_rigido(tag, side, cad, t=0.0, encoger=0.0):
    """Control del pie que acompaña rígidamente a la cadera: la pierna conserva su relación de reposo (recta).
    encoger acerca el pie a la cadera (rodillas algo flexionadas): deja holgura para apoyarlo en el suelo."""
    from mathutils import Vector
    cfg = CFG[tag]; H = cfg['altura']; rest = cfg['rest']; sx = 1 if side == '.L' else -1
    lx, ly, lz, p, y, r = cad
    hq = rest['hips_q']; dq = hq @ E(p, y, r) @ hq.inverted()   # giro de la cadera en espacio armadura
    hips0 = rest['hips']; pie0 = rest['pie' + side]
    hips1 = hips0 + Vector((lx * H, -ly * H, lz * H))
    tgt = hips1 + dq @ (pie0 - hips0) * (1.0 - encoger)
    d = tgt - pie0; e = dq.to_euler('XYZ')                       # el canal pie usa Rz(sx·giro)·Ry(-sx·alabeo)·Rx(-punta)
    return (sx * d.x / H, -d.y / H, d.z / H, -math.degrees(e.x), sx * math.degrees(e.z), -sx * math.degrees(e.y), t, 0)

def clip_muerte(tag):
    """Impacto, dos tropiezos que juntan los pies y caída rígida de espaldas pivotando sobre los talones.
    Las piernas siguen rectas respecto a la cadera: la capa y la cola no se amontonan sobre ellas."""
    G = guardia(tag); c = Clip(f'{tag}_Muerte', 54); elf = tag == 'Elfo'
    H = CFG[tag]['altura']; Lp = CFG[tag]['rest']['hips'].z      # altura del pivote cadera-talón
    R0, L0 = G['pie.R'], G['pie.L']
    rest = CFG[tag]['rest']
    from mathutils import Vector, Matrix
    piv = Vector((0, (rest['pie.L'].y + rest['pie.R'].y) / 2, 0))   # línea de los talones (lobo: de la bola): el pie apoyado no patina
    def caida(th, yaw=-6, roll=3, extra_z=0.0):
        """Cadera sobre el arco alrededor de la línea de apoyo para un ángulo de caída th (grados)."""
        lift = (0.14 if elf else 0.10) * max(0.0, min(1.0, (th - 50) / 38))  # grosor de la pelvis (y del abrigo debajo) al llegar al suelo
        h1 = piv + Matrix.Rotation(math.radians(-th), 3, 'X') @ (rest['hips'] - piv)
        d = h1 - rest['hips']
        return (0, -d.y / H, (d.z + lift) / H + extra_z, -th, yaw, roll)
    def rigida(f, th, extra=None, **kw):
        cad = caida(th, **kw)
        k = 0.10 * max(0.0, min(1.0, (th - 60) / 28))  # tumbado, las piernas se relajan: holgura para apoyar los pies
        p = {'cad': cad, 'pie.L': pie_rigido(tag, '.L', cad, encoger=k), 'pie.R': pie_rigido(tag, '.R', cad, encoger=k), '_mira': None}
        if extra: p.update(extra)
        seq.append((f, p))
    pie_rest = lambda s: pie_rigido(tag, s, caida(0))
    seq = [(1, {}),
           (4, {'cad': add(G['cad'], (0, -0.05, 0.005, -18, -8, 6)), 'pec': add(G['pec'], (-14, -8, 6)), 'col': add(G['col'], (-8, 0, 0)),
                'cab': (-20, 15, 6), **both({}, mano={'abierta': 1}), 'bra.L': add(G['bra.L'], (-20, 25, 0)), 'bra.R': add(G['bra.R'], (-10, 25, 0)), '_mira': None}),
           (7, {'pie.R': add(R0, (0, -0.02, 0.035, 0, 0, 0, 0, 0)), '_mira': None}),
           (9, {'pie.R': pie_rest('.R'), 'pie.L': add(L0, (0, -0.01, 0.03, 0, 0, 0, 0, 0)), 'cad': (0, -0.03, -0.03, -8, -10, 4),
                'col': (-2, 0, 0), 'pec': (-6, 0, 0), 'cab': (-6, 10, 4), '_mira': None}),
           (12, {'pie.L': pie_rest('.L'), 'cad': (0, -0.02, -0.03, -6, -8, 3), **both({}, bra=(40, 30, 0), ant=(35, -10)), '_mira': None})]
    up = {'col': (6, 0, 0), 'pec': (4, 0, 0), 'cue': (10, 0, 0), 'cab': (12, 0, 0)}   # barbilla recogida al caer
    rigida(15, 8, {**up, **both({}, bra=(50, 50, 0), ant=(30, -10))})
    rigida(19, 28, {**both({}, bra=(30, 90, 0), ant=(25, -10))})
    rigida(22, 52, {**both({}, bra=(10, 105, 0), ant=(20, -10))})
    rigida(24, 74)
    rigida(26, 88, {'col': (0, 0, 0), 'pec': (0, 0, 0), 'cue': (0, 0, 0), 'cab': (-6, 0, 0), **both({}, bra=(-10, 78, 10), ant=(22, -10), mano={'abierta': 1})})
    rigida(29, 84, {'cab': (4, -8, 0)})
    rigida(33, 89, {'cab': (-2, -22, 0), **both({}, bra=(-8, 74, 10), ant=(32, -10), mano={'relajada': 1, 'abierta': 0.4})})
    rigida(40, 88.5, {'cab': (-3, -28, 0)})
    rigida(55, 88.5, {'cab': (-3, -30, 0), **both({}, mano={'relajada': 1})})
    c.poses(G, seq); lags_std(c, arms=2, head=1)
    if not elf:  # la cola queda plana a lo largo del suelo, bajo las rodillas algo flexionadas
        c.lags['cola'] = 3
        for k in (26, 33, 40, 55): c.key('cola', k, (35, 6))
    return c

CLIPS = [clip_guardia, clip_avance, clip_carrera, clip_retroceso, clip_lateral, clip_esquiva, clip_salto_atras,
         clip_ataque, clip_clase, clip_parry, clip_desvio, clip_replica, clip_contra, clip_barrera, clip_canal,
         clip_golpe, clip_muerte]
