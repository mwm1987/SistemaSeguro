# ==========================================================
# CREACIÓN AUTOMÁTICA DE TAREAS PROGRAMADAS DEL SISTEMA
# ==========================================================
# Autor: Maik
# ==========================================================

Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
Write-Host "CREADOR DE TAREAS PROGRAMADAS DEL SISTEMA" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green
Write-Host ""

# Verificar permisos de administrador
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")
if (-not $isAdmin) {
    Write-Host "ERROR: Este script requiere permisos de Administrador" -ForegroundColor Red
    pause
    exit 1
}

# Directorio base
$BasePath = "C:\SistemaSeguro"

# ==========================================================
#   TAREA: Rotación de Keyfile Diario
# ==========================================================
$TaskName1 = "VeraCrypt_Daily_Keyfile_Rotation"
$TaskDescription1 = "Genera keyfile diario para autenticación web del sistema VeraCrypt"
$ScriptPath1 = Join-Path $BasePath "key_dia.bat"

if (-not (Test-Path $ScriptPath1)) {
    Write-Host "ERROR: No se encuentra key_dia.bat en $BasePath" -ForegroundColor Red
} else {
    Write-Host "Creando tarea '$TaskName1'..." -ForegroundColor Yellow

    $Action1 = New-ScheduledTaskAction `
        -Execute "cmd.exe" `
        -Argument "/c `"$ScriptPath1`"" `
        -WorkingDirectory $BasePath

    $Trigger1 = New-ScheduledTaskTrigger -AtStartup

    $Settings1 = New-ScheduledTaskSettingsSet `
        -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries `
        -StartWhenAvailable `
        -RunOnlyIfNetworkAvailable:$false `
        -WakeToRun:$false

    $Principal1 = New-ScheduledTaskPrincipal `
        -UserId "SYSTEM" `
        -LogonType "ServiceAccount" `
        -RunLevel "Highest"

    Register-ScheduledTask `
        -TaskName $TaskName1 `
        -Action $Action1 `
        -Trigger $Trigger1 `
        -Settings $Settings1 `
        -Principal $Principal1 `
        -Description $TaskDescription1 `
        -Force

    Write-Host " Tarea '$TaskName1' creada o actualizada correctamente." -ForegroundColor Green
}

# ==========================================================
#   TAREA: Servicio Automático PowerShell
# ==========================================================
$TaskName2 = "VeraCrypt_Servicio_Automatico"
$TaskDescription2 = "Ejecuta el servicio automático del sistema al iniciar"
$ScriptPath2 = Join-Path $BasePath "servicio_automatico.ps1"

if (-not (Test-Path $ScriptPath2)) {
    Write-Host "ERROR: No se encuentra servicio_automatico.ps1 en $BasePath" -ForegroundColor Red
} else {
    Write-Host "Creando tarea '$TaskName2'..." -ForegroundColor Yellow

    $Action2 = New-ScheduledTaskAction `
        -Execute "powershell.exe" `
        -Argument "-ExecutionPolicy Bypass -File `"$ScriptPath2`"" `
        -WorkingDirectory $BasePath

    $Trigger2 = New-ScheduledTaskTrigger -AtStartup

    $Settings2 = New-ScheduledTaskSettingsSet `
        -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries `
        -StartWhenAvailable `
        -RunOnlyIfNetworkAvailable:$false `
        -WakeToRun:$false

    $Principal2 = New-ScheduledTaskPrincipal `
        -UserId "SYSTEM" `
        -LogonType "ServiceAccount" `
        -RunLevel "Highest"

    Register-ScheduledTask `
        -TaskName $TaskName2 `
        -Action $Action2 `
        -Trigger $Trigger2 `
        -Settings $Settings2 `
        -Principal $Principal2 `
        -Description $TaskDescription2 `
        -Force

    Write-Host "Tarea '$TaskName2' creada o actualizada correctamente." -ForegroundColor Green
}

Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
Write-Host "TODAS LAS TAREAS FUERON CONFIGURADAS CON ÉXITO" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Tareas creadas:" -ForegroundColor White
Write-Host " • VeraCrypt_Daily_Keyfile_Rotation" -ForegroundColor Gray
Write-Host " • VeraCrypt_Servicio_Automatico" -ForegroundColor Gray
Write-Host ""
Write-Host "Se ejecutarán automáticamente al iniciar Windows." -ForegroundColor Yellow
Write-Host ""
pause
