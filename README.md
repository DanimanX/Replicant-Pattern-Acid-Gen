# Replicant Pattern Acid Gen

![Replicant Pattern Acid Gen demo](docs/demo.gif)

Acid Techno MIDI pattern generator (acid bass, kick, hi-hats, pads and leads) for **Bitwig Studio** and **REAPER** (SMF format 0, 480 PPQ). Tempo and root note are configurable; each artist style ships with its own defaults.

Every script writes the clip to:

1. **`output/`** (local, with `output/<Artist>/` subfolders for artist kits and patterns).
2. The `Acid_Sequences` folder of **each active DAW** (both by default), with `Acid_Sequences/<Artist>/` subfolders.

The file name depends on how you generate:

- **Individual scripts**: `YYYYMMDDHHMM_<name>.mid`. One file per script; running again within the same minute overwrites it (handy to redo a take).
- **Kits (`generate_all.py` and GUI)**: `YYYYMMDDHHMM_<Set>_<NN>_<name>.mid`. The `<Set>` tag and the `<NN>` sequence number mean two kits made in the same minute **never share a file**. By default each kit has 10 tracks: bass, artist-specific kick, hats, rush, artist pattern, a ReplicantWave pad and a ReplicantWave lead (with its 64-step `.txt` sequencer snippet).

## Quick start

```bash
git clone https://github.com/DanimanX/Replicant-Pattern-Acid-Gen.git
cd Replicant-Pattern-Acid-Gen
python3 gui_generator.py                          # desktop app
python3 generate_all.py --artist-style dax_j      # or from the terminal
```

Only the Python 3 standard library is required (the GUI needs `tkinter`).

---

## Scripts

| Script | Generates |
|---|---|
| [`BassAcid_GiveMeAcid.py`](BassAcid_GiveMeAcid.py) | **Give Me Acid (Marie Vaunt & A\*S\*Y\*S @ 135 BPM)**: peak-time / driving acid techno. 4 variations (`driving_lead`, `call_response`, `squelch_roller`, `climax_drop`), legato 303 slides, tuned to B♭ (Bb2/46) with open-filter accents. |
| [`BassAcid.py`](BassAcid.py) | Classic **Rolling 303**: D minor pentatonic, gaps on the beat for the kick, accents and slides. Fill on bar 4. |
| [`BassAcid_Aggressive.py`](BassAcid_Aggressive.py) | **Hard Acid (Marie Vaunt / Verknipt)**: phrygian and tritone, extreme accents, double-octave screams (+24) and a machine-gun fill. |
| [`BassAcid_Blade.py`](BassAcid_Blade.py) | **Blade (16 notes)**: one bar of 16 sixteenths with no gaps, in the acid techno style of *Blade* (1998) / New Order – "Confusion" (Pump Panel Reconstruction Mix). Accents on the 4 beats, slid octave and fifth stabs, rising spiral at the end. |
| [`BassAcid_Rush.py`](BassAcid_Rush.py) | **KI/KI @ Elementenstraat**: 4 variations (`rolling`, `melodic_hook`, `octave_screamer`, `climax_drop`), 16th gallops and octave bounces. |
| [`BassAcid_Artists.py`](BassAcid_Artists.py) | **12 Acid / Hard artist styles**: Dax J, Chris Liebing, 999999999, Sara Landry, I Hate Models, Amelie Lens, Charlotte de Witte, Boston 168, Reinier Zonneveld, T78, Hardfloor and Klangkuenstler. Each has a suggested BPM and root and its own rhythm engine. |
| [`pad_pattern.py`](pad_pattern.py) | **ReplicantWave pads**: 7 sustained chord textures (`matrix_dark`, `synthetic_tears`, `neon_rain`, `corpo_cathedral`, `cryo_sleep`, `ghost_choir`, `braindance_memory`) with voicings, extensions and an inner voice. |
| [`lead_pattern.py`](lead_pattern.py) | **ReplicantWave leads**: 8 mono lines (`neon_blade`, `sync_screamer`, `razor_lead`, `laser_katana`, `neon_samurai`, `combat_lead`, `void_screamer`, `extra_terra`) with slides, and export to the internal 64-step sequencer. |
| [`acid_kick_pattern.py`](acid_kick_pattern.py) | 4-bar **Hard Techno kick**: evolving phrasing, humanization, ghost/rumble and 6 styles (see below). |
| [`acid_hat_pattern.py`](acid_hat_pattern.py) | **Rave hi-hats**: open offbeats, swung sixteenth gallop and rolls on bars 2 and 4. |
| [`generate_all.py`](generate_all.py) | **Master generator**: the full 10-track kit, organized in one folder per artist. |
| [`gui_generator.py`](gui_generator.py) | **GUI (tkinter)**: bass style, artist, pad and lead selectors that set BPM and key, a button per pattern, full kit, and DAW and folder selection. |

---

## Flow

From launching a script to hearing the clip in Bitwig or REAPER:

```mermaid
flowchart TD
    start(["Run the generator"]) --> pick{"What do you want?"}

    pick -->|"One pattern"| single["Individual script<br/>BassAcid*.py<br/>kick · hats"]
    pick -->|"The full kit"| kit["generate_all.py"]
    pick -->|"With the mouse"| gui["gui_generator.py"]

    single --> artist{"Artist bass?"}
    artist -->|"Yes"| artists["BassAcid_Artists.py<br/>12 styles"]
    artist -->|"No"| params
    artists --> params
    kit --> params
    gui --> params

    params["Parameters<br/>--bpm · --root<br/>--bars · --seed"]

    params --> grid["16-step grid<br/>note · accent · slide · gate"]
    grid --> engine["Artist rhythm signature<br/>skeleton A / B<br/>phrase · accents · gate"]

    engine --> overlap["resolve_same_pitch_overlaps()<br/>shortens overlapping slides"]
    overlap --> writer["midi_core writes<br/>SMF 0 · 480 PPQ"]

    writer --> local[("local output/")]
    writer --> library[("Bitwig and REAPER<br/>Acid_Sequences")]

    local --> drag["Drag the .mid<br/>onto a track"]
    library --> drag
    drag --> synth["303 synth<br/>ABL3 · Phoscyon · Acid V"]
    synth --> sound(["The pattern plays"])
```

**Code architecture** (which module calls which):

```mermaid
flowchart LR
    subgraph entry["Entry points"]
        direction TB
        cli["CLI scripts"]
        master["generate_all.py"]
        app["gui_generator.py"]
    end

    subgraph engines["Pattern generators"]
        direction TB
        bass["303 bass<br/>BassAcid · Rush<br/>GiveMeAcid<br/>Artists · Blade<br/>+ Aggressive"]
        rhythm["Rhythm<br/>acid_kick_pattern<br/>acid_hat_pattern"]
        synth["ReplicantWave<br/>pad_pattern<br/>lead_pattern"]
    end

    core["midi_core.py<br/>MidiSequence · MidiTrack<br/>resolve_same_pitch_overlaps"]

    cli --> engines
    master --> engines
    app --> engines
    bass --> core
    rhythm --> core
    synth --> core
    synth --> seq["64-step export<br/>(Rust snippet)"]
    core --> out[("local .mid +<br/>Bitwig and REAPER")]
```

**Quick decisions:**

- Just one idea? → an individual script with `--style`, `--bpm`, `--root` and `--seed`.
- After an artist's sound? → `BassAcid_Artists.py --style <key>` (or `--list`).
- A whole session to jam with? → `generate_all.py` (add `--artist-style all` for one kit per artist).
- Rather skip the terminal? → `gui_generator.py`.

---

## Usage

**GUI (recommended)**

```bash
python3 gui_generator.py
```

**Full kit**

```bash
python3 generate_all.py
python3 generate_all.py --bpm 155 --root 50 --kick-style stutter --variations 3
python3 generate_all.py --daw reaper                # REAPER only (bitwig | reaper | both)
python3 generate_all.py --artist-style all --bpm 150 --root 45   # one kit per artist
python3 generate_all.py --pad-style all --lead-style all          # 7 pads + 8 leads
python3 generate_all.py --pad-style matrix_dark --lead-style sync_screamer
python3 generate_all.py --no-artist                              # base kit without the artist pattern
python3 generate_all.py --artist-style dax_j --set-name DaxJ_145  # custom set tag
```

**Individual patterns**

```bash
python3 BassAcid_GiveMeAcid.py --style all --root Bb2 --bpm 135   # 4 Give Me Acid variations
python3 BassAcid.py --bpm 155 --root 50
python3 BassAcid_Aggressive.py --bpm 155 --root 50
python3 BassAcid_Blade.py --bpm 155 --root 50
python3 BassAcid_Rush.py --style all --root F3 --bpm 153    # 4 variations
python3 BassAcid_Artists.py --list                          # artist catalog
python3 BassAcid_Artists.py --style dax_j
python3 BassAcid_Artists.py --style 999999999 --root G2 --bpm 150
python3 BassAcid_Artists.py --style all                     # 12 styles
python3 acid_kick_pattern.py --style hybrid --bars 4 --bpm 155
python3 acid_hat_pattern.py --bpm 155 --note 42             # 42 = F#1 closed hat
python3 pad_pattern.py --list                               # pad catalog
python3 pad_pattern.py --style cryo_sleep --bars 8
python3 pad_pattern.py --style all                          # 7 pads
python3 lead_pattern.py --list                              # lead catalog
python3 lead_pattern.py --style sync_screamer --replicantwave
python3 lead_pattern.py --style all                         # 8 leads
```

### Artist styles (`BassAcid_Artists.py` / `midi_core.py`)

Rhythm profiles **researched on YouTube** from key tracks and live sets of each artist, kept in
`ARTIST_RHYTHM_PROFILES` in [`midi_core.py`](midi_core.py). What sets styles apart is **not the
root note**: each has its own rhythmic subdivision (where it hits, which steps it leaves to the
kick, multi-step ties `_`, 1/32 ratchets `r`, gate length, swing and 4-bar phrase). When you
generate a full kit for an artist (`generate_all.py --artist-style <key>` or from the GUI),
`midi_core.py` also stamps complementary variants of that rhythm on the other tracks of the kit
(`01..07`), so two artist sets never share a pattern with only the root changed.

| Key | Artist | Bass bar A | Kick bar A | Phrase | BPM | Root | YouTube reference |
|---|---|---|---|---|---|---|---|
| `dax_j` | Dax J | `X·xX·xX·xX·xX·s·` | `X··gX·g·X··gX·gx` | ABAB | 144 | C3 (48) | *Speedball* / *Universal Future* (Monnom Black) |
| `chris_liebing` | Chris Liebing | `·X··x·X··x·X··x·` | `X···X··gX···X··x` | ABAB | 133 | A2 (45) | *Aufbau* / CLR Modular & Maschine Hybrid Live |
| `999999999` | 999999999 | `Xr·x··r·X·r··x·r` | `Xr·xX··rXr·xX··r` | AABB | 148 | G2 (43) | *300000003* / *000000005* / Awakenings Hardware Live |
| `sara_landry` | Sara Landry | `·gxX·gxX·gxX·gxX` | `XggxXggxXggxXggx` | ABBA | 152 | A2 (45) | *Legacy* / *Peer Pressure* (Hekate / Verknipt) |
| `i_hate_models` | I Hate Models | `X_·x_·s___·X_·x_` | `X_··X_··X·X_·x··` | ABAB | 144 | E2 (40) | *Daydream* / *Werewolf Disco Club* |
| `amelie_lens` | Amelie Lens | `··X···X···X···X·` | `X·g·X·g·X·g·X·g·` | AABB | 138 | A2 (45) | *Exhale* / *Higher* (Lenske) |
| `charlotte_de_witte` | Charlotte de Witte | `Xx···xx·Xx··xx··` | `X_g·X_··X_g·X_··` | ABAB | 138 | G2 (43) | *Overdrive* / *Doppler* / *Sgadi Li Mi* (KNTXT) |
| `boston_168` | Boston 168 | `X___···s___···x_` | `X__···g·X__····g` | ABBB | 126 | E2 (40) | *Oblivion* (Odd Even, 126 BPM, E Minor) |
| `reinier_zonneveld` | Reinier Zonneveld | `xX·xxX·xxX·xxX·x` | `Xx··Xx··Xx··Xx·g` | AABB | 146 | G2 (43) | *Hard Gaan* / *Acid Octopus* (Filth on Acid) |
| `t78` | T78 | `Xxx·x·······X·s·` | `X··xX···X·····x·` | ABAB | 132 | A2 (45) | *Acid Lick* / *Megator* (Autektone) |
| `hardfloor` | Hardfloor | `x·s_x·x·s_x·xXs·` | `X··X··x·X·x·X···` | AAAB | 136 | F#2 (42) | *Acperience 1* (Harthouse 1992) |
| `klangkuenstler` | Klangkuenstler | `··x·r··X·r·X··r·` | `X··r··x·X··r·x·r` | ABAB | 150 | F#2 (42) | *Weltschmerz* / *Deine Angst* (Outworld) |

Signature symbols: `X` accent, `x` normal note, `g` ghost, `s` slide (accent + legato),
`_` tie (extends the previous note by one sixteenth), `r` 1/32 ratchet (double hit within the
step) and `·` rest. Each artist has **two bars** (A and B), deterministic melodic motifs
(`motif_a` / `motif_b`) and a phrase order (`ABAB`, `AABB`, `ABBA`, `AAAB`, `ABBB`), plus its
own turnaround on the last beat of bar 4.

**One engine in `midi_core.py`.** All 12 styles and the kit rhythm adaptation go through
`render_skeleton_bar()`, `build_artist_rhythm_events()` and `imprint_artist_rhythm()`.
Signatures are validated on import with `validate_rhythm_signature()`.

**Check that they differ.** `--report` measures rhythm similarity between the 12 styles over the
4-bar loop (1/16 and 1/32 onsets, accents and subdivision/gate):

```bash
python3 BassAcid_Artists.py --report
```

```
  Max similarity: 0.491 | Mean: 0.274
  No two styles share the same rhythm.
  Unique rhythm signatures: 12 of 12 styles
  Catalog density: 0.19 - 0.75 (10 distinct levels)
```

The seed changes secondary variations and micro-timing, **not** the onsets: each artist's
rhythmic identity is stable between takes (`--seed` reproduces a specific one).

With `--style all`, and with `generate_all.py --artist-style <key>` without forcing
`--bpm`/`--root`, each artist uses its own BPM, key and kick style.

### ReplicantWave pads and leads

Both generators target the synth in `PROCESOS/ReplicantWave` (16 voices, presets in
`src/presets/factory.rs`). Each style names the preset it goes best with.

**Pads** (`pad_pattern.py`): 8-bar sustained chords, gate 1.0 (legato), optional crescendo and
an inner voice that enters mid-bar.

| Key | Preset | Voicing | BPM | Root |
|---|---|---|---|---|
| `matrix_dark` | Arasaka Matrix Pad | wide | 90 | C3 (48) |
| `synthetic_tears` | Synthetic Tears Pad | close | 76 | A2 (45) |
| `neon_rain` | Neon Rain Pad | stacked | 84 | D3 (50) |
| `corpo_cathedral` | Corpo Cathedral | open_fifths | 60 | E3 (52) |
| `cryo_sleep` | Cryo Sleep Pad | bass_octave | 66 | G2 (43) |
| `ghost_choir` | Ghost Protocol Choir | stacked | 72 | F3 (53) |
| `braindance_memory` | Braindance Memory | wide | 80 | Bb2 (46) |

Voicings: `close` (root + octave), `wide` (bass + the rest an octave up), `stacked` (choral),
`open_fifths` (no third), `bass_octave` (with sub). All voices are diatonic to natural minor:
the inner voice is left out on bars where it would clash.

**Leads** (`lead_pattern.py`): 4-bar mono line with slides (gate > 1.0) and velocity accents.

| Key | Preset | BPM | Root |
|---|---|---|---|
| `neon_blade` | Neon Blade 2049 | 100 | C4 (60) |
| `sync_screamer` | Overclocked Sync Screamer | 140 | A3 (57) |
| `razor_lead` | Nightside Razor Lead | 128 | G3 (55) |
| `laser_katana` | Laser Katana | 150 | C4 (60) |
| `neon_samurai` | Neon Samurai Lead | 104 | D4 (62) |
| `combat_lead` | Cyberpunk 2077 Combat Lead | 132 | C4 (60) |
| `void_screamer` | Void Screamer Lead | 96 | A3 (57) |
| `extra_terra` | Extra Terra Cyber Lead | 128 | C4 (60) |

**Internal sequencer export.** With `--replicantwave` the lead is translated to the synth's 64
steps and written as a Rust snippet ready to paste into `src/presets/factory.rs`:

```bash
python3 lead_pattern.py --style sync_screamer --replicantwave
# -> output/...._Lead_ReplicantWave_Sync_screamer_ReplicantWaveSeq.txt
```

```rust
// Overclocked Sync Screamer - exported by lead_pattern.py (Replicant Pattern Acid Gen)
// seq_length = 16, seq_rate = 3 (1/16), seq_swing = 0.0
let seq = create_default_steps(&[
    (  0, 104, true , false, false),
    ( 12, 127, true , true , true ),
    ...
]);
```

The sequencer is monophonic and each step is an offset of −24..+24 semitones, so the export
quantizes to sixteenths (or 32nds if the motif uses them), collapses simultaneous notes and
warns about clipping. Pads are not exported: they are chords and the sequencer plays one note
per step, so use them as MIDI clips on the Pad presets.

---

### Kick styles (`--kick-style` in the kit / `--style` standalone)

- `hybrid` *(default)*: 4-bar evolution with base, syncopation, peak tension and a 32nd roll.
- `rolling`: continuous sixteenth sub-kick (rolling bassline).
- `syncopated`: double kicks on offbeats with cross-accents.
- `stutter`: 32nd bursts (Verknipt / Klangkuenstler style).
- `offbeat_push`: kicks on the offbeat eighths.
- `predrop_break`: bars 1-3 at full power and silence on the last 2 beats of bar 4.

---

### File names and sets

Individual scripts use `YYYYMMDDHHMM_<name>.mid`. **Kits** add a set tag and a sequence number:

```
202611031607_DaxJ_01_BassAcid_GiveMeAcid_Driving_lead.mid
202611031607_DaxJ_02_BassAcid_Rolling_303.mid
...
202611031607_DaxJ_08_BassAcid_Artist_DaxJ.mid
202611031607_999999999_01_BassAcid_GiveMeAcid_Driving_lead.mid   # another artist, same minute
202611031607_DaxJ_09_BassAcid_GiveMeAcid_Driving_lead.mid        # same set again: next block
```

The tag comes from the artist (`--artist-style dax_j` → `DaxJ`) and can be forced with
`--set-name`. The number belongs to the **set**, not the file: a contiguous block is reserved on
the fly and any index already taken is skipped, so:

- two artists can generate in the same minute without overwriting each other;
- repeating a set in the same minute opens a new block instead of overwriting;
- if all 99 numbers for that minute and tag are used up, the generator **fails with an explicit
  error** instead of reusing names.

---

## Root and note names

`--root` (and `--note`) accepts a MIDI number or a note name, with **C4 = 60** (middle C): `50` = `D3` = `D-3`.

The default root is **MIDI 50 = D3**, tuned to a kick in D.

---

## DAWs and folders (cross-platform)

Resolved per DAW and OS from [`daw_config.json`](daw_config.json):

| DAW | macOS / Windows | Linux |
|---|---|---|
| Bitwig Studio | `~/Documents/Bitwig Studio/Library/Clips/Acid_Sequences/` | `~/Bitwig Studio/Library/Clips/Acid_Sequences/` (or `~/Documents/...` if it exists) |
| REAPER | `~/Documents/REAPER Media/Acid_Sequences/` | `~/Documents/REAPER Media/Acid_Sequences/` |

- **Active DAWs**: GUI checkboxes (saved), the `"daws"` key in `daw_config.json`, or `--daw` in `generate_all.py` (that run only).
- **Folders**: the **"Change..."** button in the GUI, `python3 generate_all.py --configure`, `--bitwig-dir` / `--reaper-dir`, or the `BITWIG_CLIPS_DIR` / `REAPER_CLIPS_DIR` variables.

---

## Using the clips

**Bitwig Studio**

1. Browser panel → **Clips / My Library** → **Acid_Sequences**.
2. Drag the `.mid` onto an instrument track (*Arranger* or *Clip Launcher*).

**REAPER**

1. **View → Media explorer** and browse to `Documents/REAPER Media/Acid_Sequences` (right-click the folder to add it to your shortcuts).
2. Drag the `.mid` onto a track with your synth. If REAPER asks about the tempo map, import it only if you want the project to take the clip's BPM.

> **303 slides and accents**
> - **Slides** are encoded as *legato* overlap (>100% of the step). On synths such as ABL3, Phoscyon 2, Arturia Acid V, Roland TB-303 or Polymer (mono + Glide) they trigger portamento.
> - **Accents** use MIDI velocity (e.g. 127 accent, ~80-100 normal, ~54-76 ghost, depending on the pattern).

---

## Technical notes

- **Dependencies**: Python 3 standard library only ([`midi_core.py`](midi_core.py) imports nothing external); the GUI needs `tkinter`.
- **MIDI output**: SMF format 0, one track, 480 PPQ, channel 1 (index 0).
- **Lazy config**: importing `midi_core` neither reads nor writes `daw_config.json`; paths are resolved when used.
- **Clip length**: every `.mid` is a whole number of bars so it loops cleanly; a slide on the last step is trimmed at that boundary.
- **Randomness**: the bass scripts (`BassAcid.py`, `BassAcid_Aggressive.py`, `BassAcid_Blade.py`, `BassAcid_Rush.py`, `BassAcid_GiveMeAcid.py`, `BassAcid_Artists.py`) produce a new variation on every run. Use `--seed <n>` to reproduce a take (in `BassAcid_Artists.py`, `--style all` derives one seed per style).
- **Same-pitch overlaps**: every generator goes through `resolve_same_pitch_overlaps()`, so a 303 slide gate (> 1.0) cannot make one note's Note-Off silence the next note of the same pitch.
- **Note length**: `MidiTrack.add_note()` enforces at least 1 tick; humanization never moves a note before tick 0.
- **Pads and leads**: `pad_pattern.py` and `lead_pattern.py` are deterministic except for velocity (±3) and the lead's micro-timing (±2 ticks, off with `--no-humanize`). Pass `--seed` to freeze a take. The `--replicantwave` export is always computed without humanization, over a single phrase, so it matches the sequencer grid.

---

See [`CHANGELOG.md`](CHANGELOG.md) (in Spanish) for the project history.
