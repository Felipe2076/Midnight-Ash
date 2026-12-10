import bpy, sys, os, itertools
sys.path.insert(0, os.path.dirname(__file__))
import anim_lib, personajes
from mathutils import Vector
TAG = sys.argv[sys.argv.index('--') + 1]
ob = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
R = anim_lib.Rig(ob, personajes.CFG[TAG]); ob.animation_data_clear()
H = personajes.CFG[TAG]['altura']
def hand(bra, ant):
    for b in R.pb: b.matrix_basis.identity()
    for ch, v in (('bra.L', bra), ('ant.L', ant)):
        for bn, (loc, q) in R.channel(ch, v).items(): R.pb[bn].rotation_quaternion = q
    bpy.context.view_layer.update()
    return R.pb['Hand.L'].tail.copy(), R.pb['Forearm.L'].head.copy()
sh = R.pb['UpperArm.L'].head.copy()
# objetivos relativos al hombro izquierdo (x fuera, y adelante, z arriba), en alturas
targets = {'arriba_v': ((0.10, 0.06, 0.30), (30, 0)), 'arriba_alto': ((0.06, 0.02, 0.33), (25, 0)), 'oreja': ((-0.01, 0.05, 0.10), (125, -30)), 'orbe_ancho': ((-0.02, 0.17, -0.10), (70, -40))}

for name, (t, ant) in targets.items():
    tgt = sh + Vector((t[0] * H, -t[1] * H, t[2] * H))
    best = None
    for sw, ab, tw in itertools.product(range(-60, 181, 10), range(-40, 161, 10), (-40, -20, 0, 20, 40)):
        hp, el = hand((sw, ab, tw), ant)
        d = (hp - tgt).length + (0.3 if el.x < 0.05 else 0)  # el codo no cruza la línea media
        if best is None or d < best[0]: best = (d, (sw, ab, tw))
    sw0, ab0, tw0 = best[1]
    for sw, ab, tw in itertools.product(range(sw0 - 8, sw0 + 9, 2), range(ab0 - 8, ab0 + 9, 2), range(tw0 - 10, tw0 + 11, 5)):
        hp, el = hand((sw, ab, tw), ant)
        d = (hp - tgt).length + (0.3 if el.x < 0.05 else 0)
        if d < best[0]: best = (d, (sw, ab, tw))
    print(f'POSE {name}: bra={best[1]} ant={ant} error={best[0]*100:.1f}cm')
