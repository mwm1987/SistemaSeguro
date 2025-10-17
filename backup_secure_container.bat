@echo off
setlocal enabledelayedexpansion

REM === Configuración ===
set "SOURCE=C:\SistemaSeguro\secure_container.hc"
set "DEST=E:\backup"
set "LASTMODFILE=%TEMP%\secure_container_lastmod.txt"

echo.
echo  Monitoreando cambios en: %SOURCE%
echo  Backups se guardarán en: %DEST%
echo (Presiona Ctrl + C para detener)
echo.

REM === Crear carpeta destino si no existe ===
if not exist "%DEST%" mkdir "%DEST%"

REM === Obtener última fecha de modificación previa ===
if exist "%LASTMODFILE%" (
    set /p LASTMOD=<%LASTMODFILE%
) else (
    set LASTMOD=0
)

:LOOP
for %%A in ("%SOURCE%") do set CURRMOD=%%~tA

if not "!LASTMOD!"=="!CURRMOD!" (
    echo  Cambio detectado en %SOURCE% a las !CURRMOD!
    
    REM === Crear timestamp sin caracteres inválidos ===
    for /f "tokens=1-4 delims=/ " %%a in ("%DATE%") do (
        set YYYY=%%d
        set MM=%%b
        set DD=%%c
    )
    for /f "tokens=1-3 delims=:." %%a in ("%TIME%") do (
        set HH=%%a
        set NN=%%b
        set SS=%%c
    )
    set "HH=0!HH!"
    set "HH=!HH:~-2!"

    set "TIMESTAMP=!YYYY!-!MM!-!DD!_!HH!-!NN!-!SS!"
    set "BACKUPFILE=%DEST%\secure_container_!TIMESTAMP!.hc"

    echo  Copiando a !BACKUPFILE! ...
    copy "%SOURCE%" "!BACKUPFILE!" >nul
    if exist "!BACKUPFILE!" (
        echo  Backup completado: !BACKUPFILE!
    ) else (
        echo  Error al crear el backup.
    )

    echo !CURRMOD!>%LASTMODFILE%
    set LASTMOD=!CURRMOD!
)

timeout /t 10 >nul
goto LOOP
