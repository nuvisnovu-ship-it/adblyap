@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Publicar AdBlyap en GitHub ===
echo.

where git >nul 2>nul
if errorlevel 1 (
  echo Falta Git. Instalalo desde https://git-scm.com/download/win y vuelve a ejecutar este archivo.
  pause
  exit /b 1
)

if not exist ".git" (
  git init
  git branch -M main
)
git config user.name  >nul 2>nul || git config user.name  "AdBlyap"
git config user.email >nul 2>nul || git config user.email "adblyap@users.noreply.github.com"
git add .
git commit -m "AdBlyap 1.3.0"

rem --- Camino 1: GitHub CLI (crea el repositorio y sube todo de una vez)
where gh >nul 2>nul
if errorlevel 1 goto manual
gh auth status >nul 2>nul
if errorlevel 1 gh auth login
gh repo create adblyap --private --source=. --remote=origin --push
goto fin

rem --- Camino 2: sin GitHub CLI, pegas la URL de un repositorio vacio
:manual
echo.
echo Crea un repositorio VACIO en https://github.com/new (sin README) y pega su URL.
set /p URL=URL (https://github.com/TU_USUARIO/adblyap.git): 
if "%URL%"=="" goto fin
git remote remove origin >nul 2>nul
git remote add origin %URL%
git push -u origin main

:fin
echo.
echo Listo. Abre la pestana "Actions" del repositorio: ahi se compilan el APK y el instalador.
pause
