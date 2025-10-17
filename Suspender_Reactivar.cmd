@echo off
title CREADOR DE TAREAS - SUSPENDER / REACTIVAR PC
color 0A

echo =====================================================
echo    SCRIPT PARA SUSPENDER Y REACTIVAR PC AUTOMATICO
echo =====================================================
echo.
pause

:: === Datos de la tarea de suspensión ===
set /p hora_suspender=Ingrese la hora para suspender (HH:MM, 24hs): 
set /p frecuencia=Ingrese la frecuencia (DAILY, WEEKLY, ONCE): 

echo.
echo Creando tarea de suspensión...
schtasks /create /tn "Suspender_PC" /tr "rundll32.exe powrprof.dll,SetSuspendState 0,1,0" /sc %frecuencia% /st %hora_suspender% /rl HIGHEST /F >nul 2>&1

if %errorlevel%==0 (
    echo  Tarea de suspensión creada correctamente.
) else (
    echo  Error al crear la tarea de suspensión.
)

:: === Datos de la tarea de reactivación ===
echo.
echo Ahora se creará la tarea para reactivar el equipo.
echo (Debe estar habilitado 'Wake Timers' en Windows y BIOS)
set /p hora_reactivar=Ingrese la hora para reactivar (HH:MM, 24hs): 

schtasks /create /tn "Reactivar_PC" /tr "cmd /c exit" /sc %frecuencia% /st %hora_reactivar% /rl HIGHEST /ru "SYSTEM" /F >nul 2>&1

if %errorlevel%==0 (
    echo  Tarea de reactivación creada correctamente.
) else (
    echo  Error al crear la tarea de reactivación.
)

:: === Habilitar dispositivos que pueden despertar el equipo ===
echo.
echo Habilitando dispositivos de red y teclado para reactivar el sistema...
powercfg -deviceenablewake "Realtek PCIe GBE Family Controller" >nul 2>&1
powercfg -deviceenablewake "Teclado estándar PS/2" >nul 2>&1

echo.
echo Verificando wake timers activos:
powercfg /waketimers
echo.
echo =====================================================
echo       PROCESO FINALIZADO - SUSPENDER / REACTIVAR
echo =====================================================
pause
