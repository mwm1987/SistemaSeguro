#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
integrated_daily_rotation_simple.py
====================================
Genera keyfiles diarios SOLO para autenticación web.
NO modifica el contenedor VeraCrypt.
"""

import base64
import json
import logging
import os
import secrets
import smtplib
import sys
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Dict


def setup_logging(log_file: str) -> logging.Logger:
    """Configura logging"""
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    logger = logging.getLogger("DailyKeyRotation")
    logger.setLevel(logging.INFO)
    
    if logger.handlers:
        logger.handlers.clear()
    
    fh = logging.FileHandler(log_file, encoding='utf-8')
    fh.setLevel(logging.INFO)
    
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    
    formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    fh.setFormatter(formatter)
    ch.setFormatter(formatter)
    
    logger.addHandler(fh)
    logger.addHandler(ch)
    
    return logger


def load_config(config_path: str = "config.json") -> Dict:
    """Carga configuración"""
    with open(config_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def generate_daily_key() -> str:
    """Genera clave aleatoria de 64 bytes en Base64"""
    return base64.b64encode(secrets.token_bytes(64)).decode('utf-8')


def save_key_to_file(key: str, folder: str, logger: logging.Logger) -> str:
    """Guarda la clave en archivo"""
    key_folder = Path(folder)
    key_folder.mkdir(parents=True, exist_ok=True)
    
    date_str = datetime.now().strftime("%Y%m%d")
    filename = f"key_{date_str}.txt"
    filepath = key_folder / filename
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(key)
    
    logger.info(f" Keyfile guardado: {filepath}")
    return str(filepath)


def create_email_message(config: Dict, key: str, date_str: str) -> MIMEMultipart:
    """Construye mensaje de email"""
    email_cfg = config['email']
    
    msg = MIMEMultipart('alternative')
    msg['From'] = email_cfg['from']
    msg['To'] = email_cfg['to']
    msg['Subject'] = email_cfg['subject']
    
    text_body = f"""
========================================
CÓDIGO DE ACCESO DIARIO - SISTEMA VERACRYPT
========================================

Fecha: {date_str}

Tu código de acceso para el login web:

{key}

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

    html_body = f"""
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
            <div class="key-box">
                {key}
            </div>
            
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
    
    part1 = MIMEText(text_body, 'plain', 'utf-8')
    part2 = MIMEText(html_body, 'html', 'utf-8')
    
    msg.attach(part1)
    msg.attach(part2)
    
    return msg


def send_email(config: Dict, key: str, logger: logging.Logger) -> None:
    """Envía la clave por email"""
    email_cfg = config['email']
    
    password = os.environ.get('EMAIL_PASSWORD') or email_cfg.get('password', '')
    if not password:
        raise ValueError("No se encontró contraseña de email")
    
    date_str = datetime.now().strftime("%Y-%m-%d")
    msg = create_email_message(config, key, date_str)
    
    logger.info(f"Enviando email a {email_cfg['to']}...")
    
    with smtplib.SMTP(email_cfg['smtp_host'], email_cfg['smtp_port'], timeout=30) as server:
        server.starttls()
        server.login(email_cfg['username'], password)
        server.send_message(msg)
    
    logger.info(f" Email enviado exitosamente")


def main() -> int:
    """Función principal"""
    logger = None
    
    try:
        # Cargar configuración
        config = load_config()
        
        log_file = config['output']['log_file']
        logger = setup_logging(log_file)
        
        logger.info("=" * 70)
        logger.info("GENERACIÓN DE CÓDIGO DE ACCESO DIARIO")
        logger.info("Sistema: Solo para login web (NO afecta contenedor)")
        logger.info("=" * 70)
        
        # Generar nueva clave
        logger.info("Generando nuevo código de acceso...")
        new_key = generate_daily_key()
        logger.info(f" Código generado ({len(new_key)} caracteres)")
        
        # Guardar keyfile
        if config['output'].get('save_key_file', False):
            keys_folder = config['output']['key_folder']
            keyfile_path = save_key_to_file(new_key, keys_folder, logger)
        
        # Enviar email
        logger.info("Enviando código por email...")
        send_email(config, new_key, logger)
        
        logger.info("=" * 70)
        logger.info(" PROCESO COMPLETADO EXITOSAMENTE")
        logger.info("=" * 70)
        logger.info("")
        logger.info("IMPORTANTE:")
        logger.info("   Este código es SOLO para el login web")
        logger.info("   NO modifica el contenedor VeraCrypt")
        logger.info("   El contenedor usa la clave fija de config.json")
        logger.info("")
        
        return 0
        
    except KeyboardInterrupt:
        if logger:
            logger.warning("\n Proceso interrumpido por el usuario")
        return 130
        
    except Exception as e:
        if logger:
            logger.error("=" * 70)
            logger.error(" ERROR CRÍTICO")
            logger.error("=" * 70)
            logger.error(f"Detalles: {e}", exc_info=True)
        else:
            print(f" ERROR CRÍTICO: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())