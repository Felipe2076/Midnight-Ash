# blender -b --python Art/UI/interfaz.py -- <iconos 3D (Retrato_Elfo.png, Icono_*.png)> <salida Assets/Resources/UI>
# Arte de la interfaz dibujado por código: metal dorado con bisel y brillo, esmalte oscuro, gemas y llamas con resplandor.
# Las texturas con bordes (marcos, placas, paneles, botones) se estiran en 9 partes desde el HUD (GUIStyle.border).
import bpy, sys, os
import numpy as np

ICONOS, SAL = sys.argv[sys.argv.index('--') + 1:][:2]
os.makedirs(SAL, exist_ok=True)
rng = np.random.default_rng(7)

# ------------------------------------------------------------------ distancias con signo (negativo dentro)
def malla(w, h): y, x = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5; return x, y
def caja(x, y, cx, cy, hw, hh, r=0.0):
    qx = np.abs(x - cx) - hw + r; qy = np.abs(y - cy) - hh + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
def circulo(x, y, cx, cy, r): return np.hypot(x - cx, y - cy) - r
def rombo(x, y, cx, cy, rx, ry): return (np.abs(x - cx) / rx + np.abs(y - cy) / ry - 1) * min(rx, ry) * 0.7
def poligono(x, y, pts):
    pts = np.asarray(pts, np.float32); d = np.full(x.shape, 1e9, np.float32); s = np.ones(x.shape, np.float32)
    j = len(pts) - 1
    for i in range(len(pts)):
        ax, ay = pts[j]; bx, by = pts[i]; ex, ey = ax - bx, ay - by; wx, wy = x - bx, y - by
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        c1 = y >= by; c2 = y < ay; c3 = ex * wy > ey * wx
        s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s); j = i
    return s * np.sqrt(d)
def cubre(d, px=1.0): return np.clip(0.5 - d / px, 0, 1)

def desenfocar(a, r):
    # tres pasadas de caja por eje: casi gaussiano
    if r < 1: return a
    k = int(r) * 2 + 1; out = a.astype(np.float32)
    for _ in range(3):
        for eje in (0, 1):
            pad = [(0, 0), (0, 0)]; pad[eje] = (k // 2 + 1, k // 2)
            c = np.cumsum(np.pad(out, pad, mode='edge'), axis=eje)
            out = (c[k:] - c[:-k]) / k if eje == 0 else (c[:, k:] - c[:, :-k]) / k
    return out

# ------------------------------------------------------------------ materiales
L = np.array([-0.45, -0.7, 0.55]); L = L / np.linalg.norm(L); Hm = (L + np.array([0, 0, 1])); Hm = Hm / np.linalg.norm(Hm)
def relieve(d, bisel):
    h = np.clip(-d / bisel, 0, 1); h = h * h * (3 - 2 * h)
    gy, gx = np.gradient(h); k = bisel * 0.9
    n = np.stack([-gx * k, -gy * k, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return np.clip(n @ L, 0, 1), np.clip(n @ Hm, 0, 1)

def oro(d, y, y0, y1, bisel=3.0, tono=(1.0, 0.78, 0.4)):
    dif, esp = relieve(d, bisel)
    u = np.clip((y - y0) / max(1, y1 - y0), 0, 1)[..., None]
    base = np.array(tono) * (1.15 - 0.55 * u) * np.array([1, 0.97, 0.9])
    col = base * (0.28 + 1.0 * dif[..., None]) + (esp[..., None] ** 30) * np.array([1, 0.95, 0.8]) * 0.9
    return np.clip(col, 0, 1)

def esmalte(x, y, w, h, c0=(0.075, 0.05, 0.055), c1=(0.03, 0.02, 0.025)):
    u = np.clip(y / h, 0, 1)[..., None]
    ruido = desenfocar(rng.standard_normal(x.shape).astype(np.float32), 1.5)[..., None] * 0.012
    return np.array(c0) * (1 - u) + np.array(c1) * u + ruido

def capa(fondo, color, alfa):
    a = np.clip(alfa, 0, 1)[..., None]; out = fondo.copy()
    out[..., :3] = color * a + fondo[..., :3] * (1 - a); out[..., 3:] = a + fondo[..., 3:] * (1 - a)
    return out

def resplandor(fondo, mascara, color, r, fuerza=1.0):
    g = desenfocar(mascara.astype(np.float32), r) * fuerza
    return capa(fondo, np.array(color), np.clip(g, 0, 1) * (1 - fondo[..., 3]) + np.clip(g, 0, 1) * fondo[..., 3] * 0)

def sombra(fondo, mascara, dy=3, r=4, op=0.6):
    m = np.roll(desenfocar(mascara.astype(np.float32), r), dy, axis=0) * op
    out = fondo.copy(); a = out[..., 3:]; s = m[..., None] * (1 - a)
    out[..., 3:] = a + s; out[..., :3] = out[..., :3] * a / np.maximum(out[..., 3:], 1e-6)
    return out

def guardar(nombre, img):
    h, w = img.shape[:2]; im = bpy.data.images.new(nombre, w, h, alpha=True)
    im.pixels = np.ascontiguousarray(np.clip(img[::-1], 0, 1)).ravel(); im.filepath_raw = os.path.join(SAL, nombre + '.png')
    im.file_format = 'PNG'; im.save(); print('UI', nombre, w, h)

def cargar(ruta):
    im = bpy.data.images.load(ruta); w, h = im.size
    return np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]

def vacio(w, h): return np.zeros((h, w, 4), np.float32)

# ------------------------------------------------------------------ marco de barra (punta a la derecha) y de barra doble
def marco_barra(nombre, w, h, dos_puntas=False):
    x, y = malla(w, h); m = 3; p = h * 0.5 - m; c = h / 2
    fuera = poligono(x, y, [(m + p, m), (w - m - p, m), (w - m, c), (w - m - p, h - m), (m + p, h - m), (m, c)] if dos_puntas else
                     [(m, m), (w - m - p, m), (w - m, c), (w - m - p, h - m), (m, h - m)])
    borde = 5.0; dentro = fuera + borde
    img = vacio(w, h)
    img = sombra(img, cubre(fuera), 2, 3, 0.7)
    # puntas: esmalte oscuro con gema
    puntas = np.maximum(dentro, -caja(x, y, w / 2, c, w / 2 - (p + m + 2), h))
    img = capa(img, esmalte(x, y, w, h), cubre(puntas))
    for gx in ([w - m - p * 0.62] + ([m + p * 0.62] if dos_puntas else [])):
        g = rombo(x, y, gx, c, p * 0.32, p * 0.5)
        img = capa(img, oro(g, y, c - p * 0.5, c + p * 0.5, 2.0, (0.9, 0.18, 0.12)), cubre(g))
    banda = np.maximum(fuera, -dentro)
    img = capa(img, oro(banda, y, 0, h, 2.5), cubre(banda))
    linea = np.abs(dentro + 1.0) - 0.6                                              # filo interior oscuro
    img = capa(img, np.array([0.05, 0.03, 0.02]), cubre(linea) * 0.9)
    ventana = cubre(np.maximum(dentro + 1.5, caja(x, y, w / 2, c, w / 2 - (p + m + 2), h)))   # el hueco del relleno, sin sombra encima
    img[..., 3] *= 1 - ventana
    guardar(nombre, img)

# ------------------------------------------------------------------ relleno y fondo de barra
def relleno():
    w, h = 256, 32; x, y = malla(w, h); u = y / h
    v = 1.0 - 0.5 * u + 0.25 * np.exp(-((u - 0.22) / 0.09) ** 2)                    # brillo arriba
    vetas = 0.04 * np.sin((x * 0.9 + y * 2.2) * 0.35) * (0.5 + 0.5 * np.sin(x * 0.05))
    img = vacio(w, h); img[..., :3] = np.clip(v + vetas, 0, 1.2)[..., None] * 0.86; img[..., 3] = 1
    img[:2, :, :3] *= 1.15; img[-3:, :, :3] *= 0.5
    guardar('Relleno_Barra', img)
    w, h = 64, 32; x, y = malla(w, h); img = vacio(w, h)
    img[..., :3] = esmalte(x, y, w, h, (0.02, 0.012, 0.015), (0.05, 0.03, 0.03)); img[..., 3] = 0.93
    img[:4, :, :3] *= 0.5
    guardar('Fondo_Barra', img)

# ------------------------------------------------------------------ placa (dos puntas, esmalte)
def placa(nombre='Placa', w=256, h=64, roja=False):
    x, y = malla(w, h); m = 3; c = h / 2; p = c - m
    fuera = poligono(x, y, [(m + p * 0.7, m), (w - m - p * 0.7, m), (w - m, c), (w - m - p * 0.7, h - m), (m + p * 0.7, h - m), (m, c)])
    img = sombra(vacio(w, h), cubre(fuera), 3, 4, 0.75)
    base = (0.2, 0.05, 0.05) if roja else (0.08, 0.055, 0.06)
    img = capa(img, esmalte(x, y, w, h, base, (0.025, 0.018, 0.02)), cubre(fuera + 3))
    img = capa(img, oro(np.minimum(-fuera, fuera + 3.5) * -1, y, 0, h, 2.0), cubre(np.maximum(fuera, -(fuera + 3.5))))
    fino = np.abs(fuera + 8) - 0.75
    img = capa(img, oro(fino, y, 0, h, 1.0, (0.85, 0.65, 0.35)), cubre(fino) * 0.85)
    for gx in (m + 6, w - m - 6):
        g = rombo(x, y, gx, c, 4, 6); img = capa(img, oro(g, y, c - 6, c + 6, 1.5), cubre(g))
    guardar(nombre, img)

# ------------------------------------------------------------------ retrato con marco circular
def retrato():
    w = h = 320; x, y = malla(w, h); c = 160
    img = vacio(w, h); r_in, r_out = 116, 146
    fondo = circulo(x, y, c, c, r_in + 2)
    rad = np.clip(np.hypot(x - c, y - c) / r_in, 0, 1)[..., None]
    img = capa(img, np.array([0.17, 0.11, 0.12]) * (1 - rad) + np.array([0.04, 0.03, 0.05]) * rad, cubre(fondo))
    foto = cargar(os.path.join(ICONOS, 'Retrato_Elfo.png'))
    fh, fw = foto.shape[:2]; esc = (2 * r_in + 8) / fw
    yy, xx = ((y - c) / esc + fh / 2).astype(int), ((x - c) / esc + fw / 2).astype(int)
    dentro = (xx >= 0) & (xx < fw) & (yy >= 0) & (yy < fh)
    muestra = np.zeros((h, w, 4), np.float32); muestra[dentro] = foto[yy[dentro], xx[dentro]]
    img = capa(img, muestra[..., :3], muestra[..., 3] * cubre(fondo))
    img = capa(img, np.zeros(3), (1 - cubre(circulo(x, y, c, c, r_in - 14), 18)) * cubre(fondo) * 0.55)   # viñeta interior
    # pétalos alrededor y anillo
    ang = np.arctan2(y - c, x - c); rr = np.hypot(x - c, y - c)
    petalos = rr - (r_out + 6 + 9 * np.maximum(0, np.cos(ang * 12)) ** 6)
    adorno = np.minimum(petalos, rombo(x, y, c, c + r_out + 2, 16, 18))
    adorno = np.minimum(adorno, rombo(x, y, c, c - r_out - 4, 10, 16))
    img = sombra(img, cubre(np.minimum(adorno, circulo(x, y, c, c, r_out))), 3, 5, 0.7)
    img = capa(img, oro(adorno, y, 0, h, 2.5, (0.9, 0.68, 0.34)), cubre(np.maximum(adorno, r_out - 4 - rr)))
    anillo = np.maximum(circulo(x, y, c, c, r_out), -circulo(x, y, c, c, r_in))
    img = capa(img, oro(anillo, y, c - r_out, c + r_out, 6.0), cubre(anillo))
    for r0 in (r_in + 4, r_out - 7):
        img = capa(img, np.array([0.12, 0.07, 0.03]), cubre(np.abs(rr - r0) - 0.8) * 0.8)
    g = rombo(x, y, c, c + r_out + 2, 9, 11); img = capa(img, oro(g, y, c + r_out - 9, c + r_out + 13, 2.0, (0.95, 0.2, 0.12)), cubre(g))
    guardar('Retrato_Elfo_Marco', img)

# ------------------------------------------------------------------ marco de habilidad e iconos
def marco_habilidad():
    w = h = 144; x, y = malla(w, h); c = 72
    fuera = caja(x, y, c, c, 64, 64, 10)
    esquinas = np.minimum.reduce([rombo(x, y, cx, cy, 9, 9) for cx in (10, 134) for cy in (10, 134)])
    img = sombra(vacio(w, h), cubre(np.minimum(fuera, esquinas)), 3, 4, 0.7)
    rad = np.clip(np.hypot(x - c, y - c) / 64, 0, 1)[..., None]
    img = capa(img, np.array([0.13, 0.1, 0.12]) * (1 - rad) + np.array([0.03, 0.025, 0.035]) * rad, cubre(fuera + 6))
    banda = np.maximum(fuera, -(fuera + 6))
    img = capa(img, oro(np.minimum(-fuera, fuera + 6) * -1, y, 0, h, 3.0), cubre(banda))
    img = capa(img, np.array([0.05, 0.03, 0.02]), cubre(np.abs(fuera + 7) - 0.7) * 0.9)
    img = capa(img, oro(esquinas, y, 0, h, 2.5), cubre(esquinas))
    guardar('Marco_Habilidad', img)

def llama(w, h, cx, cy, escala, nucleo, borde, brillo):
    x, y = malla(w, h); img = vacio(w, h)
    def gota(px, py, r, alto, tor):
        # una lengua de fuego: círculo abajo y un cono curvado hasta la punta
        yy = (y - py) / escala; sube = np.clip(-yy / alto, 0, 1)
        xx = (x - px) / escala + tor * sube ** 2 * 12 + 3.0 * np.sin(yy * 0.23 + px) * sube   # lengua ondulada y curvada
        k = np.clip(1 + yy / alto, 0, 1)
        cono = np.where((yy < 0) & (yy > -alto), np.abs(xx) - r * k ** 1.3, 1e3)
        return np.minimum(np.hypot(xx, yy) - r, cono) * escala
    d = np.minimum.reduce([gota(cx, cy, 17, 60, 1.1), gota(cx - 15 * escala, cy + 5 * escala, 9, 40, -1.5),
                           gota(cx + 14 * escala, cy + 3 * escala, 10, 46, 1.6), gota(cx - 4 * escala, cy - 4 * escala, 7, 52, -0.6)])
    nuc = gota(cx, cy + 8 * escala, 8, 30, 0.5)
    img = resplandor(img, cubre(d, 2), brillo, 7 * escala, 1.0)
    u = np.clip(-d / (16 * escala), 0, 1)[..., None]
    img = capa(img, np.array(borde) * (1 - u) + np.array(nucleo) * u, cubre(d))
    img = capa(img, np.array([1, 1, 0.95]), cubre(nuc, 3) * 0.8)
    return img

def iconos():
    guardar('Icono_Conjuro', llama(128, 128, 64, 82, 1.25, (0.75, 1.0, 1.0), (0.05, 0.55, 0.75), (0.1, 0.8, 1.0)))
    guardar('Icono_Llama', llama(64, 64, 32, 41, 0.62, (1.0, 0.95, 0.6), (0.9, 0.35, 0.05), (1.0, 0.45, 0.1)))
    # escudo dorado con cruz
    w = h = 128; x, y = malla(w, h)
    pts = [(28, 22), (100, 22), (100, 60)] + [(64 + 36 * np.cos(t), 60 + 52 * np.sin(t)) for t in np.linspace(0.0, np.pi / 2, 10)][1:] + \
          [(64 - 36 * np.sin(t), 60 + 52 * np.cos(t)) for t in np.linspace(0.0, np.pi / 2, 10)][1:]
    esc = poligono(x, y, pts)
    img = resplandor(vacio(w, h), cubre(esc), (1.0, 0.75, 0.3), 8, 0.9)
    img = capa(img, oro(esc, y, 20, 112, 4.0), cubre(esc))
    img = capa(img, esmalte(x, y, w, h, (0.22, 0.08, 0.06), (0.1, 0.03, 0.03)), cubre(esc + 8))
    cruz = np.minimum(caja(x, y, 64, 62, 5, 28, 2), caja(x, y, 64, 52, 20, 5, 2))
    img = capa(img, oro(cruz, y, 30, 92, 2.5), cubre(cruz))
    guardar('Icono_Barrera', img)
    # cruz verde con hojas
    img = vacio(w, h)
    cruz = np.minimum(caja(x, y, 64, 64, 11, 40, 5), caja(x, y, 64, 56, 38, 11, 5))
    hojas = np.minimum.reduce([circulo(x / 1.0, y, 64 + 46 * np.cos(t), 70 + 40 * np.sin(t), 5.5) for t in np.linspace(0.35, 2.8, 9)])
    img = resplandor(img, cubre(cruz), (0.3, 1.0, 0.45), 9, 1.0)
    img = capa(img, oro(hojas, y, 30, 120, 2.0, (0.55, 0.85, 0.35)), cubre(hojas))
    img = capa(img, oro(cruz, y, 20, 108, 4.0, (0.4, 0.95, 0.5)), cubre(cruz))
    guardar('Icono_Canalizacion', img)
    # ceniza: brasa en un orbe
    w = h = 64; x, y = malla(w, h); o = circulo(x, y, 32, 32, 20)
    img = resplandor(vacio(w, h), cubre(o), (1.0, 0.5, 0.15), 6, 0.8)
    rad = np.clip(np.hypot(x - 28, y - 28) / 22, 0, 1)[..., None]
    img = capa(img, np.array([1, 0.85, 0.5]) * (1 - rad) + np.array([0.55, 0.18, 0.05]) * rad, cubre(o))
    img = capa(img, np.array([0.25, 0.22, 0.22]), cubre(np.abs(o + 1.5) - 1.5) * 0.9)
    guardar('Icono_Ceniza', img)
    # gemas de nivel
    w = h = 28; x, y = malla(w, h); g = rombo(x, y, 14, 14, 10, 13)
    img = capa(sombra(vacio(w, h), cubre(g), 1, 2, 0.6), oro(g, y, 1, 27, 2.0), cubre(g))
    img = capa(img, oro(g + 4, y, 5, 23, 1.5, (0.95, 0.2, 0.12)), cubre(g + 4))
    guardar('Gema_Llena', img)
    img = capa(sombra(vacio(w, h), cubre(g), 1, 2, 0.6), np.array([0.05, 0.04, 0.05]), cubre(g))
    img = capa(img, oro(np.abs(g + 1.2) - 1.2, y, 1, 27, 1.0), cubre(np.abs(g + 1.2) - 1.2))
    guardar('Gema_Vacia', img)

# ------------------------------------------------------------------ panel, cartas, botones y separador
def panel():
    w = h = 256; x, y = malla(w, h); m = 6
    fuera = caja(x, y, 128, 128, 128 - m, 128 - m, 14)
    img = sombra(vacio(w, h), cubre(fuera), 4, 6, 0.8)
    img = capa(img, esmalte(x, y, w, h, (0.085, 0.06, 0.06), (0.035, 0.025, 0.03)), cubre(fuera + 4) * 0.97)
    img = capa(img, oro(np.minimum(-fuera, fuera + 5) * -1, y, 0, h, 2.5), cubre(np.maximum(fuera, -(fuera + 5))))
    fino = np.abs(fuera + 14) - 0.9
    img = capa(img, oro(fino, y, 0, h, 1.0, (0.85, 0.65, 0.35)), cubre(fino) * 0.9)
    for cx in (m + 18, w - m - 18):
        for cy in (m + 18, h - m - 18):
            g = np.minimum(rombo(x, y, cx, cy, 9, 9), circulo(x, y, cx + (14 if cx < 128 else -14), cy, 2.6))
            g = np.minimum(g, circulo(x, y, cx, cy + (14 if cy < 128 else -14), 2.6))
            img = capa(img, oro(g, y, cy - 10, cy + 10, 2.0), cubre(g))
    guardar('Panel', img)

def carta(nombre, w, h, grosor, brillo):
    x, y = malla(w, h); m = 10 if brillo else 3
    fuera = caja(x, y, w / 2, h / 2, w / 2 - m, h / 2 - m, 6)
    img = vacio(w, h)
    if brillo: img = resplandor(img, cubre(fuera), (1.0, 0.75, 0.35), 5, 1.2)
    img = capa(img, esmalte(x, y, w, h, (0.12, 0.08, 0.07) if brillo else (0.075, 0.055, 0.055), (0.04, 0.03, 0.03)), cubre(fuera + grosor) * 0.96)
    img = capa(img, oro(np.minimum(-fuera, fuera + grosor) * -1, y, 0, h, 1.5), cubre(np.maximum(fuera, -(fuera + grosor))))
    guardar(nombre, img)

def boton(nombre, c0, c1, tono=(1.0, 0.78, 0.4)):
    w, h = 192, 52; x, y = malla(w, h)
    fuera = caja(x, y, 96, 26, 92, 22, 7)
    img = sombra(vacio(w, h), cubre(fuera), 2, 3, 0.7)
    img = capa(img, esmalte(x, y, w, h, c0, c1), cubre(fuera + 3))
    img = capa(img, np.array([1, 1, 1]), cubre(caja(x, y, 96, 10, 86, 4, 4), 3) * 0.06)
    img = capa(img, oro(np.minimum(-fuera, fuera + 3) * -1, y, 0, h, 1.5, tono), cubre(np.maximum(fuera, -(fuera + 3))))
    guardar(nombre, img)

def separador():
    w, h = 512, 24; x, y = malla(w, h); c = h / 2
    fade = np.clip(1 - np.abs(x - w / 2) / (w / 2), 0, 1) ** 0.6
    linea = np.abs(y - c) - 1.6
    img = capa(vacio(w, h), oro(linea, y, c - 3, c + 3, 1.2, (1.0, 0.85, 0.5)), np.clip(cubre(linea) * fade * 1.4, 0, 1))
    g = np.minimum.reduce([rombo(x, y, w / 2, c, 9, 9), rombo(x, y, w / 2 - 22, c, 4, 4), rombo(x, y, w / 2 + 22, c, 4, 4)])
    img = capa(img, oro(g, y, c - 9, c + 9, 2.0), cubre(g))
    guardar('Separador', img)

def vineta():
    w = h = 256; x, y = malla(w, h); r = np.hypot((x - 128) / 128, (y - 128) / 128)
    img = vacio(w, h); img[..., 3] = np.clip((r - 0.55) / 0.6, 0, 1) ** 1.6 * 0.85
    guardar('Vineta', img)

marco_barra('Marco_Barra', 512, 60)
marco_barra('Marco_Barra_Doble', 512, 52, True)
relleno(); placa(); placa('Placa_Roja', roja=True); retrato(); marco_habilidad(); iconos()
panel(); carta('Carta', 192, 96, 2.0, False); carta('Carta_Elegida', 192, 96, 3.0, True)
boton('Boton', (0.3, 0.07, 0.06), (0.13, 0.03, 0.03)); boton('Boton_Encima', (0.45, 0.11, 0.08), (0.2, 0.05, 0.04), (1.0, 0.86, 0.55))
boton('Boton_Apagado', (0.12, 0.1, 0.1), (0.06, 0.05, 0.05), (0.55, 0.5, 0.45))
separador(); vineta()
for n in ('Daga', 'Hoz', 'Espada', 'Orbe', 'Farol'):
    guardar(f'Arma_{n}', cargar(os.path.join(ICONOS, f'Icono_{n}.png')))
