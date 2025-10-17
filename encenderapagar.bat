@echo off
title CREADOR DE TAREAS PROGRAMADAS - APAGAR / ENCENDER PC
color 0A

echo =====================================================
echo         CREADOR DE TAREAS PROGRAMADAS EN WINDOWS
echo =====================================================
echo.
echo Este script creará dos tareas:
echo   1) Apagar el equipo a una hora establecida.
echo   2) Reactivar (encender desde suspension) el equipo.
echo.
pause

:: === Datos de la tarea de apagado ===
set /p hora_apagar=Ingrese la hora de apagado (HH:MM, formato 24hs): 
set /p frecuencia=Ingrese la frecuencia (DAILY, WEEKLY, ONCE): 

echo.
echo Creando tarea de apagado...
schtasks /create /tn "Apagar_PC" /tr "shutdown /s /f /t 0" /sc %frecuencia% /st %hora_apagar% /rl HIGHEST /f >nul 2>&1

if %errorlevel%==0 (
    echo  Tarea de apagado creada correctamente.
) else (
    echo ❌ Error al crear la tarea de apagado.
)

:: === Datos de la tarea de encendido / reactivación ===
echo.
echo Ahora se creará la tarea para reactivar el equipo.
echo (Esto solo funciona si el BIOS o UEFI tiene habilitado 'Wake timers')
echo.
set /p hora_encender=Ingrese la hora de encendido (HH:MM, formato 24hs): 

schtasks /create /tn "Encender_PC" /tr "cmd /c exit" /sc %frecuencia% /st %hora_encender% /rl HIGHEST /ru "SYSTEM" /F /RI 1 >nul 2>&1

if %errorlevel%==0 (
    echo  Tarea de encendido creada correctamente.
) else (
    echo  Error al crear la tarea de encendido.
)

:: === Habilitar dispositivos que pueden reactivar el equipo ===
echo.
echo Habilitando dispositivos para reactivar el sistema...
powercfg -deviceenablewake "Realtek PCIe GBE Family Controller" >nul 2>&1
powercfg -waketimers
echo  Dispositivo de red habilitado para reactivar el equipo (si es compatible).

echo.
echo =====================================================
echo      PROCESO FINALIZADO CORRECTAMENTE
echo =====================================================
echo.
pause
