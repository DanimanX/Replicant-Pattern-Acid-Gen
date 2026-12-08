#!/usr/bin/env python3
"""
gui_generator.py - Interfaz gráfica de Replicant Pattern Acid Gen (Bitwig Studio y REAPER).
Permite generar con un solo clic patrones de bajo 303, agresivo, Blade (16 notas), Rush (KI/KI),
Give Me Acid (Marie Vaunt & A*S*Y*S @ 135 BPM), bombos y hi-hats.
Soporta selector de estilos con auto-ajuste de BPM/Tónica y selección de DAW de destino y carpetas multiplataforma.
"""

import sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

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
    open_folder,
    get_timestamp_prefix,
    build_timestamped_filename,
    midi_to_note_name,
    note_name_to_midi,
    KitNamer,
)
from BassAcid import generate_bass_acid, DEFAULT_OUTPUT_STEM as BASS_ROLLING_STEM
from BassAcid_Aggressive import generate_bass_acid_aggressive, DEFAULT_OUTPUT_STEM as BASS_AGGRESSIVE_STEM
from BassAcid_Blade import generate_bass_acid_blade, DEFAULT_OUTPUT_STEM as BASS_BLADE_STEM
from BassAcid_Rush import (
    generate_bass_acid_rush,
    generate_all_rush_variations,
    RUSH_STYLES,
    default_output_stem as rush_output_stem,
)
from BassAcid_GiveMeAcid import (
    generate_bass_acid_give_me_acid,
    generate_all_give_me_acid_variations,
    GIVE_ME_ACID_STYLES,
    default_output_stem as give_me_acid_output_stem,
    DEFAULT_OUTPUT_STEM as BASS_GIVE_ME_ACID_STEM,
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


class AcidGeneratorGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.os_name = get_current_os()
        self.os_display = get_os_display_name(self.os_name)

        self.title(f"Replicant Pattern Acid Gen [{self.os_display}] - by DanimanX")
        self.geometry("840x940")
        self.minsize(820, 900)
        self.configure(bg="#1E1E1E")

        self.setup_ui()
        if self.os_name == "darwin":
            self._fix_mac_buttons(self)

    def _fix_mac_buttons(self, widget):
        """macOS ignora `bg` en tk.Button: con texto claro quedan ilegibles."""
        for child in widget.winfo_children():
            if isinstance(child, tk.Button):
                child.configure(fg="#111111", activeforeground="#111111")
            self._fix_mac_buttons(child)

    def setup_ui(self):
        # Header
        header = tk.Frame(self, bg="#FF6600", height=50)
        header.pack(fill="x")
        title_lbl = tk.Label(
            header,
            text=f"REPLICANT PATTERN ACID GEN  •  {self.os_display.upper()}",
            bg="#FF6600",
            fg="#FFFFFF",
            font=("Helvetica", 14, "bold")
        )
        title_lbl.pack(pady=10)

        main_frame = tk.Frame(self, bg="#1E1E1E", padx=20, pady=10)
        main_frame.pack(fill="both", expand=True)

        # 1. DAWs de destino y sus carpetas
        folder_frame = tk.LabelFrame(
            main_frame,
            text=f" Destinos de exportación ({self.os_display}) ",
            bg="#282828",
            fg="#FF6600",
            font=("Helvetica", 9, "bold"),
            padx=12,
            pady=8
        )
        folder_frame.pack(fill="x", pady=(0, 10))
        folder_frame.grid_columnconfigure(1, weight=1)

        active = get_active_daws()
        self.daw_vars = {}
        self.dir_vars = {}
        for row, (daw, name) in enumerate(DAWS.items()):
            self.daw_vars[daw] = tk.BooleanVar(value=daw in active)
            tk.Checkbutton(
                folder_frame,
                text=name,
                variable=self.daw_vars[daw],
                bg="#282828",
                fg="#E0E0E0",
                selectcolor="#333333",
                activebackground="#282828",
                activeforeground="#FFFFFF",
                command=lambda d=daw: self.on_daw_toggled(d)
            ).grid(row=row, column=0, sticky="w", pady=2)

            self.dir_vars[daw] = tk.StringVar(value=str(get_library_dir(daw)))
            tk.Entry(
                folder_frame,
                textvariable=self.dir_vars[daw],
                bg="#333333",
                fg="#00FFCC",
                font=("Monospace", 9),
                readonlybackground="#333333",
                state="readonly"
            ).grid(row=row, column=1, sticky="ew", padx=8)

            tk.Button(
                folder_frame,
                text="Cambiar...",
                font=("Helvetica", 8, "bold"),
                command=lambda d=daw: self.choose_clips_dir(d)
            ).grid(row=row, column=2)

            tk.Button(
                folder_frame,
                text="📁 Abrir",
                font=("Helvetica", 8),
                command=lambda d=daw: self.open_daw_folder(d)
            ).grid(row=row, column=3, padx=(4, 0))

        # 2. Controles de Parámetros Globales y Selectores de Estilo
        params_frame = tk.LabelFrame(
            main_frame,
            text=" Configuración de Estilos y Parámetros ",
            bg="#282828",
            fg="#FF6600",
            font=("Helvetica", 9, "bold"),
            padx=12,
            pady=8
        )
        params_frame.pack(fill="x", pady=(0, 10))

        # Selector de Estilo Acid Principal (Preset con auto-ajuste de BPM / Tono)
        tk.Label(
            params_frame,
            text="Estilo Acid (Preset):",
            bg="#282828",
            fg="#00FFCC",
            font=("Helvetica", 9, "bold")
        ).grid(row=0, column=0, sticky="w", pady=4)

        self.bass_style_var = tk.StringVar(value="Give Me Acid (A*S*Y*S & Marie Vaunt - 135 BPM)")
        self.bass_style_combo = ttk.Combobox(
            params_frame,
            textvariable=self.bass_style_var,
            values=[
                "Give Me Acid (A*S*Y*S & Marie Vaunt - 135 BPM)",
                "Rolling 303 (Clásico Hipnótico - 155 BPM)",
                "Aggressive (Marie Vaunt Verknipt - 155 BPM)",
                "Blade (16 semicorcheas - 155 BPM)",
                "Rush (KI/KI @ Elementenstraat - 153 BPM)",
            ],
            width=38,
            state="readonly"
        )
        self.bass_style_combo.grid(row=0, column=1, columnspan=3, sticky="w", padx=10, pady=4)
        self.bass_style_combo.bind("<<ComboboxSelected>>", self.on_bass_style_selected)

        # BPM
        tk.Label(params_frame, text="Tempo (BPM):", bg="#282828", fg="#E0E0E0").grid(row=1, column=0, sticky="w", pady=4)
        self.bpm_var = tk.StringVar(value="135.0")
        bpm_entry = tk.Entry(params_frame, textvariable=self.bpm_var, width=8, bg="#333333", fg="#FFFFFF", insertbackground="#FFFFFF")
        bpm_entry.grid(row=1, column=1, sticky="w", padx=10, pady=4)

        # Nota Raíz
        tk.Label(params_frame, text="Nota Raíz (Tónica):", bg="#282828", fg="#E0E0E0").grid(row=1, column=2, sticky="w", pady=4)
        self.root_var = tk.StringVar(value="46 (Bb2 / La#2 - Give Me Acid)")
        self.root_combo = ttk.Combobox(
            params_frame,
            textvariable=self.root_var,
            values=[
                "46 (Bb2 / La#2 - Give Me Acid)",
                "58 (Bb3 / La#3)",
                "50 (D3 / Re)",
                "53 (F3 / Fa - Rush)",
                "38 (D2)",
                "48 (C3)",
                "45 (A2)",
                "43 (G2)"
            ],
            width=26,
            state="normal"
        )
        self.root_combo.grid(row=1, column=3, sticky="w", padx=10, pady=4)

        # Variación Give Me Acid (A*S*Y*S @ 135 BPM)
        tk.Label(params_frame, text="Variación Give Me Acid:", bg="#282828", fg="#E0E0E0").grid(row=2, column=0, sticky="w", pady=4)
        self.give_me_acid_style_var = tk.StringVar(value="driving_lead (Peak-Time Driving Acid)")
        gma_style_combo = ttk.Combobox(
            params_frame,
            textvariable=self.give_me_acid_style_var,
            values=[
                "driving_lead (Peak-Time Driving Acid)",
                "call_response (Call & Response Hook)",
                "squelch_roller (Hypnotic Rolling 303)",
                "climax_drop (Build-up & Climax Drop)",
                "all (Pack 4 variaciones completas)"
            ],
            width=34,
            state="readonly"
        )
        gma_style_combo.grid(row=2, column=1, columnspan=3, sticky="w", padx=10, pady=4)

        # Estilo de BassAcid Rush (KI/KI 1:17:04)
        tk.Label(params_frame, text="Estilo Bass Rush (KI/KI):", bg="#282828", fg="#E0E0E0").grid(row=3, column=0, sticky="w", pady=4)
        self.rush_style_var = tk.StringVar(value="rolling (Galope hipnótico)")
        rush_style_combo = ttk.Combobox(
            params_frame,
            textvariable=self.rush_style_var,
            values=[
                "rolling (Galope hipnótico)",
                "melodic_hook (Hook eufórico trance-acid)",
                "octave_screamer (Squelch & Octave Screamer)",
                "climax_drop (Clímax pre-drop 4 compases)",
                "all (Pack 4 variaciones completas)"
            ],
            width=34,
            state="readonly"
        )
        rush_style_combo.grid(row=3, column=1, columnspan=3, sticky="w", padx=10, pady=4)

        # Estilo de Kick Hard Techno
        tk.Label(params_frame, text="Variación Kick Techno:", bg="#282828", fg="#E0E0E0").grid(row=4, column=0, sticky="w", pady=4)
        self.kick_style_var = tk.StringVar(value="hybrid (Evolución 4 compases)")
        kick_style_combo = ttk.Combobox(
            params_frame,
            textvariable=self.kick_style_var,
            values=[
                "hybrid (Evolución 4 compases)",
                "rolling (Rolling Rumble)",
                "syncopated (Industrial Sincopado)",
                "stutter (Schranz / Ametralladora)",
                "offbeat_push (Offbeat Push)",
                "predrop_break (Pre-Drop Break)"
            ],
            width=34,
            state="readonly"
        )
        kick_style_combo.grid(row=4, column=1, columnspan=3, sticky="w", padx=10, pady=4)

        # Estilo de artista Acid / Hard (12 escuelas + pack)
        tk.Label(params_frame, text="Artista Acid / Hard:", bg="#282828", fg="#E0E0E0").grid(row=5, column=0, sticky="w", pady=4)
        self.artist_style_var = tk.StringVar(value=self._artist_choice("dax_j"))
        artist_choices = [self._artist_choice(k) for k in ARTIST_STYLES]
        artist_choices.append("all (pack 12 estilos)")
        self.artist_style_combo = ttk.Combobox(
            params_frame,
            textvariable=self.artist_style_var,
            values=artist_choices,
            width=38,
            state="readonly"
        )
        self.artist_style_combo.grid(row=5, column=1, columnspan=3, sticky="w", padx=10, pady=4)
        self.artist_style_combo.bind("<<ComboboxSelected>>", self.on_artist_selected)

        # Pad para ReplicantWave (acordes sostenidos)
        tk.Label(params_frame, text="Pad (ReplicantWave):", bg="#282828", fg="#E0E0E0").grid(row=6, column=0, sticky="w", pady=4)
        self.pad_style_var = tk.StringVar(value=self._pad_choice("matrix_dark"))
        pad_choices = ["none (no incluir)"] + [self._pad_choice(k) for k in PAD_STYLES] + ["all (pack 7 pads)"]
        pad_combo = ttk.Combobox(
            params_frame,
            textvariable=self.pad_style_var,
            values=pad_choices,
            width=38,
            state="readonly"
        )
        pad_combo.grid(row=6, column=1, columnspan=3, sticky="w", padx=10, pady=4)
        pad_combo.bind("<<ComboboxSelected>>", self.on_pad_selected)

        # Lead para ReplicantWave (línea monofónica)
        tk.Label(params_frame, text="Lead (ReplicantWave):", bg="#282828", fg="#E0E0E0").grid(row=7, column=0, sticky="w", pady=4)
        self.lead_style_var = tk.StringVar(value=self._lead_choice("combat_lead"))
        lead_choices = ["none (no incluir)"] + [self._lead_choice(k) for k in LEAD_STYLES] + ["all (pack 8 leads)"]
        lead_combo = ttk.Combobox(
            params_frame,
            textvariable=self.lead_style_var,
            values=lead_choices,
            width=38,
            state="readonly"
        )
        lead_combo.grid(row=7, column=1, columnspan=3, sticky="w", padx=10, pady=4)
        lead_combo.bind("<<ComboboxSelected>>", self.on_lead_selected)

        # 3. Botones Generadores Individuales
        gens_frame = tk.LabelFrame(
            main_frame,
            text=" Generar Patrones ",
            bg="#282828",
            fg="#FF6600",
            font=("Helvetica", 9, "bold"),
            padx=12,
            pady=6
        )
        gens_frame.pack(fill="both", expand=True, pady=(0, 10))

        btn_style = {
            "bg": "#383838",
            "fg": "#FFFFFF",
            "activebackground": "#505050",
            "activeforeground": "#FFFFFF",
            "font": ("Helvetica", 9, "bold"),
            "bd": 1,
            "relief": "raised"
        }

        # Botón para generar el estilo de bajo actualmente seleccionado en el combo
        sel_btn = tk.Button(
            gens_frame,
            text="⚡ GENERAR ESTILO SELECCIONADO ARRIBA",
            bg="#006666",
            fg="#00FFCC",
            activebackground="#008888",
            activeforeground="#FFFFFF",
            font=("Helvetica", 9, "bold"),
            bd=1,
            relief="raised",
            command=self._safe(self.gen_selected_bass, "Estilo Seleccionado")
        )
        sel_btn.grid(row=0, column=0, sticky="ew", padx=4, pady=3)
        tk.Label(gens_frame, text="Genera el bajo según el selector principal", bg="#282828", fg="#00FFCC").grid(row=0, column=1, sticky="w", padx=8)

        # Give Me Acid (A*S*Y*S & Marie Vaunt)
        gma_btn = tk.Button(gens_frame, text="▶ BassAcid (Give Me Acid @ 135 BPM)", **btn_style, command=self._safe(self.gen_bass_give_me_acid, "BassAcid Give Me Acid"))
        gma_btn.grid(row=1, column=0, sticky="ew", padx=4, pady=2)
        tk.Label(gens_frame, text="Marie Vaunt & A*S*Y*S, slides 303, driving y acentos", bg="#282828", fg="#AAAAAA").grid(row=1, column=1, sticky="w", padx=8)

        # Bass 303 Rolling
        b1_btn = tk.Button(gens_frame, text="▶ BassAcid (Rolling 303)", **btn_style, command=self._safe(self.gen_bass_rolling, "BassAcid Rolling 303"))
        b1_btn.grid(row=2, column=0, sticky="ew", padx=4, pady=2)
        tk.Label(gens_frame, text="4 compases con slides legato y acentos", bg="#282828", fg="#AAAAAA").grid(row=2, column=1, sticky="w", padx=8)

        # Bass Aggressive
        b2_btn = tk.Button(gens_frame, text="▶ BassAcid (Aggressive Marie Vaunt)", **btn_style, command=self._safe(self.gen_bass_aggressive, "BassAcid Aggressive"))
        b2_btn.grid(row=3, column=0, sticky="ew", padx=4, pady=2)
        tk.Label(gens_frame, text="Frigio/Tritono, screeches agudos de octava", bg="#282828", fg="#AAAAAA").grid(row=3, column=1, sticky="w", padx=8)

        # Bass Blade (16 notas)
        b3_btn = tk.Button(gens_frame, text="▶ BassAcid (Blade - 16 notas)", **btn_style, command=self._safe(self.gen_bass_blade, "BassAcid Blade"))
        b3_btn.grid(row=4, column=0, sticky="ew", padx=4, pady=2)
        tk.Label(gens_frame, text="1 compás, 16 semicorcheas, acentos 303 y slides", bg="#282828", fg="#AAAAAA").grid(row=4, column=1, sticky="w", padx=8)

        # Bass Rush (KI/KI 1:17:04 Style)
        b4_btn = tk.Button(gens_frame, text="▶ BassAcid Rush (KI/KI 1:17:04)", **btn_style, command=self._safe(self.gen_bass_rush, "BassAcid Rush"))
        b4_btn.grid(row=5, column=0, sticky="ew", padx=4, pady=2)
        tk.Label(gens_frame, text="Estilo Aeryeen 'Rush', 4 variaciones", bg="#282828", fg="#AAAAAA").grid(row=5, column=1, sticky="w", padx=8)

        # Kick
        k_btn = tk.Button(gens_frame, text="▶ Acid Kick (4x4 Rumble)", **btn_style, command=self._safe(self.gen_kick, "Acid Kick"))
        k_btn.grid(row=6, column=0, sticky="ew", padx=4, pady=2)
        tk.Label(gens_frame, text="Bombo 4x4, ghost kicks para rumble y redoble", bg="#282828", fg="#AAAAAA").grid(row=6, column=1, sticky="w", padx=8)

        # Hi-Hats
        h_btn = tk.Button(gens_frame, text="▶ Acid Hi-Hats (Rave 16ths)", **btn_style, command=self._safe(self.gen_hats, "Acid Hi-Hats"))
        h_btn.grid(row=7, column=0, sticky="ew", padx=4, pady=2)
        tk.Label(gens_frame, text="Contratiempos abiertos + galope semicorcheas", bg="#282828", fg="#AAAAAA").grid(row=7, column=1, sticky="w", padx=8)

        # Bass Acid Artists (estilos inspirados en artistas Acid / Hard)
        a_btn = tk.Button(gens_frame, text="▶ BassAcid Artist (estilo seleccionado)", **btn_style, command=self._safe(self.gen_bass_artist, "BassAcid Artist"))
        a_btn.grid(row=8, column=0, sticky="ew", padx=4, pady=2)
        tk.Label(gens_frame, text="12 escuelas: Dax J, 999999999, I Hate Models, Klangkuenstler...", bg="#282828", fg="#AAAAAA").grid(row=8, column=1, sticky="w", padx=8)

        # Pad para ReplicantWave
        p_btn = tk.Button(gens_frame, text="▶ Pad (ReplicantWave)", **btn_style, command=self._safe(self.gen_pad, "Pad ReplicantWave"))
        p_btn.grid(row=9, column=0, sticky="ew", padx=4, pady=2)
        tk.Label(gens_frame, text="Acordes sostenidos para los presets Pad del sintetizador", bg="#282828", fg="#AAAAAA").grid(row=9, column=1, sticky="w", padx=8)

        # Lead para ReplicantWave
        l_btn = tk.Button(gens_frame, text="▶ Lead (ReplicantWave)", **btn_style, command=self._safe(self.gen_lead, "Lead ReplicantWave"))
        l_btn.grid(row=10, column=0, sticky="ew", padx=4, pady=2)
        tk.Label(gens_frame, text="Línea monofónica con slides para los presets Lead", bg="#282828", fg="#AAAAAA").grid(row=10, column=1, sticky="w", padx=8)

        gens_frame.grid_columnconfigure(0, weight=1)

        # 4. Botón Maestro y Explorador
        bottom_frame = tk.Frame(main_frame, bg="#1E1E1E")
        bottom_frame.pack(fill="x")

        all_btn = tk.Button(
            bottom_frame,
            text="★ GENERAR KIT COMPLETO (TODOS LOS PATRONES) ★",
            bg="#FF6600",
            fg="#FFFFFF",
            activebackground="#FF8533",
            font=("Helvetica", 11, "bold"),
            bd=2,
            pady=6,
            command=self._safe(self.gen_all, "Kit completo")
        )
        all_btn.pack(fill="x", pady=(0, 6))

        # Barra de estado
        self.status_var = tk.StringVar(value=f"Listo para {self.os_display}. Elige arriba los DAWs de destino.")
        status_bar = tk.Label(
            self,
            textvariable=self.status_var,
            bg="#111111",
            fg="#00FF66",
            anchor="w",
            padx=10,
            pady=5,
            font=("Monospace", 9)
        )
        status_bar.pack(side="bottom", fill="x")

    def on_bass_style_selected(self, event=None):
        """Ajusta automáticamente el BPM y la nota raíz sugerida al seleccionar un estilo."""
        selected = self.bass_style_var.get().lower()
        if "give me acid" in selected:
            self.bpm_var.set("135.0")
            self.root_var.set("46 (Bb2 / La#2 - Give Me Acid)")
            self.status_var.set("Estilo 'Give Me Acid' seleccionado: Tempo ajustado a 135 BPM | Tónica Bb2")
        elif "rush" in selected:
            self.bpm_var.set("153.0")
            self.root_var.set("53 (F3 / Fa - Rush)")
            self.status_var.set("Estilo 'Rush' seleccionado: Tempo ajustado a 153 BPM | Tónica F3")
        elif "rolling" in selected:
            self.bpm_var.set("155.0")
            self.root_var.set("50 (D3 / Re)")
            self.status_var.set("Estilo 'Rolling 303' seleccionado: Tempo ajustado a 155 BPM | Tónica D3")
        elif "aggressive" in selected:
            self.bpm_var.set("155.0")
            self.root_var.set("50 (D3 / Re)")
            self.status_var.set("Estilo 'Aggressive Marie Vaunt' seleccionado: Tempo ajustado a 155 BPM | Tónica D3")
        elif "blade" in selected:
            self.bpm_var.set("155.0")
            self.root_var.set("50 (D3 / Re)")
            self.status_var.set("Estilo 'Blade' seleccionado: Tempo ajustado a 155 BPM | Tónica D3")

    def on_daw_toggled(self, daw):
        """Guarda la selección de DAWs; siempre debe quedar al menos uno."""
        selected = [d for d, var in self.daw_vars.items() if var.get()]
        if not selected:
            self.daw_vars[daw].set(True)
            self.status_var.set("Debe quedar al menos un DAW de destino.")
            return
        set_active_daws(selected, persist=True)
        self.status_var.set("Exportando a: " + ", ".join(DAWS[d] for d in selected))

    def _artist_choice(self, key: str) -> str:
        """Texto legible del selector de artistas."""
        cfg = ARTIST_STYLES[key]
        return f"{key} - {cfg['artist']} ({cfg['label']} - {cfg['bpm']:.0f} BPM)"

    def _artist_key(self) -> str:
        """Clave del estilo de artista seleccionado ('all' para el pack)."""
        return self.artist_style_var.get().split()[0].strip().lower()

    def _pad_choice(self, key: str) -> str:
        """Texto legible del selector de pads."""
        cfg = PAD_STYLES[key]
        return f"{key} - {cfg['preset']} ({cfg['bpm']:.0f} BPM)"

    def _lead_choice(self, key: str) -> str:
        """Texto legible del selector de leads."""
        cfg = LEAD_STYLES[key]
        return f"{key} - {cfg['preset']} ({cfg['bpm']:.0f} BPM)"

    def _pad_key(self) -> str:
        return self.pad_style_var.get().split()[0].strip().lower()

    def _lead_key(self) -> str:
        return self.lead_style_var.get().split()[0].strip().lower()

    def on_pad_selected(self, event=None):
        """Ajusta BPM y tónica al estilo de pad elegido."""
        key = self._pad_key()
        cfg = PAD_STYLES.get(key)
        if cfg is None:
            self.status_var.set("Pack de pads: 7 texturas con su BPM y tónica propios.")
            return
        self.bpm_var.set(f"{cfg['bpm']:.1f}")
        self.root_var.set(f"{cfg['root']} ({midi_to_note_name(cfg['root'])})")
        self.status_var.set(
            f"Pad '{cfg['preset']}' seleccionado: {cfg['bpm']:.0f} BPM | "
            f"Tónica {midi_to_note_name(cfg['root'])} | Voicing {cfg['voicing']}"
        )

    def on_lead_selected(self, event=None):
        """Ajusta BPM y tónica al estilo de lead elegido."""
        key = self._lead_key()
        cfg = LEAD_STYLES.get(key)
        if cfg is None:
            self.status_var.set("Pack de leads: 8 líneas con su BPM y tónica propios.")
            return
        self.bpm_var.set(f"{cfg['bpm']:.1f}")
        self.root_var.set(f"{cfg['root']} ({midi_to_note_name(cfg['root'])})")
        self.status_var.set(
            f"Lead '{cfg['preset']}' seleccionado: {cfg['bpm']:.0f} BPM | "
            f"Tónica {midi_to_note_name(cfg['root'])}"
        )

    def on_artist_selected(self, event=None):
        """Ajusta BPM, tónica, estilo de kick, pad y lead sugeridos al elegir un artista."""
        key = self._artist_key()
        cfg = ARTIST_STYLES.get(key)
        if cfg is None:
            self.status_var.set("Pack de artistas: se generarán los 12 estilos con su BPM y tónica propios.")
            return
        self.bpm_var.set(f"{cfg['bpm']:.1f}")
        self.root_var.set(f"{cfg['root']} ({midi_to_note_name(cfg['root'])})")
        kick_map = {
            "hybrid": "hybrid (Evolución 4 compases)",
            "rolling": "rolling (Rolling Rumble)",
            "syncopated": "syncopated (Industrial Sincopado)",
            "stutter": "stutter (Schranz / Ametralladora)",
            "offbeat_push": "offbeat_push (Offbeat Push)",
            "predrop_break": "predrop_break (Pre-Drop Break)",
        }
        k_style = cfg.get("kick_style", "hybrid")
        if k_style in kick_map:
            self.kick_style_var.set(kick_map[k_style])

        pad_k = cfg.get("pad_style", "matrix_dark")
        if pad_k in PAD_STYLES:
            self.pad_style_var.set(self._pad_choice(pad_k))

        lead_k = cfg.get("lead_style", "combat_lead")
        if lead_k in LEAD_STYLES:
            self.lead_style_var.set(self._lead_choice(lead_k))

        self.status_var.set(
            f"Artista '{cfg['artist']}' seleccionado: {cfg['bpm']:.0f} BPM | "
            f"Tónica {midi_to_note_name(cfg['root'])} ({cfg['root']}) | Kick {k_style} | "
            f"Pad {PAD_STYLES.get(pad_k, {}).get('preset', pad_k)} | "
            f"Lead {LEAD_STYLES.get(lead_k, {}).get('preset', lead_k)}"
        )

    def choose_clips_dir(self, daw):
        """Permite elegir la carpeta de clips de un DAW."""
        current = get_library_dir(daw)
        new_dir = filedialog.askdirectory(
            title=f"Carpeta de clips para {DAWS[daw]}",
            initialdir=str(current.parent if current.exists() else Path.home())
        )
        if new_dir:
            target = Path(new_dir)
            if target.name != "Acid_Sequences":
                target = target / "Acid_Sequences"
            target.mkdir(parents=True, exist_ok=True)
            set_library_dir(daw, target)
            self.dir_vars[daw].set(str(get_library_dir(daw)))
            self.status_var.set(f"✔ Ruta de {DAWS[daw]}: {target}")

    def _safe(self, action, label):
        """Envuelve un callback del generador capturando errores y reportándolos en la UI."""
        def runner():
            try:
                action()
            except Exception as e:
                self.status_var.set(f"ERROR en {label}: {e}")
                messagebox.showerror("Error al generar", f"No se pudo generar {label}:\n{e}")
        return runner

    def get_params(self):
        try:
            bpm = float(self.bpm_var.get())
        except ValueError:
            bpm = 135.0

        root_str = self.root_var.get().split()[0]
        try:
            root_midi = int(root_str)
        except ValueError:
            try:
                root_midi = note_name_to_midi(root_str)
            except ValueError:
                root_midi = 46

        kick_style = self.kick_style_var.get().split()[0].lower()
        rush_style = self.rush_style_var.get().split()[0].lower()
        gma_style = self.give_me_acid_style_var.get().split()[0].lower()
        bass_style = self.bass_style_var.get()
        return bpm, root_midi, kick_style, rush_style, gma_style, bass_style

    def gen_selected_bass(self):
        _, _, _, _, _, bass_style = self.get_params()
        lowered = bass_style.lower()
        if "give me acid" in lowered:
            self.gen_bass_give_me_acid()
        elif "rolling" in lowered:
            self.gen_bass_rolling()
        elif "aggressive" in lowered:
            self.gen_bass_aggressive()
        elif "blade" in lowered:
            self.gen_bass_blade()
        elif "rush" in lowered:
            self.gen_bass_rush()

    def gen_bass_give_me_acid(self):
        bpm, root_midi, _, _, gma_style, _ = self.get_params()
        if gma_style == "all":
            pack = generate_all_give_me_acid_variations(bpm=bpm, root_note=root_midi)
            self.status_var.set("OK: ¡Pack Give Me Acid generado (4 variaciones)!")
        else:
            out = build_timestamped_filename(give_me_acid_output_stem(gma_style), directory=SCRIPT_DIR / "output")
            paths, notes = generate_bass_acid_give_me_acid(
                bpm=bpm,
                root_note=root_midi,
                style=gma_style,
                output_path=out
            )
            self.status_var.set(f"OK: Generado Give Me Acid '{out.name}' ({notes} notas - {gma_style})")

    def gen_bass_rolling(self):
        bpm, root_midi, _, _, _, _ = self.get_params()
        out = build_timestamped_filename(BASS_ROLLING_STEM, directory=SCRIPT_DIR / "output")
        paths, notes = generate_bass_acid(bpm=bpm, root_note=root_midi, output_path=out)
        self.status_var.set(f"OK: Generado '{out.name}' ({notes} notas)")

    def gen_bass_aggressive(self):
        bpm, root_midi, _, _, _, _ = self.get_params()
        out = build_timestamped_filename(BASS_AGGRESSIVE_STEM, directory=SCRIPT_DIR / "output")
        paths, notes = generate_bass_acid_aggressive(bpm=bpm, root_note=root_midi, output_path=out)
        self.status_var.set(f"OK: Generado '{out.name}' ({notes} notas)")

    def gen_bass_blade(self):
        bpm, root_midi, _, _, _, _ = self.get_params()
        out = build_timestamped_filename(BASS_BLADE_STEM, directory=SCRIPT_DIR / "output")
        paths, notes = generate_bass_acid_blade(bpm=bpm, root_note=root_midi, output_path=out)
        self.status_var.set(f"OK: Generado '{out.name}' ({notes} notas)")

    def gen_kick(self):
        bpm, _, kick_style, _, _, _ = self.get_params()
        artist_key = self._artist_key()
        out_dir = SCRIPT_DIR / "output"
        if artist_key == "all":
            for k in ARTIST_STYLES:
                art_dir = out_dir / ARTIST_STYLES[k]["stem"]
                art_dir.mkdir(parents=True, exist_ok=True)
                out = build_timestamped_filename(kick_output_stem(kick_style, 4, artist_style=k), directory=art_dir)
                generate_acid_kick(bpm=None, note=36, total_bars=4, style=kick_style, artist_style=k, output_path=out)
            self.status_var.set("OK: ¡Pack de 12 Acid Kicks por artista generado en carpetas por artista!")
            return

        active_artist = artist_key if artist_key in ARTIST_STYLES else None
        target_dir = (out_dir / ARTIST_STYLES[active_artist]["stem"]) if active_artist else out_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        out = build_timestamped_filename(
            kick_output_stem(kick_style, 4, artist_style=active_artist),
            directory=target_dir,
        )
        paths, mains, ghosts = generate_acid_kick(
            bpm=bpm,
            note=36,
            total_bars=4,
            style=kick_style,
            artist_style=active_artist,
            output_path=out,
        )
        label = ARTIST_STYLES[active_artist]["artist"] if active_artist else kick_style.upper()
        self.status_var.set(f"OK: Generado Kick {label} '{out.name}' ({mains + ghosts} hits)")

    def gen_hats(self):
        bpm, _, _, _, _, _ = self.get_params()
        artist_key = self._artist_key()
        out_dir = SCRIPT_DIR / "output"
        target_dir = (out_dir / ARTIST_STYLES[artist_key]["stem"]) if artist_key in ARTIST_STYLES else out_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        out = build_timestamped_filename(HAT_STEM, directory=target_dir)
        paths, count = generate_acid_hat(bpm=bpm, note=42, output_path=out)
        self.status_var.set(f"OK: Generado '{out.name}' ({count} hits)")

    def gen_bass_rush(self):
        bpm, root_midi, _, rush_style, _, _ = self.get_params()
        artist_key = self._artist_key()
        out_dir = SCRIPT_DIR / "output"
        target_dir = (out_dir / ARTIST_STYLES[artist_key]["stem"]) if artist_key in ARTIST_STYLES else out_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        if rush_style == "all":
            pack = generate_all_rush_variations(bpm=bpm, root_note=root_midi)
            self.status_var.set("OK: ¡Pack BassAcid Rush generado (4 variaciones)!")
        else:
            out = build_timestamped_filename(rush_output_stem(rush_style), directory=target_dir)
            paths, notes = generate_bass_acid_rush(bpm=bpm, root_note=root_midi, style=rush_style, output_path=out)
            self.status_var.set(f"OK: Generado Rush '{out.name}' ({notes} notas - Estilo {rush_style})")

    def gen_bass_artist(self):
        """Genera el estilo de artista seleccionado o el pack completo de 12."""
        bpm, root_midi, _, _, _, _ = self.get_params()
        key = self._artist_key()
        out_dir = SCRIPT_DIR / "output"

        if key == "all":
            for k in ARTIST_STYLES:
                art_dir = out_dir / ARTIST_STYLES[k]["stem"]
                art_dir.mkdir(parents=True, exist_ok=True)
                out = build_timestamped_filename(artist_output_stem(k), directory=art_dir)
                generate_bass_acid_artist(style=k, bpm=None, root_note=None, output_path=out)
            self.status_var.set("OK: ¡Pack de 12 artistas Acid/Hard generado en carpetas por artista!")
        else:
            art_dir = out_dir / ARTIST_STYLES[key]["stem"]
            art_dir.mkdir(parents=True, exist_ok=True)
            out = build_timestamped_filename(artist_output_stem(key), directory=art_dir)
            paths, notes = generate_bass_acid_artist(
                style=key,
                bpm=bpm,
                root_note=root_midi,
                output_path=out,
            )
            self.status_var.set(
                f"OK: Generado '{out.name}' ({notes} notas - {ARTIST_STYLES[key]['artist']})"
            )

    def gen_pad(self):
        """Genera el pad seleccionado o el pack de 7 texturas."""
        bpm, root_midi, _, _, _, _ = self.get_params()
        artist_key = self._artist_key()
        out_dir = SCRIPT_DIR / "output"
        target_dir = (out_dir / ARTIST_STYLES[artist_key]["stem"]) if artist_key in ARTIST_STYLES else out_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        key = self._pad_key()

        if key == "all":
            for k in PAD_STYLES:
                out = build_timestamped_filename(pad_output_stem(k), directory=target_dir)
                generate_pad_pattern(style=k, bpm=None, root_note=None, output_path=out)
            self.status_var.set("OK: ¡Pack de 7 pads para ReplicantWave generado!")
            return

        out = build_timestamped_filename(pad_output_stem(key), directory=target_dir)
        paths, notes = generate_pad_pattern(
            style=key, bpm=bpm, root_note=root_midi, output_path=out
        )
        self.status_var.set(
            f"OK: Generado '{out.name}' ({notes} notas - Pad {PAD_STYLES[key]['preset']})"
        )

    def gen_lead(self):
        """Genera el lead seleccionado o el pack de 8 líneas."""
        bpm, root_midi, _, _, _, _ = self.get_params()
        artist_key = self._artist_key()
        out_dir = SCRIPT_DIR / "output"
        target_dir = (out_dir / ARTIST_STYLES[artist_key]["stem"]) if artist_key in ARTIST_STYLES else out_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        key = self._lead_key()

        if key == "all":
            for k in LEAD_STYLES:
                out = build_timestamped_filename(lead_output_stem(k), directory=target_dir)
                generate_lead_pattern(style=k, bpm=None, root_note=None, output_path=out, export_replicantwave=True)
            self.status_var.set("OK: ¡Pack de 8 leads para ReplicantWave generado!")
            return

        out = build_timestamped_filename(lead_output_stem(key), directory=target_dir)
        paths, notes, _info = generate_lead_pattern(
            style=key, bpm=bpm, root_note=root_midi, output_path=out, export_replicantwave=True
        )
        self.status_var.set(
            f"OK: Generado '{out.name}' ({notes} notas - Lead {LEAD_STYLES[key]['preset']})"
        )

    def _set_tag(self) -> str:
        """Etiqueta del set para los nombres del kit: artista, pad o lead seleccionado."""
        artist_key = self._artist_key()
        if artist_key not in ("all", "none") and artist_key in ARTIST_STYLES:
            return ARTIST_STYLES[artist_key]["stem"]
        pad_key = self._pad_key()
        if pad_key not in ("all", "none") and pad_key in PAD_STYLES:
            return PAD_STYLES[pad_key]["stem"]
        lead_key = self._lead_key()
        if lead_key not in ("all", "none") and lead_key in LEAD_STYLES:
            return LEAD_STYLES[lead_key]["stem"]
        return "Kit"

    def gen_all(self):
        bpm, root_midi, kick_style, rush_style, gma_style, _ = self.get_params()
        out_dir = SCRIPT_DIR / "output"
        ts = get_timestamp_prefix()
        namer = KitNamer(directory=out_dir, tag=self._set_tag(), timestamp=ts)

        active_gma = "driving_lead" if gma_style == "all" else gma_style
        active_rush = "rolling" if rush_style == "all" else rush_style

        artist_key = self._artist_key()
        active_kick_artist = artist_key if artist_key in ARTIST_STYLES else None

        out_gma = namer.path_for(give_me_acid_output_stem(active_gma))
        out1 = namer.path_for(BASS_ROLLING_STEM)
        out2 = namer.path_for(BASS_AGGRESSIVE_STEM)
        out3 = namer.path_for(BASS_BLADE_STEM)
        out4 = namer.path_for(kick_output_stem(kick_style, 4, artist_style=active_kick_artist))
        out5 = namer.path_for(HAT_STEM)
        out6 = namer.path_for(rush_output_stem(active_rush))

        generate_bass_acid_give_me_acid(bpm=bpm, root_note=root_midi, style=active_gma, output_path=out_gma)
        generate_bass_acid(bpm=bpm, root_note=root_midi, output_path=out1)
        generate_bass_acid_aggressive(bpm=bpm, root_note=root_midi, output_path=out2)
        generate_bass_acid_blade(bpm=bpm, root_note=root_midi, output_path=out3)
        generate_acid_kick(bpm=bpm, note=36, total_bars=4, style=kick_style, artist_style=active_kick_artist, output_path=out4)
        generate_acid_hat(bpm=bpm, note=42, output_path=out5)
        generate_bass_acid_rush(bpm=bpm, root_note=root_midi, style=active_rush, output_path=out6)
        if artist_key == "all":
            for k in ARTIST_STYLES:
                generate_bass_acid_artist(
                    style=k, bpm=bpm, root_note=root_midi,
                    output_path=namer.path_for(artist_output_stem(k)),
                )
        else:
            generate_bass_acid_artist(
                style=artist_key, bpm=bpm, root_note=root_midi,
                output_path=namer.path_for(artist_output_stem(artist_key)),
            )

        artist_total = len(ARTIST_STYLES) if artist_key == "all" else 1
        pad_key = self._pad_key()
        pad_total = 0
        if pad_key != "none":
            pad_keys = list(PAD_STYLES) if pad_key == "all" else [pad_key]
            for k in pad_keys:
                generate_pad_pattern(
                    style=k, bpm=bpm, root_note=root_midi,
                    output_path=namer.path_for(pad_output_stem(k)),
                )
            pad_total = len(pad_keys)

        lead_key = self._lead_key()
        lead_total = 0
        if lead_key != "none":
            lead_keys = list(LEAD_STYLES) if lead_key == "all" else [lead_key]
            for k in lead_keys:
                generate_lead_pattern(
                    style=k, bpm=bpm, root_note=root_midi,
                    output_path=namer.path_for(lead_output_stem(k)),
                )
            lead_total = len(lead_keys)

        total = 7 + artist_total + pad_total + lead_total
        self.status_var.set(
            f"OK: ¡Kit completo de {total} pistas generado — set '{namer.tag}', "
            f"{namer.count} clips ({ts.rstrip('_')})!"
        )

    def open_daw_folder(self, daw):
        try:
            open_folder(get_library_dir(daw))
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir la carpeta: {e}")


if __name__ == "__main__":
    app = AcidGeneratorGUI()
    app.mainloop()
