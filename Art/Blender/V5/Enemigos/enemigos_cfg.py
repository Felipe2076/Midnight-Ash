# Configuración de animación de los enemigos (misma convención que personajes.py / anim_lib.py).
from personajes import pie0

# El Necrófago ya tiene los dedos algo cerrados en reposo: las formas se suman a esa curva.
MANOS_NECRO = {
    'relajada': dict(dedos={'Index': (-6, -8, -6), 'Middle': (-8, -10, -6), 'Ring': (-10, -12, -8), 'Little': (-12, -14, -8)},
                     pulgar=(-2, -6, -4), abrir=1),
    'puño': dict(dedos=(-62, -78, -55), pulgar=(-20, -32, -30), abrir=-1),
    'abierta': dict(dedos=(14, 18, 16), pulgar=(10, 8, 6), abrir=7, pulgar_abrir=8),
    'garra': dict(dedos=(-18, -30, -30), pulgar=(-6, -18, -16), abrir=8, pulgar_abrir=4),
    'colgando': dict(dedos={'Index': (-2, -4, -4), 'Middle': (-3, -5, -4), 'Ring': (-5, -7, -5), 'Little': (-7, -9, -6)},
                     pulgar=(0, -3, -2), abrir=3),
}

# Postura base: encorvado, la cabeza colgando ladeada, brazos muertos, el peso sobre la pierna sana (la derecha).
BASE_NECRO = {
    'cad': (-0.012, 0, -0.012, 5, 4, -3), 'col': (4, -2, 2), 'pec': (6, -2, 1), 'cue': (0, 0, 4), 'cab': (2, 6, 12),
    'hom.L': (2, 0), 'hom.R': (4, 0),
    'bra.L': (4, 8, 0), 'bra.R': (8, 7, 0),
    'ant.L': (10, 0), 'ant.R': (16, 0),
    'mun.L': (6, 0, 0), 'mun.R': (8, 0, 0),
    'mano.L': {'colgando': 1}, 'mano.R': {'relajada': 1},
    'pie.L': pie0(x=0.01, y=0.03, yaw=14), 'pie.R': pie0(y=-0.02, yaw=6),
    'mand': (4, -2), 'panza': (1.0, 0), 'panzab': (1.0, 0),
}

CFG = {
    'Necrofago': dict(
        altura=1.75, manos=MANOS_NECRO, base=BASE_NECRO,
        resortes={'oreja': [(180, 10)], 'panza': [(150, 13)],
                  'cadena': [(90, 6), (80, 5.5), (75, 5), (65, 4.5)]},
        cadenas={'panza': [['Panza']],  # la barriga baja no rebota: descansa sobre los muslos
                 'cadena': [[f'Cadena.{i}' for i in range(1, 5)]]},
        # la cadena cuelga y se queda tendida (dirección de reposo en el mundo); los cabos cuelgan algo
        gravedad={'cadena': (0.55, 0.7, 0.8, 0.9)},
        limite={'cadena': (12, 18, 18, 18)}),  # medido: giro sin cruce entre eslabones enganchados  # giro máximo de cada eslabón respecto al anterior (grados)
}

# El Sombriente: tres dedos de hueso y pulgar; la garra es la última falange.
MANOS_SOMB = {
    'relajada': dict(dedos=(-8, -12, -6), pulgar=(-4, -8, -4), abrir=7),  # en reposo las yemas se tocan: siempre algo abiertos
    'garra': dict(dedos=(-24, -34, -22), pulgar=(-8, -18, -12), abrir=10, pulgar_abrir=6),
    'abierta': dict(dedos=(10, 8, 4), pulgar=(-2, -4, -2), abrir=12, pulgar_abrir=0),
    'puño': dict(dedos=(-38, -46, -20), pulgar=(-12, -20, -12), abrir=7),  # las garras largas no se cruzan al cerrar
}
# Postura base: flota encorvado, la cabeza adelantada, los brazos larguísimos colgando y el velo cayendo.
BASE_SOMB = {
    'cad': (0, 0, 0.012, 4, 0, 0), 'col': (6, 0, 0), 'pec': (8, 0, 0), 'cue': (-6, 0, 0), 'cab': (-4, 0, 0),
    'hom.L': (4, 0), 'hom.R': (4, 0),
    'bra.L': (8, 6, 0), 'bra.R': (8, 6, 0), 'ant.L': (18, 0), 'ant.R': (18, 0),
    'mun.L': (6, 0, 0), 'mun.R': (6, 0, 0),
    'mano.L': {'relajada': 1}, 'mano.R': {'relajada': 1}, 'velo': (0, 0),
}
CFG['Sombriente'] = dict(altura=2.2, manos=MANOS_SOMB, base=BASE_SOMB,
                         resortes={'faldon': [(70, 7), (55, 5.5), (45, 4.5), (40, 4)]},
                         gravedad={'faldon': (0.0, 0.25, 0.35, 0.35)})  # el velo de sombra pesa poco: flota y ondea

# pares de regiones que también se comprueban (además de los del elfo y el lobo)
EXTRA_PARES = {'Necrofago': [('pierna.L', 'tronco'), ('pierna.R', 'tronco'), ('cadena', 'pierna.L'), ('cadena', 'pierna.R'),
                             ('cabo', 'pierna.R'), ('cabo', 'pierna.L'), ('brazo.L', 'cabo'), ('brazo.R', 'cabo'), ('cabeza', 'tronco')]}
# nombre de cada pieza (isla de la malla) por su número de vértices
ISLAS = {'Necrofago': {3462: 'chaleco', 3352: 'lino', 2532: 'pantalon', 552: 'cuerda', 256: 'grillete', 96: 'nudo', 63: 'cabo',
                       84: 'cadena', 30: 'garra', 24: 'diente'},
         'Sombriente': {4032: 'enagua', 682: 'tira', 248: 'jiron', 14: 'garra', 12: 'pua'}}
