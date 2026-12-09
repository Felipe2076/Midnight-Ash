# blender -b --python Art/Blender/V5/Armas/armas.py -- <salida Armas.blend> <agarre.json>
# Modela las cinco armas de la tienda en quads (perfiles de torno, secciones a lo largo de la hoja y anillos).
# Empuñadas: origen en el centro del mango, +Y hacia la punta, +Z hacia el filo (los nudillos), mango de radio R.
# Mágicas: origen en su centro (flotan junto a la mano izquierda).
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, AGARRE = argv[0], json.load(open(argv[1]))
R = AGARRE['radio']; HL = AGARRE['largo'] / 2
HM = HL + 0.004   # mango visible: guarda y pomo quedan justo fuera de la mano (lo comprobado en agarre.py es ±HL)

MATERIALES = {  # color base, metálico, rugosidad, emisión (color, fuerza), alfa
    'Arma_Hueso': ((0.80, 0.75, 0.62), 0.0, 0.55, None, 1.0),
    'Arma_Cuero': ((0.20, 0.12, 0.08), 0.0, 0.8, None, 1.0),
    'Arma_Hierro': ((0.16, 0.16, 0.18), 0.85, 0.42, None, 1.0),
    'Arma_Ceniza': ((0.52, 0.50, 0.48), 0.8, 0.32, None, 1.0),
    'Arma_Laton': ((0.50, 0.38, 0.18), 0.9, 0.38, None, 1.0),
    'Arma_Brasa': ((1.0, 0.32, 0.04), 0.0, 0.5, ((1.0, 0.32, 0.04), 3.0), 1.0),
    'Arma_LuzFria': ((0.6, 0.82, 1.0), 0.0, 0.5, ((0.6, 0.82, 1.0), 3.0), 1.0),
    'Arma_Vidrio': ((0.72, 0.86, 1.0), 0.0, 0.05, None, 0.3),
}

def material(name):
    m = bpy.data.materials.get(name)
    if m: return m
    base, met, rough, emi, alfa = MATERIALES[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*base, 1); p.inputs['Metallic'].default_value = met
    p.inputs['Roughness'].default_value = rough; p.inputs['Alpha'].default_value = alfa
    if emi: p.inputs['Emission Color'].default_value = (*emi[0], 1); p.inputs['Emission Strength'].default_value = emi[1]
    m.diffuse_color = (*base, alfa)
    if alfa < 1: m.surface_render_method = 'BLENDED'
    return m

class Malla:
    """Geometría en quads construida a mano con bmesh."""
    def __init__(self, nombre):
        self.nombre, self.bm, self.mats = nombre, bmesh.new(), []

    def _m(self, name):
        if name not in self.mats: self.mats.append(name)
        return self.mats.index(name)

    def _cara(self, vs, mat, liso):
        f = self.bm.faces.new(vs); f.material_index = self._m(mat); f.smooth = liso; return f

    def anillos(self, rings, mat, liso=True, cerrar_ini=True, cerrar_fin=True, mat_fn=None):
        """rings: lista de lazos cerrados (mismo número de puntos) o de puntos sueltos (polo). Une lazos consecutivos con quads."""
        vr = [[self.bm.verts.new(p) for p in r] if isinstance(r, list) else self.bm.verts.new(r) for r in rings]
        for i in range(len(vr) - 1):
            a, b = vr[i], vr[i + 1]
            if isinstance(a, list) and isinstance(b, list):
                k = len(a)
                for j in range(k):
                    self._cara((a[j], a[(j + 1) % k], b[(j + 1) % k], b[j]), mat_fn(i, j) if mat_fn else mat, liso)
            else:  # polo: abanico de triángulos
                ring, pole, inv = (a, b, False) if isinstance(a, list) else (b, a, True)
                k = len(ring)
                for j in range(k):
                    vs = (ring[j], ring[(j + 1) % k], pole)
                    self._cara(vs[::-1] if inv else vs, mat_fn(i, j) if mat_fn else mat, liso)
        if cerrar_ini and isinstance(vr[0], list): self._cara(vr[0][::-1], mat, liso)
        if cerrar_fin and isinstance(vr[-1], list): self._cara(vr[-1], mat, liso)

    def torno(self, perfil, mat, segs=20, liso=True, eje=Matrix()):
        """perfil [(radio, y)] alrededor del eje Y local (eje: matriz que lo coloca). Radio 0 = polo."""
        rings = []
        for r, y in perfil:
            if r <= 1e-6: rings.append(eje @ Vector((0, y, 0)))
            else: rings.append([eje @ Vector((r * math.cos(2 * math.pi * j / segs), y, r * math.sin(2 * math.pi * j / segs))) for j in range(segs)])
        self.anillos(rings, mat, liso)

    def toro(self, M, Rm, r, mat, seg_m=28, seg_n=8):
        """Anillo en el plano XZ de la matriz M (eje Y = normal del anillo)."""
        vs = [[self.bm.verts.new(M @ Vector(((Rm + r * math.cos(2 * math.pi * j / seg_n)) * math.cos(2 * math.pi * i / seg_m),
                                             r * math.sin(2 * math.pi * j / seg_n),
                                             (Rm + r * math.cos(2 * math.pi * j / seg_n)) * math.sin(2 * math.pi * i / seg_m))))
               for j in range(seg_n)] for i in range(seg_m)]
        for i in range(seg_m):
            for j in range(seg_n):
                a, b = vs[i], vs[(i + 1) % seg_m]
                self._cara((a[j], a[(j + 1) % seg_n], b[(j + 1) % seg_n], b[j]), mat, True)

    def caja(self, c, sx, sy, sz, mat, M=Matrix()):
        h = [Vector((x * sx / 2, y * sy / 2, z * sz / 2)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        v = [self.bm.verts.new(M @ (Vector(c) + p)) for p in h]
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            self._cara([v[i] for i in q], mat, False)

    def objeto(self, col):
        me = bpy.data.meshes.new(self.nombre)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        self.bm.to_mesh(me); self.bm.free()
        for n in self.mats: me.materials.append(material(n))
        ob = bpy.data.objects.new(self.nombre, me); col.objects.link(ob)
        return ob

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
