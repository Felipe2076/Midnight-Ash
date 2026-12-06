# Midnight Ash · Elfo aristócrata · Fase 1

Abre Elfo_Fase1_Rig.blend en Blender 5.2.2 LTS. El personaje aparece en reposo. Para probar una pose, selecciona Rig Elfo, pasa a Pose Mode y abre el Asset Browser en Current File. Las dos poses de diagnóstico son «Prueba | Brazo y torsión» y «Prueba | Paso alto». Selecciona todos los huesos para aplicar la pose completa. Prueba también a rotar la mano sobre su eje local Y: el hueso GiroAntebrazo debe acompañar parte de la torsión. Para volver al reposo, selecciona todos los huesos y pulsa Alt+G, Alt+R y Alt+S.

## Estructura

Root está en el suelo. Hips conserva la cadena principal de piernas y tronco. GiroBrazo.L/R y GiroAntebrazo.L/R son huesos adicionales de deformación. Se dejan fuera del mapeo humanoide. Sus controladores de Blender deben hornearse en la exportación de clips de la fase 2. La orientación de trabajo en Blender es Z arriba y el personaje mira hacia −Y.

Diagnostico.json registra el conteo geométrico, los pesos y los resultados de cada sección. Cada lista de tres cifras en zones indica cuántas caras se cortaron en cada uno de los tres contornos. Las bandas de quads se insertan en la superficie visible. En la pelvis forman contornos de la prenda exterior compartida. Las ingles anatómicas debajo de la túnica no tienen retopología independiente.

## Reproducir

En PowerShell, desde la carpeta que contiene Midnight_Ash_Combate_V3.blend, Midnight_Ash_Elfo_y_Lobo.blend y preparar_elfo.py:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b Midnight_Ash_Combate_V3.blend --python-exit-code 1 --python preparar_elfo.py
```

El script usa la superficie del maestro texturizado y los pesos de V3. Los resultados se escriben en la subcarpeta Elfo_Fase1. Una nueva ejecución reemplaza los resultados de esa subcarpeta. Para continuar editando, guarda una copia con un nombre nuevo.

## Validación pendiente

Revisar hombro, manga, muñeca, rodilla y faldones desde delante, de perfil y detrás mientras se mezclan las poses. Estas dos posturas estáticas no certifican ausencia de intersecciones en todo el rango de movimiento. El Avatar Humanoid y el desplazamiento integrado se comprobarán en Unity con el piloto Idle + Walk después de aprobar esta base.
