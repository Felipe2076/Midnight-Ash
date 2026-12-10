# Midnight Ash · Rig y animación V5

Esta carpeta contiene los scripts que generan el rig y los 17 clips de cada personaje. Los archivos de trabajo resultantes están en `Personajes/Elfo/Elfo.blend` y `Personajes/Lobo/Lobo.blend`, y el paquete para Unity en `Assets/MidnightAsh/Personajes/PackV5/`. `Demo_Elfo_V5.mp4` y `Demo_Lobo_V5.mp4` muestran todos los clips seguidos. En `Muestras/` hay comparaciones con la V3 desde la misma cámara (`*_Antes_Despues.mp4`) y un primer plano de las manos y la capa del elfo.

## Qué cambió respecto a V3

| Área | V3 | V5 |
|---|---|---|
| Animación | Ondas seno calculadas en cada fotograma (una clave por fotograma, sin poses) | Poses clave editables con curvas Bézier, anticipación, impacto, seguimiento y superposición entre tronco, cabeza y brazos |
| Pies | Cinemática directa: los pies patinaban | IK de pie inverso con talón, bola y punta; el pie apoyado no se desliza |
| Manos | Una sola pieza rígida | Cinco dedos de tres falanges (el lobo, tres garras y pulgar) y formas de mano: relajada, puño, abierta, garra, conjuro y señal |
| Capa del elfo | Pegada a los muslos: se partía al dar un paso | 9 cadenas de 3 segmentos, con el dobladillo a la altura real de cada zona y una costura en la abertura frontal. Se simula con resortes que chocan con las piernas y el suelo |
| Taparrabos del lobo | Pegado a los muslos | 2 cadenas de 3 segmentos con resortes y colisión |
| Pelo y orejas | Rígidos | Tres mechones en el pelo del elfo y las dos orejas del lobo, con resortes que siguen la cabeza con retraso |
| Cola del lobo | Rotaciones en la misma fase que la cadera | Resorte con retraso y colisión con piernas y suelo |
| Malla | Corrective Smooth, que Unity no reproduce, y sombreado manchado en los paneles grandes | Normales ponderadas aplicadas (se exportan en el FBX). Se retrae la geometría oculta bajo la ropa y hay como máximo cuatro influencias por vértice. Lo que ves en Blender es lo que verás en Unity |
| Clips | 15 | 17: se añaden Golpe y Muerte. La rodada pasa a ser SaltoAtras: una voltereta completa con capa larga, o con los muslos del lobo, se atraviesa a sí misma. Muerte es una caída rígida de espaldas que pivota sobre los talones con las piernas rectas |

## Fluidez

- **Dedos en cascada:** el pulgar se adelanta medio fotograma, el índice marca el tiempo y el corazón, el anular y el meñique llegan 0,6, 1,2 y 1,8 fotogramas después. Además, cada falange distal llega después que la proximal. Al cerrar o abrir la mano se ve una onda, no un bloque.
- **Micromovimiento:**
  - En la marcha, la muñeca se deja arrastrar por el braceo y los dedos se aflojan al ir adelante.
  - En las guardias y posturas en bucle, los dedos respiran a un ritmo distinto en cada mano y las garras del lobo laten.
  - La cascada de los dedos (cada falange llega un poco después que la anterior) se acorta al final de los clips que no son bucle. Así ningún dedo queda a medio camino en el último fotograma ni da un salto al empalmar con la animación siguiente.
- **Tronco:** cadera, columna (0,5 fotogramas), pecho (1), cuello y cabeza se mueven con retraso progresivo y ondulan de abajo arriba.
- **Tangentes:** tronco, cabeza, hombros, cola y dedos usan tangentes automáticas y pasan a través de las poses sin frenar en cada una. Brazos y pies conservan tangentes con tope para no pasarse de la pose (colisiones y apoyo).
- **Torsión:** la pronación se aplica en la mano y el driver de `GiroAntebrazo` la reparte al 55 % por el antebrazo, así el codo no se retuerce. Los drivers deben conservarse: no uses `animation_data_clear()` en el rig, porque los borra.
- **Capa:**
  - Los tramos bajos cuelgan hacia su dirección de reposo, con una gravedad de 0,55 y 0,75 según el tramo.
  - El muslo solo arrastra el 60 % de su giro.
  - El resto lo resuelve la colisión, medida con 214 puntos de la superficie de la tela.

## Colisiones

Ninguna parte debe atravesar otra.

1. La geometría que queda tapada por la ropa (el pantalón bajo el abrigo) se retrae unos 2,8 cm. En reposo no se ve y deja holgura para que la pierna no asome.
2. La tela más cercana al muslo lo sigue en parte, como la tela que empuja la rodilla.
3. Faldones y cola son resortes que no pueden entrar en las cápsulas de las piernas ni bajar del suelo. Cada tramo solo colisiona cuando la pierna se acerca más que en reposo, para que la tela no se abra en campana.
4. Una pasada revisa cada fotograma con árboles BVH:
   - Si un brazo atraviesa tronco, cabeza, piernas, ropa, cola o el otro brazo, gira el hombro como máximo 24° en total.
   - Si el cuerpo, una rodilla o un pie entra en el suelo, sube la cadera o el pie.
5. Las poses con los brazos por encima de la cabeza o delante del cuerpo se calcularon numéricamente (`buscar_brazo.py`) para que las manos lleguen a su sitio sin cruzarse.

`verificar_v4.py` muestra por pantalla, para cada clip, el deslizamiento de los pies, el error del IK, el cierre del bucle, la penetración en el suelo y los pares de triángulos que se cruzan. Solo cuenta los cruces que no existían ya en la malla en reposo.

### Resultado de la verificación (V5)

Hay 20 de 34 clips sin ningún fallo. En todos los ciclos de locomoción el pie apoyado no se desliza (error de 0,000 m/s), todos los bucles cierran exactamente y hay como máximo cuatro influencias por vértice. «Cruces» cuenta pares de triángulos que se cruzan y que no existían ya en reposo; un par es un roce de pocos milímetros cuadrados.

| Clip | Elfo · cruces | Lobo · cruces |
|---|---:|---:|
| Guardia, Parry, Desvío, Réplica, Ataque, Barrera / Amenaza, Canalización / Protección | 0 | 0 (Ataque: 6) |
| Avance | 16 | 0 |
| Retroceso | 9 | 0 |
| PasoLateral | 6 | 0 |
| Carrera | 205 (capa y rodilla; el IK queda 1,1 cm corto) | 9 |
| Esquiva | 33 | 0 |
| SaltoAtras | 72 | 0 |
| Conjuro / Zarpazo | 63 (el IK queda 1,8 cm corto) | 0 |
| Contraataque | 48 | 3 |
| Golpe | 3 | 0 |
| Muerte | 130 (capa aplastada bajo las piernas, contra el suelo) | 215 (raíz de la cola entre los muslos, bajo el cuerpo) |

Todos los cruces que quedan son de la tela del elfo o del taparrabos del lobo contra la pierna, salvo en la Muerte del lobo, donde es la cola. En la Muerte los talones se deslizan unos centímetros a propósito, porque las piernas se relajan al quedar tumbado.

### Armas

El elfo empuña con la derecha en los 17 clips (mano `empuñe`). `animar_v4.py` añade una pasada que gira la muñeca si un arma (daga, hoz o espada) atraviesa algo. `verificar_v4.py` comprueba las tres empuñadas y las dos mágicas en cada fotograma: 0 cruces, y los cruces de la capa no cambian. El detalle está en [Docs/Armas.md](../../../Docs/Armas.md). La pasada necesita `Personajes/Armas/Armas.blend` y `Armas/agarre.json`; sin ellos, el elfo se anima como antes.

## Regenerar

Desde la raíz del repositorio, con Blender 5.2. Parte del personaje V3 del commit `98dd84f` (por ejemplo `git show 98dd84f:Personajes/Elfo/Elfo.blend > Elfo_V3.blend`):

```powershell
$B = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
& $B -b Elfo_V3.blend --python-exit-code 1 --python Art/Blender/V5/mejorar_rig.py -- Elfo Elfo_rig.blend
& $B -b Elfo_rig.blend --python-exit-code 1 --python Art/Blender/V5/animar_v4.py -- Elfo Elfo_anim.blend
& $B -b Elfo_anim.blend --python-exit-code 1 --python Art/Blender/V5/verificar_v4.py -- Elfo
& $B -b Elfo_anim.blend --python-exit-code 1 --python Art/Blender/V5/export_v4.py -- Assets/MidnightAsh/Personajes/PackV5/Elfo
```

Para editar un clip a mano, abre `Personajes/<P>/<P>.blend`, selecciona el rig y pasa a Pose Mode. Los pies se animan con `CTRL_Pie`, `CTRL_PieBola` (levanta el talón), `CTRL_Dedos` y `CTRL_Rodilla`; el resto, en FK. Faldones, cola, pelo y orejas tienen una clave por fotograma porque vienen de la simulación. Si cambias el cuerpo, vuelve a ejecutar `animar_v4.py`.

## Unity

- Importa `Char_<P>_Base.fbx` y los clips con *Rig > Animation Type: Generic* y *Avatar Definition: Create From This Model* en la base. Elige *Copy From Other Avatar* en los clips. Así se reproduce exactamente lo horneado, incluidos capa, cola, pelo, orejas y los huesos de torsión del antebrazo. En *Model*, marca *Normals: Import* para conservar las normales ponderadas.
- Si se necesita Humanoid para reutilizar animaciones de otros personajes, el mapeo automático reconoce los dedos (`Index1.L` … `Thumb3.L`). En ese caso, en cada clip hay que abrir *Mask > Transform* y activar `Faldon.*`, `Tail*`, `Pelo.*`, `Oreja.*`, `GiroBrazo.*` y `GiroAntebrazo.*`, porque Humanoid solo anima los huesos humanos y lo demás quedaría quieto.
- Cada `Anim_<P>_<Clip>_IP.fbx` trae un clip en el sitio, horneado con el IK y la simulación. Marca *Loop Time* en Guardia, Avance, Carrera, Retroceso, PasoLateral, Barrera, Canalización, Amenaza y Protección.
- Velocidades de diseño para el controlador, en metros por segundo:

| Movimiento | Elfo | Lobo |
|---|---:|---:|
| Avance | 0,95 | 1,05 |
| Carrera | 2,00 | 2,80 |
| Retroceso | 0,60 | 0,70 |
| Paso lateral (izquierda) | 0,42 | 0,70 |

- La esquiva y el salto hacia atrás son en el sitio. El controlador aporta el desplazamiento: en la esquiva, del fotograma 7 al 13, hacia la izquierda (para la derecha se refleja el clip); en el salto, del 8 al 15, hacia atrás.
- La réplica empieza en la pose activa del parry: fotograma 7 en el elfo y 8 en el lobo.
- Pendiente: probar el Avatar y las transiciones del Animator en el editor. La ropa, la cola, el pelo y las orejas se hornearon con el movimiento en el sitio. Si se quiere que también reaccionen al desplazamiento real del juego, habría que añadir en Unity un componente de huesos con resorte.
