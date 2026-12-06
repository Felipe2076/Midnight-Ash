# Animaciones del elfo y del hombre lobo

La escena editable está en `Art/Blender/Midnight_Ash_Animaciones.blend`. Cada personaje tiene su propio esqueleto y cuatro acciones. La línea de tiempo de Blender muestra en paralelo guardia (1–24), marcha (25–48), esquiva (49–72) y la acción de clase (73–108). El elfo lanza un conjuro y el lobo da un zarpazo.

Los dos FBX incluyen su textura y sus acciones. La marcha se reproduce en el sitio para que el controlador del juego gestione el desplazamiento. Se reimportaron los FBX en Blender para verificar el esqueleto, los cuatro clips y la textura de cada personaje. El elfo tiene 29.568 triángulos y el lobo 28.796.

Para continuar en Unity, probar cada FBX desde la pestaña Animation del inspector, reproducir los cuatro clips y revisar las patas del lobo y los faldones del elfo durante la esquiva. Queda pendiente verificar la importación en el editor del curso y conectar las acciones al Animator del jugador.
