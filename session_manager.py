#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
session_manager.py
==================
Gestor de sesiones persistentes con SQLite
"""

import sqlite3
import secrets
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any
from pathlib import Path

logger = logging.getLogger(__name__)


class SessionManager:
    """Gestor de sesiones de usuario"""
    
    def __init__(self, db_path: str = "sessions.db"):
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """Inicializa base de datos de sesiones"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Tabla de sesiones
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sessions (
                    token TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    ip_address TEXT NOT NULL,
                    user_agent TEXT,
                    last_activity TEXT NOT NULL,
                    is_active INTEGER DEFAULT 1
                )
            ''')
            
            # Tabla de intentos de login
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS login_attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ip_address TEXT NOT NULL,
                    attempt_time TEXT NOT NULL,
                    success INTEGER DEFAULT 0,
                    user_agent TEXT
                )
            ''')
            
            # Índices para mejor performance
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_sessions_expires 
                ON sessions(expires_at, is_active)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_login_attempts_ip 
                ON login_attempts(ip_address, attempt_time)
            ''')
            
            conn.commit()
    
    def create_session(self, ip_address: Optional[str], user_agent: Optional[str] = None, 
                      duration_hours: int = 1) -> str:
        """Crea una nueva sesión"""
        # Si ip_address es None, usar una dirección IP por defecto
        actual_ip = ip_address or "0.0.0.0"
        
        token = secrets.token_urlsafe(32)
        now = datetime.now()
        expires_at = now + timedelta(hours=duration_hours)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO sessions 
                (token, created_at, expires_at, ip_address, user_agent, last_activity)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                token,
                now.isoformat(),
                expires_at.isoformat(),
                actual_ip,
                user_agent,
                now.isoformat()
            ))
            
            conn.commit()
        
        logger.info(f"Nueva sesión creada para IP: {actual_ip}")
        return token
    
    def validate_session(self, token: str) -> Optional[Dict[str, Any]]:
        """Valida una sesión y actualiza última actividad"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM sessions 
                WHERE token = ? AND is_active = 1 AND expires_at > ?
            ''', (token, datetime.now().isoformat()))
            
            session_row = cursor.fetchone()
            
            if session_row:
                session = dict(session_row)
                # Actualizar última actividad
                cursor.execute('''
                    UPDATE sessions 
                    SET last_activity = ? 
                    WHERE token = ?
                ''', (datetime.now().isoformat(), token))
                conn.commit()
                
                return session
        
        return None
    
    def invalidate_session(self, token: str) -> bool:
        """Invalida una sesión"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE sessions 
                SET is_active = 0 
                WHERE token = ?
            ''', (token,))
            
            conn.commit()
            
            if cursor.rowcount > 0:
                logger.info(f"Sesión invalidada: {token[:8]}...")
                return True
        
        return False
    
    def invalidate_all_sessions(self, ip_address: Optional[str] = None) -> int:
        """Invalida todas las sesiones (opcionalmente por IP)"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            if ip_address:
                cursor.execute('''
                    UPDATE sessions 
                    SET is_active = 0 
                    WHERE ip_address = ?
                ''', (ip_address,))
            else:
                cursor.execute('''
                    UPDATE sessions 
                    SET is_active = 0 
                    WHERE is_active = 1
                ''')
            
            count = cursor.rowcount
            conn.commit()
            
            if count > 0:
                logger.info(f"{count} sesiones invalidadas")
            
            return count
    
    def cleanup_expired_sessions(self) -> int:
        """Elimina sesiones expiradas"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                DELETE FROM sessions 
                WHERE expires_at <= ?
            ''', (datetime.now().isoformat(),))
            
            count = cursor.rowcount
            conn.commit()
            
            if count > 0:
                logger.info(f"{count} sesiones expiradas eliminadas")
            
            return count
    
    def log_login_attempt(self, ip_address: Optional[str], success: bool, 
                         user_agent: Optional[str] = None) -> None:
        """Registra intento de login"""
        # Si ip_address es None, usar una dirección IP por defecto
        actual_ip = ip_address or "0.0.0.0"
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO login_attempts 
                (ip_address, attempt_time, success, user_agent)
                VALUES (?, ?, ?, ?)
            ''', (
                actual_ip,
                datetime.now().isoformat(),
                1 if success else 0,
                user_agent
            ))
            
            conn.commit()
    
    def get_failed_login_attempts(self, ip_address: Optional[str], 
                                 minutes: int = 15) -> int:
        """Obtiene número de intentos fallidos recientes"""
        if not ip_address:
            return 0
            
        cutoff = datetime.now() - timedelta(minutes=minutes)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT COUNT(*) FROM login_attempts 
                WHERE ip_address = ? 
                AND attempt_time > ? 
                AND success = 0
            ''', (ip_address, cutoff.isoformat()))
            
            result = cursor.fetchone()
            return result[0] if result else 0
    
    def get_active_sessions(self) -> List[Dict[str, Any]]:
        """Obtiene sesiones activas"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM sessions 
                WHERE is_active = 1 AND expires_at > ?
                ORDER BY last_activity DESC
            ''', (datetime.now().isoformat(),))
            
            sessions = cursor.fetchall()
            return [dict(session) for session in sessions]
    
    def get_recent_access_log(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Obtiene log reciente de accesos"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT 
                    ip_address,
                    attempt_time,
                    success,
                    user_agent
                FROM login_attempts 
                ORDER BY attempt_time DESC 
                LIMIT ?
            ''', (limit,))
            
            logs = cursor.fetchall()
            return [dict(log) for log in logs]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Obtiene estadísticas de sesiones"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            stats: Dict[str, Any] = {}
            
            # Sesiones activas
            cursor.execute('''
                SELECT COUNT(*) FROM sessions 
                WHERE is_active = 1 AND expires_at > ?
            ''', (datetime.now().isoformat(),))
            result = cursor.fetchone()
            stats['active_sessions'] = result[0] if result else 0
            
            # Sesiones totales hoy
            today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            cursor.execute('''
                SELECT COUNT(*) FROM sessions 
                WHERE created_at > ?
            ''', (today.isoformat(),))
            result = cursor.fetchone()
            stats['sessions_today'] = result[0] if result else 0
            
            # Intentos de login hoy
            cursor.execute('''
                SELECT COUNT(*) FROM login_attempts 
                WHERE attempt_time > ?
            ''', (today.isoformat(),))
            result = cursor.fetchone()
            stats['login_attempts_today'] = result[0] if result else 0
            
            # Intentos fallidos hoy
            cursor.execute('''
                SELECT COUNT(*) FROM login_attempts 
                WHERE attempt_time > ? AND success = 0
            ''', (today.isoformat(),))
            result = cursor.fetchone()
            stats['failed_logins_today'] = result[0] if result else 0
            
            return stats


# Instancia global
_session_manager_instance: Optional[SessionManager] = None

def get_session_manager() -> SessionManager:
    """Obtiene instancia singleton del session manager"""
    global _session_manager_instance
    if _session_manager_instance is None:
        _session_manager_instance = SessionManager()
    return _session_manager_instance


if __name__ == "__main__":
    # Prueba del sistema
    logging.basicConfig(level=logging.INFO)
    
    print("Probando SessionManager...")
    
    sm = SessionManager("test_sessions.db")
    
    # Crear sesión de prueba
    token = sm.create_session("192.168.1.100", "Test Browser")
    print(f"✓ Sesión creada: {token[:16]}...")
    
    # Validar sesión
    session = sm.validate_session(token)
    if session:
        print("✓ Sesión validada correctamente")
    
    # Intentos de login
    sm.log_login_attempt("192.168.1.100", True)
    sm.log_login_attempt("192.168.1.100", False)
    
    attempts = sm.get_failed_login_attempts("192.168.1.100", 60)
    print(f"✓ Intentos fallidos: {attempts}")
    
    # Estadísticas
    stats = sm.get_statistics()
    print(f"✓ Estadísticas: {stats}")
    
    # Limpiar
    import os
    if os.path.exists("test_sessions.db"):
        os.remove("test_sessions.db")
    
    print("Prueba completada")