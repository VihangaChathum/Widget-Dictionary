# Widget-Dictionary

# Wordwise Dictionary Widget

Wordwise is a small **native Python desktop app** built with Python's built-in Tkinter library. Its fixed interface is 8 cm wide by 1.27 cm high, with one input field and one output field arranged horizontally. It opens at the lower-left corner just above the taskbar and stays above other windows.

## Start on Windows

Double-click `start_widget.bat`, or open PowerShell in this folder and run:

```powershell
python app.py
```

Python 3 with Tkinter is required. Tkinter and the networking libraries used by this app come with standard Windows Python installations; no `pip install` is needed. Translation requires an internet connection and uses the MyMemory translation API.

Type English or Sinhala in the input field and press Enter to translate. Click ⇄ to switch between English → Sinhala and Sinhala → English. Drag the top edge to move the widget. The × button exits the app.
