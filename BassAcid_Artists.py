#!/usr/bin/env python3
"""
BassAcid_Artists.py - Líneas de bajo ácido inspiradas en artistas de Acid y Hard Techno.

Este módulo NO transcribe temas concretos: genera patrones originales que aproximan las
señas rítmicas y tímbricas de cada escuela (densidad de 16ths, slides 303, acentos, tritono,
stabs de octava, staccato, stutter de fusas, etc.). Cada estilo tiene su propio tempo y
tónica sugeridos, pero puedes sobrescribirlos con --bpm y --root.

Estilos incluidos (12):
  dax_j, chris_liebing, 999999999, sara_landry, i_hate_models, amelie_lens,
  charlotte_de_witte, boston_168, reinier_zonneveld, t78, hardfloor, klangkuenstler.

Uso:
    python3 BassAcid_Artists.py --list
    python3 BassAcid_Artists.py --style dax_j
    python3 BassAcid_Artists.py --style 999999999 --bars 4 --root G2 --bpm 150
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
)

# ---------------------------------------------------------------------------
# Catálogo de estilos
# ---------------------------------------------------------------------------
# Campos:
#   artist      Nombre del artista / referencia.
#   stem        Sufijo seguro para el nombre del archivo.
#   label       Etiqueta corta del sonido.
#   bpm/root    Tempo y tónica sugeridos (root en MIDI, C4 = 60).
#   engine      Motor rítmico (ver ENGINES).
#   scale       Offsets usados en notas de relleno.
#   stabs       Offsets usados en contratiempos / stabs.
#   density     Probabilidad de rellenar una semicorchea no estructural.
#   slide_prob  Probabilidad de slide legato (gate > 1.0).
#   accent_prob Probabilidad de acento en notas de relleno.
#   kick_space  Probabilidad de dejar libre un paso de bombo.
#   gate        (corto, normal, slide) en múltiplos de semicorchea.
#   vel         (acento, normal, fantasma).
#   humanize    Micro-timing máximo en ticks (0 = cuantizado).
#   desc        Descripción honesta del estilo aproximado.

ARTIST_STYLES: Dict[str, Dict[str, Any]] = {
    "dax_j": {
        "artist": "Dax J",
        "stem": "DaxJ",
        "label": "Dark Driving Acid",
        "bpm": 145.0,
        "root": 48,  # C3
        "engine": "driving_dark",
        "scale": (-12, 0, 0, 1, 3, 5, 6, 7, 10, 12, 12, 13),
        "stabs": (7, 12, 13),
        "density": 0.86,
        "slide_prob": 0.42,
        "accent_prob": 0.42,
        "kick_space": 0.55,
        "gate": (0.45, 0.78, 1.14),
        "vel": (127, 96, 62),
        "humanize": 2,
        "desc": "16ths oscuros y rodantes, semitono frigio y tritono, stabs de octava secos.",
    },
    "chris_liebing": {
        "artist": "Chris Liebing",
        "stem": "ChrisLiebing",
        "label": "Driving Acid Techno",
        "bpm": 138.0,
        "root": 45,  # A2
        "engine": "driving_dark",
        "scale": (-12, 0, 0, 1, 3, 5, 7, 10, 12),
        "stabs": (7, 12),
        "density": 0.90,
        "slide_prob": 0.36,
        "accent_prob": 0.36,
        "kick_space": 0.50,
        "gate": (0.45, 0.80, 1.12),
        "vel": (126, 94, 60),
        "humanize": 2,
        "desc": "Pulso incansable, poca fantasía armónica y mucha presión de 16ths.",
    },
    "999999999": {
        "artist": "999999999",
        "stem": "999999999",
        "label": "Hard Acid Staccato",
        "bpm": 150.0,
        "root": 43,  # G2
        "engine": "staccato_machine",
        "scale": (0, 0, 1, 6, 7, 12, 13, 24),
        "stabs": (0, 12, 24),
        "density": 0.95,
        "slide_prob": 0.15,
        "accent_prob": 0.55,
        "kick_space": 0.45,
        "gate": (0.28, 0.34, 1.08),
        "vel": (127, 104, 70),
        "humanize": 3,
        "desc": "Staccato brutal, acentos extremos y ráfagas de fusas: acid para pista dura.",
    },
    "sara_landry": {
        "artist": "Sara Landry",
        "stem": "SaraLandry",
        "label": "Hard Techno Acid",
        "bpm": 152.0,
        "root": 45,  # A2
        "engine": "staccato_machine",
        "scale": (0, 0, 1, 3, 6, 7, 12),
        "stabs": (12, 13),
        "density": 0.92,
        "slide_prob": 0.20,
        "accent_prob": 0.50,
        "kick_space": 0.50,
        "gate": (0.30, 0.36, 1.10),
        "vel": (127, 100, 66),
        "humanize": 2,
        "desc": "Bajo corto y agresivo, muy pegado al kick, con stabs de octava y tensión mínima.",
    },
    "i_hate_models": {
        "artist": "I Hate Models",
        "stem": "IHateModels",
        "label": "Industrial Melodic Acid",
        "bpm": 145.0,
        "root": 40,  # E2
        "engine": "industrial_melodic",
        "scale": (0, 3, 5, 7, 10, 12, 15, 19),
        "stabs": (7, 10, 15, 19),
        "density": 0.68,
        "slide_prob": 0.50,
        "accent_prob": 0.35,
        "kick_space": 0.50,
        "gate": (0.80, 0.90, 1.22),
        "vel": (127, 90, 58),
        "humanize": 2,
        "desc": "303 melancólico y largo, saltos amplios y slides expresivos sobre groove industrial.",
    },
    "amelie_lens": {
        "artist": "Amelie Lens",
        "stem": "AmelieLens",
        "label": "Peak-Time Acid",
        "bpm": 140.0,
        "root": 45,  # A2
        "engine": "peak_time",
        "scale": (0, 3, 5, 7, 10, 12, 15),
        "stabs": (7, 12, 12),
        "density": 0.85,
        "slide_prob": 0.35,
        "accent_prob": 0.40,
        "kick_space": 0.45,
        "gate": (0.40, 0.75, 1.18),
        "vel": (127, 98, 64),
        "humanize": 2,
        "desc": "Anclaje 4x4, contratiempos de quinta/octava y build final para peak time.",
    },
    "charlotte_de_witte": {
        "artist": "Charlotte de Witte",
        "stem": "CharlotteDeWitte",
        "label": "Hypnotic Acid Drive",
        "bpm": 138.0,
        "root": 43,  # G2
        "engine": "hypnotic_drive",
        "scale": (0, 3, 5, 7, 10, 12),
        "stabs": (7, 12),
        "density": 0.80,
        "slide_prob": 0.40,
        "accent_prob": 0.30,
        "kick_space": 0.50,
        "gate": (0.45, 0.80, 1.15),
        "vel": (126, 92, 60),
        "humanize": 2,
        "desc": "Motivo repetitivo de 1 compás, rolling hipnótico y acentos medidos.",
    },
    "boston_168": {
        "artist": "Boston 168",
        "stem": "Boston168",
        "label": "Hypnotic Modular Acid",
        "bpm": 135.0,
        "root": 50,  # D3
        "engine": "hypnotic_drive",
        "scale": (0, 3, 5, 6, 7, 10, 12),
        "stabs": (7, 10, 12),
        "density": 0.70,
        "slide_prob": 0.55,
        "accent_prob": 0.30,
        "kick_space": 0.55,
        "gate": (0.70, 0.90, 1.25),
        "vel": (124, 88, 56),
        "humanize": 3,
        "desc": "Acid modular más lento, notas largas, slides profundos y repetición hipnótica.",
    },
    "reinier_zonneveld": {
        "artist": "Reinier Zonneveld",
        "stem": "ReinierZonneveld",
        "label": "Rolling Filth Acid",
        "bpm": 148.0,
        "root": 43,  # G2
        "engine": "rolling_acid",
        "scale": (-12, 0, 0, 3, 5, 6, 7, 10, 12, 12),
        "stabs": (7, 12, 12),
        "density": 1.00,
        "slide_prob": 0.50,
        "accent_prob": 0.35,
        "kick_space": 0.35,
        "gate": (0.45, 0.80, 1.16),
        "vel": (127, 96, 62),
        "humanize": 2,
        "desc": "16ths sin respiro, rebotes de octava y slides continuos: acid de festival.",
    },
    "t78": {
        "artist": "T78",
        "stem": "T78",
        "label": "Classic Acid Roller",
        "bpm": 140.0,
        "root": 46,  # Bb2
        "engine": "rolling_acid",
        "scale": (-12, 0, 0, 1, 3, 5, 6, 7, 10, 12),
        "stabs": (7, 12),
        "density": 1.00,
        "slide_prob": 0.45,
        "accent_prob": 0.40,
        "kick_space": 0.35,
        "gate": (0.45, 0.80, 1.15),
        "vel": (127, 94, 60),
        "humanize": 2,
        "desc": "Rolling 303 clásico con tritono, acentos duros y turnaround ascendente.",
    },
    "hardfloor": {
        "artist": "Hardfloor",
        "stem": "Hardfloor",
        "label": "Old-School Acid",
        "bpm": 140.0,
        "root": 48,  # C3
        "engine": "rolling_acid",
        "scale": (-12, 0, 0, 3, 5, 6, 7, 10, 12, 15),
        "stabs": (7, 12, 15),
        "density": 1.00,
        "slide_prob": 0.55,
        "accent_prob": 0.45,
        "kick_space": 0.30,
        "gate": (0.45, 0.80, 1.18),
        "vel": (127, 98, 64),
        "humanize": 1,
        "desc": "303 old-school sin huecos, slides largos y energía de acid de los 90.",
    },
    "klangkuenstler": {
        "artist": "Klangkuenstler",
        "stem": "Klangkuenstler",
        "label": "Schranz Acid Stab",
        "bpm": 150.0,
        "root": 42,  # F#2
        "engine": "schranz_stab",
        "scale": (0, 1, 6, 7, 12, 13),
        "stabs": (0, 1, 6, 12, 24),
        "density": 0.90,
        "slide_prob": 0.20,
        "accent_prob": 0.60,
        "kick_space": 0.70,
        "gate": (0.26, 0.32, 1.08),
        "vel": (127, 106, 72),
        "humanize": 3,
        "desc": "Stabs disonantes, síncopa y stutter de fusas: agresión schranz/hard techno.",
    },
}


def default_output_stem(style: str = "dax_j") -> str:
    """Nombre canónico de salida (sin timestamp) para un estilo de artista."""
    style = style.lower().strip()
    cfg = ARTIST_STYLES.get(style, ARTIST_STYLES["dax_j"])
    return f"BassAcid_Artist_{cfg['stem']}"


# ---------------------------------------------------------------------------
# Utilidades de patrón
# ---------------------------------------------------------------------------

def _e(tick: int, offset: int, vel: int, gate: float, slide: bool = False) -> Dict[str, Any]:
    """Evento interno: tick absoluto, offset en semitonos sobre la raíz y gate en 16ths."""
    return {
        "tick": max(0, int(tick)),
        "offset": int(offset),
        "vel": int(vel),
        "gate": float(gate),
        "slide": bool(slide),
    }


def _step_tick(bar: int, step: int) -> int:
    """Tick del paso 1..16 de un compás."""
    return bar * TICKS_PER_BAR + (step - 1) * TICKS_PER_16TH


def _pick_vel(cfg: Dict[str, Any], rng: random.Random, accent_prob: float) -> int:
    accent, normal, ghost = cfg["vel"]
    if rng.random() < accent_prob:
        return accent
    return normal if rng.random() > 0.32 else ghost


# ---------------------------------------------------------------------------
# Motores rítmicos
# ---------------------------------------------------------------------------

def _engine_driving_dark(cfg, total_bars, rng) -> List[Dict[str, Any]]:
    """16ths densos, stabs de contratiempo, síncopa en el compás 2 y fill final."""
    events: List[Dict[str, Any]] = []
    accent, normal, _ghost = cfg["vel"]
    short_gate, normal_gate, slide_gate = cfg["gate"]

    for bar in range(total_bars):
        is_last = bar == total_bars - 1
        for step in range(1, 17):
            if is_last and step >= 9:
                continue
            tick = _step_tick(bar, step)
            in_bar = (step - 1) % 4

            if in_bar == 0:  # bombo
                if rng.random() < cfg["kick_space"]:
                    continue
                offset = 0 if rng.random() > 0.30 else -12
                events.append(_e(tick, offset, accent if step == 1 else normal, short_gate))
            elif in_bar == 2:  # contratiempo
                events.append(_e(tick, rng.choice(cfg["stabs"]), accent, slide_gate, True))
            elif rng.random() < cfg["density"]:
                offset = rng.choice(cfg["scale"])
                slide = rng.random() < cfg["slide_prob"]
                events.append(_e(
                    tick, offset,
                    _pick_vel(cfg, rng, cfg["accent_prob"]),
                    slide_gate if slide else normal_gate,
                    slide,
                ))

            # Síncopa extra cada 4 compases (compás 2 de la frase)
            if bar % 4 == 1 and step in (7, 8):
                events.append(_e(tick, 10 if step == 7 else 12, accent, slide_gate, True))

        if is_last:
            run = (0, 3, 6, 7, 10, 12, 13, 24)
            for i, step in enumerate(range(9, 17)):
                events.append(_e(_step_tick(bar, step), run[i], accent, slide_gate, True))

    return events


def _engine_staccato_machine(cfg, total_bars, rng) -> List[Dict[str, Any]]:
    """Notas muy cortas, acentos duros y ráfagas de fusas en el último tiempo."""
    events: List[Dict[str, Any]] = []
    accent, normal, _ghost = cfg["vel"]
    short_gate, _normal_gate, _slide_gate = cfg["gate"]

    for bar in range(total_bars):
        is_last = bar == total_bars - 1
        burst = is_last or bar % 2 == 1

        for step in range(1, 17):
            if burst and step >= 13:
                continue
            tick = _step_tick(bar, step)
            in_bar = (step - 1) % 4

            if in_bar == 0 and rng.random() < cfg["kick_space"]:
                continue
            if in_bar == 2:
                events.append(_e(tick, rng.choice(cfg["stabs"]), accent, short_gate))
            elif rng.random() < cfg["density"]:
                events.append(_e(
                    tick, rng.choice(cfg["scale"]),
                    _pick_vel(cfg, rng, cfg["accent_prob"]),
                    short_gate,
                ))

        if burst:
            base = _step_tick(bar, 13)
            for i in range(8):
                events.append(_e(
                    base + i * TICKS_PER_32ND,
                    rng.choice((0, 1, 12, 13)),
                    min(127, 100 + i * 3),
                    0.22,
                ))

    return events


def _engine_industrial_melodic(cfg, total_bars, rng) -> List[Dict[str, Any]]:
    """Notas largas, slides expresivos y una subida melódica cada 4 compases."""
    events: List[Dict[str, Any]] = []
    accent, normal, _ghost = cfg["vel"]
    _short_gate, normal_gate, slide_gate = cfg["gate"]

    for bar in range(total_bars):
        is_climb_bar = (bar % 4 == 2)
        for step in range(1, 17):
            if is_climb_bar and step >= 9:
                continue
            tick = _step_tick(bar, step)
            in_bar = (step - 1) % 4

            if in_bar == 0:  # tónica sostenida para el carácter industrial
                if rng.random() < cfg["kick_space"]:
                    continue
                events.append(_e(tick, 0, normal, normal_gate))
            elif in_bar == 2:
                events.append(_e(tick, rng.choice(cfg["stabs"]), accent, slide_gate, True))
            elif rng.random() < cfg["density"]:
                offset = rng.choice(cfg["scale"])
                slide = rng.random() < cfg["slide_prob"]
                events.append(_e(
                    tick, offset,
                    _pick_vel(cfg, rng, cfg["accent_prob"]),
                    slide_gate if slide else normal_gate,
                    slide,
                ))

        if is_climb_bar:
            climb = (0, 3, 5, 7, 10, 12, 15, 19)
            for i, step in enumerate(range(9, 17)):
                events.append(_e(_step_tick(bar, step), climb[i], accent, slide_gate, True))

    return events


def _engine_hypnotic_drive(cfg, total_bars, rng) -> List[Dict[str, Any]]:
    """Un motivo de 1 compás repetido con mínima variación: hipnosis por repetición."""
    accent, normal, _ghost = cfg["vel"]
    short_gate, normal_gate, slide_gate = cfg["gate"]

    motif: List[Any] = []
    for step in range(1, 17):
        in_bar = (step - 1) % 4
        if in_bar == 0:
            motif.append(None if rng.random() < cfg["kick_space"] else (0, short_gate, False))
        elif in_bar == 2:
            motif.append((rng.choice(cfg["stabs"]), slide_gate, True))
        elif rng.random() < cfg["density"]:
            slide = rng.random() < cfg["slide_prob"]
            motif.append((rng.choice(cfg["scale"]), slide_gate if slide else normal_gate, slide))
        else:
            motif.append(None)

    events: List[Dict[str, Any]] = []
    for bar in range(total_bars):
        for step, item in enumerate(motif, start=1):
            if item is None:
                continue
            offset, gate, slide = item
            events.append(_e(
                _step_tick(bar, step), offset,
                accent if (slide or step % 4 == 2) else normal,
                gate, slide,
            ))
        if bar % 4 == 3:  # pequeño giro al final de la frase de 4
            events.append(_e(_step_tick(bar, 15), 12, accent, slide_gate, True))

    return events


def _engine_peak_time(cfg, total_bars, rng) -> List[Dict[str, Any]]:
    """Base 4x4 clara, contratiempos de quinta/octava y build ascendente final."""
    events: List[Dict[str, Any]] = []
    accent, normal, _ghost = cfg["vel"]
    short_gate, normal_gate, slide_gate = cfg["gate"]

    for bar in range(total_bars):
        is_build = bar == total_bars - 1
        for step in range(1, 17):
            if is_build and step >= 9:
                continue
            tick = _step_tick(bar, step)
            in_bar = (step - 1) % 4

            if in_bar == 0:
                if rng.random() < cfg["kick_space"]:
                    continue
                events.append(_e(tick, 0, accent if step in (1, 9) else normal, short_gate))
            elif in_bar == 2:
                events.append(_e(tick, rng.choice(cfg["stabs"]), accent, slide_gate, True))
            elif rng.random() < cfg["density"]:
                events.append(_e(tick, rng.choice(cfg["scale"]), _pick_vel(cfg, rng, cfg["accent_prob"]), normal_gate))

        if is_build:
            run = (0, 3, 5, 7, 10, 12, 13, 15)
            for i, step in enumerate(range(9, 17)):
                events.append(_e(_step_tick(bar, step), run[i], accent, slide_gate, True))

    return events


def _engine_rolling_acid(cfg, total_bars, rng) -> List[Dict[str, Any]]:
    """16ths continuos sin huecos: el clásico rolling 303 con turnaround final."""
    events: List[Dict[str, Any]] = []
    accent, normal, _ghost = cfg["vel"]
    short_gate, normal_gate, slide_gate = cfg["gate"]

    for bar in range(total_bars):
        is_last = bar == total_bars - 1
        for step in range(1, 17):
            if is_last and step >= 9:
                continue
            tick = _step_tick(bar, step)
            in_bar = (step - 1) % 4

            if in_bar == 0:
                offset = -12 if rng.random() < 0.25 else 0
                events.append(_e(tick, offset, accent if step == 1 else normal, short_gate))
            elif in_bar == 2:
                events.append(_e(tick, rng.choice(cfg["stabs"]), accent, slide_gate, True))
            else:
                offset = rng.choice(cfg["scale"])
                slide = rng.random() < cfg["slide_prob"]
                events.append(_e(
                    tick, offset,
                    _pick_vel(cfg, rng, cfg["accent_prob"]),
                    slide_gate if slide else normal_gate,
                    slide,
                ))

        if is_last:
            run = (0, 3, 5, 6, 7, 10, 12, 13)
            for i, step in enumerate(range(9, 17)):
                events.append(_e(_step_tick(bar, step), run[i], accent, slide_gate, True))

    return events


def _engine_schranz_stab(cfg, total_bars, rng) -> List[Dict[str, Any]]:
    """Stabs disonantes y sincopados, con stutter de fusas cada 2 compases."""
    events: List[Dict[str, Any]] = []
    accent, normal, _ghost = cfg["vel"]
    short_gate, _normal_gate, _slide_gate = cfg["gate"]

    for bar in range(total_bars):
        is_last = bar == total_bars - 1
        burst = is_last or bar % 2 == 1

        for step in range(1, 17):
            if burst and step >= 13:
                continue
            tick = _step_tick(bar, step)
            in_bar = (step - 1) % 4

            if in_bar == 0 and rng.random() < cfg["kick_space"]:
                continue
            if step % 2 == 1 and rng.random() < cfg["density"]:
                events.append(_e(tick, rng.choice(cfg["stabs"]), accent, short_gate))
            elif step % 4 == 2 and rng.random() < 0.60:
                events.append(_e(tick, rng.choice(cfg["scale"]), normal, short_gate))

        if burst:
            base = _step_tick(bar, 13)
            for i in range(8):
                events.append(_e(
                    base + i * TICKS_PER_32ND,
                    rng.choice((0, 1, 6, 12)),
                    min(127, 96 + i * 4),
                    0.20,
                ))

    return events


ENGINES: Dict[str, Callable[[Dict[str, Any], int, random.Random], List[Dict[str, Any]]]] = {
    "driving_dark": _engine_driving_dark,
    "staccato_machine": _engine_staccato_machine,
    "industrial_melodic": _engine_industrial_melodic,
    "hypnotic_drive": _engine_hypnotic_drive,
    "peak_time": _engine_peak_time,
    "rolling_acid": _engine_rolling_acid,
    "schranz_stab": _engine_schranz_stab,
}


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def get_artist_style(style: str) -> Dict[str, Any]:
    """Devuelve la configuración de un estilo o ValueError si no existe."""
    key = style.lower().strip()
    if key not in ARTIST_STYLES:
        raise ValueError(
            f"Estilo desconocido: {style!r}. Disponibles: {', '.join(ARTIST_STYLES)}"
        )
    return ARTIST_STYLES[key]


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
    Genera un patrón de bajo acid inspirado en un artista.

    Si `bpm` o `root_note` son None se usan los valores sugeridos del estilo.
    `humanize=False` desactiva el micro-timing aleatorio.
    """
    key = style.lower().strip()
    cfg = get_artist_style(key)

    bpm = cfg["bpm"] if bpm is None else float(bpm)
    root_note = cfg["root"] if root_note is None else int(root_note)
    total_bars = max(1, int(total_bars))

    rng = random.Random(seed)
    events = ENGINES[cfg["engine"]](cfg, total_bars, rng)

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

    # Mecanismo: ningún Note-Off puede cortar una nota del mismo pitch que empieza después.
    resolve_same_pitch_overlaps(notes)

    seq_name = default_output_stem(key)
    seq = MidiSequence(name=seq_name, bpm=bpm)
    notes_placed = add_notes_to_track(seq.track, notes)

    if output_path is None:
        output_path = build_timestamped_filename(seq_name, directory=SCRIPT_DIR / "output")

    saved_paths = seq.save(Path(output_path), copy_to_bitwig=True)
    return saved_paths, notes_placed


def generate_all_artist_styles(
    output_dir: Path = None,
    bpm: float = None,
    root_note: int = None,
    total_bars: int = 4,
    seed: int = None,
) -> List[Tuple[str, List[Path], int]]:
    """Genera un pack con todos los estilos, respetando el BPM/tónica propios de cada uno."""
    if output_dir is None:
        output_dir = SCRIPT_DIR / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    results: List[Tuple[str, List[Path], int]] = []
    for i, key in enumerate(ARTIST_STYLES):
        # Semilla derivada para que el pack sea reproducible con una sola semilla.
        style_seed = None if seed is None else seed + i
        out_file = build_timestamped_filename(default_output_stem(key), directory=output_dir)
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


def _print_catalog():
    print("=" * 78)
    print("  ESTILOS DE ARTISTAS ACID / HARD DISPONIBLES")
    print("=" * 78)
    print(f"{'clave':<18} {'BPM':>5}  {'Raíz':<5} {'Motor':<18} Descripción")
    print("-" * 78)
    for key, cfg in ARTIST_STYLES.items():
        root = f"{midi_to_note_name(cfg['root'])}/{cfg['root']}"
        print(f"{key:<18} {cfg['bpm']:>5.0f}  {root:<5} {cfg['engine']:<18} {cfg['desc']}")
    print("-" * 78)
    print("Uso: python3 BassAcid_Artists.py --style <clave> [--bpm N] [--root NOTA] [--bars N]")
    print("     python3 BassAcid_Artists.py --style all")
    print("=" * 78)


def main():
    parser = argparse.ArgumentParser(
        description="Generador de bajos acid inspirados en artistas de Acid y Hard Techno para Bitwig"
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
    print(f"Estilo:    {args.style} [{cfg['engine']}]")
    print(f"Tempo:     {effective_bpm} BPM | Raíz: {effective_root} "
          f"({midi_to_note_name(effective_root)}) | Compases: {args.bars}")
    print(f"Semilla:   {effective_seed} (repítela con --seed {effective_seed})")
    print(f"Sonido:    {cfg['desc']}")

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
