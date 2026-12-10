# blender -b --python Art/Blender/V5/Armas/armas.py -- <salida Armas.blend> <agarre.json>
# Modela las cinco armas de la tienda en quads (perfiles de torno, secciones a lo largo de la hoja y anillos).
# Empuñadas: origen en el centro del mango, +Y hacia la punta, +Z hacia el filo (los nudillos), mango de radio R.
# Mágicas: origen en su centro (flotan junto a la mano izquierda).
import bpy, sys, os, json, math
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, AGARRE = argv[0], json.load(open(argv[1]))
R = AGARRE['radio']; HL = AGARRE['largo'] / 2
HM = HL + 0.004   # mango visible: guarda y pomo quedan justo fuera de la mano (lo comprobado en agarre.py es ±HL)

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from geometria import Malla, MATERIALES

MATERIALES.update({  # color base, metálico, rugosidad, emisión (color, fuerza), alfa
    'Arma_Hueso': ((0.80, 0.75, 0.62), 0.0, 0.55, None, 1.0),
    'Arma_Cuero': ((0.20, 0.12, 0.08), 0.0, 0.8, None, 1.0),
    'Arma_Hierro': ((0.16, 0.16, 0.18), 0.85, 0.42, None, 1.0),
    'Arma_Ceniza': ((0.52, 0.50, 0.48), 0.8, 0.32, None, 1.0),
    'Arma_Laton': ((0.50, 0.38, 0.18), 0.9, 0.38, None, 1.0),
    'Arma_Brasa': ((1.0, 0.32, 0.04), 0.0, 0.5, ((1.0, 0.32, 0.04), 3.0), 1.0),
    'Arma_LuzFria': ((0.6, 0.82, 1.0), 0.0, 0.5, ((0.6, 0.82, 1.0), 3.0), 1.0),
    'Arma_Vidrio': ((0.72, 0.86, 1.0), 0.0, 0.05, None, 0.3),
})

def puños_cuero(m, y0, y1, vueltas, mat='Arma_Cuero'):
    """Mango envuelto en tiras de cuero: núcleo y relieve de las vueltas, nunca por encima de R."""
    perfil = []
    for i in range(vueltas * 4 + 1):
        y = y0 + (y1 - y0) * i / (vueltas * 4)
        perfil.append((R * (0.93 if i % 4 == 0 else 0.985), y))
    m.torno([(0, y0)] + perfil + [(0, y1)], mat, segs=16)

# ---------------------------------------------------------------- secciones de hoja
def seccion(w, t, ranura=0.0):
    """Lente con filo en ±Z y espesor t en X; 'ranura' hunde la acanaladura central (fracción del espesor)."""
    g = t / 2 * (1 - ranura)
    pts = [(0, w / 2), (t * 0.3, w * 0.36), (t / 2, w * 0.13), (g, w * 0.06), (g, -w * 0.06), (t / 2, -w * 0.13),
           (t * 0.3, -w * 0.36), (0, -w / 2)]
    return pts + [(-x, z) for x, z in reversed(pts[1:-1])]

def hoja(m, estaciones, mat, mat_ranura=None, mat_filo=None):
    """estaciones [(y, w, t, ranura, desvío_z)]; la última con w=0 es la punta."""
    rings = []
    for y, w, t, ran, dz in estaciones:
        if w <= 1e-6: rings.append(Vector((0, y, dz)))
        else: rings.append([Vector((x, y, z + dz)) for x, z in seccion(w, t, ran)])
    def mat_fn(i, j):
        a, b = estaciones[i][3], estaciones[min(i + 1, len(estaciones) - 1)][3]
        if mat_ranura and a > 0 and b > 0 and j in (3, 11): return mat_ranura
        return mat_filo if mat_filo and j in (0, 6, 7, 13) else mat
    m.anillos(rings, mat, liso=False, mat_fn=mat_fn)

# ---------------------------------------------------------------- armas
def daga(col):
    m = Malla('Arma_Daga')
    puños_cuero(m, -HM, HM, 7)
    m.torno([(0, -HM - 0.031), (0.011, -HM - 0.030), (0.017, -HM - 0.024), (0.0185, -HM - 0.015), (0.015, -HM - 0.006), (R * 0.92, -HM)],
            'Arma_Hueso', segs=14)                                   # pomo: nudillo de hueso
    m.torno([(R * 0.92, HM), (0.016, HM + 0.003), (0.017, HM + 0.010), (0.012, HM + 0.016), (0, HM + 0.017)], 'Arma_Hueso', segs=14)
    sobre_z = Matrix.Translation((0, HM + 0.009, 0)) @ Matrix.Rotation(math.radians(90), 4, 'X')
    m.torno([(0, -0.033), (0.006, -0.032), (0.0085, -0.027), (0.006, -0.020), (0.0055, 0), (0.006, 0.020), (0.0085, 0.027), (0.006, 0.032), (0, 0.033)],
            'Arma_Hueso', segs=10, eje=sobre_z)                      # guarda: un hueso corto con los nudillos en las puntas
    y0 = HM + 0.016
    hoja(m, [(y0, 0.030, 0.011, 0, 0), (y0 + 0.05, 0.033, 0.010, 0, 0.002), (y0 + 0.11, 0.028, 0.009, 0, 0.005),
             (y0 + 0.16, 0.018, 0.007, 0, 0.008), (y0 + 0.185, 0.008, 0.004, 0, 0.010), (y0 + 0.20, 0, 0, 0, 0.010)], 'Arma_Hueso')
    return m.objeto(col)

def hoz(col):
    m = Malla('Arma_Hoz')
    puños_cuero(m, -HM, HM + 0.02, 9)
    m.torno([(0, -HM - 0.016), (0.013, -HM - 0.015), (0.0165, -HM - 0.008), (R * 0.93, -HM)], 'Arma_Hierro', segs=14)
    yc = HM + 0.02
    m.torno([(R * 0.93, yc), (0.0165, yc + 0.004), (0.0165, yc + 0.022), (0.012, yc + 0.028), (0, yc + 0.029)], 'Arma_Hierro', segs=14)
    # hoja en media luna en el plano YZ: nace del casquillo, sube y se curva hacia +Z con el filo por dentro
    Rb, yb = 0.115, yc + 0.026
    cen = Vector((0, yb, Rb))
    rings = []; N = 16
    for i in range(N + 1):
        u = i / N; phi = math.radians(-8 + 170 * u)
        spine = cen + Vector((0, Rb * math.sin(phi + 0.0) * 1.0, -Rb * math.cos(phi)))
        dentro = (cen - spine).normalized()                         # hacia el centro: el filo
        w = 0.040 * (1 - u) ** 0.8 + 0.004 * (1 - u); t = 0.008 * (1 - 0.7 * u)
        if i == N: rings.append(spine + dentro * 0.004); break
        sec = [(t / 2, 0), (t * 0.45, 0.45 * w), (0, w), (-t * 0.45, 0.45 * w), (-t / 2, 0), (0, -0.25 * t)]
        rings.append([spine + Vector((x, 0, 0)) + dentro * b for x, b in sec])
    m.anillos(rings, 'Arma_Ceniza', liso=False)
    return m.objeto(col)

def espada(col):
    m = Malla('Arma_Espada')
    puños_cuero(m, -HM, HM, 9)
    m.torno([(R * 0.95, -HM), (0.019, -HM - 0.006), (0.022, -HM - 0.016), (0.020, -HM - 0.026), (0.013, -HM - 0.033)], 'Arma_Hierro', segs=18)
    m.torno([(0.0135, -HM - 0.031), (0.0095, -HM - 0.039), (0, -HM - 0.041)], 'Arma_Brasa', segs=12)   # brasa del pomo
    # guarda: barra de hierro con las puntas vueltas hacia la hoja, como la boca de un brasero
    yg = HM + 0.011
    rings = []
    for i in range(13):
        u = -1 + 2 * i / 12; z = 0.095 * u; y = yg + 0.022 * abs(u) ** 3
        s = 0.012 * (1 - 0.45 * abs(u))
        rings.append([Vector((s * 0.9 * math.cos(a), y + s * 0.8 * math.sin(a), z)) for a in (2 * math.pi * k / 8 for k in range(8))])
    m.anillos(rings, 'Arma_Hierro', liso=True)
    m.torno([(R * 0.95, HM), (0.017, HM + 0.004), (0.017, HM + 0.018), (0.011, HM + 0.024), (0, HM + 0.025)], 'Arma_Hierro', segs=16)
    y0 = HM + 0.022
    hoja(m, [(y0, 0.050, 0.010, 0, 0), (y0 + 0.03, 0.048, 0.0095, 0.6, 0), (y0 + 0.30, 0.044, 0.009, 0.6, 0), (y0 + 0.50, 0.038, 0.008, 0.5, 0),
             (y0 + 0.53, 0.035, 0.0075, 0.2, 0), (y0 + 0.56, 0.032, 0.007, 0, 0), (y0 + 0.62, 0.016, 0.005, 0, 0), (y0 + 0.65, 0, 0, 0, 0)],
         'Arma_Hierro', 'Arma_Brasa', 'Arma_Ceniza')
    return m.objeto(col)

def orbe(col):
    m = Malla('Arma_Orbe')
    r0 = 0.033
    perfil = [(0, -r0)] + [(r0 * math.sin(math.pi * k / 10), -r0 * math.cos(math.pi * k / 10)) for k in range(1, 10)] + [(0, r0)]
    m.torno(perfil, 'Arma_Brasa', segs=20)
    giro = Matrix.Rotation(math.radians(24), 4, 'X') @ Matrix.Rotation(math.radians(18), 4, 'Z')   # jaula ladeada, no una mira
    for ang in (0, 60, 120):                                        # jaula de hierro: tres meridianos y el ecuador
        m.toro(giro @ Matrix.Rotation(math.radians(ang), 4, 'Y') @ Matrix.Rotation(math.radians(90), 4, 'X'), 0.044, 0.0032, 'Arma_Hierro')
    m.toro(giro, 0.044, 0.0036, 'Arma_Hierro')
    m.torno([(0, 0.044), (0.006, 0.045), (0.006, 0.052), (0, 0.055)], 'Arma_Hierro', segs=10, eje=giro)
    m.torno([(0, -0.055), (0.006, -0.052), (0.006, -0.045), (0, -0.044)], 'Arma_Hierro', segs=10, eje=giro)
    return m.objeto(col)

def farol(col):
    m = Malla('Arma_Farol')
    H, ra = 0.055, 0.036                                            # medio alto del cuerpo y radio de la linterna (hexágono)
    hexa = lambda r, y: [Vector((r * math.cos(math.pi / 3 * k), y, r * math.sin(math.pi / 3 * k))) for k in range(6)]
    m.anillos([hexa(ra * 0.97, -H + 0.004), hexa(ra * 0.97, H - 0.004)], 'Arma_Vidrio', liso=False)
    m.anillos([hexa(ra + 0.006, -H - 0.010), hexa(ra + 0.006, -H), hexa(ra, -H + 0.002)], 'Arma_Laton', liso=False)
    m.anillos([hexa(ra, H - 0.002), hexa(ra + 0.006, H), hexa(ra + 0.004, H + 0.006), hexa(0.012, H + 0.030), Vector((0, H + 0.034, 0))],
              'Arma_Laton', liso=False, cerrar_fin=False)
    for k in range(6):                                              # montantes en las aristas
        a = math.pi / 3 * k
        m.caja((ra * math.cos(a), 0, ra * math.sin(a)), 0.006, 2 * H, 0.006, 'Arma_Laton', Matrix.Rotation(-a, 4, 'Y') @ Matrix.Rotation(a, 4, 'Y'))
    m.toro(Matrix.Translation((0, H + 0.046, 0)) @ Matrix.Rotation(math.radians(90), 4, 'X'), 0.011, 0.0025, 'Arma_Laton', seg_m=20, seg_n=6)
    llama = [(0, -0.026), (0.008, -0.020), (0.011, -0.010), (0.009, 0.002), (0.005, 0.014), (0, 0.026)]
    m.torno(llama, 'Arma_LuzFria', segs=12)
    m.torno([(0.006, -H + 0.002), (0.006, -0.024), (0, -0.022)], 'Arma_Laton', segs=10)   # pie de la mecha
    return m.objeto(col)

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
col = bpy.data.collections.new('Armas'); bpy.context.scene.collection.children.link(col)
objs = [daga(col), hoz(col), espada(col), orbe(col), farol(col)]
for i, o in enumerate(objs):
    o.location.x = 0.25 * i
    bpy.context.view_layer.objects.active = o
    md = o.modifiers.new('Normales', 'WEIGHTED_NORMAL'); md.keep_sharp = True
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    bb = [o.matrix_world.inverted() @ (o.matrix_world @ Vector(c)) for c in o.bound_box]
    ext = [max(v[k] for v in bb) - min(v[k] for v in bb) for k in range(3)]
    print('ARMA', o.name, 'tris', tris, 'medidas_cm', [round(e * 100, 1) for e in ext], 'materiales', [s.material.name for s in o.material_slots])
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT))
print('GUARDADO', OUT)
