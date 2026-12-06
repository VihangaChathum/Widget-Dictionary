"""A compact English–Sinhala desktop translator built with Tkinter."""

from __future__ import annotations

import json
import ctypes
from ctypes import wintypes
import html
import os
import re
import threading
import urllib.error
import urllib.parse
import urllib.request
import tkinter as tk


BACKGROUND = "#080808"
PANEL = "#111111"
FIELD = "#090909"
WHITE = "#ffffff"
MUTED = "#dedede"
OUTLINE = "#292929"


class WordwiseWidget:
    _english_sinhala: dict[str, list[str]] | None = None
    _dictionary_lock = threading.Lock()
    _verified_sinhala = {"hypothesis": "උපකල්පනය"}

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Wordwise")
        self.root.configure(bg=BACKGROUND)
        self.root.resizable(False, False)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.source = "English"
        self.busy = False
        self._drag_offset: tuple[int, int] | None = None
        self._place_at_taskbar_left()
        self._build_interface()
        self.input_field.focus_set()

    def _place_at_taskbar_left(self) -> None:
        width = round(self.root.winfo_fpixels("8c"))
        height = round(self.root.winfo_fpixels("1.27c"))
        work_area = wintypes.RECT()
        has_work_area = ctypes.windll.user32.SystemParametersInfoW(
            0x0030, 0, ctypes.byref(work_area), 0,
        )
        if has_work_area:
            left, bottom = work_area.left, work_area.bottom
        else:
            left, bottom = 0, self.root.winfo_screenheight()
        # Place the window directly over the bottom-left taskbar corner.
        self.root.geometry(f"{width}x{height}+0+{bottom}")

    def _build_interface(self) -> None:
        outer = tk.Frame(self.root, bg=BACKGROUND, highlightbackground=OUTLINE, highlightthickness=1)
        outer.pack(fill="both", expand=True)

        content = tk.Frame(outer, bg=BACKGROUND, padx=7, pady=2)
        content.pack(fill="both", expand=True)
        controls = tk.Frame(content, bg=BACKGROUND)
        controls.pack(expand=True, fill="x")

        language_row = tk.Frame(controls, bg=BACKGROUND)
        language_row.pack(fill="x")
        language_row.bind("<ButtonPress-1>", self._start_drag)
        language_row.bind("<B1-Motion>", self._move_drag)
        language_row.grid_columnconfigure(0, weight=1)
        language_row.grid_columnconfigure(2, weight=1)
        self.input_language_label = tk.Label(
            language_row, text="INPUT · ENGLISH", bg=BACKGROUND, fg=MUTED,
            font=("Segoe UI", 7, "bold"), anchor="w",
        )
        self.input_language_label.grid(row=0, column=0, sticky="w")

        self.switch_button = tk.Button(
            language_row, text="⇄", command=self.switch_languages,
            bg=PANEL, fg=WHITE, activebackground="#242424", activeforeground=WHITE,
            relief="flat", borderwidth=0, font=("Segoe UI Symbol", 9),
            cursor="hand2", padx=4, pady=0,
        )
        self.switch_button.grid(row=0, column=1, padx=5)

        self.output_language_label = tk.Label(
            language_row, text="OUTPUT · SINHALA", bg=BACKGROUND, fg=MUTED,
            font=("Segoe UI", 7, "bold"), anchor="e",
        )
        self.output_language_label.grid(row=0, column=2, sticky="e")
        self.close_button = tk.Button(
            language_row, text="×", command=self.root.destroy, bg=BACKGROUND, fg=MUTED,
            activebackground="#202020", activeforeground=WHITE, relief="flat",
            borderwidth=0, font=("Segoe UI", 9), cursor="hand2", padx=1, pady=0,
        )
        self.close_button.grid(row=0, column=3, padx=(5, 0))

        field_row = tk.Frame(controls, bg=BACKGROUND)
        field_row.pack(fill="x", pady=(2, 0))
        field_row.grid_columnconfigure(0, weight=1, uniform="fields")
        field_row.grid_columnconfigure(1, weight=1, uniform="fields")
        self.input_field = tk.Entry(
            field_row, bg=FIELD, fg=WHITE,
            insertbackground=WHITE, selectbackground="#444", relief="flat",
            borderwidth=0, highlightbackground=OUTLINE, highlightthickness=1,
            font=("Segoe UI", 8),
        )
        self.input_field.grid(row=0, column=0, sticky="ew", padx=(0, 3), ipady=1)
        self.input_field.bind("<Return>", self._on_enter)
        self.output_field = tk.Entry(
            field_row, bg=PANEL, fg=WHITE, disabledbackground=PANEL,
            disabledforeground=WHITE, relief="flat", borderwidth=0,
            highlightbackground=OUTLINE, highlightthickness=1,
            font=("Nirmala UI", 8),
        )
        self.output_field.grid(row=0, column=1, sticky="ew", padx=(3, 0), ipady=1)
        self._show_output("Translation", placeholder=True)

    def switch_languages(self) -> None:
        if self.busy:
            return
        self.source = "Sinhala" if self.source == "English" else "English"
        target = "Sinhala" if self.source == "English" else "English"
        self.input_language_label.configure(text=f"INPUT · {self.source.upper()}")
        self.output_language_label.configure(text=f"OUTPUT · {target.upper()}")
        self._show_output("Translation", placeholder=True)

    def _start_drag(self, event: tk.Event) -> None:
        self._drag_offset = (event.x_root - self.root.winfo_x(), event.y_root - self.root.winfo_y())

    def _move_drag(self, event: tk.Event) -> None:
        if self._drag_offset:
            x = event.x_root - self._drag_offset[0]
            y = event.y_root - self._drag_offset[1]
            self.root.geometry(f"+{x}+{y}")

    def _on_enter(self, _event: tk.Event) -> str:
        self.translate()
        return "break"

    def _show_output(self, text: str, *, placeholder: bool = False, error: bool = False) -> None:
        self.output_field.configure(state="normal")
        self.output_field.delete(0, "end")
        self.output_field.insert(0, text)
        self.output_field.configure(
            state="disabled",
            fg="#d6d6d6" if placeholder else WHITE,
            disabledforeground="#d6d6d6" if placeholder else WHITE,
            font=("Segoe UI", 8) if placeholder or error else ("Nirmala UI", 8) if self.source == "English" else ("Segoe UI", 8),
        )

    def translate(self) -> None:
        phrase = self.input_field.get().strip()
        if not phrase:
            self._show_output("Type a word", error=True)
            self.input_field.focus_set()
            return
        if self.busy:
            return
        self.busy = True
        self.input_field.configure(state="disabled")
        self.switch_button.configure(state="disabled")
        self._show_output("Working…", placeholder=True)
        source_code = "en" if self.source == "English" else "si"
        target = "si" if source_code == "en" else "en"
        threading.Thread(
            target=self._request_translation,
            args=(phrase, source_code, target),
            daemon=True,
        ).start()

    def _request_translation(self, phrase: str, source: str, target: str) -> None:
        try:
            if source == "en":
                local_meaning = self._lookup_local_english_word(phrase)
                if local_meaning:
                    self.root.after(0, self._translation_succeeded, local_meaning)
                    return
            translated = self._translate_online(phrase, source, target)
            if source == "en" and not self._contains_sinhala(translated):
                if len(phrase.split()) != 1:
                    raise ValueError("No Sinhala meaning found. Try a single word or check the spelling.")
                definition = self._get_english_definition(phrase)
                translated = self._translate_online(definition, "en", "si")
            if source == "en" and not self._contains_sinhala(translated):
                raise ValueError("No Sinhala meaning found for this word. Try another word.")
            if not translated or translated.casefold() == phrase.casefold():
                raise ValueError("No translation found. Try another word or check the spelling.")
            self.root.after(0, self._translation_succeeded, translated)
        except urllib.error.URLError:
            self.root.after(0, self._translation_failed,
                            "No internet connection. Check your connection and try again.")
        except (ValueError, json.JSONDecodeError) as error:
            self.root.after(0, self._translation_failed,
                            str(error) or "The translation service returned an invalid response.")
        except Exception:
            self.root.after(0, self._translation_failed,
                            "Translation unavailable. Please try again.")

    @classmethod
    def _lookup_local_english_word(cls, phrase: str) -> str | None:
        word = phrase.strip().lower()
        if not re.fullmatch(r"[a-z][a-z'-]*", word):
            return None
        if word in cls._verified_sinhala:
            return cls._verified_sinhala[word]
        if cls._english_sinhala is None:
            with cls._dictionary_lock:
                if cls._english_sinhala is None:
                    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        "english_sinhala_dictionary.json")
                    try:
                        with open(path, "r", encoding="utf-8") as dictionary_file:
                            entries = json.load(dictionary_file)
                        cls._english_sinhala = {
                            entry["word"].lower(): entry.get("definitions", [])
                            for entry in entries if entry.get("word")
                        }
                    except (OSError, json.JSONDecodeError, TypeError):
                        cls._english_sinhala = {}
        definitions = cls._english_sinhala.get(word, [])
        if not definitions:
            return None
        meaning = re.sub(
            r"\\u([0-9a-fA-F]{4})",
            lambda match: chr(int(match.group(1), 16)),
            definitions[0],
        ).strip()
        if not cls._contains_sinhala(meaning) or any("a" <= c.lower() <= "z" for c in meaning):
            return None
        return meaning

    @staticmethod
    def _contains_sinhala(text: str) -> bool:
        has_sinhala = any("\u0d80" <= character <= "\u0dff" for character in text)
        has_tamil = any("\u0b80" <= character <= "\u0bff" for character in text)
        has_latin = any("a" <= character.lower() <= "z" for character in text)
        return has_sinhala and not has_tamil and not has_latin

    @staticmethod
    def _translate_online(text: str, source: str, target: str) -> str:
        query = urllib.parse.urlencode({"q": text, "langpair": f"{source}|{target}", "mt": "1"})
        request = urllib.request.Request(
            f"https://api.mymemory.translated.net/get?{query}",
            headers={"Accept": "application/json", "User-Agent": "WordwiseDictionary/1.0"},
        )
        with urllib.request.urlopen(request, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))
        return html.unescape(data.get("responseData", {}).get("translatedText", "").strip())

    @staticmethod
    def _get_english_definition(word: str) -> str:
        url = "https://api.dictionaryapi.dev/api/v2/entries/en/" + urllib.parse.quote(word)
        request = urllib.request.Request(url, headers={"Accept": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=12) as response:
                entries = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            if error.code == 404:
                raise ValueError("No Sinhala meaning found for this word. Try another word.") from error
            raise
        for entry in entries if isinstance(entries, list) else []:
            for meaning in entry.get("meanings", []):
                for item in meaning.get("definitions", []):
                    definition = item.get("definition", "").strip()
                    if definition:
                        return definition
        raise ValueError("No Sinhala meaning found for this word. Try another word.")

    def _translation_succeeded(self, translated: str) -> None:
        self._show_output(translated)
        self._finish_translation()

    def _translation_failed(self, message: str) -> None:
        self._show_output(message, error=True)
        self._finish_translation()

    def _finish_translation(self) -> None:
        self.busy = False
        self.input_field.configure(state="normal")
        self.switch_button.configure(state="normal")
        self.input_field.focus_set()


def main() -> None:
    root = tk.Tk()
    WordwiseWidget(root)
    root.mainloop()


if __name__ == "__main__":
    main()
