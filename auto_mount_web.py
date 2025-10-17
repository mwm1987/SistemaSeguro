#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
auto_mount_web.py
=================
Servicio de montaje exclusivo para uso web - Versión Simplificada
Solo monta el contenedor sin ejecutar comandos automáticos
"""

import os
import sys
import time
import json
import logging
import subprocess
from pathlib import Path
from datetime import datetime
import ctypes

try:
    from security_manager import SecurityManager
    from container_monitor import ContainerMonitor
    from audit_logger import get_audit_logger
    from drive_manager import get_drive_manager
except ImportError as e:
    print(f"Error importando módulos: {e}")
    sys.exit(1)

class WebMountService:
    """Servicio de montaje exclusivo para uso web"""
    
    def __init__(self):
        self.setup_logging()
        self.audit_logger = get_audit_logger()
        self.config = self.load_config()
        self.current_mount_letter = None
        
        # Inicializar monitor
        container_path = self.config['veracrypt']['container_path']
        default_letter = self.config['veracrypt'].get('mount_letter', 'Y')
        self.monitor = ContainerMonitor(container_path, default_letter)
        
    def setup_logging(self):
        """Configura logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('web_mount_service.log', encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger('WebMountService')
    
    def load_config(self):
        """Carga configuración"""
        try:
            with open('config.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            self.logger.error(f"Error cargando configuración: {e}")
            sys.exit(1)
    
    def get_mount_command(self):
        """Genera comando de montaje seguro - VERSIÓN WEB"""
        vc_cfg = self.config['veracrypt']
        
        # Obtener contraseña de forma segura
        password = SecurityManager.get_credential('fixed_password')
        if not password:
            self.logger.error("No se pudo obtener la contraseña segura")
            return None
        
        # Obtener letra de unidad disponible
        drive_manager = get_drive_manager()
        drive_manager.refresh_available_drives()
        
        preferred_drive = vc_cfg.get('mount_letter', 'Y').rstrip(':')
        drive_letter = drive_manager.get_next_available_drive(preferred_drive)
        
        if not drive_letter:
            self.logger.error("No hay letras de unidad disponibles")
            return None
        
        self.logger.info(f"Usando unidad {drive_letter}: (preferida: {preferred_drive})")
        
        # Verificar que el archivo contenedor existe
        container_path = vc_cfg['container_path']
        if not os.path.exists(container_path):
            self.logger.error(f"ERROR: Archivo contenedor no encontrado: {container_path}")
            return None
        
        self.logger.info(f"Contenedor encontrado: {container_path}")
        
        cmd = [
            vc_cfg['executable_path'],
            "/volume", vc_cfg['container_path'],
            "/letter", drive_letter,
            "/password", password,
            "/quit", "/silent", "/auto"
        ]
        
        # Actualizar letra actual y monitor
        self.current_mount_letter = drive_letter
        self.monitor.update_mount_letter(drive_letter)
        
        return cmd
    
    def wait_for_drive_ready(self, drive_letter: str, max_attempts: int = 15, delay: int = 2) -> bool:
        """Espera a que la unidad esté completamente accesible"""
        drive_path = f"{drive_letter}:\\"
        
        self.logger.info(f"Verificando accesibilidad de unidad {drive_letter}:...")
        
        for attempt in range(max_attempts):
            try:
                if os.path.exists(drive_path):
                    # Intentar listar el contenido para verificar acceso real
                    contents = os.listdir(drive_path)
                    self.logger.info(f"OK Unidad {drive_letter}: accesible en intento {attempt + 1}")
                    self.logger.info(f"  Contenido: {contents}")
                    
                    # Verificación adicional: intentar crear y eliminar archivo temporal
                    try:
                        test_file = os.path.join(drive_path, f"test_{attempt}.tmp")
                        with open(test_file, 'w') as f:
                            f.write("test")
                        os.remove(test_file)
                        self.logger.info(f"  OK Escritura/lectura verificada en {drive_letter}:")
                    except Exception as e:
                        self.logger.warning(f"  ADVERTENCIA: Problemas de escritura en {drive_letter}: {e}")
                    
                    return True
                else:
                    self.logger.info(f"Intento {attempt + 1}: Unidad {drive_letter}: no existe aún")
            except (OSError, PermissionError) as e:
                self.logger.info(f"Intento {attempt + 1}: Unidad {drive_letter}: existe pero error de acceso: {e}")
            except Exception as e:
                self.logger.info(f"Intento {attempt + 1}: Unidad {drive_letter}: error inesperado: {e}")
            
            if attempt < max_attempts - 1:
                time.sleep(delay)
        
        self.logger.error(f"ERROR Unidad {drive_letter}: nunca se volvió accesible después de {max_attempts} intentos")
        return False
    
    def mount_container_web(self):
        """Monta el contenedor exclusivamente para uso web - SIN comandos automáticos"""
        try:
            if self.monitor.is_mounted():
                self.logger.info("Contenedor ya está montado")
                return True, self.current_mount_letter
        
            cmd = self.get_mount_command()
            if not cmd:
                self.logger.error("No se pudo generar comando de montaje")
                return False, None
            
            self.logger.info("Montando contenedor para uso web...")
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            
            if result.returncode == 0:
                self.logger.info("OK Montaje reportado como exitoso - esperando a que unidad esté lista...")
                
                # ESPERAR Y VERIFICAR QUE ESTÉ REALMENTE ACCESIBLE
                time.sleep(3)  # Espera inicial
                
                # Verificar múltiples veces que la unidad esté disponible
                drive_accessible = False
                for i in range(10):  # 10 intentos, 2 segundos entre cada uno = 20 segundos máximo
                    if self.monitor.is_mounted():
                        try:
                            drive_path = f"{self.current_mount_letter}:\\"
                            if os.path.exists(drive_path):
                                # Intentar acceder realmente
                                test_file = os.path.join(drive_path, "test_access.tmp")
                                try:
                                    with open(test_file, 'w') as f:
                                        f.write("test")
                                    os.remove(test_file)
                                    self.logger.info(f"OK Unidad {self.current_mount_letter}: verificada y completamente accesible")
                                    drive_accessible = True
                                    break
                                except:
                                    self.logger.info(f"Intento {i+1}: Unidad existe pero acceso limitado")
                        except Exception as e:
                            self.logger.info(f"Intento {i+1}: Error verificando unidad: {e}")
                    
                    if i < 9:  # No esperar después del último intento
                        time.sleep(2)
                
                if drive_accessible and self.monitor.is_mounted():
                    self.audit_logger.log_event(
                        'WEB_MOUNT_SUCCESS',
                        'INFO',
                        details={
                            'method': 'web_service',
                            'drive_letter': self.current_mount_letter,
                            'purpose': 'manual_access'
                        }
                    )
                    self.logger.info(f"OK Contenedor montado para uso web en {self.current_mount_letter}:")
                    
                    # IMPORTANTE: NO ejecutar comandos automáticos aquí
                    # Solo montar y devolver éxito
                    return True, self.current_mount_letter
                else:
                    self.logger.error("ERROR Montaje reportó éxito pero unidad nunca estuvo accesible")
                    self.current_mount_letter = None
                    return False, None
            else:
                self.logger.error(f"ERROR Error montando (código {result.returncode}): {result.stderr}")
                self.current_mount_letter = None
                
                # Intentar diagnóstico adicional
                if "incorrect password" in result.stderr.lower():
                    self.logger.error("ERROR: Contraseña incorrecta")
                elif "file not found" in result.stderr.lower():
                    self.logger.error("ERROR: Archivo de contenedor no encontrado")
                elif "device not ready" in result.stderr.lower():
                    self.logger.error("ERROR: Dispositivo no listo")
                
                return False, None
                
        except subprocess.TimeoutExpired:
            self.logger.error("ERROR Timeout al montar contenedor")
            self.current_mount_letter = None
            return False, None
        except Exception as e:
            self.logger.error(f"ERROR Error en montaje web: {e}")
            self.current_mount_letter = None
            return False, None
    
    def force_dismount(self, drive_letter: str):
        """Intenta desmontar forzadamente si el método normal falla"""
        try:
            self.logger.warning(f"Intentando desmontaje forzado de {drive_letter}:...")
            
            vc_cfg = self.config['veracrypt']
            cmd = [
                vc_cfg['executable_path'],
                "/dismount", drive_letter, "/force",
                "/quit", "/silent"
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                timeout=15,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            
            if result.returncode == 0:
                self.logger.info("OK Contenedor desmontado forzadamente")
                self.current_mount_letter = None
                return True
            else:
                self.logger.error(f"ERROR Error en desmontaje forzado: {result.returncode}")
                return False
                
        except Exception as e:
            self.logger.error(f"ERROR Error en desmontaje forzado: {e}")
            return False
    
    def dismount_container_web(self):
        """Desmonta el contenedor - Versión web"""
        try:
            if not self.monitor.is_mounted():
                self.logger.info("Contenedor no está montado")
                return True
            
            # Usar letra actual o la de configuración
            drive_letter = self.current_mount_letter or self.config['veracrypt'].get('mount_letter', 'Y').rstrip(':')
            
            # Pequeña pausa para que los procesos se liberen
            time.sleep(2)
            
            # Desmontar con VeraCrypt
            vc_cfg = self.config['veracrypt']
            cmd = [
                vc_cfg['executable_path'],
                "/dismount", drive_letter,
                "/quit", "/silent"
            ]
            
            self.logger.info(f"Desmontando contenedor desde {drive_letter}:...")
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                timeout=20,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            
            if result.returncode == 0:
                self.audit_logger.log_event(
                    'WEB_DISMOUNT_SUCCESS',
                    'INFO',
                    details={
                        'method': 'web_service', 
                        'drive_letter': drive_letter
                    }
                )
                self.logger.info("OK Contenedor desmontado")
                self.current_mount_letter = None
                return True
            else:
                self.logger.error(f"ERROR Error desmontando: {result.returncode}")
                # Intentar método de fuerza si falla el desmontaje normal
                return self.force_dismount(drive_letter)
                
        except subprocess.TimeoutExpired:
            self.logger.error("ERROR Timeout al desmontar contenedor")
            return False
        except Exception as e:
            self.logger.error(f"ERROR Error desmontando: {e}")
            return False

def is_admin():
    """Verifica si el script se ejecuta como administrador"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def main():
    # Verificar permisos de administrador
    if not is_admin():
        print("ERROR: Este servicio requiere permisos de Administrador")
        print("Ejecuta como administrador")
        sys.exit(1)

    service = WebMountService()
    
    print("=" * 70)
    print("SERVICIO DE MONTAJE WEB VERACRYPT - VERSIÓN EXCLUSIVA")
    print("=" * 70)
    print("Este servicio SOLO monta/desmonta para uso web")
    print("NO ejecuta comandos automáticos")
    print("SELECCIÓN AUTOMÁTICA DE LETRAS DE UNIDAD")
    print()
    print("Comandos disponibles:")
    print("  mount    - Montar contenedor para uso web")
    print("  dismount - Desmontar contenedor")
    print("  status   - Ver estado")
    print("=" * 70)
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'mount':
            print("Montando contenedor para uso web...")
            success, drive_letter = service.mount_container_web()
            if success and drive_letter:
                print(f"OK Contenedor montado exitosamente en {drive_letter}:")
                print("Listo para acceso manual via explorador")
                # DEVOLVER LETRA COMO SALIDA ADICIONAL
                print(f"MOUNTED_DRIVE:{drive_letter}")
                sys.exit(0)
            else:
                print("ERROR Error montando contenedor")
                sys.exit(1)
                
        elif command == 'dismount':
            print("Desmontando contenedor...")
            success = service.dismount_container_web()
            if success:
                print("OK Contenedor desmontado exitosamente")
            else:
                print("ERROR Error desmontando contenedor")
            sys.exit(0 if success else 1)
            
        elif command == 'status':
            mounted = service.monitor.is_mounted()
            drive_info = f" en {service.current_mount_letter}:" if service.current_mount_letter else ""
            print(f"Estado del contenedor: {'OK MONTADO' if mounted else 'NO MONTADO'}{drive_info}")
            
            if mounted:
                usage = service.monitor.get_drive_usage()
                if usage:
                    print(f"Uso del disco: {usage['used_mb']:.1f} MB / {usage['total_mb']:.1f} MB")
                    print(f"Espacio libre: {usage['free_mb']:.1f} MB ({100 - usage['percent_used']:.1f}%)")
            
            # Información del contenedor
            container_info = service.monitor.get_container_info()
            if container_info.get('exists'):
                print(f"Tamaño del contenedor: {container_info['size_mb']} MB")
            
            # Mostrar unidades disponibles
            drive_manager = get_drive_manager()
            drive_manager.refresh_available_drives()
            print(f"Unidades disponibles: {drive_manager.available_drives}")
            
            sys.exit(0)
            
        else:
            print(f"Comando desconocido: {command}")
            sys.exit(1)
    else:
        print("Usa: python auto_mount_web.py [mount|dismount|status]")
        sys.exit(1)

if __name__ == "__main__":
    main()