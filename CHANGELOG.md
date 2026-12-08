# Changelog

Todos los cambios relevantes de este proyecto. Formato basado en
[Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [Sin publicar] - 2026-12-08 (REAPER y nuevo nombre)

### Añadido

- Exportación a **REAPER** además de Bitwig Studio: casillas en la GUI, `--daw`, `--reaper-dir` y `REAPER_CLIPS_DIR`, con las mismas subcarpetas por artista.

### Cambiado

- El proyecto pasa a llamarse **Replicant Pattern Acid Gen**.
- `bitwig_config.json` pasa a ser `daw_config.json`.
- Los clips miden compases exactos para que el loop cuadre.
- Se elimina `README_BITWIG.md`, copia de `README.md`.

## [Sin publicar] - 2026-11-03 (Pads y leads ReplicantWave por defecto + exportación en carpetas por artista)

### Añadido

- **Pads y Leads de ReplicantWave por defecto en kits (`Track 09` y `Track 10`)**:
  - Los kits generados por `generate_all.py` y `gui_generator.py` incluyen ahora por omisión 10 pistas completas: Track 09 (`Pad_ReplicantWave`) y Track 10 (`Lead_ReplicantWave` con export del secuenciador de 64 pasos `_ReplicantWaveSeq.txt`).
  - Mapeo de estilos auténticos de Pad y Lead en `ARTIST_RHYTHM_PROFILES` para los 12 artistas del catálogo:
    - Dax J: Pad `matrix_dark` (Arasaka Matrix Pad), Lead `combat_lead` (Cyberpunk 2077 Combat Lead)
    - Chris Liebing: Pad `corpo_cathedral` (Corpo Cathedral), Lead `razor_lead` (Nightside Razor Lead)
    - 999999999: Pad `cryo_sleep` (Cryo Sleep Pad), Lead `sync_screamer` (Overclocked Sync Screamer)
    - Sara Landry: Pad `neon_rain` (Neon Rain Pad), Lead `extra_terra` (Extra Terra Cyber Lead)
    - I Hate Models: Pad `synthetic_tears` (Synthetic Tears Pad), Lead `neon_blade` (Neon Blade 2049)
    - Amelie Lens: Pad `ghost_choir` (Ghost Protocol Choir), Lead `neon_samurai` (Neon Samurai Lead)
    - Charlotte de Witte: Pad `matrix_dark` (Arasaka Matrix Pad), Lead `combat_lead` (Cyberpunk 2077 Combat Lead)
    - Boston 168: Pad `braindance_memory` (Braindance Memory), Lead `void_screamer` (Void Screamer Lead)
    - Reinier Zonneveld: Pad `neon_rain` (Neon Rain Pad), Lead `laser_katana` (Laser Katana)
    - T78: Pad `braindance_memory` (Braindance Memory), Lead `sync_screamer` (Overclocked Sync Screamer)
    - Hardfloor: Pad `synthetic_tears` (Synthetic Tears Pad), Lead `extra_terra` (Extra Terra Cyber Lead)
    - Klangkuenstler: Pad `corpo_cathedral` (Corpo Cathedral), Lead `razor_lead` (Nightside Razor Lead)
- **Organización automática en carpetas por artista**:
  - Los archivos generados para un artista se guardan en una carpeta dedicada con el nombre del artista, tanto en el directorio local (`output/<Artista>/`) como en la biblioteca de Bitwig Studio (`/Library/Clips/Acid_Sequences/<Artista>/`).
  - `KitNamer` enruta automáticamente la reserva de nombres a `base_dir / artist_stem`.
  - `MidiSequence.save()` detecta el artista por nombre de archivo o subcarpeta y copia el `.mid` y el archivo de texto compañero (`_ReplicantWaveSeq.txt`) dentro de la subcarpeta del artista en Bitwig Library.
  - Al ejecutar `generate_all.py --artist-style all`, genera los 12 kits completos de 10 pistas en sus respectivas carpetas por artista.
  - `gui_generator.py` actualiza dinámicamente los selectores de Pad y Lead al cambiar de artista y exporta a las subcarpetas del artista activo.

### Corregido

- **Detección de artista en `resolve_artist_key()`**: corregido el filtrado de números que descartaba la clave `'999999999'` al analizar nombres de archivo compuestos. Añadido soporte para reconocer el nombre del artista tanto en el nombre del archivo como en la carpeta contenedora.
- **Exportación de snippet Rust de ReplicantWave**: ahora se copia automáticamente a la biblioteca de Bitwig junto al archivo `.mid`.

Los archivos MIDI generados entre kits de distintos artistas (`DaxJ_01..07` vs `999999999_01..07`)
y entre varios estilos del catálogo seguían pareciéndose porque:
1. Las pistas `01..07` del kit maestro usaban siempre el mismo bucle de semicorcheas al 85 % de
   densidad cambiando únicamente el BPM y la nota raíz.
2. El alfabeto de esqueletos solo permitía golpes sueltos de 1/16 (`.xXgs`), sin ligaduras
   sostenidas de varios pasos (`_`) ni ratchets de fusa 1/32 (`r`).

### Añadido

- **Perfiles rítmicos investigados en YouTube (`ARTIST_RHYTHM_PROFILES`) en `midi_core.py`**:
  cada uno de los 12 artistas incluye referencias de temas/sets de YouTube, tempo real, tónica,
  esqueletos A/B con símbolos extendidos (`_` ligadura multi-paso y `r` ratchet de fusa 1/32),
  motivos deterministas (`motif_a` / `motif_b`), swing, gates diferenciados y `kick_style`.
- **Motor rítmico centralizado en `midi_core.py`**: `validate_rhythm_signature()`,
  `render_skeleton_bar()`, `build_artist_rhythm_events()`, `build_artist_kick_notes()`,
  `ARTIST_FILLS`, `imprint_artist_rhythm()` y `gate_mask()`.
- **Firmas dedicadas de `Acid_Kick` por artista (`kick_a`, `kick_b`, `kick_phrase`, `kick_gate`)**:
  cada artista tiene ahora su propio esqueleto de bombo y rumble en `midi_core.py` y en
  `acid_kick_pattern.py` (`--artist <clave|all>`, `--report`), pasando de compartir el mismo
  4x4 genérico a 12 patrones de bombo únicos (de 16 golpes con sub-boom largo `232t` en Boston 168
  a 64–69 golpes con ratchets 1/32 y psy-gallop en 999999999 y Sara Landry).
- **Impresión rítmica automática en kits de artista (`KitNamer` + `add_notes_to_track`)**:
  al generar un kit para un artista, las pistas compañeras (`01_GiveMeAcid`, `02_Rolling_303`,
  `03_Aggressive`, `04_Blade`, `05_Acid_Kick`, `06_Acid_HiHat`, `07_Rush`) adoptan variaciones
  estructurales alineadas al pulso del esqueleto de ese artista, conservando su paleta de alturas.

### Cambiado

- Turnarounds de artista acotados al último tiempo (pasos 12..15) del compás 4 para preservar
  el 75 % del compás final con la firma propia del artista.
- `generate_all.py` y `gui_generator.py` adoptan automáticamente el BPM, la tónica y el
  `kick_style` del artista seleccionado cuando no se fuerzan manualmente.

### Corregido

- **`onset_mask()` y `accent_mask()`**: se reemplazó `round(tick / ticks_per_step)` por
  división entera con tolerancia (`(tick + 15) // ticks_per_step`) para que las fusas (`+60`
  ticks) y el swing no se redondeen al paso siguiente ni envuelvan el paso `63.5` al `0`.
- **Solapes de mismo pitch en `acid_kick_pattern.py` y `add_notes_to_track()`**:
  `resolve_same_pitch_overlaps()` se aplica ahora a todas las pistas (incluido el bombo).

### Verificado

- Similitud rítmica entre los 12 artistas (`BassAcid_Artists.py --report`): máxima
  **0.714 → 0.491**, media **0.424 → 0.274**, **0 pares idénticos**, notas por clip de
  **12 a 54**, y duración media de gate de **25 a 427 ticks**.
- Similitud de pistas compañeras (`01_GiveMeAcid`) entre kits de distintos artistas
  (`DaxJ`, `999999999`, `SaraLandry`, `Boston168`): **0.197 – 0.394** (antes ~0.95).

---

## [Sin publicar] - 2026-11-03 (firmas rítmicas por artista)

Los patrones de artista se parecían demasiado entre sí. La causa no era la tonalidad:
tres estilos compartían motor y densidad al 100 %, así que sus ataques eran idénticos y
solo cambiaba la raíz.

Medido sobre el loop de 4 compases, antes del cambio: **3 pares con el mismo ritmo**
(Jaccard de ataques 1.000) y similitud combinada máxima 0.961, media 0.619.

### Añadido

- **Firma rítmica por artista** en `BassAcid_Artists.py`: dos compases de 16 pasos con
  símbolos (`X` acento, `x` nota, `g` fantasma, `s` slide, `.` silencio), orden de frase
  de 4 compases (`ABAB`, `AABB`, `ABBA`, `AAAB`), gates de articulación, contorno de
  alturas, probabilidad de salto de octava, swing y sesgo hacia la tónica.
- **Un solo renderizador** guiado por la firma, en lugar de siete motores con lógica
  duplicada. Los motores anteriores (`driving_dark`, `rolling_acid`, `schranz_stab`...)
  desaparecen; el redoble final pasa a ser un «fill» por familia de sonido.
- **`validate_signature()`**, ejecutada al importar el módulo: rechaza firmas de
  longitud distinta de 16, símbolos desconocidos, frases que no sean 4 compases A/B y
  gates no positivos.
- **`--report`** en `BassAcid_Artists.py`: matriz de similitud rítmica entre los 12
  estilos, con rejilla de ataques, máxima, media y aviso si dos estilos coinciden.
- En `midi_core.py`, utilidades de análisis reutilizables: `onset_mask()`,
  `accent_mask()`, `jaccard()`, `rhythm_similarity()`, `rhythm_report()` y
  `format_onset_grid()`.

### Cambiado

- Los 12 estilos suenan y se leen distinto: densidad de 0.34 a 1.00 en 10 niveles,
  acentos entre 8 y 36 por clip, frases de 1 a 4 compases.
- La semilla altera alturas y velocidades, pero **no** los ataques: la identidad rítmica
  de cada artista es estable entre tomas.

### Corregido

- **Redobles superpuestos**: el fill del último compás se añadía encima del esqueleto,
  dejando dos notas en el mismo tick peleando por el mismo Note-Off. Ahora el compás
  final reserva su segunda mitad para el redoble.
- **`_fill_linear` duplicaba medio compás** al re-renderizar el esqueleto ya escrito.
- Dos firmas tenían un paso de menos: lo detectó el validador al importar, no un test
  manual.

### Verificado

- Similitud combinada: máxima **0.961 → 0.714**, media **0.619 → 0.424**.
- Pares con el mismo ritmo: **3 → 0**. Firmas únicas: 12 de 12.
- Los 12 clips parseados: SMF 0 / 1 pista / 480 PPQ, sin solapes de mismo pitch, sin
  notas sin cerrar y **sin notas duplicadas** en el mismo tick.
- Validación negativa: rechaza firma corta, símbolo inválido, frase inválida, firma sin
  notas y gate cero.
- Kit completo y GUI siguen funcionando; sets de Dax J y 999999999 regenerados en el
  mismo minuto sin colisión de nombres.

---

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
