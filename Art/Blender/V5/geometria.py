# Geometría en quads con bmesh y materiales Principled por nombre, compartida por las armas y los adornos del mapa.
# Cada script registra sus materiales en MATERIALES: color base, metálico, rugosidad, emisión (color, fuerza), alfa.
import bpy, bmesh, math
from mathutils import Vector, Matrix

MATERIALES = {}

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

