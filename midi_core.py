#!/usr/bin/env python3
"""
midi_core.py - Motor MIDI de Replicant Pattern Acid Gen (Bitwig Studio y REAPER).
No requiere dependencias externas (usa exclusivamente la librería estándar de Python).
Soporta detección y configuración multiplataforma de carpetas de cada DAW (macOS, Linux y Windows).
"""

import os
import sys
import json
import struct
import platform
import subprocess
from datetime import datetime
from pathlib import Path
from typing import List, Tuple, Optional, Union

# Constantes estándar de tiempo MIDI (PPQ = 480)
PPQ = 480                  # Pulsos por negra (quarter note)
TICKS_PER_BAR = PPQ * 4     # 1920 ticks en compás de 4/4
TICKS_PER_16TH = PPQ // 4   # 120 ticks por semicorchea
TICKS_PER_32ND = PPQ // 8   # 60 ticks por fusa
TICKS_PER_64TH = PPQ // 16  # 30 ticks por semifusa

SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_FILE = SCRIPT_DIR / "daw_config.json"

# DAWs soportados: identificador -> nombre visible
DAWS = {"bitwig": "Bitwig Studio", "reaper": "REAPER"}

# Selección de DAWs válida solo para el proceso actual (p. ej. `--daw reaper`)
_daws_override: Optional[List[str]] = None


def get_current_os() -> str:
    """Retorna el identificador normalizado del sistema operativo: 'darwin', 'linux' o 'windows'."""
    p = platform.system().lower()
    if "darwin" in p or "mac" in p:
        return "darwin"
    elif "windows" in p or sys.platform.startswith("win"):
        return "windows"
    return "linux"


def get_os_display_name(os_name: Optional[str] = None) -> str:
    """Retorna un nombre legible para el sistema operativo."""
    os_name = os_name or get_current_os()
    mapping = {
        "darwin": "macOS",
        "linux": "Linux",
        "windows": "Windows"
    }
    return mapping.get(os_name, os_name.capitalize())


def get_default_clips_dir(daw: str, os_name: Optional[str] = None) -> Path:
    """
    Retorna la carpeta predeterminada de clips para un DAW y sistema operativo:
    - Bitwig: ~/Documents/Bitwig Studio/Library/Clips/Acid_Sequences
      (en Linux ~/Bitwig Studio/..., salvo que solo exista la de Documents)
    - REAPER: ~/Documents/REAPER Media/Acid_Sequences
    """
    os_name = os_name or get_current_os()
    home = Path.home()

    if daw == "reaper":
        return home / "Documents" / "REAPER Media" / "Acid_Sequences"

    tail = Path("Bitwig Studio") / "Library" / "Clips" / "Acid_Sequences"
    doc_candidate = home / "Documents" / tail
    if os_name == "linux":
        std_candidate = home / tail
        if doc_candidate.parent.exists() and not std_candidate.parent.exists():
            return doc_candidate
        return std_candidate
    return doc_candidate


def load_config() -> dict:
    """Carga la configuración desde daw_config.json si existe."""
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[Aviso] No se pudo leer {CONFIG_FILE.name}: {e}")
    return {}


def save_config(config: dict):
    """Guarda la configuración en daw_config.json."""
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[Aviso] No se pudo guardar {CONFIG_FILE.name}: {e}")


def get_active_daws() -> List[str]:
    """DAWs a los que se exporta: selección del proceso, o la guardada, o todos."""
    if _daws_override is not None:
        return list(_daws_override)
    saved = [d for d in load_config().get("daws", []) if d in DAWS]
    return saved or list(DAWS)


def set_active_daws(daws: List[str], persist: bool = False):
    """Selecciona los DAWs de destino. Con persist=True queda guardado en daw_config.json."""
    global _daws_override
    selected = [d for d in DAWS if d in daws]
    if not selected:
        raise ValueError("Selecciona al menos un DAW: " + ", ".join(DAWS))
    if persist:
        config = load_config()
        config["daws"] = selected
        save_config(config)
        _daws_override = None
    else:
        _daws_override = selected


def get_library_dir(daw: str) -> Path:
    """
    Obtiene la carpeta de clips activa de un DAW para el sistema operativo en uso.
    1. Variable de entorno BITWIG_CLIPS_DIR / REAPER_CLIPS_DIR.
    2. daw_config.json.
    3. Ruta por omisión (que queda guardada).
    """
    env_dir = os.environ.get(f"{daw.upper()}_CLIPS_DIR")
    if env_dir:
        return Path(env_dir).expanduser().resolve()

    saved = load_config().get(daw, {}).get(get_current_os(), {}).get("clips_dir")
    if saved:
        return Path(saved).expanduser()

    default_path = get_default_clips_dir(daw)
    set_library_dir(daw, default_path)
    return default_path


def set_library_dir(daw: str, new_path: Union[str, Path], os_name: Optional[str] = None, confirmed: bool = True):
    """Guarda la carpeta de clips de un DAW para un sistema operativo en daw_config.json."""
    os_name = os_name or get_current_os()
    path_obj = Path(new_path).expanduser()

    # Si es ruta dentro del HOME del usuario, guardar con ~ para portabilidad entre usuarios
    try:
        rel_home = path_obj.relative_to(Path.home())
        path_str = f"~/{rel_home.as_posix()}"
    except ValueError:
        path_str = str(path_obj)

    config = load_config()
    config.setdefault(daw, {})[os_name] = {
        "clips_dir": path_str,
        "confirmed": confirmed
    }
    save_config(config)


def prompt_and_configure_clips_dir(daw: str) -> Path:
    """Pregunta en terminal la carpeta de clips de un DAW."""
    os_display = get_os_display_name()
    suggested = get_library_dir(daw)

    print("\n" + "=" * 65)
    print(f"  CARPETA DE CLIPS PARA {DAWS[daw].upper()} - [{os_display}]")
    print("=" * 65)
    print(f"Ruta actual: {suggested}")
    print("  [Enter]  Confirmar esta ruta")
    print("  [Ruta]   Ingresar otra ruta completa")
    print("-" * 65)

    try:
        user_input = input("Carpeta de clips: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nManteniendo la ruta actual.")
        user_input = ""

    chosen_path = Path(user_input).expanduser() if user_input else suggested
    set_library_dir(daw, chosen_path)
    print(f"✔ Guardado para {DAWS[daw]}: {chosen_path}\n")
    return chosen_path


def open_folder(path: Union[str, Path]):
    """Abre la carpeta en el explorador de archivos nativo según el SO (Finder en Mac, Nautilus en Linux, etc.)."""
    p = Path(path).expanduser().resolve()
    p.mkdir(parents=True, exist_ok=True)
    os_name = get_current_os()

    try:
        if os_name == "darwin":
            subprocess.Popen(["open", str(p)])
        elif os_name == "windows":
            # os.startfile solo existe en Windows; se resuelve en tiempo de ejecución
            opener = getattr(os, "startfile", None)
            if opener is None:
                raise RuntimeError("os.startfile no está disponible en esta plataforma")
            opener(str(p))
        else:
            # Linux y BSD
            subprocess.Popen(["xdg-open", str(p)])
    except Exception as e:
        print(f"[Aviso] No se pudo abrir el explorador de archivos: {e}")


def get_timestamp_prefix() -> str:
    """Retorna un prefijo de fecha y hora en formato YYYYMMDDHHMM_"""
    return datetime.now().strftime("%Y%m%d%H%M_")


def build_timestamped_filename(
    base_name: str,
    directory: Optional[Union[str, Path]] = None,
    timestamp: Optional[str] = None
) -> Path:
    """
    Construye la ruta de salida con el formato `YYYYMMDDHHMM_<nombre>.mid`.

    Un script produce UN único archivo por ejecución: si ya existe un archivo con ese mismo
    timestamp, se sobrescribe. No se añaden sufijos (_1, _2, ...) porque romperían el formato
    de nombre fecha + nombre del fichero generado.
    """
    if timestamp is None:
        timestamp = get_timestamp_prefix()
    elif not timestamp.endswith("_"):
        timestamp += "_"

    clean_name = base_name if base_name.endswith(".mid") else f"{base_name}.mid"
    dir_path = Path(directory) if directory else Path(".")
    dir_path.mkdir(parents=True, exist_ok=True)

    return dir_path / f"{timestamp}{clean_name}"


def encode_vlq(value: int) -> bytes:
    """Codifica un entero a Variable-Length Quantity (VLQ) del estándar MIDI."""
    buf = bytearray()
    buf.append(value & 0x7F)
    value >>= 7
    while value > 0:
        buf.append((value & 0x7F) | 0x80)
        value >>= 7
    buf.reverse()
    return bytes(buf)


def note_name_to_midi(val: Union[str, int]) -> int:
    """
    Convierte una nota o un número MIDI a entero (0-127).

    Acepta:
      - Entero o cadena numérica: 50, "50" -> 50.
      - Notación científica (MIDI estándar, C4 = 60): "D3", "C4", "F#3", "Bb2".
      - La misma notación con guion separador (estilo tracker): "D-3", "C-4".

    La octava usa SIEMPRE la numeración científica (C4 = 60). Por tanto la raíz
    habitual de estos generadores, MIDI 50, se escribe "D3" (o "D-3").
    """
    if isinstance(val, int):
        return max(0, min(127, val))

    s = str(val).strip().upper()

    # Cadena numérica directa (p. ej. "50")
    if s.lstrip("+-").isdigit():
        return max(0, min(127, int(s)))

    notes = {"C": 0, "C#": 1, "DB": 1, "D": 2, "D#": 3, "EB": 3,
             "E": 4, "F": 5, "F#": 6, "GB": 6, "G": 7, "G#": 8,
             "AB": 8, "A": 9, "A#": 10, "BB": 10, "B": 11}

    # El guion es solo un separador opcional entre nota y octava ("D-3" == "D3")
    name = "".join(ch for ch in s if ch.isalpha() or ch == "#")
    octave_str = "".join(ch for ch in s if ch.isdigit())

    if name in notes and octave_str:
        octave = int(octave_str)
        # MIDI estándar: C4 = 60
        return max(0, min(127, (octave + 1) * 12 + notes[name]))

    raise ValueError(f"Formato de nota desconocido: {val}")


class MidiTrack:
    """Representa una pista MIDI y acumula eventos."""

    def __init__(self, name: str = "Acid Track"):
        self.name = name
        self.events: List[Tuple[int, bytes]] = []

    def add_meta(self, tick: int, meta_type: int, data: bytes):
        payload = bytes([0xFF, meta_type]) + encode_vlq(len(data)) + data
        self.events.append((tick, payload))

    def set_track_name(self, name: str):
        self.add_meta(0, 0x03, name.encode("utf-8", errors="ignore"))

    def set_tempo(self, tick: int, bpm: float):
        us_per_beat = int(round(60_000_000 / bpm))
        data = us_per_beat.to_bytes(3, "big")
        self.add_meta(tick, 0x51, data)

    def set_time_signature(self, tick: int, numerator: int = 4, denominator: int = 4):
        # Denominador expresado como potencia de 2: 4/4 -> nn=4, dd=2
        dd_pow = 2 if denominator == 4 else (1 if denominator == 2 else 3)
        self.add_meta(tick, 0x58, bytes([numerator, dd_pow, 24, 8]))

    def add_note(self, tick: int, duration_ticks: int, note: int, velocity: int, channel: int = 0):
        """Inserta un par Note-On y Note-Off."""
        ch = channel & 0x0F
        note = max(0, min(127, int(note)))
        velocity = max(1, min(127, int(velocity)))

        note_on = bytes([0x90 | ch, note, velocity])
        note_off = bytes([0x80 | ch, note, 0])

        self.events.append((tick, note_on))
        self.events.append((tick + duration_ticks, note_off))

    def loop_end_tick(self) -> int:
        """Final del compás que contiene el último Note-On."""
        last_on = max((t for t, d in self.events if (d[0] & 0xF0) == 0x90), default=0)
        return (last_on // TICKS_PER_BAR + 1) * TICKS_PER_BAR

    def build_track_chunk(self) -> bytes:
        # El clip debe medir compases exactos para hacer loop: REAPER toma la longitud
        # del End-of-Track. Un slide en el último paso se recorta en ese límite.
        end_tick = self.loop_end_tick()

        def sort_key(item):
            tick, data = item
            priority = 0
            if data.startswith(b"\xff"):
                priority = -2
            elif (data[0] & 0xF0) == 0x80:
                priority = -1
            return (tick, priority)

        sorted_events = sorted(((min(t, end_tick), d) for t, d in self.events), key=sort_key)
        track_bytes = bytearray()
        last_tick = 0

        for tick, data in sorted_events:
            delta = tick - last_tick
            last_tick = tick
            track_bytes.extend(encode_vlq(delta))
            track_bytes.extend(data)

        track_bytes.extend(encode_vlq(end_tick - last_tick) + b"\xff\x2f\x00")
        return b"MTrk" + struct.pack(">I", len(track_bytes)) + bytes(track_bytes)


class MidiSequence:
    """Contenedor de secuencia MIDI (SMF formato 0, una sola pista) listo para exportar."""

    def __init__(self, name: str = "Acid Sequence", bpm: float = 155.0):
        self.name = name
        self.bpm = bpm
        self.track = MidiTrack(name)
        self.track.set_track_name(name)
        self.track.set_tempo(0, bpm)
        self.track.set_time_signature(0, 4, 4)

    def save(self, filepath: Union[str, Path], copy_to_daws: bool = True) -> List[Path]:
        """
        Guarda el .mid localmente y, opcionalmente, en la carpeta de cada DAW activo.
        Retorna la lista de rutas generadas.
        """
        path = Path(filepath).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)

        track_data = self.track.build_track_chunk()
        header = b"MThd" + struct.pack(">IHHH", 6, 0, 1, PPQ)
        midi_bytes = header + track_data

        with open(path, "wb") as f:
            f.write(midi_bytes)

        saved_paths = [path]

        if copy_to_daws:
            for daw in get_active_daws():
                try:
                    target_dir = get_library_dir(daw)
                    target_dir.mkdir(parents=True, exist_ok=True)
                    daw_path = target_dir / path.name
                    with open(daw_path, "wb") as f:
                        f.write(midi_bytes)
                    saved_paths.append(daw_path)
                except Exception as e:
                    print(f"[Aviso] No se pudo copiar a {DAWS[daw]}: {e}")

        return saved_paths


if __name__ == "__main__":
    # Permite ejecutar `python3 midi_core.py` o `python3 midi_core.py --configure`
    for daw_id in get_active_daws():
        prompt_and_configure_clips_dir(daw_id)
