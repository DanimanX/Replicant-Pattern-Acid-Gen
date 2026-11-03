#!/usr/bin/env python3
"""
pad_pattern.py - Patrones de PAD (acordes sostenidos) para ReplicantWave.

Diseñado para los presets de la categoría **Pad** del sintetizador
`PROCESOS/ReplicantWave` (Arasaka Matrix Pad, Synthetic Tears Pad, Neon Rain Pad,
Corpo Cathedral, Cryo Sleep Pad, Ghost Protocol Choir...). El motor es polifónico
(16 voces), así que los pads se escriben como acordes reales en un clip MIDI.

Qué genera
----------
Progresiones de acordes con voicings abiertos y notas largas: cada compás es un
acorde que se sostiene hasta el siguiente (gate 1.0 = legato, sin hueco). Las
voces se construyen sobre la escala menor natural, con extensiones (9ª, 7ª,
sus) y un voicing por estilo:

  * `close`       - posición fundamental, registro compacto.
  * `wide`        - fundamental grave y resto de voces una octava arriba.
  * `stacked`     - acorde + tercera/novena duplicadas arriba (estilo coral).
  * `open_fifths` - solo fundamental y quinta, duplicadas (órgano catedral).
  * `bass_octave` - acorde + fundamental una octava abajo (peso de sub).

Estilos (7): matrix_dark, synthetic_tears, neon_rain, corpo_cathedral,
cryo_sleep, ghost_choir y braindance_memory. `--list` muestra el preset de
ReplicantWave recomendado para cada uno.

Uso:
    python3 pad_pattern.py --list
    python3 pad_pattern.py
    python3 pad_pattern.py --style cryo_sleep --root G2 --bpm 66 --bars 8
    python3 pad_pattern.py --style all
    python3 pad_pattern.py --style ghost_choir --seed 7 --no-swell
"""

import sys
import random
import argparse
from pathlib import Path
from typing import List, Tuple, Dict, Any, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from midi_core import (
    MidiSequence,
    TICKS_PER_16TH,
    TICKS_PER_BAR,
    note_name_to_midi,
    midi_to_note_name,
    build_timestamped_filename,
    resolve_same_pitch_overlaps,
    add_notes_to_track,
)

# Escala menor natural: semitonos sobre la tónica para los grados 1..7.
MINOR_SCALE = (0, 2, 3, 5, 7, 8, 10)

# Intervalos de cada calidad de acorde, en semitonos desde su fundamental.
CHORD_INTERVALS: Dict[str, Tuple[int, ...]] = {
    "min": (0, 3, 7),
    "maj": (0, 4, 7),
    "dim": (0, 3, 6),
    "sus2": (0, 2, 7),
    "sus4": (0, 5, 7),
    "min7": (0, 3, 7, 10),
    "maj7": (0, 4, 7, 11),
    "min9": (0, 3, 7, 10, 14),
    "maj9": (0, 4, 7, 11, 14),
    "add9": (0, 4, 7, 14),
    "min_add9": (0, 3, 7, 14),
    "min6": (0, 3, 7, 9),
    "five": (0, 7),
}

# ---------------------------------------------------------------------------
# Estilos de pad
# ---------------------------------------------------------------------------
# progression: lista de (grado 1..7, calidad) por compás; se repite en bucle.
# inner_motion: (paso 1..16, grado de la escala 1..7, duración en semicorcheas) para
#               una voz interna que entra a mitad de compás. Es un grado de la
#               TÓNICA, no del acorde: así siempre pertenece a la escala, y se omite
#               en los compases donde chocaría (2ª menor / 7ª mayor) con el acorde.
PAD_STYLES: Dict[str, Dict[str, Any]] = {
    "matrix_dark": {
        "preset": "Arasaka Matrix Pad",
        "label": "Dystopian Corporate Pad",
        "bpm": 90.0,
        "root": 48,  # C3
        "progression": [(1, "min9"), (6, "maj7"), (3, "maj"), (7, "sus4")],
        "voicing": "wide",
        "gate": 1.00,
        "vel": (74, 96),
        "swell": True,
        "inner_motion": (11, 2, 4),
        "desc": "Menor con 9ª sobre voicing ancho: colchón corporativo y frío.",
    },
    "synthetic_tears": {
        "preset": "Synthetic Tears Pad",
        "label": "Emotional Minor Pad",
        "bpm": 76.0,
        "root": 45,  # A2
        "progression": [(1, "min9"), (4, "min"), (6, "maj7"), (5, "min")],
        "voicing": "close",
        "gate": 1.00,
        "vel": (66, 92),
        "swell": True,
        "inner_motion": (9, 6, 6),
        "desc": "i-iv-VI-v lento y melancólico, voces juntas para llorar en el registro medio.",
    },
    "neon_rain": {
        "preset": "Neon Rain Pad",
        "label": "Shimmer Add9 Pad",
        "bpm": 84.0,
        "root": 50,  # D3
        "progression": [(1, "min_add9"), (7, "maj"), (6, "sus2"), (7, "sus4")],
        "voicing": "stacked",
        "gate": 1.00,
        "vel": (70, 94),
        "swell": True,
        "inner_motion": (13, 2, 3),
        "desc": "Acordes add9 y sus que brillan: lluvia de neón sobre el techo.",
    },
    "corpo_cathedral": {
        "preset": "Corpo Cathedral",
        "label": "Open Fifths Organ",
        "bpm": 60.0,
        "root": 52,  # E3
        "progression": [(1, "five"), (4, "five"), (6, "five"), (5, "five")],
        "voicing": "open_fifths",
        "gate": 1.00,
        "vel": (80, 104),
        "swell": False,
        "inner_motion": None,
        "desc": "Quintas y octavas sin tercera: órgano de catedral, ambigüedad modal.",
    },
    "cryo_sleep": {
        "preset": "Cryo Sleep Pad",
        "label": "Static Ice Drone Pad",
        "bpm": 66.0,
        "root": 43,  # G2
        "progression": [(1, "min9")],
        "voicing": "bass_octave",
        "gate": 0.98,
        "vel": (62, 82),
        "swell": False,
        "inner_motion": (7, 4, 8),
        "desc": "Un solo acorde repetido con una voz interna que se mueve: hielo estático.",
    },
    "ghost_choir": {
        "preset": "Ghost Protocol Choir",
        "label": "Choral Stacked Pad",
        "bpm": 72.0,
        "root": 53,  # F3
        "progression": [(1, "min"), (6, "maj"), (3, "maj"), (5, "min")],
        "voicing": "stacked",
        "gate": 1.00,
        "vel": (72, 98),
        "swell": True,
        "inner_motion": (11, 5, 4),
        "desc": "Terceras y novenas apiladas: voces espectrales filtrándose por el uplink.",
    },
    "braindance_memory": {
        "preset": "Braindance Memory",
        "label": "Nostalgic Add9 Pad",
        "bpm": 80.0,
        "root": 46,  # Bb2
        "progression": [(1, "min"), (3, "maj"), (4, "min"), (6, "add9")],
        "voicing": "wide",
        "gate": 1.00,
        "vel": (68, 90),
        "swell": True,
        "inner_motion": (10, 2, 5),
        "desc": "i-III-iv-VIadd9: memoria de braindance, cálida y ligeramente rota.",
    },
}

DEFAULT_OUTPUT_STEM = "Pad_ReplicantWave"


def default_output_stem(style: str = "matrix_dark") -> str:
    """Nombre canónico de salida (sin timestamp) para un estilo de pad."""
    style = style.lower().strip()
    if style not in PAD_STYLES:
        style = "matrix_dark"
    return f"{DEFAULT_OUTPUT_STEM}_{style.capitalize()}"


def get_pad_style(style: str) -> Dict[str, Any]:
    """Devuelve la configuración de un estilo o ValueError si no existe."""
    key = style.lower().strip()
    if key not in PAD_STYLES:
        raise ValueError(
            f"Estilo de pad desconocido: {style!r}. Disponibles: {', '.join(PAD_STYLES)}"
        )
    return PAD_STYLES[key]


# ---------------------------------------------------------------------------
# Construcción de acordes
# ---------------------------------------------------------------------------

def _apply_voicing(intervals: Tuple[int, ...], voicing: str) -> List[int]:
    """
    Reparte un acorde en un voicing concreto.

    Los voicings solo reordenan octavas: nunca cambian las clases de altura, así que
    la armonía del estilo se mantiene intacta.
    """
    notes = list(intervals)

    if voicing == "close":
        # Posición fundamental con la tónica duplicada arriba: un tríada suelta de tres
        # voces no llena el registro de un pad.
        close = list(notes)
        if 12 not in close:
            close.append(12)
        return close
    if voicing == "wide":
        # Fundamental grave y el resto de voces una octava arriba, con la fundamental
        # duplicada arriba para que incluso los acordes de tres notas suenen a pad.
        lifted = [notes[0]] + [n + 12 for n in notes[1:]]
        if 12 not in lifted:
            lifted.append(12)
        return lifted
    if voicing == "stacked":
        # Acorde completo más las tres primeras voces duplicadas arriba.
        return notes + [n + 12 for n in notes[:3]]
    if voicing == "open_fifths":
        # Solo fundamental y quinta, duplicadas en dos octavas.
        return [0, 7, 12, 19]
    if voicing == "bass_octave":
        return notes + [notes[0] - 12]
    return notes


def _chord_offsets(degree: int, quality: str, voicing: str) -> List[int]:
    """Offsets en semitonos del acorde (grado + calidad + voicing) sobre la tónica."""
    if quality not in CHORD_INTERVALS:
        raise ValueError(f"Calidad de acorde desconocida: {quality!r}")
    root_offset = MINOR_SCALE[(degree - 1) % 7]
    intervals = CHORD_INTERVALS[quality]
    return sorted({root_offset + n for n in _apply_voicing(intervals, voicing)})


def _inner_voice(root_note: int, chord: List[int], scale_degree: int) -> Optional[int]:
    """
    Devuelve la nota de una voz interna en el grado pedido de la tónica, o None si
    choca con el acorde.

    Se coloca una octava por encima de la voz más grave del acorde y se descarta si
    forma 2ª menor o 7ª mayor contra cualquier voz: esos intervalos convierten un
    pad en un accidente.
    """
    candidate = root_note + MINOR_SCALE[(scale_degree - 1) % 7] + 12
    for note in chord:
        interval = abs(candidate - note) % 12
        if interval in (1, 11):
            return None
    return max(0, min(127, candidate))


def _velocity_for_bar(cfg: Dict[str, Any], bar: int, total_bars: int, rng: random.Random) -> int:
    """Velocidad base del compás: crescendo suave si el estilo tiene swell."""
    low, high = cfg["vel"]
    if cfg.get("swell") and total_bars > 1:
        t = bar / (total_bars - 1)
        vel = low + (high - low) * t
    else:
        vel = (low + high) * 0.5
    return max(1, min(127, int(round(vel + rng.randint(-3, 3)))))


def build_pad_notes(
    cfg: Dict[str, Any],
    root_note: int,
    total_bars: int,
    rng: random.Random,
    swell: bool = True,
) -> List[Dict[str, int]]:
    """
    Expande la progresión del estilo a notas MIDI concretas.

    Cada compás sostiene su acorde completo hasta el borde del siguiente (gate 1.0
    = legato). `inner_motion` añade una voz que se mueve a mitad de compás, que es
    lo que separa un pad de un simple órgano sostenido.
    """
    style_cfg = dict(cfg)
    if not swell:
        style_cfg["swell"] = False

    progression = cfg["progression"]
    voicing = cfg["voicing"]
    gate = float(cfg.get("gate", 1.0))
    inner = cfg.get("inner_motion")
    end_tick = total_bars * TICKS_PER_BAR

    notes: List[Dict[str, int]] = []
    for bar in range(total_bars):
        bar_tick = bar * TICKS_PER_BAR
        degree, quality = progression[bar % len(progression)]
        vel = _velocity_for_bar(style_cfg, bar, total_bars, rng)

        chord = [
            max(0, min(127, root_note + off))
            for off in _chord_offsets(degree, quality, voicing)
        ]

        # El acorde dura hasta el compás siguiente (o hasta el final del clip).
        dur = min(int(TICKS_PER_BAR * gate), end_tick - bar_tick)
        for note in sorted(set(chord)):
            notes.append({"tick": bar_tick, "dur": max(1, dur), "note": note, "vel": vel})

        if inner:
            step, scale_degree, length = inner
            motion_note = _inner_voice(root_note, chord, scale_degree)
            motion_tick = bar_tick + (step - 1) * TICKS_PER_16TH
            motion_dur = min(length * TICKS_PER_16TH, end_tick - motion_tick)
            if motion_note is not None and motion_dur > 0:
                notes.append({
                    "tick": motion_tick,
                    "dur": motion_dur,
                    "note": motion_note,
                    "vel": max(1, vel - 12),
                })

    return notes


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def generate_pad_pattern(
    style: str = "matrix_dark",
    bpm: float = None,
    root_note: int = None,
    total_bars: int = 8,
    seed: int = None,
    swell: bool = True,
    output_path: Path = None,
) -> Tuple[List[Path], int]:
    """
    Genera un patrón de pad de `total_bars` compases para ReplicantWave.

    Devuelve (rutas guardadas, número de notas). Si `bpm` o `root_note` son None se
    usan los sugeridos por el estilo.
    """
    style_key = style.lower().strip()
    cfg = get_pad_style(style_key)

    bpm = cfg["bpm"] if bpm is None else float(bpm)
    root_note = cfg["root"] if root_note is None else int(root_note)
    total_bars = max(1, int(total_bars))

    rng = random.Random(seed)
    notes = build_pad_notes(cfg, root_note, total_bars, rng, swell=swell)

    # Mismo pitch entre acordes consecutivos (notas comunes): el Note-Off anterior no
    # puede apagar el ataque nuevo.
    resolve_same_pitch_overlaps(notes)

    seq_name = default_output_stem(style_key)
    seq = MidiSequence(name=seq_name, bpm=bpm)
    notes_placed = add_notes_to_track(seq.track, notes)

    if output_path is None:
        output_path = build_timestamped_filename(seq_name, directory=SCRIPT_DIR / "output")

    saved_paths = seq.save(Path(output_path), copy_to_bitwig=True)
    return saved_paths, notes_placed


def generate_all_pad_styles(
    output_dir: Path = None,
    bpm: float = None,
    root_note: int = None,
    total_bars: int = 8,
    seed: int = None,
) -> List[Tuple[str, List[Path], int]]:
    """Genera el pack completo de pads, respetando el BPM y la tónica de cada estilo."""
    if output_dir is None:
        output_dir = SCRIPT_DIR / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    results: List[Tuple[str, List[Path], int]] = []
    for i, key in enumerate(PAD_STYLES):
        style_seed = None if seed is None else seed + i
        out_file = build_timestamped_filename(default_output_stem(key), directory=output_dir)
        paths, count = generate_pad_pattern(
            style=key,
            bpm=bpm,
            root_note=root_note,
            total_bars=total_bars,
            seed=style_seed,
            output_path=out_file,
        )
        results.append((key, paths, count))
    return results


def _print_catalog():
    print("=" * 82)
    print("  PAD PATTERNS PARA REPLICANTWAVE")
    print("=" * 82)
    print(f"{'clave':<20} {'BPM':>4}  {'Raíz':<6} {'Voicing':<12} Preset de ReplicantWave")
    print("-" * 82)
    for key, cfg in PAD_STYLES.items():
        root = f"{midi_to_note_name(cfg['root'])}/{cfg['root']}"
        print(f"{key:<20} {cfg['bpm']:>4.0f}  {root:<6} {cfg['voicing']:<12} {cfg['preset']}")
        print(f"  {cfg['desc']}")
    print("-" * 82)
    print("Uso: python3 pad_pattern.py --style <clave> [--bpm N] [--root NOTA] [--bars N]")
    print("     python3 pad_pattern.py --style all")
    print("=" * 82)


def main():
    parser = argparse.ArgumentParser(
        description="Generador de patrones de PAD para el sintetizador ReplicantWave"
    )
    parser.add_argument(
        "--style", type=str, default="matrix_dark",
        choices=list(PAD_STYLES.keys()) + ["all"],
        help="Estilo de pad (default: matrix_dark) o 'all' para el pack completo",
    )
    parser.add_argument("--bpm", type=float, default=None, help="Sobrescribe el BPM sugerido")
    parser.add_argument("--root", type=str, default=None, help="Sobrescribe la raíz (MIDI o nota, C4=60)")
    parser.add_argument("--bars", type=int, default=8, help="Compases (default: 8)")
    parser.add_argument("--seed", type=int, default=None, help="Semilla para reproducir una toma")
    parser.add_argument("--no-swell", action="store_true", help="Desactivar el crescendo del pad")
    parser.add_argument("--output", type=str, default=None, help="Ruta de guardado para un único .mid")
    parser.add_argument("--list", action="store_true", help="Listar estilos disponibles y salir")

    args = parser.parse_args()

    if args.list:
        _print_catalog()
        return

    root_midi = None
    if args.root is not None:
        try:
            root_midi = int(args.root)
        except ValueError:
            root_midi = note_name_to_midi(args.root)

    if args.style == "all":
        print("=" * 76)
        print("  PAD PACK - REPLICANTWAVE (cada estilo con su BPM y tónica)")
        print("=" * 76)
        pack = generate_all_pad_styles(
            bpm=args.bpm,
            root_note=root_midi,
            total_bars=args.bars,
            seed=args.seed,
        )
        for key, paths, count in pack:
            cfg = PAD_STYLES[key]
            print(f"\n[OK] {key} ({cfg['preset']}, {cfg['bpm']:.0f} BPM):")
            print(f"  • Notas colocadas: {count}")
            for p in paths:
                print(f"  -> {p}")
        return

    cfg = get_pad_style(args.style)
    effective_bpm = cfg["bpm"] if args.bpm is None else args.bpm
    effective_root = cfg["root"] if root_midi is None else root_midi
    effective_seed = args.seed if args.seed is not None else random.randrange(1_000_000_000)

    print("=" * 76)
    print(f"  PAD PATTERN - {args.style.upper()}")
    print("=" * 76)
    print(f"Preset:   {cfg['preset']} (ReplicantWave · categoría Pad)")
    print(f"Tempo:    {effective_bpm} BPM | Raíz: {effective_root} "
          f"({midi_to_note_name(effective_root)}) | Compases: {args.bars}")
    print(f"Voicing:  {cfg['voicing']} | Gate legato: {cfg['gate']:.2f}")
    print(f"Semilla:  {effective_seed} (repítela con --seed {effective_seed})")
    print(f"Sonido:   {cfg['desc']}")

    out_path = Path(args.output) if args.output else None
    saved_paths, count = generate_pad_pattern(
        style=args.style,
        bpm=effective_bpm,
        root_note=effective_root,
        total_bars=args.bars,
        seed=effective_seed,
        swell=not args.no_swell,
        output_path=out_path,
    )

    print(f"\n[OK] Patrón de pad generado:")
    print(f"  • Notas colocadas: {count}")
    for p in saved_paths:
        print(f"  -> {p}")


if __name__ == "__main__":
    main()
