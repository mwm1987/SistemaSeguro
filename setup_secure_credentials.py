#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
setup_secure_credentials.py
============================
Script interactivo para configurar credenciales de forma segura
"""

import json
import os
import sys
from pathlib import Path
import getpass

try:
    from security_manager import SecurityManager
except ImportError:
    print("ERROR: No se puede importar security_manager.py")
    print("Asegúrate de que security_manager.py esté en el mismo directorio")
    sys.exit(1)


def print_header():
    """Imprime encabezado"""
    print("\n" + "=" * 70)
    print("CONFIGURACIÓN SEGURA DE CREDENCIALES")
    print("Sistema VeraCrypt - Versión 2.0")
    print("=" * 70)
    print()


def load_existing_config():
    """Carga configuración existente"""
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print("ADVERTENCIA: config.json no encontrado")
        return {}
    except Exception as e:
        print(f"ERROR leyendo config.json: {e}")
        return {}


def get_password(prompt: str, verify: bool = True) -> str:
    """Solicita contraseña con verificación opcional"""
    while True:
        pwd = getpass.getpass(f"{prompt}: ")
        
        if not pwd:
            print("La contraseña no puede estar vacía")
            continue
        
        if not verify:
            return pwd
        
        pwd_confirm = getpass.getpass("Confirma la contraseña: ")
        
        if pwd == pwd_confirm:
            return pwd
        else:
            print("Las contraseñas no coinciden. Intenta de nuevo.\n")


def setup_veracrypt_password():
    """Configura contraseña del contenedor VeraCrypt"""
    print("\n" + "-" * 70)
    print("1. CONTRASEÑA DEL CONTENEDOR VERACRYPT")
    print("-" * 70)
    print()
    print("Esta es la contraseña FIJA que usa el contenedor.")
    print("NO cambia con las rotaciones de keyfile.")
    print()
    
    config = load_existing_config()
    current_pwd = config.get('veracrypt', {}).get('fixed_password', '')
    
    if current_pwd:
        print(f"Contraseña actual: {'*' * len(current_pwd)} (oculta)")
        print()
        change = input("¿Cambiar contraseña? (s/N): ").strip().lower()
        
        if change not in ['s', 'si', 'sí', 'y', 'yes']:
            return current_pwd
        print()
    
    print("IMPORTANTE: Esta contraseña debe coincidir con la del contenedor VeraCrypt")
    print("Si no recuerdas tu contraseña, NO la cambies aquí.")
    print()
    
    return get_password("Ingresa contraseña del contenedor", verify=True)


def setup_email_password():
    """Configura contraseña de email"""
    print("\n" + "-" * 70)
    print("2. CONTRASEÑA DE EMAIL (SMTP)")
    print("-" * 70)
    print()
    print("Para Gmail, usa una \"App Password\":")
    print("  1. Ve a https://myaccount.google.com/apppasswords")
    print("  2. Genera una nueva contraseña de aplicación")
    print("  3. Usa esa contraseña aquí")
    print()
    
    config = load_existing_config()
    email_config = config.get('email', {})
    
    print(f"Email configurado: {email_config.get('username', 'No configurado')}")
    print()
    
    # Verificar si ya existe en variable de entorno
    env_pwd = os.environ.get('EMAIL_PASSWORD')
    if env_pwd:
        print("✓ Contraseña encontrada en variable de entorno EMAIL_PASSWORD")
        use_env = input("¿Usar contraseña de variable de entorno? (S/n): ").strip().lower()
        
        if use_env not in ['n', 'no']:
            return env_pwd
    
    return get_password("Ingresa contraseña de email", verify=False)


def setup_additional_credentials():
    """Permite configurar credenciales adicionales"""
    print("\n" + "-" * 70)
    print("3. CREDENCIALES ADICIONALES (Opcional)")
    print("-" * 70)
    print()
    
    additional = {}
    
    while True:
        add_more = input("¿Añadir otra credencial? (s/N): ").strip().lower()
        
        if add_more not in ['s', 'si', 'sí', 'y', 'yes']:
            break
        
        key = input("Nombre de la credencial: ").strip()
        if not key:
            continue
        
        value = get_password(f"Valor para '{key}'", verify=False)
        additional[key] = value
        print(f"✓ '{key}' añadida\n")
    
    return additional


def save_credentials(credentials: dict):
    """Guarda credenciales de forma segura"""
    print("\n" + "-" * 70)
    print("GUARDANDO CREDENCIALES")
    print("-" * 70)
    print()
    
    try:
        SecurityManager.save_secure_config(credentials)
        print("✓ Credenciales cifradas y guardadas en: secure_config.encrypted")
        print()
        print("IMPORTANTE:")
        print("  • Las credenciales fueron cifradas con Windows DPAPI")
        print("  • Solo pueden ser descifradas por este usuario en esta máquina")
        print("  • El archivo está protegido con permisos restrictivos")
        print()
        
        return True
        
    except Exception as e:
        print(f"✗ ERROR guardando credenciales: {e}")
        return False


def update_config_json():
    """Actualiza config.json para remover contraseñas en texto plano"""
    print("\n" + "-" * 70)
    print("LIMPIEZA DE CONFIG.JSON")
    print("-" * 70)
    print()
    
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        modified = False
        
        # Remover contraseña de VeraCrypt
        if 'veracrypt' in config and 'fixed_password' in config['veracrypt']:
            if config['veracrypt']['fixed_password']:
                config['veracrypt']['fixed_password'] = ""
                modified = True
                print("✓ Contraseña de VeraCrypt removida de config.json")
        
        # Remover contraseña de email
        if 'email' in config and 'password' in config['email']:
            if config['email']['password']:
                config['email']['password'] = ""
                modified = True
                print("✓ Contraseña de email removida de config.json")
        
        if modified:
            # Hacer backup
            backup_path = "config.json.backup"
            with open(backup_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            print(f"✓ Backup creado: {backup_path}")
            
            # Guardar config limpio
            with open('config.json', 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            print("✓ config.json actualizado (contraseñas removidas)")
        else:
            print("✓ config.json ya estaba limpio")
        
        print()
        
    except FileNotFoundError:
        print("ADVERTENCIA: config.json no encontrado")
    except Exception as e:
        print(f"ERROR actualizando config.json: {e}")


def test_credentials():
    """Prueba que las credenciales se puedan leer"""
    print("\n" + "-" * 70)
    print("VERIFICACIÓN DE CREDENCIALES")
    print("-" * 70)
    print()
    
    try:
        # Intentar leer contraseña de VeraCrypt
        vc_pwd = SecurityManager.get_credential('fixed_password')
        if vc_pwd:
            print(f"✓ Contraseña de VeraCrypt: {'*' * len(vc_pwd)} (longitud: {len(vc_pwd)})")
        else:
            print("✗ No se pudo leer contraseña de VeraCrypt")
        
        # Intentar leer contraseña de email
        email_pwd = SecurityManager.get_credential('email_password')
        if email_pwd:
            print(f"✓ Contraseña de email: {'*' * len(email_pwd)} (longitud: {len(email_pwd)})")
        else:
            print("✗ No se pudo leer contraseña de email")
        
        print()
        print("✓ Verificación completada exitosamente")
        
    except Exception as e:
        print(f"✗ ERROR en verificación: {e}")


def print_next_steps():
    """Imprime próximos pasos"""
    print("\n" + "=" * 70)
    print("CONFIGURACIÓN COMPLETADA")
    print("=" * 70)
    print()
    print("PRÓXIMOS PASOS:")
    print()
    print("1. Verifica que config.json no tenga contraseñas en texto plano")
    print("   - Abre config.json y confirma que los campos de contraseña estén vacíos")
    print()
    print("2. Inicia el servidor web:")
    print("   python veracrypt_web_server_improved.py")
    print()
    print("3. El sistema ahora usará las credenciales cifradas automáticamente")
    print()
    print("4. Para re-configurar, ejecuta este script nuevamente")
    print()
    print("SEGURIDAD:")
    print("  • Mantén secure_config.encrypted en un lugar seguro")
    print("  • Haz backup de secure_config.encrypted regularmente")
    print("  • NO compartas este archivo (es específico de tu máquina)")
    print()
    print("=" * 70)
    print()


def main():
    """Función principal"""
    print_header()
    
    print("Este script configurará credenciales de forma segura usando Windows DPAPI.")
    print("Las contraseñas serán cifradas y solo podrán ser descifradas por")
    print("este usuario en esta máquina Windows.")
    print()
    
    input("Presiona ENTER para continuar o Ctrl+C para cancelar...")
    
    # Recolectar credenciales
    credentials = {}
    
    # 1. Contraseña de VeraCrypt
    vc_pwd = setup_veracrypt_password()
    if vc_pwd:
        credentials['fixed_password'] = vc_pwd
    
    # 2. Contraseña de email
    email_pwd = setup_email_password()
    if email_pwd:
        credentials['email_password'] = email_pwd
    
    # 3. Credenciales adicionales
    additional = setup_additional_credentials()
    credentials.update(additional)
    
    # Confirmar
    print("\n" + "-" * 70)
    print("RESUMEN")
    print("-" * 70)
    print(f"\nCredenciales a guardar: {len(credentials)}")
    for key in credentials.keys():
        print(f"  • {key}")
    print()
    
    confirm = input("¿Guardar estas credenciales? (S/n): ").strip().lower()
    
    if confirm in ['n', 'no']:
        print("\nOperación cancelada")
        return 1
    
    # Guardar
    if not save_credentials(credentials):
        return 1
    
    # Limpiar config.json
    update_config_json()
    
    # Verificar
    test_credentials()
    
    # Mostrar próximos pasos
    print_next_steps()
    
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\nOperación cancelada por el usuario")
        sys.exit(130)
    except Exception as e:
        print(f"\n\nERROR CRÍTICO: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)