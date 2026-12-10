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

El repositorio es un proyecto de **Unity 6000.6.3f1** con **URP** (el mismo que el mapa de Yorkaz). En Windows conviene clonarlo en una ruta corta (por ejemplo `C:\MidnightAsh`): con rutas largas, dos archivos internos del paquete de URP pasan el límite de 260 caracteres y no se importan (no afectan al juego).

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

La escena del juego es `Assets/MidnightAsh/Escenas/Oleadas_Mapa.unity`: el modo de oleadas montado sobre el escenario gótico de Yorkaz (`Assets/Scenes/SampleScene.unity`). El menú **Midnight Ash › Crear oleadas en el mapa** la regenera. La escena de Yorkaz no se toca: el constructor la copia y, sobre la copia, hace esto:

- hornea el NavMesh sobre el terreno y las ruinas;
- pone el brasero delante del altar y el elfo al pie de la plataforma;
- levanta el puesto del herrero a 8 m del camino, de cara al elfo, y comprueba que se llega a su mostrador;
- reparte los adornos (menú **Crear adornos del mapa**): candelabros alrededor del altar, braseros de pie y estandartes en la entrada, tres cementerios con lápidas, cruz, sarcófago, verja, huesos y ánimas, barriles, cajas y bancos de niebla. Ninguno pisa los caminos ni se cruza con las ruinas, y la semilla es fija, así que el mapa sale siempre igual;
- elige los puntos de aparición sobre el NavMesh, solo donde hay camino hasta el elfo;
- coloca los charcos de las Sombras y la entrada del jefe por la puerta;
- reutiliza la cámara de Yorkaz, con su postprocesado.

Si Yorkaz cambia el mapa, basta con volver a ejecutarlo. `Escenas/Oleadas.unity` (la capilla) queda como escena de pruebas. Los Necrófagos de las oleadas ven al elfo desde 40 m: la horda sabe dónde está y no se queda vagando por el mapa.

![Oleadas en el mapa de Yorkaz](Docs/Capturas/Mapa_Oleadas.png)

**Recorrido jugable** (`Docs/Capturas/Recorrido_Jugable.mp4`, 87 s, con el HUD y la tienda):
1. vista aérea del mapa;
2. camino al puesto y compra y mejora de la hoz y el orbe;
3. la primera oleada con Necrófagos y Sombras;
4. el guardián de la quinta oleada.

Lo graba la prueba `CapturasEfectos.CapturarRecorrido`. Para que salga la interfaz hay que lanzarla con ventana, sin `-batchmode`: `Unity.exe -projectPath . -runTests -testPlatform PlayMode -testFilter MidnightAsh.Tests.CapturasEfectos.CapturarRecorrido`, con la variable `MA_CAPTURAS` apuntando a la carpeta de salida.

![Recorrido jugable](Docs/Capturas/Recorrido_Jugable.jpg)

- **Ritmo:** 30 s de preparación junto al brasero (G empieza antes) y 20 s de descanso entre oleadas.
- **Oleadas:** las 10 primeras están en una tabla. Desde la 11 crecen solas: 2 Necrófagos y 1 Sombra más cada vez. A partir de la sexta, cada enemigo tiene un 8 % más de vida por oleada. El lobo sale de jefe cada 5 oleadas.
- **Ceniza:** cada enemigo suelta orbes que vuelan hacia el elfo. Cada oleada superada da 20 de ceniza más 5 por su número. El Necrófago que revienta no da nada.
- **Puesto del herrero (E junto al mostrador):** un herrero espectral vende las armas, que cuelgan del estante. Al abrir la tienda, la cámara se acerca al mostrador. Cada arma se compra una vez y se mejora dos veces. Se lleva una empuñada en la mano derecha y una mágica en la izquierda. Se maneja con ratón, teclado o mando: flechas para elegir, Enter para comprar o mejorar, F para equipar.

![Puesto del herrero](Docs/Capturas/Puesto_Herrero.png)
![Adornos del mapa](Docs/Capturas/Adornos_Mapa.png)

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
- **Fluidez:** los cambios de animación se mezclan en cuatro capas con curva suave, y los ciclos de andar y correr conservan la fase del paso. El elfo arranca y frena con inercia, y se inclina en las curvas. `FluidezTests` cambia de clip a toda velocidad y comprueba que ningún hueso salte más de 30° entre fotogramas (el mayor giro es 27°, el tajo de la Esquiva). El video `Docs/Capturas/Mapa_Oleadas.mp4` recorre el puesto, los adornos, una curva corriendo y la primera oleada.
- **Paquete:** `Builds/MidnightAsh.unitypackage` lleva todo lo anterior, listo para importar en otro proyecto (ver `Assets/MidnightAsh/LEEME.md`).

## Sonido, interfaz y menú

- **Banda sonora adaptativa** (`Musica.cs`). La compuso el proyecto en `Art/Audio/musica.py` y la toca un banco orquestal libre:
  - durante el descanso suena un tema tranquilo de cuerdas, arpa, coro y celesta;
  - cuando acaba el descanso entra el tema épico de la oleada, con taikos, ostinato de cuerdas, metales y coro;
  - mientras vive el guardián suena su propio tema;
  - el menú tiene su tema;
  - cada cambio de fase tiene su golpe musical: empieza la oleada, oleada superada o derrota.
- **Voces humanas y criaturas** (`VozCombatiente.cs`). Son grabaciones reales de packs libres CC0:
  - el elfo se queja al atacar, grita al recibir golpes y al morir, y jadea cuando se queda sin resistencia;
  - el Necrófago gime y grita, la Sombra susurra y el guardián gruñe y ruge;
  - suenan pasos en el suelo, con un paso más pesado para el guardián, y la Sombra no tiene pasos porque flota.
- **Efectos:**
  - silbido propio de cada arma;
  - impactos, choque metálico del parry, barrera y conjuros;
  - mecha y estallido del Necrófago;
  - ceniza, tienda y menú;
  - fuego del brasero y viento.

  Todo pasa por `AudioCapilla`, que elige una variante al azar en cada uso, y los volúmenes van por canal. Las fuentes y licencias están en `Assets/MidnightAsh/Audio/CREDITOS.md`.
- **Interfaz gótica** (`HUD.cs`, arte generado en `Art/UI`). Se adapta a cualquier resolución y lleva:
  - el retrato del elfo en un marco dorado;
  - barras de vida y resistencia con remate en punta, que muestran el daño reciente;
  - las gemas de esquiva;
  - la llama del brasero con el descanso o los enemigos que quedan;
  - la placa de la oleada y la ceniza;
  - la barra del enemigo al que miras;
  - las habilidades con su enfriamiento y las armas con su icono y su nivel;
  - la barra del guardián.

  La tienda tiene panel dorado, cartas con el icono de cada arma, gemas de nivel y botones. La letra es Cinzel (licencia OFL).
- **Menú principal sobre el mapa** (`MenuPrincipal.cs`). La cámara gira sobre el altar y ofrece:
  - Continuar partida;
  - Nueva partida;
  - Opciones: volumen de música, efectos, voces e interfaz, pantalla completa y calidad;
  - Salir.

  En partida, Esc pausa el juego. La partida se guarda al empezar cada descanso (`Guardado.cs`) y «Continuar» vuelve a esa oleada con la ceniza y las armas.
![Menú, opciones, pausa, HUD, tienda y derrota](Docs/Capturas/Interfaz.jpg)

- **Tráiler** (`Docs/Capturas/Midnight_Ash_Trailer_Juego.mp4`). Empieza en el menú y sigue la partida con la música y los sonidos del juego. Lo graba `CapturasEfectos.CapturarTrailer` con ventana, y lo monta `Art/Audio/trailer.py` en versión horizontal y vertical.

## Personajes animados (V5)

Los personajes actuales son `Personajes/Elfo/Elfo.blend` y `Personajes/Lobo/Lobo.blend`. Cada uno tiene un rig con dedos, pies IK, capa o taparrabos con resortes, pelo u orejas, y 17 clips hechos con poses clave en lugar de ondas por fotograma. Ropa, brazos, cola, pelo y orejas colisionan entre sí y con el suelo, y los pequeños roces que quedan están medidos clip a clip en el LEEME. El paquete para Unity está en `Assets/MidnightAsh/Personajes/PackV5/`. Los videos de muestra, los scripts que lo regeneran y el detalle de las colisiones están en `Art/Blender/V5/` (ver su `LEEME.md`).

Los enemigos `Personajes/Necrofago/Necrofago.blend` y `Personajes/Sombriente/Sombriente.blend` ya están modelados y texturizados con el mismo estilo. El Necrófago sigue el concepto de `Docs/Capturas/Necrofago_Concepto.webp`. Cada uno tiene rig y 8 clips animados según su personalidad:
- El Necrófago cojea arrastrando el grillete, grita, corre a trompicones, se hincha y revienta.
- La Sombra flota, se desliza, ataca con zarpazos y sale y entra en su charco de sombra. Usa el modelo refinado de ChatGPT: 93 piezas unidas en una malla, con su atlas horneado. El anterior se conserva en `Personajes/Sombriente/Anterior/`.

Los FBX están en `Assets/MidnightAsh/Personajes/PackV5/Necrofago` y `.../Sombriente`. El diseño, los clips, la verificación y cómo regenerarlos están en `Docs/Enemigos.md`.

## Continuar el combate en Blender

Abre Art/Blender/Parry/Elfo_Parry.blend o Lobo_Parry.blend con Blender 5.2.2 y pulsa Espacio. En el Action Editor puedes elegir ataque, parry y réplica. La réplica enlaza con el fotograma 7 del parry del elfo y el 8 del lobo.

En Art/Blender/Combate_Animado/Midnight_Ash_Combate.mp4 puedes ver ambos personajes a 30 FPS. Los FBX de Assets/MidnightAsh/Personajes son versiones anteriores. Los parries editables más recientes están en Blender. La integración jugable y la validación en Unity siguen pendientes.
