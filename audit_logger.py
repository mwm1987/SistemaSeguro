#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit_logger.py
===============
Sistema completo de logging y auditoría con rotación automática
"""

import logging
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
import traceback


class AuditLogger:
    """Sistema de auditoría con logs rotativos y alertas"""
    
    # Constantes para tipos de eventos
    EVENT_LOGIN_SUCCESS = "LOGIN_SUCCESS"
    EVENT_LOGIN_FAILED = "LOGIN_FAILED"
    EVENT_LOGOUT = "LOGOUT"
    EVENT_MOUNT = "MOUNT_CONTAINER"
    EVENT_DISMOUNT = "DISMOUNT_CONTAINER"
    EVENT_KEY_ROTATION = "KEY_ROTATION"
    EVENT_SESSION_EXPIRED = "SESSION_EXPIRED"
    EVENT_SECURITY_ALERT = "SECURITY_ALERT"
    EVENT_CONTAINER_MODIFIED = "CONTAINER_MODIFIED"
    EVENT_SYSTEM_ERROR = "SYSTEM_ERROR"
    
    # Niveles de severidad
    SEVERITY_INFO = "INFO"
    SEVERITY_WARNING = "WARNING"
    SEVERITY_ERROR = "ERROR"
    SEVERITY_CRITICAL = "CRITICAL"
    
    def __init__(self, log_dir: str = "C:\\SistemaSeguro\\logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        self.main_logger = self._setup_main_logger()
        self.audit_logger = self._setup_audit_logger()
        self.security_logger = self._setup_security_logger()
        self.error_logger = self._setup_error_logger()
    
    def _setup_main_logger(self) -> logging.Logger:
        """Logger principal del sistema (rotación diaria)"""
        logger = logging.getLogger('veracrypt_system')
        logger.setLevel(logging.DEBUG)
        logger.handlers.clear()
        
        # Handler con rotación diaria, mantiene 30 días
        handler = TimedRotatingFileHandler(
            filename=self.log_dir / 'system.log',
            when='midnight',
            interval=1,
            backupCount=30,
            encoding='utf-8'
        )
        
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - [%(levelname)s] - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        # También output a consola
        console = logging.StreamHandler()
        console.setLevel(logging.INFO)
        console.setFormatter(formatter)
        logger.addHandler(console)
        
        return logger
    
    def _setup_audit_logger(self) -> logging.Logger:
        """Logger de auditoría (eventos de seguridad)"""
        logger = logging.getLogger('veracrypt_audit')
        logger.setLevel(logging.INFO)
        logger.handlers.clear()
        
        # Rotación por tamaño (5MB, mantiene 10 archivos)
        handler = RotatingFileHandler(
            filename=self.log_dir / 'audit.log',
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=10,
            encoding='utf-8'
        )
        
        # Formato JSON para fácil parsing
        formatter = logging.Formatter('%(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        return logger
    
    def _setup_security_logger(self) -> logging.Logger:
        """Logger específico para eventos de seguridad"""
        logger = logging.getLogger('veracrypt_security')
        logger.setLevel(logging.WARNING)
        logger.handlers.clear()
        
        handler = RotatingFileHandler(
            filename=self.log_dir / 'security.log',
            maxBytes=5 * 1024 * 1024,
            backupCount=20,
            encoding='utf-8'
        )
        
        formatter = logging.Formatter(
            '%(asctime)s - [%(levelname)s] - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        return logger
    
    def _setup_error_logger(self) -> logging.Logger:
        """Logger para errores y excepciones"""
        logger = logging.getLogger('veracrypt_errors')
        logger.setLevel(logging.ERROR)
        logger.handlers.clear()
        
        handler = RotatingFileHandler(
            filename=self.log_dir / 'errors.log',
            maxBytes=5 * 1024 * 1024,
            backupCount=10,
            encoding='utf-8'
        )
        
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - [%(levelname)s]\n%(message)s\n',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        return logger
    
    def log_event(self, event_type: str, severity: str = SEVERITY_INFO,
                  ip_address: Optional[str] = None, user: Optional[str] = None,
                  details: Optional[Dict[str, Any]] = None, 
                  alert: bool = False) -> None:
        """
        Registra un evento de auditoría
        
        Args:
            event_type: Tipo de evento (usar constantes EVENT_*)
            severity: Nivel de severidad (usar constantes SEVERITY_*)
            ip_address: IP del cliente
            user: Usuario/sesión
            details: Información adicional en formato dict
            alert: Si True, genera alerta de seguridad
        """
        try:
            audit_entry = {
                'timestamp': datetime.now().isoformat(),
                'event_type': event_type,
                'severity': severity,
                'ip_address': ip_address,
                'user': user,
                'details': details or {}
            }
            
            # Log JSON para auditoría
            self.audit_logger.info(json.dumps(audit_entry, ensure_ascii=False))
            
            # Log legible para humanos
            msg = f"{event_type}"
            if ip_address:
                msg += f" | IP: {ip_address}"
            if user:
                msg += f" | User: {user}"
            if details:
                msg += f" | {json.dumps(details, ensure_ascii=False)}"
            
            if severity == self.SEVERITY_CRITICAL:
                self.main_logger.critical(msg)
                self.security_logger.critical(msg)
            elif severity == self.SEVERITY_ERROR:
                self.main_logger.error(msg)
                self.security_logger.error(msg)
            elif severity == self.SEVERITY_WARNING:
                self.main_logger.warning(msg)
                self.security_logger.warning(msg)
            else:
                self.main_logger.info(msg)
            
            # Generar alerta si es necesario
            if alert:
                self._generate_alert(audit_entry)
                
        except Exception as e:
            self.error_logger.error(f"Error registrando evento: {e}\n{traceback.format_exc()}")
    
    def log_login_attempt(self, success: bool, ip_address: Optional[str] = None, 
                         user_agent: Optional[str] = None,
                         failure_reason: Optional[str] = None) -> None:
        """Registra intento de login"""
        event_type = self.EVENT_LOGIN_SUCCESS if success else self.EVENT_LOGIN_FAILED
        severity = self.SEVERITY_INFO if success else self.SEVERITY_WARNING
        
        details: Dict[str, Any] = {}
        if user_agent:
            details['user_agent'] = user_agent
        if not success and failure_reason:
            details['reason'] = failure_reason
        
        self.log_event(
            event_type=event_type,
            severity=severity,
            ip_address=ip_address,
            details=details,
            alert=not success
        )
    
    def log_container_operation(self, operation: str, success: bool,
                               ip_address: Optional[str] = None,
                               error: Optional[str] = None) -> None:
        """Registra operación en el contenedor (mount/dismount)"""
        event_type = self.EVENT_MOUNT if operation == 'mount' else self.EVENT_DISMOUNT
        severity = self.SEVERITY_INFO if success else self.SEVERITY_ERROR
        
        details: Dict[str, Any] = {'operation': operation, 'success': success}
        if error:
            details['error'] = error
        
        self.log_event(
            event_type=event_type,
            severity=severity,
            ip_address=ip_address,
            details=details,
            alert=not success
        )
    
    def log_key_rotation(self, success: bool, keyfile_path: Optional[str] = None,
                        error: Optional[str] = None) -> None:
        """Registra rotación de keyfile"""
        severity = self.SEVERITY_INFO if success else self.SEVERITY_ERROR
        
        details: Dict[str, Any] = {'success': success}
        if keyfile_path:
            details['keyfile'] = str(Path(keyfile_path).name)
        if error:
            details['error'] = error
        
        self.log_event(
            event_type=self.EVENT_KEY_ROTATION,
            severity=severity,
            details=details
        )
    
    def log_security_alert(self, alert_type: str, ip_address: Optional[str] = None,
                          details: Optional[Dict[str, Any]] = None) -> None:
        """Registra alerta de seguridad"""
        self.log_event(
            event_type=self.EVENT_SECURITY_ALERT,
            severity=self.SEVERITY_CRITICAL,
            ip_address=ip_address,
            details={'alert_type': alert_type, **(details or {})},
            alert=True
        )
    
    def log_container_integrity_check(self, success: bool, hash_value: str,
                                     changed: bool = False) -> None:
        """Registra verificación de integridad del contenedor"""
        severity = self.SEVERITY_CRITICAL if changed else self.SEVERITY_INFO
        
        details: Dict[str, Any] = {
            'integrity_check': success,
            'hash': hash_value[:16] + '...',
            'container_modified': changed
        }
        
        self.log_event(
            event_type=self.EVENT_CONTAINER_MODIFIED if changed else 'INTEGRITY_CHECK',
            severity=severity,
            details=details,
            alert=changed
        )
    
    def log_error(self, error: Exception, context: Optional[str] = None) -> None:
        """Registra un error/excepción"""
        error_details: Dict[str, Any] = {
            'error_type': type(error).__name__,
            'error_message': str(error),
            'traceback': traceback.format_exc()
        }
        
        if context:
            error_details['context'] = context
        
        self.error_logger.error(
            f"Context: {context}\n"
            f"Error: {type(error).__name__}: {error}\n"
            f"Traceback:\n{traceback.format_exc()}"
        )
        
        self.log_event(
            event_type=self.EVENT_SYSTEM_ERROR,
            severity=self.SEVERITY_ERROR,
            details=error_details
        )
    
    def log_maintenance(self, results: Dict[str, Any]) -> None:
        """Registra resultado de mantenimiento"""
        self.log_event(
            event_type='MAINTENANCE_COMPLETED',
            severity=self.SEVERITY_INFO,
            details={'results': results}
        )
    
    def _generate_alert(self, audit_entry: Dict[str, Any]) -> None:
        """
        Genera archivo de alerta para eventos críticos
        Estos pueden ser monitoreados por scripts externos
        """
        try:
            alerts_dir = self.log_dir / 'alerts'
            alerts_dir.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            alert_file = alerts_dir / f'alert_{timestamp}.json'
            
            with open(alert_file, 'w', encoding='utf-8') as f:
                json.dump(audit_entry, f, indent=2, ensure_ascii=False)
            
            self.security_logger.critical(
                f"ALERTA GENERADA: {alert_file.name}"
            )
            
        except Exception as e:
            self.error_logger.error(f"Error generando alerta: {e}")
    
    def get_recent_events(self, limit: int = 100) -> list:
        """Lee eventos recientes del log de auditoría"""
        try:
            audit_file = self.log_dir / 'audit.log'
            if not audit_file.exists():
                return []
            
            events = []
            with open(audit_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
            # Leer últimas N líneas
            for line in lines[-limit:]:
                try:
                    event = json.loads(line.strip())
                    events.append(event)
                except json.JSONDecodeError:
                    continue
            
            return events
            
        except Exception as e:
            self.error_logger.error(f"Error leyendo eventos: {e}")
            return []
    
    def get_statistics(self, hours: int = 24) -> Dict[str, Any]:
        """Obtiene estadísticas de eventos en las últimas N horas"""
        try:
            events = self.get_recent_events(limit=10000)
            cutoff = datetime.now().timestamp() - (hours * 3600)
            
            stats: Dict[str, Any] = {
                'total_events': 0,
                'by_type': {},
                'by_severity': {},
                'unique_ips': set(),
                'alerts': 0
            }
            
            for event in events:
                try:
                    event_time = datetime.fromisoformat(event['timestamp']).timestamp()
                    if event_time < cutoff:
                        continue
                    
                    stats['total_events'] += 1
                    
                    event_type = event.get('event_type', 'UNKNOWN')
                    stats['by_type'][event_type] = stats['by_type'].get(event_type, 0) + 1
                    
                    severity = event.get('severity', 'INFO')
                    stats['by_severity'][severity] = stats['by_severity'].get(severity, 0) + 1
                    
                    if event.get('ip_address'):
                        stats['unique_ips'].add(event['ip_address'])
                    
                    if severity == self.SEVERITY_CRITICAL:
                        stats['alerts'] += 1
                        
                except Exception:
                    continue
            
            stats['unique_ips'] = len(stats['unique_ips'])
            
            return stats
            
        except Exception as e:
            self.error_logger.error(f"Error calculando estadísticas: {e}")
            return {}
    
    def cleanup_old_logs(self, days: int = 90) -> int:
        """Elimina logs más antiguos que N días"""
        try:
            from datetime import datetime, timedelta
            cutoff = datetime.now().timestamp() - (days * 86400)
            deleted = 0
            
            for log_file in self.log_dir.rglob('*.log*'):
                if log_file.stat().st_mtime < cutoff:
                    log_file.unlink()
                    deleted += 1
                    self.main_logger.info(f"Log antiguo eliminado: {log_file.name}")
            
            # Limpiar alertas antiguas
            alerts_dir = self.log_dir / 'alerts'
            if alerts_dir.exists():
                for alert_file in alerts_dir.glob('*.json'):
                    if alert_file.stat().st_mtime < cutoff:
                        alert_file.unlink()
                        deleted += 1
            
            return deleted
            
        except Exception as e:
            self.error_logger.error(f"Error limpiando logs antiguos: {e}")
            return 0


# Instancia global
_audit_logger_instance: Optional[AuditLogger] = None

def get_audit_logger() -> AuditLogger:
    """Obtiene instancia singleton del audit logger"""
    global _audit_logger_instance
    if _audit_logger_instance is None:
        _audit_logger_instance = AuditLogger()
    return _audit_logger_instance


if __name__ == "__main__":
    # Prueba del sistema
    logger = AuditLogger()
    
    print("Probando sistema de auditoría...")
    
    logger.log_login_attempt(True, "192.168.1.100", "Mozilla/5.0")
    logger.log_login_attempt(False, "192.168.1.101", "BadBot", "Invalid keyfile")
    
    logger.log_container_operation("mount", True, "192.168.1.100")
    logger.log_key_rotation(True, "C:\\SistemaSeguro\\keys\\key_20250104.txt")
    
    logger.log_security_alert(
        "BRUTE_FORCE_DETECTED",
        "192.168.1.101",
        {'attempts': 5, 'timeframe': '5 minutes'}
    )
    
    print("\nEstadísticas (últimas 24h):")
    stats = logger.get_statistics(24)
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print("\nPrueba completada. Revisa los logs en:", logger.log_dir)