# Sistema VeraCrypt - Versión 2.0

Sistema completo de gestión de contenedores VeraCrypt con interfaz web, seguridad mejorada, auditoría completa y monitoreo de integridad.

## 🆕 Novedades en Versión 2.0

### Seguridad Crítica
- ✅ **Credenciales Cifradas**: Windows DPAPI para contraseñas
- ✅ **Sesiones Persistentes**: SQLite con gestión de expiración
- ✅ **Rate Limiting**: Protección anti brute-force (5 intentos/15min)
- ✅ **Headers de Seguridad**: CSP, X-Frame-Options, HSTS
- ✅ **Comparación Segura**: Protección contra timing attacks

### Sistema de Auditoría
- ✅ **Logs Rotativos**: Por tamaño y fecha
- ✅ **4 Tipos de Logs**: System, Audit, Security, Errors
- ✅ **Alertas Automáticas**: Archivos JSON para eventos críticos
- ✅ **Registro Completo**: IP, timestamp, usuario, detalles

### Monitoreo del Contenedor
- ✅ **Verificación de Integridad**: SHA-256 checksum
- ✅ **Auto-Dismount**: Por inactividad (8h configurables)
- ✅ **Uso de Espacio**: Monitoreo en tiempo real
- ✅ **Duración de Montaje**: Tracking de tiempo montado

### Backups y Recuperación
- ✅ **Backups Manuales**: Desde interfaz web
- ✅ **Limpieza Automática**: Mantiene últimos 30 días (mínimo 3)
- ✅ **Verificación Post-Backup**: Checksum de integridad
- ✅ **Programación Automática**: Via Task Scheduler

### Gestión de Emails
- ✅ **Cola Persistente**: SQLite con reintentos
- ✅ **Backoff Exponencial**: 3 intentos con delays
- ✅ **Templates HTML**: Emails profesionales
- ✅ **Alertas de Seguridad**: Notificaciones automáticas

---

## 📋 Tabla de Contenidos

1. [Requisitos](#requisitos)
2. [Instalación](#instalación)
3. [Configuración](#configuración)
4. [Uso](#uso)
5. [Arquitectura](#arquitectura)
6. [Seguridad](#seguridad)
7. [Mantenimiento](#mantenimiento)
8. [Troubleshooting](#troubleshooting)

---

## 🔧 Requisitos

### Software Obligatorio
- **Windows Server** (2016/2019/2022) o Windows 10/11
- **Python 3.8+** (https://www.python.org/downloads/)
- **VeraCrypt** (https://www.veracrypt.fr/)

### Dependencias Python
```bash
pip install Flask==2.3.0
pip install Flask-CORS==4.0.0
pip install pywin32==306
```

### Opcional
- **NSSM** (https://nssm.cc/) - Para ejecutar como servicio Windows
- **Certificado SSL** - Para HTTPS (self-signed o Let's Encrypt)

---

## 📦 Instalación

### Instalación Automática (Recomendada)

```batch
# 1. Ejecutar instalador como Administrador
.\install_improved.bat

# 2. Seguir las instrucciones en pantalla
# El instalador configura:
#   - Dependencias Python
#   - Estructura de carpetas
#   - Credenciales cifradas (interactivo)
```

### Instalación Manual

```batch
# 1. Instalar Python y dependencias
python -m pip install Flask Flask-CORS pywin32

# 2. Crear estructura de carpetas
mkdir C:\SistemaSeguro\keys
mkdir C:\SistemaSeguro\logs
mkdir C:\SistemaSeguro\backups
mkdir C:\SistemaSeguro\database

# 3. Configurar credenciales
python setup_secure_credentials.py

# 4. Crear contenedor VeraCrypt
.\create_container.bat
```

---

## ⚙️ Configuración

### 1. Configuración Segura de Credenciales

**IMPORTANTE**: Las contraseñas NO deben estar en `config.json` en texto plano.

```bash
# Ejecutar script de configuración segura
python setup_secure_credentials.py
```

Este script:
1. Lee contraseñas de forma segura (sin echo)
2. Las cifra usando Windows DPAPI
3. Las guarda en `secure_config.encrypted`
4. Limpia `config.json` de texto plano

### 2. Archivo config.json

```json
{
  "email": {
    "smtp_host": "smtp.gmail.com",
    "smtp_port": 587,
    "username": "tu_email@gmail.com",
    "password": "",  // DEBE ESTAR VACÍO
    "from": "tu_email@gmail.com",
    "to": "destinatario@gmail.com",
    "subject": "Keyfile de seguridad diaria"
  },
  "veracrypt": {
    "executable_path": "C:\\Program Files\\VeraCrypt\\VeraCrypt.exe",
    "container_path": "C:\\SistemaSeguro\\secure_container.hc",
    "mount_letter": "Y",
    "fixed_password": "",  // DEBE ESTAR VACÍO
    "encryption": "AES",
    "hash": "SHA-512",
    "filesystem": "NTFS"
  },
  "output": {
    "save_key_file": true,
    "key_folder": "C:\\SistemaSeguro\\keys",
    "log_file": "C:\\SistemaSeguro\\logs\\system.log"
  }
}
```

### 3. Variables de Entorno (Alternativa)

```powershell
# PowerShell como Administrador
[System.Environment]::SetEnvironmentVariable('EMAIL_PASSWORD', 'tu_password', 'Machine')
[System.Environment]::SetEnvironmentVariable('VERACRYPT_PASSWORD', 'tu_password', 'Machine')
```

---

## 🚀 Uso

### Inicio Manual

```batch
# Iniciar servidor web
python veracrypt_web_server_improved.py

# O usar el script batch
.\start_web_server_improved.bat
```

### Instalación como Servicio Windows

```batch
# Como Administrador
.\install_service.bat

# Comandos del servicio
net start VeraCryptWebServer
net stop VeraCryptWebServer
sc query VeraCryptWebServer
```

### Acceso Web

1. Abrir navegador: `http://localhost:5002`
2. Ingresar keyfile del día (recibido por email)
3. Acceder al panel de control

### Operaciones Principales

#### Generar Keyfile Diario
```batch
python integrated_daily_rotation.py
```

#### Montar Contenedor
- Desde la interfaz web: Botón "Montar Contenedor"
- Desde línea de comandos: `.\mount.bat`

#### Desmontar Contenedor
- Desde la interfaz web: Botón "Desmontar Contenedor"
- Desde línea de comandos: `.\dismount.bat`

---

## 🏗️ Arquitectura

### Componentes Principales

```
Sistema VeraCrypt v2.0
│
├── security_manager.py         # Gestión de credenciales (DPAPI)
├── session_manager.py          # Sesiones persistentes (SQLite)
├── audit_logger.py             # Sistema de auditoría
├── container_monitor.py        # Monitor de integridad
├── email_manager.py            # Gestión de emails
├── veracrypt_web_server_improved.py  # Servidor Flask
│
├── web/
│   ├── login.html              # Página de login
│   └── dashboard.html          # Panel de control
│
└── C:\SistemaSeguro\
    ├── keys/                   # Keyfiles diarios
    ├── logs/                   # Logs del sistema
    │   ├── system.log
    │   ├── audit.log
    │   ├── security.log
    │   ├── errors.log
    │   └── alerts/             # Alertas JSON
    ├── backups/                # Backups del contenedor
    ├── database/               # SQLite databases
    │   ├── sessions.db
    │   └── email_queue.db
    └── secure_config.encrypted # Credenciales cifradas
```

### Flujo de Autenticación

```
1. Usuario recibe keyfile por email
2. Ingresa keyfile en http://localhost:5002
3. Sistema valida contra keyfile más reciente
4. Si válido: genera token JWT
5. Token almacenado en SQLite con expiración 1h
6. Todas las peticiones posteriores requieren token
```

### Dos Capas de Seguridad

**Capa 1: Login Web**
- Keyfile rotatorio diario (64 bytes Base64)
- Cambia automáticamente cada día
- Almacenado en `C:\SistemaSeguro\keys\`

**Capa 2: Contenedor VeraCrypt**
- Contraseña fija (no cambia)
- Cifrada con Windows DPAPI
- Almacenada en `secure_config.encrypted`

---

## 🔒 Seguridad

### Credenciales Cifradas

**Windows DPAPI (Data Protection API)**
- Las credenciales solo pueden ser descifradas por:
  - El mismo usuario Windows
  - En la misma máquina
- Si copias `secure_config.encrypted` a otra máquina: NO funciona
- Si otro usuario intenta leerlo: NO funciona

### Sesiones

- **Timeout**: 1 hora por defecto
- **Storage**: SQLite cifrado en filesystem
- **Token**: 32 bytes URL-safe
- **Renovación**: Automática con cada petición válida

### Rate Limiting

```python
MAX_LOGIN_ATTEMPTS = 5       # Intentos permitidos
LOGIN_ATTEMPT_WINDOW = 15    # Minutos
```

Después de 5 intentos fallidos en 15 minutos:
- IP bloqueada temporalmente
- Alerta de seguridad generada
- Evento registrado en audit.log

### Headers de Seguridad

```http
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Strict-Transport-Security: max-age=31536000
Content-Security-Policy: default-src 'self'; ...
```

### Auditoría

Todos los eventos son registrados:
- Login exitoso/fallido
- Mount/dismount del contenedor
- Rotación de keyfiles
- Cambios en integridad
- Errores del sistema

**Ubicación logs**: `C:\SistemaSeguro\logs\`

---

## 🔧 Mantenimiento

### Script de Mantenimiento Automático

```bash
# Mantenimiento completo
python maintenance.py full

# Mantenimiento con backup
python maintenance.py full --backup

# Operaciones específicas
python maintenance.py sessions      # Limpiar sesiones expiradas
python maintenance.py logs          # Limpiar logs antiguos
python maintenance.py keyfiles      # Limpiar keyfiles antiguos
python maintenance.py backups       # Limpiar backups antiguos
python maintenance.py integrity     # Verificar integridad
python maintenance.py backup        # Crear backup
python maintenance.py email         # Procesar cola de emails
python maintenance.py stats         # Mostrar estadísticas
```

### Programar Mantenimiento (Task Scheduler)

```xml
Tarea: Mantenimiento Semanal VeraCrypt
Ejecutar: python maintenance.py full --backup
Frecuencia: Semanal (Domingo 2:00 AM)
Usuario: SYSTEM
Privilegios: Ejecutar con privilegios más altos
```

### Tareas Automáticas

**Cada 5 minutos** (en background):
- Limpiar sesiones expiradas

**Cada hora** (en background):
- Verificar auto-dismount por inactividad

**Manual/Programado**:
- Backups del contenedor
- Limpieza de logs antiguos
- Limpieza de keyfiles antiguos
- Verificación de integridad

### Backups

```python
# Crear backup manualmente
python maintenance.py backup

# Desde interfaz web
# Panel → Botón "Crear Backup"

# Configuración de retención
KEEP_DAYS = 30      # Días de retención
KEEP_MIN = 3        # Backups mínimos a mantener
```

---

## 🩺 Troubleshooting

### Problema: "No se puede leer contraseña"

**Causa**: Credenciales no configuradas o cifradas por otro usuario

**Solución**:
```bash
python setup_secure_credentials.py
```

### Problema: "Token inválido o expirado"

**Causa**: Sesión expirada después de 1 hora

**Solución**: Hacer login nuevamente con keyfile del día

### Problema: "Demasiados intentos fallidos"

**Causa**: 5+ intentos de login fallidos en 15 minutos

**Solución**:
1. Esperar 15 minutos
2. Verificar que estás usando el keyfile correcto
3. Revisar `security.log` para detalles

### Problema: "Contenedor modificado externamente"

**Causa**: El hash SHA-256 del contenedor cambió

**Solución**:
1. **NO IGNORAR ESTA ALERTA**
2. Verificar si fue modificación legítima
3. Si es legítima: regenerar baseline
   ```bash
   python -c "from container_monitor import ContainerMonitor; m = ContainerMonitor('C:\\SistemaSeguro\\secure_container.hc'); m.save_baseline_hash()"
   ```
4. Si es sospechosa: restaurar desde backup

### Problema: "Email no se envía"

**Causa**: Contraseña incorrecta o Gmail bloqueando

**Solución Gmail**:
1. Habilitar autenticación de 2 factores
2. Generar App Password: https://myaccount.google.com/apppasswords
3. Usar App Password en lugar de contraseña normal
4. Reconfigurar:
   ```bash
   python setup_secure_credentials.py
   ```

### Problema: "Servicio no inicia"

**Causa**: Múltiples posibles

**Solución**:
```batch
# Ver logs del servicio
type C:\SistemaSeguro\logs\service\service_error.log

# Ver estado
sc query VeraCryptWebServer

# Reiniciar servicio
net stop VeraCryptWebServer
net start VeraCryptWebServer

# Verificar permisos
# El servicio debe ejecutarse como SYSTEM o usuario con permisos
```

### Logs para Diagnóstico

```bash
# Logs principales
C:\SistemaSeguro\logs\system.log      # Log general
C:\SistemaSeguro\logs\audit.log       # Auditoría (JSON)
C:\SistemaSeguro\logs\security.log    # Eventos de seguridad
C:\SistemaSeguro\logs\errors.log      # Errores y excepciones

# Logs de servicio (si instalado)
C:\SistemaSeguro\logs\service\service_output.log
C:\SistemaSeguro\logs\service\service_error.log
```

---

## 📊 API Endpoints

### Públicos (sin autenticación)

```http
GET  /                    # Página de login
GET  /api/health          # Health check
POST /api/login           # Autenticación
```

### Protegidos (requieren token)

```http
GET  /dashboard                    # Panel de control
POST /api/logout                   # Cerrar sesión
GET  /api/status                   # Estado del sistema
POST /api/mount                    # Montar contenedor
POST /api/dismount                 # Desmontar contenedor
POST /api/rotate-key               # Generar nuevo keyfile
GET  /api/statistics               # Estadísticas
GET  /api/access-log               # Log de accesos
GET  /api/container-integrity      # Verificar integridad
POST /api/backup-container         # Crear backup
```

---

## 📝 Licencia y Soporte

Este sistema es de uso interno. Para soporte:
1. Revisar logs en `C:\SistemaSeguro\logs\`
2. Ejecutar `python maintenance.py stats` para diagnóstico
3. Consultar esta documentación

---

## ✅ Checklist de Implementación

- [ ] Python 3.8+ instalado
- [ ] VeraCrypt instalado
- [ ] Dependencias Python instaladas
- [ ] Estructura de carpetas creada
- [ ] Credenciales configuradas con `setup_secure_credentials.py`
- [ ] Contenedor VeraCrypt creado
- [ ] Baseline de integridad guardada
- [ ] Primer keyfile generado
- [ ] Servidor web probado manualmente
- [ ] (Opcional) Servicio Windows instalado
- [ ] (Opcional) Mantenimiento programado en Task Scheduler
- [ ] (Opcional) Backup inicial creado

---

## 🔄 Actualizaciones

**Versión 2.0 (Actual)**
- Credenciales cifradas con DPAPI
- Sesiones persistentes
- Auditoría completa
- Monitor de integridad
- Backups automáticos
- Rate limiting
- Headers de seguridad

**Versión 1.0**
- Sistema básico
- Credenciales en texto plano
- Sesiones en memoria
- Logs básicos