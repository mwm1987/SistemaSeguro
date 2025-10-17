#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
maintenance.py
==============
Script de mantenimiento automatizado del sistema
"""

import json
import sys
import argparse
from pathlib import Path
from datetime import datetime, timedelta
import logging

from session_manager import SessionManager
from audit_logger import get_audit_logger
from container_monitor import ContainerMonitor
from email_manager import EmailManager
from security_manager import SecurityManager

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_config():
    """Carga configuración"""
    with open('config.json', 'r', encoding='utf-8') as f:
        return json.load(f)


def cleanup_sessions():
    """Limpia sesiones expiradas"""
    logger.info("Limpiando sesiones expiradas...")
    sm = SessionManager()
    count = sm.cleanup_expired_sessions()
    logger.info(f" {count} sesiones expiradas limpiadas")
    return count


def cleanup_logs(days: int = 90):
    """Limpia logs antiguos"""
    logger.info(f"Limpiando logs más antiguos de {days} días...")
    audit = get_audit_logger()
    count = audit.cleanup_old_logs(days)
    logger.info(f"{count} archivos de log eliminados")
    return count


def cleanup_keyfiles(days: int = 30):
    """Limpia keyfiles antiguos"""
    logger.info(f"Limpiando keyfiles más antiguos de {days} días...")
    
    try:
        config = load_config()
        keys_folder = Path(config['output']['key_folder'])
        
        if not keys_folder.exists():
            logger.warning("Carpeta de keyfiles no existe")
            return 0
        
        cutoff = datetime.now() - timedelta(days=days)
        deleted = 0
        
        # Obtener todos los keyfiles
        key_files = sorted(keys_folder.glob("key_*.txt"))
        
        # Mantener siempre el más reciente
        if len(key_files) <= 1:
            logger.info("Solo hay 1 keyfile, no se elimina ninguno")
            return 0
        
        # Eliminar antiguos (excepto el más reciente)
        for keyfile in key_files[:-1]:
            file_time = datetime.fromtimestamp(keyfile.stat().st_mtime)
            
            if file_time < cutoff:
                keyfile.unlink()
                deleted += 1
                logger.info(f"Keyfile eliminado: {keyfile.name}")
        
        logger.info(f"✓ {deleted} keyfiles antiguos eliminados")
        return deleted
        
    except Exception as e:
        logger.error(f"Error limpiando keyfiles: {e}")
        return 0


def cleanup_backups(days: int = 30, keep_min: int = 3):
    """Limpia backups antiguos"""
    logger.info(f"Limpiando backups (>{days} días, mantener mín {keep_min})...")
    
    try:
        config = load_config()
        monitor = ContainerMonitor(
            config['veracrypt']['container_path'],
            config['veracrypt']['mount_letter']
        )
        
        count = monitor.cleanup_old_backups(
            backup_dir="C:\\SistemaSeguro\\backups",
            keep_days=days,
            keep_min=keep_min
        )
        
        logger.info(f"{count} backups antiguos eliminados")
        return count
        
    except Exception as e:
        logger.error(f"Error limpiando backups: {e}")
        return 0


def verify_container_integrity():
    """Verifica integridad del contenedor"""
    logger.info("Verificando integridad del contenedor...")
    
    try:
        config = load_config()
        monitor = ContainerMonitor(
            config['veracrypt']['container_path'],
            config['veracrypt']['mount_letter']
        )
        
        integrity_ok, error_msg = monitor.verify_integrity()
        
        if integrity_ok:
            logger.info(" Integridad del contenedor OK")
            return True
        else:
            logger.critical(f" ALERTA: {error_msg}")
            
            # Enviar alerta por email
            try:
                email_config = config['email'].copy()
                email_password = SecurityManager.get_credential('email_password')
                if email_password:
                    email_config['password'] = email_password
                    email_mgr = EmailManager(email_config)
                    email_mgr.send_security_alert(
                        "CONTAINER_INTEGRITY_FAILED",
                        {'error': error_msg}
                    )
                    logger.info("Alerta de seguridad enviada por email")
            except Exception as e:
                logger.error(f"No se pudo enviar alerta: {e}")
            
            return False
            
    except Exception as e:
        logger.error(f"Error verificando integridad: {e}")
        return False


def create_backup():
    """Crea backup del contenedor"""
    logger.info("Creando backup del contenedor...")
    
    try:
        config = load_config()
        monitor = ContainerMonitor(
            config['veracrypt']['container_path'],
            config['veracrypt']['mount_letter']
        )
        
        if monitor.is_mounted():
            logger.warning("Contenedor montado. Desmonta antes de hacer backup")
            return None
        
        backup_path = monitor.backup_container()
        
        if backup_path:
            logger.info(f" Backup creado: {backup_path}")
            return backup_path
        else:
            logger.error("Error creando backup")
            return None
            
    except Exception as e:
        logger.error(f"Error creando backup: {e}")
        return None


def process_email_queue():
    """Procesa cola de emails pendientes"""
    logger.info("Procesando cola de emails...")
    
    try:
        config = load_config()
        email_config = config['email'].copy()
        email_password = SecurityManager.get_credential('email_password')
        
        if not email_password:
            logger.warning("Contraseña de email no configurada")
            return {}
        
        email_config['password'] = email_password
        email_mgr = EmailManager(email_config)
        
        stats = email_mgr.process_queue(max_emails=20)
        
        logger.info(f" Emails procesados:")
        logger.info(f"  - Enviados: {stats['sent']}")
        logger.info(f"  - Fallidos: {stats['failed']}")
        logger.info(f"  - Pendientes: {stats['pending']}")
        
        return stats
        
    except Exception as e:
        logger.error(f"Error procesando cola de emails: {e}")
        return {}


def show_statistics():
    """Muestra estadísticas del sistema"""
    logger.info("Recopilando estadísticas...")
    
    try:
        sm = SessionManager()
        audit = get_audit_logger()
        config = load_config()
        monitor = ContainerMonitor(
            config['veracrypt']['container_path'],
            config['veracrypt']['mount_letter']
        )
        
        print("\n" + "=" * 70)
        print("ESTADÍSTICAS DEL SISTEMA")
        print("=" * 70)
        
        # Sesiones
        print("\n SESIONES:")
        session_stats = sm.get_statistics()
        for key, value in session_stats.items():
            print(f"  {key}: {value}")
        
        # Auditoría
        print("\n AUDITORÍA (últimas 24h):")
        audit_stats = audit.get_statistics(24)
        for key, value in audit_stats.items():
            print(f"  {key}: {value}")
        
        # Contenedor
        print("\n CONTENEDOR:")
        container_info = monitor.get_container_info()
        if container_info.get('exists'):
            print(f"  Tamaño: {container_info['size_mb']} MB")
            print(f"  Modificado: {container_info['modified']}")
            print(f"  Montado: {'Sí' if monitor.is_mounted() else 'No'}")
            
            if monitor.is_mounted():
                usage = monitor.get_drive_usage()
                if usage:
                    print(f"  Usado: {usage['used_mb']} MB de {usage['total_mb']} MB")
                    print(f"  Disponible: {usage['free_mb']} MB ({100 - usage['percent_used']:.1f}%)")
        else:
            print("   Contenedor no encontrado")
        
        # Backups
        print("\n BACKUPS:")
        backup_dir = Path("C:\\SistemaSeguro\\backups")
        if backup_dir.exists():
            backups = list(backup_dir.glob("container_backup_*.hc"))
            print(f"  Total: {len(backups)}")
            if backups:
                latest = max(backups, key=lambda x: x.stat().st_mtime)
                age = datetime.now() - datetime.fromtimestamp(latest.stat().st_mtime)
                print(f"  Más reciente: {latest.name}")
                print(f"  Antigüedad: {age.days} días")
        else:
            print("  Sin backups")
        
        # Keyfiles
        print("\n KEYFILES:")
        keys_folder = Path(config['output']['key_folder'])
        if keys_folder.exists():
            keyfiles = list(keys_folder.glob("key_*.txt"))
            print(f"  Total: {len(keyfiles)}")
            if keyfiles:
                latest = max(keyfiles, key=lambda x: x.stat().st_mtime)
                print(f"  Más reciente: {latest.name}")
        else:
            print("  Sin keyfiles")
        
        print("\n" + "=" * 70)
        
    except Exception as e:
        logger.error(f"Error mostrando estadísticas: {e}")


def full_maintenance(backup: bool = False):
    """Ejecuta mantenimiento completo"""
    logger.info("=" * 70)
    logger.info("MANTENIMIENTO COMPLETO DEL SISTEMA")
    logger.info("=" * 70)
    
    results = {}
    
    # 1. Limpiar sesiones
    results['sessions_cleaned'] = cleanup_sessions()
    
    # 2. Verificar integridad
    results['integrity_ok'] = verify_container_integrity()
    
    # 3. Procesar emails
    results['email_stats'] = process_email_queue()
    
    # 4. Limpiar logs
    results['logs_cleaned'] = cleanup_logs(days=90)
    
    # 5. Limpiar keyfiles
    results['keyfiles_cleaned'] = cleanup_keyfiles(days=30)
    
    # 6. Limpiar backups
    results['backups_cleaned'] = cleanup_backups(days=30, keep_min=3)
    
    # 7. Crear backup si se solicita
    if backup:
        results['backup_created'] = create_backup()
    
    logger.info("=" * 70)
    logger.info("MANTENIMIENTO COMPLETADO")
    logger.info("=" * 70)
    
    return results


def main():
    """Función principal"""
    parser = argparse.ArgumentParser(
        description='Script de mantenimiento del Sistema VeraCrypt'
    )
    
    parser.add_argument(
        'action',
        nargs='?',
        choices=['full', 'sessions', 'logs', 'keyfiles', 'backups', 
                'integrity', 'backup', 'email', 'stats'],
        default='full',
        help='Acción a realizar (default: full)'
    )
    
    parser.add_argument(
        '--days',
        type=int,
        default=30,
        help='Días para limpieza (default: 30)'
    )
    
    parser.add_argument(
        '--backup',
        action='store_true',
        help='Crear backup del contenedor'
    )
    
    args = parser.parse_args()
    
    print("\n" + "=" * 70)
    print("SISTEMA DE MANTENIMIENTO VERACRYPT")
    print("=" * 70)
    print()
    
    try:
        if args.action == 'full':
            full_maintenance(backup=args.backup)
        elif args.action == 'sessions':
            cleanup_sessions()
        elif args.action == 'logs':
            cleanup_logs(args.days)
        elif args.action == 'keyfiles':
            cleanup_keyfiles(args.days)
        elif args.action == 'backups':
            cleanup_backups(args.days)
        elif args.action == 'integrity':
            verify_container_integrity()
        elif args.action == 'backup':
            create_backup()
        elif args.action == 'email':
            process_email_queue()
        elif args.action == 'stats':
            show_statistics()
        
        print("\n Mantenimiento completado exitosamente\n")
        return 0
        
    except KeyboardInterrupt:
        print("\n\n Operación cancelada por el usuario\n")
        return 130
    except Exception as e:
        logger.error(f"Error durante mantenimiento: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())