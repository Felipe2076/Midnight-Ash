# Armas del modo de oleadas

Las cinco armas de la tienda tienen modelo 3D. Las tres empuñadas van en la mano derecha del elfo y las dos mágicas flotan junto a la izquierda. Los scripts están en `Art/Blender/V5/Armas/`, los modelos de trabajo en `Personajes/Armas/Armas.blend` y el FBX para Unity en `Assets/MidnightAsh/Armas/Armas_Agarre.fbx`.

![Las cinco armas](Capturas/Armas_tres_cuartos.png)

| Arma | Medidas | Triángulos | Materiales | En el juego |
|---|---|---:|---|---|
| Daga de hueso | 42 cm | 1.454 | hoja y guarda de hueso, mango de cuero, pomo en forma de nudillo | — |
| Hoz de ceniza | 35 × 24 cm | 1.566 | hoja en media luna de acero gris, casquillos de hierro, mango de cuero | — |
| Espada del brasero | 88 cm | 1.930 | hoja de hierro negro con filos claros, acanaladura y pomo de brasa | luz que parpadea y brasas que quedan atrás al tajar |
| Orbe de brasa | 10 cm | 2.232 | corazón de brasa dentro de una jaula de hierro ladeada | orbita alrededor del elfo con una estela de brasa, halo, luz y brasas |
| Farol de vigilia | 18 cm | 544 | farol hexagonal de latón con cristal y llama fría | luz fría y motas que flotan |

Todo está modelado en quads: perfiles de torno, secciones a lo largo de la hoja y anillos. Los brillos (`Arma_Brasa`, `Arma_LuzFria`) son materiales emisivos.

## Agarre

`agarre.py` busca la mano `empuñe` sobre la malla del elfo. Así funciona:

1. Coloca un mango de 1,4 cm de radio y 16 cm de largo (cubre la mano entera, del pulgar al talón). El mango cruza la palma en diagonal, a 3 mm de la piel con la mano abierta.
2. Los cuatro dedos se cierran a la vez, la falange proximal primero. Cada falange se detiene al tocar el mango, junto con las anteriores, y las siguientes siguen cerrando. El contacto se mide triángulo contra triángulo, también en los pliegues de los nudillos.
3. El pulgar se cierra por encima hasta tocar el mango o los dedos.
4. Prueba 18 posiciones del mango (desplazamiento, inclinación y cabeceo) y se queda con la que deja menos hueco.

El resultado: ningún triángulo de la mano cruza el mango, los dedos no se atraviesan entre sí y cada falange queda a entre 1 y 6 mm del mango. La forma se guarda en `personajes.py` (`MANOS_ELFO['empuñe']`). El marco del mango, en el espacio del hueso `Hand.R`, se guarda en `agarre.json`. `animar_v4.py` pone la mano derecha en `empuñe` en los 17 clips.

| Daga | Espada | Hoz |
|---|---|---|
| ![](Capturas/Agarre_Daga.png) | ![](Capturas/Agarre_Espada.png) | ![](Capturas/Agarre_Hoz.png) |

## Colisiones

- **Empuñadas:** cada fotograma de cada clip coloca la daga, la hoz y la espada en la mano. Si alguna cruza el cuerpo, la ropa, la mano (guarda y pomo) o entra en el suelo, `colision.pasada_armas` gira la muñeca lo mínimo para sacarla (flexión, desvío o giro, como máximo 42°). Solo acepta el giro si el brazo no atraviesa más de lo que ya atravesaba. Hizo falta en 3 fotogramas de Carrera y 3 de Desvío.
- **Orbe de brasa:** orbita alrededor del elfo, a la altura del pecho (radio 0,7 m, 75° por segundo, con un leve vaivén). El componente `Orbitar` aproxima el cuerpo con cápsulas sobre sus huesos (tronco, brazos con sus mangas, piernas, capa, pelo y cabeza) y otra sobre el arma empuñada. Si algo se cruza en su camino, el orbe se aparta, y el suavizado nunca lo deja dentro de nada. La prueba `ElOrbeOrbitaSinAtravesarAlElfoNiSuEspada` mide en cada fotograma la distancia exacta del orbe a la malla deformada del elfo y a la espada, durante dos rondas de ocho movimientos (800 fotogramas). En cuatro pasadas, la holgura mínima fue de 4,3 a 8,7 cm, según el punto de la órbita en que empiece. Si al apartarse de una cápsula queda dentro de otra, busca el punto libre más cercano. `Orbitar` se ejecuta después de `ReproductorAnimacion`, así mide la pose de ese mismo fotograma.
- **Farol de vigilia:** `focos.py` prueba 2.452 puntos alrededor de la mano izquierda. Elige el más cercano a las yemas que, en los 17 clips, deja al menos 1,5 cm de holgura con el cuerpo, la mano, las tres empuñadas y el suelo. Queda junto al dorso de la mano, a unos 17 cm de su centro, y se orienta derecho en la Guardia.

### Resultado de la verificación (`verificar_v4.py`)

En los 17 clips:

- **Empuñadas:** 0 pares de triángulos cruzados en todos los fotogramas, y 0 cm bajo el suelo.
- **Farol:** deja 2,1 cm de holgura como mínimo (en la Barrera). El orbe se comprueba en Unity, porque su posición depende del tiempo.
- **Clips:** los cruces que quedan son de la capa contra las piernas. Son los mismos que antes del agarre (ver `Art/Blender/V5/LEEME.md`).

## En Unity

`ConstructorArmas` (menú Midnight Ash › Crear armas; también lo llama Crear modo de oleadas) lee `Armas_Agarre.fbx`. Ese archivo trae el esqueleto del elfo en reposo, con cada arma colgada de su hueso. De ahí salen:

- un prefab por arma en `Prefabs/Armas`;
- `modelo`, `hueso`, `posicion` y `rotacion` en cada `Arma`, tal como los resolvió el importador (sin convertir ejes ni unidades a mano).

La prueba `CadaArmaSeVeEnSuManoConElMangoEntreLosDedos` compra y equipa cada arma, y comprueba tres cosas:

- que el arma cuelga del hueso correcto;
- que mide lo que debe en metros;
- que el centro del mango cae entre los nudillos del índice y del meñique.

![En el juego](Capturas/Armas_Juego.png)

Filas: daga con orbe, hoz con farol, espada con orbe. Columnas: guardia, mano, foco, ataque y Barrera. El video es `Capturas/Armas_Juego.mp4`.

![El orbe orbitando y la Barrera](Capturas/Escudo_Orbe.png)

Primera fila: el orbe orbita y se aparta al atacar, esquivar, conjurar y en la voltereta. Las dos siguientes muestran la Barrera: se alza, recibe los golpes del lobo, se ve de cerca y se retira. Al final, las brasas de la espada al tajar. El video es `Capturas/Escudo_Orbe.mp4`.

## Regenerar

Desde la raíz del repositorio, con Blender 5.2 (`$B`):

```powershell
$B = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
$A = 'Art/Blender/V5/Armas'
& $B -b Personajes/Elfo/Elfo.blend --python-exit-code 1 --python $A/agarre.py -- $A/agarre.json            # agarre (copiar la forma a personajes.py)
& $B -b --python-exit-code 1 --python $A/armas.py -- Personajes/Armas/Armas.blend $A/agarre.json            # modelos
& $B -b Personajes/Elfo/Elfo.blend --python-exit-code 1 --python $A/primer_plano.py -- Personajes/Armas/Armas.blend $A/agarre.json Docs/Capturas
& $B -b Personajes/Elfo/Elfo.blend --python-exit-code 1 --python Art/Blender/V5/animar_v4.py -- Elfo Elfo_anim.blend   # clips con agarre y pasada de armas
& $B -b Elfo_anim.blend --python-exit-code 1 --python $A/focos.py -- Personajes/Armas/Armas.blend $A/agarre.json $A/focos.json
& $B -b Elfo_anim.blend --python-exit-code 1 --python Art/Blender/V5/verificar_v4.py -- Elfo
& $B -b Elfo_anim.blend --python-exit-code 1 --python Art/Blender/V5/export_v4.py -- Assets/MidnightAsh/Personajes/PackV5/Elfo
& $B -b Elfo_anim.blend --python-exit-code 1 --python $A/exportar_armas.py -- Personajes/Armas/Armas.blend $A/agarre.json $A/focos.json Assets/MidnightAsh/Armas/Armas_Agarre.fbx
```

Después, en Unity: Midnight Ash › Crear armas.
