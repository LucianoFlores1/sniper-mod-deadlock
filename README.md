# Sniper con mochila cohete sobre Vindicta (Deadlock)

Herramientas para armar, a partir de **tus propias copias instaladas** de Dota 2 y Deadlock, un mod que reemplaza a Vindicta por Sniper y le agrega una mochila cohete propia. Acá solo va el código: modelos, texturas, sonidos y paquetes son de Valve y no se publican (ver `.gitignore`).

## Qué hace
- Sniper con casco, capa, hombreras y rifle; 11 huesos con física. La cabeza queda al 95 % de la altura de la de Vindicta (`K` en `sniper_map.py`).
- **Mochila cohete** (diseño original, `make_jetpack.py`): dos tanques, caldera, manómetro y alas plegables. Las alas solo se abren al volar.
- **Vuelo (2)**: al preparar, las toberas chispean; al despegar, fogonazo y anillo de polvo; en el aire, dos chorros enganchados a las toberas, y al moverse se suma un refuerzo más largo con estela de humo y brasas. Suena a propulsor y se apaga al terminar.
- **Dash**: cada dash (piso y aire) enciende la mochila menos de un segundo: un golpe de fuego por tobera hacia el lado contrario al que va, las alas se abren y se pliegan, y suena un propulsor corto.
- Estaca (1): arpón de bronce. Cuervo (3): cohete guiado con su propio escape y explosión. Definitiva (4): el disparo de Assassinate.
- Disparo normal, recarga y pasos: los sonidos originales de Vindicta.
- Voces, iconos, retratos y nombre. Radios, líneas y avisos quedan donde estaban; la mira láser sigue roja.

## Orden de armado
1. `make_jetpack.py`, `make_props.py` (en Blender): mochila, cohete y arpón, con sus texturas
2. `refit_mesh.py` (en Blender), `build_clips.py`, `build_old.py`
3. `build_textures.py` (en Blender), `build_materials.py`
4. `build_model.py`, `build_props.py`
5. `build_effects.py`
6. `mix_sounds.py`, `build_sounds.py`, `build_ui.py` (en Blender), `build_sound_events.py`
7. `assemble.py`, `overlaps.py`, `verify_pack.py`

## Cómo está hecho
- **El fuego sabe dónde está la mochila** gracias a tres juegos de cajas del modelo (`jetpack`, `jetpack_l`, `jetpack_r`), una caja por tobera sobre `spine_3`. Los efectos nacen ahí (`CreateOnModel`) y siguen al hueso (`LockToBone`). El juego solo los muestra mientras dura el vuelo, porque ocupan el lugar del efecto de vuelo de Vindicta.
- **El fuego del dash lo dispara el propio clip**, como hace Airheart: un evento de partículas por tobera (`dash_events` en `build_clips.py`), enganchado a los puntos `attach_jetpack_left` y `attach_jetpack_right` del modelo. El sonido va por una etiqueta nueva, `dash_jet`, que `build_sound_events.py` agrega a los eventos de Vindicta. Esos dos archivos salen del juego instalado: si Deadlock los cambia en una actualización, hay que rehacerlos.
- **El refuerzo al moverse** usa el punto de control 6, donde el efecto original ya calcula la rapidez.
- **Las alas** usan los dos huesos de las campanas de Vindicta (`bell_0`, `bell_1`); las toberas van rígidas a la espalda.
- **Las animaciones** son las de Vindicta llevadas al cuerpo de Sniper. Al moverse, el juego no muestra un clip: suma varios (correr, inclinarse, apuntar, disparar). Para que la suma dé bien, cada hueso del brazo derecho es el de Vindicta más un **giro fijo**, igual en todos los clips (`OFF` en `retarget.py`; uno con el arma en guardia y otro fuera de combate). Si cada clip se resolviera por su cuenta, el rifle se retorcería al sumarlos.
- **Los giros fijos** los busca `fit_offsets.py`: que el rifle no se meta en el cuerpo ni en la cabeza (`torso.py`), que el codo quede bajo y que la mano izquierda llegue. En los clips a los que no se les suma el apuntado, `torso.push` además aparta el rifle.
- **La pantalla de selección** usa animaciones de un formato viejo que viven dentro del modelo: las convierte `build_old.py`.
- **Apuntar e inclinarse** son animaciones que se suman a otra: se compilan con `RelativeToAnimationFrame` y el archivo base.
- El esqueleto y los grafos de Vindicta no se renombran ni van en el paquete.
- `overlaps.py` avisa qué recursos está cambiando otro mod instalado; se restauran al armar (`assets/trabajo/restaurar.txt`).

## Pruebas
`sim_move.py` arma 960 combinaciones como lo hace el juego (8 direcciones y sus mezclas, inclinación, altura y rumbo de la mira) y compara el rifle con el arma de Vindicta. `check_inside.py` mide cuánto rifle queda dentro del cuerpo; `check_feet.py`, si los pies patinan; `check_floor.py`, si el rifle toca el piso; `check_jerk.py`, tirones entre cuadros. `view_mix.py` dibuja esas mismas combinaciones.

`check_clips.py` compara las animaciones compiladas con las pedidas; `check_effects.py`, que el compilador no haya descartado valores de los efectos; `check_sounds.py`, los sonidos; `check_dash.py`, que cada dash llegue hasta su fuego y su audio; `verify_pack.py`, el paquete. `check_height.py` y `coverage.py` comparan altura y cuánto tapa la pantalla. Para mirar sin abrir el juego: `view_sn.py`, `view_mod.py`, `view_select.py` y `view_fx.py`, que simula de dónde sale el fuego y hasta dónde llega.

## Instalar
Con Deadlock cerrado, copiar el paquete a `game/citadel/addons/` con un número menor que el de cualquier otro mod de Vindicta.
