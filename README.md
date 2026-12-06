# Widget-Dictionary

# Wordwise Dictionary Widget

Wordwise is a small **native Python desktop app** built with Python's built-in Tkinter library. Its fixed interface is 8 cm wide by 1.27 cm high, with one input field and one output field arranged horizontally. It opens over the bottom-left taskbar corner and stays above other windows.

## Start on Windows

Double-click `start_widget.bat`, or open PowerShell in this folder and run:

```powershell
python app.py
```

Python 3 with Tkinter is required. Tkinter and the networking libraries used by this app come with standard Windows Python installations; no `pip install` is needed.

## Dictionary coverage

Single English words are checked first against the bundled Open Sinhala Database, which contains about 49,000 English entries and works offline. The verified correction `hypothesis` → `උපකල්පනය` is included. Phrases and words missing from the local database use free online translation and dictionary services, so those lookups need an internet connection. No API key is required. English-to-Sinhala output containing Tamil or Latin characters is rejected.

Dataset attribution and the MIT license are included in `THIRD_PARTY_NOTICES.txt` and `OSDB-LICENSE.txt`.

Type English or Sinhala in the input field and press Enter. Click ⇄ to switch between English → Sinhala and Sinhala → English. Drag the top edge to move the widget. The × button exits the app.
