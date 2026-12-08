#!/usr/bin/env python3
"""
generate_all.py - Generador maestro de Replicant Pattern Acid Gen (Bitwig Studio y REAPER).
Genera el kit completo o patrones individuales y los exporta a las carpetas de Bitwig Studio y/o REAPER.
Soporta detección y configuración por sistema operativo (macOS / Linux / Windows).

Uso:
    python3 generate_all.py
    python3 generate_all.py --bpm 135 --root 46 --variations 1
    python3 generate_all.py --bpm 155 --root 50 --variations 3
    python3 generate_all.py --daw reaper
    python3 generate_all.py --pad-style all --lead-style all   # pads y leads para ReplicantWave
    python3 generate_all.py --artist-style dax_j --set-name DaxJ_145   # nombres sin colisión
    python3 generate_all.py --configure
    python3 generate_all.py --bitwig-dir "/ruta" --reaper-dir "/ruta"
"""

import sys
import argparse
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from midi_core import (
    get_current_os,
    get_os_display_name,
    get_library_dir,
    set_library_dir,
    get_active_daws,
    set_active_daws,
    DAWS,
    prompt_and_configure_clips_dir,
    note_name_to_midi,
    get_timestamp_prefix,
    build_timestamped_filename,
    sanitize_tag,
    KitNamer,
)
from BassAcid import generate_bass_acid, DEFAULT_OUTPUT_STEM as BASS_ROLLING_STEM
from BassAcid_Aggressive import generate_bass_acid_aggressive, DEFAULT_OUTPUT_STEM as BASS_AGGRESSIVE_STEM
from BassAcid_Blade import generate_bass_acid_blade, DEFAULT_OUTPUT_STEM as BASS_BLADE_STEM
from BassAcid_Rush import generate_bass_acid_rush, default_output_stem as rush_output_stem
from BassAcid_GiveMeAcid import (
    generate_bass_acid_give_me_acid,
    default_output_stem as give_me_acid_output_stem,
    DEFAULT_OUTPUT_STEM as BASS_GIVE_ME_ACID_STEM
)
from BassAcid_Artists import (
    generate_bass_acid_artist,
    default_output_stem as artist_output_stem,
    ARTIST_STYLES,
)
from pad_pattern import (
    generate_pad_pattern,
    default_output_stem as pad_output_stem,
    PAD_STYLES,
)
from lead_pattern import (
    generate_lead_pattern,
    default_output_stem as lead_output_stem,
    LEAD_STYLES,
)
from acid_kick_pattern import generate_acid_kick, default_output_stem as kick_output_stem
from acid_hat_pattern import generate_acid_hat, DEFAULT_OUTPUT_STEM as HAT_STEM


def resolve_output(
    stem: str,
    suffix: str,
    output_dir: Path,
    timestamp: str,
    use_timestamp: bool,
    namer: "KitNamer" = None,
) -> Path:
    """
    Resuelve la ruta de salida de un clip del kit.

    Con `namer` el nombre lleva etiqueta de set y correlativo
    (`YYYYMMDDHHMM_<Set>_<NN>_<stem>.mid`), lo que evita que dos sets del mismo
    minuto compartan archivos. Sin `namer` se mantiene el nombre canónico de
    siempre (`YYYYMMDDHHMM_<stem>.mid`).
    """
    name = f"{stem}{suffix}"
    if namer is not None:
        return namer.path_for(name)
    if use_timestamp:
        return build_timestamped_filename(name, directory=output_dir, timestamp=timestamp)
    return output_dir / f"{name}.mid"


def generate_full_kit(
    bpm: float = None,
    root_midi: int = None,
    variations: int = 1,
    use_timestamp: bool = True,
    bitwig_dir: str = None,
    reaper_dir: str = None,
    kick_style: str = None,
    include_rush: bool = True,
    rush_style: str = "rolling",
    include_give_me_acid: bool = True,
    give_me_acid_style: str = "driving_lead",
    include_artist: bool = True,
    artist_style: str = "dax_j",
    pad_style: str = "auto",
    lead_style: str = "auto",
    set_name: str = None,
):
    if bitwig_dir:
        set_library_dir("bitwig", bitwig_dir)
    if reaper_dir:
        set_library_dir("reaper", reaper_dir)

    # Si se pide generar 'all' artistas, generar un kit completo independiente para cada uno
    if include_artist and artist_style == "all":
        print("=" * 68)
        print(f"   GENERANDO KITS COMPLETOS PARA LOS {len(ARTIST_STYLES)} ARTISTAS")
        print("=" * 68)
        for a_key in ARTIST_STYLES:
            generate_full_kit(
                bpm=bpm,
                root_midi=root_midi,
                variations=variations,
                use_timestamp=use_timestamp,
                kick_style=kick_style,
                include_rush=include_rush,
                rush_style=rush_style,
                include_give_me_acid=include_give_me_acid,
                give_me_acid_style=give_me_acid_style,
                include_artist=True,
                artist_style=a_key,
                pad_style=pad_style,
                lead_style=lead_style,
                set_name=None,
            )
        return

    # Si hay un artista específico seleccionado y no se forzaron BPM/raíz/kick,
    # usar el tempo, tónica y estilo de bombo investigados para ese artista.
    artist_cfg = ARTIST_STYLES.get(artist_style) if include_artist else None
    if bpm is None:
        bpm = float(artist_cfg["bpm"]) if artist_cfg else 155.0
    if root_midi is None:
        root_midi = int(artist_cfg["root"]) if artist_cfg else 50
    if kick_style is None:
        kick_style = str(artist_cfg.get("kick_style", "hybrid")) if artist_cfg else "hybrid"

    output_dir = SCRIPT_DIR / "output"
    if artist_cfg:
        output_dir = output_dir / artist_cfg["stem"]
    output_dir.mkdir(parents=True, exist_ok=True)

    os_name = get_current_os()
    os_display = get_os_display_name(os_name)

    artist_count = 1 if (include_artist and artist_style != "none") else 0

    # Resolver pad_style
    if pad_style == "none":
        pad_keys = []
    elif pad_style == "all":
        pad_keys = list(PAD_STYLES)
    elif pad_style == "auto":
        pad_keys = [artist_cfg.get("pad_style", "matrix_dark") if artist_cfg else "matrix_dark"]
    else:
        pad_keys = [pad_style]
    pad_count = len(pad_keys)

    # Resolver lead_style
    if lead_style == "none":
        lead_keys = []
    elif lead_style == "all":
        lead_keys = list(LEAD_STYLES)
    elif lead_style == "auto":
        lead_keys = [artist_cfg.get("lead_style", "combat_lead") if artist_cfg else "combat_lead"]
    else:
        lead_keys = [lead_style]
    lead_count = len(lead_keys)

    total_tracks = (
        5 + (1 if include_rush else 0) + (1 if include_give_me_acid else 0)
        + artist_count + pad_count + lead_count
    )

    # Etiqueta del set: explícita (--set-name) o derivada del artista seleccionado.
    if set_name is None:
        if include_artist and artist_style not in ("none", "all"):
            set_name = ARTIST_STYLES[artist_style]["stem"]
        elif include_artist and artist_style == "all":
            set_name = "Artists"
        else:
            set_name = "Kit"
    set_tag = sanitize_tag(set_name) or "Kit"

    print("=" * 68)
    print("   REPLICANT PATTERN ACID GEN")
    print("=" * 68)
    print(f"Sistema Operativo: {os_display} ({os_name})")
    print(f"Tempo: {bpm} BPM | Nota Raíz: {root_midi} | Variaciones: {variations}")
    print(f"Pistas por kit:    {total_tracks}")
    print(f"Estilo de Kick:    {kick_style.upper()} (Compases de 4 dinámicos)")
    print(f"Destino local:     {output_dir}")
    print(f"Etiqueta del set:  {set_tag}")
    for daw in get_active_daws():
        print(f"Destino {DAWS[daw] + ':':<15}{get_library_dir(daw)}")
    print()

    for v in range(1, variations + 1):
        suffix = f"_var{v}" if variations > 1 else ""
        ts = get_timestamp_prefix() if use_timestamp else ""
        # Con use_timestamp=False se mantiene el nombre canónico sin fecha (modo API),
        # sin correlativo: así no cambia el contrato de quien ya usaba ese modo.
        namer = KitNamer(directory=output_dir, tag=set_tag, timestamp=ts) if use_timestamp else None

        print(f"--- [Variación {v}/{variations}] Generando archivos MIDI ---")
        idx = 1

        # 1. BassAcid Give Me Acid (Marie Vaunt & A*S*Y*S style)
        if include_give_me_acid:
            gma_out = resolve_output(give_me_acid_output_stem(give_me_acid_style), suffix, output_dir, ts, use_timestamp, namer)
            gma_paths, gma_notes = generate_bass_acid_give_me_acid(
                bpm=bpm,
                root_note=root_midi,
                style=give_me_acid_style,
                total_bars=4,
                output_path=gma_out
            )
            print(f"  [{idx}/{total_tracks}] {gma_out.name} ({gma_notes} notas - Give Me Acid {give_me_acid_style})")
            idx += 1

        # 2. BassAcid (Rolling 303)
        b1_out = resolve_output(BASS_ROLLING_STEM, suffix, output_dir, ts, use_timestamp, namer)
        b1_paths, b1_notes = generate_bass_acid(
            bpm=bpm,
            root_note=root_midi,
            total_bars=4,
            output_path=b1_out
        )
        print(f"  [{idx}/{total_tracks}] {b1_out.name} ({b1_notes} notas)")
        idx += 1

        # 3. BassAcid Aggressive (Marie Vaunt style)
        b2_out = resolve_output(BASS_AGGRESSIVE_STEM, suffix, output_dir, ts, use_timestamp, namer)
        b2_paths, b2_notes = generate_bass_acid_aggressive(
            bpm=bpm,
            root_note=root_midi,
            total_bars=4,
            output_path=b2_out
        )
        print(f"  [{idx}/{total_tracks}] {b2_out.name} ({b2_notes} notas)")
        idx += 1

        # 4. BassAcid Blade (16 notas, acid techno estilo Blade)
        b3_out = resolve_output(BASS_BLADE_STEM, suffix, output_dir, ts, use_timestamp, namer)
        b3_paths, b3_notes = generate_bass_acid_blade(
            bpm=bpm,
            root_note=root_midi,
            output_path=b3_out
        )
        print(f"  [{idx}/{total_tracks}] {b3_out.name} ({b3_notes} notas)")
        idx += 1

        # 5. Acid Kick (Hard Techno dinámico según artista o estilo)
        active_kick_artist = artist_style if (include_artist and artist_style in ARTIST_STYLES) else None
        k_out = resolve_output(
            kick_output_stem(kick_style, 4, artist_style=active_kick_artist),
            suffix, output_dir, ts, use_timestamp, namer
        )
        k_paths, k_main, k_ghost = generate_acid_kick(
            bpm=bpm,
            note=36,
            total_bars=4,
            style=kick_style,
            artist_style=active_kick_artist,
            output_path=k_out
        )
        print(f"  [{idx}/{total_tracks}] {k_out.name} ({k_main + k_ghost} hits)")
        idx += 1

        # 6. Acid Hi-Hats (Offbeat + Rolling)
        h_out = resolve_output(HAT_STEM, suffix, output_dir, ts, use_timestamp, namer)
        h_paths, h_hits = generate_acid_hat(
            bpm=bpm,
            note=42,
            output_path=h_out
        )
        print(f"  [{idx}/{total_tracks}] {h_out.name} ({h_hits} hits)")
        idx += 1

        # 7. BassAcid Rush (KI/KI @ Elementenstraat 1:17:04 style)
        if include_rush:
            r_out = resolve_output(rush_output_stem(rush_style), suffix, output_dir, ts, use_timestamp, namer)
            r_paths, r_notes = generate_bass_acid_rush(
                bpm=bpm,
                root_note=root_midi,
                style=rush_style,
                total_bars=4,
                output_path=r_out
            )
            print(f"  [{idx}/{total_tracks}] {r_out.name} ({r_notes} notas - Estilo {rush_style})")
            idx += 1

        # 8. BassAcid Artists (estilos inspirados en artistas Acid / Hard)
        if include_artist and artist_style != "none":
            artist_keys = list(ARTIST_STYLES) if artist_style == "all" else [artist_style]
            for key in artist_keys:
                a_out = resolve_output(artist_output_stem(key), suffix, output_dir, ts, use_timestamp, namer)
                a_paths, a_notes = generate_bass_acid_artist(
                    style=key,
                    bpm=bpm,
                    root_note=root_midi,
                    total_bars=4,
                    output_path=a_out,
                )
                print(f"  [{idx}/{total_tracks}] {a_out.name} ({a_notes} notas - {ARTIST_STYLES[key]['artist']})")
                idx += 1

        # 9. Pads para ReplicantWave (acordes sostenidos)
        for key in pad_keys:
            p_out = resolve_output(pad_output_stem(key), suffix, output_dir, ts, use_timestamp, namer)
            p_paths, p_notes = generate_pad_pattern(
                style=key,
                bpm=bpm,
                root_note=root_midi,
                total_bars=8,
                output_path=p_out,
            )
            print(f"  [{idx}/{total_tracks}] {p_out.name} ({p_notes} notas - Pad {PAD_STYLES[key]['preset']})")
            idx += 1

        # 10. Leads para ReplicantWave (línea monofónica + 64-step snippet)
        for key in lead_keys:
            l_out = resolve_output(lead_output_stem(key), suffix, output_dir, ts, use_timestamp, namer)
            l_paths, l_notes, _info = generate_lead_pattern(
                style=key,
                bpm=bpm,
                root_note=root_midi,
                total_bars=4,
                export_replicantwave=True,
                output_path=l_out,
            )
            print(f"  [{idx}/{total_tracks}] {l_out.name} ({l_notes} notas - Lead {LEAD_STYLES[key]['preset']})")
            idx += 1
        print()

    print("[COMPLETADO] Todos los clips MIDI están disponibles:")
    if "bitwig" in get_active_daws():
        print("  • Bitwig Studio: navegador lateral -> 'My Library' / 'Clips' -> 'Acid_Sequences'")
    if "reaper" in get_active_daws():
        print("  • REAPER: Media Explorer (View -> Media explorer) -> carpeta 'Acid_Sequences'")
    print(f"  • Copia local: {output_dir}")
    print("=" * 68)


def main():
    parser = argparse.ArgumentParser(description="Replicant Pattern Acid Gen: kit completo para Bitwig Studio y REAPER")
    parser.add_argument("--bpm", type=float, default=None, help="Tempo en BPM (default: propio del artista o 155.0)")
    parser.add_argument("--root", type=str, default=None, help="Nota raíz MIDI o nombre (default: propia del artista o 50 / D3)")
    parser.add_argument("--variations", type=int, default=1, help="Número de variaciones a generar (default: 1)")
    parser.add_argument("--kick-style", type=str, default=None,
                        choices=["hybrid", "rolling", "syncopated", "stutter", "offbeat_push", "predrop_break"],
                        help="Estilo del Kick: hybrid, rolling, syncopated, stutter, offbeat_push, predrop_break")
    parser.add_argument("--give-me-acid-style", type=str, default="driving_lead",
                        choices=["driving_lead", "call_response", "squelch_roller", "climax_drop"],
                        help="Estilo para BassAcid Give Me Acid (Marie Vaunt & A*S*Y*S): driving_lead, call_response, squelch_roller, climax_drop")
    parser.add_argument("--no-give-me-acid", action="store_true", help="Omitir generación del patrón BassAcid Give Me Acid")
    parser.add_argument("--rush-style", type=str, default="rolling",
                        choices=["rolling", "melodic_hook", "octave_screamer", "climax_drop"],
                        help="Estilo para BassAcid Rush (KI/KI 1:17:04): rolling, melodic_hook, octave_screamer, climax_drop")
    parser.add_argument("--no-rush", action="store_true", help="Omitir generación del patrón BassAcid Rush")
    parser.add_argument("--artist-style", type=str, default="dax_j",
                        choices=list(ARTIST_STYLES.keys()) + ["all", "none"],
                        help="Estilo de artista Acid/Hard (default: dax_j) o 'all'/'none'")
    parser.add_argument("--no-artist", action="store_true", help="Omitir generación del patrón de artista")
    parser.add_argument(
        "--set-name", type=str, default=None,
        help="Etiqueta del set en los nombres (default: derivada del artista, p. ej. DaxJ)",
    )
    parser.add_argument("--pad-style", type=str, default="auto",
                        choices=list(PAD_STYLES.keys()) + ["auto", "all", "none"],
                        help="Pad para ReplicantWave (default: auto [estilo del artista], 'all' para los 7, o 'none')")
    parser.add_argument("--lead-style", type=str, default="auto",
                        choices=list(LEAD_STYLES.keys()) + ["auto", "all", "none"],
                        help="Lead para ReplicantWave (default: auto [estilo del artista], 'all' para los 8, o 'none')")
    parser.add_argument("--configure", action="store_true", help="Preguntar y configurar las carpetas de clips de cada DAW")
    parser.add_argument("--daw", choices=[*DAWS, "both"], default=None,
                        help="DAW de destino en esta ejecución (default: lo guardado en daw_config.json)")
    parser.add_argument("--bitwig-dir", "--clips-dir", dest="bitwig_dir", default=None, help="Carpeta de clips de Bitwig (se guarda)")
    parser.add_argument("--reaper-dir", default=None, help="Carpeta de clips de REAPER (se guarda)")

    args = parser.parse_args()

    if args.daw:
        set_active_daws(list(DAWS) if args.daw == "both" else [args.daw])

    if args.configure:
        for daw in get_active_daws():
            prompt_and_configure_clips_dir(daw)
        return

    root_midi = None
    if args.root is not None:
        try:
            root_midi = int(args.root)
        except ValueError:
            root_midi = note_name_to_midi(args.root)

    generate_full_kit(
        bpm=args.bpm,
        root_midi=root_midi,
        variations=args.variations,
        bitwig_dir=args.bitwig_dir,
        reaper_dir=args.reaper_dir,
        kick_style=args.kick_style,
        include_rush=(not args.no_rush),
        rush_style=args.rush_style,
        include_give_me_acid=(not args.no_give_me_acid),
        give_me_acid_style=args.give_me_acid_style,
        include_artist=(not args.no_artist),
        artist_style=args.artist_style,
        pad_style=args.pad_style,
        lead_style=args.lead_style,
        set_name=args.set_name,
    )


if __name__ == "__main__":
    main()
