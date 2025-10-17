#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
email_manager.py
================
Gestor robusto de emails con cola, reintentos y templates
"""

import smtplib
import json
import sqlite3
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, List, Any
import logging
import time
import secrets

logger = logging.getLogger(__name__)


class EmailTemplate:
    """Gestor de templates de email"""
    
    @staticmethod
    def daily_keyfile_text(keyfile: str, date_str: str) -> str:
        """Template de texto plano para keyfile diario"""
        return f"""
========================================
CÓDIGO DE ACCESO DIARIO - SISTEMA VERACRYPT
========================================

Fecha: {date_str}

Tu código de acceso para el login web:

{keyfile}

========================================
INSTRUCCIONES:
========================================

Este código es SOLO para acceder a la interfaz web.

1. Abre http://localhost:5002
2. Ingresa este código en el login
3. Accede al panel de control

IMPORTANTE:
• Este código cambia diariamente
• Es válido desde HOY ({date_str})
• NO afecta al contenedor VeraCrypt
• El contenedor usa la clave fija configurada

SEGURIDAD:
• NO compartas este código
• BORRA este email después de usarlo

========================================
Sistema Automático VeraCrypt
"""
    
    @staticmethod
    def daily_keyfile_html(keyfile: str, date_str: str) -> str:
        """Template HTML para keyfile diario"""
        return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: Arial, sans-serif; background: #f4f4f4; margin: 0; padding: 20px; }}
        .container {{ max-width: 600px; margin: 0 auto; background: white; border-radius: 10px; 
                      box-shadow: 0 2px 10px rgba(0,0,0,0.1); overflow: hidden; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                   color: white; padding: 30px; text-align: center; }}
        .content {{ padding: 30px; }}
        .key-box {{ background: #f8f9fa; border-left: 4px solid #667eea; padding: 20px; 
                    margin: 20px 0; font-family: 'Courier New', monospace; word-break: break-all;
                    font-size: 14px; color: #333; }}
        .warning {{ background: #fff3cd; border-left: 4px solid #ffc107; 
                   padding: 15px; margin: 20px 0; }}
        .info {{ background: #d1ecf1; border-left: 4px solid #17a2b8; 
                padding: 15px; margin: 20px 0; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1> CÓDIGO DE ACCESO DIARIO</h1>
            <p>{date_str}</p>
        </div>
        
        <div class="content">
            <div class="info">
                <h3>Sistema de Seguridad por Capas</h3>
                <p>Este código es <strong>SOLO para el login web</strong></p>
                <ul>
                    <li><strong>Login web:</strong> Este código (cambia diariamente)</li>
                    <li><strong>Contenedor VeraCrypt:</strong> Clave fija (no cambia)</li>
                </ul>
            </div>
            
            <h2>Tu código de acceso de hoy:</h2>
            <div class="key-box">{secrets.choice(['🔒', '🔑', '🗝️'])} {keyfile}</div>
            
            <div class="warning">
                <h3> Medidas de Seguridad:</h3>
                <ul>
                    <li>Este código es válido desde HOY</li>
                    <li>Cambia automáticamente cada día</li>
                    <li>NO lo compartas con nadie</li>
                    <li>BORRA este email después de usarlo</li>
                </ul>
            </div>

            <div class="info">
                <h3> Cómo usar:</h3>
                <ol>
                    <li>Abre <code>http://localhost:5002</code></li>
                    <li>Ingresa este código en el login</li>
                    <li>Accede al panel de control</li>
                    <li>Monta tu contenedor con normalidad</li>
                </ol>
            </div>
        </div>
    </div>
</body>
</html>
"""
    
    @staticmethod
    def security_alert_text(alert_type: str, details: Dict[str, Any]) -> str:
        """Template para alertas de seguridad"""
        return f"""
========================================
 ALERTA DE SEGURIDAD - SISTEMA VERACRYPT
========================================

Tipo de Alerta: {alert_type}
Fecha/Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

DETALLES:
{json.dumps(details, indent=2, ensure_ascii=False)}

ACCIÓN REQUERIDA:
Revisa el sistema inmediatamente.

========================================
Sistema Automático VeraCrypt
"""

    @staticmethod
    def security_alert_html(alert_type: str, details: Dict[str, Any]) -> str:
        """Template HTML para alertas de seguridad"""
        details_html = ""
        for key, value in details.items():
            details_html += f"<li><strong>{key}:</strong> {value}</li>"
        
        return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: Arial, sans-serif; background: #f4f4f4; margin: 0; padding: 20px; }}
        .container {{ max-width: 600px; margin: 0 auto; background: white; border-radius: 10px; 
                      box-shadow: 0 2px 10px rgba(0,0,0,0.1); overflow: hidden; }}
        .header {{ background: linear-gradient(135deg, #dc3545 0%, #c82333 100%); 
                   color: white; padding: 30px; text-align: center; }}
        .content {{ padding: 30px; }}
        .alert-box {{ background: #f8d7da; border-left: 4px solid #dc3545; padding: 20px; 
                     margin: 20px 0; }}
        .details {{ background: #f8f9fa; padding: 15px; border-radius: 5px; margin: 15px 0; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1> ALERTA DE SEGURIDAD</h1>
            <p>{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
        
        <div class="content">
            <div class="alert-box">
                <h2>Tipo de Alerta: {alert_type}</h2>
                <p>Se ha detectado una situación que requiere tu atención inmediata.</p>
            </div>
            
            <h3>Detalles:</h3>
            <div class="details">
                <ul>
                    {details_html}
                </ul>
            </div>
            
            <div style="background: #fff3cd; padding: 15px; border-radius: 5px;">
                <h3> Acción Requerida:</h3>
                <p>Revisa el sistema inmediatamente y toma las medidas necesarias.</p>
            </div>
        </div>
    </div>
</body>
</html>
"""


class EmailQueue:
    """Cola persistente de emails con reintentos"""
    
    def __init__(self, db_path: str = "email_queue.db"):
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """Inicializa base de datos de cola"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS email_queue (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    recipient TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    body_text TEXT,
                    body_html TEXT,
                    attachments TEXT,
                    priority INTEGER DEFAULT 5,
                    attempts INTEGER DEFAULT 0,
                    max_attempts INTEGER DEFAULT 3,
                    last_attempt TEXT,
                    last_error TEXT,
                    status TEXT DEFAULT 'pending',
                    sent_at TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_status 
                ON email_queue(status, priority)
            ''')
            
            conn.commit()
    
    def enqueue(self, recipient: str, subject: str, 
                body_text: str, body_html: Optional[str] = None,
                attachments: Optional[List[str]] = None, priority: int = 5) -> int:
        """
        Añade email a la cola
        
        Args:
            priority: 1=máxima, 10=mínima
        
        Returns:
            ID del email en cola
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO email_queue 
                    (created_at, recipient, subject, body_text, body_html, 
                     attachments, priority)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    datetime.now().isoformat(),
                    recipient,
                    subject,
                    body_text,
                    body_html,
                    json.dumps(attachments) if attachments else None,
                    priority
                ))
                
                email_id = cursor.lastrowid
                conn.commit()
                
                if email_id is None:
                    raise ValueError("No se pudo obtener el ID del email insertado")
                
                logger.info(f"Email encolado (ID: {email_id}): {subject}")
                return email_id
                
        except Exception as e:
            logger.error(f"Error encolando email: {e}")
            raise
    
    def get_pending(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Obtiene emails pendientes de envío"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT * FROM email_queue
                    WHERE status = 'pending' 
                    AND attempts < max_attempts
                    ORDER BY priority ASC, created_at ASC
                    LIMIT ?
                ''', (limit,))
                
                rows = cursor.fetchall()
                return [dict(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Error obteniendo emails pendientes: {e}")
            return []
    
    def mark_sent(self, email_id: int) -> bool:
        """Marca email como enviado"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    UPDATE email_queue
                    SET status = 'sent', sent_at = ?
                    WHERE id = ?
                ''', (datetime.now().isoformat(), email_id))
                
                conn.commit()
                return cursor.rowcount > 0
                
        except Exception as e:
            logger.error(f"Error marcando email como enviado: {e}")
            return False
    
    def mark_failed(self, email_id: int, error: str) -> bool:
        """Registra intento fallido"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    UPDATE email_queue
                    SET attempts = attempts + 1,
                        last_attempt = ?,
                        last_error = ?,
                        status = CASE 
                            WHEN attempts + 1 >= max_attempts THEN 'failed'
                            ELSE 'pending'
                        END
                    WHERE id = ?
                ''', (datetime.now().isoformat(), error, email_id))
                
                conn.commit()
                return cursor.rowcount > 0
                
        except Exception as e:
            logger.error(f"Error registrando fallo: {e}")
            return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """Obtiene estadísticas de la cola"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                stats: Dict[str, Any] = {}
                
                # Total por estado
                cursor.execute('''
                    SELECT status, COUNT(*) FROM email_queue GROUP BY status
                ''')
                for status, count in cursor.fetchall():
                    stats[f'{status}_count'] = count
                
                # Intentos fallidos recientes
                cursor.execute('''
                    SELECT COUNT(*) FROM email_queue 
                    WHERE status = 'failed' AND last_attempt > ?
                ''', ((datetime.now() - timedelta(hours=24)).isoformat(),))
                result = cursor.fetchone()
                stats['recent_failures'] = result[0] if result else 0
                
                # Email más antiguo pendiente
                cursor.execute('''
                    SELECT created_at FROM email_queue 
                    WHERE status = 'pending' 
                    ORDER BY created_at ASC LIMIT 1
                ''')
                result = cursor.fetchone()
                stats['oldest_pending'] = result[0] if result else None
                
                return stats
                
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas: {e}")
            return {}


class EmailManager:
    """Gestor robusto de envío de emails"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.queue = EmailQueue()
    
    def send_email(self, recipient: str, subject: str,
                   body_text: str, body_html: Optional[str] = None,
                   attachments: Optional[List[str]] = None,
                   retry: bool = True) -> bool:
        """
        Envía email con reintentos automáticos
        
        Args:
            retry: Si True, encola el email en caso de fallo
        """
        try:
            msg = self._build_message(recipient, subject, body_text, 
                                     body_html, attachments)
            
            return self._send_smtp(msg, retry)
            
        except Exception as e:
            logger.error(f"Error enviando email: {e}")
            
            if retry:
                self.queue.enqueue(recipient, subject, body_text, 
                                  body_html, attachments)
                logger.info("Email encolado para reintento")
            
            return False
    
    def _build_message(self, recipient: str, subject: str,
                      body_text: str, body_html: Optional[str] = None,
                      attachments: Optional[List[str]] = None) -> MIMEMultipart:
        """Construye mensaje MIME"""
        msg = MIMEMultipart('alternative')
        msg['From'] = self.config.get('from', '')
        msg['To'] = recipient
        msg['Subject'] = subject
        msg['Date'] = datetime.now().strftime('%a, %d %b %Y %H:%M:%S %z')
        
        # Adjuntar texto plano
        msg.attach(MIMEText(body_text, 'plain', 'utf-8'))
        
        # Adjuntar HTML si existe
        if body_html:
            msg.attach(MIMEText(body_html, 'html', 'utf-8'))
        
        # Adjuntar archivos
        if attachments:
            for filepath in attachments:
                self._attach_file(msg, filepath)
        
        return msg
    
    def _attach_file(self, msg: MIMEMultipart, filepath: str) -> bool:
        """Adjunta archivo al mensaje"""
        try:
            path = Path(filepath)
            
            if not path.exists():
                logger.error(f"Archivo no encontrado: {filepath}")
                return False
            
            with open(path, 'rb') as f:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(f.read())
            
            encoders.encode_base64(part)
            part.add_header(
                'Content-Disposition',
                f'attachment; filename="{path.name}"'
            )
            
            msg.attach(part)
            return True
            
        except Exception as e:
            logger.error(f"Error adjuntando archivo {filepath}: {e}")
            return False
    
    def _send_smtp(self, msg: MIMEMultipart, retry: bool = True) -> bool:
        """Envía mensaje por SMTP con reintentos"""
        max_attempts = 3 if retry else 1
        
        for attempt in range(1, max_attempts + 1):
            try:
                smtp_host = self.config.get('smtp_host', '')
                smtp_port = self.config.get('smtp_port', 587)
                username = self.config.get('username', '')
                password = self.config.get('password', '')
                
                if not all([smtp_host, username, password]):
                    logger.error("Configuración SMTP incompleta")
                    return False
                
                with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
                    server.starttls()
                    server.login(username, password)
                    server.send_message(msg)
                
                logger.info(f"Email enviado exitosamente: {msg['Subject']}")
                return True
                
            except smtplib.SMTPException as e:
                logger.warning(f"Intento {attempt}/{max_attempts} falló (SMTP): {e}")
            except Exception as e:
                logger.warning(f"Intento {attempt}/{max_attempts} falló: {e}")
            
            if attempt < max_attempts:
                time.sleep(5 * attempt)  # Backoff exponencial
            else:
                logger.error(f"Email falló después de {max_attempts} intentos")
                return False
        
        return False
    
    def process_queue(self, max_emails: int = 10) -> Dict[str, Any]:
        """
        Procesa emails en cola
        
        Returns:
            Estadísticas del procesamiento
        """
        stats: Dict[str, Any] = {'sent': 0, 'failed': 0, 'pending': 0}
        
        pending = self.queue.get_pending(max_emails)
        
        for email_data in pending:
            try:
                attachments = None
                if email_data.get('attachments'):
                    try:
                        attachments = json.loads(email_data['attachments'])
                    except json.JSONDecodeError:
                        logger.warning("Error parseando attachments")
                
                msg = self._build_message(
                    email_data['recipient'],
                    email_data['subject'],
                    email_data['body_text'],
                    email_data.get('body_html'),
                    attachments
                )
                
                if self._send_smtp(msg, retry=False):
                    if self.queue.mark_sent(email_data['id']):
                        stats['sent'] += 1
                    else:
                        stats['failed'] += 1
                else:
                    self.queue.mark_failed(
                        email_data['id'],
                        "SMTP send failed"
                    )
                    stats['failed'] += 1
                    
            except Exception as e:
                logger.error(f"Error procesando email {email_data['id']}: {e}")
                self.queue.mark_failed(email_data['id'], str(e))
                stats['failed'] += 1
        
        # Contar pendientes restantes
        remaining = self.queue.get_pending(1000)
        stats['pending'] = len(remaining)
        
        return stats
    
    def send_daily_keyfile(self, keyfile: str, recipient: Optional[str] = None) -> bool:
        """Envía email con keyfile diario"""
        date_str = datetime.now().strftime("%Y-%m-%d")
        
        recipient_addr = recipient or self.config.get('to', '')
        if not recipient_addr:
            logger.error("No se especificó destinatario para keyfile")
            return False
            
        subject = f"Keyfile de seguridad diaria - {date_str}"
        
        body_text = EmailTemplate.daily_keyfile_text(keyfile, date_str)
        body_html = EmailTemplate.daily_keyfile_html(keyfile, date_str)
        
        return self.send_email(recipient_addr, subject, body_text, body_html)
    
    def send_security_alert(self, alert_type: str, details: Dict[str, Any],
                           recipient: Optional[str] = None) -> bool:
        """Envía alerta de seguridad"""
        recipient_addr = recipient or self.config.get('to', '')
        if not recipient_addr:
            logger.error("No se especificó destinatario para alerta de seguridad")
            return False
            
        subject = f" ALERTA DE SEGURIDAD - {alert_type}"
        
        body_text = EmailTemplate.security_alert_text(alert_type, details)
        body_html = EmailTemplate.security_alert_html(alert_type, details)
        
        # Prioridad alta para alertas
        try:
            email_id = self.queue.enqueue(
                recipient_addr, subject, body_text, body_html,
                priority=1
            )
            logger.info(f"Alerta de seguridad encolada (ID: {email_id})")
        except Exception as e:
            logger.error(f"Error encolando alerta de seguridad: {e}")
        
        # Intentar envío inmediato
        return self.send_email(recipient_addr, subject, body_text, body_html, retry=False)
    
    def get_queue_statistics(self) -> Dict[str, Any]:
        """Obtiene estadísticas de la cola de emails"""
        return self.queue.get_statistics()
    
    def cleanup_old_emails(self, days: int = 30) -> int:
        """Limpia emails antiguos de la cola"""
        try:
            with sqlite3.connect(self.queue.db_path) as conn:
                cursor = conn.cursor()
                
                cutoff = (datetime.now() - timedelta(days=days)).isoformat()
                
                # Eliminar emails enviados o fallidos antiguos
                cursor.execute('''
                    DELETE FROM email_queue 
                    WHERE (status = 'sent' OR status = 'failed') 
                    AND created_at < ?
                ''', (cutoff,))
                
                deleted_count = cursor.rowcount
                conn.commit()
                
                if deleted_count > 0:
                    logger.info(f"Eliminados {deleted_count} emails antiguos")
                
                return deleted_count
                
        except Exception as e:
            logger.error(f"Error limpiando emails antiguos: {e}")
            return 0


# Función auxiliar para uso rápido
def send_quick_email(config: Dict[str, Any], recipient: str, subject: str, 
                    body_text: str, body_html: Optional[str] = None) -> bool:
    """
    Envía un email rápidamente sin usar cola
    
    Args:
        config: Configuración de email
        recipient: Destinatario
        subject: Asunto
        body_text: Cuerpo en texto plano
        body_html: Cuerpo en HTML (opcional)
    
    Returns:
        True si se envió exitosamente
    """
    manager = EmailManager(config)
    return manager.send_email(recipient, subject, body_text, body_html, retry=False)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Configuración de prueba
    config = {
        'smtp_host': 'smtp.gmail.com',
        'smtp_port': 587,
        'username': 'test@example.com',
        'password': 'test_password',
        'from': 'test@example.com',
        'to': 'recipient@example.com'
    }
    
    manager = EmailManager(config)
    
    print("Probando EmailManager...")
    print("\n1. Generando keyfile de prueba...")
    test_keyfile = "TEST_KEY_" + "A" * 40
    
    print("\n2. Encolando email...")
    try:
        email_id = manager.queue.enqueue(
            "test@example.com",
            "Test Subject",
            "Test body",
            priority=5
        )
        print(f"   Email encolado con ID: {email_id}")
    except Exception as e:
        print(f"   Error encolando email: {e}")
    
    print("\n3. Emails pendientes en cola:")
    pending = manager.queue.get_pending()
    print(f"   Total: {len(pending)}")
    
    print("\n4. Estadísticas de cola:")
    stats = manager.get_queue_statistics()
    for key, value in stats.items():
        print(f"   {key}: {value}")
    
    print("\n5. Probando template de keyfile...")
    date_str = datetime.now().strftime("%Y-%m-%d")
    text_template = EmailTemplate.daily_keyfile_text(test_keyfile, date_str)
    html_template = EmailTemplate.daily_keyfile_html(test_keyfile, date_str)
    
    print(f"   Text template length: {len(text_template)}")
    print(f"   HTML template length: {len(html_template)}")
    
    print("\n6. Probando template de alerta...")
    alert_details = {
        'event': 'Multiple failed login attempts',
        'ip_address': '192.168.1.100',
        'attempts': 5,
        'timestamp': datetime.now().isoformat()
    }
    alert_text = EmailTemplate.security_alert_text("BRUTE_FORCE_DETECTED", alert_details)
    alert_html = EmailTemplate.security_alert_html("BRUTE_FORCE_DETECTED", alert_details)
    
    print(f"   Alert text length: {len(alert_text)}")
    print(f"   Alert HTML length: {len(alert_html)}")
    
    print("\nPrueba completada")