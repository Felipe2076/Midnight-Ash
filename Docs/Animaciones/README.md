# Animaciones del elfo y del hombre lobo

> **Versión vigente: V5.** Las secciones de abajo describen versiones anteriores, que se conservan como historial. La V5 rehace el rig y los 17 clips de cada personaje con poses clave, pies IK, dedos, capa, cola, pelo y orejas con resortes, y comprobación de colisiones. Está documentada en `Art/Blender/V5/LEEME.md`, y su paquete para Unity está en `Assets/MidnightAsh/Personajes/PackV5/`.

La escena editable está en `Art/Blender/Midnight_Ash_Animaciones.blend`. Cada personaje tiene su propio esqueleto y cuatro acciones. La línea de tiempo de Blender muestra en paralelo guardia (1–24), marcha (25–48), esquiva (49–72) y la acción de clase (73–108). El elfo lanza un conjuro y el lobo da un zarpazo.

Los dos FBX incluyen su textura y sus acciones. La marcha se reproduce en el sitio para que el controlador del juego gestione el desplazamiento. Se reimportaron los FBX en Blender para verificar el esqueleto, los cuatro clips y la textura de cada personaje. El elfo tiene 29.568 triángulos y el lobo 28.796.

Para continuar en Unity, probar cada FBX desde la pestaña Animation del inspector, reproducir los cuatro clips y revisar las patas del lobo y los faldones del elfo durante la esquiva. Queda pendiente verificar la importación en el editor del curso y conectar las acciones al Animator del jugador.

## Combate V2

Los archivos con sufijo V2 contienen ocho clips por personaje. Los FBX reproducen las acciones en el sitio. En la escena de Blender, los objetos Recorrido desplazan los personajes para comprobar el contacto de las patas y botas con el suelo. La escena y los clips usan 30 fps.

Para reproducir en Unity el paso de la demostración, estas son las velocidades aproximadas en metros por segundo.

| Movimiento | Elfo | Lobo |
|---|---:|---:|
| Avance | 0,92 | 1,07 |
| Carrera | 2,16 | 2,52 |
| Paso lateral | 0,71 | 0,83 |
| Retroceso | 0,61 | 0,71 |

En la rodada hacia atrás, el recorrido es de 1,31 m para el elfo y 1,53 m para el lobo. El impulso empieza al 15 % y acaba al 85 % del clip. Los FBX se reimportaron en Blender. La transición entre estados del Animator y la respuesta al control del jugador requieren una prueba en Unity.

## Poses V3

El elfo tiene guardia asimétrica, canalización y barrera. El lobo adelanta una garra en guardia y dispone de amenaza y protección. Se reanimaron hombros, codos y muñecas durante los ocho clips de movimiento y combate y se añadieron dos clips de pose por personaje. Cada FBX contiene diez acciones y su textura. La escena de Blender incluye las poses nuevas al final de la secuencia.
