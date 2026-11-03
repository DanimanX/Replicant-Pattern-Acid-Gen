# Changelog

Todos los cambios relevantes de este proyecto. Formato basado en
[Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [Sin publicar] - 2026-11-03

Entrega centrada en ampliar el catálogo de estilos (artistas de acid y hard techno) y en
corregir defectos del motor MIDI que afectaban a los slides 303.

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
