# blender -b --python Art/Blender/V5/Mapa/props.py -- <salida Props.blend> [salida Props.fbx]
# El puesto del herrero (la tienda del mapa) y los adornos góticos que pueblan el escenario de Yorkaz. Quads hechos a mano
# (geometria.Malla), base en z = 0 y frente hacia -Y (como los personajes). Los vacíos "Ancla_*" marcan dónde Unity pone
# luces, llamas, el espíritu del herrero y las armas expuestas.
import bpy, sys, os, math, random
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from geometria import Malla, MATERIALES

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0]); FBX = os.path.abspath(argv[1]) if len(argv) > 1 else None

MATERIALES.update({
    'Madera': ((0.36, 0.24, 0.15), 0.0, 0.8, None, 1.0),
    'Madera_Oscura': ((0.19, 0.12, 0.08), 0.0, 0.85, None, 1.0),
    'Tela_Roja': ((0.34, 0.05, 0.05), 0.0, 0.9, None, 1.0),
    'Tela_Oro': ((0.62, 0.46, 0.16), 0.3, 0.6, None, 1.0),
    'Hierro_Forjado': ((0.12, 0.12, 0.13), 0.8, 0.5, None, 1.0),
    'Piedra_Musgo': ((0.31, 0.33, 0.29), 0.0, 0.95, None, 1.0),
    'Piedra_Oscura': ((0.2, 0.2, 0.21), 0.0, 0.9, None, 1.0),
    'Hueso_Viejo': ((0.7, 0.66, 0.55), 0.0, 0.7, None, 1.0),
    'Cera': ((0.86, 0.8, 0.64), 0.0, 0.6, None, 1.0),
    'Llama': ((1.0, 0.62, 0.22), 0.0, 0.5, ((1.0, 0.62, 0.22), 4.0), 1.0),
    'Brasa_Fragua': ((1.0, 0.3, 0.05), 0.0, 0.6, ((1.0, 0.3, 0.05), 3.0), 1.0),
    'Vidrio_Farol': ((0.92, 0.82, 0.6), 0.0, 0.1, None, 0.3),
    'Sombra_Hueca': ((0.02, 0.02, 0.02), 0.0, 1.0, None, 1.0),
})

VERT = Matrix.Rotation(math.radians(90), 4, 'X')        # el eje Y de los tornos pasa a Z (vertical)
def vertical(x, y, z=0.0): return Matrix.Translation((x, y, z)) @ VERT
def rot(eje, grados): return Matrix.Rotation(math.radians(grados), 4, eje)

def rejilla(m, f, nu, nv, mat, mat_fn=None, grosor=0.008):
    """Superficie f(u, v) -> Vector con nu x nv quads y dos caras (dos capas separadas 'grosor'): la tela se ve por ambos lados."""
    def normal(u, v, e=1e-3):
        du = f(min(u + e, 1), v) - f(max(u - e, 0), v); dv = f(u, min(v + e, 1)) - f(u, max(v - e, 0))
        return du.cross(dv).normalized()
    for lado in (1, -1):
        vs = [[m.bm.verts.new(f(i / nu, j / nv) + normal(i / nu, j / nv) * grosor * 0.5 * lado) for j in range(nv + 1)] for i in range(nu + 1)]
        for i in range(nu):
            for j in range(nv):
                q = (vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1])
                m._cara(q if lado > 0 else q[::-1], mat_fn(i, j) if mat_fn else mat, True)

def extruir(m, perfil, y0, y1, mat, liso=False):
    """Perfil cerrado [(x, z)] en el plano XZ, extruido de y0 a y1 (lápidas)."""
    a = [m.bm.verts.new((x, y0, z)) for x, z in perfil]; b = [m.bm.verts.new((x, y1, z)) for x, z in perfil]
    n = len(perfil)
    for i in range(n): m._cara((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]), mat, liso)
    m._cara(a[::-1], mat, liso); m._cara(b, mat, liso)

def viga(m, p0, p1, ancho, mat):
    """Caja de sección cuadrada entre dos puntos."""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    M = Matrix.Translation((p0 + p1) / 2) @ d.to_track_quat('Y', 'Z').to_matrix().to_4x4()
    m.caja((0, 0, 0), ancho, d.length, ancho, mat, M)

def ancla(nombre, padre, pos, mat3=None):
    e = bpy.data.objects.new(nombre, None); e.empty_display_size = 0.1
    bpy.context.scene.collection.objects.link(e); e.parent = padre
    M = (mat3.to_4x4() if mat3 else Matrix()); M.translation = Vector(pos); e.matrix_world = M
    return e

def caja_madera(m, c, lado, rnd=0.0):
    x, y, z = c; L = lado
    m.caja((x, y, z + L / 2), L * 0.94, L * 0.94, L * 0.94, 'Madera')
    for dx in (-1, 1):
        for dy in (-1, 1):
            m.caja((x + dx * L * 0.47, y + dy * L * 0.47, z + L / 2), 0.05, 0.05, L, 'Madera_Oscura')
    for dz in (0.03, L - 0.03):
        for dy in (-1, 1): m.caja((x, y + dy * L * 0.47, z + dz), L, 0.05, 0.05, 'Madera_Oscura')
        for dx in (-1, 1): m.caja((x + dx * L * 0.47, y, z + dz), 0.05, L, 0.05, 'Madera_Oscura')

def barril(m, x, y, z=0.0, h=0.9, r=0.3):
    perfil = [(0, 0)] + [(r * (0.84 + 0.16 * math.sin(math.pi * k / 8)), h * k / 8) for k in range(9)] + [(0, h)]
    m.torno(perfil, 'Madera', segs=16, eje=vertical(x, y, z))
    for f in (0.12, 0.5, 0.88):
        rr = r * (0.84 + 0.16 * math.sin(math.pi * f)) + 0.006
        m.toro(Matrix.Translation((x, y, z + h * f)) @ VERT, rr, 0.012, 'Hierro_Forjado', seg_m=24, seg_n=4)

def llama_vela(m, x, y, z, h=0.07, r=0.018):
    m.torno([(0, 0), (r * 0.7, h * 0.2), (r, h * 0.45), (r * 0.6, h * 0.75), (0, h)], 'Llama', segs=8, eje=vertical(x, y, z))

# ---------------------------------------------------------------- el puesto del herrero
def puesto(col):
    m = Malla('Puesto_Herrero')
    # postes (los de atrás más altos: el toldo cae hacia delante) y vigas siempre por debajo de la lona, que se apoya en ellas
    for x in (-1.4, 1.4):
        m.caja((x, -0.85, 1.15), 0.12, 0.12, 2.3, 'Madera_Oscura'); m.caja((x, 0.8, 1.35), 0.12, 0.12, 2.7, 'Madera_Oscura')
    viga(m, (-1.5, -0.85, 2.28), (1.5, -0.85, 2.28), 0.11, 'Madera'); viga(m, (-1.5, 0.8, 2.68), (1.5, 0.8, 2.68), 0.11, 'Madera')
    for x in (-1.4, 1.4): viga(m, (x, -0.85, 2.2), (x, 0.8, 2.62), 0.09, 'Madera')
    # mostrador con tablas, banda de hierro y tapa que sobresale
    m.caja((0, -0.55, 0.5), 2.6, 0.55, 1.0, 'Madera_Oscura')
    m.caja((0, -0.58, 1.035), 2.76, 0.72, 0.07, 'Madera')
    for i in range(5): m.caja((-1.04 + 0.52 * i, -0.84, 0.5), 0.49, 0.03, 0.92, 'Madera')
    for z in (0.18, 0.82): m.caja((0, -0.865, z), 2.62, 0.02, 0.06, 'Hierro_Forjado')
    # pared del fondo: tablas, riel con clavijas para las armas y repisa para el orbe
    m.caja((0, 0.84, 1.4), 2.7, 0.05, 2.5, 'Madera_Oscura')
    for i in range(9): m.caja((-1.2 + 0.3 * i, 0.81, 1.4), 0.025, 0.02, 2.45, 'Madera')
    m.caja((-0.1, 0.78, 1.9), 2.2, 0.06, 0.06, 'Madera')
    for x in (-0.75, -0.1, 0.55):
        m.torno([(0.018, 0), (0.018, 0.09), (0.03, 0.1), (0, 0.11)], 'Hierro_Forjado', segs=8, eje=Matrix.Translation((x, 0.78, 1.9)) @ rot('Z', 180))
    m.caja((1.0, 0.68, 1.2), 0.62, 0.28, 0.04, 'Madera')
    for x in (0.78, 1.22): viga(m, (x, 0.81, 1.0), (x, 0.6, 1.18), 0.03, 'Hierro_Forjado')
    # yunque sobre un tocón, a la derecha detrás del mostrador
    m.torno([(0, 0), (0.24, 0), (0.22, 0.04), (0.21, 0.46), (0.19, 0.5), (0, 0.5)], 'Madera', segs=14, eje=vertical(0.95, 0.15))
    m.caja((0.95, 0.15, 0.53), 0.3, 0.2, 0.06, 'Hierro_Forjado'); m.caja((0.95, 0.15, 0.6), 0.16, 0.12, 0.09, 'Hierro_Forjado')
    m.caja((0.95, 0.15, 0.7), 0.44, 0.16, 0.12, 'Hierro_Forjado')
    m.torno([(0.06, 0), (0.045, 0.07), (0.02, 0.15), (0, 0.18)], 'Hierro_Forjado', segs=10, eje=Matrix.Translation((1.17, 0.15, 0.7)) @ rot('Z', -90))
    # fragua de piedra con brasas, a la izquierda
    m.caja((-0.95, 0.35, 0.3), 0.72, 0.56, 0.6, 'Piedra_Oscura')
    m.caja((-0.95, 0.35, 0.62), 0.56, 0.4, 0.05, 'Brasa_Fragua')
    for dx in (-1, 1): m.caja((-0.95 + dx * 0.33, 0.35, 0.66), 0.06, 0.56, 0.08, 'Piedra_Oscura')
    # farol colgado del poste delantero izquierdo
    viga(m, (-1.4, -0.86, 2.1), (-1.4, -1.25, 2.1), 0.04, 'Hierro_Forjado')
    for k in range(3): m.toro(Matrix.Translation((-1.4, -1.22, 2.06 - 0.045 * k)) @ rot('Z', 90 * k), 0.016, 0.004, 'Hierro_Forjado', seg_m=10, seg_n=4)
    lf = vertical(-1.4, -1.22, 1.72)
    m.torno([(0, 0), (0.08, 0.0), (0.085, 0.02), (0.075, 0.03)], 'Hierro_Forjado', segs=6, eje=lf)
    m.torno([(0.072, 0.03), (0.072, 0.2)], 'Vidrio_Farol', segs=6, eje=lf)
    m.torno([(0.075, 0.2), (0.085, 0.21), (0.03, 0.28), (0, 0.29)], 'Hierro_Forjado', segs=6, eje=lf)
    llama_vela(m, -1.4, -1.22, 1.78, 0.08, 0.025)
    # letrero colgado de la viga delantera, con un yunque de hierro
    for x in (-0.3, 0.3): viga(m, (x, -0.86, 2.23), (x, -0.86, 2.04), 0.012, 'Hierro_Forjado')
    m.caja((0, -0.87, 1.9), 0.9, 0.04, 0.28, 'Madera')                 # por debajo del faldón: se lee entero
    m.caja((0, -0.9, 1.94), 0.36, 0.02, 0.07, 'Hierro_Forjado'); m.caja((0, -0.9, 1.87), 0.12, 0.02, 0.07, 'Hierro_Forjado')
    m.caja((0, -0.9, 1.82), 0.26, 0.02, 0.04, 'Hierro_Forjado')
    # toldo de lona que cede en el centro, con faldón festoneado y ribete dorado
    def toldo(u, v):
        x = -1.65 + 3.3 * u; y = 0.92 - 2.1 * v; z = 2.8 - 0.47 * v - 0.12 * math.sin(math.pi * v) * (1 - 0.3 * abs(2 * u - 1))
        return Vector((x, y, z))
    rejilla(m, toldo, 14, 8, 'Tela_Roja')
    def faldon(u, v):
        x = -1.65 + 3.3 * u; borde = 0.08 * abs(math.sin(math.pi * 7 * u))
        return Vector((x, -1.18, 2.33 - (0.24 - borde) * v))
    rejilla(m, faldon, 28, 3, 'Tela_Roja', mat_fn=lambda i, j: 'Tela_Oro' if j == 2 else 'Tela_Roja')
    # cajas y un barril a los lados
    caja_madera(m, (-1.95, -0.45, 0), 0.5); caja_madera(m, (-1.95, -0.45, 0.5), 0.36); caja_madera(m, (-2.0, 0.2, 0), 0.44)
    barril(m, 1.95, -0.35)
    ob = m.objeto(col)
    ancla('Ancla_Mercader', ob, (0, -0.25, 1.5))
    ancla('Ancla_Fragua', ob, (-0.95, 0.35, 0.72))
    ancla('Ancla_Farol', ob, (-1.4, -1.22, 1.82))
    ancla('Ancla_Frente', ob, (0, -1.7, 0))
    colgada = Matrix(((0, 0, 1), (-1, 0, 0), (0, -1, 0)))             # arma colgada: hoja hacia abajo, cara hacia delante
    for nombre, x in (('Daga', -0.75), ('Hoz', -0.1), ('Espada', 0.55)):
        ancla(f'Ancla_Exhibidor_{nombre}', ob, (x, 0.74, 1.86 if nombre != 'Espada' else 1.9), colgada)
    ancla('Ancla_Exhibidor_Orbe', ob, (1.0, 0.68, 1.29))
    ancla('Ancla_Exhibidor_Farol', ob, (1.15, 0.6, 1.95))
    return ob

# ---------------------------------------------------------------- adornos
def lapida(col):
    m = Malla('Lapida')
    perfil = [(-0.25, 0.08), (0.25, 0.08), (0.25, 0.62)] + [(0.25 * math.cos(math.pi * k / 10), 0.62 + 0.25 * math.sin(math.pi * k / 10)) for k in range(1, 10)] + [(-0.25, 0.62)]
    extruir(m, perfil, -0.06, 0.06, 'Piedra_Musgo')
    m.caja((0, 0, 0.04), 0.6, 0.22, 0.08, 'Piedra_Oscura')
    m.caja((0, -0.062, 0.62), 0.22, 0.006, 0.035, 'Piedra_Oscura'); m.caja((0, -0.062, 0.62), 0.035, 0.006, 0.26, 'Piedra_Oscura')   # cruz grabada
    return m.objeto(col)

def cruz(col):
    m = Malla('Cruz_Piedra')
    m.caja((0, 0, 0.12), 0.5, 0.34, 0.24, 'Piedra_Oscura')
    m.caja((0, 0, 0.8), 0.16, 0.12, 1.12, 'Piedra_Musgo'); m.caja((0, 0, 1.05), 0.62, 0.12, 0.15, 'Piedra_Musgo')
    m.toro(Matrix.Translation((0, 0, 1.05)), 0.2, 0.035, 'Piedra_Musgo', seg_m=24, seg_n=6)
    return m.objeto(col)

def sarcofago(col):
    m = Malla('Sarcofago')
    m.caja((0, 0, 0.04), 0.98, 2.12, 0.08, 'Piedra_Oscura')
    m.caja((0, 0, 0.36), 0.86, 2.0, 0.56, 'Piedra_Musgo')
    for z in (0.16, 0.56): m.caja((0, 0, z), 0.89, 2.03, 0.05, 'Piedra_Oscura')
    tapa = Matrix.Translation((0.1, 0.22, 0.7)) @ rot('Z', 7)        # la losa corrida: alguien la empujó
    m.caja((0, 0, 0), 0.92, 2.05, 0.11, 'Piedra_Oscura', tapa)
    m.caja((0, 0, 0.07), 0.12, 0.9, 0.03, 'Piedra_Musgo', tapa); m.caja((0, 0.15, 0.07), 0.5, 0.12, 0.03, 'Piedra_Musgo', tapa)
    return m.objeto(col)

def candelabro(col):
    m = Malla('Candelabro')
    for k in range(3):
        a = math.radians(120 * k + 90)
        viga(m, (0.03 * math.cos(a), 0.03 * math.sin(a), 0.16), (0.26 * math.cos(a), 0.26 * math.sin(a), 0.0), 0.03, 'Hierro_Forjado')
    m.torno([(0, 0.1), (0.05, 0.12), (0.025, 0.2), (0.02, 0.6), (0.04, 0.64), (0.02, 0.68), (0.018, 1.25), (0.05, 1.3), (0.11, 1.33), (0.11, 1.35), (0, 1.36)],
            'Hierro_Forjado', segs=12, eje=vertical(0, 0))
    anclas = []
    for k in range(3):
        a = math.radians(120 * k + 30); x, y = 0.22 * math.cos(a), 0.22 * math.sin(a)
        viga(m, (0, 0, 1.33), (x, y, 1.4), 0.02, 'Hierro_Forjado')
        m.torno([(0, 0), (0.035, 0.0), (0.04, 0.03), (0.03, 0.035)], 'Hierro_Forjado', segs=10, eje=vertical(x, y, 1.38))
        h = 0.14 + 0.05 * k
        m.torno([(0, 0), (0.024, 0), (0.024, h), (0.018, h + 0.006), (0, h + 0.008)], 'Cera', segs=10, eje=vertical(x, y, 1.41))
        llama_vela(m, x, y, 1.41 + h + 0.004); anclas.append((x, y, 1.41 + h + 0.04))
    ob = m.objeto(col)
    for i, p in enumerate(anclas): ancla(f'Ancla_Llama_{i + 1}', ob, p)
    return ob

def huesos(col):
    m = Malla('Huesos')
    rnd = random.Random(11)
    def hueso(p, ang, largo):
        M = Matrix.Translation(p) @ rot('Z', ang) @ rot('X', rnd.uniform(-8, 8))   # tumbado en el suelo
        m.torno([(0, -largo / 2 - 0.025), (0.03, -largo / 2 - 0.02), (0.035, -largo / 2), (0.016, -largo / 2 + 0.05), (0.014, 0),
                 (0.016, largo / 2 - 0.05), (0.035, largo / 2), (0.03, largo / 2 + 0.02), (0, largo / 2 + 0.025)], 'Hueso_Viejo', segs=8, eje=M)
    for i in range(6): hueso((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), 0.03 + 0.03 * (i % 2)), rnd.uniform(0, 180), rnd.uniform(0.3, 0.45))
    for x, y, giro in ((0.12, -0.05, 15), (-0.2, 0.18, -30)):
        C = Matrix.Translation((x, y, 0.09)) @ rot('Z', giro)
        m.torno([(0, -0.09), (0.06, -0.08), (0.09, -0.02), (0.09, 0.03), (0.07, 0.07), (0, 0.095)], 'Hueso_Viejo', segs=12,
                eje=C @ rot('X', -90) @ Matrix.Diagonal((1.0, 1.0, 1.15, 1.0)))
        for dx in (-0.035, 0.035): m.torno([(0, 0), (0.022, 0.0), (0, 0.004)], 'Sombra_Hueca', segs=10, eje=C @ Matrix.Translation((dx, -0.088, 0.005)) @ rot('X', 90))
        m.caja((0, -0.06, -0.06), 0.09, 0.07, 0.04, 'Hueso_Viejo', C)
    return m.objeto(col)

def verja(col):
    m = Malla('Verja')
    lanza = [(0, 0), (0.012, 0), (0.02, 0.015), (0.008, 0.04), (0, 0.07)]
    for x in (-1.0, 1.0):
        m.caja((x, 0, 0.7), 0.08, 0.08, 1.4, 'Hierro_Forjado'); m.torno([(0, 0), (0.05, 0), (0.06, 0.04), (0.02, 0.1), (0, 0.16)], 'Hierro_Forjado', segs=8, eje=vertical(x, 0, 1.4))
    for z in (0.22, 1.08): m.caja((0, 0, z), 2.0, 0.03, 0.04, 'Hierro_Forjado')
    for i in range(9):
        x = -0.8 + 0.2 * i
        m.caja((x, 0, 0.62), 0.022, 0.022, 1.24, 'Hierro_Forjado'); m.torno(lanza, 'Hierro_Forjado', segs=6, eje=vertical(x, 0, 1.24))
    return m.objeto(col)

def estandarte(col):
    m = Malla('Estandarte')
    m.torno([(0, 0), (0.06, 0), (0.05, 0.05), (0.035, 0.08), (0.032, 3.0), (0.05, 3.02), (0.02, 3.12), (0, 3.25)], 'Madera_Oscura', segs=10, eje=vertical(0, 0))
    viga(m, (-0.5, -0.1, 2.85), (0.5, -0.1, 2.85), 0.04, 'Madera_Oscura'); viga(m, (0, -0.03, 2.85), (0, -0.1, 2.85), 0.03, 'Hierro_Forjado')
    def tela(u, v):
        ancho = 0.42 * (1 - 0.65 * max(0.0, v - 0.75) / 0.25 * (1 - abs(2 * u - 1)))   # termina en dos puntas
        x = -ancho + 2 * ancho * u; return Vector((x, -0.12 + 0.03 * math.sin(math.pi * 2 * v + u * 2), 2.82 - 1.6 * v))   # delante del palo, sin tocarlo
    rejilla(m, tela, 6, 12, 'Tela_Roja', mat_fn=lambda i, j: 'Tela_Oro' if i in (0, 5) or j in (0, 11) else 'Tela_Roja')
    return m.objeto(col)

def brasero_pie(col):
    m = Malla('Brasero_Pie')
    for k in range(3):
        a = math.radians(120 * k)
        viga(m, (0.08 * math.cos(a), 0.08 * math.sin(a), 0.85), (0.32 * math.cos(a), 0.32 * math.sin(a), 0.0), 0.04, 'Hierro_Forjado')
    m.torno([(0, 0.82), (0.12, 0.83), (0.28, 0.9), (0.34, 1.02), (0.32, 1.04), (0.26, 0.95), (0, 0.9)], 'Hierro_Forjado', segs=14, eje=vertical(0, 0))
    m.torno([(0, 0.93), (0.25, 0.95), (0.22, 0.99), (0, 1.0)], 'Brasa_Fragua', segs=12, eje=vertical(0, 0))
    ob = m.objeto(col); ancla('Ancla_Fuego', ob, (0, 0, 1.02))
    return ob

def caja(col):
    m = Malla('Caja'); caja_madera(m, (0, 0, 0), 0.55); return m.objeto(col)

def barril_suelto(col):
    m = Malla('Barril'); barril(m, 0, 0); return m.objeto(col)

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
col = bpy.data.collections.new('Props'); bpy.context.scene.collection.children.link(col)
objs = [f(col) for f in (puesto, lapida, cruz, sarcofago, candelabro, huesos, verja, estandarte, brasero_pie, caja, barril_suelto)]
for o in objs:
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    ext = [max(v.co[k] for v in o.data.vertices) - min(v.co[k] for v in o.data.vertices) for k in range(3)]
    print('PROP', o.name, 'tris', tris, 'medidas_m', [round(e, 2) for e in ext], 'anclas', [c.name for c in o.children])
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('GUARDADO', OUT)
if FBX:
    for o in bpy.data.objects: o.select_set(True)
    os.makedirs(os.path.dirname(FBX), exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=FBX, use_selection=True, object_types={'MESH', 'EMPTY'}, use_mesh_modifiers=True,
                             axis_forward='-Z', axis_up='Y', bake_anim=False, path_mode='STRIP')
    print('EXPORTADO', FBX)
