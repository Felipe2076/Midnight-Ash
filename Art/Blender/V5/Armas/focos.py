# blender -b <Elfo animado.blend> --python Art/Blender/V5/Armas/focos.py -- <Armas.blend> <agarre.json> <focos.json>
# Dónde flotan las armas mágicas junto a la mano izquierda: se prueba una rejilla de puntos en el espacio de Hand.L y se
# queda el más cercano a la mano que, en todos los fotogramas de todos los clips, deja holgura con el cuerpo, la ropa,
# la mano, las armas empuñadas y el suelo. El foco se orienta derecho en la Guardia.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import colision

argv = sys.argv[sys.argv.index('--') + 1:]
BLEND, AGARRE, OUT = argv
HOLGURA = 0.015
sc = bpy.context.scene
rig = next(o for o in sc.objects if o.type == 'ARMATURE')
mo = next(o for o in sc.objects if o.type == 'MESH' and o.parent == rig)
for m in mo.modifiers:
    if m.type == 'CORRECTIVE_SMOOTH': m.show_viewport = False
pb = rig.pose.bones
acts = sorted(bpy.data.actions, key=lambda a: a.name)
rig.animation_data.action = None
for b in pb: b.matrix_basis.identity()
bpy.context.view_layer.update()
cuerpo = colision.Cuerpo(rig, mo)
armas = colision.Armas(cuerpo, BLEND, AGARRE)

# esferas que envuelven cada foco (en su espacio local, Y arriba)
with bpy.data.libraries.load(os.path.abspath(BLEND)) as (src, dst): dst.meshes = ["Arma_Orbe", "Arma_Farol"]
ESFERAS = {}
for me in dst.meshes:
    co = np.array([v.co for v in me.vertices]); partes = [co[co[:, 1] < 0.06], co[co[:, 1] >= 0.06]]
    ESFERAS[me.name] = [(p.mean(0) if i else np.zeros(3), float(np.linalg.norm(p - (p.mean(0) if i else 0), axis=1).max())) for i, p in enumerate(partes) if len(p)]
    print('ESFERAS', me.name, [(tuple(np.round(c, 3)), round(r, 3)) for c, r in ESFERAS[me.name]])

def poner(a, f):
    rig.animation_data.action = a; rig.animation_data.action_slot = a.slots[0]; sc.frame_set(f)

guardia = next(a for a in acts if a.name.endswith('_Guardia'))
poner(guardia, 1)
Mw = rig.matrix_world @ pb['Hand.L'].matrix
R_f = Mw.to_3x3().inverted() @ Matrix.Rotation(math.radians(90), 3, 'X')  # derecho en la guardia: su Y (arriba) va a la Z del mundo
punta = rig.matrix_world @ pb['Hand.L'].tail; fuera = punta - rig.matrix_world @ pb['Chest'].head; fuera.z = 0; fuera.normalize()
OBJETIVO = np.array(Mw.inverted() @ (punta + fuera * 0.08 + Vector((0, 0, 0.03))))   # delante de las yemas, hacia fuera del cuerpo
Lh = pb['Hand.L'].bone.length
g = np.arange(-0.16, 0.1601, 0.02)
P = np.array([(a, b, c) for a in g for b in g for c in g])
dmano = np.linalg.norm(P - np.array([0, Lh * 0.45, 0]), axis=1)
P, dmano = P[(dmano > 0.06) & (dmano < 0.18)], dmano[(dmano > 0.06) & (dmano < 0.18)]
dpunta = np.linalg.norm(P - OBJETIVO, axis=1)                            # flota delante de las yemas, no junto al antebrazo
print('CANDIDATOS', len(P))

def holguras(Pc, paso):
    """Para cada foco: holgura mínima de cada candidato en todos los fotogramas (cada 'paso')."""
    out = {n: np.full(len(Pc), 1.0) for n in ESFERAS}
    for a in acts:
        for f in range(int(a.frame_range[0]), int(a.frame_range[1]) + 1, paso):
            poner(a, f); co = cuerpo.coords()
            cuerpo_bvh = BVHTree.FromPolygons([Vector(c) for c in co], armas.p_todo)
            bvh_armas = [BVHTree.FromPolygons([Vector(c) for c in w], pm + pr) for w, pm, pr in armas.colocadas().values()]
            M = rig.matrix_world @ pb['Hand.L'].matrix; Mr = np.array(M.to_3x3()); Mt = np.array(M.translation)
            for n, esf in ESFERAS.items():
                for c, r in esf:
                    W = (Pc + np.array(R_f) @ c) @ Mr.T + Mt
                    h = np.empty(len(W))
                    for i, w in enumerate(W):
                        v = Vector(w); loc, nor, _, d = cuerpo_bvh.find_nearest(v)
                        d = -d if (v - loc).dot(nor) < 0 else d                   # dentro del cuerpo: negativa
                        for t in bvh_armas:
                            hit = t.find_nearest(v, d + r)
                            if hit[0] is not None: d = min(d, hit[3])
                        h[i] = min(d, w[2]) - r
                    out[n] = np.minimum(out[n], h)
    return out

gruesa = holguras(P, 3)
res = {}
for n in ESFERAS:
    cand = np.nonzero(gruesa[n] >= HOLGURA + 0.005)[0]
    if len(cand) == 0: cand = np.argsort(-gruesa[n])[:20]
    cand = cand[np.argsort(dpunta[cand])][:40]                              # los más cercanos a las yemas
    fina = holguras(P[cand], 1)[n]
    ok = np.nonzero(fina >= HOLGURA)[0]
    i = cand[ok[np.argmin(dpunta[cand][ok])]] if len(ok) else cand[int(np.argmax(fina))]
    h = float(fina[list(cand).index(i)])
    M = Matrix.Translation(Vector(P[i])) @ R_f.to_4x4()
    res[n] = {'mano': [list(r) for r in M], 'esferas': [(list(map(float, c)), r) for c, r in ESFERAS[n]],
              'holgura_cm': round(h * 100, 2), 'distancia_mano_cm': round(float(dmano[i]) * 100, 1)}
    print('FOCO', n, 'punto', tuple(np.round(P[i], 3)), 'holgura', round(h * 100, 2), 'cm', 'a', round(float(dmano[i]) * 100, 1), 'cm de la mano')
json.dump(res, open(OUT, 'w'), indent=1)
print('GUARDADO', OUT)
