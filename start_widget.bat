@echo off
setlocal
cd /d "%~dp0"
pyw -3 app.py
if errorlevel 1 pythonw app.py
