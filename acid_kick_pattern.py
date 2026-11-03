#!/usr/bin/env python3
"""
acid_kick_pattern.py - Generador de Kick dinámico estilo Hard Techno / Acid para Bitwig Studio.
Permite generar frases estructuradas en compases de 4 con múltiples variaciones de Hard Techno:
- Rolling Rumble (Hard Techno moderno / Klangkuenstler / Verknipt)
- Industrial Sincopado (Kicks dobles y acentos cruzados)
- Schranz / Stutter Ametralladora (Redobles en fusas 32nds)
- Reverse / Offbeat Push (Empuje en contratiempos)
- Pre-Drop Break (Parada de compás 4 con silencio antes de caer)
- Híbrido / Máxima Dinámica (Evolución de 4 compases con variaciones compás a compás)

Uso:
    python3 acid_kick_pattern.py
    python3 acid_kick_pattern.py --style syncopated --bars 4
    python3 acid_kick_pattern.py --style stutter --bpm 155
"""

import sys
import random
import argparse
from pathlib import Path
from typing import List, Tuple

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
    add_notes_to_track,
)

# Estilos disponibles de Hard Techno
KICK_STYLES = [
    "hybrid",         # 1. Híbrido dinámico: compás a compás evolucionando
    "rolling",        # 2. Rolling Rumble: galope constante de semicorcheas
    "syncopated",     # 3. Industrial Sincopado: bombos dobles y acentos cruzados
    "stutter",        # 4. Schranz / Ametralladora: redobles rápidos en fusas (32nds)
    "offbeat_push",   # 5. Offbeat Push: empuje con acentos en contratiempo
    "predrop_break",  # 6. Pre-Drop Break: parada dramática al final del compás 4
]


def default_output_stem(style: str = "hybrid", total_bars: int = 4) -> str:
    """
    Nombre canónico de salida (sin timestamp) para un estilo y nº de compases dados.
    Fuente única del nombre: lo usan este script, generate_all.py y gui_generator.py.
    """
    style_clean = style.lower().strip()
    if style_clean not in KICK_STYLES:
        style_clean = "hybrid"
    return f"Acid_Kick_{style_clean.capitalize()}_{total_bars}Bars"


def generate_acid_kick(
    bpm: float = 155.0,
    note: int = 36,  # MIDI 36 (C1 - Bombo estándar Drum Machine / Sampler)
    total_bars: int = 4,
    style: str = "hybrid",
    main_vol: int = 127,
    ghost_vol: int = 62,
    enable_ghosts: bool = True,
    enable_fill: bool = True,
    humanize: bool = True,
    seed: int = None,
    output_path: str = None,
    channel: int = 0,
) -> Tuple[List[Path], int, int]:
    """
    Genera una secuencia MIDI de bombo Hard Techno de 4 compases (o múltiplos)
    con dinámica avanzada, variaciones rítmicas y micro-timing.
    """
    if seed is not None:
        random.seed(seed)

    style_clean = style.lower().strip()
    if style_clean not in KICK_STYLES:
        style_clean = "hybrid"

    seq_name = default_output_stem(style_clean, total_bars)
    seq = MidiSequence(name=seq_name, bpm=bpm)
    track = seq.track

    # Si el archivo pertenece a un set de artista, adaptar el estilo de rumble/fill
    # al perfil rítmico investigado de ese artista en midi_core.
    kit_artist_key = resolve_artist_key(str(output_path)) if output_path else None
    artist_cfg = ARTIST_RHYTHM_PROFILES.get(kit_artist_key) if kit_artist_key else None
    effective_style = artist_cfg.get("kick_style", style_clean) if (artist_cfg and style_clean == "hybrid") else style_clean
    artist_swing = artist_cfg.get("swing", 0.0) if artist_cfg else 0.0

    main_hits = 0
    ghost_hits = 0
    kick_notes: List[dict] = []

    def add_kick(tick: int, velocity: int, duration_ratio: float = 0.8, is_ghost: bool = False):
        nonlocal main_hits, ghost_hits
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

        if is_ghost:
            ghost_hits += 1
        else:
            main_hits += 1

    # =========================================================================
    # GENERACIÓN DE KICKS POR COMPÁS (ESTRUCTURA DE 4 COMPASES DINÁMICOS)
    # =========================================================================
    for bar in range(total_bars):
        bar_idx = bar % 4  # Índice cíclico del compás dentro de la frase de 4
        bar_tick = bar * TICKS_PER_BAR
        is_last_bar_of_phrase = (bar_idx == 3) or (bar == total_bars - 1)

        # ---------------------------------------------------------------------
        # A. KICKS PRINCIPALES 4-ON-THE-FLOOR (Beats 1, 2, 3, 4)
        # ---------------------------------------------------------------------
        beat_velocities = [
            main_vol,
            int(main_vol * 0.96),
            int(main_vol * 0.99),
            int(main_vol * 0.95),
        ]

        for beat in range(4):
            if effective_style == "predrop_break" and is_last_bar_of_phrase and beat >= 2:
                continue

            if enable_fill and is_last_bar_of_phrase and beat == 3 and effective_style in ["stutter", "hybrid", "rolling", "syncopated"]:
                continue

            beat_tick = bar_tick + (beat * 4) * TICKS_PER_16TH
            add_kick(beat_tick, beat_velocities[beat], duration_ratio=0.85, is_ghost=False)

        # ---------------------------------------------------------------------
        # B. GHOST KICKS, RUMBLE Y GALOPES ESPECÍFICOS SEGÚN ESTILO / ARTISTA
        # ---------------------------------------------------------------------
        if enable_ghosts:
            if artist_cfg is not None:
                # Rumble guiado por el esqueleto rítmico del artista (evita que dos artistas
                # tengan el mismo patrón de bombo dentro de sus kits)
                phrase = artist_cfg.get("phrase", "ABAB")
                skel = artist_cfg["skeleton_a"] if phrase[bar_idx] == "A" else artist_cfg["skeleton_b"]
                for step in range(16):
                    if step % 4 == 0:
                        continue  # ya cubierto por el 4x4 principal
                    if enable_fill and is_last_bar_of_phrase and step >= 12:
                        continue
                    ch = skel[step]
                    sw = int(round(TICKS_PER_16TH * artist_swing)) if (artist_swing and step % 2 == 1) else 0
                    s_tick = bar_tick + step * TICKS_PER_16TH + sw
                    if ch in ("X", "s", "r"):
                        add_kick(s_tick, min(115, ghost_vol + 14), duration_ratio=0.55, is_ghost=True)
                    elif ch == "g":
                        add_kick(s_tick, max(35, ghost_vol - 8), duration_ratio=0.42, is_ghost=True)
            elif effective_style == "rolling" or (effective_style == "hybrid" and bar_idx in [0, 2]):
                # ROLLING RUMBLE: empuje continuo en semicorcheas 2, 3 y 4 de cada tiempo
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

            elif effective_style == "syncopated" or (effective_style == "hybrid" and bar_idx == 1):
                sync_steps = [6, 14]
                for s in sync_steps:
                    if random.random() > 0.20:
                        s_tick = bar_tick + s * TICKS_PER_16TH
                        add_kick(s_tick, int(main_vol * 0.90), duration_ratio=0.70, is_ghost=False)

                for s in [3, 7, 11]:
                    if random.random() > 0.30:
                        s_tick = bar_tick + s * TICKS_PER_16TH
                        add_kick(s_tick, ghost_vol, duration_ratio=0.50, is_ghost=True)

            elif effective_style == "offbeat_push":
                for beat in range(4):
                    s_tick = bar_tick + (beat * 4 + 2) * TICKS_PER_16TH
                    add_kick(s_tick, int(main_vol * 0.88), duration_ratio=0.75, is_ghost=False)

            elif effective_style == "stutter":
                if bar_idx in [1, 3]:
                    for step_idx in [12, 13, 14, 15]:
                        s_tick = bar_tick + step_idx * TICKS_PER_16TH
                        v = int(ghost_vol + (step_idx - 11) * 15)
                        add_kick(s_tick, min(127, v), duration_ratio=0.55, is_ghost=(step_idx < 14))

        # ---------------------------------------------------------------------
        # C. REDOBLES Y REMATES EN EL COMPÁS 4 (O CADA 4 COMPASES)
        # ---------------------------------------------------------------------
        if enable_fill and is_last_bar_of_phrase:
            if effective_style in ["stutter", "hybrid"]:
                fill_start = bar_tick + 12 * TICKS_PER_16TH
                for f_idx in range(8):
                    f_tick = fill_start + f_idx * TICKS_PER_32ND
                    f_vol = int(85 + (f_idx / 7.0) * 42)
                    add_kick(f_tick, f_vol, duration_ratio=0.45, is_ghost=(f_idx < 4))

            elif effective_style in ["rolling", "syncopated"]:
                accel_steps = [(10, 105), (12, 112), (13, 118), (14, 124), (15, 127)]
                for step_idx, v in accel_steps:
                    s_tick = bar_tick + step_idx * TICKS_PER_16TH
                    add_kick(s_tick, v, duration_ratio=0.60, is_ghost=False)

            elif effective_style == "predrop_break":
                pass

    add_notes_to_track(track, kick_notes, channel=channel)
    main_hits = sum(1 for n in kick_notes if not n.get("is_ghost"))
    ghost_hits = sum(1 for n in kick_notes if n.get("is_ghost"))

    # Guardar archivo MIDI
    if output_path is None:
        output_dir = SCRIPT_DIR / "output"
        out_name = default_output_stem(style_clean, total_bars)
        output_path = build_timestamped_filename(out_name, directory=output_dir)

    saved_paths = seq.save(output_path, copy_to_bitwig=True)
    return saved_paths, main_hits, ghost_hits


def main():
    parser = argparse.ArgumentParser(description="Generador de Kick Hard Techno dinámico (compases de 4) para Bitwig Studio")
    parser.add_argument("--bpm", type=float, default=155.0, help="Tempo en BPM (default: 155.0)")
    parser.add_argument("--note", type=str, default="36", help="Nota MIDI del Kick (default: 36 / C1)")
    parser.add_argument("--bars", type=int, default=4, help="Cantidad de compases (default: 4)")
    parser.add_argument("--style", type=str, default="hybrid", choices=KICK_STYLES,
                        help="Estilo/variación de Hard Techno: hybrid, rolling, syncopated, stutter, offbeat_push, predrop_break")
    parser.add_argument("--no-ghosts", action="store_true", help="Desactivar ghost kicks / rumble")
    parser.add_argument("--no-fill", action="store_true", help="Desactivar redoble final")
    parser.add_argument("--no-humanize", action="store_true", help="Desactivar humanización de micro-timing y velocity")
    parser.add_argument("--output", type=str, default=None, help="Ruta de guardado para el archivo .mid")

    args = parser.parse_args()

    try:
        note_midi = int(args.note)
    except ValueError:
        note_midi = note_name_to_midi(args.note)

    saved_paths, mains, ghosts = generate_acid_kick(
        bpm=args.bpm,
        note=note_midi,
        total_bars=args.bars,
        style=args.style,
        enable_ghosts=not args.no_ghosts,
        enable_fill=not args.no_fill,
        humanize=not args.no_humanize,
        output_path=args.output
    )

    print(f"\n[OK] Kick Hard Techno ({args.style.upper()}) generado:")
    print(f"  • Estilo: {args.style} | Compases: {args.bars} ({args.bars * 4} beats)")
    print(f"  • Kicks principales: {mains} | Ghost/Rumble: {ghosts} | Nota: {note_midi}")
    for p in saved_paths:
        print(f"  -> {p}")


if __name__ == "__main__":
    main()
