@echo off
chcp 65001 >nul
title Verificador de Instalación - Sistema VeraCrypt Web Server

:: Cambiar al directorio donde está este batch file
cd /d "%~dp0"

echo.
echo ========================================================
echo    VERIFICADOR DE INSTALACIÓN COMPLETA
echo    Sistema VeraCrypt Web Server v2.0
echo ========================================================
echo.

echo Directorio actual: %CD%
echo.

echo [1/8] Verificando Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python no encontrado. Instala Python 3.8+ desde python.org
    pause
    exit /b 1
)
echo ✓ Python encontrado

echo [2/8] Verificando VeraCrypt...
if not exist "C:\Program Files\VeraCrypt\VeraCrypt.exe" (
    echo ERROR: VeraCrypt no encontrado en ruta predeterminada
    echo Instala VeraCrypt desde: https://www.veracrypt.fr/
    pause
    exit /b 1
)
echo ✓ VeraCrypt encontrado

echo [3/8] Verificando módulos Python...
echo Verificando Flask...
python -c "import flask" >nul 2>&1
if %errorlevel% neq 0 (
    echo Instalando Flask...
    pip install flask==2.3.3
)

echo Verificando pywin32...
python -c "import win32crypt" >nul 2>&1
if %errorlevel% neq 0 (
    echo Instalando pywin32...
    pip install pywin32==306
)

echo Verificando cryptography...
python -c "import cryptography" >nul 2>&1
if %errorlevel% neq 0 (
    echo Instalando cryptography...
    pip install cryptography==41.0.4
)

echo ✓ Módulos Python verificados

echo [4/8] Verificando archivos del sistema en directorio actual...
set "missing_files=0"

if not exist "veracrypt_web_server_improved.py" (
    echo ERROR: Archivo faltante: veracrypt_web_server_improved.py
    set /a missing_files+=1
)
if not exist "security_manager.py" (
    echo ERROR: Archivo faltante: security_manager.py
    set /a missing_files+=1
)
if not exist "session_manager.py" (
    echo ERROR: Archivo faltante: session_manager.py
    set /a missing_files+=1
)
if not exist "audit_logger.py" (
    echo ERROR: Archivo faltante: audit_logger.py
    set /a missing_files+=1
)
if not exist "container_monitor.py" (
    echo ERROR: Archivo faltante: container_monitor.py
    set /a missing_files+=1
)
if not exist "email_manager.py" (
    echo ERROR: Archivo faltante: email_manager.py
    set /a missing_files+=1
)
if not exist "drive_manager.py" (
    echo ERROR: Archivo faltante: drive_manager.py
    set /a missing_files+=1
)
if not exist "auto_mount_web.py" (
    echo ERROR: Archivo faltante: auto_mount_web.py
    set /a missing_files+=1
)

if %missing_files% gtr 0 (
    echo.
    echo ERROR: Faltan %missing_files% archivos esenciales
    echo Directorio actual: %CD%
    echo.
    echo SOLUCIÓN:
    echo 1. Copia TODOS los archivos .py a esta carpeta: %CD%
    echo 2. O ejecuta este batch desde la carpeta donde están los archivos
    echo.
    echo Archivos requeridos en esta carpeta:
    echo - veracrypt_web_server_improved.py
    echo - security_manager.py
    echo - session_manager.py
    echo - audit_logger.py
    echo - container_monitor.py
    echo - email_manager.py
    echo - drive_manager.py
    echo - auto_mount_web.py
    echo - setup_secure_credentials.py
    echo.
    pause
    exit /b 1
)
echo ✓ Todos los archivos encontrados en: %CD%

echo [5/8] Verificando carpeta web...
if not exist "web" (
    echo Creando carpeta web...
    mkdir web
)
if not exist "web\login.html" (
    echo ADVERTENCIA: Archivos web no encontrados
    echo Ejecutando creador de archivos web...
    call :crear_archivos_web
)
echo ✓ Carpeta web verificada

echo [6/8] Verificando estructura de carpetas...
if not exist "C:\SistemaSeguro" (
    echo Creando estructura de carpetas...
    mkdir "C:\SistemaSeguro"
    mkdir "C:\SistemaSeguro\keys"
    mkdir "C:\SistemaSeguro\logs" 
    mkdir "C:\SistemaSeguro\backups"
    echo ✓ Estructura de carpetas creada
) else (
    echo ✓ Estructura de carpetas existente
)

echo [7/8] Verificando configuración...
if not exist "config.json" (
    echo Creando configuración por defecto...
    python -c "
import json
config = {
    'veracrypt': {
        'executable_path': r'C:\Program Files\VeraCrypt\VeraCrypt.exe',
        'format_exe_path': r'C:\Program Files\VeraCrypt\VeraCrypt Format.exe', 
        'container_path': r'C:\SistemaSeguro\secure_container.hc',
        'mount_letter': 'Y',
        'use_keyfile': False,
        'fixed_password': '',
        'encryption': 'AES',
        'hash': 'SHA-512',
        'filesystem': 'NTFS',
        'size_gb': 5,
        'size_mb': 5120
    },
    'email': {
        'smtp_host': 'smtp.gmail.com',
        'smtp_port': 587,
        'username': 'mybcompany.2025@gmail.com',
        'password': '',
        'from': 'mybcompany.2025@gmail.com',
        'to': 'mmaik1987@gmail.com',
        'subject': 'Keyfile de seguridad diaria - Sistema VeraCrypt'
    },
    'schedule': {
        'hour': 9,
        'minute': 0,
        'timezone': 'America/Argentina/Buenos_Aires'
    },
    'output': {
        'save_key_file': True,
        'key_folder': r'C:\SistemaSeguro\keys',
        'log_file': r'C:\SistemaSeguro\logs\system.log'
    },
    'security': {
        'session_timeout_hours': 1,
        'max_login_attempts': 5,
        'login_timeout_minutes': 15,
        'auto_dismount_hours': 8
    }
}
with open('config.json', 'w', encoding='utf-8') as f:
    json.dump(config, f, indent=2, ensure_ascii=False)
print('Configuración creada exitosamente')
"
) else (
    echo ✓ Configuración existente encontrada
)

echo [8/8] Verificando puertos...
netstat -an | find ":5001" >nul
if %errorlevel% equ 0 (
    echo ADVERTENCIA: Puerto 5001 está en uso
    echo El servidor web podría no iniciar correctamente
) else (
    echo ✓ Puerto 5001 disponible
)

echo.
echo ========================================================
echo    VERIFICACIÓN COMPLETADA EXITOSAMENTE
echo ========================================================
echo.
echo RESUMEN:
echo - Directorio de trabajo: %CD%
echo - Python: ✓ Instalado
echo - VeraCrypt: ✓ Instalado  
echo - Módulos Python: ✓ Instalados
echo - Archivos del sistema: ✓ Presentes
echo - Estructura carpetas: ✓ Creada
echo - Configuración: ✓ Configurada
echo.
echo PRÓXIMOS PASOS:
echo 1. Ejecutar setup_secure_credentials.py
echo 2. Ejecutar veracrypt_web_server_improved.py  
echo 3. Acceder a http://localhost:5001
echo.
echo Presiona cualquier tecla para continuar...
pause >nul

echo.
echo ¿Deseas ejecutar el configurador de credenciales ahora? (S/N)
set /p run_setup=
if /i "%run_setup%"=="S" (
    echo Ejecutando configurador de credenciales...
    python setup_secure_credentials.py
) else (
    echo Puedes ejecutar manualmente: python setup_secure_credentials.py
)

echo.
echo ¿Deseas iniciar el servidor web ahora? (S/N)  
set /p run_server=
if /i "%run_server%"=="S" (
    echo Iniciando servidor web...
    python veracrypt_web_server_improved.py
) else (
    echo Puedes ejecutar manualmente: python veracrypt_web_server_improved.py
)

goto :eof

:crear_archivos_web
echo Creando archivos web básicos...
echo Creando login.html...
(
echo ^<!DOCTYPE html^>
echo ^<html lang="es"^>
echo ^<head^>
echo     ^<meta charset="UTF-8"^>
echo     ^<meta name="viewport" content="width=device-width, initial-scale=1.0"^>
echo     ^<title^>Login - Sistema VeraCrypt^</title^>
echo     ^<script src="https://cdn.tailwindcss.com"^>^</script^>
echo ^</head^>
echo ^<body class="bg-gray-100"^>
echo     ^<div class="min-h-screen flex items-center justify-center"^>
echo         ^<div class="bg-white p-8 rounded-lg shadow-md w-96"^>
echo             ^<h1 class="text-2xl font-bold text-center mb-6"^>Sistema VeraCrypt^</h1^>
echo             ^<form id="loginForm"^>
echo                 ^<div class="mb-4"^>
echo                     ^<label class="block text-gray-700 text-sm font-bold mb-2"^>Código de Acceso^</label^>
echo                     ^<input type="password" id="accessCode" class="w-full px-3 py-2 border rounded-lg" required^>
echo                 ^</div^>
echo                 ^<button type="submit" class="w-full bg-blue-500 text-white py-2 rounded-lg hover:bg-blue-600"^>Ingresar^</button^>
echo             ^</form^>
echo             ^<div id="message" class="mt-4 text-center hidden"^>^</div^>
echo         ^</div^>
echo     ^</div^>
echo     ^<script^>
echo         document.getElementById('loginForm').addEventListener('submit', async function(e) ^{
echo             e.preventDefault();
echo             const accessCode = document.getElementById('accessCode').value;
echo             const response = await fetch('/api/login', ^{
echo                 method: 'POST',
echo                 headers: ^{'Content-Type': 'application/json'^},
echo                 body: JSON.stringify(^{access_code: accessCode^})
echo             ^});
echo             const data = await response.json();
echo             if (data.success) ^{
echo                 localStorage.setItem('token', data.token);
echo                 window.location.href = '/dashboard';
echo             ^} else ^{
echo                 document.getElementById('message').textContent = data.error;
echo                 document.getElementById('message').classList.remove('hidden');
echo                 document.getElementById('message').classList.add('text-red-500');
echo             ^}
echo         ^});
echo     ^</script^>
echo ^</body^>
echo ^</html^>
) > web\login.html

echo Creando dashboard.html...
(
echo ^<!DOCTYPE html^>
echo ^<html lang="es"^>
echo ^<head^>
echo     ^<meta charset="UTF-8"^>
echo     ^<meta name="viewport" content="width=device-width, initial-scale=1.0"^>
echo     ^<title^>Dashboard - Sistema VeraCrypt^</title^>
echo     ^<script src="https://cdn.tailwindcss.com"^>^</script^>
echo ^</head^>
echo ^<body class="bg-gray-100"^>
echo     ^<div class="min-h-screen"^>
echo         ^<nav class="bg-blue-600 text-white p-4"^>
echo             ^<div class="container mx-auto flex justify-between items-center"^>
echo                 ^<h1 class="text-xl font-bold"^>Panel de Control VeraCrypt^</h1^>
echo                 ^<button id="logoutBtn" class="bg-red-500 px-4 py-2 rounded hover:bg-red-600"^>Cerrar Sesión^</button^>
echo             ^</div^>
echo         ^</nav^>
echo         ^<div class="container mx-auto p-4"^>
echo             ^<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6"^>
echo                 ^<div class="bg-white p-6 rounded-lg shadow"^>
echo                     ^<h2 class="text-lg font-bold mb-4"^>Estado del Sistema^</h2^>
echo                     ^<div id="status"^>Cargando...^</div^>
echo                 ^</div^>
echo                 ^<div class="bg-white p-6 rounded-lg shadow"^>
echo                     ^<h2 class="text-lg font-bold mb-4"^>Acciones^</h2^>
echo                     ^<button id="mountBtn" class="w-full bg-green-500 text-white py-2 rounded mb-2"^>Montar Contenedor^</button^>
echo                     ^<button id="dismountBtn" class="w-full bg-red-500 text-white py-2 rounded"^>Desmontar Contenedor^</button^>
echo                 ^</div^>
echo             ^</div^>
echo         ^</div^>
echo     ^</div^>
echo     ^<script^>
echo         // JavaScript básico del dashboard
echo         const token = localStorage.getItem('token');
echo         if (!token) ^{
echo             window.location.href = '/';
echo         ^}
echo         
echo         document.getElementById('logoutBtn').addEventListener('click', function() ^{
echo             localStorage.removeItem('token');
echo             window.location.href = '/';
echo         ^});
echo         
echo         // Cargar estado del sistema
echo         async function loadStatus() ^{
echo             const response = await fetch('/api/status', ^{
echo                 headers: ^{'Authorization': 'Bearer ' + token^}
echo             ^});
echo             const data = await response.json();
echo             document.getElementById('status').innerHTML = '^<pre^>' + JSON.stringify(data, null, 2) + '^</pre^>';
echo         ^}
echo         
echo         document.getElementById('mountBtn').addEventListener('click', async function() ^{
echo             const response = await fetch('/api/mount', ^{
echo                 method: 'POST',
echo                 headers: ^{
echo                     'Content-Type': 'application/json',
echo                     'Authorization': 'Bearer ' + token
echo                 ^}
echo             ^});
echo             const data = await response.json();
echo             alert(data.message || data.error);
echo             loadStatus();
echo         ^});
echo         
echo         document.getElementById('dismountBtn').addEventListener('click', async function() ^{
echo             const response = await fetch('/api/dismount', ^{
echo                 method: 'POST',
echo                 headers: ^{
echo                     'Content-Type': 'application/json',
echo                     'Authorization': 'Bearer ' + token
echo                 ^}
echo             ^});
echo             const data = await response.json();
echo             alert(data.message || data.error);
echo             loadStatus();
echo         ^});
echo         
echo         loadStatus();
echo     ^</script^>
echo ^</body^>
echo ^</html^>
) > web\dashboard.html

echo ✓ Archivos web creados exitosamente
goto :eof