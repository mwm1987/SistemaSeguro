#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
clean_credentials.py
====================
Script para gestionar y limpiar credenciales almacenadas de forma segura
"""

import os
import sys
import json
import getpass
from pathlib import Path
import logging

try:
    from security_manager import SecurityManager
except ImportError as e:
    print(f"Error: No se puede importar security_manager.py: {e}")
    sys.exit(1)


def setup_logging():
    """Configura el sistema de logging"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('clean_credentials.log', encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)


def print_header():
    """Imprime el encabezado del programa"""
    print("\n" + "=" * 70)
    print("GESTIÓN DE CREDENCIALES - LIMPIEZA SEGURA")
    print("=" * 70)
    print()


def list_stored_credentials():
    """Lista las credenciales almacenadas"""
    logger = logging.getLogger(__name__)
    
    print("\n CREDENCIALES ALMACENADAS")
    print("-" * 40)
    
    try:
        # Verificar archivo cifrado
        encrypted_file = Path("secure_config.encrypted")
        if not encrypted_file.exists():
            print(" No existe archivo de credenciales cifradas")
            return {}
        
        # Cargar credenciales
        credentials = SecurityManager.load_secure_config()
        
        if not credentials:
            print("  No hay credenciales almacenadas")
            return {}
        
        print(f" Se encontraron {len(credentials)} credenciales:")
        print()
        
        for i, (key, value) in enumerate(credentials.items(), 1):
            masked_value = value[:4] + "***" + value[-4:] if len(value) > 8 else "***"
            print(f"  {i}. {key}: {masked_value} ({len(value)} caracteres)")
        
        print()
        return credentials
        
    except Exception as e:
        logger.error(f"Error listando credenciales: {e}")
        print(f" Error al leer credenciales: {e}")
        return {}


def delete_specific_credential(credentials):
    """Elimina una credencial específica"""
    logger = logging.getLogger(__name__)
    
    if not credentials:
        print(" No hay credenciales para eliminar")
        return False
    
    print("\n  ELIMINAR CREDENCIAL ESPECÍFICA")
    print("-" * 40)
    
    # Mostrar opciones
    cred_list = list(credentials.keys())
    for i, key in enumerate(cred_list, 1):
        print(f"  {i}. {key}")
    
    print(f"  {len(cred_list) + 1}. Cancelar")
    
    try:
        choice = input(f"\nSelecciona credencial a eliminar (1-{len(cred_list) + 1}): ").strip()
        
        if not choice.isdigit():
            print(" Opción inválida")
            return False
        
        choice_num = int(choice)
        
        if choice_num == len(cred_list) + 1:
            print("Operación cancelada")
            return False
        
        if 1 <= choice_num <= len(cred_list):
            cred_to_delete = cred_list[choice_num - 1]
            
            # Confirmación
            confirm = input(f"¿Estás SEGURO de eliminar '{cred_to_delete}'? (escribe 'ELIMINAR' para confirmar): ").strip()
            
            if confirm.upper() == "ELIMINAR":
                # Crear nuevo diccionario sin la credencial
                new_credentials = {k: v for k, v in credentials.items() if k != cred_to_delete}
                
                # Guardar configuración actualizada
                SecurityManager.save_secure_config(new_credentials)
                
                logger.info(f"Credencial eliminada: {cred_to_delete}")
                print(f" Credencial '{cred_to_delete}' eliminada exitosamente")
                return True
            else:
                print(" Confirmación incorrecta - Operación cancelada")
                return False
        else:
            print(" Opción inválida")
            return False
            
    except Exception as e:
        logger.error(f"Error eliminando credencial: {e}")
        print(f" Error al eliminar credencial: {e}")
        return False


def delete_all_credentials():
    """Elimina todas las credenciales"""
    logger = logging.getLogger(__name__)
    
    print("\n ELIMINAR TODAS LAS CREDENCIALES")
    print("-" * 40)
    print("  ADVERTENCIA: Esta acción es IRREVERSIBLE")
    print("    Se eliminarán TODAS las credenciales almacenadas")
    print()
    
    # Confirmación múltiple
    confirm1 = input("¿Estás ABSOLUTAMENTE SEGURO? (escribe 'ELIMINAR TODO'): ").strip()
    
    if confirm1.upper() != "ELIMINAR TODO":
        print(" Confirmación incorrecta - Operación cancelada")
        return False
    
    confirm2 = input("Última oportunidad. Escribe 'CONFIRMO' para proceder: ").strip()
    
    if confirm2.upper() != "CONFIRMO":
        print(" Confirmación incorrecta - Operación cancelada")
        return False
    
    try:
        # Eliminar archivo de credenciales
        encrypted_file = Path("secure_config.encrypted")
        
        if encrypted_file.exists():
            # Hacer backup por seguridad
            backup_file = Path("secure_config.encrypted.backup")
            if backup_file.exists():
                backup_file.unlink()
            encrypted_file.rename(backup_file)
            
            logger.info("Todas las credenciales eliminadas - Backup creado")
            print(" Todas las credenciales eliminadas exitosamente")
            print(f"Backup creado: {backup_file.name}")
            return True
        else:
            print("ℹ  No hay credenciales para eliminar")
            return False
            
    except Exception as e:
        logger.error(f"Error eliminando todas las credenciales: {e}")
        print(f" Error al eliminar credenciales: {e}")
        return False


def restore_from_backup():
    """Restaura credenciales desde backup"""
    logger = logging.getLogger(__name__)
    
    print("\n RESTAURAR DESDE BACKUP")
    print("-" * 40)
    
    backup_file = Path("secure_config.encrypted.backup")
    
    if not backup_file.exists():
        print(" No existe archivo de backup")
        return False
    
    try:
        # Verificar backup
        with open(backup_file, 'r', encoding='utf-8') as f:
            backup_data = json.load(f)
        
        print(f" Backup encontrado con {len(backup_data)} credenciales")
        print("Contenido del backup:")
        
        for key in backup_data.keys():
            print(f"  • {key}")
        
        # Confirmar restauración
        confirm = input("\n¿Restaurar este backup? (s/N): ").strip().lower()
        
        if confirm in ['s', 'si', 'sí', 'y', 'yes']:
            backup_file.rename("secure_config.encrypted")
            logger.info("Credenciales restauradas desde backup")
            print(" Credenciales restauradas exitosamente")
            return True
        else:
            print(" Restauración cancelada")
            return False
            
    except Exception as e:
        logger.error(f"Error restaurando backup: {e}")
        print(f" Error al restaurar backup: {e}")
        return False


def check_config_json():
    """Verifica si config.json contiene contraseñas en texto plano"""
    logger = logging.getLogger(__name__)
    
    print("\n REVISANDO CONFIG.JSON")
    print("-" * 40)
    
    config_file = Path("config.json")
    
    if not config_file.exists():
        print(" config.json no encontrado")
        return
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        issues_found = False
        
        # Verificar contraseña de VeraCrypt
        vc_password = config.get('veracrypt', {}).get('fixed_password', '')
        if vc_password:
            print(" CONTRASEÑA EN TEXTO PLANO ENCONTRADA:")
            print(f"   veracrypt.fixed_password: {vc_password[:4]}***{vc_password[-4:] if len(vc_password) > 8 else ''}")
            issues_found = True
        
        # Verificar contraseña de email
        email_password = config.get('email', {}).get('password', '')
        if email_password:
            print(" CONTRASEÑA EN TEXTO PLANO ENCONTRADA:")
            print(f"   email.password: {email_password[:4]}***{email_password[-4:] if len(email_password) > 8 else ''}")
            issues_found = True
        
        if not issues_found:
            print(" config.json está limpio (sin contraseñas en texto plano)")
        else:
            print("\n RECOMENDACIÓN: Ejecuta 'setup_secure_credentials.py' para mover")
            print("   estas contraseñas al almacenamiento seguro")
            
    except Exception as e:
        logger.error(f"Error revisando config.json: {e}")
        print(f" Error al revisar config.json: {e}")


def clean_config_json():
    """Limpia contraseñas de config.json"""
    logger = logging.getLogger(__name__)
    
    print("\n LIMPIAR CONFIG.JSON")
    print("-" * 40)
    
    config_file = Path("config.json")
    
    if not config_file.exists():
        print(" config.json no encontrado")
        return False
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        modified = False
        
        # Crear backup
        backup_file = Path("config.json.backup")
        with open(backup_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        # Limpiar contraseña de VeraCrypt
        if 'veracrypt' in config and 'fixed_password' in config['veracrypt']:
            if config['veracrypt']['fixed_password']:
                config['veracrypt']['fixed_password'] = ""
                modified = True
                print(" Contraseña de VeraCrypt removida")
        
        # Limpiar contraseña de email
        if 'email' in config and 'password' in config['email']:
            if config['email']['password']:
                config['email']['password'] = ""
                modified = True
                print(" Contraseña de email removida")
        
        if modified:
            # Guardar config limpio
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            logger.info("config.json limpiado - contraseñas removidas")
            print(" config.json limpiado exitosamente")
            print(f" Backup creado: {backup_file.name}")
        else:
            print("ℹ  config.json ya estaba limpio")
            backup_file.unlink()  # Eliminar backup innecesario
        
        return modified
        
    except Exception as e:
        logger.error(f"Error limpiando config.json: {e}")
        print(f" Error al limpiar config.json: {e}")
        return False


def show_menu():
    """Muestra el menú principal"""
    print("\nOPCIONES DISPONIBLES:")
    print("=" * 40)
    print("1.  Listar credenciales almacenadas")
    print("2.   Eliminar credencial específica")
    print("3.  Eliminar TODAS las credenciales")
    print("4.  Restaurar desde backup")
    print("5.  Revisar config.json")
    print("6.  Limpiar config.json")
    print("7.  Salir")
    print()


def main():
    """Función principal"""
    logger = setup_logging()
    
    try:
        print_header()
        
        while True:
            show_menu()
            
            choice = input("Selecciona una opción (1-7): ").strip()
            
            if choice == "1":
                list_stored_credentials()
                
            elif choice == "2":
                credentials = list_stored_credentials()
                delete_specific_credential(credentials)
                
            elif choice == "3":
                delete_all_credentials()
                
            elif choice == "4":
                restore_from_backup()
                
            elif choice == "5":
                check_config_json()
                
            elif choice == "6":
                clean_config_json()
                
            elif choice == "7":
                print("\n¡Hasta luego! ")
                break
                
            else:
                print(" Opción inválida. Intenta de nuevo.")
            
            input("\nPresiona Enter para continuar...")
            
    except KeyboardInterrupt:
        print("\n\nOperación cancelada por el usuario")
        return 130
    except Exception as e:
        logger.error(f"Error crítico: {e}")
        print(f"\n ERROR CRÍTICO: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())