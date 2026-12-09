# Qué piezas de la Sombra refinada se cruzan (por zonas, en el peor fotograma de cada clip).
import bpy, sys, os, collections
import numpy as np
sys.path[:0] = [os.path.join(os.environ['MA_REPO'], 'Art/Blender/V5'), os.path.dirname(os.path.abspath(__file__))]
import colision, enemigos_cfg
sc = bpy.context.scene
rig = next(o for o in sc.objects if o.type == 'ARMATURE'); mo = next(o for o in sc.objects if o.type == 'MESH' and o.parent == rig)
nom = list(mo['piezas']); pz = np.empty(len(mo.data.vertices), np.int64); mo.data.attributes['pieza'].data.foreach_get('value', pz)
corto = lambda i: nom[i].split(' | ')[0] + ('.' + nom[i].rsplit('.', 1)[1] if nom[i][-4:-3] == '.' else '')
rig.animation_data.action = None
for b in rig.pose.bones: b.matrix_basis.identity()
bpy.context.view_layer.update()
cu = colision.Cuerpo(rig, mo, enemigos_cfg.EXTRA_PARES.get('Sombriente', ()))
for a in sorted(bpy.data.actions, key=lambda a: a.name):
    rig.animation_data.action = a; rig.animation_data.action_slot = a.slots[0]
    peor = (0, None, None)
    for f in range(int(a.frame_range[0]), int(a.frame_range[1]) + 1):
        sc.frame_set(f); co = cu.coords(); pr = cu.pares(co); n = sum(len(v) for v in pr.values())
        if n > peor[0]: peor = (n, f, pr)
    if not peor[0]: print('CLIP', a.name, 'limpio'); continue
    c = collections.Counter()
    for k, v in peor[2].items():
        for i, j in v:
            pi = corto(pz[cu.polys[k[0]][i][0]]); pj = corto(pz[cu.polys[k[1]][j][0]]); c[(pi, pj)] += 1
    print('CLIP', a.name, 'f', peor[1], peor[0], c.most_common(8))
