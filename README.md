# Bitwig Studio — Generador de Secuencias MIDI Acid Techno

Scripts que generan clips `.mid` de bajo ácido, bombo y hi-hats para **Bitwig Studio** (SMF formato 0, 480 PPQ). Tempos y tónicas son configurables; cada estilo de artista trae los suyos por defecto.

Cada script escribe el clip en dos sitios:

1. **`output/`** (local).
2. **Biblioteca de Bitwig** (`.../Library/Clips/Acid_Sequences/`), visible al instante en el navegador lateral (*Clips* → *Acid_Sequences*).

El nombre sigue el formato `YYYYMMDDHHMM_<nombre>.mid`: **un archivo por script**. Si repites dentro del mismo minuto, se sobrescribe.

---

## Scripts

| Script | Genera |
|---|---|
| [`BassAcid_GiveMeAcid.py`](BassAcid_GiveMeAcid.py) | **Give Me Acid (Marie Vaunt & A\*S\*Y\*S @ 135 BPM)**: Peak-Time / Driving Acid Techno. 4 variaciones (`driving_lead`, `call_response`, `squelch_roller`, `climax_drop`), slides 303 legato, afinación en Si♭ (Bb2/46) y acentos con filtro abierto. |
| [`BassAcid.py`](BassAcid.py) | **Rolling 303** clásico: pentatónica menor en Re, huecos en el beat para el kick, acentos y slides. Fill en el compás 4. |
| [`BassAcid_Aggressive.py`](BassAcid_Aggressive.py) | **Hard Acid (Marie Vaunt / Verknipt)**: frigio y tritono, acentos extremos, screams de doble octava (+24) y fill ametralladora. |
| [`BassAcid_Blade.py`](BassAcid_Blade.py) | **Blade (16 notas)**: un compás con 16 semicorcheas sin huecos, al estilo del acid techno de *Blade* (1998) / New Order – "Confusion" (Pump Panel Reconstruction Mix). Acentos en los 4 pulsos, stabs de octava y quinta con slide, espiral ascendente final. |
| [`BassAcid_Rush.py`](BassAcid_Rush.py) | **KI/KI @ Elementenstraat**: 4 variaciones (`rolling`, `melodic_hook`, `octave_screamer`, `climax_drop`), galopes de 16ths y rebotes de octava. |
| [`BassAcid_Artists.py`](BassAcid_Artists.py) | **12 estilos de artistas Acid / Hard**: Dax J, Chris Liebing, 999999999, Sara Landry, I Hate Models, Amelie Lens, Charlotte de Witte, Boston 168, Reinier Zonneveld, T78, Hardfloor y Klangkuenstler. Cada estilo trae BPM y tónica sugeridos y un motor rítmico propio. |
| [`acid_kick_pattern.py`](acid_kick_pattern.py) | **Kick Hard Techno** de 4 compases: fraseo evolutivo, humanización, ghost/rumble y 6 estilos (ver abajo). |
| [`acid_hat_pattern.py`](acid_hat_pattern.py) | **Hi-Hats Rave**: offbeats abiertos, galope de semicorcheas con swing y redobles en compases 2 y 4. |
| [`generate_all.py`](generate_all.py) | **Generador maestro**: el kit completo de 8 clips de una sola vez (hasta 19 con `--artist-style all`). |
| [`gui_generator.py`](gui_generator.py) | **GUI (tkinter)**: selector de estilo de bajo, selector de artista Acid/Hard con auto-ajuste de BPM/tónica, botones por patrón, kit completo y carpeta de Clips. |

---

## Diagrama de flujo

Cómo se elige una ruta de generación y qué ocurre desde que lanzas un script hasta que el
clip suena en Bitwig:

```mermaid
flowchart TD
    start(["Ejecutas el generador"]) --> pick{"¿Qué quieres generar?"}

    pick -->|"Un patrón"| single["Script individual<br/>BassAcid*.py<br/>kick · hats"]
    pick -->|"El kit completo"| kit["generate_all.py"]
    pick -->|"Con ratón"| gui["gui_generator.py"]

    single --> artist{"¿Bajo de artista?"}
    artist -->|"Sí"| artists["BassAcid_Artists.py<br/>12 estilos"]
    artist -->|"No"| params
    artists --> params
    kit --> params
    gui --> params

    params["Parámetros<br/>--bpm · --root<br/>--bars · --seed"]

    params --> grid["Rejilla de 16 semicorcheas<br/>nota · acento · slide · gate"]
    grid --> engine["Motor rítmico<br/>driving_dark · rolling_acid<br/>staccato_machine<br/>schranz_stab"]

    engine --> overlap["resolve_same_pitch_overlaps()<br/>acorta slides solapados"]
    overlap --> writer["midi_core escribe<br/>SMF 0 · 480 PPQ"]

    writer --> local[("output/ local")]
    writer --> library[("Biblioteca de Bitwig<br/>Clips/Acid_Sequences")]

    local --> drag["Arrastrar el .mid<br/>a una pista"]
    library --> drag
    drag --> synth["Sintetizador 303<br/>ABL3 · Phoscyon · Acid V"]
    synth --> sound(["Suena el patrón"])
```

**Arquitectura del código** (qué módulo llama a cuál):

```mermaid
flowchart LR
    subgraph entrada["Puntos de entrada"]
        direction TB
        cli["Scripts CLI"]
        master["generate_all.py"]
        app["gui_generator.py"]
    end

    subgraph motores["Generadores de patrón"]
        direction TB
        bajos["Bajos 303<br/>BassAcid · Rush<br/>GiveMeAcid<br/>Artists · Blade<br/>+ Aggressive"]
        ritmo["Ritmo<br/>acid_kick_pattern<br/>acid_hat_pattern"]
    end

    core["midi_core.py<br/>MidiSequence · MidiTrack<br/>resolve_same_pitch_overlaps"]

    cli --> motores
    master --> motores
    app --> motores
    bajos --> core
    ritmo --> core
    core --> out[(".mid local +<br/>biblioteca Bitwig")]
```

**Rutas de decisión rápidas:**

- ¿Una sola idea? → script individual con `--style`, `--bpm`, `--root` y `--seed`.
- ¿Buscas el sonido de un artista? → `BassAcid_Artists.py --style <clave>` (o `--list`).
- ¿Sesión completa para improvisar? → `generate_all.py` (añade `--artist-style all` para 19 clips).
- ¿Prefieres no tocar la terminal? → `gui_generator.py`.

---

## Uso

**GUI (recomendado)**

```bash
python3 gui_generator.py
```

**Kit completo**

```bash
python3 generate_all.py
python3 generate_all.py --bpm 155 --root 50 --kick-style stutter --variations 3
python3 generate_all.py --artist-style all --bpm 150 --root 45   # añade los 12 artistas
python3 generate_all.py --no-artist                              # solo el kit base de 7 clips
```

**Patrones individuales**

```bash
python3 BassAcid_GiveMeAcid.py --style all --root Bb2 --bpm 135   # pack de 4 variaciones Give Me Acid
python3 BassAcid.py --bpm 155 --root 50
python3 BassAcid_Aggressive.py --bpm 155 --root 50
python3 BassAcid_Blade.py --bpm 155 --root 50
python3 BassAcid_Rush.py --style all --root F3 --bpm 153    # pack de 4 variaciones
python3 BassAcid_Artists.py --list                          # catálogo de artistas
python3 BassAcid_Artists.py --style dax_j                   # 145 BPM, C3
python3 BassAcid_Artists.py --style 999999999 --root G2 --bpm 150
python3 BassAcid_Artists.py --style all                     # pack de 12 estilos
python3 acid_kick_pattern.py --style hybrid --bars 4 --bpm 155
python3 acid_hat_pattern.py --bpm 155 --note 42             # 42 = F#1 closed hat
```

### Estilos de artistas (`BassAcid_Artists.py`)

Patrones **originales inspirados en la escuela** de cada artista, no transcripciones. Cada estilo
usa su propio BPM y tónica por defecto; `--bpm` y `--root` los sobrescriben.

| Clave | Artista | Sonido | BPM | Raíz |
|---|---|---|---|---|
| `dax_j` | Dax J | Dark driving acid, frigio/tritono y stabs secos | 145 | C3 (48) |
| `chris_liebing` | Chris Liebing | Driving acid techno, 16ths incansables | 138 | A2 (45) |
| `999999999` | 999999999 | Hard acid staccato con ráfagas de fusas | 150 | G2 (43) |
| `sara_landry` | Sara Landry | Hard techno acid corto y agresivo | 152 | A2 (45) |
| `i_hate_models` | I Hate Models | Acid industrial melódico, slides largos | 145 | E2 (40) |
| `amelie_lens` | Amelie Lens | Peak-time: 4x4, contratiempos y build | 140 | A2 (45) |
| `charlotte_de_witte` | Charlotte de Witte | Rolling hipnótico de motivo repetido | 138 | G2 (43) |
| `boston_168` | Boston 168 | Acid modular lento, notas largas | 135 | D3 (50) |
| `reinier_zonneveld` | Reinier Zonneveld | Rolling filth sin respiro | 148 | G2 (43) |
| `t78` | T78 | Rolling 303 clásico con tritono | 140 | Bb2 (46) |
| `hardfloor` | Hardfloor | Old-school acid, slides largos | 140 | C3 (48) |
| `klangkuenstler` | Klangkuenstler | Schranz/hard techno: stabs y stutter | 150 | F#2 (42) |

Motores rítmicos disponibles: `driving_dark`, `staccato_machine`, `industrial_melodic`,
`hypnotic_drive`, `peak_time`, `rolling_acid` y `schranz_stab`.

En el pack independiente (`--style all`) cada artista usa su BPM/tónica. Dentro de
`generate_all.py`, el `--bpm` y `--root` globales mandan sobre todos los estilos del kit.

### Estilos de kick (`--kick-style` en el kit / `--style` individual)

- `hybrid` *(default)* — evolución de 4 compases: base, síncopa, tensión máxima y redoble en fusas.
- `rolling` — sub-kick continuo en semicorcheas (rolling bassline).
- `syncopated` — bombos dobles en contratiempos con cross-accents.
- `stutter` — ráfagas de fusas (estilo Verknipt / Klangkuenstler).
- `offbeat_push` — bombos en las corcheas a contratiempo.
- `predrop_break` — compases 1-3 a tope y silencio en los 2 últimos tiempos del compás 4.

---

## Raíz y nomenclatura de notas

`--root` (y `--note`) acepta número MIDI o nombre de nota, con **C4 = 60** (Do central): `50` = `D3` = `D-3`.

La raíz por defecto es **MIDI 50 = D3**, afinada con el kick en Re.

---

## Carpeta de Clips (multiplataforma)

Se resuelve por SO desde [`bitwig_config.json`](bitwig_config.json), sin conflictos al sincronizar entre máquinas:

| SO | Ruta por defecto |
|---|---|
| macOS | `~/Documents/Bitwig Studio/Library/Clips/Acid_Sequences/` |
| Linux | `~/Bitwig Studio/Library/Clips/Acid_Sequences/` (o `~/Documents/...` si existe) |
| Windows | `~/Documents/Bitwig Studio/Library/Clips/Acid_Sequences/` |

Para cambiarla: botón **"Cambiar…"** en la GUI, `python3 generate_all.py --configure`, o `--clips-dir "/ruta"`.

---

## Cómo usar los clips en Bitwig

1. Navegador lateral → **Clips / My Library** → **Acid_Sequences**.
2. Arrastra el `.mid` a una pista de instrumento (*Arranger* o *Clip Launcher*).

> **Slides y acentos 303**
> - **Slides**: se codifican como solapamiento *legato* (>100% del paso). En sintes como ABL3, Phoscyon 2, Arturia Acid V, Roland TB-303 o Polymer (mono + Glide) activan el portamento.
> - **Acentos**: por velocidad MIDI (p. ej. 127 acento, ~80-100 normal, ~54-76 fantasma, según el patrón).

---

## Notas técnicas

- **Dependencias**: solo la librería estándar de Python 3 ([`midi_core.py`](midi_core.py) no importa nada externo); la GUI necesita `tkinter`.
- **Salida MIDI**: SMF formato 0, una pista, 480 PPQ, canal 1 (índice 0).
- **Config perezosa**: importar `midi_core` no lee ni escribe `bitwig_config.json`; la ruta se resuelve al usarla.
- **Aleatoriedad**: los scripts de bajo (`BassAcid.py`, `BassAcid_Aggressive.py`, `BassAcid_Blade.py`, `BassAcid_Rush.py`, `BassAcid_GiveMeAcid.py`, `BassAcid_Artists.py`) generan una variación distinta en cada ejecución. Usa `--seed <n>` para reproducir una toma concreta (en `BassAcid_Artists.py`, el pack `--style all` deriva una semilla por estilo).
- **Solapes de mismo pitch**: todos los generadores pasan por `resolve_same_pitch_overlaps()` de [`midi_core.py`](midi_core.py). Un gate de slide 303 (> 1.0) ya no puede hacer que el Note-Off de una nota silencie la siguiente del mismo tono.
- **Duración de notas**: `MidiTrack.add_note()` fuerza duración mínima de 1 tick; la humanización nunca desplaza una nota por debajo del tick 0.

---

## Cambios recientes

El detalle completo está en [`CHANGELOG.md`](CHANGELOG.md). Resumen de la última entrega:

- **Nuevo** [`BassAcid_Artists.py`](BassAcid_Artists.py): 12 estilos inspirados en Dax J, Chris Liebing,
  999999999, Sara Landry, I Hate Models, Amelie Lens, Charlotte de Witte, Boston 168,
  Reinier Zonneveld, T78, Hardfloor y Klangkuenstler, con 7 motores rítmicos.
- **Integrado** en `generate_all.py` (`--artist-style`) y en la GUI (selector con auto-ajuste de BPM/tónica).
- **Corregido** el solape de slides 303 del mismo pitch, que silenciaba la nota siguiente.
- **Corregido** el solape de hi-hats entre rolling y redobles.
- **Añadido** `midi_to_note_name()` y raíces por nombre en la GUI (`Bb2`, `F#2`).
