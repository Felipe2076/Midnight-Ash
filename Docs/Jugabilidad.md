# Midnight Ash · Jugabilidad

Combate en tercera persona que mezcla dos ideas de diseño: la lectura deliberada de un soulslike, con resistencia, parry y castigo de errores, y la movilidad y las habilidades con enfriamiento de un hero shooter. Todo el diseño y el código son propios. Solo se toman como referencia mecánicas de género, sin material de ningún juego existente.

## Bucle

1. El jugador (el elfo) enciende el brasero de la capilla. Arranca un temporizador de 5 minutos y despierta el Guardián de Ceniza (el hombre lobo).
2. Hay que derrotarlo antes de que la llama se apague. Si se apaga, o si el jugador muere, la partida termina. Con R se reinicia.

## Verbos del jugador

| Acción | Teclado y ratón | Mando | Resistencia | Notas |
|---|---|---|---:|---|
| Moverse / correr | WASD / Mayús | stick izq. / L3 | correr: 12/s | La cámara relativa; con objetivo fijado se mueve en órbita |
| Fijar objetivo | Tab | R3 | — | Enfoca al enemigo más cercano a menos de 15 m |
| Ataque ligero | Clic izq. | X | 15 | Ataque: golpe de palma arcano |
| Ataque pesado | Clic der. | Y | 30 | Contraataque: paso adelante y golpe |
| Esquiva | Espacio | A | 20 | Lateral (Esquiva) o hacia atrás (SaltoAtras). Tiene invulnerabilidad y 2 cargas que se recargan en 2 s cada una |
| Parry | Q | LB | 10 | Ventana del fotograma 4 al 9. Si acierta, aturde al enemigo y abre la réplica |
| Réplica | Clic izq. tras un parry | X | 0 | Daño ×2,5 durante 1,2 s |
| Conjuro | 1 | RB | 30 | Proyectil; enfriamiento de 4 s |
| Barrera | 2 (mantener) | LT | 15/s | El daño recibido se reduce al 80 % |
| Canalización | 3 (mantener) | RT | — | Cura 10 de vida por segundo durante 3 s como máximo; enfriamiento de 12 s |
| Encender el brasero | E | B | — | Hay que estar cerca |

La resistencia (100) se recupera a 30 por segundo tras 0,6 s sin gastarla. Sin resistencia no se ataca ni se esquiva.

## Defensa y castigo

- **Invulnerabilidad:** durante la esquiva y el salto ningún golpe conecta.
- **Parry:** si el golpe llega dentro de la ventana y de frente (menos de 70°), el atacante queda aturdido 1 s y el defensor puede replicar.
- **Postura:** cada golpe resta postura además de vida. Con la postura a cero, el personaje queda aturdido (clip Golpe). La postura se recupera sola.
- **Barrera:** reduce el daño, pero si se agota la resistencia la guardia se rompe y quedas aturdido.

## Guardián de Ceniza (las tres fases del README)

| Tiempo | Comportamiento |
|---|---|
| 0–2 min | Ataque y Zarpazo de uno en uno, con anticipación visible y una recuperación larga para contraatacar |
| 2–4 min | Encadena Ataque y Zarpazo. Antes del segundo golpe sostiene los brazos en alto a media velocidad, como aviso |
| 4–5 min | El Zarpazo lanza una onda de ceniza. Un círculo de brasas marca la zona 0,6 s antes. Se esquiva con invulnerabilidad o saliendo del anillo |

Rodea al jugador con pasos laterales, avanza cuando está lejos y corre si se aleja mucho. También puede quedar aturdido por un parry o al perder la postura.

## Datos por fotograma

Las ventanas de golpe, invulnerabilidad, parry y desplazamiento se cuentan en fotogramas de Blender a 30 fps (el fotograma 1 es el inicio del clip). Están en `Assets/MidnightAsh/Scripts/Editor/ConstructorSala.cs`, dentro de la tabla de movimientos, y se guardan como recurso `ConjuntoMovimientos` editable en el inspector.

## Abrir y probar

1. Abre la carpeta del repositorio con Unity 6000.3.25f1.
2. Menú **Midnight Ash › Crear sala de prueba**. Crea `Assets/MidnightAsh/Escenas/SalaPrueba.unity` con la capilla, el brasero, el elfo y el lobo.
3. Pulsa Play.

Las pruebas automáticas de Play Mode están en `Assets/MidnightAsh/Tests` (Window › General › Test Runner). Comprueban el brasero, la resistencia, que la animación mueve de verdad la mano y que el golpe conecta, la invulnerabilidad de la esquiva, el parry con réplica, el temporizador, y que el guardián solo ataca con el brasero encendido.
