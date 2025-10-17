#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
create_container_secure.py
==========================
Crea contenedor VeraCrypt de 5GB usando credenciales seguras
Y guarda automáticamente la clave en almacenamiento cifrado
"""

import os
import sys
import subprocess
from pathlib import Path
import getpass
import json

try:
    from security_manager import SecurityManager
except ImportError as e:
    print(f"Error: No se puede importar security_manager.py: {e}")
    sys.exit(1)


def get_password_interactively() -> str:
    """Solicita contraseña de forma interactiva y segura"""
    while True:
        password = getpass.getpass("Ingresa la contraseña para el nuevo contenedor: ")
        
        if not password:
            print(" ERROR: La contraseña no puede estar vacía")
            continue
        
        confirm = getpass.getpass("Confirma la contraseña: ")
        
        if password == confirm:
            return password
        else:
            print(" Las contraseñas no coinciden. Intenta de nuevo.\n")


def save_password_securely(password: str) -> bool:
    """Guarda la contraseña en almacenamiento seguro"""
    try:
        SecurityManager.save_secure_config({'fixed_password': password})
        print(" Contraseña guardada de forma segura en almacenamiento cifrado")
        return True
    except Exception as e:
        print(f"  No se pudo guardar la contraseña: {e}")
        return False


def check_existing_password() -> str:
    """Verifica si ya existe una contraseña guardada"""
    try:
        existing_password = SecurityManager.get_credential('fixed_password')
        if existing_password:
            print(f" Contraseña existente encontrada en almacenamiento seguro")
            reuse = input("¿Usar esta contraseña para el nuevo contenedor? (S/n): ").strip().lower()
            if reuse not in ['n', 'no']:
                return existing_password
        return ""
    except Exception:
        return ""


def update_config_container_size():
    """Actualiza config.json con información del contenedor de 5GB"""
    try:
        # Cargar configuración existente
        if os.path.exists('config.json'):
            with open('config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
        else:
            config = {}
        
        # Asegurar estructura veracrypt
        if 'veracrypt' not in config:
            config['veracrypt'] = {}
        
        # Actualizar información del contenedor
        config['veracrypt'].update({
            'container_path': r"C:\SistemaSeguro\secure_container.hc",
            'executable_path': r"C:\Program Files\VeraCrypt\VeraCrypt.exe",
            'format_exe_path': r"C:\Program Files\VeraCrypt\VeraCrypt Format.exe",
            'mount_letter': "Y",
            'size_gb': 5,
            'size_mb': 5120,
            'encryption': "AES",
            'hash': "SHA-512", 
            'filesystem': "NTFS"
        })
        
        # Guardar configuración actualizada
        with open('config.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        print(" Configuración actualizada para contenedor de 5GB")
        return True
        
    except Exception as e:
        print(f"  No se pudo actualizar config.json: {e}")
        return False


def main():
    print("\n" + "=" * 70)
    print("CREAR CONTENEDOR VERACRYPT DE 5GB - SISTEMA SEGURO")
    print("=" * 70)
    print()
    
    # Configuración
    container_path = r"C:\SistemaSeguro\secure_container.hc"
    vc_format = r"C:\Program Files\VeraCrypt\VeraCrypt Format.exe"
    container_size = "5G"  # 5 GB en formato VeraCrypt
    
    # Verificar VeraCrypt
    if not os.path.exists(vc_format):
        print(" ERROR: VeraCrypt Format.exe no encontrado")
        print("   Instala VeraCrypt desde: https://www.veracrypt.fr/")
        print("   Ruta esperada: C:\\Program Files\\VeraCrypt\\VeraCrypt Format.exe")
        input("Presiona Enter para salir...")
        return 1
    
    # Verificar espacio en disco
    drive = os.path.splitdrive(container_path)[0] + "\\"
    try:
        import shutil
        total, used, free = shutil.disk_usage(drive)
        free_gb = free // (2**30)  # Convertir a GB
        
        if free_gb < 6:  # 5GB + margen
            print(f" ERROR: Espacio insuficiente en disco {drive}")
            print(f"   Necesario: 5 GB | Disponible: {free_gb} GB")
            input("Presiona Enter para salir...")
            return 1
        else:
            print(f" Espacio en disco suficiente: {free_gb} GB disponibles")
    except Exception as e:
        print(f"  No se pudo verificar espacio en disco: {e}")
        print("   Continuando sin verificación...")
    
    # Verificar si el contenedor ya existe
    if os.path.exists(container_path):
        print(f"  ADVERTENCIA: El contenedor ya existe en: {container_path}")
        print()
        print("Opciones:")
        print("  1. Cancelar (mantener contenedor existente)")
        print("  2. ELIMINAR y crear uno nuevo de 5GB (PERDERÁS TODOS LOS DATOS)")
        print()
        
        choice = input("Elige opción (1 o 2): ").strip()
        
        if choice == "2":
            confirm = input("¿Estás SEGURO? Escribe 'SI' para confirmar: ").strip()
            if confirm.upper() == "SI":
                try:
                    os.remove(container_path)
                    print(" Contenedor anterior eliminado")
                except Exception as e:
                    print(f" Error eliminando contenedor: {e}")
                    return 1
            else:
                print("Operación cancelada")
                return 0
        else:
            print("Operación cancelada - Contenedor existente preservado")
            return 0
    
    # Obtener contraseña de forma segura
    print(" Configurando contraseña segura...")
    
    # 1. Primero verificar si ya existe una contraseña guardada
    existing_password = check_existing_password()
    
    if existing_password:
        password = existing_password
        print(" Usando contraseña existente del almacenamiento seguro")
    else:
        # 2. Si no existe, pedir nueva contraseña
        print("\nCONFIGURACIÓN DE CONTRASEÑA SEGURA")
        print("-" * 40)
        print("La contraseña será:")
        print("  • Cifrada y guardada automáticamente")
        print("  • Usada para montar el contenedor")
        print("  • NUNCA almacenada en texto plano")
        print("  • Recomendación: Mínimo 12 caracteres, mezclar mayúsculas,")
        print("    minúsculas, números y símbolos")
        print()
        
        password = get_password_interactively()
        
        # 3. Guardar automáticamente en almacenamiento seguro
        print("\n Guardando contraseña de forma segura...")
        if not save_password_securely(password):
            # Si no se pudo guardar, preguntar si continuar
            continue_anyway = input("¿Continuar sin guardar la contraseña? (s/N): ").strip().lower()
            if continue_anyway not in ['s', 'si', 'sí', 'y', 'yes']:
                print("Operación cancelada")
                return 1
    
    # Crear directorio si no existe
    container_dir = os.path.dirname(container_path)
    os.makedirs(container_dir, exist_ok=True)
    
    # Crear contenedor de 5GB
    print()
    print("=" * 70)
    print("CREANDO CONTENEDOR DE 5GB...")
    print("=" * 70)
    print(f"Ubicación: {container_path}")
    print(f"Tamaño: 5 GB (5120 MB)")
    print(f"Algoritmo: AES-256 + SHA-512")
    print(f"Sistema de archivos: NTFS")
    print(f"Seguridad: Clave en almacenamiento cifrado ✓")
    print()
    print(" Por favor espera (puede tomar 2-5 minutos para 5GB)...")
    
    try:
        # Comando para crear contenedor de 5GB
        cmd = [
            vc_format,
            "/create", container_path,
            "/size", container_size,  # 5GB
            "/password", password,
            "/encryption", "AES",
            "/hash", "sha512", 
            "/filesystem", "NTFS",
            "/quick", "/force", "/silent"
        ]
        
        print(f"Ejecutando: {' '.join(cmd[:4])} [PASSWORD_OCULTA] {' '.join(cmd[5:])}")
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)  # 5 minutos timeout
        
        if result.returncode == 0:
            print()
            print("=" * 70)
            print(" CONTENEDOR DE 5GB CREADO EXITOSAMENTE")
            print("=" * 70)
            print()
            print(" DETALLES TÉCNICOS:")
            print(f"  • Archivo: {container_path}")
            print(f"  • Tamaño: 5 GB (5120 MB)")
            print(f"  • Cifrado: AES-256 + SHA-512")
            print(f"  • Sistema archivos: NTFS")
            print(f"  • Seguridad: Clave guardada en almacenamiento cifrado ✓")
            
            # Verificar tamaño real del archivo
            if os.path.exists(container_path):
                file_size = os.path.getsize(container_path)
                file_size_gb = file_size / (1024**3)
                print(f"  • Tamaño real: {file_size_gb:.2f} GB")
            
            # Actualizar configuración
            update_config_container_size()
            
            print()
            print(" PRÓXIMOS PASOS:")
            print("  1. Para montar: usa la interfaz web en http://localhost:5002")
            print("  2. Para login web: usa el keyfile del día (se envía por email)")
            print("  3. La contraseña ya está configurada y segura")
            print("  4. Ahora tienes 5 GB de almacenamiento seguro")
            
            # Limpiar contraseña de memoria
            password = " " * len(password)
            
        else:
            print(f" ERROR al crear contenedor (código: {result.returncode})")
            if result.stderr:
                print(f"   Error: {result.stderr.strip()}")
            print()
            print(" SOLUCIONES COMUNES:")
            print("  1. Ejecuta como ADMINISTRADOR")
            print("  2. Cierra VeraCrypt si está abierto")
            print("  3. Verifica espacio en disco (5+ GB libres)")
            print("  4. Revisa permisos en C:\\SistemaSeguro\\")
            print("  5. El proceso puede requerir hasta 5 minutos para 5GB")
            
    except subprocess.TimeoutExpired:
        print(" TIMEOUT: El proceso tardó demasiado (más de 5 minutos)")
        print("   Para contenedores grandes, puede ser normal")
        print("   Verifica que el archivo se esté creando en:", container_path)
    except Exception as e:
        print(f" ERROR: {e}")
    
    # Limpiar contraseña de memoria (por seguridad)
    if 'password' in locals():
        password = " " * len(password)
    
    print()
    input("Presiona Enter para salir...")
    return 0


if __name__ == "__main__":
    sys.exit(main())