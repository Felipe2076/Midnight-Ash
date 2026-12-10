# blender -b --python sonidos.py -- <carpeta de descargas> <salida Resources/AudioCeniza>
# Prepara todos los efectos del juego: voces grabadas (packs CC0, ver Assets/MidnightAsh/Audio/CREDITOS.md) recortadas,
# normalizadas y con el tono de cada criatura, y los efectos que no son voz sintetizados aquí (armas, magia, fuego...).
# Cada clave sale en variantes Clave_1.ogg, Clave_2.ogg...: AudioCapilla elige una al azar en cada uso.
import aud, sys, os, glob
import numpy as np

SR = 48000
DESC, SAL = sys.argv[sys.argv.index('--') + 1:][:2]
os.makedirs(SAL, exist_ok=True)
rng = np.random.default_rng(20261209)
cuenta = {}

# ------------------------------------------------------------------ utilidades
def cargar(ruta):
    d = aud.Sound(ruta).resample(SR, False).data()
    return (d.mean(axis=1) if d.ndim == 2 else d).astype(np.float64)

def recortar(x, umbral_db=-42):
    env = np.abs(x); u = env.max() * 10 ** (umbral_db / 20)
    i = np.where(env > u)[0]
    if len(i) == 0: return x
    a = max(0, i[0] - int(0.01 * SR)); b = min(len(x), i[-1] + int(0.06 * SR))
    return x[a:b]

def fundidos(x, ent=0.004, sal=0.04):
    x = x.copy(); a = min(len(x) // 2, int(ent * SR)); b = min(len(x) // 2, int(sal * SR))
    if a: x[:a] *= np.linspace(0, 1, a)
    if b: x[-b:] *= np.linspace(1, 0, b) ** 2
    return x

def normalizar(x, pico_db=-1.0):
    return x / (np.abs(x).max() + 1e-9) * 10 ** (pico_db / 20)

def tono(x, factor):
    # cambia tono y velocidad a la vez (como una cinta): voces de criatura más graves o más agudas
    if abs(factor - 1) < 1e-3: return x
    n = int(len(x) / factor); t = np.linspace(0, len(x) - 1, n)
    return np.interp(t, np.arange(len(x)), x)

def filtro(x, bajo=None, alto=None):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); g = np.ones_like(f)
    if bajo: g *= 1 / np.sqrt(1 + (f / bajo) ** 4)          # paso bajo suave
    if alto: g *= 1 / np.sqrt(1 + (alto / np.maximum(f, 1)) ** 4)
    return np.fft.irfft(X * g, len(x))

def eco(x, cola=1.2, mezcla=0.3, oscuro=4000):
    n = int(cola * SR); t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t / (cola / 6.9)); ir = filtro(ir, bajo=oscuro); ir[0] += 0
    y = np.fft.irfft(np.fft.rfft(np.pad(x, (0, n))) * np.fft.rfft(np.pad(ir, (0, len(x)))), len(x) + n)
    y = y / (np.abs(y).max() + 1e-9) * np.abs(x).max()
    return np.pad(x, (0, n)) * (1 - mezcla) + y * mezcla

def segmentos(x, min_s=0.35, max_s=2.2, umbral_db=-30, hueco_s=0.12):
    env = np.convolve(np.abs(x), np.ones(480) / 480, 'same'); u = env.max() * 10 ** (umbral_db / 20)
    activo = env > u; partes = []; i = 0; n = len(x); hueco = int(hueco_s * SR)
    while i < n:
        if not activo[i]: i += 1; continue
        j = i; silencio = 0
        while j < n and silencio < hueco: silencio = 0 if activo[j] else silencio + 1; j += 1
        if min_s * SR <= j - i: partes.append(x[i:min(j, i + int(max_s * SR))])
        i = j
    return partes

def mezclar(*capas):
    n = max(len(c) for c in capas); y = np.zeros(n)
    for c in capas: y[:len(c)] += c
    return y

def escribir(clave, x, pico_db=-1.0, kbps=96):
    x = normalizar(fundidos(x), pico_db).astype(np.float32)
    cuenta[clave] = cuenta.get(clave, 0) + 1
    ruta = os.path.join(SAL, f'{clave}_{cuenta[clave]}.ogg')
    aud.Sound.buffer(x[:, None], float(SR)).write(ruta, SR, aud.CHANNELS_MONO, aud.FORMAT_FLOAT32,
                                                   aud.CONTAINER_OGG, aud.CODEC_VORBIS, kbps * 1000)

def bucle(x, cruce=1.0):
    # bucle sin corte: el final se funde con el principio
    c = int(cruce * SR); y = x[:-c].copy(); y[:c] = y[:c] * np.linspace(0, 1, c) + x[-c:] * np.linspace(1, 0, c)
    return y

def voz(ruta, clave, factor=1.0, pico=-1.0, eco_mezcla=0.0, bajo=None, alto=None):
    x = recortar(cargar(ruta)); x = tono(x, factor)
    if bajo or alto: x = filtro(x, bajo, alto)
    if eco_mezcla: x = eco(x, 1.4, eco_mezcla, 3500)
    escribir(clave, x, pico)

def D(*partes): return os.path.join(DESC, *partes)

# ------------------------------------------------------------------ síntesis
t_ = lambda dur: np.arange(int(dur * SR)) / SR

def svf_banda(x, frec, q=1.0):
    # filtro de estado variable con frecuencia que cambia muestra a muestra (para los silbidos)
    y = np.zeros_like(x); lp = bp = 0.0
    for i in range(len(x)):
        f = 2 * np.sin(np.pi * min(frec[i], SR / 6) / SR)
        hp = x[i] - lp - bp / q; bp += f * hp; lp += f * bp; y[i] = bp
    return y

def silbido(dur, f_ini, f_pico, f_fin, cuerpo=0.0):
    n = int(dur * SR); u = np.linspace(0, 1, n); pico = 0.42
    frec = np.where(u < pico, f_ini * (f_pico / f_ini) ** (u / pico), f_pico * (f_fin / f_pico) ** ((u - pico) / (1 - pico)))
    env = np.where(u < pico, (u / pico) ** 1.6, ((1 - u) / (1 - pico)) ** 2.2)
    y = svf_banda(rng.standard_normal(n), frec, 1.6) * env
    if cuerpo: y += filtro(rng.standard_normal(n), bajo=250) * env * cuerpo
    return y

def golpe_sordo(dur=0.16, f0=95, f1=42, ruido=0.6):
    t = t_(dur); fase = 2 * np.pi * np.cumsum(np.linspace(f0, f1, len(t))) / SR
    return np.sin(fase) * np.exp(-t / (dur / 4)) + filtro(rng.standard_normal(len(t)), bajo=1800) * np.exp(-t / 0.02) * ruido

def metal(dur=1.3, base=None):
    t = t_(dur); base = base or rng.uniform(480, 620); y = np.zeros(len(t))
    for k, (m, a, d) in enumerate([(1, 1, .9), (2.76, .7, .6), (4.21, .5, .45), (5.93, .35, .32), (8.17, .25, .22), (11.3, .15, .15)]):
        y += a * np.sin(2 * np.pi * base * m * rng.uniform(.99, 1.01) * t + rng.uniform(0, 6)) * np.exp(-t / (d * dur / 1.3))
    y += filtro(rng.standard_normal(len(t)), alto=2500) * np.exp(-t / 0.006) * 1.5
    return y

def chispas(dur, densidad=60, f_lo=2500, f_hi=7000):
    y = np.zeros(int(dur * SR))
    for _ in range(int(densidad * dur)):
        i = rng.integers(0, len(y) - 2400); f = rng.uniform(f_lo, f_hi); d = rng.uniform(0.01, 0.05)
        tt = np.arange(2400) / SR; y[i:i + 2400] += np.sin(2 * np.pi * f * tt) * np.exp(-tt / d) * rng.uniform(.2, 1)
    return y

def crepitar(dur, densidad=35):
    y = np.zeros(int(dur * SR))
    for _ in range(int(densidad * dur)):
        i = rng.integers(0, len(y) - 600); c = rng.standard_normal(600) * np.exp(-np.arange(600) / rng.uniform(15, 80))
        y[i:i + 600] += c * rng.uniform(.1, 1) ** 2
    return filtro(y, bajo=6000, alto=400)

def zumbido(dur, f0, f1):
    t = t_(dur); fase = 2 * np.pi * np.cumsum(np.geomspace(f0, f1, len(t))) / SR
    return np.sin(fase + 2 * np.sin(fase * 0.5))

def campanas(notas, sep=0.09, dur=1.4):
    y = np.zeros(int((sep * len(notas) + dur) * SR))
    for k, f in enumerate(notas):
        t = t_(dur); s = sum(a * np.sin(2 * np.pi * f * m * t) for m, a in [(1, 1), (2.01, .4), (3.03, .18), (4.1, .08)]) * np.exp(-t / 0.45)
        i = int(k * sep * SR); y[i:i + len(s)] += s
    return y

# ------------------------------------------------------------------ elfo (voz 3 del pack de gritos masculinos)
V = lambda n: D('voces_elfo', 'extraido', f'{n}.wav') if os.path.exists(D('voces_elfo', 'extraido', f'{n}.wav')) else glob.glob(D('voces_elfo', 'extraido', '**', f'{n}.wav'), recursive=True)[0]
for n in ['3grunt1', '3grunt2', '3grunt4', '3grunt5', '3yell3', '3yell4']: voz(V(n), 'Elfo_Esfuerzo', pico=-4)
for n in ['3yell5', '3yell8', '3yell12']: voz(V(n), 'Elfo_Golpe', pico=-3)
for n in ['3yell7', '3yell14', '3yell11', '3yell15', '3grunt3', '3grunt6']: voz(V(n), 'Elfo_Dolor', pico=-2)
for n in ['3yell1', '3yell9', '3yell6']: voz(V(n), 'Elfo_Muerte', pico=-1.5)
jad = recortar(cargar(D('jadeo', 'breathing tired.wav')), -50)
escribir('Elfo_Cansado', filtro(jad, alto=120), -9); escribir('Elfo_Cansado', filtro(tono(jad, 1.06), alto=120), -9)

# ------------------------------------------------------------------ Necrófago (pack de zombis, más grave)
Z = lambda n: glob.glob(D('necrofago', 'extraido', '**', f'zombie-{n}.wav'), recursive=True)[0]
for n in [1, 2, 4, 9, 12, 15, 23, 8]: voz(Z(n), 'Necro_Gemido', 0.88, -6)
for n in [3, 5, 6, 7, 11, 13]: voz(Z(n), 'Necro_Dolor', 0.9, -3)
for n in [10, 14, 22, 24]: voz(Z(n), 'Necro_Ataque', 0.86, -3)
for n in [16, 17]: voz(Z(n), 'Necro_Grito', 0.84, -1)
for n in [18, 21, 19, 20]: voz(Z(n), 'Necro_Muerte', 0.85, -2)
for k in range(2):   # la mecha: chisporroteo que crece antes de reventar
    d = 1.7; u = np.linspace(0, 1, int(d * SR))
    escribir('Necro_Mecha', (crepitar(d, 140) * 0.8 + filtro(rng.standard_normal(len(u)), 7000, 2500) * 0.25) * (0.25 + 0.75 * u ** 1.5), -6)
for k in range(2):   # el estallido: golpe grave, ruido que se oscurece y escombros
    d = 1.9; t = t_(d); ruido = rng.standard_normal(len(t))
    cuerpo = mezclar(filtro(ruido * np.exp(-t / 0.35), bajo=1400 - 300 * k), golpe_sordo(0.8, 70, 28, 0) * 1.4)
    escribir('Necro_Estallido', mezclar(cuerpo, crepitar(d, 50) * np.exp(-t / 0.6) * 0.6), -0.5)

# ------------------------------------------------------------------ guardián lobo (bestias, oso y gruñidos)
L = lambda n: glob.glob(D('lobo', 'extraido', '**', f'{n}.wav'), recursive=True)[0]
for n in ['Beast Growl 1', 'Beast Growl 2', 'Beast Growl 3', 'Beast Growl 4', 'Beast Growl 5']: voz(L(n), 'Lobo_Grunido', 0.82, -5)
for f in sorted(glob.glob(D('lobo_oso', 'extraido', '**', '*.ogg'), recursive=True)): voz(f, 'Lobo_Grunido', 0.9, -5)
rugidos = segmentos(cargar(D('lobo_snarls', 'monster-snarl-attack.ogg')), 0.5, 1.8) + segmentos(cargar(D('lobo_snarls', 'monster-snarls_0.ogg')), 0.5, 1.8)
for x in rugidos[:6]: escribir('Lobo_Rugido', tono(x, 0.8), -1.5)
for n in ['Yucky Beast 1', 'Yucky Beast 2', 'Yucky Beast 3', 'Yucky Beast 4']: voz(L(n), 'Lobo_Dolor', 0.78, -2)
voz(L('Dieing Beast'), 'Lobo_Muerte', 0.75, -1); voz(L('Demon Growl'), 'Lobo_Muerte', 0.85, -1)
for k in range(3):
    escribir('Guardian_Golpe', mezclar(golpe_sordo(0.5, 80, 30, 1.0) * 1.3, filtro(rng.standard_normal(int(.3 * SR)), bajo=2500) * np.exp(-t_(.3) / .05) * .5), -1)

# ------------------------------------------------------------------ Sombra (gemidos de fantasma, con eco)
G = sorted(glob.glob(D('sombra_gemidos', 'extraido', '**', '*.wav'), recursive=True))
for f in G[:4]: voz(f, 'Sombra_Susurro', 1.0, -8, 0.35)
grito = cargar(D('sombra_grito', 'scaryhighpitchedghost_0.ogg'))
for x in segmentos(grito, 0.8, 2.6, -24)[:3]: escribir('Sombra_Emerger', eco(tono(x, 0.92), 1.6, 0.35, 3000), -3)
for x in segmentos(grito, 0.4, 1.0, -18)[:2]: escribir('Sombra_Aviso', eco(x, 1.0, 0.25), -2)
voz(G[4], 'Sombra_Emerger', 0.9, -3, 0.3)
for n in ['Spirit Shout', 'Pixie']: voz(L(n), 'Sombra_Dolor', 0.8, -3, 0.3)
voz(L('Dieing pixie'), 'Sombra_Muerte', 0.7, -2, 0.45)
for k in range(3):
    escribir('Sombra_Zarpazo', mezclar(silbido(0.38, 400, 1800, 500) * 0.9, eco(filtro(rng.standard_normal(int(.25 * SR)), 3000, 500) * np.exp(-t_(.25) / .08) * .4, .8, .3)), -3)

# ------------------------------------------------------------------ armas, magia y combate (sintetizados + Kenney)
K = lambda n: glob.glob(D('kenney_rpg', 'extraido', '**', f'{n}.ogg'), recursive=True)[0]
for k in range(4): escribir('Arma_Filo', mezclar(silbido(0.22, 900, 4200, 1500), cargar(K(f'knifeSlice{"" if k % 2 == 0 else "2"}')) * 0.35), -4)
for k in range(4): escribir('Arma_Siega', silbido(0.46, 280, 1500, 350, cuerpo=0.35), -3)
for k in range(4):
    d = 0.5; escribir('Arma_Brasa', mezclar(silbido(0.36, 450, 2400, 600, 0.3), crepitar(d, 90) * 0.7, filtro(rng.standard_normal(int(d * SR)), 600) * np.exp(-t_(d) / .15) * .4), -3)
for k in range(5):
    capa = cargar(K('chop')) * 0.5
    escribir('Arma_Impacto', mezclar(golpe_sordo(0.18, rng.uniform(85, 110), 40, 0.8), tono(capa, rng.uniform(0.85, 1.1))), -2)
for k in range(3): escribir('Arma_Parry', mezclar(metal(1.3), tono(cargar(K(f'metalPot{k + 1}')), 0.9) * 0.4), -1)
for k in range(3):
    d = 0.6; t = t_(d)
    escribir('Arma_Bloqueo', mezclar(np.sin(2 * np.pi * 110 * t) * np.exp(-t / .2), zumbido(d, 900, 500) * np.exp(-t / .12) * .5, filtro(rng.standard_normal(len(t)), 4000, 1200) * np.exp(-t / .03) * .6), -3)
for k in range(3):
    d = 0.7; t = t_(d)
    escribir('Arma_Orbe', mezclar(zumbido(d, 260, 820) * np.exp(-((t - .25) / .2) ** 2) * .7, chispas(d, 45) * .35, filtro(rng.standard_normal(len(t)), 900) * np.exp(-((t - .2) / .15) ** 2) * .4), -4)
for k in range(3): escribir('Arma_Luz', mezclar(campanas([880, 1108.7, 1318.5, 1760][k % 2:], 0.06, 1.1) * .6, chispas(1.0, 30, 3500, 9000) * .3), -5)
for k in range(3):
    d = 0.9; t = t_(d)
    escribir('Conjuro_Impacto', mezclar(filtro(rng.standard_normal(len(t)) * np.exp(-t / .18), 2500), golpe_sordo(0.4, 120, 45, 0) * .8, chispas(d, 60) * np.exp(-t / .3) * .4), -2)
for k in range(10): escribir('Paso', filtro(cargar(K(f'footstep0{k}')), bajo=5000), -10)
for k in range(4): escribir('Ropa', cargar(K(f'cloth{k + 1}')), -8)
for k in range(3):
    escribir('Barrera_Alzar', mezclar(zumbido(0.9, 180, 520) * np.exp(-((t_(.9) - .3) / .3) ** 2), chispas(0.9, 25, 1500, 4000) * .3), -5)

# ------------------------------------------------------------------ ceniza, tienda e interfaz (Kenney interfaz + campanas)
I = lambda n: glob.glob(D('kenney_interfaz', 'extraido', '**', f'{n}.ogg'), recursive=True)[0]
for k in range(4): escribir('Ceniza', mezclar(tono(cargar(I(f'glass_00{k + 1}')), 1.15) * .6, campanas([1318.5 * 2 ** (k / 12)], dur=.6) * .3), -9)
escribir('Compra', mezclar(cargar(K('handleCoins')), campanas([587.3, 740, 880], .07, 1.2) * .5), -4)
escribir('Compra', mezclar(cargar(K('handleCoins2')), campanas([587.3, 740, 880], .07, 1.2) * .5), -4)
escribir('Mejora', mezclar(campanas([587.3, 740, 880, 1174.7, 1480], .07, 1.6), chispas(1.4, 40) * .3), -4)
for n, c in [('click_001', 'UI_Click'), ('click_002', 'UI_Click'), ('select_001', 'UI_Mover'), ('select_002', 'UI_Mover'),
             ('open_001', 'UI_Abrir'), ('close_001', 'UI_Cerrar'), ('error_004', 'UI_Error'), ('confirmation_002', 'UI_Confirmar')]:
    escribir(c, cargar(I(n)), -6)

# ------------------------------------------------------------------ ambiente en bucle
d = 7.0; t = t_(d); roce = filtro(rng.standard_normal(len(t)), 350) * (0.7 + 0.3 * np.sin(2 * np.pi * t / 3.5))
escribir('Brasero_Fuego', bucle(mezclar(crepitar(d, 28) * 1.2, roce * 1.4), 1.0), -6, 112)
d = 16.0; t = t_(d); viento = np.zeros(len(t))
for banda, lfo in [(300, 7.0), (650, 11.0), (1200, 5.3)]:
    viento += filtro(rng.standard_normal(len(t)), banda, banda * 0.4) * (0.55 + 0.45 * np.sin(2 * np.pi * t / lfo + rng.uniform(0, 6)))
escribir('Viento', bucle(viento, 2.0), -8, 112)

print('SONIDOS', len(cuenta), 'claves,', sum(cuenta.values()), 'archivos')
for c in sorted(cuenta): print(f'  {c}: {cuenta[c]}')
