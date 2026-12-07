# Midnight Ash

Proyecto de clase. Al encender el brasero en una capilla en ruinas, el jugador despierta al guardián de ceniza. Debe derrotarlo en cinco minutos, antes de que la llama se apague. Atacar y esquivar gastan la misma resistencia, que se recupera entre acciones.

## Diseño propuesto

| Tiempo | Combate |
|---|---|
| 0 a 2 minutos | El guardián levanta el martillo antes de golpear. Su recuperación permite contraatacar. |
| 2 a 4 minutos | Puede encadenar otro golpe. Mantener el martillo en alto anuncia el segundo ataque. |
| 4 a 5 minutos | Los golpes producen ondas de ceniza. Un círculo de brasas anticipa la zona de impacto. |

## Primer hito jugable

Este avance documenta el diseño. La siguiente entrega consiste en un minuto de combate en una sala de prueba.

1. Registrar el motor, la versión y los pasos para abrir la escena.
2. Implementar movimiento, ataque y esquiva. Conectar ataque y esquiva a la misma barra de resistencia.
3. Crear un guardián con un golpe de martillo que tenga preparación, impacto y recuperación.
4. Incorporar el daño al jugador y al guardián.

Para probarlo, recibir un golpe dentro de la zona de impacto, esquivar el siguiente y contraatacar durante la recuperación. Comprobar que ambas acciones consumen resistencia y que esta vuelve al dejar de actuar. Después de validar el combate, incorporar el temporizador y las dos fases restantes.

## Entrega para revisión

Crear una rama desde `main` para cada avance y hacer commits que describan el cambio. Abrir un pull request con tres datos: qué funciona, cómo probarlo y qué queda pendiente para la siguiente persona.

## Continuar el combate en Blender

Abre Art/Blender/Parry/Elfo_Parry.blend o Lobo_Parry.blend con Blender 5.2.2 y pulsa Espacio. En el Action Editor puedes elegir ataque, parry y réplica. La réplica enlaza con el fotograma 7 del parry del elfo y el 8 del lobo.

En Art/Blender/Combate_Animado/Midnight_Ash_Combate.mp4 puedes ver ambos personajes a 30 FPS. Los FBX de Assets/MidnightAsh/Personajes son versiones anteriores. Los parries editables más recientes están en Blender. La integración jugable y la validación en Unity siguen pendientes.
