@echo off
chcp 65001 >nul
rem Genera dist\AdBlyap-Setup.exe (ejecutar en Windows con Python 3 + Tk instalado)
cd /d "%~dp0.."
py -m pip install --upgrade pyinstaller
py -m PyInstaller --noconfirm --onefile --windowed --name "AdBlyap-Setup" ^
  --icon "installer\assets\adblyap.ico" ^
  --add-data "extension;extension" ^
  --add-data "installer\assets;assets" ^
  installer\adblyap_setup.py
echo.
echo Listo: dist\AdBlyap-Setup.exe
pause
