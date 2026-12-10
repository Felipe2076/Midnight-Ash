# Midnight Ash · Enemigos

## Biblia de estilo (sacada del elfo y del lobo)

- **Proporciones estilizadas y legibles:** manos y pies grandes, silueta clara a 10 m de distancia y una pose de guardia que se reconoce de un vistazo.
- **Superficie:**
  - Formas esculpidas con planos marcados, en un low-poly suavizado.
  - Una textura difusa pintada a mano, con degradados suaves y sin ruido fotográfico. Las sombras grandes van pintadas en la textura.
- **Paleta:** cada personaje tiene dos o tres colores dominantes desaturados y un acento.
  - Elfo: granate ciruela, crema y cuero.
  - Lobo: carbón, lino y marrón, con ojos ámbar.
  - El entorno es frío (gris azulado) y la luz cálida es del brasero.
- **Formato técnico (igual que la V5):**
  - Una malla de 25.000 a 50.000 triángulos y una textura de 2K.
  - Normales ponderadas, rig con IK de pies, dedos y huesos secundarios con resortes y colisión.
  - Clips en el sitio a 30 fps y FBX Generic para Unity.

## El Sombriente (pedido)

Un ser de oscuridad que sale de las sombras. La luz del brasero es su enemiga.

- **Silueta:** alto (2,2 m), delgado y encorvado.
  - Brazos larguísimos que llegan a las rodillas y acaban en tres garras finas.
  - No tiene piernas: el torso se deshace en un velo de jirones y humo que se arrastra por el suelo.
  - Cabeza alargada sin rostro, con dos ojos y una grieta por boca.
- **Paleta:**
  - Negro azulado (#14121C) y morado profundo (#2B1F3D).
  - Acento violeta brillante (#9A6CFF) en los ojos y en las grietas.
  - Es el contrario frío del naranja del brasero.
- **Jugabilidad:**
  - Emerge de charcos de sombra fuera del radio de luz del brasero. La emersión dura 1,2 s y se puede castigar.
  - Se desvanece y reaparece detrás del jugador. Avisa con los dos ojos encendidos en la sombra 0,6 s antes.
  - Agarre desde el suelo: aparece un charco oscuro bajo el jugador 0,8 s antes. Hay que esquivarlo o salir del charco.
  - Dentro de la luz del brasero no puede teletransportarse y recibe un 50 % más de daño. El Conjuro, que es luz, lo aturde.
  - Vida 80, postura baja. Cazador frágil y rápido.
- **Rig y animaciones:**
  - Columna, brazos con tres garras, cabeza y un velo de 8 cadenas con la física de la capa del elfo (gravedad y colisión).
  - Clips: Emerger, Desvanecer, Flotar (reposo), Deslizarse, Zarpazo doble, Agarre, Golpe y Disolverse (muerte).

## El Necrófago (antes el Podrido)

Un zombi podrido e hinchado que explota cuando te ve. Su modelo sigue el concepto `Capturas/Necrofago_Concepto.webp`.

- **Silueta:**
  - Corpulento (1,75 m) y cojo, con la panza hinchada llena de pústulas.
  - Brazos cortos y ropa de campesino rasgada.
  - Cabeza ladeada y mandíbula floja.
- **Paleta:**
  - Piel gris verdosa (#6F7A5A) y ropa marrón sucia (#4A3B2C).
  - Acento en las pústulas, de verde ácido a ámbar (#C8E04A → #FFB13B), que brillan más cuanto más cerca está de explotar.
- **Jugabilidad:**
  - Deambula despacio. Si te ve (cono de 70°, 10 m), grita durante 1 s y corre torpe hacia ti.
  - A 2,5 m enciende la mecha: se hincha y brilla durante 1,2 s, y explota con un radio de 3,5 m. El daño es alto, rompe la postura y también hiere a otros enemigos, al Guardián incluido.
  - **Contrajuego:**
    - Esquivar con invulnerabilidad.
    - Matarlo antes de que llegue: si muere sin mecha, cae sin explotar.
    - Un parry lo empuja y le reinicia la mecha.
    - Atraerlo hacia el Guardián.
  - Vida 60.
- **Rig y animaciones:**
  - Esqueleto humanoide como el del elfo, con dos huesos para la barriga que se hincha y la cabeza colgando con un resorte.
  - Clips: Deambular, Grito, Carrera torpe, Mecha (se hincha), Explosión, Golpe y Muerte.

## Propuestas (para elegir)

1. **Polillas de brasa:** un enjambre pequeño que la luz del brasero atrae. Cada polilla que llega a la llama le quita 10 s al temporizador. Añade presión sobre el reloj y caen de un golpe o con la Barrera.
2. **El Campanero hueco:** un monje esquelético con una campana a la espalda. Si consigue tocarla, llama a más Sombrientes y Necrófagos y adelanta la fase del Guardián. Es lento y frágil, así que hay que priorizarlo.
3. **El Caballero de ceniza:** una armadura vacía llena de ceniza que se recompone del suelo tras caer, salvo que lo rematen en el suelo o caiga cerca del brasero encendido. Hace de minijefe, y su parry es fiable para enseñar esa mecánica.

## Modelos hechos

![El elfo, el lobo, el Necrófago y el Sombriente en la misma escena](Capturas/Enemigos_Alineacion.png)

Los dos siguen la biblia de estilo: volúmenes esculpidos con planos marcados, textura difusa pintada de 2K con la sombra grande y los bordes horneados, y un mapa de emisión para el acento. Cada uno es una sola malla con normales ponderadas, mirando a −Y.

| | El Necrófago | El Sombriente |
|---|---|---|
| Archivo | `Personajes/Necrofago/Necrofago.blend` | `Personajes/Sombriente/Sombriente.blend` |
| Altura | 1,75 m | 2,2 m (con la cresta), flotando 4 cm sobre el suelo |
| Malla | 46.500 triángulos (cuerpo 23.000, ropa, cuerda, dientes, garras y cadena) | 68.000 triángulos en una malla (las 93 piezas del modelo refinado) |
| Texturas | `Necrofago_Color.png` y `Necrofago_Emision.png` | `Sombriente_Color.png` y `Sombriente_Emision.png` |

- **El Necrófago:** está modelado sobre el concepto, con el frente y el perfil superpuestos a la misma escala.
  ![El concepto con el modelo encima, y el modelo solo](Capturas/Necrofago_Comparacion.png)
  - Panza enorme con el tajo cosido en diagonal y el ombligo. Tiene tres pústulas grandes en racimo, que son su punto débil, y otras en los hombros y la joroba.
  - Cabeza calva de calavera hundida entre los hombros, con orejas grandes y la boca abierta. Los colmillos de arriba y los dientes de abajo son piezas aparte.
  - Brazos que llegan a las rodillas y manos enormes con garras.
  - La ropa son capas de tela de verdad, no pintura sobre la piel:
    - un chaleco de cuero abierto, que por detrás cae recto desde la joroba como una capa;
    - una capa de lino rota debajo, que asoma por los hombros y los bordes;
    - el pantalón corto con el dobladillo en jirones.
  - Encima lleva una cuerda trenzada con nudo y dos cabos colgando. Tiene los pies vendados con los dedos fuera, y en el tobillo izquierdo un grillete del que cuelga una cadena hasta el suelo.
  - Ninguna pieza atraviesa a otra: el script lo comprueba por paridad de rayos y da 0 vértices dentro de otra pieza. Al riggearlo apareció lo que esa prueba no veía: caras grandes del chaleco que cortaban la piel entre vértices (sobre todo en los hombros), los dos cabos de la cuerda cruzados y eslabones del suelo encajados sin juego. El rig los corrige antes de pesar: mueve 134 vértices de tela (12 mm como mucho) y da holgura a la cadena.
  - Las pústulas, los ojos y las venas de la panza van en el mapa de emisión. Las venas quedan tenues en reposo y el juego puede subirlas durante la mecha.
- **El Sombriente (modelo refinado, el que usa el juego):** lo esculpió ChatGPT sobre el modelo anterior y el boceto (`Personajes/Sombriente/Sombra_Refinada.blend`).
  ![Boceto, modelo anterior y refinado](Capturas/Sombra_Refinada_Comparacion.png)
  - Tiene 93 piezas: el tórax y el costillar son placas solapadas, y hay gorguera, hombreras articuladas, húmeros, codos y antebrazos de hueso, tres garras por mano, la cresta con la máscara y la mirada, la túnica de gasa y 38 tiras de velo, 15 de ellas arrastrándose.
  - Para Unity, `sombra_refinada.py` une las piezas en una sola malla de 36.000 vértices.
  - Sus materiales procedurales se hornean a un atlas `Sombriente_Color.png` de 2K más `Sombriente_Emision.png`, que da la sutura del esternón y la mirada violetas.
  - El modelo anterior se conserva en `Personajes/Sombriente/Anterior/`.
- **El Sombriente (modelo anterior):**
  - Cabeza alargada en cresta, sin rostro: solo dos ojos rasgados y una grieta por boca.
  - Púas en la columna, los hombros y los codos.
  - Brazos que llegan a las rodillas, con tres garras de hueso y pulgar.
  - Cuerpo enjuto con costillas. Las grietas violetas nacen del esternón y de los ojos.
  - El torso se hunde en un velo de 8 tiras, una enagua interior y 6 jirones sueltos. Las tiras traseras se arrastran por el suelo y las delanteras son más cortas, porque no tiene piernas.

Los scripts que los regeneran están en `Art/Blender/V5/Enemigos/`. `necrofago.py` y `sombriente.py` usan la librería `modelado.py`, `alineacion.py` hace la imagen de arriba e `instalar.py` los copia aquí con las texturas. Las vistas de revisión están en `Docs/Capturas/Enemigos_Revision.png`. El modelo sin rig se conserva como `Personajes/<P>/<P>_Modelo.blend`; `<P>.blend` es ya el enemigo con rig y clips.

## Animaciones

Los dos enemigos usan la misma tubería que el elfo y el lobo: los nombres de hueso son los del elfo y se animan con `anim_lib`, con poses clave, retraso de tronco a cabeza y de hombro a dedos, resortes, y pasadas de suelo y de brazos. Cada clip va en el sitio, a 30 fps.

### El Necrófago: cadáver hinchado, hambriento y sin mente

Cojea porque arrastra el grillete del tobillo izquierdo. La cabeza le cuelga ladeada con la mandíbula floja y la barriga rebota a cada paso: tiene un resorte en el hueso `Panza`.

![Clips del Necrófago](Capturas/Necrofago_Clips_0.png)

| Clip | Fotogramas | Qué hace |
|---|---:|---|
| Reposo | 90 (bucle) | Respira con la barriga, se mece sobre la pierna sana, la cabeza rueda despacio y mastica en el vacío. |
| Deambular | 44 (bucle) · 0,36 m/s | Cojera:<br>– La pierna del grillete apoya poco y se arrastra rozando el suelo con la punta, abriéndose en arco.<br>– La cadera se levanta para que pase y el tronco se vuelca sobre la pierna sana.<br>– Los brazos muertos se balancean con retraso. |
| Grito | 40 | Traga aire hinchando la barriga, echa la cabeza arriba con la boca abierta, el grito tiembla un segundo y se lanza adelante. |
| CarreraTorpe | 20 (bucle) · 1,45 m/s | Zancadas cortas con un saltito y los pies a ras de suelo, sin dejar de cojear, echado adelante, con los codos abiertos y las garras por delante como para agarrar. |
| Mecha | 36 (1,2 s) | Se hincha a sacudidas: la barriga crece hasta ×1,36 con un temblor que va en aumento. Abre los brazos y echa la cabeza atrás. |
| Explosion | 14 | Se encoge una vez y revienta con la barriga a ×1,55. **El fotograma 14 es el estallido:** el juego oculta la malla y lanza el efecto. |
| Golpe | 22 | El tronco y la cabeza salen hacia atrás, la barriga bambolea y la pierna mala cede. |
| Muerte | 64 | Se desploma de espaldas en bloque, girando sobre los talones como un saco. La barriga rebota y la cabeza rueda a un lado. |

Rig:
- **Barriga:** `Panza` y `PanzaBaja` se hinchan por escala, y `Panza` rebota.
- **Cabeza:** `Mandibula`, más `Oreja.L` y `Oreja.R` con resorte.
- **Cadena:** 4 huesos con resorte, gravedad y suelo. Los tres eslabones colgantes giran como mucho 12-18° entre sí, que es lo que se midió sin que se crucen. Del cuarto al séptimo, los que tocan el suelo, van juntos.
- **Pies:** IK como el elfo.

**Pesos de la piel y de la ropa:**
- **Piel.** Sale de las mismas cápsulas de volumen con las que se modeló. Una mezcla espacial en la ingle hace que la panza acompañe a los muslos al levantarse.
- **Pantalón, lino, chaleco y cuerda.** Copian, por coordenadas baricéntricas, los pesos ya suavizados de la piel que tienen justo debajo. Así se mueven con la misma transformación y no cambian de orden.

### La Sombra (el Sombriente): cazador de oscuridad

No tiene piernas y flota. Se mueve en silencio, ondulando como una serpiente, y ladea la cabeza como un depredador que escucha. La luz le duele.

![Clips de la Sombra](Capturas/Sombriente_Clips_0.png)

| Clip | Fotogramas | Qué hace |
|---|---:|---|
| Flotar | 80 (bucle) | Sube y baja despacio, el torso ondula de abajo arriba, ladea la cabeza y mira a un lado y a otro, crispa las garras y el velo respira. |
| Deslizarse | 30 (bucle) · 3,2 m/s | Echado adelante, con la cabeza baja fija en la presa y los brazos a la zaga, ondula a un lado y a otro mientras el velo ondea hacia atrás. |
| ZarpazoDoble | 36 | Se alza abriendo los brazos y lanza dos zarpazos, que golpean en los fotogramas 12 (derecha) y 19 (izquierda). |
| Agarre | 46 | Sube del charco bajo el jugador con los brazos estirados, cierra las garras en el fotograma 13, sacude a la presa y se hunde. |
| Emerger | 36 (1,2 s) | Asoma la cresta, despliega hombros y brazos y queda flotando con un leve rebote. |
| Desvanecer | 20 | Se encoge un instante y se hunde de golpe con los brazos alzados, que son lo último en desaparecer. |
| Golpe | 20 | Retrocede y se tapa la cara con un brazo: la luz le duele. El velo se agita hacia delante. |
| Disolverse | 54 | Se arquea con los brazos al cielo, tiembla, se desploma y se derrite en el suelo con los brazos abiertos. |

Rig (el modelo refinado, con `sombra_refinada.py` sobre el mismo esqueleto de 70 huesos):
- **Huesos ajustados a su anatomía:** el hombro va en la cabeza del húmero, el codo entre húmero y antebrazo, la muñeca sobre los nudillos. Las tres garras de cada mano son los dedos índice, medio y anular, con sus tres falanges a lo largo de la curva de cada garra. No tiene pulgar: sus huesos se quedan sin peso.
- **Placas rígidas:** cada placa de hueso va entera a su hueso:
  - el tórax, el costillar, la gorguera y las ojivas, al pecho;
  - la cresta y la mirada, a la cabeza;
  - el antebrazo y el codo, al antebrazo;
  - los nudillos, a la mano.
- **Articulaciones:** la cabeza del húmero y su tendón quedan unidos al hombro bajo la gorguera, de modo que la articulación se dobla en vez de atravesar la placa. Las hombreras pasan del hombro al brazo de arriba abajo.
- **Malla oscura bajo las placas:** toma el hueso de la placa que la cubre, así no asoma por ella.
- **Velo:** 8 cadenas de 4 tramos repartidas cada 45°, sobre la propia túnica y hasta el suelo.
  - La túnica y las tiras comparten una misma función de pesos: las dos cadenas más cercanas en ángulo y el tramo según la altura, con 10 cm de fundido en cada nudo.
  - Junto al eje el reparto entre cadenas se iguala.
  - Una pasada levanta los últimos tramos si una tira toca el suelo.
- **Flota:** el modelo sube 4 cm para que la cola de la túnica no se apoye en el suelo.
- **Canal `velo`:** inclina el velo entero, por ejemplo hacia atrás al deslizarse.
- **Charco:** Agarre, Emerger, Desvanecer y Disolverse atraviesan el suelo a propósito, porque el charco de sombra es la puerta. En esos cuatro clips el velo va firme con el cuerpo.

### Verificación

`verificar_enemigos.py` revisa cada fotograma de los 16 clips:

Un clip aprueba si cumple estas cuatro condiciones:
- No se cruza ninguna zona del cuerpo.
- Ningún vértice entra en otra pieza más de 3 mm. La tela tiene 4-5 mm de grosor, así que hasta ahí no asoma.
- El pie apoyado no patina.
- Nada queda bajo el suelo.

| Comprobación | Resultado |
|---|---|
| Zonas del cuerpo que se cruzan (brazos, piernas, cabeza, tronco, cadena, velo) | 0 pares en los 16 clips. |
| Pie apoyado | No patina (0,000 m/s). Todos los bucles cierran exactos. |
| Suelo | Nada bajo el suelo, salvo:<br>– la suela del Necrófago, que se hunde como mucho 5 mm (más estricto que el centímetro del elfo y el lobo);<br>– 7 mm de cadena en la Muerte;<br>– lo que la Sombra hunde en su charco. |
| El Necrófago: vértices dentro de otra pieza | 7 de 8 clips aprueban. Las telas entran como mucho 2,8 mm, y la CarreraTorpe incluida. |
| La Sombra (modelo refinado): piezas y láminas | Las placas y garras entran 4-7 mm en 5 clips. La gasa de la túnica y del velo se roza hasta 3-4 cm en los clips bruscos (detalle abajo). |

**La carrera pulida.**
- La cadera baja la mitad: el agachón doblaba rodillas y caderas hasta 90°.
- Los codos van más abiertos y braceando menos.
- La pierna del grillete da un paso más corto.
- La ropa copia, por coordenadas baricéntricas, los pesos de la piel que tiene justo debajo.

Antes, el pantalón entraba 15 mm en la corva derecha y el lino 11 mm en el costado. Ahora, nada pasa de 2,8 mm.

Lo que queda:

**El Necrófago:**
- En la Muerte, al quedar tumbado, la pantorrilla aplasta la cadena contra el suelo. Los eslabones colgantes se rozan 5,6 mm y la cadena entra 7 mm en el suelo, porque para tenderse tendrían que doblarse más de lo que admiten sin cruzarse.

**La Sombra (modelo refinado):**
- **Zonas del cuerpo:** 0 cruces en 7 de los 8 clips. En el Agarre quedan 12 pares en el fotograma 36, cuando las puntas de las garras se juntan ya hundidas, a ras del charco.
- **Piezas cerradas (placas, garras, huesos):** entran como mucho entre 3,8 y 6,9 mm en Desvanecer, Emerger, Flotar, ZarpazoDoble y Disolverse, 11 mm en Golpe y 2-3 cm en Deslizarse y Agarre. Ese pico es la malla oscura del cuello y la cintura metiéndose en la caja cerrada del tórax, que la tapa.
- **Láminas (túnica de gasa y 38 tiras del velo):** son capas abiertas que se tocan ya en el modelo.
  - Al moverse, las capas vecinas pasan una sobre otra hasta 3-4 cm en los clips más bruscos (Deslizarse, Golpe, ZarpazoDoble), y 7 mm en Desvanecer.
  - Las cadenas del velo no lo resuelven. Para que la gasa no se cruce haría falta simular la tela.
  - Es gasa oscura sobre gasa oscura, y en los videos no se distingue.

El verificador pasó a medir las láminas abiertas aparte. La paridad de rayos que decide "dentro" solo vale para piezas cerradas. En la túnica y las tiras daba falsos positivos, con el mismo pico de 30,5 mm en casi todos los clips.

En los primeros planos con textura no se ve ninguno.

### Archivos y regeneración

- `Personajes/Necrofago/Necrofago.blend` y `Personajes/Sombriente/Sombriente.blend` contienen el rig y los 8 clips de cada uno.
- Paquete para Unity en `Assets/MidnightAsh/Personajes/PackV5/<P>/`: `Char_<P>_Base.fbx` y un `Anim_<P>_<Clip>_IP.fbx` por clip.
- Vídeos de todos los clips seguidos: `Art/Blender/V5/Enemigos/Demo_Necrofago.mp4` y `Demo_Sombriente.mp4` (el de la Sombra anterior, `Demo_Sombriente_Anterior.mp4`).
- Scripts en `Art/Blender/V5/Enemigos/`:
  - `rig_enemigos.py`
  - `enemigos_cfg.py`, con posturas, manos y resortes
  - `clips_enemigos.py`
  - `animar_enemigos.py`
  - `verificar_enemigos.py`
  - `instalar_anim.py`
  - `sombra_refinada.py`, `diag_piezas.py` (la Sombra refinada)

También amplían `anim_lib.py` y `colision.py`: añaden mandíbula, barriga, velo, cadenas propias y giro máximo, sin cambiar nada para el elfo ni el lobo.

Para regenerarlos, desde la raíz del repositorio y con Blender 5.2:

```powershell
$B = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
$E = 'Art/Blender/V5/Enemigos'
& $B -b Personajes/Necrofago/Necrofago_Modelo.blend --python-exit-code 1 --python $E/rig_enemigos.py -- Necrofago Necrofago_rig.blend
& $B -b Necrofago_rig.blend --python-exit-code 1 --python $E/animar_enemigos.py -- Necrofago Necrofago_anim.blend
& $B -b Necrofago_anim.blend --python $E/verificar_enemigos.py
& $B -b Necrofago_anim.blend --python-exit-code 1 --python $E/instalar_anim.py -- Personajes/Necrofago/Necrofago.blend
& $B -b Personajes/Necrofago/Necrofago.blend --python-exit-code 1 --python Art/Blender/V5/export_v4.py -- Assets/MidnightAsh/Personajes/PackV5/Necrofago
```

Para la Sombra, el rig sale del modelo refinado y del esqueleto del rig anterior (`Sombriente_rig.blend`, que da `rig_enemigos.py` sobre `Anterior/Sombriente_Modelo.blend`). Los demás pasos son iguales con `Sombriente`:

```powershell
& $B -b Personajes/Sombriente/Anterior/Sombriente_Modelo.blend --python-exit-code 1 --python $E/rig_enemigos.py -- Sombriente Sombriente_rig.blend
& $B -b Sombriente_rig.blend --python-exit-code 1 --python $E/sombra_refinada.py -- Personajes/Sombriente/Sombra_Refinada.blend SombraR_rig.blend Personajes/Sombriente/Texturas
& $B -b SombraR_rig.blend --python-exit-code 1 --python $E/animar_enemigos.py -- Sombriente SombraR_anim.blend
```

Las texturas horneadas van también a `Assets/MidnightAsh/Personajes/PackV5/Sombriente/Texturas/`, con los mismos nombres. `diag_piezas.py` dice qué piezas se cruzan en el peor fotograma de cada clip.

## Producción

Pendiente: el combate guiado por datos, con una IA por enemigo sobre `Combatiente` que use los clips y los fotogramas clave de arriba (el estallido, los golpes del zarpazo y el cierre del agarre).
