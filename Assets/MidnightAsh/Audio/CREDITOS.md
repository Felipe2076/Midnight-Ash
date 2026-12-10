# Créditos y licencias del audio

Los sonidos del juego están en `Assets/Resources/AudioCeniza`. Los genera `Art/Audio/sonidos.py` (efectos y voces) y `Art/Audio/musica.py` (banda sonora).

## Voces y criaturas: grabaciones CC0 (dominio público) de OpenGameArt

| Uso en el juego | Pack | Autor | Licencia |
|---|---|---|---|
| Voz del elfo: esfuerzo, golpe fuerte, dolor y muerte (`Elfo_*`) | [male grunt/yelling sounds](https://opengameart.org/content/male-gruntyelling-sounds) | HaelDB | CC0 (elegida entre CC0 y OGA-BY 3.0) |
| Jadeo de cansancio (`Elfo_Cansado`) | [breathing tired](https://opengameart.org/content/breathing-tired) | OpenGameArt | CC0 |
| Necrófago (`Necro_*`, voces) | [Zombies Sound Pack](https://opengameart.org/content/zombies-sound-pack) | artisticdude | CC0 |
| Guardián lobo (`Lobo_*`) y dolor y muerte de la Sombra | [Monster or Beast Sounds](https://opengameart.org/content/monster-or-beast-sounds), [Monster Snarls](https://opengameart.org/content/monster-snarls), [Bear Growls](https://opengameart.org/content/bear-growls) | OpenGameArt | CC0 |
| Sombra: susurros, aparición y aviso (`Sombra_*`) | [Ghost Monster Voice Moaning Growling](https://opengameart.org/content/ghost-monster-voice-moaning-growling), [Scary High-pitched Ghost](https://opengameart.org/content/scary-high-pitched-ghost) | qubodup y otros | CC0 |

## Efectos

- Pasos, tela, cuchillo, metal y monedas: [RPG Audio](https://kenney.nl/assets/rpg-audio) de Kenney (CC0).
- Interfaz: [Interface Sounds](https://kenney.nl/assets/interface-sounds) de Kenney (CC0).
- Silbidos de arma, choque del parry, barrera, magia, conjuros, explosión y mecha del Necrófago, fuego y viento: sintetizados en `sonidos.py` (propios del proyecto). Algunos llevan una capa de los sonidos de Kenney.

## Música

Compuesta para el proyecto en `musica.py`, como partitura MIDI. La tocan:

- [FluidSynth](https://github.com/FluidSynth/fluidsynth) 2.6.3 (LGPL 2.1). Solo es la herramienta; no va dentro del juego.
- El banco [GeneralUser GS](https://github.com/mrbumpy409/GeneralUser-GS) 2.0.3 de S. Christian Collins. Permite usarlo sin restricción, también de forma comercial, en la música que se cree con él.

## Anterior

`Anterior/` guarda los sonidos sintéticos previos y la pista `LaUltimaBrasa`. Se apartaron para que el juego no los cargue, pero no se borraron.
