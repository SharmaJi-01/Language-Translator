"""Tkinter user interface for the language translator."""

from __future__ import annotations

import sys
import threading
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from translation_app.config import (
    ACCENT,
    ACCENT_DARK,
    APP_TITLE,
    BG,
    FONT,
    GREEN,
    INK,
    LANGUAGES,
    LANGUAGE_CODES,
    LINE,
    MAX_PARALLEL_TRANSLATION_REQUESTS,
    MIN_WINDOW_SIZE,
    MUTED,
    PANEL,
    TTS_CULTURES,
    VOICE_TYPING_LANGUAGES,
    WINDOW_SIZE,
)
from translation_app.services.translation import MyMemoryTranslator, TranslationProvider
from translation_app.services.speech import NeuralSpeechPlayer
from translation_app.services.voice_input import open_windows_voice_typing


class LanguageTranslator:
    def __init__(
        self,
        root: tk.Tk,
        translator: TranslationProvider | None = None,
    ) -> None:
        self.root = root
        self.translator = translator or MyMemoryTranslator()
        self.busy = False
        self.current_translation = ""
        self.is_speaking = False
        self.speech_player = NeuralSpeechPlayer()
        self.voice_capture_active = False
        self.voice_initial_text = ""
        self.voice_baseline_text = ""
        self.root.title(APP_TITLE)
        self.root.geometry(WINDOW_SIZE)
        self.root.minsize(*MIN_WINDOW_SIZE)
        self.root.configure(bg=BG)
        self._center_window()
        self._configure_styles()
        self._build_ui()

    def _center_window(self) -> None:
        self.root.update_idletasks()
        width, height = (int(value) for value in WINDOW_SIZE.split("x"))
        x = max(0, (self.root.winfo_screenwidth() - width) // 2)
        y = max(0, (self.root.winfo_screenheight() - height) // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(
            "Language.TCombobox",
            fieldbackground=PANEL,
            background=PANEL,
            foreground=INK,
            arrowcolor=MUTED,
            bordercolor=LINE,
            lightcolor=LINE,
            darkcolor=LINE,
            padding=(10, 9),
            font=(FONT, 10),
        )
        style.map(
            "Language.TCombobox",
            fieldbackground=[("readonly", PANEL)],
            selectbackground=[("readonly", PANEL)],
            selectforeground=[("readonly", INK)],
        )

    def _build_ui(self) -> None:
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(1, weight=1)

        header = tk.Frame(self.root, bg=INK, height=82)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(1, weight=1)

        brand = tk.Frame(header, bg=INK)
        brand.grid(row=0, column=0, sticky="w", padx=(42, 0), pady=16)
        logo_path = Path(__file__).resolve().parent / "assets" / "sharmaji-mark.png"
        self.logo_image = tk.PhotoImage(file=str(logo_path)).subsample(30, 30)
        tk.Label(brand, image=self.logo_image, bg=INK, bd=0).pack(side="left", padx=(0, 11))
        self.root.iconphoto(True, self.logo_image)
        identity = tk.Frame(brand, bg=INK)
        identity.pack(side="left")
        tk.Label(identity, text="𝓢𝓱𝓪𝓶𝓪𝓙𝓲", bg=INK, fg="#C38068", font=(FONT, 17, "bold")).pack(anchor="w")
        tk.Label(
            identity,
            text="𝓛𝓐𝓝𝓖𝓤𝓐𝓖𝓔 𝓢𝓣𝓤𝓓𝓘𝓞",
            bg=INK,
            fg="#CC384D",
            font=(FONT, 7, "bold"),
        ).pack(anchor="w", pady=(1, 0))

        api_badge = tk.Label(
            header,
            text="●  MYMEMORY  ·  TRANSLATION",
            bg="#24354E",
            fg="#75D7BB",
            font=(FONT, 8, "bold"),
            padx=13,
            pady=8,
        )
        api_badge.grid(row=0, column=2, sticky="e", padx=42, pady=18)

        body = tk.Frame(self.root, bg=BG)
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(2, weight=1)

        intro = tk.Frame(body, bg=BG)
        intro.grid(row=0, column=0, sticky="ew", padx=50, pady=(30, 22))
        tk.Label(
            intro,
            text="LANGUAGE, WITHOUT BARRIERS",
            bg=BG,
            fg=ACCENT,
            font=(FONT, 8, "bold"),
        ).pack(anchor="w", pady=(0, 7))
        tk.Label(
            intro,
            text="Make every conversation feel closer.",
            bg=BG,
            fg=INK,
            font=(FONT, 24, "bold"),
        ).pack(anchor="w")
        tk.Label(
            intro,
            text="Translate your words, then hear them spoken naturally.",
            bg=BG,
            fg=MUTED,
            font=(FONT, 11),
        ).pack(anchor="w", pady=(7, 0))

        self._build_language_row(body)
        self._build_translation_cards(body)
        self._build_actions(body)

        footer = tk.Frame(body, bg=BG)
        footer.grid(row=4, column=0, sticky="ew", padx=50, pady=(13, 18))
        footer.grid_columnconfigure(0, weight=1)
        tk.Label(
            footer,
            text="Neural speech uses an online Microsoft voice. Translation text is also sent to MyMemory (5,000 anonymous characters/day).",
            bg=BG,
            fg="#8994A8",
            font=(FONT, 8),
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            footer,
            text="Voice typing needs internet and microphone permission. Speech playback uses a female voice matched to the target language.",
            bg=BG,
            fg="#8994A8",
            font=(FONT, 8),
        ).grid(row=1, column=0, sticky="w", pady=(3, 0))
        self.status_label = tk.Label(footer, text="Ready", bg=BG, fg=MUTED, font=(FONT, 9))
        self.status_label.grid(row=0, column=1, rowspan=2, sticky="e")

    def _build_language_row(self, parent: tk.Misc) -> None:
        row = tk.Frame(parent, bg=BG)
        row.grid(row=1, column=0, sticky="ew", padx=50, pady=(0, 16))
        row.grid_columnconfigure(0, weight=1, uniform="language")
        row.grid_columnconfigure(2, weight=1, uniform="language")

        names = [name for name, _ in LANGUAGES]
        source_box = tk.Frame(row, bg=PANEL, highlightbackground=LINE, highlightthickness=1)
        source_box.grid(row=0, column=0, sticky="ew")
        source_box.grid_columnconfigure(1, weight=1)
        tk.Label(source_box, text="FROM", bg=PANEL, fg=MUTED, font=(FONT, 8, "bold")).grid(
            row=0, column=0, padx=(16, 12), pady=10
        )
        self.source_var = tk.StringVar(value="English")
        self.source_combo = ttk.Combobox(
            source_box,
            textvariable=self.source_var,
            values=names,
            state="readonly",
            style="Language.TCombobox",
            width=23,
        )
        self.source_combo.grid(row=0, column=1, sticky="ew", padx=(0, 12), pady=6)

        self.swap_button = tk.Button(
            row,
            text="⇄",
            command=self.swap_languages,
            bg=BG,
            fg=ACCENT,
            activebackground=BG,
            activeforeground=ACCENT_DARK,
            bd=0,
            font=(FONT, 19),
            cursor="hand2",
            padx=16,
        )
        self.swap_button.grid(row=0, column=1, padx=8)

        target_box = tk.Frame(row, bg=PANEL, highlightbackground=LINE, highlightthickness=1)
        target_box.grid(row=0, column=2, sticky="ew")
        target_box.grid_columnconfigure(1, weight=1)
        tk.Label(target_box, text="TO", bg=PANEL, fg=MUTED, font=(FONT, 8, "bold")).grid(
            row=0, column=0, padx=(16, 12), pady=10
        )
        self.target_var = tk.StringVar(value="Spanish")
        self.target_combo = ttk.Combobox(
            target_box,
            textvariable=self.target_var,
            values=names,
            state="readonly",
            style="Language.TCombobox",
            width=23,
        )
        self.target_combo.grid(row=0, column=1, sticky="ew", padx=(0, 12), pady=6)

    def _build_translation_cards(self, parent: tk.Misc) -> None:
        cards = tk.Frame(parent, bg=BG)
        cards.grid(row=2, column=0, sticky="nsew", padx=50)
        cards.grid_columnconfigure(0, weight=1, uniform="cards")
        cards.grid_columnconfigure(1, weight=1, uniform="cards")
        cards.grid_rowconfigure(0, weight=1)

        self.input_card = self._make_card(cards, 0)
        self.output_card = self._make_card(cards, 1)
        self._build_input_card(self.input_card)
        self._build_output_card(self.output_card)

    @staticmethod
    def _make_card(parent: tk.Misc, column: int) -> tk.Frame:
        card = tk.Frame(parent, bg=PANEL, highlightbackground=LINE, highlightthickness=1)
        card.grid(row=0, column=column, sticky="nsew", padx=(0, 9) if column == 0 else (9, 0))
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)
        return card

    def _build_input_card(self, card: tk.Frame) -> None:
        head = tk.Frame(card, bg=PANEL)
        head.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 8))
        head.grid_columnconfigure(0, weight=1)
        tk.Label(head, text="Your text", bg=PANEL, fg=INK, font=(FONT, 10, "bold")).grid(
            row=0, column=0, sticky="w"
        )
        self.clear_button = tk.Button(
            head,
            text="Clear",
            command=self.clear_text,
            bg=PANEL,
            fg=MUTED,
            activebackground=PANEL,
            activeforeground=ACCENT,
            bd=0,
            font=(FONT, 9),
            cursor="hand2",
        )
        self.clear_button.grid(row=0, column=1, sticky="e")

        self.input_text = ScrolledText(
            card,
            height=14,
            wrap="word",
            undo=True,
            bg=PANEL,
            fg=INK,
            insertbackground=ACCENT,
            selectbackground="#DDE6FF",
            selectforeground=INK,
            relief="flat",
            bd=0,
            padx=18,
            pady=10,
            font=(FONT, 12),
            highlightthickness=0,
        )
        self.input_text.grid(row=1, column=0, sticky="nsew")
        self.input_text.insert("1.0", "Type or paste your text here…")
        self.input_text.configure(fg="#A2ACBB")
        self.input_text.bind("<FocusIn>", self._remove_placeholder)
        self.input_text.bind("<KeyRelease>", self._on_input_change)
        self.input_text.bind("<<Modified>>", self._on_input_modified)
        self.input_text.bind("<Control-Return>", self._on_translate_shortcut)
        self.input_text.bind("<Command-Return>", self._on_translate_shortcut)
        self.input_text.edit_modified(False)

        foot = tk.Frame(card, bg=PANEL)
        foot.grid(row=2, column=0, sticky="ew", padx=18, pady=(5, 15))
        foot.grid_columnconfigure(0, weight=1)
        tk.Label(
            foot,
            text="Longer text is sent in short pieces",
            bg=PANEL,
            fg="#9AA4B4",
            font=(FONT, 8),
        ).grid(row=0, column=0, sticky="w")
        self.char_count = tk.Label(foot, text="0 characters", bg=PANEL, fg=MUTED, font=(FONT, 8))
        self.char_count.grid(row=0, column=1, sticky="e")

    def _build_output_card(self, card: tk.Frame) -> None:
        head = tk.Frame(card, bg=PANEL)
        head.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 8))
        head.grid_columnconfigure(0, weight=1)
        tk.Label(head, text="Translation", bg=PANEL, fg=INK, font=(FONT, 10, "bold")).grid(
            row=0, column=0, sticky="w"
        )
        toolbar = tk.Frame(head, bg=PANEL)
        toolbar.grid(row=0, column=1, sticky="e")
        self.listen_button = tk.Button(
            toolbar,
            text="▶  Listen",
            command=self.speak_translation,
            bg="#EEF3FF",
            fg=ACCENT,
            activebackground="#E3EBFF",
            activeforeground=ACCENT_DARK,
            disabledforeground="#A2ACBB",
            bd=0,
            padx=10,
            pady=7,
            font=(FONT, 8, "bold"),
            cursor="hand2",
            state="disabled",
        )
        self.listen_button.pack(side="left", padx=(0, 6))
        self.stop_speech_button = tk.Button(
            toolbar,
            text="■  Stop",
            command=self.stop_speaking,
            bg=PANEL,
            fg=MUTED,
            activebackground="#F6F8FB",
            activeforeground=INK,
            disabledforeground="#B9C1CC",
            bd=0,
            padx=8,
            pady=7,
            font=(FONT, 8),
            cursor="hand2",
            state="disabled",
        )
        self.stop_speech_button.pack(side="left", padx=(0, 4))
        self.copy_button = tk.Button(
            toolbar,
            text="Copy",
            command=self.copy_translation,
            bg=PANEL,
            fg=ACCENT,
            activebackground=PANEL,
            activeforeground=ACCENT_DARK,
            bd=0,
            font=(FONT, 8, "bold"),
            cursor="hand2",
            state="disabled",
        )
        self.copy_button.pack(side="left")

        self.output_text = ScrolledText(
            card,
            height=14,
            wrap="word",
            bg="#FBFCFE",
            fg=INK,
            selectbackground="#DDE6FF",
            selectforeground=INK,
            relief="flat",
            bd=0,
            padx=18,
            pady=10,
            font=(FONT, 12),
            highlightthickness=0,
            state="disabled",
        )
        self.output_text.grid(row=1, column=0, sticky="nsew")
        self.output_text.configure(state="normal", fg="#A2ACBB")
        self.output_text.insert("1.0", "Your translation will appear here.")
        self.output_text.tag_configure(
            "spoken_word",
            background="#FFE08A",
            foreground="#24324A",
            relief="raised",
        )
        self.output_text.tag_configure(
            "spoken_before",
            background="#E7F5EF",
            foreground="#39705D",
        )
        self.output_text.configure(state="disabled")

        foot = tk.Frame(card, bg=PANEL)
        foot.grid(row=2, column=0, sticky="ew", padx=18, pady=(5, 15))
        tk.Label(
            foot,
            text="Listen to follow each spoken word",
            bg=PANEL,
            fg="#7C889A",
            font=(FONT, 8),
        ).pack(anchor="w")

    def _build_actions(self, parent: tk.Misc) -> None:
        actions = tk.Frame(parent, bg=BG)
        actions.grid(row=3, column=0, sticky="ew", padx=50, pady=(20, 0))
        actions.grid_columnconfigure(0, weight=1)
        actions.grid_columnconfigure(1, weight=1)
        self.translate_button = tk.Button(
            actions,
            text="Translate  →",
            command=self.translate,
            bg=ACCENT,
            fg="#FFFFFF",
            activebackground=ACCENT_DARK,
            activeforeground="#FFFFFF",
            disabledforeground="#D8DEF2",
            bd=0,
            padx=30,
            pady=12,
            font=(FONT, 11, "bold"),
            cursor="hand2",
            relief="flat",
        )
        self.translate_button.grid(row=0, column=0, sticky="e", padx=(0, 6))
        self.voice_button = tk.Button(
            actions,
            text="🎤  Speak & translate",
            command=self.speak_and_translate,
            bg=PANEL,
            fg=ACCENT,
            activebackground="#F7F9FF",
            activeforeground=ACCENT_DARK,
            disabledforeground="#9AA4B4",
            bd=0,
            padx=24,
            pady=11,
            font=(FONT, 10, "bold"),
            cursor="hand2",
            relief="flat",
            highlightthickness=1,
            highlightbackground=LINE,
        )
        self.voice_button.grid(row=0, column=1, sticky="w", padx=(6, 0))
        self.root.bind("<Control-Return>", self._on_translate_shortcut)

    def _remove_placeholder(self, _event: tk.Event) -> None:
        current = self.input_text.get("1.0", "end-1c")
        if current == "Type or paste your text here…":
            self.input_text.delete("1.0", "end")
            self.input_text.configure(fg=INK)
            self._update_character_count()

    def _on_input_change(self, _event: tk.Event | None = None) -> None:
        if self.input_text.get("1.0", "end-1c") == "Type or paste your text here…":
            return
        self._update_character_count()

    def _on_input_modified(self, _event: tk.Event | None = None) -> None:
        """Refresh the live counter for text inserted by speech input/IME."""
        if not self.input_text.edit_modified():
            return
        self.input_text.edit_modified(False)
        if self.voice_capture_active:
            self._update_character_count()
            recognized_count = len(self._source_value().split())
            if recognized_count:
                self._set_status(f"Listening · {recognized_count} words captured", ACCENT)
            else:
                self._set_status("Listening · waiting for speech…", ACCENT)

    def _update_character_count(self) -> None:
        text = self._source_value()
        count = len(text)
        self.char_count.configure(text=f"{count:,} character" + ("" if count == 1 else "s"))

    def _source_value(self) -> str:
        value = self.input_text.get("1.0", "end-1c")
        return "" if value == "Type or paste your text here…" else value

    def _on_translate_shortcut(self, _event: tk.Event) -> str:
        self.translate()
        return "break"

    def swap_languages(self) -> None:
        if self.busy or self.voice_capture_active:
            return
        source = self.source_var.get()
        self.source_var.set(self.target_var.get())
        self.target_var.set(source)
        old_text = self._source_value()
        result_text = self._output_value()
        if result_text:
            self._set_input_text(result_text)
            self._set_output_text(old_text, placeholder=not bool(old_text))
        self._set_status("Languages swapped", MUTED)

    def clear_text(self) -> None:
        if self.busy or self.voice_capture_active:
            return
        self._set_input_text("")
        self._set_output_text("", placeholder=True)
        self._set_status("Ready", MUTED)
        self.input_text.focus_set()

    def _set_input_text(self, value: str) -> None:
        self.input_text.delete("1.0", "end")
        if value:
            self.input_text.insert("1.0", value)
            self.input_text.configure(fg=INK)
        else:
            self.input_text.insert("1.0", "Type or paste your text here…")
            self.input_text.configure(fg="#A2ACBB")
        self._update_character_count()

    def _set_output_text(self, value: str, placeholder: bool = False) -> None:
        self.output_text.configure(state="normal")
        self.output_text.delete("1.0", "end")
        self.output_text.tag_remove("spoken_word", "1.0", "end")
        self.output_text.tag_remove("spoken_before", "1.0", "end")
        if placeholder:
            self.output_text.insert("1.0", "Your translation will appear here.")
            self.output_text.configure(fg="#A2ACBB")
        else:
            self.output_text.insert("1.0", value)
            self.output_text.configure(fg=INK)
        self.output_text.configure(state="disabled")

    def _output_value(self) -> str:
        value = self.output_text.get("1.0", "end-1c")
        return "" if value == "Your translation will appear here." else value

    def _set_status(self, message: str, color: str = MUTED) -> None:
        self.status_label.configure(text=message, fg=color)

    def speak_translation(self) -> None:
        if self.busy or self.voice_capture_active or self.is_speaking:
            return
        if not self.current_translation:
            self._set_status("Translate some text before playing speech", MUTED)
            return
        culture = TTS_CULTURES.get(LANGUAGE_CODES[self.target_var.get()])
        if not culture:
            self._set_status("No speech voice is configured for this language", "#B34A42")
            return

        self.is_speaking = True
        self.listen_button.configure(state="disabled", text="Speaking…")
        self.stop_speech_button.configure(state="normal")
        self.translate_button.configure(state="disabled")
        self.voice_button.configure(state="disabled")
        self.source_combo.configure(state="disabled")
        self.target_combo.configure(state="disabled")
        self.swap_button.configure(state="disabled")
        self.clear_button.configure(state="disabled")
        self.input_text.configure(state="disabled")
        self._set_status(f"Speaking in {self.target_var.get()}…", ACCENT)

        try:
            self.speech_player.start(
                self.current_translation,
                culture,
                on_word=lambda position, count, _word: self.root.after(
                    0, lambda: self._highlight_spoken_word(position, count)
                ),
                on_finished=lambda: self.root.after(0, self._speech_finished),
                on_error=lambda message: self.root.after(
                    0, lambda: self._speech_failed(message)
                ),
            )
        except Exception as exc:
            self._speech_failed(str(exc))

    def _highlight_spoken_word(self, position: int, count: int) -> None:
        if not self.is_speaking or not self.current_translation:
            return
        start = max(0, min(position, len(self.current_translation) - 1))
        end = max(start + 1, min(len(self.current_translation), position + count))
        while start < end and self.current_translation[start].isspace():
            start += 1
        if start >= end:
            return
        self.output_text.configure(state="normal")
        self.output_text.tag_remove("spoken_word", "1.0", "end")
        self.output_text.tag_remove("spoken_before", "1.0", "end")
        if start:
            self.output_text.tag_add("spoken_before", "1.0", f"1.0 + {start} chars")
        self.output_text.tag_add("spoken_word", f"1.0 + {start} chars", f"1.0 + {end} chars")
        self.output_text.see(f"1.0 + {start} chars")
        self.output_text.configure(state="disabled")

    def _speech_finished(self) -> None:
        if not self.is_speaking:
            return
        self.is_speaking = False
        self._finish_translation()
        self._set_status("Speech complete", GREEN)

    def _speech_failed(self, message: str) -> None:
        self.is_speaking = False
        self._clear_spoken_highlight()
        self._finish_translation()
        self._set_status("Speech playback unavailable", "#B34A42")
        messagebox.showerror("Speech playback unavailable", message, parent=self.root)

    def _clear_spoken_highlight(self) -> None:
        self.output_text.configure(state="normal")
        self.output_text.tag_remove("spoken_word", "1.0", "end")
        self.output_text.tag_remove("spoken_before", "1.0", "end")
        self.output_text.configure(state="disabled")

    def stop_speaking(self) -> None:
        if not self.is_speaking:
            return
        self.speech_player.stop()
        self.is_speaking = False
        self._clear_spoken_highlight()
        self._finish_translation()
        self._set_status("Speech stopped", MUTED)

    def translate(self) -> None:
        if self.voice_capture_active:
            self.finish_voice_typing()
            return
        if self.busy:
            return
        text = self._source_value().strip()
        if not text:
            self._set_status("Enter some text to translate", "#C77721")
            self.input_text.focus_set()
            return

        if self.is_speaking:
            self.stop_speaking()

        source_name = self.source_var.get()
        target_name = self.target_var.get()
        source = LANGUAGE_CODES[source_name]
        target = LANGUAGE_CODES[target_name]
        if source == target:
            self.current_translation = text
            self._set_output_text(text)
            self._update_output_actions()
            self._set_status("Source and target languages are the same", MUTED)
            return

        try:
            chunks, separators = self.translator.split_text(text)
        except ValueError as exc:
            self._set_status(str(exc), "#C77721")
            return

        self.busy = True
        self.current_translation = ""
        self._set_output_text("", placeholder=True)
        self._update_output_actions()
        self.translate_button.configure(state="disabled", text="Translating…")
        self.voice_button.configure(state="disabled")
        self.source_combo.configure(state="disabled")
        self.target_combo.configure(state="disabled")
        self.swap_button.configure(state="disabled")
        self.clear_button.configure(state="disabled")
        self.input_text.configure(state="disabled")
        if len(chunks) > 1:
            self._set_status(
                f"Translating {len(chunks)} pieces (up to {MAX_PARALLEL_TRANSLATION_REQUESTS} at a time)…",
                ACCENT,
            )
        else:
            self._set_status("Connecting to MyMemory…", ACCENT)

        threading.Thread(
            target=self._translate_in_background,
            args=(chunks, separators, source, target),
            daemon=True,
        ).start()

    def speak_and_translate(self) -> None:
        if self.busy or self.voice_capture_active:
            return
        source_name = self.source_var.get()
        if sys.platform != "win32":
            messagebox.showerror(
                "Voice input unavailable",
                "Windows Voice Typing is only available on Windows.",
                parent=self.root,
            )
            return
        if source_name not in VOICE_TYPING_LANGUAGES:
            messagebox.showerror(
                "Language not supported for voice typing",
                f"Windows Voice Typing does not list {source_name} as a supported language. You can still type text and translate it.",
                parent=self.root,
            )
            return

        self.voice_initial_text = self._source_value()
        self.voice_capture_active = True
        if not self.voice_initial_text.strip():
            # Keep the actual text box empty while dictating. The placeholder is
            # useful for typing, but can become part of the insertion target
            # when Windows Voice Typing is activated through Win+H.
            self.input_text.delete("1.0", "end")
            self.input_text.configure(fg=INK)
        else:
            self.input_text.mark_set("insert", "end-1c")
            if not self.voice_initial_text[-1:].isspace():
                self.input_text.insert("end-1c", " ")
        self.voice_baseline_text = self._source_value()
        self.input_text.mark_set("insert", "end-1c")
        self.input_text.focus_force()
        self.input_text.see("insert")
        self.input_text.update_idletasks()

        self.translate_button.configure(state="disabled")
        self.voice_button.configure(
            state="normal",
            text="Finish & translate",
            command=self.finish_voice_typing,
            bg=ACCENT,
            fg="#FFFFFF",
            activebackground=ACCENT_DARK,
            activeforeground="#FFFFFF",
        )
        self.source_combo.configure(state="disabled")
        self.target_combo.configure(state="disabled")
        self.swap_button.configure(state="disabled")
        self.clear_button.configure(state="disabled")
        self._set_status("Opening voice typing — speak now (Win+H if needed)", ACCENT)
        self.root.after(500, self._open_voice_typing)

    def _open_voice_typing(self) -> None:
        if not self.voice_capture_active:
            return
        try:
            open_windows_voice_typing()
        except Exception as exc:
            self.voice_capture_active = False
            self._finish_translation()
            messagebox.showerror("Could not open voice typing", str(exc), parent=self.root)

    def finish_voice_typing(self) -> None:
        if not self.voice_capture_active:
            return
        self.voice_capture_active = False
        self._update_character_count()
        current_text = self._source_value()
        if current_text.strip() == self.voice_baseline_text.strip():
            self._set_input_text(self.voice_initial_text)
            self._finish_translation()
            message = (
                "No spoken text was inserted. Wait for the Windows Voice Typing panel to say it is listening, "
                "check microphone access, and try again."
            )
            self._set_status(message, "#B34A42")
            messagebox.showinfo("No speech captured", message, parent=self.root)
            return

        self._finish_translation()
        self._set_status("Voice captured. Translating…", ACCENT)
        self.translate()

    def _translate_in_background(
        self,
        chunks: list[str],
        separators: list[str],
        source: str,
        target: str,
    ) -> None:
        translated = [""] * len(chunks)
        try:
            workers = min(MAX_PARALLEL_TRANSLATION_REQUESTS, len(chunks))
            with ThreadPoolExecutor(max_workers=workers) as executor:
                requests = {
                    executor.submit(self.translator.translate_chunk, chunk, source, target): index
                    for index, chunk in enumerate(chunks)
                }
                completed = 0
                for request in as_completed(requests):
                    translated[requests[request]] = request.result()
                    completed += 1
                    if len(chunks) > 1:
                        self.root.after(
                            0,
                            lambda current=completed, total=len(chunks): self._set_status(
                                f"Translated {current} of {total} pieces…", ACCENT
                            ),
                        )
            result = "".join(
                part + (separators[index] if index < len(separators) else "")
                for index, part in enumerate(translated)
            )
            self.root.after(0, lambda: self._translation_succeeded(result))
        except Exception as exc:  # Surface network and service errors in the app.
            message = str(exc)
            self.root.after(0, lambda: self._translation_failed(message))

    def _translation_succeeded(self, result: str) -> None:
        self.current_translation = result
        self._set_output_text(result)
        self._update_output_actions()
        self._set_status("Translation complete", GREEN)
        self._finish_translation()

    def _translation_failed(self, message: str) -> None:
        self.current_translation = ""
        self._set_output_text(message)
        self.output_text.configure(state="normal", fg="#B34A42")
        self.output_text.configure(state="disabled")
        self._set_status("Translation could not be completed", "#B34A42")
        self._finish_translation()

    def _finish_translation(self) -> None:
        self.busy = False
        self.translate_button.configure(state="normal", text="Translate  →")
        self.voice_button.configure(
            state="normal",
            text="🎤  Speak & translate",
            command=self.speak_and_translate,
            bg=PANEL,
            fg=ACCENT,
            activebackground="#F7F9FF",
            activeforeground=ACCENT_DARK,
        )
        self.source_combo.configure(state="readonly")
        self.target_combo.configure(state="readonly")
        self.swap_button.configure(state="normal")
        self.clear_button.configure(state="normal")
        self.input_text.configure(state="normal")
        self._update_output_actions()

    def _update_output_actions(self) -> None:
        can_use_translation = bool(self.current_translation) and not self.busy and not self.is_speaking
        state = "normal" if can_use_translation else "disabled"
        self.listen_button.configure(state=state, text="▶  Listen")
        self.copy_button.configure(state=state)
        self.stop_speech_button.configure(state="normal" if self.is_speaking else "disabled")

    def copy_translation(self) -> None:
        value = self._output_value()
        if not value:
            self._set_status("There is no translation to copy yet", MUTED)
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(value)
        self.root.update()
        self._set_status("Translation copied to clipboard", GREEN)


def main() -> None:
    root = tk.Tk()
    LanguageTranslator(root)
    root.mainloop()
