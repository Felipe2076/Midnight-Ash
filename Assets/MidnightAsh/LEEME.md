# Midnight Ash · paquete de Unity

Unity 6000.3 con el render pipeline integrado (Built-in).

## Importar

1. `Assets > Import Package > Custom Package…` y elige `MidnightAsh.unitypackage`.
2. Si al proyecto le falta **AI Navigation** (`com.unity.ai.navigation`), el paquete lo instala solo y Unity recompila. Lo necesitan la NavMesh de las escenas y las herramientas de editor.
3. Las escenas `Oleadas` (primera) y `SalaPrueba` se añaden solas a Build Settings.

Funciona con el Input Manager clásico y con el Input System nuevo.

## Jugar

Abre `Escenas/Oleadas.unity` y pulsa Play.

| Acción | Teclado y ratón | Mando |
|---|---|---|
| Moverse / correr | WASD / Mayús | stick izquierdo / pulsarlo |
| Ataque ligero / pesado | clic izquierdo / derecho | X / Y |
| Esquivar / parry | Espacio / Q | A / LB |
| Conjuro / Barrera (mantener) / Canalización (mantener) | 1 / 2 / 3 | RB / LT / RT |
| Fijar objetivo | Tab | pulsar el stick derecho |
| Tienda en el brasero (abrir y cerrar) | E (Esc también cierra) | B |
| Empezar la oleada / reintentar tras caer | G / R | Select / Start |

## Contenido

- `Personajes/PackV5`: el elfo, el lobo, el Necrófago y la Sombra (FBX con sus clips y texturas).
- `Armas`: `Armas_Agarre.fbx` (las cinco armas colgadas de la mano del elfo) y sus materiales.
- `Prefabs`: los enemigos, el jefe y el proyectil. `Prefabs/Armas` guarda las cinco armas, con su luz y sus brasas. Se regeneran con el menú Midnight Ash › Crear armas.
- `Datos`: los movimientos de cada personaje y las cinco armas de la tienda.
- `Efectos`: shaders, texturas y 24 prefabs de partículas. El catálogo está en `Resources/MidnightAsh`.
- `Scripts/Runtime`: combate, IA, oleadas, tienda y efectos. `Scripts/Editor` contiene los constructores que regeneran escenas y prefabs (menú Midnight Ash).
- `Tests`: pruebas de PlayMode (Test Runner).
