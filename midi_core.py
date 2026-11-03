#!/usr/bin/env python3
"""
midi_core.py - Motor independiente de generación MIDI para Bitwig Studio.
No requiere dependencias externas (usa exclusivamente la librería estándar de Python).
Soporta detección y configuración multiplataforma de carpetas de Clips (macOS, Linux y Windows).
"""

import os
import sys
import json
import random
import struct
import platform
import subprocess
from datetime import datetime
from pathlib import Path
from typing import List, Tuple, Optional, Union, Dict, Any, Callable

# Constantes estándar de tiempo MIDI (PPQ = 480)
PPQ = 480                  # Pulsos por negra (quarter note)
TICKS_PER_BAR = PPQ * 4     # 1920 ticks en compás de 4/4
TICKS_PER_16TH = PPQ // 4   # 120 ticks por semicorchea
TICKS_PER_32ND = PPQ // 8   # 60 ticks por fusa
TICKS_PER_64TH = PPQ // 16  # 30 ticks por semifusa

SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_FILE = SCRIPT_DIR / "bitwig_config.json"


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


def get_default_clips_dir_for_os(os_name: Optional[str] = None) -> Path:
    """
    Retorna la ruta predeterminada de Bitwig Clips según el sistema operativo:
    - macOS: ~/Documents/Bitwig Studio/Library/Clips/Acid_Sequences
    - Linux: ~/Bitwig Studio/Library/Clips/Acid_Sequences (o ~/Documents si existe)
    - Windows: ~/Documents/Bitwig Studio/Library/Clips/Acid_Sequences
    """
    os_name = os_name or get_current_os()
    home = Path.home()

    if os_name == "darwin":
        # En macOS, Bitwig almacena los datos de usuario en Documents/Bitwig Studio
        doc_candidate = home / "Documents" / "Bitwig Studio" / "Library" / "Clips" / "Acid_Sequences"
        return doc_candidate

    elif os_name == "linux":
        # En Linux, Bitwig suele residir directamente en ~/Bitwig Studio
        std_candidate = home / "Bitwig Studio" / "Library" / "Clips" / "Acid_Sequences"
        doc_candidate = home / "Documents" / "Bitwig Studio" / "Library" / "Clips" / "Acid_Sequences"
        if doc_candidate.parent.exists() and not std_candidate.parent.exists():
            return doc_candidate
        return std_candidate

    else:
        # Windows
        return home / "Documents" / "Bitwig Studio" / "Library" / "Clips" / "Acid_Sequences"


def load_bitwig_config() -> dict:
    """Carga la configuración desde bitwig_config.json si existe."""
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[Aviso] No se pudo leer {CONFIG_FILE.name}: {e}")
    return {}


def save_bitwig_config(config: dict):
    """Guarda la configuración en bitwig_config.json."""
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[Aviso] No se pudo guardar {CONFIG_FILE.name}: {e}")


def get_bitwig_library_dir(interactive: bool = False, force_prompt: bool = False) -> Path:
    """
    Obtiene la ruta activa de Clips para el sistema operativo en uso.
    1. Respeta la variable de entorno BITWIG_CLIPS_DIR si está definida.
    2. Consulta bitwig_config.json para el SO actual.
    3. Si force_prompt=True o (interactive=True y la ruta no fue confirmada), pregunta al usuario.
    4. Usa la ruta sugerida por omisión para ese SO.
    """
    # 1. Variable de entorno
    env_dir = os.environ.get("BITWIG_CLIPS_DIR")
    if env_dir:
        return Path(env_dir).expanduser().resolve()

    current_os = get_current_os()
    config = load_bitwig_config()
    os_config = config.get(current_os, {})

    saved_path_str = os_config.get("clips_dir")
    is_confirmed = os_config.get("confirmed", False)

    default_path = get_default_clips_dir_for_os(current_os)
    active_path = Path(saved_path_str).expanduser() if saved_path_str else default_path

    # Preguntar si se fuerza o si se ejecuta interactivamente sin confirmar
    if force_prompt or (interactive and not is_confirmed and sys.stdin.isatty()):
        active_path = prompt_and_configure_clips_dir(current_os, active_path)
    elif not saved_path_str:
        # Guardar valor por omisión para el SO actual
        set_bitwig_library_dir(default_path, os_name=current_os, confirmed=True)

    return active_path


def set_bitwig_library_dir(new_path: Union[str, Path], os_name: Optional[str] = None, confirmed: bool = True):
    """Guarda la ruta de Clips para un sistema operativo específico en bitwig_config.json."""
    os_name = os_name or get_current_os()
    path_obj = Path(new_path).expanduser()

    # Si es ruta dentro del HOME del usuario, guardar con ~ para portabilidad entre usuarios
    try:
        rel_home = path_obj.relative_to(Path.home())
        path_str = f"~/{rel_home}"
    except ValueError:
        path_str = str(path_obj)

    config = load_bitwig_config()
    config[os_name] = {
        "clips_dir": path_str,
        "confirmed": confirmed
    }
    save_bitwig_config(config)


def prompt_and_configure_clips_dir(os_name: Optional[str] = None, current_suggestion: Optional[Path] = None) -> Path:
    """Pregunta interactivamente en terminal la ruta de Clips según el sistema operativo."""
    os_name = os_name or get_current_os()
    os_display = get_os_display_name(os_name)
    suggested = current_suggestion or get_default_clips_dir_for_os(os_name)

    print("\n" + "=" * 65)
    print(f"  CONFIGURACIÓN DE CARPETA BITWIG CLIPS - [{os_display}]")
    print("=" * 65)
    print(f"Sistema operativo detectado: {os_display} ({os_name})")
    print(f"Ruta recomendada/actual:    {suggested}")
    print("\nOpciones:")
    print("  [Enter]  Confirmar y usar la ruta recomendada")
    print("  [Ruta]   Ingresar una ruta personalizada completa")
    print("-" * 65)

    try:
        user_input = input("Selecciona o ingresa la ruta de clips: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nManteniendo ruta predeterminada.")
        user_input = ""

    chosen_path = Path(user_input).expanduser() if user_input else suggested
    set_bitwig_library_dir(chosen_path, os_name=os_name, confirmed=True)
    print(f"✔ Guardado para {os_display}: {chosen_path}\n")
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


# Compatibilidad hacia atrás: BITWIG_LIBRARY_DIR se resuelve de forma perezosa
# (PEP 562). Importar el módulo NO lee ni escribe bitwig_config.json; la ruta se
# calcula solo cuando se accede al atributo.
def __getattr__(name: str):
    if name == "BITWIG_LIBRARY_DIR":
        return get_bitwig_library_dir()
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")


def get_timestamp_prefix() -> str:
    """Retorna un prefijo de fecha y hora en formato YYYYMMDDHHMM_"""
    return datetime.now().strftime("%Y%m%d%H%M_")


def sanitize_tag(tag: Optional[str]) -> str:
    """
    Normaliza una etiqueta de set para usarla en un nombre de archivo.

    Solo se permiten letras, dígitos, guion y guion bajo; todo lo demás se descarta.
    Devuelve cadena vacía si no queda nada utilizable.
    """
    if not tag:
        return ""
    limpio = "".join(
        ch for ch in str(tag).strip().replace(" ", "-")
        if ch.isalnum() or ch in ("-", "_")
    )
    return limpio[:24]


def build_timestamped_filename(
    base_name: str,
    directory: Optional[Union[str, Path]] = None,
    timestamp: Optional[str] = None,
    tag: Optional[str] = None,
    index: Optional[int] = None,
) -> Path:
    """
    Construye la ruta de salida con el formato `YYYYMMDDHHMM_<nombre>.mid`.

    Sin `tag` ni `index` mantiene el comportamiento histórico de los scripts
    individuales: un archivo por script, que se sobrescribe si repites dentro del
    mismo minuto.

    Con `tag` (nombre de set/artista) e `index` (correlativo) el nombre pasa a ser
    `YYYYMMDDHHMM_<Tag>_<NN>_<nombre>.mid`, que es lo que usa el generador de kits
    para que dos sets del mismo minuto no compartan archivos.
    """
    if timestamp is None:
        timestamp = get_timestamp_prefix()
    elif not timestamp.endswith("_"):
        timestamp += "_"

    clean_name = base_name if base_name.endswith(".mid") else f"{base_name}.mid"
    dir_path = Path(directory) if directory else Path(".")
    dir_path.mkdir(parents=True, exist_ok=True)

    prefix = sanitize_tag(tag)
    if prefix:
        if index is not None:
            return dir_path / f"{timestamp}{prefix}_{int(index):02d}_{clean_name}"
        return dir_path / f"{timestamp}{prefix}_{clean_name}"

    return dir_path / f"{timestamp}{clean_name}"


# Cola de reservas de KitNamer para aplicar la firma rítmica del artista a las
# pistas compañeras del set (GiveMeAcid, Rolling 303, Aggressive, Blade, HiHat, Rush).
_PENDING_KIT_IMPRINTS: List[Tuple[str, str]] = []


class KitNamer:
    """
    Reserva rutas únicas para los clips de un set (kit completo).

    El mecanismo, no la disciplina, es lo que garantiza que no se pisen: cada nombre
    solicitado recibe un correlativo que se incrementa hasta encontrar una ruta libre
    en disco. Dos sets del mismo artista en el mismo minuto producen bloques
    consecutivos (01-08, 09-16) en lugar de sobrescribirse; dos sets de artistas
    distintos van en espacios de nombres separados por la etiqueta.

    Además, cuando la etiqueta del set corresponde a un artista del catálogo
    (`ARTIST_RHYTHM_PROFILES`), registra cada pista reservada para que
    `add_notes_to_track()` le imprima una variante complementaria del ritmo de ese
    artista (evitando que dos sets de artistas distintos tengan los mismos patrones
    con solo cambiar la nota raíz).
    """

    MAX_INDEX = 99

    def __init__(
        self,
        directory: Optional[Union[str, Path]] = None,
        tag: Optional[str] = None,
        timestamp: Optional[str] = None,
    ):
        base_dir = Path(directory) if directory else Path(".")
        self.tag = sanitize_tag(tag)
        self.timestamp = timestamp or get_timestamp_prefix()
        if not self.timestamp.endswith("_"):
            self.timestamp += "_"
        self._next_index = 1
        self.reserved: List[Path] = []
        # Limpiar reservas huérfanas de kits anteriores al iniciar un kit nuevo
        _PENDING_KIT_IMPRINTS.clear()
        self.artist_key = resolve_artist_key(self.tag) or resolve_artist_key(base_dir.name)
        if self.artist_key and self.artist_key in ARTIST_RHYTHM_PROFILES:
            artist_folder = ARTIST_RHYTHM_PROFILES[self.artist_key]["stem"]
            if base_dir.name != artist_folder:
                base_dir = base_dir / artist_folder
        self.directory = base_dir

    def path_for(self, base_name: str) -> Path:
        """
        Devuelve la siguiente ruta libre para `base_name` y la reserva.

        El correlativo es del SET, no del archivo: un índice se considera ocupado si
        ya existe cualquier clip con ese índice dentro de la misma etiqueta y minuto.
        Así un segundo kit del mismo set arranca en un bloque nuevo (09-16) en lugar
        de reutilizar los índices 02-08 que ya usan otros clips del primer kit.
        """
        clean_name = base_name if base_name.endswith(".mid") else f"{base_name}.mid"
        stem_only = clean_name[:-4] if clean_name.endswith(".mid") else clean_name
        # Quitar sufijo _varN si existe para emparejar con track.name
        if "_var" in stem_only:
            stem_only = stem_only.rsplit("_var", 1)[0]
        self.directory.mkdir(parents=True, exist_ok=True)

        index = self._next_index
        while index <= self.MAX_INDEX:
            if not self._index_taken(index):
                candidate = build_timestamped_filename(
                    clean_name,
                    directory=self.directory,
                    timestamp=self.timestamp,
                    tag=self.tag or "kit",
                    index=index,
                )
                self._next_index = index + 1
                self.reserved.append(candidate)
                if self.artist_key and _is_imprintable_companion_stem(stem_only):
                    _PENDING_KIT_IMPRINTS.append((stem_only, self.artist_key))
                return candidate
            index += 1

        raise RuntimeError(
            f"Sin correlativos libres ({self.MAX_INDEX}) para '{clean_name}' "
            f"con la etiqueta '{self.tag or 'kit'}' en este minuto. "
            "Usa otra etiqueta con --set-name."
        )

    def _index_taken(self, index: int) -> bool:
        """True si el índice ya está usado por otro clip del mismo set y minuto."""
        tag = self.tag or "kit"
        prefix = f"{self.timestamp}{tag}_{index:02d}_"
        if any(p.name.startswith(prefix) for p in self.reserved):
            return True
        return any(self.directory.glob(f"{prefix}*.mid"))

    @property
    def count(self) -> int:
        return len(self.reserved)


def resolve_same_pitch_overlaps(notes: List[dict], min_duration: int = 1) -> List[dict]:
    """
    Corrige solapes entre notas del MISMO pitch (mutándolas in-place).

    Un gate de slide 303 (> 1.0) puede solapar la nota siguiente. Si ambas tienen el mismo
    pitch, el Note-Off de la primera llega después del Note-On de la segunda y la silencia.
    Aquí se acorta la nota anterior hasta el ataque de la siguiente.

    `notes` es una lista de dicts con al menos 'tick', 'dur' y 'note'.
    """
    notes.sort(key=lambda n: (n["tick"], n["note"]))

    # La humanización puede colapsar dos eventos en el mismo tick. Dos Note-On del mismo
    # pitch en el mismo tick son ambiguos (un solo Note-Off apagaría ambos): se conserva
    # el más fuerte / largo.
    unique: List[dict] = []
    for n in notes:
        if unique and unique[-1]["tick"] == n["tick"] and unique[-1]["note"] == n["note"]:
            prev = unique[-1]
            if (n["vel"], n["dur"]) > (prev["vel"], prev["dur"]):
                unique[-1] = n
            continue
        unique.append(n)
    notes[:] = unique

    for i, current in enumerate(notes):
        end = current["tick"] + current["dur"]
        for later in notes[i + 1:]:
            if later["tick"] >= end:
                break
            if later["note"] == current["note"]:
                current["dur"] = max(1, later["tick"] - current["tick"])
                break
    return notes


def add_notes_to_track(
    track: "MidiTrack",
    notes: List[dict],
    channel: int = 0,
    artist_style: Optional[str] = None,
) -> int:
    """
    Escribe notas (dicts con 'tick', 'dur', 'note' y 'vel') en una pista.

    Si la pista forma parte de un kit asociado a un artista (reservado vía `KitNamer`
    o indicado en `artist_style`), adapta primero la rejilla rítmica, articulación
    (gates, ligaduras, ratchets 1/32) y swing al perfil investigado de ese artista
    en `midi_core`, manteniendo la paleta de intervalos de la pista.
    """
    effective_artist = resolve_artist_key(artist_style) if artist_style else None
    if effective_artist is None and _PENDING_KIT_IMPRINTS:
        tname = getattr(track, "name", "") or ""
        for idx, (expected_stem, a_key) in enumerate(_PENDING_KIT_IMPRINTS):
            if expected_stem == tname or tname.startswith(expected_stem) or expected_stem.startswith(tname):
                effective_artist = a_key
                _PENDING_KIT_IMPRINTS.pop(idx)
                break

    if effective_artist and _is_imprintable_companion_stem(getattr(track, "name", "")):
        imprint_artist_rhythm(notes, effective_artist, track_name=getattr(track, "name", ""))

    resolve_same_pitch_overlaps(notes)

    for n in notes:
        track.add_note(
            tick=n["tick"],
            duration_ticks=n["dur"],
            note=n["note"],
            velocity=n["vel"],
            channel=channel,
        )
    return len(notes)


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


def midi_to_note_name(note: int) -> str:
    """Convierte un número MIDI a notación científica (C4 = 60): 50 -> 'D3'."""
    names = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
    note = max(0, min(127, int(note)))
    return f"{names[note % 12]}{note // 12 - 1}"


# ---------------------------------------------------------------------------
# Análisis rítmico: comparar patrones por ritmo, no por altura
# ---------------------------------------------------------------------------
# Dos artistas pueden compartir tonalidad y aun así sonar completamente distintos:
# lo que los separa es DÓNDE golpean, QUÉ subdivisión usan y CUÁNTO duran las notas.
def onset_mask(
    notes: List[dict],
    steps: int = 64,
    steps_per_bar: int = 16,
) -> List[int]:
    """
    Rejilla rítmica: cuántas notas atacan en cada paso del loop.

    `steps_per_bar` es la resolución por compás (16 = semicorcheas, 32 = fusas).
    Usa división entera con tolerancia de +15 ticks para absorber micro-timing negativo
    sin que las fusas (+60 ticks) o el swing se redondeen al paso siguiente.
    """
    ticks_per_step = TICKS_PER_BAR // steps_per_bar
    mask = [0] * steps
    for n in notes:
        step = int((max(0, n["tick"]) + 15) // ticks_per_step) % steps
        mask[step] += 1
    return mask


def accent_mask(
    notes: List[dict],
    steps: int = 64,
    steps_per_bar: int = 16,
    threshold: int = 112,
) -> List[int]:
    """Rejilla de acentos: pasos donde hay al menos una nota con velocity >= `threshold`."""
    ticks_per_step = TICKS_PER_BAR // steps_per_bar
    mask = [0] * steps
    for n in notes:
        vel = n.get("vel", n.get("velocity", 0))
        if vel >= threshold:
            step = int((max(0, n["tick"]) + 15) // ticks_per_step) % steps
            mask[step] = 1
    return mask


def gate_mask(
    notes: List[dict],
    steps: int = 64,
) -> List[int]:
    """
    Rejilla de duración/subdivisión en fusas (2 sub-pasos por semicorchea).

    Distingue un stab staccato (1 fusa activa) de una nota normal, un slide legato
    o una ligadura multi-paso (`_`), así como los ratchets de fusa (`r`).
    """
    sub_steps = steps * 2
    mask = [0] * sub_steps
    for n in notes:
        start = int((max(0, n["tick"]) + 10) // TICKS_PER_32ND)
        dur = n.get("dur", n.get("duration", TICKS_PER_32ND))
        span = max(1, int(round(dur / TICKS_PER_32ND)))
        for s in range(start, start + span):
            mask[s % sub_steps] = 1
    return mask


def jaccard(a: List[int], b: List[int]) -> float:
    """Similitud de Jaccard entre dos rejillas: 1.0 = idénticas, 0.0 = disjuntas."""
    na, nb = len(a), len(b)
    if na != nb:
        raise ValueError(f"Rejillas de distinto tamaño: {na} vs {nb}")
    sa = {i for i, v in enumerate(a) if v}
    sb = {i for i, v in enumerate(b) if v}
    if not sa and not sb:
        return 1.0
    return len(sa & sb) / len(sa | sb)


def rhythm_similarity(notes_a: List[dict], notes_b: List[dict], steps: int = 64) -> float:
    """Similitud rítmica combinada (ataques 1/16 y 1/32 + acentos + duración/gate)."""
    onset16 = jaccard(onset_mask(notes_a, steps, 16), onset_mask(notes_b, steps, 16))
    onset32 = jaccard(onset_mask(notes_a, steps * 2, 32), onset_mask(notes_b, steps * 2, 32))
    accent = jaccard(accent_mask(notes_a, steps), accent_mask(notes_b, steps))
    gate = jaccard(gate_mask(notes_a, steps), gate_mask(notes_b, steps))
    return 0.35 * onset16 + 0.25 * onset32 + 0.20 * accent + 0.20 * gate


def rhythm_report(patterns: Dict[str, List[dict]], steps: int = 64) -> List[tuple]:
    """
    Compara todos los patrones entre sí y devuelve los pares ordenados por similitud.

    `patterns` es {nombre: lista de notas}. Devuelve [(similitud, nombre_a, nombre_b)]
    de más a menos parecido, útil para detectar dos estilos que son el mismo ritmo.
    """
    nombres = sorted(patterns)
    pares = []
    for i, na in enumerate(nombres):
        for nb in nombres[i + 1:]:
            pares.append((rhythm_similarity(patterns[na], patterns[nb], steps), na, nb))
    pares.sort(reverse=True)
    return pares


def format_onset_grid(notes: List[dict], steps: int = 16) -> str:
    """Representación ASCII de una rejilla de ataques: '#' golpea, '.' silencio."""
    return "".join("#" if v else "." for v in onset_mask(notes, steps))


# ---------------------------------------------------------------------------
# Motor central de firmas rítmicas por artista (investigadas en YouTube)
# ---------------------------------------------------------------------------
# Símbolos del esqueleto de 16 pasos (1 compás):
#   '.' silencio
#   'x' nota normal
#   'X' acento (velocidad alta, apertura del filtro 303)
#   'g' nota fantasma (ghost note percusiva de baja velocidad)
#   's' slide (acento + gate > 1.0 para portamento legato 303)
#   '_' ligadura (prolonga la nota anterior +1 semicorchea; permite corcheas y negras)
#   'r' ratchet 1/32 (doble golpe de fusa dentro del paso de semicorchea)
VALID_RHYTHM_SYMBOLS = frozenset(".xXgs_r")
GATE_X, GATE_ACCENT, GATE_GHOST, GATE_SLIDE = 0, 1, 2, 3

ARTIST_RHYTHM_PROFILES: Dict[str, Dict[str, Any]] = {
    "dax_j": {
        "artist": "Dax J",
        "stem": "DaxJ",
        "label": "UK Warehouse Euclidean Acid",
        "bpm": 144.0,
        "root": 48,  # C3
        "youtube_refs": (
            "Dax J - 'Speedball' (Monnom Black, YouTube)",
            "Dax J - 'Universal Future' / Awakenings Warehouse Set (YouTube)",
        ),
        "skeleton_a": "X.xX.xX.xX.xX.s.",
        "skeleton_b": "X.xX.xX.sX.xXxs.",
        "phrase": "ABAB",
        "gate": (0.52, 0.58, 0.34, 1.18),
        "contour": (-12, 0, 1, 6, 7, 12),
        "motif_a": (0, 0, 1, 0, 6, 0, 7, 0, 1, 12),
        "motif_b": (0, 1, 6, 0, 12, 1, 0, 6, 7, 12, 1),
        "octave_leap": 0.16,
        "swing": 0.10,
        "root_bias": 0.68,
        "fill": "ascend",
        "kick_style": "rolling",
        "kick_a": "X..gX.g.X..gX.gx",
        "kick_b": "X..gX.gxX.g.X.rx",
        "kick_phrase": "ABAB",
        "kick_gate": (0.58, 0.72, 0.36, 1.05),
        "vel": (127, 96, 62),
        "humanize": 2,
        "pad_style": "matrix_dark",
        "lead_style": "combat_lead",
        "desc": "Groove euclidiano de warehouse británico con shuffle 909 (swing 0.10), huecos de respiración y tensión frigia/tritono.",
    },
    "chris_liebing": {
        "artist": "Chris Liebing",
        "stem": "ChrisLiebing",
        "label": "CLR Polymetric Sub-Sequence",
        "bpm": 133.0,
        "root": 45,  # A2
        "youtube_refs": (
            "Chris Liebing - 'Aufbau' (CLR, YouTube)",
            "Chris Liebing Live Modular & Maschine Hybrid Setup (Electronic Beats YouTube)",
        ),
        "skeleton_a": ".X..x.X..x.X..x.",
        "skeleton_b": ".X..x.X.x..X..s.",
        "phrase": "ABAB",
        "gate": (0.62, 0.68, 0.38, 1.12),
        "contour": (-12, 0, 5, 7),
        "motif_a": (0, -12, 0, 7, 0, -12),
        "motif_b": (0, -12, 5, 0, 7, 0, -12),
        "octave_leap": 0.06,
        "swing": 0.04,
        "root_bias": 0.82,
        "fill": "linear",
        "kick_style": "hybrid",
        "kick_a": "X...X..gX...X..x",
        "kick_b": "X..gX...X..xX...",
        "kick_phrase": "ABAB",
        "kick_gate": (0.78, 0.94, 0.48, 1.15),
        "vel": (124, 92, 60),
        "humanize": 2,
        "pad_style": "corpo_cathedral",
        "lead_style": "razor_lead",
        "desc": "Sub-secuencia modular polimétrica (pasos 2-7-12) que esquiva el pulso 1, registro grave profundo sin chillidos rave.",
    },
    "999999999": {
        "artist": "999999999",
        "stem": "999999999",
        "label": "Hardware 303 Ratchet Assault",
        "bpm": 148.0,
        "root": 43,  # G2
        "youtube_refs": (
            "999999999 - '300000003' / '000000005' (NineTimesNine, YouTube)",
            "999999999 Live Hardware Set @ Awakenings (YouTube)",
        ),
        "skeleton_a": "Xr.x..r.X.r..x.r",
        "skeleton_b": "Xr.x..r.s.r..xrx",
        "phrase": "AABB",
        "gate": (0.24, 0.28, 0.18, 1.08),
        "contour": (0, 1, 12, 13, 24),
        "motif_a": (0, 12, 13, 0, 1, 12, 0, 13, 24, 0, 12, 24),
        "motif_b": (0, 13, 24, 1, 12, 24, 13, 0, 24, 1, 12, 13, 24),
        "octave_leap": 0.35,
        "swing": 0.00,
        "root_bias": 0.50,
        "fill": "burst32",
        "kick_style": "stutter",
        "kick_a": "Xr.xX..rXr.xX..r",
        "kick_b": "Xr.xX..rXr.xXrXr",
        "kick_phrase": "AABB",
        "kick_gate": (0.32, 0.40, 0.22, 0.85),
        "vel": (127, 104, 70),
        "humanize": 3,
        "pad_style": "cryo_sleep",
        "lead_style": "sync_screamer",
        "desc": "Asalto hardware 303+909 con ratchets de fusa 1/32 ('r'), decay de filtro ultra-corto (gate 0.24) y saltos de doble octava.",
    },
    "sara_landry": {
        "artist": "Sara Landry",
        "stem": "SaraLandry",
        "label": "Kick-Ducked Psy-Gallop Acid",
        "bpm": 152.0,
        "root": 45,  # A2
        "youtube_refs": (
            "Sara Landry - 'Legacy' / 'Peer Pressure' (Hekate, YouTube)",
            "Sara Landry Live @ Verknipt & Psy-Gallop Hard Techno Breakdown (YouTube)",
        ),
        "skeleton_a": ".gxX.gxX.gxX.gxX",
        "skeleton_b": ".gxX.gxs.gxX.gxs",
        "phrase": "ABBA",
        "gate": (0.34, 0.38, 0.22, 1.12),
        "contour": (0, 1, 3, 12, 13),
        "motif_a": (0, 0, 12, 0, 0, 12, 0, 3, 12, 0, 1, 13),
        "motif_b": (0, 0, 12, 0, 3, 13, 0, 0, 12, 0, 12, 13),
        "octave_leap": 0.24,
        "swing": 0.03,
        "root_bias": 0.60,
        "fill": "stutter",
        "kick_style": "rolling",
        "kick_a": "XggxXggxXggxXggx",
        "kick_b": "XggxXggrXggxXggr",
        "kick_phrase": "ABBA",
        "kick_gate": (0.40, 0.48, 0.26, 0.90),
        "vel": (127, 98, 64),
        "humanize": 2,
        "pad_style": "neon_rain",
        "lead_style": "extra_terra",
        "desc": "Galope psy-techno ('.gxX') con silencio total en los 4 bombos (pasos 1, 5, 9, 13) y empuje acentuado en la 4ª semicorchea.",
    },
    "i_hate_models": {
        "artist": "I Hate Models",
        "stem": "IHateModels",
        "label": "EBM Sustained Melodic Acid",
        "bpm": 144.0,
        "root": 40,  # E2
        "youtube_refs": (
            "I Hate Models - 'Daydream' (Warehouse Memories EP, ARTS, YouTube)",
            "I Hate Models - 'Werewolf Disco Club' (Disco Inferno, YouTube)",
        ),
        "skeleton_a": "X_.x_.s___.X_.x_",
        "skeleton_b": "X_.s_.x___.X_.s_",
        "phrase": "ABAB",
        "gate": (0.92, 0.98, 0.65, 1.28),
        "contour": (0, 3, 7, 8, 10, 12, 14, 15),
        "motif_a": (0, 3, 7, 10, 8),
        "motif_b": (0, 7, 12, 15, 14),
        "octave_leap": 0.22,
        "swing": 0.00,
        "root_bias": 0.52,
        "fill": "climb",
        "kick_style": "syncopated",
        "kick_a": "X_..X_..X.X_.x..",
        "kick_b": "X_..X_.x..X_.X_.",
        "kick_phrase": "ABAB",
        "kick_gate": (0.82, 0.98, 0.50, 1.20),
        "vel": (126, 90, 58),
        "humanize": 2,
        "pad_style": "synthetic_tears",
        "lead_style": "neon_blade",
        "desc": "Arpegio EBM melancólico 3-contra-4 con notas ligadas de varios pasos ('_') y slides expresivos sobre 6ª, 7ª y 9ª.",
    },
    "amelie_lens": {
        "artist": "Amelie Lens",
        "stem": "AmelieLens",
        "label": "Peak-Time Offbeat Bounce",
        "bpm": 138.0,
        "root": 45,  # A2
        "youtube_refs": (
            "Amelie Lens - 'Exhale' / 'Higher' (Lenske, YouTube)",
            "Amelie Lens @ Awakenings / Cercle Peak-Time Set (YouTube)",
        ),
        "skeleton_a": "..X...X...X...X.",
        "skeleton_b": "..X...X..gX..gXs",
        "phrase": "AABB",
        "gate": (0.42, 0.48, 0.26, 1.16),
        "contour": (0, 3, 7, 10, 12),
        "motif_a": (0, 12, 7, 12),
        "motif_b": (0, 12, 3, 7, 10, 12, 15),
        "octave_leap": 0.20,
        "swing": 0.06,
        "root_bias": 0.65,
        "fill": "peak",
        "kick_style": "offbeat_push",
        "kick_a": "X.g.X.g.X.g.X.g.",
        "kick_b": "X.g.X.g.X.gxX.gX",
        "kick_phrase": "AABB",
        "kick_gate": (0.50, 0.62, 0.32, 0.95),
        "vel": (127, 96, 62),
        "humanize": 2,
        "pad_style": "ghost_choir",
        "lead_style": "neon_samurai",
        "desc": "Rebote limpio en las corcheas a contratiempo (pasos 3, 7, 11, 15) dejando libre el bombo, con pickups fantasma en el compás B.",
    },
    "charlotte_de_witte": {
        "artist": "Charlotte de Witte",
        "stem": "CharlotteDeWitte",
        "label": "KNTXT Paired Pedal-Tone Acid",
        "bpm": 138.0,
        "root": 43,  # G2
        "youtube_refs": (
            "Charlotte de Witte - 'Overdrive' / 'Doppler' (KNTXT, YouTube)",
            "Charlotte de Witte - 'Sgadi Li Mi' (KNTXT, YouTube)",
        ),
        "skeleton_a": "Xx...xx.Xx..xx..",
        "skeleton_b": "Xx...xs.Xx..x.s.",
        "phrase": "ABAB",
        "gate": (0.48, 0.54, 0.32, 1.16),
        "contour": (0, 0, 0, 1, 3, 7),
        "motif_a": (0, 0, 0, 1, 0, 0, 3, 0),
        "motif_b": (0, 0, 1, 3, 0, 0, 0, 7),
        "octave_leap": 0.08,
        "swing": 0.08,
        "root_bias": 0.85,
        "fill": "pivot",
        "kick_style": "hybrid",
        "kick_a": "X_g.X_..X_g.X_..",
        "kick_b": "X_g.X_..X_g.X_x.",
        "kick_phrase": "ABAB",
        "kick_gate": (0.88, 1.12, 0.42, 1.30),
        "vel": (126, 92, 60),
        "humanize": 2,
        "pad_style": "matrix_dark",
        "lead_style": "combat_lead",
        "desc": "Pares hipnóticos de semicorcheas sobre nota pedal seguidos de vacíos de dos pasos para el rumble oscuro de KNTXT.",
    },
    "boston_168": {
        "artist": "Boston 168",
        "stem": "Boston168",
        "label": "Liquid 126 BPM Modular Acid",
        "bpm": 126.0,
        "root": 40,  # E2
        "youtube_refs": (
            "Boston 168 - 'Oblivion' (Odd Even, 126 BPM, E Minor, YouTube)",
            "Boston 168 Live Analog TB-303 & Modular Jam (YouTube)",
        ),
        "skeleton_a": "X___...s___...x_",
        "skeleton_b": "X___...s__..s__.",
        "phrase": "ABBB",
        "gate": (0.96, 1.05, 0.65, 1.32),
        "contour": (0, 3, 5, 7, 10, 12),
        "motif_a": (0, 7, 10),
        "motif_b": (0, 12, 7),
        "octave_leap": 0.15,
        "swing": 0.00,
        "root_bias": 0.72,
        "fill": "slide_run",
        "kick_style": "rolling",
        "kick_a": "X__...g.X__....g",
        "kick_b": "X__...g.X__..x..",
        "kick_phrase": "ABBB",
        "kick_gate": (0.95, 1.20, 0.46, 1.40),
        "vel": (122, 86, 56),
        "humanize": 3,
        "pad_style": "braindance_memory",
        "lead_style": "void_screamer",
        "desc": "Acid analógico líquido a 126 BPM estilo 'Oblivion': solo 3 ataques por compás con ligaduras de 4 pasos ('___') y portamentos profundos.",
    },
    "reinier_zonneveld": {
        "artist": "Reinier Zonneveld",
        "stem": "ReinierZonneveld",
        "label": "Filth on Acid Octave Seesaw",
        "bpm": 146.0,
        "root": 43,  # G2
        "youtube_refs": (
            "Reinier Zonneveld - 'Hard Gaan' / 'Acid Octopus' (Filth on Acid, YouTube)",
            "Reinier Zonneveld Karren Maar Live 303 Set (YouTube)",
        ),
        "skeleton_a": "xX.xxX.xxX.xxX.x",
        "skeleton_b": "xX.xxX.sxX.xxX.s",
        "phrase": "AABB",
        "gate": (0.44, 0.48, 0.28, 1.18),
        "contour": (0, 7, 10, 12, 15),
        "motif_a": (0, 12, 0, 0, 12, 7, 0, 12, 0, 0, 12, 10),
        "motif_b": (0, 12, 0, 0, 12, 15, 0, 12, 7, 0, 12, 15),
        "octave_leap": 0.38,
        "swing": 0.00,
        "root_bias": 0.58,
        "fill": "octave_bounce",
        "kick_style": "hybrid",
        "kick_a": "Xx..Xx..Xx..Xx.g",
        "kick_b": "Xx..Xx.gXx..Xxx.",
        "kick_phrase": "AABB",
        "kick_gate": (0.46, 0.56, 0.30, 0.92),
        "vel": (127, 96, 62),
        "humanize": 2,
        "pad_style": "neon_rain",
        "lead_style": "laser_katana",
        "desc": "Subibaja de octava 'xX.x' en cada tiempo: tónica grave en el pulso, octava acentuada en la 2ª semicorchea y hueco en la 3ª.",
    },
    "t78": {
        "artist": "T78",
        "stem": "T78",
        "label": "Swung 'Acid Lick' Hook",
        "bpm": 132.0,
        "root": 45,  # A2
        "youtube_refs": (
            "T78 & ROBPM - 'Acid Lick' (Autektone, 132 BPM, YouTube)",
            "T78 - 'Megator' (Autektone, YouTube)",
        ),
        "skeleton_a": "Xxx.x.......X.s.",
        "skeleton_b": "Xxx.x...X.s.X.x.",
        "phrase": "ABAB",
        "gate": (0.32, 0.36, 0.22, 1.12),
        "contour": (0, 1, 3, 6, 7, 10, 12),
        "motif_a": (0, 0, 12, 7, 12, 10),
        "motif_b": (0, 0, 12, 7, 10, 12, 6, 3),
        "octave_leap": 0.20,
        "swing": 0.14,
        "root_bias": 0.65,
        "fill": "turnaround",
        "kick_style": "offbeat_push",
        "kick_a": "X..xX...X.....x.",
        "kick_b": "X..xX...X...X.xX",
        "kick_phrase": "ABAB",
        "kick_gate": (0.66, 0.78, 0.38, 1.08),
        "vel": (127, 94, 60),
        "humanize": 2,
        "pad_style": "braindance_memory",
        "lead_style": "sync_screamer",
        "desc": "Hook de pregunta y respuesta estilo 'Acid Lick' a 132 BPM: gate staccato (0.32), swing marcado (0.14) y bolsillo de silencio central.",
    },
    "hardfloor": {
        "artist": "Hardfloor",
        "stem": "Hardfloor",
        "label": "1992 Acperience Tie-Slide Funk",
        "bpm": 136.0,
        "root": 42,  # F#2
        "youtube_refs": (
            "Hardfloor - 'Acperience 1' (Harthouse 1992, YouTube)",
            "Hardfloor Acperience 1 Roland TB-303 Pattern Analysis (Ducktronic YouTube)",
        ),
        "skeleton_a": "x.s_x.x.s_x.xXs.",
        "skeleton_b": "x.s_x.s_x.x.sXx.",
        "phrase": "AAAB",
        "gate": (0.48, 0.54, 0.32, 1.22),
        "contour": (-12, 0, 3, 7, 10, 12, 15, 19),
        "motif_a": (0, 7, 12, -12, 10, 0, 7, 12, 15),
        "motif_b": (0, 12, 7, 15, 10, -12, 0, 12, 19),
        "octave_leap": 0.26,
        "swing": 0.02,
        "root_bias": 0.58,
        "fill": "acperience",
        "kick_style": "syncopated",
        "kick_a": "X..X..x.X.x.X...",
        "kick_b": "X..X..x...X.X.x.",
        "kick_phrase": "AAAB",
        "kick_gate": (0.58, 0.72, 0.36, 1.02),
        "vel": (127, 98, 64),
        "humanize": 1,
        "pad_style": "synthetic_tears",
        "lead_style": "extra_terra",
        "desc": "Funk 303 sincopado estilo 'Acperience 1' (1992): slides ligados que cruzan el pulso ('s_') y saltos psicodélicos de 5ª y 8ª.",
    },
    "klangkuenstler": {
        "artist": "Klangkuenstler",
        "stem": "Klangkuenstler",
        "label": "Schranz Offbeat Stab & Ratchet",
        "bpm": 150.0,
        "root": 42,  # F#2
        "youtube_refs": (
            "Klangkuenstler - 'Weltschmerz' / 'Deine Angst' (Outworld, YouTube)",
            "Klangkuenstler @ Verknipt / Boiler Room Schranz Set (YouTube)",
        ),
        "skeleton_a": "..x.r..X.r.X..r.",
        "skeleton_b": "..x.r..X.r.X.rx.",
        "phrase": "ABAB",
        "gate": (0.20, 0.24, 0.16, 1.05),
        "contour": (0, 1, 6, 12, 13),
        "motif_a": (0, 1, 6, 12, 1, 6, 0, 13, 12),
        "motif_b": (0, 6, 1, 12, 6, 13, 1, 12, 6, 0),
        "octave_leap": 0.28,
        "swing": 0.00,
        "root_bias": 0.48,
        "fill": "stab32",
        "kick_style": "stutter",
        "kick_a": "X..r..x.X..r.x.r",
        "kick_b": "X..r..x.X.rx.rX.",
        "kick_phrase": "ABAB",
        "kick_gate": (0.24, 0.30, 0.18, 0.75),
        "vel": (127, 106, 72),
        "humanize": 3,
        "pad_style": "corpo_cathedral",
        "lead_style": "razor_lead",
        "desc": "Stabs metálicos de Schranz alemán (gate 0.20) a contratiempo con ametralladoras de fusas 1/32 ('r') y disonancia de semitono/tritono.",
    },
}


def validate_rhythm_signature(key: str, cfg: Dict[str, Any]) -> None:
    """
    Comprueba que una firma rítmica es válida y ejecutable.

    Rechaza longitudes distintas de 16, símbolos desconocidos, ligaduras '_' al inicio
    sin nota previa, frases que no sean 4 compases A/B y gates no positivos.
    """
    for campo in ("skeleton_a", "skeleton_b"):
        patron = cfg.get(campo)
        if not isinstance(patron, str) or len(patron) != 16:
            raise ValueError(f"{key}.{campo} debe tener 16 pasos; tiene {patron!r}")
        sobrantes = set(patron) - VALID_RHYTHM_SYMBOLS
        if sobrantes:
            raise ValueError(f"{key}.{campo} usa símbolos inválidos: {sorted(sobrantes)}")
        if not any(c in "xXgsr" for c in patron):
            raise ValueError(f"{key}.{campo} no tiene ni una nota")
        # Una ligadura '_' requiere una nota activa previa en el mismo compás
        seen_note = False
        for ch in patron:
            if ch in "xXgsr":
                seen_note = True
            elif ch == "." and not seen_note:
                continue
            elif ch == "_" and not seen_note:
                raise ValueError(f"{key}.{campo} empieza con ligadura '_' sin nota previa")

    frase = cfg.get("phrase", "ABAB")
    if len(frase) != 4 or set(frase) - {"A", "B"}:
        raise ValueError(f"{key}.phrase debe ser 4 compases A/B; es {frase!r}")

    gates = cfg.get("gate")
    if not gates or len(gates) != 4 or any(g <= 0 for g in gates):
        raise ValueError(f"{key}.gate debe ser cuatro duraciones positivas; es {gates!r}")

    if not cfg.get("contour"):
        raise ValueError(f"{key}.contour no puede estar vacío")

    # Validar firma de bombo del artista si está definida
    if "kick_a" in cfg or "kick_b" in cfg:
        for kcampo in ("kick_a", "kick_b"):
            kpat = cfg.get(kcampo)
            if not isinstance(kpat, str) or len(kpat) != 16:
                raise ValueError(f"{key}.{kcampo} debe tener 16 pasos; tiene {kpat!r}")
            ksob = set(kpat) - VALID_RHYTHM_SYMBOLS
            if ksob:
                raise ValueError(f"{key}.{kcampo} usa símbolos inválidos: {sorted(ksob)}")
            if not any(c in "xXgsr" for c in kpat):
                raise ValueError(f"{key}.{kcampo} no tiene ningún golpe")
            seen_k = False
            for ch in kpat:
                if ch in "xXgsr":
                    seen_k = True
                elif ch == "_" and not seen_k:
                    raise ValueError(f"{key}.{kcampo} empieza con ligadura '_' sin golpe previo")
        kfrase = cfg.get("kick_phrase", "ABAB")
        if len(kfrase) != 4 or set(kfrase) - {"A", "B"}:
            raise ValueError(f"{key}.kick_phrase debe ser 4 compases A/B; es {kfrase!r}")
        kgates = cfg.get("kick_gate")
        if not kgates or len(kgates) != 4 or any(g <= 0 for g in kgates):
            raise ValueError(f"{key}.kick_gate debe ser cuatro duraciones positivas; es {kgates!r}")


for _k, _c in ARTIST_RHYTHM_PROFILES.items():
    validate_rhythm_signature(_k, _c)


def resolve_artist_key(identifier: Optional[str]) -> Optional[str]:
    """
    Resuelve un identificador (clave 'dax_j', etiqueta 'DaxJ', subcarpeta o nombre de archivo)
    a la clave canónica en `ARTIST_RHYTHM_PROFILES`, o None si no corresponde.
    """
    if not identifier:
        return None
    raw = str(identifier).strip()
    low = raw.lower()
    if low in ARTIST_RHYTHM_PROFILES:
        return low
    norm = "".join(ch for ch in low if ch.isalnum())
    for key, cfg in ARTIST_RHYTHM_PROFILES.items():
        key_norm = "".join(ch for ch in key if ch.isalnum())
        stem_norm = "".join(ch for ch in cfg["stem"].lower() if ch.isalnum())
        if norm in (key_norm, stem_norm):
            return key

    # Si es una ruta o nombre compuesto (p. ej. YYYYMMDDHHMM_<Tag>_<NN>_... o Acid_Kick_<Tag>_4Bars)
    raw_path = Path(raw)
    candidates = [raw_path.stem]
    if raw_path.parent.name and raw_path.parent.name not in (".", "/"):
        candidates.append(raw_path.parent.name)

    for cand in candidates:
        cand_norm = "".join(ch for ch in cand.lower() if ch.isalnum())
        for key, cfg in ARTIST_RHYTHM_PROFILES.items():
            key_norm = "".join(ch for ch in key if ch.isalnum())
            stem_norm = "".join(ch for ch in cfg["stem"].lower() if ch.isalnum())
            if cand_norm in (key_norm, stem_norm):
                return key

        parts = [p for p in cand.split("_") if p]
        for token in parts:
            tok_norm = "".join(ch for ch in token.lower() if ch.isalnum())
            for key, cfg in ARTIST_RHYTHM_PROFILES.items():
                key_norm = "".join(ch for ch in key if ch.isalnum())
                stem_norm = "".join(ch for ch in cfg["stem"].lower() if ch.isalnum())
                if tok_norm in (key_norm, stem_norm):
                    return key
    return None


def get_artist_rhythm_profile(identifier: str) -> Dict[str, Any]:
    """Devuelve el perfil rítmico del artista o lanza ValueError si no existe."""
    key = resolve_artist_key(identifier)
    if key is None:
        raise ValueError(
            f"Estilo desconocido: {identifier!r}. "
            f"Disponibles: {', '.join(ARTIST_RHYTHM_PROFILES)}"
        )
    return ARTIST_RHYTHM_PROFILES[key]


def _is_imprintable_companion_stem(stem: str) -> bool:
    """
    True si el nombre de pista corresponde a un clip compañero de kit (GiveMeAcid,
    Rolling 303, Aggressive, Blade, Rush, Acid_Kick o Acid_HiHat) que debe adoptar el
    ritmo del artista.
    """
    if not stem:
        return False
    if stem.startswith("BassAcid_Artist_"):
        return False
    if stem.startswith(("Pad_", "Lead_")):
        return False
    return stem.startswith(("BassAcid_", "Acid_HiHat", "Acid_Kick"))


def _ev(tick: int, offset: int, vel: int, gate: float, slide: bool = False) -> Dict[str, Any]:
    """Evento interno en ticks, offset en semitonos y gate en múltiplos de semicorchea."""
    return {
        "tick": max(0, int(tick)),
        "offset": int(offset),
        "vel": int(vel),
        "gate": float(gate),
        "slide": bool(slide),
    }


def _step_tick(bar: int, step: float) -> int:
    """Tick de un paso (admite medios pasos para fusas 1/32)."""
    return bar * TICKS_PER_BAR + int(round(step * TICKS_PER_16TH))


# Redobles / turnarounds del último tiempo (pasos 12..15 del 4º compás),
# diseñados según la subdivisión real de cada artista para no igualar el final del loop.
def _fill_ascend(cfg: Dict[str, Any], bar: int, rng: random.Random) -> List[Dict[str, Any]]:
    accent, normal, _g = cfg["vel"]
    return [
        _ev(_step_tick(bar, 12), 0, normal, 0.55),
        _ev(_step_tick(bar, 13), 1, accent, 0.55),
        _ev(_step_tick(bar, 15), 6, accent, 1.18, True),
    ]


def _fill_linear(cfg: Dict[str, Any], bar: int, rng: random.Random) -> List[Dict[str, Any]]:
    accent, normal, _g = cfg["vel"]
    return [
        _ev(_step_tick(bar, 13), -12, normal, 0.65),
        _ev(_step_tick(bar, 14), 7, accent, 1.12, True),
    ]


def _fill_burst32(cfg: Dict[str, Any], bar: int, rng: random.Random) -> List[Dict[str, Any]]:
    seq = (0, 12, 1, 13, 0, 12, 13, 24)
    return [
        _ev(_step_tick(bar, 12 + i * 0.5), seq[i], min(127, 102 + i * 3), 0.22)
        for i in range(8)
    ]


def _fill_stutter(cfg: Dict[str, Any], bar: int, rng: random.Random) -> List[Dict[str, Any]]:
    """Sara Landry: mantiene libre el paso 12 (bombo 4) y dispara screech en fusas."""
    accent, normal, _g = cfg["vel"]
    return [
        _ev(_step_tick(bar, 13), 0, normal, 0.32),
        _ev(_step_tick(bar, 14), 12, accent, 0.24),
        _ev(_step_tick(bar, 14.5), 13, accent, 0.24),
        _ev(_step_tick(bar, 15), 12, accent, 0.24),
        _ev(_step_tick(bar, 15.5), 24, accent, 0.30),
    ]


def _fill_climb(cfg: Dict[str, Any], bar: int, rng: random.Random) -> List[Dict[str, Any]]:
    """I Hate Models: dos corcheas ligadas expresivas hacia la 9ª/3ª menor aguda."""
    accent, _n, _g = cfg["vel"]
    return [
        _ev(_step_tick(bar, 12), 10, accent, 1.90, True),
        _ev(_step_tick(bar, 14), 15, accent, 1.95, True),
    ]


def _fill_peak(cfg: Dict[str, Any], bar: int, rng: random.Random) -> List[Dict[str, Any]]:
    """Amelie Lens: doble golpe de contratiempo en los pasos 14 y 15."""
    accent, normal, _g = cfg["vel"]
    return [
        _ev(_step_tick(bar, 14), 12, normal, 0.48),
        _ev(_step_tick(bar, 15), 15, accent, 1.16, True),
    ]


def _fill_pivot(cfg: Dict[str, Any], bar: int, rng: random.Random) -> List[Dict[str, Any]]:
    """Charlotte de Witte: par hipnótico en pasos 12-13 y silencio en 14-15."""
    accent, normal, _g = cfg["vel"]
    return [
        _ev(_step_tick(bar, 12), 0, normal, 0.52),
        _ev(_step_tick(bar, 13), 1, accent, 1.16, True),
    ]


def _fill_slide_run(cfg: Dict[str, Any], bar: int, rng: random.Random) -> List[Dict[str, Any]]:
    """Boston 168: una sola nota larga con portamento de 4 pasos que resuelve al compás 1."""
    accent, _n, _g = cfg["vel"]
    return [_ev(_step_tick(bar, 12), 7, accent, 3.60, True)]


def _fill_octave_bounce(cfg: Dict[str, Any], bar: int, rng: random.Random) -> List[Dict[str, Any]]:
    """Reinier Zonneveld: rebote 0 -> +12 -> +24 con el hueco del 3er paso intacto."""
    accent, normal, _g = cfg["vel"]
    return [
        _ev(_step_tick(bar, 12), 0, normal, 0.44),
        _ev(_step_tick(bar, 13), 12, accent, 0.48),
        _ev(_step_tick(bar, 15), 24, accent, 1.18, True),
    ]


def _fill_turnaround(cfg: Dict[str, Any], bar: int, rng: random.Random) -> List[Dict[str, Any]]:
    """T78: respuesta 'Acid Lick' staccato en pasos 12 y 14."""
    accent, _n, _g = cfg["vel"]
    return [
        _ev(_step_tick(bar, 12), 12, accent, 0.36),
        _ev(_step_tick(bar, 14), 7, accent, 1.12, True),
    ]


def _fill_acperience(cfg: Dict[str, Any], bar: int, rng: random.Random) -> List[Dict[str, Any]]:
    """Hardfloor: salto de sub-octava a octava y 3ª menor con slide."""
    accent, normal, _g = cfg["vel"]
    return [
        _ev(_step_tick(bar, 12), -12, normal, 0.48),
        _ev(_step_tick(bar, 14), 12, accent, 1.22, True),
        _ev(_step_tick(bar, 15), 15, accent, 1.22, True),
    ]


def _fill_stab32(cfg: Dict[str, Any], bar: int, rng: random.Random) -> List[Dict[str, Any]]:
    """Klangkuenstler: ametralladora Schranz en fusas desde el paso 13."""
    accent, _n, _g = cfg["vel"]
    return [
        _ev(_step_tick(bar, 13), 1, accent, 0.20),
        _ev(_step_tick(bar, 13.5), 6, accent, 0.20),
        _ev(_step_tick(bar, 14), 12, accent, 0.24),
        _ev(_step_tick(bar, 15), 1, accent, 0.20),
        _ev(_step_tick(bar, 15.5), 13, accent, 0.24),
    ]


ARTIST_FILLS: Dict[str, Callable[[Dict[str, Any], int, random.Random], List[Dict[str, Any]]]] = {
    "ascend": _fill_ascend,
    "linear": _fill_linear,
    "burst32": _fill_burst32,
    "stutter": _fill_stutter,
    "climb": _fill_climb,
    "peak": _fill_peak,
    "pivot": _fill_pivot,
    "slide_run": _fill_slide_run,
    "octave_bounce": _fill_octave_bounce,
    "turnaround": _fill_turnaround,
    "acperience": _fill_acperience,
    "stab32": _fill_stab32,
}


def render_skeleton_bar(
    cfg: Dict[str, Any],
    skeleton: str,
    bar: int,
    rng: random.Random,
    step_range: range = range(16),
    motif_override: Optional[Tuple[int, ...]] = None,
) -> List[Dict[str, Any]]:
    """
    Renderiza un compás (o parte) a partir de su esqueleto de 16 pasos.

    Soporta:
      - '.' silencio
      - '_' ligadura que suma +1.0 semicorchea al evento anterior del compás
      - 'r' ratchet de fusa (2 golpes de 1/32 dentro del paso)
      - 'X', 'x', 'g', 's' con alturas guiadas por el motivo del artista (`motif_a`/`motif_b`)
        combinado con variaciones controladas del contorno (`contour`).
    """
    accent_vol, normal_vol, ghost_vol = cfg["vel"]
    gates = cfg["gate"]
    contour = cfg["contour"]
    root_bias = cfg.get("root_bias", 0.6)
    leap_chance = cfg.get("octave_leap", 0.2)
    swing = cfg.get("swing", 0.0)

    if motif_override is not None:
        motif = motif_override
    else:
        is_b = (skeleton == cfg.get("skeleton_b"))
        motif = cfg.get("motif_b" if is_b else "motif_a") or contour

    events: List[Dict[str, Any]] = []
    note_idx = 0

    for step in step_range:
        symbol = skeleton[step]
        if symbol == ".":
            continue

        if symbol == "_":
            if events:
                events[-1]["gate"] += 1.0
            continue

        offset_ticks = 0
        if swing and step % 2 == 1:
            offset_ticks = int(round(TICKS_PER_16TH * swing))
        tick = _step_tick(bar, step) + offset_ticks

        motif_semis = motif[note_idx % len(motif)]
        note_idx += 1

        if symbol == "r":
            # Ratchet 1/32: dos golpes rápidos de fusa dentro de la semicorchea
            r_gate = max(0.20, gates[GATE_X] * 0.75)
            semis_1 = motif_semis
            semis_2 = motif[note_idx % len(motif)] if rng.random() < 0.75 else rng.choice(contour)
            note_idx += 1
            events.append(_ev(tick, semis_1, max(1, accent_vol - 8), r_gate, False))
            events.append(_ev(tick + TICKS_PER_32ND, semis_2, accent_vol, r_gate, False))
            continue

        if symbol == "X":
            if motif_semis != 0 and rng.random() < 0.65:
                semis = motif_semis
            elif rng.random() < root_bias:
                semis = 0
            else:
                semis = rng.choice(contour)
            vel = accent_vol
            gate = gates[GATE_ACCENT]
            slide = False
        elif symbol == "s":
            opciones = [c for c in contour if c != 0] or [12]
            semis = motif_semis if (motif_semis != 0 and rng.random() < 0.75) else rng.choice(opciones)
            vel = accent_vol
            gate = gates[GATE_SLIDE]
            slide = True
        elif symbol == "g":
            semis = motif_semis if rng.random() < 0.70 else rng.choice(contour)
            vel = ghost_vol
            gate = gates[GATE_GHOST]
            slide = False
        else:  # 'x'
            semis = motif_semis if rng.random() < 0.75 else rng.choice(contour)
            vel = normal_vol
            gate = gates[GATE_X]
            slide = False

        if not slide and semis != 0 and rng.random() < leap_chance * 0.5:
            semis += 12 if rng.random() < 0.7 else -12

        events.append(_ev(tick, semis, vel, gate, slide))

    return events


def build_artist_rhythm_events(
    cfg: Dict[str, Any],
    total_bars: int,
    rng: random.Random,
) -> List[Dict[str, Any]]:
    """
    Construye la secuencia de eventos de `total_bars` compases siguiendo la firma del artista.

    El último tiempo (pasos 12..15) del compás final se reserva para el turnaround propio
    de cada artista, de modo que el 75 % del compás final sigue llevando su esqueleto y
    el remate mantiene su subdivisión característica.
    """
    phrase = cfg.get("phrase", "ABAB")
    skeletons = {"A": cfg["skeleton_a"], "B": cfg["skeleton_b"]}
    fill_fn = ARTIST_FILLS.get(cfg.get("fill", "ascend"), _fill_ascend)

    events: List[Dict[str, Any]] = []
    for bar in range(total_bars):
        skeleton = skeletons[phrase[bar % 4]]
        if bar == total_bars - 1:
            events.extend(render_skeleton_bar(cfg, skeleton, bar, rng, step_range=range(12)))
            events.extend(fill_fn(cfg, bar, rng))
        else:
            events.extend(render_skeleton_bar(cfg, skeleton, bar, rng))

    return events


def _derive_skeleton_variant(skeleton_a: str, skeleton_b: str, variant: int) -> Tuple[str, str, str]:
    """
    Genera una variación estructural del esqueleto del artista para cada pista compañera
    del kit (01 GiveMeAcid, 02 Rolling 303, 03 Aggressive, 04 Blade, 07 Rush) preservando
    la alineación de pulso (bloques de 4 semicorcheas) para respetar siempre el ducking de
    bombo, los contratiempos, las ligaduras y los ratchets del artista.
    """
    if variant == 1:
        # Call & Response (GiveMeAcid): primera mitad de A + segunda mitad de B, frase BABA
        va = skeleton_a[:8] + skeleton_b[8:]
        vb = skeleton_b[:8] + skeleton_a[8:]
        return _sanitize_derived_skeleton(va), _sanitize_derived_skeleton(vb), "BABA"
    if variant == 2:
        # Rolling 303: permuta los dos medios compases (8 pasos = 2 tiempos), frase ABBA
        va = skeleton_a[8:] + skeleton_a[:8]
        vb = skeleton_b[8:] + skeleton_b[:8]
        return _sanitize_derived_skeleton(va), _sanitize_derived_skeleton(vb), "ABBA"
    if variant == 3:
        # Aggressive Verknipt: invierte el orden de los 4 tiempos (preservando cada pulso)
        va = skeleton_b[12:16] + skeleton_b[8:12] + skeleton_b[4:8] + skeleton_b[0:4]
        vb = skeleton_a[12:16] + skeleton_a[8:12] + skeleton_a[4:8] + skeleton_a[0:4]
        return _sanitize_derived_skeleton(va), _sanitize_derived_skeleton(vb), "BABA"
    if variant == 4:
        # Rush Climax: rotación de 1 pulso completo (4 pasos) con frase BAAB
        va = skeleton_b[4:] + skeleton_b[:4]
        vb = skeleton_a[12:] + skeleton_a[:12]
        return _sanitize_derived_skeleton(va), _sanitize_derived_skeleton(vb), "BAAB"
    if variant == 5:
        # Blade 1-bar compact: combina primera mitad de B con segunda mitad de A
        va = skeleton_b[:8] + skeleton_a[8:]
        return _sanitize_derived_skeleton(va), _sanitize_derived_skeleton(skeleton_b), "AAAA"
    return skeleton_a, skeleton_b, "ABAB"


def _sanitize_derived_skeleton(skel: str) -> str:
    """Asegura que una rotación del esqueleto nunca empiece con ligadura '_' sin nota previa."""
    chars = list(skel[:16].ljust(16, "."))
    seen_note = False
    for i, ch in enumerate(chars):
        if ch in "xXgsr":
            seen_note = True
        elif ch == "_" and not seen_note:
            chars[i] = "X"
            seen_note = True
    if not any(c in "xXgsr" for c in chars):
        chars[0] = "X"
    return "".join(chars)


def build_artist_kick_notes(
    artist_key: str,
    total_bars: int = 4,
    note: int = 36,
    main_vol: int = 127,
    ghost_vol: int = 78,
    enable_ghosts: bool = True,
    enable_fill: bool = True,
    humanize: bool = True,
    seed: Optional[int] = None,
) -> Tuple[List[dict], int, int]:
    """
    Construye el patrón de bombo y rumble específico de un artista según su perfil
    (`kick_a`, `kick_b`, `kick_phrase`, `kick_gate`, `swing` y `fill`) en `ARTIST_RHYTHM_PROFILES`.

    Cada símbolo en `kick_a` / `kick_b`:
      - 'X': golpe principal de bombo acentuado (velocidad alta, gate de bombo del artista)
      - 'x': golpe secundario / doble bombo sincopado (velocidad media-alta)
      - 'g': ghost kick de rumble (velocidad baja-media)
      - 'r': ratchet de bombo en fusas 1/32 (dos golpes rápidos dentro del paso)
      - '_': prolonga la cola sub-grave del golpe anterior +1 semicorchea
      - '.': silencio

    Devuelve `(notes, main_hits, ghost_hits)`.
    """
    cfg = get_artist_rhythm_profile(artist_key)
    kick_a = cfg["kick_a"]
    kick_b = cfg["kick_b"]
    phrase = cfg.get("kick_phrase", cfg.get("phrase", "ABAB"))
    kgates = cfg.get("kick_gate", (0.60, 0.75, 0.38, 1.05))
    swing = cfg.get("swing", 0.0)
    max_hum = cfg.get("humanize", 2) if humanize else 0
    rng = random.Random(seed if seed is not None else (hash(("kick", artist_key, total_bars)) & 0xFFFFFFFF))

    end_tick = total_bars * TICKS_PER_BAR
    raw_events: List[Dict[str, Any]] = []

    for bar in range(total_bars):
        bar_idx = bar % 4
        skel = kick_a if phrase[bar_idx] == "A" else kick_b
        is_last = enable_fill and ((bar_idx == 3) or (bar == total_bars - 1))
        limit = 12 if is_last else 16

        bar_events: List[Dict[str, Any]] = []
        for step in range(limit):
            ch = skel[step]
            if ch == ".":
                continue
            if ch == "_":
                if bar_events:
                    bar_events[-1]["gate"] += 1.0
                continue
            if not enable_ghosts and ch in ("g", "r"):
                continue

            sw = int(round(TICKS_PER_16TH * swing)) if (swing and step % 2 == 1) else 0
            tick = _step_tick(bar, step) + sw

            if ch == "r":
                rg = max(0.18, kgates[GATE_X] * 0.65)
                bar_events.append({"tick": tick, "vel": max(40, ghost_vol + 6), "gate": rg, "is_ghost": True})
                bar_events.append({"tick": tick + TICKS_PER_32ND, "vel": min(127, ghost_vol + 22), "gate": rg, "is_ghost": True})
            elif ch == "X":
                beat_pos = (step // 4) % 4
                v_drop = (0, 4, 2, 5)[beat_pos]
                bar_events.append({"tick": tick, "vel": max(105, main_vol - v_drop), "gate": kgates[GATE_ACCENT], "is_ghost": False})
            elif ch == "x":
                bar_events.append({"tick": tick, "vel": max(88, min(122, int(main_vol * 0.86))), "gate": kgates[GATE_X], "is_ghost": False})
            elif ch == "g":
                bar_events.append({"tick": tick, "vel": max(35, min(100, ghost_vol)), "gate": kgates[GATE_GHOST], "is_ghost": True})

        if is_last:
            fill_fn = ARTIST_FILLS.get(cfg.get("fill", "ascend"), _fill_ascend)
            for fev in fill_fn(cfg, bar, rng):
                is_acc = fev["vel"] >= cfg["vel"][0] - 4
                if not enable_ghosts and not is_acc:
                    continue
                k_vel = max(108, main_vol - 3) if is_acc else max(48, min(104, ghost_vol + 10))
                k_gate = min(kgates[GATE_ACCENT], fev["gate"]) if is_acc else min(kgates[GATE_X], fev["gate"])
                bar_events.append({
                    "tick": fev["tick"],
                    "vel": k_vel,
                    "gate": max(0.18, k_gate),
                    "is_ghost": not is_acc,
                })

        raw_events.extend(bar_events)

    notes: List[dict] = []
    for ev in raw_events:
        t = ev["tick"]
        v = ev["vel"]
        if max_hum:
            t += rng.randint(-max_hum, max_hum)
            v += rng.randint(-2, 2) if not ev["is_ghost"] else rng.randint(-4, 4)
        t = max(0, min(end_tick - 1, t))
        dur = max(15, int(round(TICKS_PER_16TH * ev["gate"])))
        notes.append({
            "tick": t,
            "dur": dur,
            "note": max(0, min(127, int(note))),
            "vel": max(1, min(127, int(v))),
            "is_ghost": ev["is_ghost"],
            "_artist_kick_built": True,
        })

    resolve_same_pitch_overlaps(notes)
    main_hits = sum(1 for n in notes if not n.get("is_ghost"))
    ghost_hits = sum(1 for n in notes if n.get("is_ghost"))
    return notes, main_hits, ghost_hits


def imprint_artist_rhythm(
    notes: List[dict],
    artist_key: str,
    track_name: str = "",
    root_note: Optional[int] = None,
    seed: Optional[int] = None,
) -> List[dict]:
    """
    Imprime la firma rítmica investigada del artista sobre una lista de notas MIDI (in-place).

    Conserva el registro y la paleta de alturas de la pista original (`GiveMeAcid`,
    `Rolling_303`, `Aggressive_Verknipt`, `Blade`, `Rush`, `Acid_Kick` o `Acid_HiHat`), pero
    reemplaza su rejilla de tiempo, duraciones (gates/ligaduras/ratchets 1/32), acentos y swing
    por una variante propia del artista.
    """
    if not notes:
        return notes

    cfg = get_artist_rhythm_profile(artist_key)
    tname = (track_name or "").lower()

    # Determinar cuántos compases abarca el clip original a partir del último ataque
    max_onset = max(n["tick"] for n in notes)
    total_bars = max(1, int(max_onset // TICKS_PER_BAR) + 1)
    end_tick = total_bars * TICKS_PER_BAR

    # Caso 0: Kick -> usa la firma de bombo dedicada del artista (kick_a / kick_b)
    if "kick" in tname:
        if notes and notes[0].get("_artist_kick_built"):
            return notes
        kick_note = notes[0]["note"]
        rebuilt_kicks, _, _ = build_artist_kick_notes(
            artist_key=artist_key,
            total_bars=total_bars,
            note=kick_note,
            seed=seed,
        )
        notes[:] = rebuilt_kicks
        return notes

    # Caso 1: Hi-Hats -> adapta densidad, swing y ratchets 1/32 al groove del artista
    if "hihat" in tname or "hat" in tname:
        hat_note = notes[0]["note"]
        swing = cfg.get("swing", 0.0)
        skel_a, skel_b = cfg["skeleton_a"], cfg["skeleton_b"]
        phrase = cfg.get("phrase", "ABAB")
        new_hats: List[dict] = []
        for bar in range(total_bars):
            bar_tick = bar * TICKS_PER_BAR
            skel = skel_a if phrase[bar % 4] == "A" else skel_b
            for step in range(16):
                ch = skel[step]
                sw = int(round(TICKS_PER_16TH * swing)) if (swing and step % 2 == 1) else 0
                tick = bar_tick + step * TICKS_PER_16TH + sw
                is_offbeat = (step % 4 == 2)
                if is_offbeat:
                    # Contratiempo principal siempre presente pero con gate del artista
                    dur = max(25, int(TICKS_PER_16TH * max(0.35, min(0.85, cfg["gate"][1]))))
                    new_hats.append({"tick": tick, "dur": dur, "note": hat_note, "vel": 124})
                elif ch == "r":
                    # Doble hi-hat en fusas (999999999 / Klangkuenstler)
                    new_hats.append({"tick": tick, "dur": TICKS_PER_32ND - 6, "note": hat_note, "vel": 96})
                    new_hats.append({"tick": tick + TICKS_PER_32ND, "dur": TICKS_PER_32ND - 6, "note": hat_note, "vel": 114})
                elif ch in ("X", "s"):
                    new_hats.append({"tick": tick, "dur": int(TICKS_PER_16TH * 0.45), "note": hat_note, "vel": 92})
                elif ch in ("x", "g"):
                    new_hats.append({"tick": tick, "dur": int(TICKS_PER_16TH * 0.35), "note": hat_note, "vel": 64})
        notes[:] = new_hats
        return notes

    # Caso 2: Líneas de bajo compañeras -> extraer paleta de intervalos de la pista original
    if root_note is None:
        # Estimar la tónica como la nota más frecuente en registro central
        counts: Dict[int, int] = {}
        for n in notes:
            counts[n["note"]] = counts.get(n["note"], 0) + 1
        root_note = max(counts, key=lambda k: (counts[k], -abs(k - cfg["root"])))

    extracted_offsets = [int(n["note"]) - int(root_note) for n in notes]
    if not extracted_offsets:
        extracted_offsets = list(cfg["contour"])

    if "givemeacid" in tname:
        variant = 1
    elif "rolling" in tname:
        variant = 2
    elif "aggressive" in tname:
        variant = 3
    elif "rush" in tname:
        variant = 4
    elif "blade" in tname:
        variant = 5
    else:
        variant = 1

    skel_a, skel_b, phrase = _derive_skeleton_variant(
        cfg["skeleton_a"], cfg["skeleton_b"], variant
    )
    variant_cfg = dict(cfg)
    variant_cfg["skeleton_a"] = skel_a
    variant_cfg["skeleton_b"] = skel_b
    variant_cfg["phrase"] = phrase

    # Combinar el motivo propio del artista con los intervalos característicos de la pista
    artist_motif = list(cfg.get("motif_a", cfg["contour"]))
    blended_motif = tuple(
        artist_motif[i % len(artist_motif)] if i % 2 == 0 else extracted_offsets[i % len(extracted_offsets)]
        for i in range(max(len(artist_motif), min(12, len(extracted_offsets))))
    )

    rng = random.Random(seed if seed is not None else (hash((artist_key, tname, len(notes))) & 0xFFFFFFFF))
    events: List[Dict[str, Any]] = []
    fill_fn = ARTIST_FILLS.get(cfg.get("fill", "ascend"), _fill_ascend)

    for bar in range(total_bars):
        skel = skel_a if phrase[bar % 4] == "A" else skel_b
        if total_bars > 1 and bar == total_bars - 1:
            events.extend(render_skeleton_bar(variant_cfg, skel, bar, rng, step_range=range(12), motif_override=blended_motif))
            events.extend(fill_fn(variant_cfg, bar, rng))
        else:
            events.extend(render_skeleton_bar(variant_cfg, skel, bar, rng, motif_override=blended_motif))

    max_humanize = cfg.get("humanize", 2)
    rebuilt: List[dict] = []
    for ev in events:
        tick = ev["tick"]
        if max_humanize and variant != 5:
            tick += rng.randint(-max_humanize, max_humanize)
        tick = max(0, min(end_tick - 1, tick))
        rebuilt.append({
            "tick": tick,
            "dur": max(1, int(round(TICKS_PER_16TH * ev["gate"]))),
            "note": max(0, min(127, int(root_note) + ev["offset"])),
            "vel": max(1, min(127, ev["vel"])),
        })

    notes[:] = rebuilt
    return notes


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
        tick = max(0, int(tick))
        duration_ticks = max(1, int(duration_ticks))
        note = max(0, min(127, int(note)))
        velocity = max(1, min(127, int(velocity)))

        note_on = bytes([0x90 | ch, note, velocity])
        note_off = bytes([0x80 | ch, note, 0])

        self.events.append((tick, note_on))
        self.events.append((tick + duration_ticks, note_off))

    def build_track_chunk(self) -> bytes:
        def sort_key(item):
            tick, data = item
            priority = 0
            if data.startswith(b"\xff"):
                priority = -2
            elif (data[0] & 0xF0) == 0x80:
                priority = -1
            return (tick, priority)

        sorted_events = sorted(self.events, key=sort_key)
        track_bytes = bytearray()
        last_tick = 0

        for tick, data in sorted_events:
            delta = tick - last_tick
            last_tick = tick
            track_bytes.extend(encode_vlq(delta))
            track_bytes.extend(data)

        track_bytes.extend(encode_vlq(0) + b"\xff\x2f\x00")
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

    def save(self, filepath: Union[str, Path], copy_to_bitwig: bool = True, custom_bitwig_dir: Optional[Union[str, Path]] = None) -> List[Path]:
        """
        Guarda el archivo .mid localmente y opcionalmente en la carpeta de biblioteca de Bitwig.
        Si corresponde a un artista, lo organiza en una subcarpeta dedicada por artista tanto
        localmente como en Bitwig Library.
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

        if copy_to_bitwig:
            target_dir = None
            try:
                base_target = Path(custom_bitwig_dir).expanduser().resolve() if custom_bitwig_dir else get_bitwig_library_dir()
                artist_key = resolve_artist_key(path.name) or resolve_artist_key(path.parent.name)
                if artist_key and artist_key in ARTIST_RHYTHM_PROFILES:
                    artist_folder = ARTIST_RHYTHM_PROFILES[artist_key]["stem"]
                    if base_target.name != artist_folder:
                        target_dir = base_target / artist_folder
                    else:
                        target_dir = base_target
                else:
                    target_dir = base_target

                target_dir.mkdir(parents=True, exist_ok=True)
                bw_path = target_dir / path.name
                with open(bw_path, "wb") as f:
                    f.write(midi_bytes)
                saved_paths.append(bw_path)

                # Si ya existe un archivo de texto de ReplicantWave compañero, copiarlo a Bitwig
                seq_file = path.with_name(path.stem + "_ReplicantWaveSeq.txt")
                if seq_file.exists():
                    bw_seq_path = target_dir / seq_file.name
                    bw_seq_path.write_bytes(seq_file.read_bytes())
            except Exception as e:
                print(f"[Aviso] No se pudo copiar a Bitwig Library ({target_dir}): {e}")

        return saved_paths


if __name__ == "__main__":
    # Permite ejecutar `python3 midi_core.py` o `python3 midi_core.py --configure`
    prompt_and_configure_clips_dir()
