#!/usr/bin/env python3
"""
lead_pattern.py - Patrones de LEAD (línea monofónica) para ReplicantWave.

Diseñado para los presets de la categoría **Lead** del sintetizador
`PROCESOS/ReplicantWave` (Neon Blade 2049, Overclocked Sync Screamer, Nightside
Razor Lead, Laser Katana, Neon Samurai Lead, Void Screamer Lead, Cyberpunk 2077
Combat Lead, Extra Terra Cyber Lead).

Qué genera
----------
Líneas monofónicas de 4 compases con slides (gate > 1.0, legato 303) y acentos
por velocidad. Cada estilo trae su propio motivo, registro y tempo sugeridos.

Además, con `--replicantwave` el patrón se traduce al **secuenciador interno de 64
pasos** del sintetizador y se escribe un fragmento Rust listo para pegar en
`src/presets/factory.rs`:

    create_default_steps(&[
        (0, 110, true, false, true),
        ...
    ])

El secuenciador es monofónico y su paso es un offset de -24..+24 semitonos sobre
la nota raíz, así que la exportación cuantiza a semicorcheas (o fusas si el
motivo las usa), colapsa notas simultáneas y recorta offsets fuera de rango
avisando de cuántos recortes hubo.

Uso:
    python3 lead_pattern.py --list
    python3 lead_pattern.py
    python3 lead_pattern.py --style sync_screamer --bpm 140 --root A3
    python3 lead_pattern.py --style laser_katana --replicantwave
    python3 lead_pattern.py --style all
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
    TICKS_PER_32ND,
    TICKS_PER_BAR,
    note_name_to_midi,
    midi_to_note_name,
    build_timestamped_filename,
    resolve_same_pitch_overlaps,
    add_notes_to_track,
)

# Límites del secuenciador de ReplicantWave (Step::note_offset es i8 de -24..+24).
SEQ_MIN_OFFSET = -24
SEQ_MAX_OFFSET = 24
SEQ_MAX_STEPS = 64

# Nombres de SeqRate en el orden del índice `seq_rate` del preset.
SEQ_RATE_NAMES = ("1/4", "1/8", "1/8T", "1/16", "1/16T", "1/16D", "1/32")
SEQ_RATE_16TH = 3
SEQ_RATE_32ND = 6

# ---------------------------------------------------------------------------
# Estilos de lead
# ---------------------------------------------------------------------------
# phrase: lista de (inicio en semicorcheas, offset en semitonos, duración en
# semicorcheas, velocidad, slide). El inicio admite medios pasos para fusas.
# La frase se repite en bucle hasta cubrir los compases pedidos.
LEAD_STYLES: Dict[str, Dict[str, Any]] = {
    "neon_blade": {
        "preset": "Neon Blade 2049",
        "label": "Heroic Synth Lead",
        "bpm": 100.0,
        "root": 60,  # C4
        "phrase_len": 32,
        "phrase": [
            (0, 0, 6, 108, False),
            (6, 7, 2, 96, False),
            (8, 12, 6, 118, True),
            (14, 10, 2, 100, False),
            (16, 15, 4, 112, True),
            (20, 12, 2, 104, False),
            (22, 10, 2, 98, False),
            (24, 7, 6, 110, False),
            (30, 3, 2, 96, False),
        ],
        "desc": "Notas largas y saltos de 5ª/8ª: tema heroico sobre la ciudad.",
    },
    "sync_screamer": {
        "preset": "Overclocked Sync Screamer",
        "label": "Sync Octave Screamer",
        "bpm": 140.0,
        "root": 57,  # A3
        "phrase_len": 16,
        "phrase": [
            (0, 0, 0.9, 104, False), (1, 12, 0.9, 127, True),
            (2, 0, 0.9, 100, False), (3, 13, 0.9, 127, True),
            (4, 0, 0.9, 106, False), (5, 12, 0.9, 124, True),
            (6, 3, 0.9, 96, False), (7, 15, 0.9, 127, True),
            (8, 0, 0.9, 104, False), (9, 12, 0.9, 127, True),
            (10, 0, 0.9, 100, False), (11, 10, 0.9, 124, True),
            (12, 1, 0.9, 98, False), (13, 13, 0.9, 127, True),
            (14, 3, 0.9, 96, False), (15, 12, 0.9, 127, True),
        ],
        "desc": "Semicorcheas alternando octava y 2ª menor, todo con slide: grito sync.",
    },
    "razor_lead": {
        "preset": "Nightside Razor Lead",
        "label": "Dissonant Stab Lead",
        "bpm": 128.0,
        "root": 55,  # G3
        "phrase_len": 16,
        "phrase": [
            (0, 0, 0.35, 127, False), (1, 1, 0.30, 100, False),
            (2, 0, 0.35, 108, False), (3, 6, 0.30, 104, False),
            (4, 0, 0.35, 127, False), (5, 1, 0.30, 98, False),
            (6, 7, 0.35, 106, False), (7, 6, 0.30, 102, False),
            (8, 0, 0.35, 127, False), (9, 13, 0.30, 108, False),
            (10, 1, 0.35, 100, False), (11, 12, 0.30, 127, False),
            (12, 0, 0.35, 106, False), (13, 6, 0.30, 98, False),
            (14, 1, 0.35, 96, False), (15, 0, 0.40, 127, False),
        ],
        "desc": "Stabs cortos sobre tónica, b2 y tritono: filo de navaja, sin aire.",
    },
    "laser_katana": {
        "preset": "Laser Katana",
        "label": "32nd Laser Run",
        "bpm": 150.0,
        "root": 60,  # C4
        "phrase_len": 16,
        "phrase": [
            (0, 0, 0.4, 104, False), (0.5, 3, 0.4, 96, False),
            (1, 5, 0.4, 98, False), (1.5, 7, 0.4, 100, False),
            (2, 10, 0.4, 102, False), (2.5, 12, 0.4, 104, False),
            (3, 15, 0.4, 106, False), (3.5, 17, 0.4, 108, False),
            (4, 19, 0.4, 110, False), (4.5, 17, 0.4, 104, False),
            (5, 15, 0.4, 100, False), (5.5, 12, 0.4, 98, False),
            (6, 10, 0.4, 96, False), (6.5, 7, 0.4, 94, False),
            (7, 5, 0.4, 96, False), (7.5, 3, 0.4, 94, False),
            (8, 0, 0.4, 127, False), (8.5, 12, 0.4, 104, False),
            (9, 15, 0.4, 106, False), (9.5, 19, 0.4, 108, False),
            (10, 22, 0.4, 110, False), (10.5, 19, 0.4, 104, False),
            (11, 15, 0.4, 100, False), (11.5, 12, 0.4, 98, False),
            (12, 7, 0.4, 96, False), (12.5, 5, 0.4, 94, False),
            (13, 3, 0.4, 92, False), (13.5, 1, 0.4, 90, False),
            (14, 0, 0.6, 118, False), (15, 12, 0.5, 127, True),
        ],
        "desc": "Ráfagas de fusas ascendentes y descendentes: filo láser, muy rápido.",
    },
    "neon_samurai": {
        "preset": "Neon Samurai Lead",
        "label": "Pentatonic Call & Response",
        "bpm": 104.0,
        "root": 62,  # D4
        "phrase_len": 32,
        "phrase": [
            (0, 0, 2, 105, False), (2, 3, 2, 100, False),
            (4, 5, 2, 108, False), (6, 7, 4, 112, False),
            (10, 10, 2, 100, False), (12, 7, 2, 98, False),
            (14, 5, 2, 104, False),
            (16, 3, 2, 102, False), (18, 0, 4, 110, False),
            (22, 7, 2, 100, False), (24, 12, 6, 116, True),
            (30, 10, 2, 100, False),
        ],
        "desc": "Pentatónica menor con llamada y respuesta: melodía de samurái.",
    },
    "combat_lead": {
        "preset": "Cyberpunk 2077 Combat Lead",
        "label": "Driving Combat Riff",
        "bpm": 132.0,
        "root": 60,  # C4
        "phrase_len": 16,
        "phrase": [
            (0, 0, 1.2, 127, False), (2, 0, 1.2, 100, False),
            (3, 7, 0.9, 106, False), (4, 0, 1.2, 127, False),
            (6, 12, 1.2, 102, False), (8, 0, 1.2, 127, False),
            (10, 10, 0.9, 98, False), (11, 7, 0.9, 108, False),
            (12, 3, 1.2, 102, False), (14, 5, 0.9, 96, False),
            (15, 0, 0.9, 106, False),
        ],
        "desc": "Riff de corcheas con acentos fuera de pulso: pegada de combate.",
    },
    "void_screamer": {
        "preset": "Void Screamer Lead",
        "label": "Slow Void Screamer",
        "bpm": 96.0,
        "root": 57,  # A3
        "phrase_len": 32,
        "phrase": [
            (0, 0, 8, 100, False), (8, 7, 4, 96, False),
            (12, 12, 4, 120, True),
            (16, 15, 6, 116, True), (22, 12, 2, 104, False),
            (24, 10, 8, 98, False),
        ],
        "desc": "Notas muy largas con un grito de octava al final: vacío y presión.",
    },
    "extra_terra": {
        "preset": "Extra Terra Cyber Lead",
        "label": "Midtempo Melodic Hook",
        "bpm": 128.0,
        "root": 60,  # C4
        "phrase_len": 32,
        "phrase": [
            (0, 0, 2, 110, False), (2, 3, 2, 104, False),
            (4, 7, 2, 112, False), (6, 10, 2, 104, False),
            (8, 12, 4, 118, True), (12, 10, 2, 102, False),
            (14, 7, 2, 100, False),
            (16, 5, 2, 106, False), (18, 7, 2, 104, False),
            (20, 3, 2, 110, False), (22, 2, 2, 98, False),
            (24, 0, 6, 114, False),
        ],
        "desc": "Hook melódico midtempo, grados 1-3-5-7 con resolución a la tónica.",
    },
}

DEFAULT_OUTPUT_STEM = "Lead_ReplicantWave"


def default_output_stem(style: str = "neon_blade") -> str:
    """Nombre canónico de salida (sin timestamp) para un estilo de lead."""
    style = style.lower().strip()
    if style not in LEAD_STYLES:
        style = "neon_blade"
    return f"{DEFAULT_OUTPUT_STEM}_{style.capitalize()}"


def get_lead_style(style: str) -> Dict[str, Any]:
    """Devuelve la configuración de un estilo o ValueError si no existe."""
    key = style.lower().strip()
    if key not in LEAD_STYLES:
        raise ValueError(
            f"Estilo de lead desconocido: {style!r}. Disponibles: {', '.join(LEAD_STYLES)}"
        )
    return LEAD_STYLES[key]


# ---------------------------------------------------------------------------
# Render de la frase
# ---------------------------------------------------------------------------

def build_lead_notes(
    cfg: Dict[str, Any],
    root_note: int,
    total_bars: int,
    rng: random.Random,
    humanize: bool = True,
) -> List[Dict[str, Any]]:
    """
    Repite la frase del estilo hasta cubrir `total_bars` compases.

    Los slides se codifican como gate > 1.0 (solape legato). El humanize es de ±2
    ticks para dar vida al clip MIDI; se desactiva al exportar al secuenciador,
    que solo entiende pasos exactos.
    """
    phrase = cfg["phrase"]
    phrase_len = int(cfg.get("phrase_len", 16))
    end_tick = total_bars * TICKS_PER_BAR

    notes: List[Dict[str, Any]] = []
    start_bar = 0
    while start_bar * TICKS_PER_BAR < end_tick:
        offset_ticks = start_bar * TICKS_PER_BAR
        for start16, semis, dur16, vel, slide in phrase:
            tick = offset_ticks + int(round(start16 * TICKS_PER_16TH))
            if tick >= end_tick:
                continue
            duration = max(1, int(round(dur16 * TICKS_PER_16TH * (1.15 if slide else 1.0))))
            # La humanización no debe desplazar la nota fuera del clip.
            if humanize:
                tick = max(0, min(end_tick - 1, tick + rng.randint(-2, 2)))
            notes.append({
                "tick": tick,
                "dur": min(duration, end_tick - tick) if end_tick > tick else 1,
                "note": max(0, min(127, root_note + int(semis))),
                "vel": max(1, min(127, int(vel) + rng.randint(-2, 2))),
                "slide": bool(slide),
            })
        start_bar += phrase_len // 16 or 1

    return notes


# ---------------------------------------------------------------------------
# Export al secuenciador de 64 pasos de ReplicantWave
# ---------------------------------------------------------------------------

def to_replicantwave_steps(
    notes: List[Dict[str, Any]],
    base_note: int,
    grid_ticks: int = TICKS_PER_16TH,
    min_length: int = 0,
) -> Tuple[List[Tuple[int, int, bool, bool, bool]], Dict[str, Any]]:
    """
    Convierte notas MIDI a pasos del secuenciador de ReplicantWave.

    Devuelve (pasos, info). Cada paso es la tupla que consume
    `create_default_steps`: (note_offset, velocity, gate, slide, accent).
    El secuenciador es monofónico: si dos notas caen en el mismo paso se conserva
    la más fuerte. Los offsets fuera de -24..+24 se recortan y se cuentan.
    """
    slots: Dict[int, Tuple[int, int, bool, bool, bool]] = {}
    clamped = 0
    dropped = 0

    for n in sorted(notes, key=lambda x: (x["tick"], -x["vel"])):
        index = int(round(n["tick"] / grid_ticks))
        if index < 0 or index >= SEQ_MAX_STEPS:
            dropped += 1
            continue
        raw_offset = int(n["note"]) - int(base_note)
        offset = max(SEQ_MIN_OFFSET, min(SEQ_MAX_OFFSET, raw_offset))
        if offset != raw_offset:
            clamped += 1

        # El flag `slide` viene de la frase; si falta, se deduce del gate MIDI.
        slide = bool(n.get("slide", n["dur"] > grid_ticks * 1.02))
        accent = n["vel"] >= 112
        step = (offset, max(1, min(127, int(n["vel"]))), True, slide, accent)

        previous = slots.get(index)
        if previous is None or step[1] > previous[1]:
            slots[index] = step

    if not slots:
        raise ValueError("El patrón está vacío: no hay pasos que exportar")

    last = max(slots)

    # Longitud de bucle: la frase completa, no solo hasta el último golpe, para que
    # el secuenciador repita el patrón sin perder el silencio final.
    uses_32nds = any(
        abs(n["tick"] / TICKS_PER_16TH - round(n["tick"] / TICKS_PER_16TH)) > 1e-6
        for n in notes
    )
    length = max(last + 1, min(min_length, SEQ_MAX_STEPS))
    steps: List[Tuple[int, int, bool, bool, bool]] = []
    for i in range(length):
        steps.append(slots.get(i, (0, 100, False, False, False)))

    info = {
        "length": length,
        "rate_index": SEQ_RATE_32ND if uses_32nds else SEQ_RATE_16TH,
        "rate_name": SEQ_RATE_NAMES[SEQ_RATE_32ND if uses_32nds else SEQ_RATE_16TH],
        "clamped": clamped,
        "dropped": dropped,
        "uses_32nds": uses_32nds,
    }
    return steps, info


def format_replicantwave_snippet(
    steps: List[Tuple[int, int, bool, bool, bool]],
    info: Dict[str, Any],
    name: str,
) -> str:
    """Devuelve un fragmento Rust listo para pegar en src/presets/factory.rs."""
    body = "\n".join(
        f"    ({int(o):>3}, {int(v):>3}, {str(g).lower():<5}, {str(s).lower():<5}, "
        f"{str(a).lower():<5}),"
        for o, v, g, s, a in steps
    )
    return (
        f"// {name} - exportado por lead_pattern.py (Bitwig-Acid-Patterns)\n"
        f"// seq_length = {info['length']}, seq_rate = {info['rate_index']} "
        f"({info['rate_name']}), seq_swing = 0.0\n"
        f"let seq = create_default_steps(&[\n"
        f"{body}\n"
        f"]);\n"
    )


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def generate_lead_pattern(
    style: str = "neon_blade",
    bpm: float = None,
    root_note: int = None,
    total_bars: int = 4,
    seed: int = None,
    humanize: bool = True,
    export_replicantwave: bool = True,
    output_path: Path = None,
    seq_output_path: Path = None,
) -> Tuple[List[Path], int, Optional[Dict[str, Any]]]:
    """
    Genera un patrón de lead y, por defecto, su export al secuenciador interno de ReplicantWave.

    Devuelve (rutas del .mid [y snippet .txt], número de notas, info del export o None).
    """
    style_key = style.lower().strip()
    cfg = get_lead_style(style_key)

    bpm = cfg["bpm"] if bpm is None else float(bpm)
    root_note = cfg["root"] if root_note is None else int(root_note)
    total_bars = max(1, int(total_bars))

    rng = random.Random(seed)
    notes = build_lead_notes(cfg, root_note, total_bars, rng, humanize=humanize)

    # Monofonía real: nunca dos notas del mismo pitch solapadas (el slide las cortaría).
    resolve_same_pitch_overlaps(notes)

    seq_name = default_output_stem(style_key)
    seq = MidiSequence(name=seq_name, bpm=bpm)
    notes_placed = add_notes_to_track(seq.track, notes)

    if output_path is None:
        output_path = build_timestamped_filename(seq_name, directory=SCRIPT_DIR / "output")
    saved_paths = seq.save(Path(output_path), copy_to_bitwig=True)

    export_info = None
    if export_replicantwave:
        # El secuenciador solo entiende pasos exactos: se reconstruye el patrón sin
        # humanización para que el export coincida con la rejilla del sintetizador.
        # Se exporta UNA frase (la unidad que el sintetizador repite), no el clip entero.
        export_bars = max(1, int(cfg.get("phrase_len", 16)) // 16)
        grid_notes = build_lead_notes(
            cfg, root_note, export_bars, random.Random(0), humanize=False
        )
        resolve_same_pitch_overlaps(grid_notes)
        uses_32nds = _uses_32nds(grid_notes)
        grid = TICKS_PER_32ND if uses_32nds else TICKS_PER_16TH
        phrase_steps = int(cfg.get("phrase_len", 16)) * (2 if uses_32nds else 1)
        steps, export_info = to_replicantwave_steps(
            grid_notes, root_note, grid, min_length=phrase_steps
        )
        snippet = format_replicantwave_snippet(steps, export_info, cfg["preset"])

        if seq_output_path is None:
            seq_output_path = Path(output_path).with_name(
                Path(output_path).stem + "_ReplicantWaveSeq.txt"
            )
        seq_output_path = Path(seq_output_path)
        seq_output_path.parent.mkdir(parents=True, exist_ok=True)
        seq_output_path.write_text(snippet, encoding="utf-8")
        export_info["path"] = str(seq_output_path)
        export_info["snippet"] = snippet

        # Copiar snippet también a Bitwig Library junto al archivo .mid
        if len(saved_paths) > 1:
            try:
                bw_seq_path = saved_paths[1].with_name(seq_output_path.name)
                bw_seq_path.parent.mkdir(parents=True, exist_ok=True)
                bw_seq_path.write_text(snippet, encoding="utf-8")
                saved_paths.append(bw_seq_path)
            except Exception as e:
                print(f"[Aviso] No se pudo copiar snippet a Bitwig: {e}")

    return saved_paths, notes_placed, export_info


def _uses_32nds(notes: List[Dict[str, Any]]) -> bool:
    """True si alguna nota cae fuera de la rejilla de semicorcheas."""
    return any(
        abs(n["tick"] / TICKS_PER_16TH - round(n["tick"] / TICKS_PER_16TH)) > 1e-6
        for n in notes
    )


def generate_all_lead_styles(
    output_dir: Path = None,
    bpm: float = None,
    root_note: int = None,
    total_bars: int = 4,
    seed: int = None,
    export_replicantwave: bool = False,
) -> List[Tuple[str, List[Path], int, Optional[Dict[str, Any]]]]:
    """Genera el pack completo de leads con el BPM y la tónica de cada estilo."""
    if output_dir is None:
        output_dir = SCRIPT_DIR / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for i, key in enumerate(LEAD_STYLES):
        style_seed = None if seed is None else seed + i
        out_file = build_timestamped_filename(default_output_stem(key), directory=output_dir)
        paths, count, info = generate_lead_pattern(
            style=key,
            bpm=bpm,
            root_note=root_note,
            total_bars=total_bars,
            seed=style_seed,
            export_replicantwave=export_replicantwave,
            output_path=out_file,
        )
        results.append((key, paths, count, info))
    return results


def _print_catalog():
    print("=" * 84)
    print("  LEAD PATTERNS PARA REPLICANTWAVE")
    print("=" * 84)
    print(f"{'clave':<16} {'BPM':>4}  {'Raíz':<6} {'Compases':<8} Preset de ReplicantWave")
    print("-" * 84)
    for key, cfg in LEAD_STYLES.items():
        root = f"{midi_to_note_name(cfg['root'])}/{cfg['root']}"
        phrase_bars = cfg["phrase_len"] // 16
        print(f"{key:<16} {cfg['bpm']:>4.0f}  {root:<6} {phrase_bars:<8} {cfg['preset']}")
        print(f"  {cfg['desc']}")
    print("-" * 84)
    print("Uso: python3 lead_pattern.py --style <clave> [--bpm N] [--root NOTA] [--bars N]")
    print("     python3 lead_pattern.py --style <clave> --replicantwave")
    print("     python3 lead_pattern.py --style all")
    print("=" * 84)


def main():
    parser = argparse.ArgumentParser(
        description="Generador de patrones de LEAD para el sintetizador ReplicantWave"
    )
    parser.add_argument(
        "--style", type=str, default="neon_blade",
        choices=list(LEAD_STYLES.keys()) + ["all"],
        help="Estilo de lead (default: neon_blade) o 'all' para el pack completo",
    )
    parser.add_argument("--bpm", type=float, default=None, help="Sobrescribe el BPM sugerido")
    parser.add_argument("--root", type=str, default=None, help="Sobrescribe la raíz (MIDI o nota, C4=60)")
    parser.add_argument("--bars", type=int, default=4, help="Compases (default: 4)")
    parser.add_argument("--seed", type=int, default=None, help="Semilla para reproducir una toma")
    parser.add_argument(
        "--no-humanize", action="store_true",
        help="Desactivar el micro-timing (±2 ticks) del clip MIDI",
    )
    parser.add_argument(
        "--replicantwave", action="store_true",
        help="Exportar también al secuenciador de 64 pasos (fragmento Rust)",
    )
    parser.add_argument("--output", type=str, default=None, help="Ruta de guardado para un único .mid")
    parser.add_argument("--seq-output", type=str, default=None, help="Ruta del fragmento Rust exportado")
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
        print("=" * 78)
        print("  LEAD PACK - REPLICANTWAVE (cada estilo con su BPM y tónica)")
        print("=" * 78)
        pack = generate_all_lead_styles(
            bpm=args.bpm,
            root_note=root_midi,
            total_bars=args.bars,
            seed=args.seed,
            export_replicantwave=args.replicantwave,
        )
        for key, paths, count, info in pack:
            cfg = LEAD_STYLES[key]
            print(f"\n[OK] {key} ({cfg['preset']}, {cfg['bpm']:.0f} BPM):")
            print(f"  • Notas colocadas: {count}")
            for p in paths:
                print(f"  -> {p}")
            if info:
                print(f"  • Secuenciador: {info['length']} pasos a {info['rate_name']} -> {info['path']}")
        return

    cfg = get_lead_style(args.style)
    effective_bpm = cfg["bpm"] if args.bpm is None else args.bpm
    effective_root = cfg["root"] if root_midi is None else root_midi
    effective_seed = args.seed if args.seed is not None else random.randrange(1_000_000_000)

    print("=" * 78)
    print(f"  LEAD PATTERN - {args.style.upper()}")
    print("=" * 78)
    print(f"Preset:  {cfg['preset']} (ReplicantWave · categoría Lead)")
    print(f"Tempo:   {effective_bpm} BPM | Raíz: {effective_root} "
          f"({midi_to_note_name(effective_root)}) | Compases: {args.bars}")
    print(f"Semilla: {effective_seed} (repítela con --seed {effective_seed})")
    print(f"Sonido:  {cfg['desc']}")

    out_path = Path(args.output) if args.output else None
    seq_out = Path(args.seq_output) if args.seq_output else None
    saved_paths, count, info = generate_lead_pattern(
        style=args.style,
        bpm=effective_bpm,
        root_note=effective_root,
        total_bars=args.bars,
        seed=effective_seed,
        humanize=not args.no_humanize,
        export_replicantwave=args.replicantwave,
        output_path=out_path,
        seq_output_path=seq_out,
    )

    print(f"\n[OK] Patrón de lead generado:")
    print(f"  • Notas colocadas: {count}")
    for p in saved_paths:
        print(f"  -> {p}")

    if info:
        print(f"\n[ReplicantWave] Secuenciador de 64 pasos:")
        print(f"  • Longitud: {info['length']} pasos | Rate: {info['rate_index']} ({info['rate_name']})")
        if info["clamped"]:
            print(f"  • Aviso: {info['clamped']} notas recortadas a -24..+24 semitonos")
        if info["dropped"]:
            print(f"  • Aviso: {info['dropped']} notas fuera de los 64 pasos descartadas")
        print(f"  • Fragmento Rust: {info['path']}")
        print("\n" + info["snippet"])


if __name__ == "__main__":
    main()
