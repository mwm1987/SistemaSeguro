#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
security_manager.py
===================
Gestión segura de credenciales usando Windows DPAPI
"""

import win32crypt
import base64
import json
import os
from pathlib import Path
from typing import Optional, Dict
import logging

logger = logging.getLogger(__name__)


class SecurityManager:
    """Gestor de credenciales usando Windows DPAPI"""
    
    SECURE_CONFIG_FILE = "secure_config.encrypted"
    
    @staticmethod
    def encrypt_string(data: str) -> str:
        """
        Cifra un string usando Windows DPAPI
        Solo puede ser descifrado por el mismo usuario en la misma máquina
        """
        try:
            data_bytes = data.encode('utf-8')
            encrypted_bytes = win32crypt.CryptProtectData(
                data_bytes,
                None,  # Optional description
                None,  # Optional entropy
                None,  # Reserved
                None,  # Prompt struct
                0      # Flags
            )
            return base64.b64encode(encrypted_bytes).decode('utf-8')
        except Exception as e:
            logger.error(f"Error cifrando datos: {e}")
            raise
    
    @staticmethod
    def decrypt_string(encrypted_data: str) -> str:
        """Descifra un string usando Windows DPAPI"""
        try:
            encrypted_bytes = base64.b64decode(encrypted_data.encode('utf-8'))
            decrypted_bytes = win32crypt.CryptUnprotectData(
                encrypted_bytes,
                None,
                None,
                None,
                0
            )
            return decrypted_bytes[1].decode('utf-8')
        except Exception as e:
            logger.error(f"Error descifrando datos: {e}")
            raise
    
    @classmethod
    def save_secure_config(cls, config_data: Dict) -> None:
        """
        Guarda configuración sensible cifrada
        config_data debe contener: fixed_password, email_password, etc.
        """
        try:
            encrypted_config = {}
            
            for key, value in config_data.items():
                if value:
                    encrypted_config[key] = cls.encrypt_string(str(value))
            
            with open(cls.SECURE_CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(encrypted_config, f, indent=2)
            
            # Establecer permisos restrictivos
            os.chmod(cls.SECURE_CONFIG_FILE, 0o600)
            
            logger.info(f"Configuración segura guardada en {cls.SECURE_CONFIG_FILE}")
            
        except Exception as e:
            logger.error(f"Error guardando configuración segura: {e}")
            raise
    
    @classmethod
    def load_secure_config(cls) -> Dict[str, str]:
        """Carga y descifra configuración sensible"""
        try:
            if not os.path.exists(cls.SECURE_CONFIG_FILE):
                logger.warning(f"No existe {cls.SECURE_CONFIG_FILE}")
                return {}
            
            with open(cls.SECURE_CONFIG_FILE, 'r', encoding='utf-8') as f:
                encrypted_config = json.load(f)
            
            decrypted_config = {}
            
            for key, encrypted_value in encrypted_config.items():
                try:
                    decrypted_config[key] = cls.decrypt_string(encrypted_value)
                except Exception as e:
                    logger.error(f"Error descifrando clave '{key}': {e}")
            
            return decrypted_config
            
        except Exception as e:
            logger.error(f"Error cargando configuración segura: {e}")
            raise
    
    @classmethod
    def get_credential(cls, key: str, config_path: str = "config.json") -> Optional[str]:
        """
        Obtiene una credencial en orden de prioridad:
        1. Archivo cifrado (secure_config.encrypted)
        2. Variable de entorno
        3. config.json (no recomendado)
        """
        # 1. Archivo cifrado
        try:
            secure_config = cls.load_secure_config()
            if key in secure_config:
                return secure_config[key]
        except Exception as e:
            logger.warning(f"No se pudo cargar configuración segura: {e}")
        
        # 2. Variable de entorno
        env_key = key.upper()
        env_value = os.environ.get(env_key)
        if env_value:
            logger.info(f"Usando {key} desde variable de entorno")
            return env_value
        
        # 3. config.json (fallback - emite warning)
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # Navegar estructura anidada
            if key == 'fixed_password':
                value = config.get('veracrypt', {}).get('fixed_password')
            elif key == 'email_password':
                value = config.get('email', {}).get('password')
            else:
                value = None
            
            if value:
                logger.warning(
                    f"ADVERTENCIA: Usando {key} desde config.json en texto plano. "
                    f"Ejecuta setup_secure_credentials.py para cifrar."
                )
                return value
        except Exception as e:
            logger.error(f"Error leyendo config.json: {e}")
        
        return None
    
    @staticmethod
    def store_in_credential_manager(target: str, username: str, password: str) -> bool:
        """
        Almacena credencial en Windows Credential Manager
        Requiere: pip install pywin32
        """
        try:
            import win32cred
            
            credential = {
                'Type': win32cred.CRED_TYPE_GENERIC,
                'TargetName': target,
                'UserName': username,
                'CredentialBlob': password,
                'Comment': 'VeraCrypt System Credential',
                'Persist': win32cred.CRED_PERSIST_LOCAL_MACHINE
            }
            
            win32cred.CredWrite(credential, 0)
            logger.info(f"Credencial guardada en Credential Manager: {target}")
            return True
            
        except ImportError:
            logger.error("pywin32 no instalado. Ejecuta: pip install pywin32")
            return False
        except Exception as e:
            logger.error(f"Error guardando en Credential Manager: {e}")
            return False
    
    @staticmethod
    def retrieve_from_credential_manager(target: str) -> Optional[str]:
        """Recupera credencial desde Windows Credential Manager"""
        try:
            import win32cred
            
            cred = win32cred.CredRead(
                Type=win32cred.CRED_TYPE_GENERIC,
                TargetName=target
            )
            
            return cred['CredentialBlob'].decode('utf-8')
            
        except ImportError:
            logger.error("pywin32 no instalado")
            return None
        except Exception as e:
            logger.warning(f"No se pudo recuperar credencial: {e}")
            return None


def migrate_config_to_secure() -> None:
    """
    Script de migración: lee config.json y crea secure_config.encrypted
    """
    print("=" * 70)
    print("MIGRACIÓN DE CREDENCIALES A ALMACENAMIENTO SEGURO")
    print("=" * 70)
    print()
    
    try:
        # Leer config.json
        with open('config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        secure_data = {}
        
        # Obtener contraseña fija del contenedor
        fixed_pwd = config.get('veracrypt', {}).get('fixed_password', '')
        if fixed_pwd:
            print(f"Contraseña fija encontrada: {'*' * len(fixed_pwd)}")
            secure_data['fixed_password'] = fixed_pwd
        else:
            print("Ingresa la contraseña fija del contenedor VeraCrypt:")
            fixed_pwd = input("> ")
            if fixed_pwd:
                secure_data['fixed_password'] = fixed_pwd
        
        # Obtener contraseña de email
        email_pwd = config.get('email', {}).get('password', '')
        if not email_pwd:
            email_pwd = os.environ.get('EMAIL_PASSWORD', '')
        
        if email_pwd:
            print(f"Contraseña de email encontrada: {'*' * 8}")
            secure_data['email_password'] = email_pwd
        else:
            print("Ingresa la contraseña del email:")
            email_pwd = input("> ")
            if email_pwd:
                secure_data['email_password'] = email_pwd
        
        if not secure_data:
            print("No se encontraron credenciales para migrar")
            return
        
        # Cifrar y guardar
        SecurityManager.save_secure_config(secure_data)
        
        print()
        print("✓ Credenciales cifradas y guardadas en secure_config.encrypted")
        print()
        print("IMPORTANTE:")
        print("1. Las credenciales fueron cifradas usando Windows DPAPI")
        print("2. Solo pueden ser descifradas por este usuario en esta máquina")
        print("3. Elimina las contraseñas de config.json manualmente")
        print("4. El sistema ahora usará secure_config.encrypted")
        print()
        
        # Mostrar cómo limpiar config.json
        print("Para limpiar config.json, remueve:")
        print('  - "fixed_password": "..." en la sección veracrypt')
        print('  - "password": "..." en la sección email')
        print()
        
    except Exception as e:
        print(f"Error durante migración: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # Script de migración
    migrate_config_to_secure()