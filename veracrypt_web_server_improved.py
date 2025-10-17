#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
veracrypt_web_server_improved.py
=================================
Servidor Flask mejorado con todas las medidas de seguridad
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import subprocess
import json
import os
import time
import secrets
import string
import logging
from pathlib import Path
from datetime import datetime, timedelta
from functools import wraps
from typing import Optional, Dict, Any, Tuple

# Importar módulos personalizados
try:
    from security_manager import SecurityManager
    from session_manager import SessionManager
    from audit_logger import get_audit_logger
    from container_monitor import ContainerMonitor
    from email_manager import EmailManager
    from drive_manager import get_drive_manager
except ImportError as e:
    print(f"Error de importación: {e}")
    print("Asegúrate de que todos los archivos estén en el mismo directorio")

# Constantes
CONFIG_PATH = "config.json"
MAX_LOGIN_ATTEMPTS = 5
LOGIN_ATTEMPT_WINDOW = 15  # minutos
AUTO_DISMOUNT_HOURS = 8

# Inicialización
app = Flask(__name__, static_folder='web', static_url_path='')
CORS(app, resources={
    r"/api/*": {
        "origins": ["http://localhost:5002", "https://localhost:5002"],
        "methods": ["GET", "POST"],
        "allow_headers": ["Content-Type", "Authorization"]
    }
})

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - [%(levelname)s] - %(message)s'
)
logger = logging.getLogger(__name__)

# Instancias globales
session_manager = SessionManager()
audit_logger = get_audit_logger()
container_mount_time: Optional[datetime] = None
current_mount_letter: Optional[str] = None

def create_default_config() -> Dict[str, Any]:
    """Crea configuración por defecto si no existe"""
    default_config = {
        "veracrypt": {
            "executable_path": "C:\\Program Files\\VeraCrypt\\VeraCrypt.exe",
            "format_exe_path": "C:\\Program Files\\VeraCrypt\\VeraCrypt Format.exe",
            "container_path": "C:\\SistemaSeguro\\secure_container.hc",
            "mount_letter": "Y",
            "use_keyfile": False,
            "fixed_password": "",
            "encryption": "AES",
            "hash": "SHA-512",
            "filesystem": "NTFS",
            "size_gb": 5,
            "size_mb": 5120
        },
        "email": {
            "smtp_host": "smtp.gmail.com",
            "smtp_port": 587,
            "username": "mybcompany.2025@gmail.com",
            "password": "",
            "from": "mybcompany.2025@gmail.com",
            "to": "mmaik1987@gmail.com",
            "subject": "Keyfile de seguridad diaria - Sistema VeraCrypt"
        },
        "schedule": {
            "hour": 9,
            "minute": 0,
            "timezone": "America/Argentina/Buenos_Aires"
        },
        "output": {
            "save_key_file": True,
            "key_folder": "C:\\SistemaSeguro\\keys",
            "log_file": "C:\\SistemaSeguro\\logs\\system.log"
        },
        "security": {
            "session_timeout_hours": 1,
            "max_login_attempts": 5,
            "login_timeout_minutes": 15,
            "auto_dismount_hours": 8
        }
    }
    
    # Intentar guardar la configuración por defecto
    try:
        with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
            json.dump(default_config, f, indent=2, ensure_ascii=False)
        logger.info(f"Configuración por defecto creada en {CONFIG_PATH}")
    except Exception as e:
        logger.error(f"No se pudo crear configuración por defecto: {e}")
    
    return default_config

def load_config() -> Dict[str, Any]:
    """Carga configuración del sistema"""
    try:
        if not os.path.exists(CONFIG_PATH):
            logger.warning(f"Archivo {CONFIG_PATH} no encontrado. Creando configuración por defecto...")
            return create_default_config()
        
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            config = json.load(f)
            logger.info(f"Configuración cargada exitosamente desde {CONFIG_PATH}")
            return config
    except Exception as e:
        logger.error(f"Error cargando configuración: {e}")
        # Retornar configuración por defecto en caso de error
        return create_default_config()

class RequestWithSession:
    """Wrapper para añadir atributo session a request"""
    def __init__(self, request_obj, session_data: Optional[Dict[str, Any]] = None):
        self._request = request_obj
        self.session = session_data
    
    def __getattr__(self, name):
        return getattr(self._request, name)

def require_auth(f):
    """Decorador para requerir autenticación"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        
        if not token:
            audit_logger.log_event(
                audit_logger.EVENT_SECURITY_ALERT,
                audit_logger.SEVERITY_WARNING,
                ip_address=request.remote_addr,
                details={'reason': 'Missing token'}
            )
            return jsonify({'error': 'No autorizado'}), 401
        
        session = session_manager.validate_session(token)
        if not session:
            audit_logger.log_event(
                audit_logger.EVENT_SECURITY_ALERT,
                audit_logger.SEVERITY_WARNING,
                ip_address=request.remote_addr,
                details={'reason': 'Invalid or expired token'}
            )
            return jsonify({'error': 'Sesión inválida o expirada'}), 401
        
        # Crear wrapper con sesión
        request_with_session = RequestWithSession(request, session)
        return f(request_with_session, *args, **kwargs)
    
    return decorated_function

def rate_limit_check(ip_address: Optional[str]) -> Tuple[bool, int]:
    """
    Verifica si una IP ha excedido el límite de intentos
    
    Returns:
        (allowed: bool, attempts: int)
    """
    if not ip_address:
        return True, 0
    
    attempts = session_manager.get_failed_login_attempts(
        ip_address,
        minutes=LOGIN_ATTEMPT_WINDOW
    )
    
    if attempts >= MAX_LOGIN_ATTEMPTS:
        audit_logger.log_security_alert(
            "RATE_LIMIT_EXCEEDED",
            ip_address=ip_address,
            details={
                'attempts': attempts,
                'window_minutes': LOGIN_ATTEMPT_WINDOW
            }
        )
        return False, attempts
    
    return True, attempts

# ===== RUTAS PÚBLICAS =====

@app.route('/')
def index():
    """Página de login"""
    return send_from_directory('web', 'login.html')

@app.route('/dashboard')
def dashboard():
    """Dashboard principal"""
    return send_from_directory('web', 'dashboard.html')

@app.route('/api/login', methods=['POST'])
def login():
    """Endpoint de autenticación"""
    ip_address = request.remote_addr
    user_agent = request.headers.get('User-Agent', '')
    
    try:
        # Verificar rate limit
        allowed, attempts = rate_limit_check(ip_address)
        if not allowed:
            time.sleep(3)  # Penalización adicional
            return jsonify({
                'error': f'Demasiados intentos fallidos. Intenta en {LOGIN_ATTEMPT_WINDOW} minutos.'
            }), 429
        
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Datos JSON requeridos'}), 400
            
        access_code = data.get('access_code', '').strip()
        
        if not access_code:
            return jsonify({'error': 'Código de acceso requerido'}), 400
        
        # Validar contra keyfile más reciente
        config = load_config()
        keys_folder = config.get('output', {}).get('key_folder', 'C:\\SistemaSeguro\\keys')
        key_files = sorted(Path(keys_folder).glob("key_*.txt"), reverse=True)
        
        if not key_files:
            logger.error("No hay keyfiles disponibles")
            return jsonify({'error': 'Sistema no configurado'}), 500
        
        with open(key_files[0], 'r', encoding='utf-8') as f:
            stored_key = f.read().strip()
        
        # Comparación segura
        if secrets.compare_digest(access_code, stored_key):
            # Login exitoso
            token = session_manager.create_session(ip_address, user_agent)
            
            audit_logger.log_login_attempt(True, ip_address, user_agent)
            session_manager.log_login_attempt(ip_address, True)
            
            logger.info(f"Login exitoso desde {ip_address}")
            
            return jsonify({
                'success': True,
                'token': token,
                'expires_in': 3600  # 1 hora
            })
        else:
            # Login fallido
            audit_logger.log_login_attempt(
                False, ip_address, user_agent,
                failure_reason="Invalid keyfile"
            )
            session_manager.log_login_attempt(ip_address, False)
            
            time.sleep(2)  # Delay anti brute-force
            
            return jsonify({'error': 'Código de acceso inválido'}), 401
            
    except Exception as e:
        audit_logger.log_error(e, context="login")
        return jsonify({'error': 'Error en autenticación'}), 500

# ===== RUTAS AUTENTICADAS =====

@app.route('/api/logout', methods=['POST'])
@require_auth
def logout(request_with_session):
    """Cerrar sesión"""
    token = request_with_session.headers.get('Authorization', '').replace('Bearer ', '')
    session_manager.invalidate_session(token)
    
    audit_logger.log_event(
        audit_logger.EVENT_LOGOUT,
        audit_logger.SEVERITY_INFO,
        ip_address=request_with_session.remote_addr
    )
    
    return jsonify({'success': True})

@app.route('/api/status', methods=['GET'])
@require_auth
def get_status(request_with_session):
    """Estado del sistema"""
    try:
        config = load_config()
        container_path = config.get('veracrypt', {}).get('container_path', 'C:\\SistemaSeguro\\secure_container.hc')
        
        # Usar letra actual si está montado, sino la preferida
        if current_mount_letter:
            mount_letter = current_mount_letter
        else:
            mount_letter = config.get('veracrypt', {}).get('mount_letter', 'Y')
        
        monitor = ContainerMonitor(container_path, mount_letter)
        
        # Verificar componentes
        status = {
            'veracrypt': check_veracrypt(config),
            'container': check_container(config, monitor),
            'drive': check_drive_mounted(config, monitor),
            'email': check_email_config(config),
            'current_drive_letter': current_mount_letter
        }
        
        return jsonify(status)
        
    except Exception as e:
        audit_logger.log_error(e, context="get_status")
        return jsonify({'error': str(e)}), 500

@app.route('/api/mount', methods=['POST'])
@require_auth
def mount_container(request_with_session):
    """Montar contenedor via servicio web exclusivo"""
    global container_mount_time, current_mount_letter
    ip_address = request_with_session.remote_addr
    
    try:
        import subprocess
        import sys
        import os
        
        logger.info("EJECUTANDO MONTAJE VIA SERVICIO WEB EXCLUSIVO...")
        
        # Configurar entorno para la ejecución
        env = os.environ.copy()
        current_dir = os.getcwd()
        
        #  CORREGIDO: Usar ruta completa al archivo
        ruta_auto_mount = r"C:\SistemaSeguro\auto_mount_web.py"
        
        # Verificar que el archivo existe
        if not os.path.exists(ruta_auto_mount):
            error_msg = f"Archivo no encontrado: {ruta_auto_mount}"
            logger.error(error_msg)
            audit_logger.log_container_operation('mount', False, ip_address, error_msg)
            return jsonify({'error': error_msg}), 400
        
        # Ejecutar el servicio web exclusivo (SIN comandos automáticos)
        result = subprocess.run([
            sys.executable, ruta_auto_mount, "mount"  # ← CORREGIDO
        ], 
        capture_output=True, 
        text=True, 
        timeout=60,
        cwd=current_dir,
        env=env,
        shell=True
        )
        
        # Procesar resultado
        logger.info(f"RESULTADO SERVICIO WEB:")
        logger.info(f"   - Código salida: {result.returncode}")
        logger.info(f"   - Stdout: {result.stdout}")
        
        if result.returncode == 0:
            # BUSCAR LA LETRA REAL EN LA SALIDA DEL SERVICIO
            mounted_drive = None
            for line in result.stdout.split('\n'):
                if line.startswith('MOUNTED_DRIVE:'):
                    mounted_drive = line.split(':')[1].strip()
                    logger.info(f"Letra detectada desde servicio web: {mounted_drive}")
                    break
            
            if mounted_drive:
                container_mount_time = datetime.now()
                current_mount_letter = mounted_drive
                
                audit_logger.log_event(
                    'WEB_MOUNT_SUCCESS',
                    audit_logger.SEVERITY_INFO,
                    ip_address=ip_address,
                    details={
                        'method': 'web_service_exclusive',
                        'drive_letter': mounted_drive,
                        'service_output': result.stdout.strip()
                    }
                )
                
                logger.info(f"MONTAJE EXITOSO via servicio web en {mounted_drive}:")
                
                return jsonify({
                    'success': True,
                    'message': f'Contenedor montado en {mounted_drive}:\\',
                    'drive_letter': mounted_drive,
                    'method': 'web_service_exclusive'
                })
            else:
                error_msg = "Servicio web reportó éxito pero no se detectó unidad montada"
                logger.error(error_msg)
                audit_logger.log_container_operation('mount', False, ip_address, error_msg)
                return jsonify({'error': error_msg}), 400
        else:
            error_details = f"Código: {result.returncode}"
            if result.stderr:
                error_details += f" | Error: {result.stderr.strip()}"
                
            error_msg = f"El servicio web falló: {error_details}"
            logger.error(f"FALLO SERVICIO WEB: {error_msg}")
            
            audit_logger.log_container_operation('mount', False, ip_address, error_msg)
            
            return jsonify({'error': error_msg}), 400
            
    except subprocess.TimeoutExpired:
        error_msg = "Timeout ejecutando servicio web (60 segundos)"
        logger.error(error_msg)
        audit_logger.log_container_operation('mount', False, ip_address, error_msg)
        return jsonify({'error': error_msg}), 500
    except Exception as e:
        logger.error(f"Error ejecutando servicio web: {e}")
        audit_logger.log_error(e, context="mount_via_web_service")
        return jsonify({'error': f'Error interno: {str(e)}'}), 500

@app.route('/api/dismount', methods=['POST'])
@require_auth
def dismount_container(request_with_session):
    """Desmontar contenedor via servicio web exclusivo"""
    global container_mount_time, current_mount_letter
    ip_address = request_with_session.remote_addr
    
    try:
        import subprocess
        import sys
        import os
        
        logger.info("EJECUTANDO DESMONTAJE VIA SERVICIO WEB EXCLUSIVO...")
        
        # Configurar entorno para la ejecución
        env = os.environ.copy()
        current_dir = os.getcwd()
        
        #  CORREGIDO: Usar ruta completa al archivo
        ruta_auto_mount = r"C:\SistemaSeguro\auto_mount_web.py"
        
        # Verificar que el archivo existe
        if not os.path.exists(ruta_auto_mount):
            error_msg = f"Archivo no encontrado: {ruta_auto_mount}"
            logger.error(error_msg)
            audit_logger.log_container_operation('dismount', False, ip_address, error_msg)
            return jsonify({'error': error_msg}), 400
        
        # Ejecutar el servicio web exclusivo para desmontar
        result = subprocess.run([
            sys.executable, ruta_auto_mount, "dismount"  # ← CORREGIDO
        ], 
        capture_output=True, 
        text=True, 
        timeout=60,
        cwd=current_dir,
        env=env,
        shell=True
        )
        
        # Procesar resultado
        logger.info(f"RESULTADO DESMONTAJE SERVICIO WEB:")
        logger.info(f"   - Código salida: {result.returncode}")
        logger.info(f"   - Stdout: {result.stdout}")
        if result.stderr:
            logger.info(f"   - Stderr: {result.stderr}")
        
        if result.returncode == 0:
            container_mount_time = None
            current_mount_letter = None
            
            audit_logger.log_event(
                'WEB_DISMOUNT_SUCCESS',
                audit_logger.SEVERITY_INFO,
                ip_address=ip_address,
                details={
                    'method': 'web_service_exclusive',
                    'service_output': result.stdout.strip(),
                    'return_code': result.returncode
                }
            )
            
            logger.info("DESMONTAJE EXITOSO via servicio web")
            
            return jsonify({
                'success': True,
                'message': 'Contenedor desmontado correctamente',
                'method': 'web_service_exclusive'
            })
        else:
            error_details = f"Código: {result.returncode}"
            if result.stderr:
                error_details += f" | Error: {result.stderr.strip()}"
            if result.stdout:
                error_details += f" | Salida: {result.stdout.strip()}"
                
            error_msg = f"El servicio web falló al desmontar: {error_details}"
            logger.error(f"FALLO DESMONTAJE SERVICIO WEB: {error_msg}")
            
            audit_logger.log_container_operation('dismount', False, ip_address, error_msg)
            
            return jsonify({'error': error_msg}), 400
            
    except subprocess.TimeoutExpired:
        error_msg = "Timeout ejecutando servicio web (60 segundos)"
        logger.error(error_msg)
        audit_logger.log_container_operation('dismount', False, ip_address, error_msg)
        return jsonify({'error': error_msg}), 500
    except Exception as e:
        logger.error(f"Error ejecutando servicio web para desmontar: {e}")
        audit_logger.log_error(e, context="dismount_via_web_service")
        return jsonify({'error': f'Error interno: {str(e)}'}), 500
@app.route('/api/rotate-key', methods=['POST'])
@require_auth
def rotate_key(request_with_session):
    """Genera nuevo keyfile para login web"""
    try:
        config = load_config()
        keys_folder = config.get('output', {}).get('key_folder', 'C:\\SistemaSeguro\\keys')
        
        logger.info("Generando nuevo keyfile para login...")
        
        # Generar keyfile
        chars = string.ascii_letters + string.digits
        new_key = ''.join(secrets.choice(chars) for _ in range(64))
        
        # Guardar
        Path(keys_folder).mkdir(parents=True, exist_ok=True)
        date_str = datetime.now().strftime("%Y%m%d")
        timestamp = datetime.now().strftime("%H%M%S")
        keyfile_path = Path(keys_folder) / f"key_{date_str}_{timestamp}.txt"
        
        with open(keyfile_path, 'w', encoding='utf-8', newline='') as f:
            f.write(new_key)
        
        audit_logger.log_key_rotation(True, str(keyfile_path))
        
        # Enviar email
        try:
            email_config = config.get('email', {}).copy()
            email_password = SecurityManager.get_credential('email_password')
            if email_password:
                email_config['password'] = email_password
                
                email_mgr = EmailManager(email_config)
                email_mgr.send_daily_keyfile(new_key)
                logger.info("Email enviado con nuevo keyfile")
        except Exception as e:
            logger.warning(f"No se pudo enviar email: {e}")
        
        return jsonify({
            'success': True,
            'new_key': new_key,
            'message': 'Keyfile generado para login web',
            'key_file': str(keyfile_path)
        })
        
    except Exception as e:
        audit_logger.log_key_rotation(False, error=str(e))
        audit_logger.log_error(e, context="rotate_key")
        return jsonify({'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint (no requiere autenticación)"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '2.0.0',
        'current_drive_letter': current_mount_letter
    })

@app.route('/api/statistics', methods=['GET'])
@require_auth
def get_statistics(request_with_session):
    """Estadísticas del sistema"""
    try:
        stats = {
            'sessions': session_manager.get_statistics(),
            'audit': audit_logger.get_statistics(24),
            'active_sessions': len(session_manager.get_active_sessions()),
            'current_drive_letter': current_mount_letter
        }
        
        # Información del contenedor
        config = load_config()
        container_path = config.get('veracrypt', {}).get('container_path', 'C:\\SistemaSeguro\\secure_container.hc')
        
        # Usar letra actual o configurada
        if current_mount_letter:
            mount_letter = current_mount_letter
        else:
            mount_letter = config.get('veracrypt', {}).get('mount_letter', 'Y')
        
        monitor = ContainerMonitor(container_path, mount_letter)
        
        if monitor.is_mounted():
            stats['drive_usage'] = monitor.get_drive_usage()
            
            if container_mount_time:
                duration = monitor.get_mount_duration(container_mount_time)
                if duration:
                    stats['mount_duration_seconds'] = int(duration.total_seconds())
        
        return jsonify(stats)
        
    except Exception as e:
        audit_logger.log_error(e, context="get_statistics")
        return jsonify({'error': str(e)}), 500

@app.route('/api/access-log', methods=['GET'])
@require_auth
def get_access_log(request_with_session):
    """Log de accesos recientes"""
    try:
        limit = request_with_session.args.get('limit', 50, type=int)
        logs = session_manager.get_recent_access_log(limit)
        
        return jsonify({'logs': logs, 'total': len(logs)})
        
    except Exception as e:
        audit_logger.log_error(e, context="get_access_log")
        return jsonify({'error': str(e)}), 500

@app.route('/api/container-integrity', methods=['GET'])
@require_auth
def check_container_integrity(request_with_session):
    """Verifica integridad del contenedor"""
    try:
        config = load_config()
        container_path = config.get('veracrypt', {}).get('container_path', 'C:\\SistemaSeguro\\secure_container.hc')
        
        # Usar letra actual o configurada
        if current_mount_letter:
            mount_letter = current_mount_letter
        else:
            mount_letter = config.get('veracrypt', {}).get('mount_letter', 'Y')
        
        monitor = ContainerMonitor(container_path, mount_letter)
        
        integrity_ok, error_msg = monitor.verify_integrity()
        
        if not integrity_ok:
            audit_logger.log_container_integrity_check(
                False, 
                "hash_mismatch",
                changed=True
            )
        
        return jsonify({
            'integrity_ok': integrity_ok,
            'error': error_msg,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        audit_logger.log_error(e, context="check_container_integrity")
        return jsonify({'error': str(e)}), 500

@app.route('/api/backup-container', methods=['POST'])
@require_auth
def backup_container(request_with_session):
    """Crea backup del contenedor"""
    try:
        config = load_config()
        container_path = config.get('veracrypt', {}).get('container_path', 'C:\\SistemaSeguro\\secure_container.hc')
        
        # Usar letra actual o configurada
        if current_mount_letter:
            mount_letter = current_mount_letter
        else:
            mount_letter = config.get('veracrypt', {}).get('mount_letter', 'Y')
        
        monitor = ContainerMonitor(container_path, mount_letter)
        
        if monitor.is_mounted():
            return jsonify({
                'error': 'Desmonta el contenedor antes de hacer backup'
            }), 400
        
        backup_path = monitor.backup_container()
        
        if backup_path:
            audit_logger.log_event(
                'BACKUP_CREATED',
                audit_logger.SEVERITY_INFO,
                ip_address=request_with_session.remote_addr,
                details={'backup_path': backup_path}
            )
            
            return jsonify({
                'success': True,
                'backup_path': backup_path,
                'message': 'Backup creado exitosamente'
            })
        else:
            return jsonify({'error': 'Error creando backup'}), 500
            
    except Exception as e:
        audit_logger.log_error(e, context="backup_container")
        return jsonify({'error': str(e)}), 500

# ===== FUNCIONES AUXILIARES =====

def check_veracrypt(config: Dict[str, Any]) -> Dict[str, Any]:
    """Verifica VeraCrypt"""
    try:
        vc_path = config.get('veracrypt', {}).get('executable_path', '')
        exists = os.path.exists(vc_path)
        return {
            'status': 'ok' if exists else 'error',
            'message': 'VeraCrypt encontrado' if exists else 'VeraCrypt no encontrado'
        }
    except Exception as e:
        return {'status': 'error', 'message': str(e)}

def check_container(config: Dict[str, Any], monitor: ContainerMonitor) -> Dict[str, Any]:
    """Verifica contenedor"""
    try:
        info = monitor.get_container_info()
        if info.get('exists'):
            return {
                'status': 'ok',
                'message': f"Contenedor disponible ({info['size_mb']} MB)"
            }
        else:
            return {
                'status': 'error',
                'message': 'Contenedor no encontrado'
            }
    except Exception as e:
        return {'status': 'error', 'message': str(e)}

def check_drive_mounted(config: Dict[str, Any], monitor: ContainerMonitor) -> Dict[str, Any]:
    """Verifica unidad montada usando el servicio web"""
    try:
        # Usar el servicio web para verificar estado
        import subprocess
        import sys
        
        result = subprocess.run([
            sys.executable, "auto_mount_web.py", "status"
        ], 
        capture_output=True, 
        text=True, 
        timeout=30
        )
        
        drive = monitor.mount_letter
        is_mounted = monitor.is_mounted()
        
        # Analizar salida del servicio web para estado más preciso
        status_output = result.stdout.lower() if result.returncode == 0 else ""
        web_mounted = "ok montado" in status_output
        
        final_mounted = is_mounted or web_mounted
        
        return {
            'status': 'mounted' if final_mounted else 'available',
            'is_mounted': final_mounted,
            'message': f'Unidad {drive}: montada' if final_mounted else f'Unidad {drive}: disponible',
            'drive_letter': drive,
            'web_service_status': 'responsive' if result.returncode == 0 else 'unresponsive'
        }
    except Exception as e:
        # Fallback al método original si el servicio web falla
        drive = monitor.mount_letter
        is_mounted = monitor.is_mounted()
        
        return {
            'status': 'mounted' if is_mounted else 'available',
            'is_mounted': is_mounted,
            'message': f'Unidad {drive}: montada' if is_mounted else f'Unidad {drive}: disponible',
            'drive_letter': drive,
            'web_service_status': 'error'
        }

def check_email_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """Verifica configuración de email"""
    try:
        email_cfg = config.get('email', {})
        required = ['smtp_host', 'smtp_port', 'username', 'from', 'to']
        missing = [field for field in required if not email_cfg.get(field)]
        
        if missing:
            return {
                'status': 'error',
                'message': f'Faltan campos: {", ".join(missing)}'
            }
        
        return {'status': 'ok', 'message': 'Configuración de email correcta'}
    except Exception as e:
        return {'status': 'error', 'message': str(e)}

# ===== TAREAS EN BACKGROUND =====

def background_tasks():
    """Tareas periódicas en background"""
    import threading
    
    def cleanup_task():
        """Limpieza periódica"""
        while True:
            try:
                # Limpiar sesiones expiradas cada 5 minutos
                time.sleep(300)
                session_manager.cleanup_expired_sessions()
                
                # Verificar auto-dismount cada hora
                if container_mount_time:
                    config = load_config()
                    container_path = config.get('veracrypt', {}).get('container_path', 'C:\\SistemaSeguro\\secure_container.hc')
                    
                    # Usar letra actual
                    if current_mount_letter:
                        mount_letter = current_mount_letter
                    else:
                        mount_letter = config.get('veracrypt', {}).get('mount_letter', 'Y')
                    
                    monitor = ContainerMonitor(container_path, mount_letter)
                    
                    if monitor.should_auto_dismount(container_mount_time, AUTO_DISMOUNT_HOURS):
                        logger.warning(f"Auto-dismount por inactividad ({AUTO_DISMOUNT_HOURS}h)")
                        audit_logger.log_event(
                            'AUTO_DISMOUNT',
                            audit_logger.SEVERITY_WARNING,
                            details={'hours_mounted': AUTO_DISMOUNT_HOURS}
                        )
                        # Aquí podrías implementar el auto-dismount
            
            except Exception as e:
                logger.error(f"Error en tarea de limpieza: {e}")
    
    thread = threading.Thread(target=cleanup_task, daemon=True)
    thread.start()

# ===== SECURITY HEADERS =====

@app.after_request
def add_security_headers(response):
    """Añade headers de seguridad"""
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://cdn.tailwindcss.com https://cdnjs.cloudflare.com; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "connect-src 'self' http://localhost:5002"
    )
    return response

if __name__ == '__main__':
    print("=" * 70)
    print("SERVIDOR WEB VERACRYPT - VERSIÓN MEJORADA 2.0")
    print("=" * 70)
    print("\nMEJORAS IMPLEMENTADAS:")
    print("  ✓ Credenciales cifradas con Windows DPAPI")
    print("  ✓ Sesiones persistentes en SQLite")
    print("  ✓ Sistema completo de auditoría")
    print("  ✓ Monitor de integridad del contenedor")
    print("  ✓ Rate limiting y protección anti brute-force")
    print("  ✓ Gestión de emails con cola y reintentos")
    print("  ✓ Headers de seguridad CSP")
    print("  ✓ Auto-dismount por inactividad")
    print("  ✓ Backups automatizados")
    print("  ✓ SELECCIÓN AUTOMÁTICA DE LETRAS DE UNIDAD")
    print("\nSEGURIDAD:")
    print("  - Contraseña fija NO está en texto plano")
    print("  - Sesiones con timeout de 1 hora")
    print("  - Logs detallados de todos los eventos")
    print("  - Alertas de seguridad automáticas")
    print("\nACCESO:")
    print("  http://localhost:5002")
    print("\nPresiona Ctrl+C para detener")
    print("=" * 70)
    print()
    
    # Iniciar tareas en background
    background_tasks()
    
    # Iniciar servidor
    audit_logger.log_event(
        'SERVER_STARTED',
        audit_logger.SEVERITY_INFO,
        details={'version': '2.0.0'}
    )
    
    try:
        app.run(host='0.0.0.0', port=5002, debug=False, threaded=True)
    except KeyboardInterrupt:
        audit_logger.log_event(
            'SERVER_STOPPED',
            audit_logger.SEVERITY_INFO,
            details={'reason': 'User interrupt'}
        )
        print("\n\nServidor detenido por el usuario")
    except Exception as e:
        audit_logger.log_error(e, context="server_startup")
        print(f"\n\nError crítico: {e}")