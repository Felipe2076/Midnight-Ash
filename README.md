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

## Abrir el juego en Unity

El repositorio es un proyecto de **Unity 6000.3.25f1** con el render Built-in.

1. En Unity Hub, *Add project from disk* y elegir la carpeta del repositorio.
2. Menú **Midnight Ash › Crear sala de prueba**. Prepara las texturas y los datos de movimiento y crea `Assets/MidnightAsh/Escenas/SalaPrueba.unity`.
3. Pulsar Play.
   - **Movimiento:** WASD para moverse, Mayús para correr y Tab para fijar al guardián.
   - **Combate:** clic izquierdo y derecho para atacar, Espacio para esquivar y Q para el parry.
   - **Habilidades:** 1, 2 y 3.
   - **Brasero:** E, junto a él, para encenderlo.
4. Las pruebas automáticas están en *Window › General › Test Runner › PlayMode*.

El diseño, los controles con mando y las fases del Guardián están en `Docs/Jugabilidad.md`.

![Sala de prueba en marcha](Docs/Capturas/SalaPrueba.png)

## Modo oleadas

La escena principal es `Assets/MidnightAsh/Escenas/Oleadas.unity` (menú **Midnight Ash › Crear modo de oleadas** la regenera). El escenario es provisional hasta que llegue el mapa de Yorkaz: el modo solo necesita un brasero y puntos de aparición (`PuntoAparicion`), así que se pasa a cualquier mapa.

- **Ritmo:** 30 s de preparación junto al brasero (G empieza antes) y 20 s de descanso entre oleadas.
- **Oleadas:** las 10 primeras están en una tabla. Desde la 11 crecen solas: 2 Necrófagos y 1 Sombra más cada vez. A partir de la sexta, cada enemigo tiene un 8 % más de vida por oleada. El lobo sale de jefe cada 5 oleadas.
- **Ceniza:** cada enemigo suelta orbes que vuelan hacia el elfo. Cada oleada superada da 20 de ceniza más 5 por su número. El Necrófago que revienta no da nada.
- **Tienda en el brasero (E):** cada arma se compra una vez y se mejora dos veces. Se lleva una empuñada en la mano derecha y una mágica en la izquierda.

| Arma | Tipo | Precio · mejora 1 · mejora 2 | Qué hace |
|---|---|---|---|
| Daga de hueso | empuñada | inicial · 60 · 130 | Rápida y fiable. |
| Hoz de ceniza | empuñada | 150 · 120 · 220 | Siega en arco: más alcance y radio. |
| Espada del brasero | empuñada | 300 · 200 · 350 | Cada tajo deja brasas que queman de 6 a 12 por segundo. |
| Orbe de brasa | mágica | 200 · 150 · 280 | El Conjuro estalla en área al impactar. |
| Farol de vigilia | mágica | 250 · 170 · 300 | El Conjuro aturde a las Sombras, la Barrera cansa menos y la Canalización cura más. |

- **Modelos de las armas:** las tres empuñadas se llevan dentro del puño de la mano derecha. El elfo las sujeta con la mano `empuñe` en sus 17 clips. El orbe de brasa orbita alrededor del elfo y se aparta de los brazos, la capa y la espada. El farol flota junto a la mano izquierda. Ningún arma atraviesa el cuerpo, la ropa ni el suelo en ningún fotograma. Ver [Docs/Armas.md](Docs/Armas.md), `Docs/Capturas/Armas_Juego.png`, `Docs/Capturas/Armas_Juego.mp4` y `Docs/Capturas/Escudo_Orbe.mp4`.

- **Efectos:** 24 efectos de partículas hechos con shaders propios. Destacan:
  - la Barrera: una piel de energía ceñida al cuerpo (la malla del elfo dibujada otra vez, hinchada 2 cm). Tiene contorno brillante, corrientes que suben, chispas doradas, una onda que se abre en el punto del golpe y aparece de los pies a la cabeza;
  - el anillo de runas de la Canalización;
  - la estela y la explosión del Conjuro;
  - el estallido del Necrófago;
  - el charco y los ojos de la Sombra;
  - el parry, la postura rota, la ceniza, la mejora y la Canalización.

  El video `Docs/Capturas/Efectos.mp4` los muestra en el juego.
- **Paquete:** `Builds/MidnightAsh.unitypackage` lleva todo lo anterior, listo para importar en otro proyecto (ver `Assets/MidnightAsh/LEEME.md`).

## Personajes animados (V5)

Los personajes actuales son `Personajes/Elfo/Elfo.blend` y `Personajes/Lobo/Lobo.blend`. Cada uno tiene un rig con dedos, pies IK, capa o taparrabos con resortes, pelo u orejas, y 17 clips hechos con poses clave en lugar de ondas por fotograma. Ropa, brazos, cola, pelo y orejas colisionan entre sí y con el suelo, y los pequeños roces que quedan están medidos clip a clip en el LEEME. El paquete para Unity está en `Assets/MidnightAsh/Personajes/PackV5/`. Los videos de muestra, los scripts que lo regeneran y el detalle de las colisiones están en `Art/Blender/V5/` (ver su `LEEME.md`).

Los enemigos `Personajes/Necrofago/Necrofago.blend` y `Personajes/Sombriente/Sombriente.blend` ya están modelados y texturizados con el mismo estilo. El Necrófago sigue el concepto de `Docs/Capturas/Necrofago_Concepto.webp`. Cada uno tiene rig y 8 clips animados según su personalidad:
- El Necrófago cojea arrastrando el grillete, grita, corre a trompicones, se hincha y revienta.
- La Sombra flota, se desliza, ataca con zarpazos y sale y entra en su charco de sombra. Usa el modelo refinado de ChatGPT: 93 piezas unidas en una malla, con su atlas horneado. El anterior se conserva en `Personajes/Sombriente/Anterior/`.

Los FBX están en `Assets/MidnightAsh/Personajes/PackV5/Necrofago` y `.../Sombriente`. El diseño, los clips, la verificación y cómo regenerarlos están en `Docs/Enemigos.md`.

## Continuar el combate en Blender

Abre Art/Blender/Parry/Elfo_Parry.blend o Lobo_Parry.blend con Blender 5.2.2 y pulsa Espacio. En el Action Editor puedes elegir ataque, parry y réplica. La réplica enlaza con el fotograma 7 del parry del elfo y el 8 del lobo.

En Art/Blender/Combate_Animado/Midnight_Ash_Combate.mp4 puedes ver ambos personajes a 30 FPS. Los FBX de Assets/MidnightAsh/Personajes son versiones anteriores. Los parries editables más recientes están en Blender. La integración jugable y la validación en Unity siguen pendientes.
