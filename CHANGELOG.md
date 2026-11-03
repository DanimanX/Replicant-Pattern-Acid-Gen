# Changelog

Todos los cambios relevantes de este proyecto. Formato basado en
[Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [Sin publicar] - 2026-11-03 (sets con etiqueta y correlativo)

Evita que dos kits generados en el mismo minuto se sobrescriban. Antes, un segundo kit
reutilizaba los mismos 7 nombres compartidos y borraba el primero.

### Añadido

- **`midi_core.KitNamer`**: reserva rutas únicas para los clips de un set. El correlativo
  es del set, no del archivo: se salta cualquier índice ya ocupado dentro de la misma
  etiqueta y minuto, y si se agotan los 99 correlativos lanza `RuntimeError` en lugar de
  sobrescribir.
- **`midi_core.sanitize_tag()`**: normaliza la etiqueta a `[A-Za-z0-9_-]`, con longitud
  máxima de 24 caracteres.
- `build_timestamped_filename()` acepta `tag` e `index` opcionales y produce
  `YYYYMMDDHHMM_<Set>_<NN>_<nombre>.mid`. Sin ellos mantiene el nombre histórico.
- `generate_all.py --set-name`: etiqueta de set explícita. Por defecto se deriva del
  artista (`--artist-style dax_j` → `DaxJ`), `Artists` si se piden los 12, o `Kit`.
- La GUI muestra el set y el número de clips en la barra de estado al generar el kit.

### Cambiado

- Los clips del kit cambian de nombre: `202611031607_01_BassAcid_Rolling_303.mid` pasa a
  `202611031607_DaxJ_02_BassAcid_Rolling_303.mid`. Los scripts individuales **no cambian**.
- `resolve_output()` de `generate_all.py` acepta un `namer` opcional.

### Verificado

- Tres kits en el mismo minuto (DaxJ, 999999999, DaxJ otra vez): 24 archivos, bloques
  01-08, 01-08 y 09-16, sin una sola sobrescritura.
- Pruebas de nombrado: sin tag (comportamiento histórico), con tag e índice, sanitizado de
  etiquetas con espacios y símbolos, agotamiento de correlativos, etiquetas con `[` y `*`.
- Los 48 archivos generados con el nuevo esquema parseados: MIDI válido, sin solapes ni
  notas sin cerrar.
- GUI en headless: tres kits en el mismo minuto con los bloques correctos.

---

## [Sin publicar] - 2026-11-03 (pads y leads para ReplicantWave)

Patrones de pad y lead alineados con los presets del sintetizador ReplicantWave
(`PROCESOS/ReplicantWave`), más el puente al secuenciador interno de 64 pasos.

### Añadido

- **`pad_pattern.py`**: 7 texturas de pad para los presets de la categoría Pad.

  | Clave | Preset | Voicing | BPM | Raíz |
  |---|---|---|---|---|
  | `matrix_dark` | Arasaka Matrix Pad | `wide` | 90 | C3 (48) |
  | `synthetic_tears` | Synthetic Tears Pad | `close` | 76 | A2 (45) |
  | `neon_rain` | Neon Rain Pad | `stacked` | 84 | D3 (50) |
  | `corpo_cathedral` | Corpo Cathedral | `open_fifths` | 60 | E3 (52) |
  | `cryo_sleep` | Cryo Sleep Pad | `bass_octave` | 66 | G2 (43) |
  | `ghost_choir` | Ghost Protocol Choir | `stacked` | 72 | F3 (53) |
  | `braindance_memory` | Braindance Memory | `wide` | 80 | Bb2 (46) |

  Progresiones sobre menor natural con extensiones (9ª, 7ª, sus), gate 1.0 (legato)
  entre compases, crescendo opcional (`--no-swell` lo desactiva) y una voz interna que
  entra a mitad de compás.

- **`lead_pattern.py`**: 8 líneas monofónicas para los presets Lead
  (`neon_blade`, `sync_screamer`, `razor_lead`, `laser_katana`, `neon_samurai`,
  `combat_lead`, `void_screamer`, `extra_terra`), con slides (gate > 1.0) y acentos
  por velocidad.
- **Export `--replicantwave`**: traduce el lead a los 64 pasos del secuenciador y escribe
  un fragmento Rust con `create_default_steps(&[...])`, listo para pegar en
  `src/presets/factory.rs`. Cuantiza a 1/16 (o 1/32 si el motivo usa fusas), colapsa
  notas simultáneas, recorta offsets fuera de −24..+24 y reporta cuántos recortes hizo.
- Integración en `generate_all.py`: `--pad-style` y `--lead-style` (clave, `all` o `none`,
  por defecto `none`). El kit completo pasa a 34 pistas con todo activado.
- Integración en `gui_generator.py`: selector de pad y de lead con auto-ajuste de BPM y
  tónica, botón propio por patrón e inclusión en el kit maestro.

### Cambiado

- `README.md` y `README_BITWIG.md`: nueva sección de pads y leads con tablas de presets,
  comandos y el ejemplo del fragmento Rust; diagrama de arquitectura ampliado.
- El kit maestro mantiene el comportamiento anterior si no se piden pads ni leads: la
  opción por defecto es `none`.

### Corregido

- **`add9` mayor sobre tónica menor** en `neon_rain`: se añadió la calidad `min_add9`
  (`0,3,7,14`) para que el grado I de una tonalidad menor no sonara mayor.
- **Voz interna disonante**: antes se definía como intervalo fijo sobre la fundamental
  del acorde, lo que producía una 3ª menor sobre acordes mayores. Ahora es un grado de
  la tónica y se omite en los compases donde formaría 2ª menor o 7ª mayor con el acorde.
- **Export con pasos duplicados**: la humanización (±2 ticks) sacaba las notas de la
  rejilla y el export las interpretaba como fusas, duplicando la longitud del patrón.
  El export se calcula ahora sobre el patrón sin humanización.
- **Longitud de bucle del secuenciador**: se exporta la frase completa (16 o 32 pasos),
  no hasta el último golpe, para que el loop no pierda el silencio final.

### Verificado

- `py_compile` de todos los módulos.
- Invariante armónica sobre 60 semillas por estilo: todas las voces de los pads
  pertenecen a la menor natural de su tónica.
- 7 pads de 8 compases con 4–7 voces por acorde; 8 leads sin solapes de mismo pitch.
- Parseo de los 32 archivos generados (pads, leads y kit completo): SMF formato 0, una
  pista, 480 PPQ, sin notas abiertas ni duraciones inválidas.
- Export de los 8 leads: longitudes 16 o 32 pasos, offsets dentro de −24..+24, sin
  descartes.
- Regresión de los generadores anteriores (bajos, artistas, kick, hats y kit base): OK.
- GUI en modo headless (`xvfb`): selección de pad/lead, auto-ajuste de BPM/tónica,
  generación individual y kit completo con 10 pistas.

---

## [Sin publicar] - 2026-11-03 (estilos de artistas)

### Añadido

- **`BassAcid_Artists.py`**: generador de bajos acid inspirados en 12 artistas, con BPM,
  tónica y motor rítmico propios.

  | Clave | Artista | Motor | BPM | Raíz |
  |---|---|---|---|---|
  | `dax_j` | Dax J | `driving_dark` | 145 | C3 (48) |
  | `chris_liebing` | Chris Liebing | `driving_dark` | 138 | A2 (45) |
  | `999999999` | 999999999 | `staccato_machine` | 150 | G2 (43) |
  | `sara_landry` | Sara Landry | `staccato_machine` | 152 | A2 (45) |
  | `i_hate_models` | I Hate Models | `industrial_melodic` | 145 | E2 (40) |
  | `amelie_lens` | Amelie Lens | `peak_time` | 140 | A2 (45) |
  | `charlotte_de_witte` | Charlotte de Witte | `hypnotic_drive` | 138 | G2 (43) |
  | `boston_168` | Boston 168 | `hypnotic_drive` | 135 | D3 (50) |
  | `reinier_zonneveld` | Reinier Zonneveld | `rolling_acid` | 148 | G2 (43) |
  | `t78` | T78 | `rolling_acid` | 140 | Bb2 (46) |
  | `hardfloor` | Hardfloor | `rolling_acid` | 140 | C3 (48) |
  | `klangkuenstler` | Klangkuenstler | `schranz_stab` | 150 | F#2 (42) |

  Son patrones **originales** que aproximan la escuela de cada artista, no transcripciones
  de temas concretos. Siete motores rítmicos independientes, cada uno con su propia
  distribución de acentos, slides, stabs y densidad de semicorcheas.

- CLI de `BassAcid_Artists.py`: `--style` (incluye `all`), `--bpm`, `--root`, `--bars`,
  `--seed`, `--no-humanize`, `--output` y `--list` (catálogo en tabla).
- `generate_all_artist_styles()`: pack completo derivando una semilla por estilo cuando se
  pasa `--seed`.
- **`midi_core.resolve_same_pitch_overlaps()`**: helper compartido que acorta cualquier nota
  cuyo Note-Off caería después del Note-On de otra nota del mismo pitch, y deduplica dos
  eventos idénticos que la humanización colapsa en el mismo tick.
- **`midi_core.add_notes_to_track()`**: escritura uniforme de listas de notas en una pista.
- **`midi_core.midi_to_note_name()`**: conversión inversa a `note_name_to_midi()`.
- Integración en `generate_all.py`: `--artist-style {clave,all,none}` y `--no-artist`.
  El kit pasa de 7 a 8 pistas por defecto y a 19 con `--artist-style all`.
- Integración en `gui_generator.py`: selector «Artista Acid / Hard» con auto-ajuste de BPM y
  tónica, botón propio y soporte del pack completo dentro del kit maestro.
- Sección **Diagrama de flujo** en `README.md` (dos diagramas Mermaid: flujo de uso y
  arquitectura de módulos) y este `CHANGELOG.md`.

### Cambiado

- `BassAcid.py`, `BassAcid_Aggressive.py`, `BassAcid_Blade.py`, `BassAcid_Rush.py`,
  `BassAcid_GiveMeAcid.py` y `acid_hat_pattern.py` ahora acumulan las notas y pasan por
  `resolve_same_pitch_overlaps()` antes de escribirlas, en lugar de añadirlas directamente
  a la pista. `BassAcid_Blade.py` reduce su duplicado de esta lógica al helper común.
- El campo de tónica de la GUI pasa a ser editable y acepta nombres de nota, no solo el
  número MIDI de una lista cerrada.
- La ventana de la GUI crece a 760×900 para acomodar el nuevo selector.
- `README.md` y `README_BITWIG.md` sincronizados y actualizados con el catálogo de artistas,
  los motores y los comandos nuevos.

### Corregido

- **Slides 303 que silenciaban la nota siguiente**: con gate > 1.0, el Note-Off de una nota
  podía caer después del Note-On de la siguiente del mismo pitch y apagarla. Ahora la nota
  anterior se acorta hasta el ataque de la siguiente.
- **Hi-hats solapados**: los redobles de los compases 2 y 4 se solapaban con el rolling de
  semicorcheas del mismo pitch (nota 42), dejando golpes sin sonar y notas sin cerrar.
- **Notas con duración 0 o negativa**: `MidiTrack.add_note()` fuerza `duration_ticks >= 1` y
  `tick >= 0`, de modo que el swing y la humanización no pueden generar eventos inválidos.
- **`UnboundLocalError` latente** en `MidiSequence.save()`: si fallaba la resolución de la
  carpeta de Bitwig antes de asignarla, el mensaje de aviso referenciaba una variable no
  ligada.

### Verificado

- Compilación de todos los módulos con `python3 -m py_compile`.
- 12 estilos de artista generados y parseados: SMF formato 0, una pista, 480 PPQ.
- Regresión de todos los generadores (bajos, kick, hats, kit maestro): 25 archivos,
  1366 notas, cero solapes de mismo pitch y cero notas sin cerrar.
- GUI ejercitada en modo headless (`xvfb`): selección de artista, auto-ajuste de BPM/tónica,
  generación individual y kit completo.

### Notas de migración

- Los nombres de archivo y las funciones públicas existentes no cambian: los scripts siguen
  escribiendo `YYYYMMDDHHMM_<nombre>.mid` en `output/` y en la biblioteca de Bitwig.
- `generate_all.py` añade una pista más por defecto (el estilo `dax_j`). Para reproducir el
  kit anterior de 7 clips: `python3 generate_all.py --no-artist`.
