# Hombre lobo de Midnight Ash · Fase 1

En Blender 5.2.2, abre Lobo_Fase1_Rig.blend y selecciona Rig Lobo. En Pose Mode selecciona los huesos con A. En Asset Browser elige Current File y aplica «Prueba | Guardia de garras» o «Prueba | Apoyo y contrapeso». Para recuperar el reposo, selecciona los huesos y usa Alt+G, Alt+R y Alt+S. Guarda tus modificaciones con un nombre propio.

La primera pose sirve para revisar el hombro elevado, el pliegue del codo y el giro de la garra. La segunda muestra la flexión de rodilla y corvejón y la rotación de los tres segmentos de cola. Los dedos comparten el control de su región; el archivo no incorpora articulaciones individuales para cada uña.

El nodo Root está a nivel del suelo. GiroBrazo.L/R y GiroAntebrazo.L/R son auxiliares de deformación. Reciben torsión mediante drivers locales de Blender que deben hornearse al exportar las animaciones a Unity. Los pesos se normalizan a un máximo de cuatro por vértice. El marcador Pelvis_exterior corresponde a la prenda visible. Las poses de diagnóstico no son pruebas de Root Motion ni del Avatar Humanoid en Unity.

## Reproducir la preparación

Coloca el proyecto V3 y el maestro Midnight_Ash_Elfo_y_Lobo.blend en una misma carpeta. Desde esa carpeta usa PowerShell, ajustando la ubicación del script según sea necesario:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b Midnight_Ash_Combate_V3.blend --python-exit-code 1 --python .\Lobo_Fase1\preparar_lobo.py
```

Los resultados se escriben en Lobo_Fase1 junto al proyecto V3. Una nueva ejecución reemplaza la copia generada y las imágenes de prueba.
