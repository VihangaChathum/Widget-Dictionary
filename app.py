"""A compact English–Sinhala desktop translator built with Tkinter."""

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


class WordwiseWidget:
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
        self._place_top_right()
        self._build_interface()
        self.input_field.focus_set()

    def _place_top_right(self) -> None:
        width = round(self.root.winfo_fpixels("6c"))
        height = round(self.root.winfo_fpixels("4c"))
        screen_width = self.root.winfo_screenwidth()
        self.root.geometry(f"{width}x{height}+{screen_width - width - 18}+18")

    def _build_interface(self) -> None:
        outer = tk.Frame(self.root, bg=BACKGROUND, highlightbackground=OUTLINE, highlightthickness=1)
        outer.pack(fill="both", expand=True)

        titlebar = tk.Frame(outer, bg=BACKGROUND, height=19, padx=4, cursor="fleur")
        titlebar.pack(fill="x")
        titlebar.pack_propagate(False)
        titlebar.bind("<ButtonPress-1>", self._start_drag)
        titlebar.bind("<B1-Motion>", self._move_drag)
        self.close_button = tk.Button(
            titlebar, text="×", command=self.root.destroy, bg=BACKGROUND, fg=MUTED,
            activebackground="#202020", activeforeground=WHITE, relief="flat",
            borderwidth=0, font=("Segoe UI", 14), cursor="hand2", padx=3,
        )
        self.close_button.pack(side="right", anchor="center")

        content = tk.Frame(outer, bg=BACKGROUND, padx=8, pady=2)
        content.pack(fill="both", expand=True)

        self.input_language_label = tk.Label(
            content, text="INPUT · ENGLISH", bg=BACKGROUND, fg=MUTED,
            font=("Segoe UI", 7, "bold"), anchor="w",
        )
        self.input_language_label.pack(side="top", fill="x", pady=(0, 2))

        self.switch_button = tk.Button(
            content, text="⇄", command=self.switch_languages,
            bg=PANEL, fg=WHITE, activebackground="#242424", activeforeground=WHITE,
            relief="flat", borderwidth=0, font=("Segoe UI Symbol", 9),
            cursor="hand2", padx=5, pady=0,
        )
        self.switch_button.place(relx=1.0, y=-3, anchor="ne")

        self.input_field = tk.Entry(
            content, bg=FIELD, fg=WHITE,
            insertbackground=WHITE, selectbackground="#444", relief="flat",
            borderwidth=0, highlightbackground=OUTLINE, highlightthickness=1,
            font=("Segoe UI", 9),
        )
        self.input_field.pack(fill="x", ipady=5, padx=1)
        self.input_field.bind("<Return>", self._on_enter)

        self.output_language_label = tk.Label(
            content, text="OUTPUT · SINHALA", bg=BACKGROUND, fg=MUTED,
            font=("Segoe UI", 7, "bold"), anchor="w",
        )
        self.output_language_label.pack(side="top", fill="x", pady=(4, 2))

        self.output_field = tk.Text(
            content, height=2, wrap="word", bg=PANEL, fg="#666",
            relief="flat", borderwidth=0, highlightbackground=OUTLINE,
            highlightthickness=1, font=("Nirmala UI", 9), padx=6, pady=4,
        )
        self.output_field.pack(fill="both", expand=True)
        self._show_output("Translation appears here.", placeholder=True)

    def switch_languages(self) -> None:
        if self.busy:
            return
        self.source = "Sinhala" if self.source == "English" else "English"
        target = "Sinhala" if self.source == "English" else "English"
        self.input_language_label.configure(text=f"INPUT · {self.source.upper()}")
        self.output_language_label.configure(text=f"OUTPUT · {target.upper()}")
        self._show_output("Translation appears here.", placeholder=True)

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
        self.output_field.delete("1.0", "end")
        self.output_field.insert("1.0", text)
        self.output_field.configure(
            state="disabled",
            fg="#666" if placeholder else ("#b7b7b7" if error else WHITE),
            font=("Segoe UI", 9) if placeholder or error else ("Nirmala UI", 10),
        )

    def translate(self) -> None:
        phrase = self.input_field.get().strip()
        if not phrase:
            self._show_output("Type a word above, then press Enter.", error=True)
            self.input_field.focus_set()
            return
        if self.busy:
            return
        self.busy = True
        self.input_field.configure(state="disabled")
        self.switch_button.configure(state="disabled")
        self._show_output("Translating…", placeholder=True)
        source_code = "en" if self.source == "English" else "si"
        target = "si" if source_code == "en" else "en"
        threading.Thread(
            target=self._request_translation,
            args=(phrase, source_code, target),
            daemon=True,
        ).start()

    def _request_translation(self, phrase: str, source: str, target: str) -> None:
        query = urllib.parse.urlencode({"q": phrase, "langpair": f"{source}|{target}"})
        request = urllib.request.Request(
            f"https://api.mymemory.translated.net/get?{query}",
            headers={"Accept": "application/json", "User-Agent": "WordwiseDictionary/1.0"},
        )
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                data = json.loads(response.read().decode("utf-8"))
            translated = data.get("responseData", {}).get("translatedText", "").strip()
            if not translated:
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
