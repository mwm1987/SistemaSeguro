# servicio_automatico.ps1
Write-Host "========================================" -ForegroundColor Green
Write-Host "SERVICIO AUTOMATICO VERACRYPT - CORREGIDO" -ForegroundColor Green
Write-Host "Iniciado: $(Get-Date)" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Green

# Configuración
$ScriptDirectory = "C:\SistemaSeguro"
$LogFile = "$ScriptDirectory\servicio_automatico.log"

# Crear directorio si no existe
if (-not (Test-Path $ScriptDirectory)) {
    Write-Host "ERROR: Directorio $ScriptDirectory no existe" -ForegroundColor Red
    Write-Host "Presiona cualquier tecla para salir..." -ForegroundColor Yellow
    $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
    exit 1
}

Set-Location $ScriptDirectory

# Función para escribir log
function Write-Log {
    param([string]$Message, [string]$Type = "INFO")
    $timestamp = Get-Date -Format "HH:mm:ss"
    $logEntry = "[$timestamp] $Type - $Message"
    Write-Host $logEntry
    try {
        Add-Content -Path $LogFile -Value $logEntry -ErrorAction Stop
    } catch {
        Write-Host "ERROR: No se pudo escribir en log: $($_.Exception.Message)" -ForegroundColor Red
    }
}

# Función MEJORADA para ejecutar comando y capturar salida correctamente
function Invoke-MountCommand {
    Write-Log "Ejecutando montaje automatico..."
    
    try {
        # Ejecutar comando y capturar TODA la salida
        $output = & python auto_mount_service.py mount 2>&1 | Out-String
        
        # Buscar indicadores de éxito en la salida
        $successIndicators = @(
            "OK Contenedor montado exitosamente",
            "MOUNTED_DRIVE:",
            "OK Proceso completo - contenedor desmontado",
            "OK Todos los comandos automaticos ejecutados exitosamente"
        )
        
        # Verificar si hay algún indicador de éxito
        $hasSuccess = $false
        foreach ($indicator in $successIndicators) {
            if ($output -match [regex]::Escape($indicator)) {
                Write-Log "Indicador de éxito encontrado: $indicator"
                $hasSuccess = $true
                break
            }
        }
        
        # Buscar la letra de unidad montada
        if ($output -match "MOUNTED_DRIVE:(\w)") {
            $driveLetter = $matches[1]
            Write-Log "Unidad montada detectada: $driveLetter"
        }
        
        if ($hasSuccess) {
            Write-Log "Montaje automatico EXITOSO" -Type "SUCCESS"
            Write-Log "Resumen del proceso:"
            Write-Log "  - Contenedor montado correctamente"
            Write-Log "  - Comandos automaticos ejecutados" 
            Write-Log "  - Señal de terminacion detectada"
            Write-Log "  - Contenedor desmontado automaticamente"
            Write-Log "  - Proceso completado satisfactoriamente"
            return $true
        } else {
            # Buscar indicadores de error
            $errorIndicators = @(
                "ERROR Error montando",
                "No se pudo obtener la contrasena",
                "No hay letras de unidad disponibles", 
                "Archivo contenedor no encontrado",
                "ERROR Error en comando"
            )
            
            foreach ($indicator in $errorIndicators) {
                if ($output -match [regex]::Escape($indicator)) {
                    Write-Log "Error detectado: $indicator" -Type "ERROR"
                }
            }
            
            Write-Log "Montaje automatico FALLIDO" -Type "ERROR"
            Write-Log "Salida completa para diagnostico:"
            Write-Log $output
            return $false
        }
    }
    catch {
        Write-Log "ERROR ejecutando comando: $($_.Exception.Message)" -Type "ERROR"
        return $false
    }
}

# Función para verificar si el contenedor está montado
function Test-ContainerMounted {
    try {
        $statusOutput = & python auto_mount_service.py status 2>&1 | Out-String
        if ($statusOutput -like "*MONTADO*") {
            return $true
        } else {
            return $false
        }
    } catch {
        Write-Log "ERROR verificando contenedor: $($_.Exception.Message)" -Type "ERROR"
        return $false
    }
}

try {
    Write-Log "Iniciando proceso automatico MEJORADO..."
    
    # PASO 1: Montar contenedor y ejecutar comandos automaticos
    Write-Log "=== PASO 1: MONTANDO CONTENEDOR Y EJECUTANDO COMANDOS ==="
    $mountSuccess = Invoke-MountCommand
    
    if ($mountSuccess) {
        Write-Log "PROCESO COMPLETADO EXITOSAMENTE" -Type "SUCCESS"
        Write-Log "El contenedor se montó, ejecutó los comandos y se desmontó automaticamente"
        
        # Verificar que el contenedor esté desmontado (debería estarlo)
        Start-Sleep -Seconds 2
        if (Test-ContainerMounted) {
            Write-Log "ADVERTENCIA: El contenedor sigue montado después del proceso" -Type "WARNING"
            Write-Log "Ejecutando desmontaje manual..."
            & python auto_mount_service.py dismount 2>&1 | Out-Null
        } else {
            Write-Log "OK: Contenedor correctamente desmontado" -Type "SUCCESS"
        }
        
        Write-Host "========================================" -ForegroundColor Green
        Write-Host "PROCESO COMPLETADO EXITOSAMENTE" -ForegroundColor Green
        Write-Host "========================================" -ForegroundColor Green
        Write-Host "Resumen:" -ForegroundColor Yellow
        Write-Host "   Contenedor montado" -ForegroundColor Green
        Write-Host "  Comandos automaticos ejecutados" -ForegroundColor Green
        Write-Host "   Señal de terminacion detectada" -ForegroundColor Green
        Write-Host "  Contenedor desmontado" -ForegroundColor Green
        Write-Host "   Proceso completado" -ForegroundColor Green
        Write-Host "========================================" -ForegroundColor Green
        
        exit 0
    } else {
        Write-Log "ERROR: Fallo en el proceso automatico" -Type "ERROR"
        
        # Intentar desmontar por si acaso
        Write-Log "Intentando desmontar contenedor..."
        & python auto_mount_service.py dismount 2>&1 | Out-Null
        
        Write-Host "========================================" -ForegroundColor Red
        Write-Host "ERROR EN EL PROCESO" -ForegroundColor Red
        Write-Host "========================================" -ForegroundColor Red
        Write-Host "Revisa el archivo de log para detalles: $LogFile" -ForegroundColor Yellow
        
        exit 1
    }
    
} catch {
    Write-Log "ERROR CRITICO: $($_.Exception.Message)" -Type "ERROR"
    Write-Host "ERROR CRITICO: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

# Solo llegar aquí si hubo algún problema
Write-Host "Presiona cualquier tecla para cerrar..." -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")