@echo off
setlocal
cd /d "%~dp0"

echo Instalando PyInstaller si hace falta...
python -m pip install --upgrade pyinstaller || goto :error

echo Generando CleanRush.exe con las imágenes de la app...
python -m PyInstaller --noconfirm --clean --windowed --onefile --name CleanRush ^
    --icon "assets\imagen1.ico" ^
    --add-data "assets;assets" ^
    cleanrush.py || goto :error

echo.
echo Listo: dist\CleanRush.exe
echo Se puede copiar a otro equipo con Windows; no necesita Python.
exit /b 0

:error
echo.
echo No se pudo generar el ejecutable.
exit /b 1
