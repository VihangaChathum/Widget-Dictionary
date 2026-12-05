"""A compact, always-on-top desktop translator for Sinhala."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.parse
import urllib.request
import tkinter as tk
from tkinter import ttk


BACKGROUND = "#080808"
PANEL = "#111111"
FIELD = "#090909"
WHITE = "#f4f4f4"
MUTED = "#858585"
OUTLINE = "#292929"
LANGUAGES = {
    "English": "en", "සිංහල · Sinhala": "si", "தமிழ் · Tamil": "ta",
    "Français · French": "fr", "Deutsch · German": "de", "Español · Spanish": "es",
    "日本語 · Japanese": "ja", "中文 · Chinese": "zh", "हिन्दी · Hindi": "hi",
    "العربية · Arabic": "ar",
}


class WordwiseWidget:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Wordwise")
        self.root.configure(bg=BACKGROUND)
        self.root.resizable(False, False)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self._place_top_right()
        self._drag_offset: tuple[int, int] | None = None
        self._build_interface()
        self.word_input.focus_set()

    def _place_top_right(self) -> None:
        width, height = 370, 305
        screen_width = self.root.winfo_screenwidth()
        self.root.geometry(f"{width}x{height}+{screen_width - width - 22}+22")

    def _build_interface(self) -> None:
        outer = tk.Frame(self.root, bg=BACKGROUND, highlightbackground=OUTLINE, highlightthickness=1)
        outer.pack(fill="both", expand=True)

        header = tk.Frame(outer, bg=BACKGROUND, padx=10, pady=5, cursor="fleur")
        header.pack(fill="x")
        header.bind("<ButtonPress-1>", self._start_drag)
        header.bind("<B1-Motion>", self._move_drag)
        tk.Button(header, text="×", command=self.root.destroy, bg=BACKGROUND, fg=MUTED,
                  activebackground="#202020", activeforeground=WHITE, relief="flat",
                  borderwidth=0, font=("Segoe UI", 18), cursor="hand2").pack(side="right", anchor="n", padx=(0, 2))

        content = tk.Frame(outer, bg=BACKGROUND, padx=14, pady=3)
        content.pack(fill="both", expand=True)

        form = tk.Frame(content, bg=PANEL, padx=12, pady=12,
                        highlightbackground=OUTLINE, highlightthickness=1)
        form.pack(fill="x")
        tk.Label(form, text="INPUT", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 6))
        self.language = tk.StringVar(value="English")
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Wordwise.TCombobox", fieldbackground=FIELD, background=FIELD,
                        foreground=WHITE, arrowcolor="#aaa", bordercolor=OUTLINE,
                        lightcolor=OUTLINE, darkcolor=OUTLINE, padding=8)
        style.map("Wordwise.TCombobox", fieldbackground=[("readonly", FIELD)],
                  foreground=[("readonly", WHITE)])
        ttk.Combobox(form, textvariable=self.language, values=list(LANGUAGES),
                     state="readonly", style="Wordwise.TCombobox",
                     font=("Segoe UI", 9)).pack(fill="x", ipady=1)

        tk.Label(form, text="WORD OR PHRASE", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(10, 6))
        input_row = tk.Frame(form, bg=FIELD, highlightbackground=OUTLINE, highlightthickness=1)
        input_row.pack(fill="x")
        self.word_input = tk.Entry(input_row, bg=FIELD, fg=WHITE, insertbackground=WHITE,
                                   selectbackground="#444", relief="flat", borderwidth=0,
                                   font=("Segoe UI", 10))
        self.word_input.pack(side="left", fill="x", expand=True, ipady=11, padx=(10, 2))
        self.word_input.bind("<Return>", self._on_enter)
        self.translate_button = tk.Button(
            input_row, text="→", command=self.translate, bg="#eeeeee", fg="#080808",
            activebackground=WHITE, activeforeground="#080808", relief="flat",
            borderwidth=0, font=("Segoe UI", 15), width=2, cursor="hand2")
        self.translate_button.pack(side="right", padx=5, pady=5, ipady=1)

        result = tk.Frame(content, bg=PANEL, padx=12, pady=11,
                          highlightbackground=OUTLINE, highlightthickness=1)
        result.pack(fill="x", pady=(10, 0))
        result_head = tk.Frame(result, bg=PANEL)
        result_head.pack(fill="x")
        tk.Label(result_head, text="අ", bg=PANEL, fg=WHITE, font=("Nirmala UI", 11),
                 highlightbackground="#353535", highlightthickness=1, width=2).pack(side="left", padx=(0, 8))
        tk.Label(result_head, text="OUTPUT · SINHALA", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(side="left")
        tk.Label(result_head, text="SI", bg=PANEL, fg="#666",
                 font=("Segoe UI", 8, "bold")).pack(side="right")
        self.result_text = tk.Text(result, height=2, wrap="word", bg=PANEL, fg=WHITE,
                                   relief="flat", borderwidth=0, highlightthickness=0,
                                   font=("Nirmala UI", 14), padx=0, pady=0)
        self.result_text.pack(fill="x", pady=(9, 0))
        self._set_result("Your translation will appear here.", placeholder=True)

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

    def _set_result(self, text: str, *, is_error: bool = False, placeholder: bool = False) -> None:
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", text)
        self.result_text.configure(state="disabled", fg="#555" if placeholder else ("#b7b7b7" if is_error else WHITE),
                                  font=("Segoe UI", 9) if is_error or placeholder else ("Nirmala UI", 14))

    def translate(self) -> None:
        phrase = self.word_input.get().strip()
        if not phrase:
            self._set_result("Type a word or phrase to get its Sinhala meaning.", is_error=True)
            self.word_input.focus_set()
            return
        self.translate_button.configure(state="disabled", text="…")
        self._set_result("Finding your meaning.")
        threading.Thread(target=self._request_translation,
                         args=(phrase, LANGUAGES[self.language.get()]), daemon=True).start()

    def _request_translation(self, phrase: str, source: str) -> None:
        query = urllib.parse.urlencode({"q": phrase, "langpair": f"{source}|si"})
        request = urllib.request.Request(
            f"https://api.mymemory.translated.net/get?{query}",
            headers={"Accept": "application/json", "User-Agent": "WordwiseDictionary/1.0"})
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                data = json.loads(response.read().decode("utf-8"))
            translated = data.get("responseData", {}).get("translatedText", "").strip()
            if not translated or (translated.casefold() == phrase.casefold() and source != "si"):
                raise ValueError("No Sinhala meaning found. Try another word or check the spelling.")
            self.root.after(0, self._translation_succeeded, translated)
        except urllib.error.URLError:
            self.root.after(0, self._translation_failed,
                            "Could not connect. Check your internet connection and try again.")
        except (ValueError, json.JSONDecodeError) as error:
            self.root.after(0, self._translation_failed,
                            str(error) or "The translation service returned an invalid response.")
        except Exception:
            self.root.after(0, self._translation_failed,
                            "The translation service is unavailable. Please try again.")

    def _translation_succeeded(self, translated: str) -> None:
        self._set_result(translated)
        self.translate_button.configure(state="normal", text="→")

    def _translation_failed(self, message: str) -> None:
        self._set_result(message, is_error=True)
        self.translate_button.configure(state="normal", text="→")


def main() -> None:
    root = tk.Tk()
    WordwiseWidget(root)
    root.mainloop()


if __name__ == "__main__":
    main()
