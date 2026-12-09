# blender -b <P>_anim.blend --python paquetes_v4.py -- <carpeta Movimientos>
# Escribe las acciones en bibliotecas por grupo (como los paquetes anteriores) para enlazarlas o anexarlas.
import bpy, sys, os
argv = sys.argv[sys.argv.index('--') + 1:]
out = os.path.abspath(argv[0]); os.makedirs(out, exist_ok=True)  # Blender resolvería una ruta relativa contra la raíz del disco
GRUPOS = {'Locomocion': ('Guardia', 'Avance', 'Carrera', 'Retroceso', 'PasoLateral'),
          'Combate': ('Ataque', 'Conjuro', 'Zarpazo', 'Replica', 'Contraataque'),
          'Defensa': ('Parry', 'Desvio', 'Esquiva', 'SaltoAtras', 'Barrera', 'Canalizacion', 'Amenaza', 'Proteccion'),
          'Reacciones': ('Golpe', 'Muerte')}
total = 0
for g, names in GRUPOS.items():
    acts = {a for a in bpy.data.actions if a.name.split('_', 1)[1] in names}
    for a in acts: a.use_fake_user = True
    bpy.data.libraries.write(os.path.join(out, g + '.blend'), acts, fake_user=True, compress=True)
    total += len(acts)
    print('PAQUETE', g, sorted(a.name for a in acts))
assert total == len(bpy.data.actions), (total, len(bpy.data.actions))
