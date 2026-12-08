#!/usr/bin/env python3
"""
acid_kick_pattern.py - Generador de Kick dinámico estilo Hard Techno / Acid para Bitwig Studio y REAPER.
Permite generar frases estructuradas en compases de 4 tanto por estilo de Hard Techno como
con la firma de bombo específica de cada uno de los 12 artistas de `midi_core.py`
(`kick_a`, `kick_b`, `kick_phrase`, `kick_gate`, `swing` y turnaround):
- Por artista (`--artist <clave|all>`): Dax J, Chris Liebing, 999999999, Sara Landry,
  I Hate Models, Amelie Lens, Charlotte de Witte, Boston 168, Reinier Zonneveld,
  T78, Hardfloor y Klangkuenstler.
- Por estilo genérico (`--style`): hybrid, rolling, syncopated, stutter, offbeat_push, predrop_break.

Uso:
    python3 acid_kick_pattern.py
    python3 acid_kick_pattern.py --artist dax_j
    python3 acid_kick_pattern.py --artist all
    python3 acid_kick_pattern.py --report
    python3 acid_kick_pattern.py --style syncopated --bars 4
"""

import sys
import random
import argparse
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from midi_core import (
    MidiSequence,
    TICKS_PER_16TH,
    TICKS_PER_32ND,
    TICKS_PER_BAR,
    note_name_to_midi,
    build_timestamped_filename,
    resolve_artist_key,
    ARTIST_RHYTHM_PROFILES,
    build_artist_kick_notes,
    add_notes_to_track,
    format_onset_grid,
    rhythm_report,
)

# Estilos genéricos disponibles de Hard Techno
KICK_STYLES = [
    "hybrid",         # 1. Híbrido dinámico: compás a compás evolucionando
    "rolling",        # 2. Rolling Rumble: galope constante de semicorcheas
    "syncopated",     # 3. Industrial Sincopado: bombos dobles y acentos cruzados
    "stutter",        # 4. Schranz / Ametralladora: redobles rápidos en fusas (32nds)
    "offbeat_push",   # 5. Offbeat Push: empuje con acentos en contratiempo
    "predrop_break",  # 6. Pre-Drop Break: parada dramática al final del compás 4
]


def default_output_stem(
    style: str = "hybrid",
    total_bars: int = 4,
    artist_style: Optional[str] = None,
) -> str:
    """
    Nombre canónico de salida (sin timestamp) para un estilo/artista y nº de compases dados.
    Fuente única del nombre: lo usan este script, generate_all.py y gui_generator.py.
    """
    a_key = resolve_artist_key(artist_style) or resolve_artist_key(style)
    if a_key and a_key in ARTIST_RHYTHM_PROFILES:
        stem = ARTIST_RHYTHM_PROFILES[a_key]["stem"]
        return f"Acid_Kick_{stem}_{total_bars}Bars"
    style_clean = (style or "hybrid").lower().strip()
    if style_clean not in KICK_STYLES:
        style_clean = "hybrid"
    return f"Acid_Kick_{style_clean.capitalize()}_{total_bars}Bars"


def generate_acid_kick(
    bpm: Optional[float] = 155.0,
    note: int = 36,  # MIDI 36 (C1 - Bombo estándar Drum Machine / Sampler)
    total_bars: int = 4,
    style: str = "hybrid",
    main_vol: int = 127,
    ghost_vol: int = 62,
    enable_ghosts: bool = True,
    enable_fill: bool = True,
    humanize: bool = True,
    seed: Optional[int] = None,
    output_path: Optional[str] = None,
    channel: int = 0,
    artist_style: Optional[str] = None,
) -> Tuple[List[Path], int, int]:
    """
    Genera una secuencia MIDI de bombo Hard Techno / Acid de 4 compases (o múltiplos).

    Si se indica `artist_style` (o si `style` u `output_path` identifican a un artista de
    `ARTIST_RHYTHM_PROFILES`), construye el patrón con la firma de bombo propia de ese
    artista (`kick_a`, `kick_b`, `kick_phrase`, `kick_gate`, `swing` y turnaround).
    """
    if seed is not None:
        random.seed(seed)

    kit_artist_key = (
        resolve_artist_key(artist_style)
        or resolve_artist_key(style)
        or (resolve_artist_key(str(output_path)) if output_path else None)
    )
    artist_cfg = ARTIST_RHYTHM_PROFILES.get(kit_artist_key) if kit_artist_key else None

    if bpm is None:
        bpm = float(artist_cfg["bpm"]) if artist_cfg else 155.0

    style_clean = (style or "hybrid").lower().strip()
    if style_clean not in KICK_STYLES:
        style_clean = artist_cfg.get("kick_style", "hybrid") if artist_cfg else "hybrid"

    seq_name = default_output_stem(style_clean, total_bars, artist_style=kit_artist_key)
    seq = MidiSequence(name=seq_name, bpm=bpm)
    track = seq.track

    if kit_artist_key is not None:
        kick_notes, main_hits, ghost_hits = build_artist_kick_notes(
            artist_key=kit_artist_key,
            total_bars=total_bars,
            note=note,
            main_vol=main_vol,
            ghost_vol=ghost_vol,
            enable_ghosts=enable_ghosts,
            enable_fill=enable_fill,
            humanize=humanize,
            seed=seed,
        )
        add_notes_to_track(track, kick_notes, channel=channel, artist_style=kit_artist_key)
        main_hits = sum(1 for n in kick_notes if not n.get("is_ghost"))
        ghost_hits = sum(1 for n in kick_notes if n.get("is_ghost"))
    else:
        kick_notes: List[dict] = []

        def add_kick(tick: int, velocity: int, duration_ratio: float = 0.8, is_ghost: bool = False):
            timing_offset = 0
            if humanize:
                timing_offset = random.randint(-3, 3)
                if is_ghost:
                    velocity = max(25, min(100, velocity + random.randint(-6, 6)))
                else:
                    velocity = max(100, min(127, velocity + random.randint(-3, 2)))

            actual_tick = max(0, tick + timing_offset)
            duration = max(20, int(TICKS_PER_16TH * duration_ratio))
            kick_notes.append({
                "tick": actual_tick,
                "dur": duration,
                "note": note,
                "vel": velocity,
                "is_ghost": is_ghost,
            })

        for bar in range(total_bars):
            bar_idx = bar % 4
            bar_tick = bar * TICKS_PER_BAR
            is_last_bar_of_phrase = (bar_idx == 3) or (bar == total_bars - 1)

            beat_velocities = [
                main_vol,
                int(main_vol * 0.96),
                int(main_vol * 0.99),
                int(main_vol * 0.95),
            ]

            for beat in range(4):
                if style_clean == "predrop_break" and is_last_bar_of_phrase and beat >= 2:
                    continue
                if enable_fill and is_last_bar_of_phrase and beat == 3 and style_clean in ["stutter", "hybrid", "rolling", "syncopated"]:
                    continue
                beat_tick = bar_tick + (beat * 4) * TICKS_PER_16TH
                add_kick(beat_tick, beat_velocities[beat], duration_ratio=0.85, is_ghost=False)

            if enable_ghosts:
                if style_clean == "rolling" or (style_clean == "hybrid" and bar_idx in [0, 2]):
                    for beat in range(4):
                        if enable_fill and is_last_bar_of_phrase and beat == 3:
                            continue
                        beat_base = bar_tick + (beat * 4) * TICKS_PER_16TH
                        if random.random() > 0.35:
                            add_kick(beat_base + 1 * TICKS_PER_16TH, int(ghost_vol * 0.85), duration_ratio=0.45, is_ghost=True)
                        if random.random() > 0.25:
                            add_kick(beat_base + 2 * TICKS_PER_16TH, int(ghost_vol * 0.95), duration_ratio=0.50, is_ghost=True)
                        if random.random() > 0.15:
                            add_kick(beat_base + 3 * TICKS_PER_16TH, ghost_vol + 8, duration_ratio=0.60, is_ghost=True)
                elif style_clean == "syncopated" or (style_clean == "hybrid" and bar_idx == 1):
                    for s in [6, 14]:
                        if random.random() > 0.20:
                            add_kick(bar_tick + s * TICKS_PER_16TH, int(main_vol * 0.90), duration_ratio=0.70, is_ghost=False)
                    for s in [3, 7, 11]:
                        if random.random() > 0.30:
                            add_kick(bar_tick + s * TICKS_PER_16TH, ghost_vol, duration_ratio=0.50, is_ghost=True)
                elif style_clean == "offbeat_push":
                    for beat in range(4):
                        add_kick(bar_tick + (beat * 4 + 2) * TICKS_PER_16TH, int(main_vol * 0.88), duration_ratio=0.75, is_ghost=False)
                elif style_clean == "stutter":
                    if bar_idx in [1, 3]:
                        for step_idx in [12, 13, 14, 15]:
                            v = int(ghost_vol + (step_idx - 11) * 15)
                            add_kick(bar_tick + step_idx * TICKS_PER_16TH, min(127, v), duration_ratio=0.55, is_ghost=(step_idx < 14))

            if enable_fill and is_last_bar_of_phrase:
                if style_clean in ["stutter", "hybrid"]:
                    fill_start = bar_tick + 12 * TICKS_PER_16TH
                    for f_idx in range(8):
                        f_tick = fill_start + f_idx * TICKS_PER_32ND
                        f_vol = int(85 + (f_idx / 7.0) * 42)
                        add_kick(f_tick, f_vol, duration_ratio=0.45, is_ghost=(f_idx < 4))
                elif style_clean in ["rolling", "syncopated"]:
                    for step_idx, v in [(10, 105), (12, 112), (13, 118), (14, 124), (15, 127)]:
                        add_kick(bar_tick + step_idx * TICKS_PER_16TH, v, duration_ratio=0.60, is_ghost=False)

        add_notes_to_track(track, kick_notes, channel=channel)
        main_hits = sum(1 for n in kick_notes if not n.get("is_ghost"))
        ghost_hits = sum(1 for n in kick_notes if n.get("is_ghost"))

    if output_path is None:
        if kit_artist_key and kit_artist_key in ARTIST_RHYTHM_PROFILES:
            output_dir = SCRIPT_DIR / "output" / ARTIST_RHYTHM_PROFILES[kit_artist_key]["stem"]
        else:
            output_dir = SCRIPT_DIR / "output"
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = build_timestamped_filename(seq_name, directory=output_dir)

    saved_paths = seq.save(output_path, copy_to_daws=True)
    return saved_paths, main_hits, ghost_hits


def generate_all_artist_kicks(
    bpm: Optional[float] = None,
    note: int = 36,
    total_bars: int = 4,
    humanize: bool = True,
    seed: Optional[int] = None,
) -> Dict[str, Tuple[List[Path], int, int]]:
    """Genera los 12 patrones de bombo específicos de cada artista del catálogo."""
    results: Dict[str, Tuple[List[Path], int, int]] = {}
    for idx, key in enumerate(ARTIST_RHYTHM_PROFILES):
        style_seed = (seed + idx * 101) if seed is not None else None
        results[key] = generate_acid_kick(
            bpm=bpm,
            note=note,
            total_bars=total_bars,
            artist_style=key,
            humanize=humanize,
            seed=style_seed,
        )
    return results


def print_kick_report(seed: int = 42) -> None:
    """Imprime las firmas de bombo por artista y su matriz de similitud rítmica."""
    patrones: Dict[str, List[dict]] = {}
    print("=" * 86)
    print("  FIRMAS DE ACID KICK POR ARTISTA EN MIDI_CORE - COMPÁS A / B Y FRASE")
    print("=" * 86)
    for key, cfg in ARTIST_RHYTHM_PROFILES.items():
        notes, mains, ghosts = build_artist_kick_notes(
            artist_key=key, total_bars=4, humanize=False, seed=seed
        )
        patrones[key] = notes
        ka = cfg["kick_a"].replace(".", "·")
        kb = cfg["kick_b"].replace(".", "·")
        kp = cfg.get("kick_phrase", "ABAB")
        avg_dur = int(round(sum(n["dur"] for n in notes) / max(1, len(notes))))
        print(f"  {key:<20} A:{ka}  B:{kb}  {kp}  hits:{mains + ghosts:>2} (M:{mains:>2}/G:{ghosts:>2})  dur:{avg_dur:>4}t")

    print("\n" + "=" * 86)
    print("  REJILLA DE ATAQUES DEL KICK SOBRE EL LOOP DE 4 COMPASES")
    print("=" * 86)
    for key, notes in patrones.items():
        print(f"  {key:<20} {format_onset_grid(notes, steps=64)}")

    pares = rhythm_report(patrones, steps=64)
    sims = [s for s, _, _ in pares]
    media = sum(sims) / len(sims)
    maxima = sims[0]
    identicos = [(a, b) for s, a, b in pares if s >= 0.999]

    print("\n" + "=" * 86)
    print("  SIMILITUD RÍTMICA ENTRE KICKS DE ARTISTAS (1.000 = el mismo bombo)")
    print("=" * 86)
    print("  Los pares más parecidos:")
    for sim, a, b in pares[:6]:
        print(f"    {sim:.3f}  {a} ~ {b}")
    print(f"\n  Máxima similitud: {maxima:.3f} | Media: {media:.3f}")
    print(f"  Pares idénticos:  {len(identicos)}")
    print("=" * 86)


def main():
    parser = argparse.ArgumentParser(description="Generador de Kick Hard Techno / Acid dinámico para Bitwig Studio y REAPER")
    parser.add_argument("--bpm", type=float, default=None, help="Tempo en BPM (default: propio del artista o 155.0)")
    parser.add_argument("--note", type=str, default="36", help="Nota MIDI del Kick (default: 36 / C1)")
    parser.add_argument("--bars", type=int, default=4, help="Cantidad de compases (default: 4)")
    parser.add_argument("--style", type=str, default="hybrid", choices=KICK_STYLES,
                        help="Estilo genérico de Hard Techno: hybrid, rolling, syncopated, stutter, offbeat_push, predrop_break")
    parser.add_argument("--artist", type=str, default=None,
                        choices=list(ARTIST_RHYTHM_PROFILES.keys()) + ["all"],
                        help="Generar el patrón de bombo específico de un artista (o 'all' para los 12)")
    parser.add_argument("--report", action="store_true", help="Mostrar firmas de bombo por artista y similitud rítmica")
    parser.add_argument("--no-ghosts", action="store_true", help="Desactivar ghost kicks / rumble")
    parser.add_argument("--no-fill", action="store_true", help="Desactivar redoble final")
    parser.add_argument("--no-humanize", action="store_true", help="Desactivar humanización de micro-timing y velocity")
    parser.add_argument("--seed", type=int, default=None, help="Semilla para reproducir una toma concreta")
    parser.add_argument("--output", type=str, default=None, help="Ruta de guardado para el archivo .mid")

    args = parser.parse_args()

    if args.report:
        print_kick_report(seed=args.seed if args.seed is not None else 42)
        return

    try:
        note_midi = int(args.note)
    except ValueError:
        note_midi = note_name_to_midi(args.note)

    if args.artist == "all":
        pack = generate_all_artist_kicks(
            bpm=args.bpm,
            note=note_midi,
            total_bars=args.bars,
            humanize=not args.no_humanize,
            seed=args.seed,
        )
        print("=" * 72)
        print("  ACID KICK ARTISTS - PACK COMPLETO DE 12 ESTILOS")
        print("=" * 72)
        for key, (paths, mains, ghosts) in pack.items():
            cfg = ARTIST_RHYTHM_PROFILES[key]
            used_bpm = args.bpm if args.bpm is not None else cfg["bpm"]
            print(f"\n[OK] {key} ({cfg['artist']}, {used_bpm:.0f} BPM): {mains + ghosts} hits (M:{mains}/G:{ghosts})")
            for p in paths:
                print(f"  -> {p}")
        return

    saved_paths, mains, ghosts = generate_acid_kick(
        bpm=args.bpm,
        note=note_midi,
        total_bars=args.bars,
        style=args.style,
        artist_style=args.artist,
        enable_ghosts=not args.no_ghosts,
        enable_fill=not args.no_fill,
        humanize=not args.no_humanize,
        seed=args.seed,
        output_path=args.output,
    )

    label = args.artist.upper() if args.artist else args.style.upper()
    print(f"\n[OK] Kick Hard Techno ({label}) generado:")
    print(f"  • Compases: {args.bars} ({args.bars * 4} beats)")
    print(f"  • Kicks principales: {mains} | Ghost/Rumble: {ghosts} | Nota: {note_midi}")
    for p in saved_paths:
        print(f"  -> {p}")


if __name__ == "__main__":
    main()
