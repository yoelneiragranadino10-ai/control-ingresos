@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo ==================================================
echo   Construyendo CONTROL DE INGRESOS (Windows 7/8/10/11)
echo ==================================================
echo.
echo IMPORTANTE: para que funcione tambien en Windows 7 usa Python 3.8.10
echo (32 bits funciona en todos los Windows, 32 y 64 bits).
echo.

set PY=
where py >nul 2>nul && py -3.8 --version >nul 2>nul && set PY=py -3.8
if "%PY%"=="" (
  where python >nul 2>nul && set PY=python
)
if "%PY%"=="" (
  echo No se encontro Python. Instala Python 3.8.10 desde python.org y vuelve a ejecutar.
  pause & exit /b 1
)
echo Usando: %PY%
%PY% --version

if not exist venv_build (
  %PY% -m venv venv_build || (echo Error creando entorno & pause & exit /b 1)
)
call venv_build\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements-build.txt || (echo Error instalando paquetes & pause & exit /b 1)

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

pyinstaller --noconfirm --clean --windowed --name Control_Ingresos --icon icon.ico ^
  --add-data "icon.ico;." --add-data "datos_antiguos;datos_antiguos" main.py
if errorlevel 1 (echo Error en PyInstaller & pause & exit /b 1)

echo.
echo Programa creado en: dist\Control_Ingresos\Control_Ingresos.exe
echo.

set ISCC=
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set ISCC="%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles(x86)%\Inno Setup 5\ISCC.exe" set ISCC="%ProgramFiles(x86)%\Inno Setup 5\ISCC.exe"
if not "%ISCC%"=="" (
  echo Creando instalador...
  %ISCC% instalador.iss
  echo.
  echo Instalador listo en: instalador\Instalador_Control_Ingresos.exe
) else (
  echo Para crear el INSTALADOR instala Inno Setup ^(gratis^) y vuelve a ejecutar este archivo.
  echo Mientras tanto puedes copiar la carpeta dist\Control_Ingresos a cualquier PC.
)
pause
