# Configuración de personajes y posturas base para la animación V4.
# Ángulos en grados; ver convenciones en anim_lib.py.

MANOS_ELFO = {
    'relajada': dict(dedos={'Index': (-10, -14, -8), 'Middle': (-14, -18, -10), 'Ring': (-18, -22, -12), 'Little': (-22, -26, -14)},
                     pulgar=(-4, -10, -8), abrir=2),
    'puño': dict(dedos=(-80, -100, -70), pulgar=(-25, -40, -45), abrir=-1),
    'abierta': dict(dedos=(4, 2, 0), pulgar=(10, 4, 0), abrir=9, pulgar_abrir=8),
    'conjuro': dict(dedos={'Index': (-2, -6, -4), 'Middle': (-6, -10, -6), 'Ring': (-12, -16, -10), 'Little': (-16, -20, -12)},
                    pulgar=(6, -6, -4), abrir=11, pulgar_abrir=10),
    'garra': dict(dedos=(-28, -48, -42), pulgar=(-10, -25, -22), abrir=9),
    'señal': dict(dedos={'Index': (0, 0, 0), 'Middle': (-4, -2, 0), 'Ring': (-75, -95, -65), 'Little': (-80, -95, -65)},
                  pulgar=(-20, -30, -30), abrir=3),
    # agarre de las armas (Armas/agarre.py): cada falange toca un mango de 1,4 cm de radio sin atravesarlo
    'empuñe': dict(dedos={'Index': (-7.5, -45.9, -35.1), 'Middle': (-28.5, -49.7, -76.0), 'Ring': (-46.5, -39.5, -30.2), 'Little': (-34.5, -29.3, -85)},
                   pulgar=(0.9, 1.5, 1.5), abrir=0, pulgar_abrir=20),
}
MANOS_LOBO = {
    'relajada': dict(dedos=(-16, -24, -20), pulgar=(-8, -14, -10), abrir=3),
    'puño': dict(dedos=(-70, -85, -60), pulgar=(-22, -35, -35), abrir=-2),
    'abierta': dict(dedos=(2, -4, -6), pulgar=(8, 0, 0), abrir=10, pulgar_abrir=10),
    'garra': dict(dedos=(-22, -40, -45), pulgar=(-6, -22, -20), abrir=12, pulgar_abrir=6),
    'conjuro': dict(dedos=(-10, -20, -20), pulgar=(0, -10, -10), abrir=8),
    'señal': dict(dedos={'Index': (0, -6, -8), 'Middle': (-65, -80, -60), 'Ring': (-70, -85, -60)}, pulgar=(-20, -30, -30)),
}

# Postura base (relajada) de cada personaje: se mezcla bajo cada pose.
def pie0(x=0, y=0, z=0, p=0, yaw=0, roll=0, t=0, d=0):
    return (x, y, z, p, yaw, roll, t, d)

BASE_ELFO = {
    'cad': (0, 0, -0.008, 2, 0, 0), 'col': (1, 0, 0), 'pec': (-3, 0, 0), 'cue': (2, 0, 0), 'cab': (1, 0, 0),
    'hom.L': (0, -4), 'hom.R': (0, -4),
    'bra.L': (6, -17, 0), 'bra.R': (6, -17, 0),  # mangas acampanadas: sin rozar el abrigo
    'ant.L': (14, -10), 'ant.R': (14, -10),
    'mun.L': (0, 4, 0), 'mun.R': (0, 4, 0),
    'mano.L': {'relajada': 1}, 'mano.R': {'relajada': 1},
    'pie.L': pie0(yaw=6), 'pie.R': pie0(yaw=6),
}
BASE_LOBO = {
    'cad': (0, -0.01, -0.03, 8, 0, 0), 'col': (6, 0, 0), 'pec': (6, 0, 0), 'cue': (-8, 0, 0), 'cab': (-10, 0, 0),
    'hom.L': (6, 0), 'hom.R': (6, 0),
    'bra.L': (16, -18, 0), 'bra.R': (16, -18, 0),
    'ant.L': (28, 0), 'ant.R': (28, 0),
    'mun.L': (6, 0, 0), 'mun.R': (6, 0, 0),
    'mano.L': {'relajada': 1}, 'mano.R': {'relajada': 1},
    'pie.L': pie0(yaw=8), 'pie.R': pie0(yaw=8),
    'cola': (-6, 0),
}

CFG = {
    'Elfo': dict(altura=1.8, manos=MANOS_ELFO, base=BASE_ELFO, agarre='mano.R',  # empuña con la derecha en todos los clips
                 resortes={'faldon': [(170, 17), (145, 14), (125, 12)], 'cola': [(110, 9)], 'pelo': [(240, 24)], 'oreja': [(260, 18)]},
                 faldon_ang={'F.L': 35, 'L.L': 95, 'B.L': 155, 'B.R': -155, 'L.R': -95, 'F.R': -35}),
    'Lobo': dict(altura=2.1, manos=MANOS_LOBO, base=BASE_LOBO,
                 resortes={'faldon': [(150, 15), (130, 13), (115, 11)], 'cola': [(90, 7.5), (80, 6.5), (70, 5.5)], 'pelo': [(240, 24)], 'oreja': [(220, 14)]},
                 faldon_ang={'F.L': 18, 'F.R': -18}),
}

TEST_POSES = ['base', 'brazos_adelante', 'brazos_arriba', 'codo', 'tronco', 'pies']
def test_pose(tag, name):
    b = dict(CFG[tag]['base'])
    if name == 'base': return b, '3q'
    if name == 'brazos_adelante': return {**b, 'bra.L': (60, -30, 0), 'bra.R': (60, -30, 0), 'ant.L': (10, 0), 'ant.R': (10, 0)}, 'side'
    if name == 'brazos_arriba': return {**b, 'bra.L': (0, 40, 0), 'bra.R': (0, 40, 0), 'ant.L': (0, 0), 'ant.R': (0, 0), 'mano.L': {'abierta': 1}, 'mano.R': {'puño': 1}}, 'front'
    if name == 'codo': return {**b, 'bra.L': (20, -25, 0), 'ant.L': (100, 0), 'mun.L': (30, 0, 0), 'bra.R': (20, -25, 40), 'ant.R': (100, 0)}, '3q'
    if name == 'tronco': return {**b, 'col': (15, 20, 0), 'pec': (10, 15, 0), 'cab': (0, 30, 0), 'cad': (0.05, 0, -0.03, 0, 0, 10)}, 'front'
    if name == 'pies': return {**b, 'pie.L': pie0(y=0.12, p=20, yaw=6), 'pie.R': pie0(y=-0.1, t=30, yaw=6), 'cad': (0, 0, -0.03, 0, 0, 0)}, 'side'
    raise KeyError(name)
