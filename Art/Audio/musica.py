# blender -b --python musica.py -- <fluidsynth.exe> <banco .sf2> <salida Resources/AudioCeniza> [carpeta de trabajo]
# Banda sonora de Midnight Ash (re menor): la partitura se escribe aquí como MIDI y FluidSynth la toca con el banco
# orquestal GeneralUser GS. Las pistas en bucle se tocan dos veces y se corta la segunda vuelta: así el final enlaza con
# el principio sin salto (la reverberación de la primera vuelta ya suena al empezar la segunda).
import aud, sys, os, struct, subprocess
import numpy as np

FS, SF2, SAL = sys.argv[sys.argv.index('--') + 1:][:3]
TRAB = sys.argv[sys.argv.index('--') + 4] if len(sys.argv) > sys.argv.index('--') + 4 else os.path.join(os.environ['TEMP'], 'musica_ma')
os.makedirs(SAL, exist_ok=True); os.makedirs(TRAB, exist_ok=True)
SR, PPQ = 48000, 480
rng = np.random.default_rng(1207)

# ------------------------------------------------------------------ armonía
NOTA = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'D#': 3, 'A#': 10, 'A': 9, 'Bb': 10, 'B': 11}
ACORDE = {'Dm': ('D', [0, 3, 7]), 'Bb': ('Bb', [0, 4, 7]), 'Gm': ('G', [0, 3, 7]), 'A': ('A', [0, 4, 7]), 'F': ('F', [0, 4, 7]),
          'C': ('C', [0, 4, 7]), 'Eb': ('Eb', [0, 4, 7]), 'C#dim': ('C#', [0, 3, 6]), 'Asus': ('A', [0, 5, 7]), 'D': ('D', [0, 4, 7])}

def n(nombre):   # 'D4' -> 62
    o = int(nombre[-1]); return 12 * (o + 1) + NOTA[nombre[:-1]]

def raiz(ac, octava=2): return 12 * (octava + 1) + NOTA[ACORDE[ac][0]]

def voces(ac, centro=60, k=3):
    r, iv = NOTA[ACORDE[ac][0]], ACORDE[ac][1]
    pcs = [(r + i) % 12 for i in iv]
    cand = sorted(p for p in range(centro - 12, centro + 13) if p % 12 in pcs)
    return sorted(cand, key=lambda p: abs(p - centro))[:k]

# ------------------------------------------------------------------ MIDI
class Pista:
    def __init__(self, nombre, canal, programa, vol=100, pan=64, rev=60):
        self.nombre, self.canal, self.ev = nombre, canal, []
        self.cc(0, 7, vol); self.cc(0, 10, pan); self.cc(0, 91, rev); self.cc(0, 93, 10)
        if canal != 9: self.ev.append((0, 1, bytes([0xC0 | canal, programa])))
    def cc(self, beat, num, val): self.ev.append((int(beat * PPQ), 0, bytes([0xB0 | self.canal, num, int(np.clip(val, 0, 127))])))
    def nota(self, beat, dur, tono, vel, humano=True):
        dt = int(rng.integers(-6, 7)) if humano else 0; dv = int(rng.integers(-5, 6)) if humano else 0
        a = max(0, int(beat * PPQ) + dt); b = max(a + 10, int((beat + dur) * PPQ) + dt)
        v = int(np.clip(vel + dv, 1, 127))
        self.ev.append((a, 2, bytes([0x90 | self.canal, int(tono), v]))); self.ev.append((b, 0, bytes([0x80 | self.canal, int(tono), 0])))
    def acorde(self, beat, dur, tonos, vel):
        for t in tonos: self.nota(beat, dur, t, vel)
    def rampa(self, b0, b1, v0, v1, num=11):
        for k in range(17): self.cc(b0 + (b1 - b0) * k / 16, num, v0 + (v1 - v0) * k / 16)
    def bytes(self):
        out = b''; previo = 0
        nombre = self.nombre.encode('utf-8'); ev = [(0, -1, b'\xff\x03' + vlq(len(nombre)) + nombre)] + sorted(self.ev, key=lambda e: (e[0], e[1]))
        for t, _, d in ev: out += vlq(t - previo) + d; previo = t
        out += b'\x00\xff\x2f\x00'
        return b'MTrk' + struct.pack('>I', len(out)) + out

def vlq(v):
    b = [v & 0x7F]; v >>= 7
    while v: b.append(0x80 | (v & 0x7F)); v >>= 7
    return bytes(reversed(b))

def escribir_midi(ruta, pistas, tempo):
    t0 = b'\x00\xff\x51\x03' + struct.pack('>I', int(60e6 / tempo))[1:] + b'\x00\xff\x58\x04\x04\x02\x18\x08\x00\xff\x2f\x00'
    datos = b'MThd' + struct.pack('>IHHH', 6, 1, len(pistas) + 1, PPQ) + b'MTrk' + struct.pack('>I', len(t0)) + t0
    for p in pistas: datos += p.bytes()
    open(ruta, 'wb').write(datos)

# ------------------------------------------------------------------ render y mezcla
def tocar(nombre, pistas, tempo, sala=0.8, nivel=0.65):
    mid = os.path.join(TRAB, nombre + '.mid'); wav = os.path.join(TRAB, nombre + '.wav')
    escribir_midi(mid, pistas, tempo)
    subprocess.run([FS, '-ni', '-q', '-g', '0.5', '-r', str(SR), '-O', 'float', '-o', 'synth.polyphony=768',
                    '-o', f'synth.reverb.room-size={sala}', '-o', 'synth.reverb.damp=0.35', '-o', 'synth.reverb.width=1.0',
                    '-o', f'synth.reverb.level={nivel}', '-F', wav, SF2, mid], check=True)
    d = aud.Sound(wav).data(); return d.astype(np.float64)

def master(x, rms_db, pico_db=-1.0):
    x = x / (np.sqrt((x ** 2).mean()) + 1e-9) * 10 ** (rms_db / 20)
    u = 10 ** (pico_db / 20)                      # limitador suave: por encima del 70 % del techo, curva tanh
    a = np.abs(x); k = 0.7 * u
    x = np.where(a > k, np.sign(x) * (k + (u - k) * np.tanh((a - k) / (u - k))), x)
    return x

def guardar(clave, x, kbps=160):
    ruta = os.path.join(SAL, clave + '_1.ogg')
    aud.Sound.buffer(x.astype(np.float32), float(SR)).write(ruta, SR, aud.CHANNELS_STEREO, aud.FORMAT_FLOAT32,
                                                            aud.CONTAINER_OGG, aud.CODEC_VORBIS, kbps * 1000)
    print(f'MUSICA {clave}: {len(x) / SR:.1f} s')

def en_bucle(clave, compas, tempo, construir, rms_db, sala=0.8, nivel=0.65):
    # construir(pistas, desfase) escribe una vuelta empezando en el tiempo desfase (en negras)
    vuelta = compas * 4
    pistas = construir(0) ; construir_2 = construir(vuelta)
    for p, q in zip(pistas, construir_2): p.ev += [e for e in q.ev if e[1] != 1 and not (e[0] == 0 and e[1] == 0)]
    x = tocar(clave, pistas, tempo, sala, nivel)
    L = int(round(vuelta * 60 / tempo * SR)); c = int(0.03 * SR)
    if len(x) < 2 * L + c: x = np.pad(x, ((0, 2 * L + c - len(x)), (0, 0)))
    seg = x[L:2 * L].copy(); w = np.linspace(0, 1, c)[:, None]
    seg[:c] = seg[:c] * w + x[2 * L:2 * L + c] * (1 - w)   # el principio arranca desde lo que seguiría al final: empalme continuo
    guardar(clave, master(seg, rms_db))

def suelto(clave, pistas, tempo, rms_db, sala=0.8, nivel=0.7):
    x = tocar(clave, pistas, tempo, sala, nivel)
    env = np.abs(x).max(axis=1); i = np.where(env > env.max() * 0.003)[0]
    x = x[:i[-1] + int(0.2 * SR)]; f = int(0.3 * SR); x[-f:] *= np.linspace(1, 0, f)[:, None]
    guardar(clave, master(x, rms_db))

def arpegio(p, b, ac, oct_base=3, vel=60, patron=(0, 1, 2, 3, 4, 3, 2, 1), dur=0.5):
    r = raiz(ac, oct_base); iv = ACORDE[ac][1]; tonos = [r + i for i in iv] + [r + 12 + i for i in iv]
    for k, idx in enumerate(patron): p.nota(b + k * dur, dur * 1.8, tonos[idx], vel - (k % 2) * 6)

def melodia(p, b0, notas, vel=80, legato=1.0):
    t = b0
    for nombre, d in notas:
        if nombre != '-': p.nota(t, d * legato, n(nombre), vel)
        t += d

# ------------------------------------------------------------------ Calma: descanso entre oleadas (66 negras, 16 compases)
CALMA = ['Dm', 'Bb', 'Gm', 'A', 'Dm', 'F', 'C', 'A', 'Bb', 'F', 'Gm', 'Dm', 'Bb', 'C', 'A', 'Asus']
MEL_CALMA = [[('A4', 1.5), ('D5', .5), ('F5', 1), ('E5', 1)], [('F5', 2), ('C5', 1), ('D5', 1)], [('E5', 1.5), ('D5', .5), ('C5', 1), ('G4', 1)],
             [('E5', 1), ('C#5', 1), ('A4', 2)], [('F5', 1.5), ('G5', .5), ('F5', 1), ('D5', 1)], [('C5', 2), ('A4', 1), ('C5', 1)],
             [('Bb4', 1.5), ('A4', .5), ('G4', 1), ('Bb4', 1)], [('A4', 4)], [('D5', 1), ('F5', 1), ('A5', 2)],
             [('G5', 1.5), ('F5', .5), ('E5', 1), ('C5', 1)], [('C#5', 2), ('E5', 2)], [('D5', 2), ('C#5', 2)]]

def calma(o):
    cuerdas = Pista('Cuerdas', 0, 49, 96, 54, 80); coro = Pista('Coro', 1, 53, 78, 76, 90); arpa = Pista('Arpa', 2, 46, 92, 40, 70)
    celesta = Pista('Celesta', 3, 8, 84, 84, 85); chelo = Pista('Chelo', 4, 42, 90, 60, 60)
    for c, ac in enumerate(CALMA):
        b = o + c * 4
        cuerdas.acorde(b, 4.1, voces(ac, 62), 62); chelo.nota(b, 4.0, raiz(ac, 2), 70)
        arpegio(arpa, b, ac, 3, 58 if c < 4 else 64)
        if c >= 8: coro.acorde(b, 4.0, voces(ac, 67, 2), 55)
        if c >= 4: melodia(celesta, b, MEL_CALMA[c - 4], 74)
    cuerdas.rampa(o, o + 8, 70, 110); coro.rampa(o + 32, o + 40, 60, 105)
    return [cuerdas, coro, arpa, celesta, chelo]

# ------------------------------------------------------------------ Épica: la oleada (120 negras, 32 compases)
A_ = ['Dm', 'Dm', 'Bb', 'C', 'Dm', 'Dm', 'Gm', 'A']; B_ = ['Dm', 'Bb', 'F', 'C', 'Gm', 'Dm', 'Bb', 'A']
EPICA = A_ + B_ + A_ + B_
TEMA = [[('D4', 1.5), ('A4', .5), ('A4', 1), ('G4', .5), ('F4', .5)], [('F4', 1), ('D4', 1), ('F4', 1), ('Bb4', 1)], [('A4', 2), ('G4', 1), ('F4', 1)],
        [('E4', 1.5), ('G4', .5), ('C5', 2)], [('Bb4', 1.5), ('A4', .5), ('G4', 1), ('D5', 1)], [('A4', 2), ('F4', 1), ('D4', 1)],
        [('D5', 1), ('Bb4', 1), ('C#5', 1), ('E5', 1)], [('E5', 2), ('C#5', 1), ('A4', 1)]]
OST = [0, 0, 12, 0, 0, 0, 7, 0, 0, 0, 12, 0, 7, 0, 10, 7]

def taiko_compas(p, b, lleno, relleno, vel=108):
    golpes = [(0, vel), (1.5, vel - 20), (2, vel - 8), (3, vel - 12), (3.5, vel - 25)] + ([(0.75, vel - 30), (2.75, vel - 28)] if lleno else [])
    if relleno: golpes = [g for g in golpes if g[0] < 3] + [(3 + k * 0.25, vel - 30 + k * 8) for k in range(4)]
    for t, v in golpes: p.nota(b + t, 0.5, 50 if t % 1 == 0 else 45, v)

def epica(o):
    ost = Pista('Ostinato', 0, 48, 104, 50, 50); bajo = Pista('Contrabajo', 1, 43, 100, 64, 40); taiko = Pista('Taiko', 2, 116, 118, 64, 45)
    timp = Pista('Timbales', 3, 47, 100, 70, 55); metal = Pista('Metales', 4, 61, 92, 74, 65); trompas = Pista('Trompas', 5, 60, 110, 58, 70)
    coro = Pista('Coro', 6, 52, 92, 80, 90); trem = Pista('Tremolo', 7, 44, 80, 90, 75); tromb = Pista('Trombones', 8, 57, 96, 44, 60)
    plat = Pista('Platillos', 9, 0, 96, 64, 80)
    for c, ac in enumerate(EPICA):
        b = o + c * 4; sec = c // 8; r = raiz(ac, 2)
        for k, iv in enumerate(OST):
            acento = k in (0, 3, 6, 8, 11, 14)
            ost.nota(b + k * 0.25, 0.2, r + 12 + iv, 96 if acento else 70)
        bajo.nota(b, 1.9, r, 92); bajo.nota(b + 2, 1.9, r, 86)
        taiko_compas(taiko, b, sec % 2 == 1, c % 8 == 7)
        timp.nota(b, 0.9, r + 12, 100); timp.nota(b + 2, 0.9, r + 12 if c % 2 else r + 19, 90)
        if c % 8 == 7: [timp.nota(b + 3 + k * 0.125, 0.12, r + 12, 70 + k * 6) for k in range(8)]
        if c % 8 == 0: plat.nota(b, 2, 49, 108 if sec else 92)
        if sec == 0 and c >= 4: metal.acorde(b, 3.9, voces(ac, 57), 78)
        if sec in (1, 3):
            metal.acorde(b, 0.9, voces(ac, 57), 100); metal.acorde(b + 2.5, 0.9, voces(ac, 57), 92)
            melodia(trompas, b, TEMA[c % 8], 104 if sec == 1 else 112)
            if sec == 3: melodia(trompas, b, [(f'{x[:-1]}{int(x[-1]) + 1}' if x != '-' else x, d) for x, d in TEMA[c % 8]], 92)
            trem.acorde(b, 4.0, voces(ac, 76), 70)
        if sec >= 1: coro.acorde(b, 4.0, voces(ac, 64), 72 if sec < 3 else 88)
        if sec == 2: tromb.nota(b, 3.8, r + 12 + (7 if c % 2 else 0), 88)
    trem.rampa(o + 32, o + 64, 70, 110); coro.rampa(o + 96, o + 128, 80, 120)
    return [ost, bajo, taiko, timp, metal, trompas, coro, trem, tromb, plat]

# ------------------------------------------------------------------ Jefe: el guardián (138 negras, 24 compases)
JEFE = ['Dm', 'Eb', 'Dm', 'C#dim', 'Dm', 'Bb', 'Eb', 'A'] * 3
AMENAZA = [[('D5', 2), ('Eb5', 2)], [('D5', 1), ('C#5', 1), ('D5', 2)], [('F5', 1.5), ('Eb5', .5), ('D5', 2)], [('C#5', 4)],
           [('D5', 1), ('F5', 1), ('A5', 2)], [('Bb5', 2), ('A5', 1), ('F5', 1)], [('G5', 1.5), ('F5', .5), ('Eb5', 2)], [('C#5', 2), ('E5', 2)]]

def jefe(o):
    trem = Pista('Tremolo', 0, 44, 96, 70, 70); grave = Pista('MetalGrave', 1, 57, 104, 50, 45); tuba = Pista('Tuba', 2, 58, 100, 64, 40)
    taiko = Pista('Taiko', 3, 116, 120, 64, 45); tom = Pista('Toms', 4, 117, 100, 54, 50); coro = Pista('Coro', 5, 52, 100, 78, 85)
    campana = Pista('Campana', 6, 14, 86, 86, 95); trompas = Pista('Trompas', 7, 60, 112, 60, 70); plat = Pista('Platillos', 9, 0, 100, 64, 80)
    timp = Pista('Timbales', 8, 47, 104, 70, 55)
    for c, ac in enumerate(JEFE):
        b = o + c * 4; sec = c // 8; r = raiz(ac, 2)
        trem.acorde(b, 4.0, voces(ac, 70, 4), 76 + sec * 8)
        for k in range(8):
            t = r + (1 if (k in (4, 5) and ac == 'Dm') else 0)
            grave.nota(b + k * 0.5, 0.35, t + 12, 96 if k % 4 == 0 else 78); tuba.nota(b + k * 0.5, 0.35, t, 90 if k % 2 == 0 else 72)
        for t, v in [(0, 118), (0.5, 70), (1, 100), (1.5, 74), (2, 112), (2.5, 72), (3, 104), (3.25, 80), (3.5, 96), (3.75, 88)]:
            taiko.nota(b + t, 0.4, 50, v)
        if c % 4 == 3: [tom.nota(b + 2 + k * 0.25, 0.25, 50 - k, 80 + k * 5) for k in range(8)]
        coro.acorde(b, 0.75, voces(ac, 64, 3), 96); coro.acorde(b + 2, 0.75, voces(ac, 64, 3), 90)
        if sec == 2: coro.acorde(b + 0.75, 1.2, voces(ac, 69, 2), 80)
        if c % 2 == 0: campana.nota(b, 3.5, n('D5'), 92)
        if sec >= 1: melodia(trompas, b, AMENAZA[c % 8], 108 + (8 if sec == 2 else 0))
        timp.nota(b, 0.5, r + 12, 104)
        if c % 8 == 7: [timp.nota(b + 2 + k * 0.125, 0.12, r + 12, 70 + k * 3) for k in range(16)]
        if c % 8 == 0: plat.nota(b, 2, 49, 110)
    return [trem, grave, tuba, taiko, tom, coro, campana, trompas, plat, timp]

# ------------------------------------------------------------------ Menú (72 negras, 16 compases)
MENU = ['Dm', 'Bb', 'F', 'C', 'Gm', 'Dm', 'Eb', 'A', 'Dm', 'Bb', 'F', 'C', 'Gm', 'Bb', 'A', 'A']
MEL_MENU = [[('A4', 2), ('D5', 2)], [('F5', 1.5), ('E5', .5), ('D5', 2)], [('C5', 2), ('A4', 2)], [('G4', 1), ('A4', 1), ('C5', 2)],
            [('Bb4', 2), ('D5', 2)], [('A4', 3), ('F4', 1)], [('G4', 2), ('Bb4', 2)], [('A4', 4)]]

def menu(o):
    cuerdas = Pista('Cuerdas', 0, 49, 96, 54, 85); coro = Pista('Coro', 1, 52, 92, 70, 95); arpa = Pista('Arpa', 2, 46, 86, 40, 70)
    campana = Pista('Campana', 3, 14, 78, 90, 100); bajo = Pista('Contrabajo', 4, 43, 92, 64, 50)
    for c, ac in enumerate(MENU):
        b = o + c * 4
        cuerdas.acorde(b, 4.1, voces(ac, 60, 4), 64); bajo.nota(b, 4.0, raiz(ac, 2), 72)
        arpegio(arpa, b, ac, 3, 56, (0, 2, 4, 5, 4, 2, 1, 2))
        melodia(coro, b, MEL_MENU[c % 8], 70 if c < 8 else 82, 1.02)
        if c % 4 == 0: campana.nota(b, 4, n('D4') if c % 8 == 0 else n('A3'), 84)
    cuerdas.rampa(o + 32, o + 48, 80, 115)
    return [cuerdas, coro, arpa, campana, bajo]

# ------------------------------------------------------------------ golpes musicales (sin bucle)
def inicio():
    trompas = Pista('Trompas', 0, 60, 120, 60, 70); metal = Pista('Metales', 1, 61, 110, 70, 65); taiko = Pista('Taiko', 2, 116, 122, 64, 50)
    timp = Pista('Timbales', 3, 47, 110, 70, 60); plat = Pista('Platillos', 9, 0, 110, 64, 80); coro = Pista('Coro', 4, 52, 100, 80, 90)
    melodia(trompas, 0, [('D4', .75), ('A4', .25), ('D5', 3)], 118)
    metal.acorde(1, 3, voces('Dm', 57, 4), 110); coro.acorde(1, 3, voces('Dm', 64, 3), 100)
    for k in range(12): timp.nota(k * 0.083, 0.08, 50, 60 + k * 5)
    for t, v in [(1, 127), (2, 110), (2.5, 100), (3, 120)]: taiko.nota(t, 0.5, 50, v)
    plat.nota(1, 3, 49, 118)
    return [trompas, metal, taiko, timp, plat, coro]

def superada():
    coro = Pista('Coro', 0, 52, 104, 70, 95); cuerdas = Pista('Cuerdas', 1, 49, 100, 54, 85); arpa = Pista('Arpa', 2, 46, 100, 40, 80)
    trompas = Pista('Trompas', 3, 60, 100, 60, 75); campana = Pista('Campana', 4, 14, 86, 88, 100)
    for k, t in enumerate([n('D4'), n('F4'), n('A4'), n('D5'), n('F5'), n('A5'), n('D6')]): arpa.nota(k * 0.12, 2, t, 80)
    cuerdas.acorde(0, 2, voces('Bb', 62, 4), 80); cuerdas.acorde(2, 4, voces('D', 62, 4), 90)
    coro.acorde(2, 4, voces('D', 67, 3), 96); melodia(trompas, 0, [('F4', 1), ('G4', 1), ('F#4', 4)], 96); campana.nota(2, 4, n('D5'), 90)
    return [coro, cuerdas, arpa, trompas, campana]

def derrota():
    cuerdas = Pista('Cuerdas', 0, 48, 104, 54, 85); bajo = Pista('Contrabajo', 1, 43, 104, 64, 60); coro = Pista('Coro', 2, 53, 90, 76, 95)
    campana = Pista('Campana', 3, 14, 90, 88, 100); timp = Pista('Timbales', 4, 47, 100, 70, 60)
    for k, t in enumerate(['A3', 'G#3', 'G3', 'F#3', 'F3', 'E3', 'D3']): cuerdas.nota(k * 0.5, 0.55, n(t), 90 - k * 4); bajo.nota(k * 0.5, 0.55, n(t) - 12, 92)
    coro.acorde(3.5, 4, voces('Dm', 60, 3), 80); campana.nota(3.5, 4, n('D4'), 96); timp.nota(3.5, 2, n('D3'), 110)
    return [cuerdas, bajo, coro, campana, timp]

en_bucle('Musica_Calma', 16, 66, calma, -21, 0.85, 0.75)
en_bucle('Musica_Epica', 32, 120, epica, -16, 0.75, 0.55)
en_bucle('Musica_Jefe', 24, 138, jefe, -15.5, 0.75, 0.55)
en_bucle('Musica_Menu', 16, 72, menu, -20, 0.9, 0.8)
suelto('Musica_Inicio', inicio(), 120, -15)
suelto('Musica_Superada', superada(), 80, -18)
suelto('Musica_Derrota', derrota(), 70, -18)
