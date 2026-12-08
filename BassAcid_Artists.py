#!/usr/bin/env python3
"""
BassAcid_Artists.py - Líneas de bajo ácido inspiradas en artistas de Acid y Hard Techno.

El motor rítmico y los perfiles investigados en YouTube residen en `midi_core.py`
(`ARTIST_RHYTHM_PROFILES`), para que todo el proyecto comparta la misma definición de
ritmo, subdivisión, ligaduras, ratchets 1/32, swing y motivos melódicos por artista.

Símbolos del esqueleto de 16 pasos:
  '.' silencio   'x' nota normal   'X' acento   'g' fantasma
  's' slide      '_' ligadura      'r' ratchet de fusa (1/32)

Estilos incluidos (12):
  dax_j, chris_liebing, 999999999, sara_landry, i_hate_models, amelie_lens,
  charlotte_de_witte, boston_168, reinier_zonneveld, t78, hardfloor, klangkuenstler.

Uso:
    python3 BassAcid_Artists.py --list
    python3 BassAcid_Artists.py --report
    python3 BassAcid_Artists.py --style dax_j
    python3 BassAcid_Artists.py --style 999999999 --bars 4 --root G2 --bpm 148
    python3 BassAcid_Artists.py --style all
    python3 BassAcid_Artists.py --style i_hate_models --seed 1234 --no-humanize
"""

import sys
import random
import argparse
from pathlib import Path
from typing import List, Tuple, Dict, Any, Callable

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from midi_core import (
    MidiSequence,
    TICKS_PER_16TH,
    TICKS_PER_32ND,
    TICKS_PER_BAR,
    note_name_to_midi,
    midi_to_note_name,
    build_timestamped_filename,
    resolve_same_pitch_overlaps,
    add_notes_to_track,
    rhythm_report,
    format_onset_grid,
    onset_mask,
    VALID_RHYTHM_SYMBOLS,
    ARTIST_RHYTHM_PROFILES,
    ARTIST_FILLS,
    validate_rhythm_signature,
    render_skeleton_bar,
    build_artist_rhythm_events,
    get_artist_rhythm_profile,
    GATE_X,
    GATE_ACCENT,
    GATE_GHOST,
    GATE_SLIDE,
)

# Re-exportar nombres históricos para compatibilidad con scripts y tests existentes.
VALID_SYMBOLS = VALID_RHYTHM_SYMBOLS
ARTIST_STYLES: Dict[str, Dict[str, Any]] = ARTIST_RHYTHM_PROFILES
RHYTHM_SIGNATURES: Dict[str, Dict[str, Any]] = {
    k: {
        "skeleton_a": v["skeleton_a"],
        "skeleton_b": v["skeleton_b"],
        "phrase": v["phrase"],
        "gate": v["gate"],
        "contour": v["contour"],
        "motif_a": v.get("motif_a", v["contour"]),
        "motif_b": v.get("motif_b", v["contour"]),
        "octave_leap": v["octave_leap"],
        "swing": v["swing"],
        "root_bias": v["root_bias"],
    }
    for k, v in ARTIST_RHYTHM_PROFILES.items()
}
FILLS: Dict[str, Callable[[Dict[str, Any], int, random.Random], List[Dict[str, Any]]]] = ARTIST_FILLS
validate_signature = validate_rhythm_signature
build_artist_events = build_artist_rhythm_events
_bar_events = render_skeleton_bar


def default_output_stem(style: str = "dax_j") -> str:
    """Nombre canónico de salida (sin timestamp) para un estilo de artista."""
    style = style.lower().strip()
    cfg = ARTIST_STYLES.get(style, ARTIST_STYLES["dax_j"])
    return f"BassAcid_Artist_{cfg['stem']}"


def get_artist_style(style: str) -> Dict[str, Any]:
    """Devuelve la configuración de un estilo o ValueError si no existe."""
    return get_artist_rhythm_profile(style)


def generate_bass_acid_artist(
    style: str = "dax_j",
    bpm: float = None,
    root_note: int = None,
    total_bars: int = 4,
    seed: int = None,
    humanize: bool = True,
    output_path: Path = None,
) -> Tuple[List[Path], int]:
    """
    Genera un patrón de bajo acid inspirado en el ritmo investigado de un artista.

    Si `bpm` o `root_note` son None se usan los valores propios del artista en `midi_core`.
    `humanize=False` desactiva el micro-timing aleatorio.
    """
    key = style.lower().strip()
    cfg = get_artist_style(key)

    bpm = cfg["bpm"] if bpm is None else float(bpm)
    root_note = cfg["root"] if root_note is None else int(root_note)
    total_bars = max(1, int(total_bars))

    rng = random.Random(seed)
    events = build_artist_events(cfg, total_bars, rng)

    end_tick = total_bars * TICKS_PER_BAR
    max_humanize = cfg["humanize"] if humanize else 0
    notes: List[Dict[str, int]] = []

    for ev in events:
        tick = ev["tick"]
        if max_humanize:
            tick += rng.randint(-max_humanize, max_humanize)
        tick = max(0, min(end_tick - 1, tick))
        notes.append({
            "tick": tick,
            "dur": max(1, int(round(TICKS_PER_16TH * ev["gate"]))),
            "note": max(0, min(127, root_note + ev["offset"])),
            "vel": max(1, min(127, ev["vel"])),
        })

    resolve_same_pitch_overlaps(notes)

    seq_name = default_output_stem(key)
    seq = MidiSequence(name=seq_name, bpm=bpm)
    notes_placed = add_notes_to_track(seq.track, notes)

    if output_path is None:
        target_dir = SCRIPT_DIR / "output" / cfg["stem"]
        target_dir.mkdir(parents=True, exist_ok=True)
        output_path = build_timestamped_filename(seq_name, directory=target_dir)

    saved_paths = seq.save(Path(output_path), copy_to_daws=True)
    return saved_paths, notes_placed


def generate_all_artist_styles(
    output_dir: Path = None,
    bpm: float = None,
    root_note: int = None,
    total_bars: int = 4,
    seed: int = None,
) -> List[Tuple[str, List[Path], int]]:
    """Genera un pack con todos los estilos, guardando cada uno en su subcarpeta por artista."""
    base_dir = Path(output_dir) if output_dir is not None else SCRIPT_DIR / "output"
    base_dir.mkdir(parents=True, exist_ok=True)

    results: List[Tuple[str, List[Path], int]] = []
    for i, key in enumerate(ARTIST_STYLES):
        style_seed = None if seed is None else seed + i
        art_dir = base_dir / ARTIST_STYLES[key]["stem"]
        art_dir.mkdir(parents=True, exist_ok=True)
        out_file = build_timestamped_filename(default_output_stem(key), directory=art_dir)
        paths, count = generate_bass_acid_artist(
            style=key,
            bpm=bpm,
            root_note=root_note,
            total_bars=total_bars,
            seed=style_seed,
            output_path=out_file,
        )
        results.append((key, paths, count))
    return results


# ---------------------------------------------------------------------------
# Diagnóstico
# ---------------------------------------------------------------------------

def measure_styles(total_bars: int = 4, seed: int = 0) -> Dict[str, List[Dict[str, int]]]:
    """
    Genera las notas de los 12 estilos sin escribir archivos, para medirlos.

    Se usa semilla fija y sin humanización para que la medición sea reproducible.
    """
    patterns: Dict[str, List[Dict[str, int]]] = {}
    for key, cfg in ARTIST_STYLES.items():
        rng = random.Random(seed)
        events = build_artist_events(cfg, total_bars, rng)
        patterns[key] = [
            {
                "tick": ev["tick"],
                "dur": max(1, int(round(TICKS_PER_16TH * ev["gate"]))),
                "note": max(0, min(127, cfg["root"] + ev["offset"])),
                "vel": ev["vel"],
            }
            for ev in events
        ]
    return patterns


def _print_report(total_bars: int = 4) -> None:
    patterns = measure_styles(total_bars=total_bars)
    steps = total_bars * 16

    print("=" * 86)
    print("  FIRMAS RÍTMICAS EN MIDI_CORE - COMPÁS A / B, FRASE Y GATE MEDIO")
    print("=" * 86)
    for key, cfg in ARTIST_STYLES.items():
        a = cfg["skeleton_a"].replace(".", "\u00b7")
        b = cfg["skeleton_b"].replace(".", "\u00b7")
        ns = patterns[key]
        avg_ticks = sum(n["dur"] for n in ns) / max(1, len(ns))
        print(f"  {key:<20} A:{a}  B:{b}  {cfg['phrase']}  "
              f"notas:{len(ns):>2}  dur:{avg_ticks:>5.0f}t")

    print("\n" + "=" * 86)
    print(f"  REJILLA DE ATAQUES SOBRE EL LOOP DE {total_bars} COMPASES")
    print("=" * 86)
    for key, notes in patterns.items():
        print(f"  {key:<20} {format_onset_grid(notes, steps)}")

    pares = rhythm_report(patterns, steps)
    print("\n" + "=" * 86)
    print("  SIMILITUD RÍTMICA ENTRE ESTILOS (1.000 = el mismo ritmo)")
    print("=" * 86)
    print("  Los pares más parecidos:")
    for sim, a, b in pares[:6]:
        print(f"    {sim:.3f}  {a} ~ {b}")

    peor = pares[0][0] if pares else 0.0
    media = sum(s for s, _, _ in pares) / len(pares) if pares else 0.0
    identicos = [(a, b) for s, a, b in pares if s >= 0.999]

    print(f"\n  Máxima similitud: {peor:.3f} | Media: {media:.3f}")
    if identicos:
        print(f"  AVISO: estilos con el mismo ritmo: {identicos}")
    else:
        print("  Ningún par comparte el mismo ritmo.")

    firmas = {(c["skeleton_a"], c["skeleton_b"], c["phrase"]) for c in ARTIST_STYLES.values()}
    print(f"  Firmas rítmicas únicas: {len(firmas)} de {len(ARTIST_STYLES)} estilos")
    densidades = sorted({
        sum(1 for v in onset_mask(n, steps) if v) / steps for n in patterns.values()
    })
    print(f"  Densidad del catálogo: {densidades[0]:.2f} - {densidades[-1]:.2f} "
          f"({len(densidades)} niveles distintos)")
    print("=" * 86)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _print_catalog():
    print("=" * 94)
    print("  ESTILOS DE ARTISTAS ACID / HARD (INVESTIGADOS EN YOUTUBE - MIDI_CORE)")
    print("=" * 94)
    print(f"{'clave':<20} {'BPM':>4}  {'Raíz':<6} {'Firma (bar A)':<18} {'Frase':<6} {'Kick':<12}")
    print("-" * 94)
    for key, cfg in ARTIST_STYLES.items():
        root = f"{midi_to_note_name(cfg['root'])}/{cfg['root']}"
        firma = cfg["skeleton_a"].replace(".", "\u00b7")
        print(f"{key:<20} {cfg['bpm']:>4.0f}  {root:<6} {firma:<18} {cfg['phrase']:<6} {cfg.get('kick_style', 'hybrid'):<12}")
        print(f"  {cfg['desc']}")
        for ref in cfg.get("youtube_refs", ()):
            print(f"  • YouTube: {ref}")
    print("-" * 94)
    print("Uso: python3 BassAcid_Artists.py --style <clave> [--bpm N] [--root NOTA] [--bars N]")
    print("     python3 BassAcid_Artists.py --style all")
    print("     python3 BassAcid_Artists.py --report          # mide similitud entre estilos")
    print("=" * 94)


def main():
    parser = argparse.ArgumentParser(
        description="Generador de bajos acid inspirados en artistas de Acid y Hard Techno para Bitwig y REAPER"
    )
    parser.add_argument(
        "--style", type=str, default="dax_j",
        choices=list(ARTIST_STYLES.keys()) + ["all"],
        help="Estilo de artista (default: dax_j) o 'all' para el pack completo",
    )
    parser.add_argument("--bpm", type=float, default=None, help="Sobrescribe el BPM sugerido del estilo")
    parser.add_argument("--root", type=str, default=None, help="Sobrescribe la raíz (MIDI o nota, C4=60)")
    parser.add_argument("--bars", type=int, default=4, help="Cantidad de compases (default: 4)")
    parser.add_argument("--seed", type=int, default=None, help="Semilla para reproducir una toma")
    parser.add_argument("--no-humanize", action="store_true", help="Desactivar micro-timing aleatorio")
    parser.add_argument("--output", type=str, default=None, help="Ruta de guardado para un único .mid")
    parser.add_argument("--list", action="store_true", help="Listar estilos disponibles y salir")
    parser.add_argument("--report", action="store_true",
                        help="Medir y mostrar la similitud rítmica entre estilos, y salir")

    args = parser.parse_args()

    if args.list:
        _print_catalog()
        return

    if args.report:
        _print_report(total_bars=max(1, args.bars))
        return

    root_midi = None
    if args.root is not None:
        try:
            root_midi = int(args.root)
        except ValueError:
            root_midi = note_name_to_midi(args.root)

    if args.style == "all":
        print("=" * 72)
        print("  BASS ACID ARTISTS - PACK COMPLETO (cada estilo con su BPM/tónica)")
        print("=" * 72)
        pack = generate_all_artist_styles(
            bpm=args.bpm,
            root_note=root_midi,
            total_bars=args.bars,
            seed=args.seed,
        )
        for key, paths, count in pack:
            cfg = ARTIST_STYLES[key]
            print(f"\n[OK] {key} ({cfg['artist']} - {cfg['label']}, {cfg['bpm']:.0f} BPM):")
            print(f"  • Notas colocadas: {count}")
            for p in paths:
                print(f"  -> {p}")
        return

    cfg = get_artist_style(args.style)
    effective_bpm = cfg["bpm"] if args.bpm is None else args.bpm
    effective_root = cfg["root"] if root_midi is None else root_midi
    effective_seed = args.seed if args.seed is not None else random.randrange(1_000_000_000)

    print("=" * 72)
    print(f"  BASS ACID ARTIST - {cfg['artist'].upper()} ({cfg['label']})")
    print("=" * 72)
    print(f"Estilo:   {args.style} (fill {cfg['fill']}, frase {cfg['phrase']})")
    print(f"Tempo:    {effective_bpm} BPM | Raíz: {effective_root} "
          f"({midi_to_note_name(effective_root)}) | Compases: {args.bars}")
    print(f"Ritmo:    A {cfg['skeleton_a'].replace('.', chr(183))}")
    print(f"          B {cfg['skeleton_b'].replace('.', chr(183))}")
    print(f"Semilla:  {effective_seed} (repítela con --seed {effective_seed})")
    print(f"Sonido:   {cfg['desc']}")
    for ref in cfg.get("youtube_refs", ()):
        print(f"YouTube:  {ref}")

    out_path = Path(args.output) if args.output else None
    saved_paths, count = generate_bass_acid_artist(
        style=args.style,
        bpm=effective_bpm,
        root_note=effective_root,
        total_bars=args.bars,
        seed=effective_seed,
        humanize=not args.no_humanize,
        output_path=out_path,
    )

    print(f"\n[OK] Secuencia generada:")
    print(f"  • Notas colocadas: {count}")
    for p in saved_paths:
        print(f"  -> {p}")


if __name__ == "__main__":
    main()
