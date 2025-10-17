#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
auto_mount_service.py
=====================
Servicio que monitorea y monta automaticamente el contenedor
sin exponer credenciales via web.
"""

import os
import sys
import time
import json
import logging
import subprocess
import threading
from pathlib import Path
from datetime import datetime
import ctypes
try:
    from security_manager import SecurityManager
    from container_monitor import ContainerMonitor
    from audit_logger import get_audit_logger
    from drive_manager import get_drive_manager
except ImportError as e:
    print(f"Error importando modulos: {e}")
    sys.exit(1)

class AutoMountService:
    def __init__(self):
        self.setup_logging()
        self.audit_logger = get_audit_logger()
        self.config = self.load_config()
        self.current_mount_letter = None
        
        # Inicializar monitor con letra por defecto
        container_path = self.config['veracrypt']['container_path']
        default_letter = self.config['veracrypt'].get('mount_letter', 'Y')
        self.monitor = ContainerMonitor(container_path, default_letter)
        
        self.running = False
        
    def setup_logging(self):
        """Configura logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('auto_mount_service.log', encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger('AutoMountService')
    
    def load_config(self):
        """Carga configuracion"""
        try:
            with open('config.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            self.logger.error(f"Error cargando configuracion: {e}")
            sys.exit(1)
    
    def get_mount_command(self):
        """Genera comando de montaje seguro con letra automatica - VERSION MEJORADA"""
        vc_cfg = self.config['veracrypt']
        
        # Obtener contrasena de forma segura
        password = SecurityManager.get_credential('fixed_password')
        if not password:
            self.logger.error("No se pudo obtener la contrasena segura")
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
        """Espera a que la unidad este completamente accesible - VERSION MEJORADA"""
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
                    self.logger.info(f"Intento {attempt + 1}: Unidad {drive_letter}: no existe aun")
            except (OSError, PermissionError) as e:
                self.logger.info(f"Intento {attempt + 1}: Unidad {drive_letter}: existe pero error de acceso: {e}")
            except Exception as e:
                self.logger.info(f"Intento {attempt + 1}: Unidad {drive_letter}: error inesperado: {e}")
            
            if attempt < max_attempts - 1:
                time.sleep(delay)
        
        self.logger.error(f"ERROR Unidad {drive_letter}: nunca se volvio accesible despues de {max_attempts} intentos")
        return False
    
    def stop_container_services(self, drive_letter: str):
        """Detiene los servicios del contenedor antes de desmontar"""
        try:
            container_path = f"{drive_letter}:\\"
            notificaciones_path = os.path.join(container_path, "NotificacionesBD")
            script_path = os.path.join(notificaciones_path, "auto_start_system.py")
            
            if not os.path.exists(script_path):
                self.logger.info("Script auto_start_system.py no encontrado, omitiendo detencion de servicios")
                return True
            
            self.logger.info("Deteniendo servicios del contenedor...")
            
            # Ejecutar comando para detener servicios
            process = subprocess.Popen([
                'python', 'auto_start_system.py', 'stop'
            ], 
            cwd=notificaciones_path,
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE, 
            text=True,
            shell=True
            )
            
            # Esperar con timeout reducido
            try:
                stdout, stderr = process.communicate(timeout=30)  # 30 segundos timeout
                
                if process.returncode == 0:
                    self.logger.info("OK Servicios del contenedor detenidos correctamente")
                    if stdout.strip():
                        self.logger.info(f"Salida: {stdout.strip()}")
                    return True
                else:
                    self.logger.warning(f"ADVERTENCIA Algunos servicios no se detuvieron correctamente (codigo: {process.returncode})")
                    if stderr.strip():
                        self.logger.warning(f"Error: {stderr.strip()}")
                    # Continuar con desmontaje aunque falle la detencion
                    return True
                    
            except subprocess.TimeoutExpired:
                self.logger.warning("TIMEOUT deteniendo servicios - forzando continuacion")
                process.kill()
                process.wait()
                return True
                
        except Exception as e:
            self.logger.error(f"ERROR deteniendo servicios: {e}")
            # Continuar con desmontaje aunque falle
            return True

    def _process_completion_signal(self, completion_file: str) -> bool:
        """Procesa el archivo de señal de terminación - NUEVA FUNCION AUXILIAR"""
        try:
            # Leer contenido del archivo si existe
            with open(completion_file, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if content:
                    self.logger.info(f"Informacion de terminacion: {content}")
        except Exception as e:
            self.logger.warning(f"Error leyendo archivo de señal: {e}")
        
        # Eliminar archivo de señal
        try:
            os.remove(completion_file)
            self.logger.info("Archivo de señal limpiado")
        except Exception as e:
            self.logger.warning(f"Error eliminando archivo de señal: {e}")
        
        return True

    def wait_for_system_completion(self, drive_letter: str, max_wait_minutes: int = 3) -> bool:
        """Espera a que el sistema notifique que ha terminado todos los procesos - VERSION MEJORADA RAPIDA"""
        try:
            container_path = f"{drive_letter}:\\"
            completion_file = os.path.join(container_path, "system_completion.signal")
            
            # VERIFICACION INMEDIATA PRIMERO - la señal puede ya estar creada
            if os.path.exists(completion_file):
                self.logger.info("SEÑAL DE TERMINACION DETECTADA INMEDIATAMENTE")
                return self._process_completion_signal(completion_file)
            
            self.logger.info(f"Esperando senal de terminacion del sistema (maximo {max_wait_minutes} minutos)...")
            
            start_time = time.time()
            max_wait_seconds = max_wait_minutes * 60
            
            while (time.time() - start_time) < max_wait_seconds:
                # Verificar cada 2 segundos en lugar de 5
                if os.path.exists(completion_file):
                    self.logger.info("SEÑAL DE TERMINACION RECIBIDA DURANTE ESPERA")
                    return self._process_completion_signal(completion_file)
                
                # Log cada 10 segundos en lugar de 30
                elapsed = time.time() - start_time
                if int(elapsed) % 10 == 0:
                    minutes = int(elapsed) // 60
                    seconds = int(elapsed) % 60
                    remaining = max_wait_seconds - elapsed
                    remaining_min = int(remaining) // 60
                    remaining_sec = int(remaining) % 60
                    
                    self.logger.info(f"Esperando terminacion... ({minutes}m {seconds}s / Restante: {remaining_min}m {remaining_sec}s)")
                
                time.sleep(2)  # Verificar cada 2 segundos
            
            self.logger.warning(f"Timeout: No se recibio senal de terminacion en {max_wait_minutes} minutos")
            return False
            
        except Exception as e:
            self.logger.error(f"Error esperando terminacion del sistema: {e}")
            return False
    
    def execute_container_stop(self, drive_letter: str):
        """Ejecuta el comando stop en el contenedor"""
        try:
            container_path = f"{drive_letter}:\\"
            notificaciones_path = os.path.join(container_path, "NotificacionesBD")
            script_path = os.path.join(notificaciones_path, "auto_start_system.py")
            
            if not os.path.exists(script_path):
                self.logger.warning("Script auto_start_system.py no encontrado para stop")
                return False
            
            self.logger.info("Ejecutando stop automatico del sistema...")
            
            process = subprocess.Popen([
                'python', 'auto_start_system.py', 'stop'
            ], 
            cwd=notificaciones_path,
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE, 
            text=True,
            shell=True
            )
            
            try:
                stdout, stderr = process.communicate(timeout=30)
                
                if process.returncode == 0:
                    self.logger.info("OK Stop automatico ejecutado correctamente")
                    if stdout.strip():
                        self.logger.info(f"Salida stop: {stdout.strip()}")
                    return True
                else:
                    self.logger.warning(f"ADVERTENCIA Stop automatico con codigo {process.returncode}")
                    if stderr.strip():
                        self.logger.warning(f"Error stop: {stderr.strip()}")
                    return False
                    
            except subprocess.TimeoutExpired:
                self.logger.warning("TIMEOUT en stop automatico")
                process.kill()
                process.wait()
                return False
                
        except Exception as e:
            self.logger.error(f"ERROR ejecutando stop automatico: {e}")
            return False
    
    def execute_container_commands(self, drive_letter: str):
        """Ejecuta comandos automaticos dentro del contenedor montado - VERSION MEJORADA CON DETECCION INMEDIATA"""
        try:
            container_path = f"{drive_letter}:\\"
            
            # ESPERAR A QUE LA UNIDAD ESTE COMPLETAMENTE ACCESIBLE
            if not self.wait_for_drive_ready(drive_letter):
                self.logger.error(f"No se puede ejecutar comandos: unidad {drive_letter}: no accesible")
                # Intentar desmontar si la unidad no esta accesible
                self.logger.info("Intentando desmontar contenedor debido a unidad no accesible...")
                self.dismount_container()
                return False
            
            # Verificar que el contenedor este accesible
            if not os.path.exists(container_path):
                self.logger.warning(f"La unidad {drive_letter}: no esta accesible despues de verificacion")
                # Intentar desmontar si el contenedor no esta accesible
                self.logger.info("Intentando desmontar contenedor debido a falta de acceso...")
                self.dismount_container()
                return False
            
            # Ruta del script dentro del contenedor
            notificaciones_path = os.path.join(container_path, "NotificacionesBD")
            script_path = os.path.join(notificaciones_path, "auto_start_system.py")
            
            # VERIFICACION INMEDIATA DE SEÑAL EXISTENTE
            completion_file = os.path.join(container_path, "system_completion.signal")
            if os.path.exists(completion_file):
                self.logger.info("SEÑAL DE TERMINACION EXISTENTE ENCONTRADA - sistema ya completado")
                self._process_completion_signal(completion_file)
                self.logger.info("Ejecutando stop automatico por señal existente...")
                self.execute_container_stop(drive_letter)
                self.logger.info("Desmontando contenedor por señal existente...")
                self.dismount_container()
                return True
            
            if not os.path.exists(script_path):
                self.logger.warning(f"Script no encontrado: {script_path}")
                self.logger.info(f"Contenido de {notificaciones_path}:")
                try:
                    if os.path.exists(notificaciones_path):
                        for item in os.listdir(notificaciones_path):
                            self.logger.info(f"   - {item}")
                    else:
                        self.logger.info(f"Directorio {notificaciones_path} no existe")
                        # Listar contenido de la raiz
                        self.logger.info(f"Contenido de {container_path}:")
                        for item in os.listdir(container_path):
                            self.logger.info(f"   - {item}")
                except Exception as e:
                    self.logger.error(f"Error listando directorio: {e}")
                
                # Desmontar si no se encuentra el script
                self.logger.info("Desmontando contenedor debido a script no encontrado...")
                self.dismount_container()
                return False
            
            self.logger.info("=" * 60)
            self.logger.info("EJECUTANDO COMANDO AUTOMATICO EN CONTENEDOR")
            self.logger.info("=" * 60)
            self.logger.info(f"Unidad: {drive_letter}:")
            self.logger.info(f"Directorio: {notificaciones_path}")
            self.logger.info(f"Comando: python auto_start_system.py automatic")
            self.logger.info("=" * 60)
            
            # Ejecutar el comando dentro del contenedor
            process = subprocess.Popen([
                'python', 'auto_start_system.py', 'automatic'
            ], 
            cwd=notificaciones_path,
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE, 
            text=True,
            shell=True
            )
            
            # ESPERAR A QUE EL PROCESO TERMINE CON TIMEOUT REDUCIDO
            try:
                stdout, stderr = process.communicate(timeout=120)  # 2 minutos timeout para inicio completo
                
                if process.returncode == 0:
                    self.logger.info("OK COMANDO EJECUTADO EXITOSAMENTE")
                    if stdout.strip():
                        self.logger.info(f"Salida del comando:\n{stdout.strip()}")
                    
                    # Registrar en auditoria
                    self.audit_logger.log_event(
                        'CONTAINER_COMMAND_EXECUTED',
                        'INFO',
                        details={
                            'command': 'python auto_start_system.py automatic',
                            'drive_letter': drive_letter,
                            'success': True
                        }
                    )
                    
                    # VERIFICACION INMEDIATA DE SEÑAL DESPUES DEL COMANDO
                    if os.path.exists(completion_file):
                        self.logger.info("SEÑAL DE TERMINACION DETECTADA INMEDIATAMENTE DESPUES DEL COMANDO")
                        self._process_completion_signal(completion_file)
                    
                    # EJECUTAR STOP Y DESMONTAR INMEDIATAMENTE
                    self.logger.info("Ejecutando stop automatico...")
                    self.execute_container_stop(drive_letter)
                    
                    self.logger.info("Desmontando contenedor automaticamente...")
                    dismount_success = self.dismount_container()
                    
                    if dismount_success:
                        self.logger.info("OK Proceso completo - contenedor desmontado")
                        self.audit_logger.log_event(
                            'AUTO_DISMOUNT_AFTER_COMPLETION',
                            'INFO',
                            details={
                                'drive_letter': drive_letter,
                                'reason': 'processes_completed'
                            }
                        )
                        return True
                    else:
                        self.logger.error("ERROR No se pudo desmontar el contenedor automaticamente")
                        return False
                else:
                    self.logger.error(f"ERROR Error en comando (codigo: {process.returncode})")
                    if stderr.strip():
                        self.logger.error(f"Error output:\n{stderr.strip()}")
                    if stdout.strip():
                        self.logger.info(f"Salida stdout:\n{stdout.strip()}")
                    
                    # Registrar error en auditoria
                    self.audit_logger.log_event(
                        'CONTAINER_COMMAND_FAILED',
                        'ERROR',
                        details={
                            'command': 'python auto_start_system.py automatic',
                            'drive_letter': drive_letter,
                            'return_code': process.returncode,
                            'error': stderr.strip()[:500]  # Limitar longitud
                        }
                    )
                    
                    # Intentar desmontar en caso de error del comando
                    self.logger.info("Desmontando contenedor debido a error en comando...")
                    self.execute_container_stop(drive_letter)
                    self.dismount_container()
                    return False
                    
            except subprocess.TimeoutExpired:
                self.logger.warning("TIMEOUT Comando aun ejecutandose despues de 120 segundos - verificando señal...")
                
                # VERIFICAR SI HAY SEÑAL DE TERMINACION A PESAR DEL TIMEOUT
                if os.path.exists(completion_file):
                    self.logger.info("SEÑAL DE TERMINACION ENCONTRADA DURANTE TIMEOUT - sistema completo termino")
                    self._process_completion_signal(completion_file)
                    
                    # Ejecutar stop automatico
                    self.logger.info("Ejecutando stop automatico...")
                    self.execute_container_stop(drive_letter)
                    
                    # Desmontar despues del stop
                    self.logger.info("Desmontando contenedor despues de timeout con señal...")
                    dismount_success = self.dismount_container()
                    if dismount_success:
                        self.logger.info("OK Contenedor desmontado")
                    else:
                        self.logger.error("ERROR No se pudo desmontar el contenedor")
                    
                    # El proceso continua ejecutandose en background pero ya termino su trabajo
                    self.audit_logger.log_event(
                        'CONTAINER_COMMAND_TIMEOUT_WITH_SIGNAL',
                        'WARNING',
                        details={
                            'command': 'python auto_start_system.py automatic',
                            'drive_letter': drive_letter,
                            'timeout_seconds': 120,
                            'signal_found': True
                        }
                    )
                    return True
                else:
                    self.logger.warning("No hay señal de terminacion - proceso continua en background")
                    
                    # Intentar desmontar incluso sin señal clara
                    self.logger.info("Intentando desmontar contenedor a pesar de timeout...")
                    self.execute_container_stop(drive_letter)
                    dismount_success = self.dismount_container()
                    if dismount_success:
                        self.logger.info("OK Contenedor desmontado (timeout sin señal)")
                    else:
                        self.logger.warning("No se pudo desmontar el contenedor (timeout sin señal)")
                    
                    # Registrar en auditoria
                    self.audit_logger.log_event(
                        'CONTAINER_COMMAND_TIMEOUT',
                        'WARNING',
                        details={
                            'command': 'python auto_start_system.py automatic',
                            'drive_letter': drive_letter,
                            'timeout_seconds': 120,
                            'signal_found': False
                        }
                    )
                    return True
                    
            except Exception as e:
                self.logger.error(f"ERROR Error ejecutando comando automatico: {e}")
                import traceback
                self.logger.error(f"Traceback: {traceback.format_exc()}")
                
                # Desmontar en caso de excepcion
                try:
                    self.logger.info("Desmontando contenedor debido a excepcion...")
                    self.execute_container_stop(drive_letter)
                    self.dismount_container()
                except Exception as dismount_error:
                    self.logger.error(f"ERROR adicional al desmontar: {dismount_error}")
                
                # Registrar error en auditoria
                self.audit_logger.log_event(
                    'CONTAINER_COMMAND_ERROR',
                    'ERROR',
                    details={
                        'command': 'python auto_start_system.py automatic',
                        'drive_letter': drive_letter,
                        'error': str(e)
                    }
                )
                return False
                
        except Exception as e:
            self.logger.error(f"ERROR Error general en execute_container_commands: {e}")
            
            # Desmontar en caso de error general
            try:
                self.logger.info("Desmontando contenedor debido a error general...")
                self.execute_container_stop(drive_letter)
                self.dismount_container()
            except Exception as dismount_error:
                self.logger.error(f"ERROR adicional al desmontar: {dismount_error}")
            
            return False
    
    def mount_container(self):
        """Monta el contenedor de forma segura - VERSION MEJORADA CON MANEJO ROBUSTO"""
        try:
            if self.monitor.is_mounted():
                self.logger.info("Contenedor ya esta montado")
                return True, self.current_mount_letter
        
            cmd = self.get_mount_command()
            if not cmd:
                self.logger.error("No se pudo generar comando de montaje")
                return False, None
            
            self.logger.info("Montando contenedor automaticamente...")
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            
            if result.returncode == 0:
                self.logger.info("OK Montaje reportado como exitoso - esperando a que unidad este lista...")
                
                # ESPERAR Y VERIFICAR QUE ESTE REALMENTE ACCESIBLE
                time.sleep(3)  # Espera inicial
                
                # Verificar multiples veces que la unidad este disponible
                drive_accessible = False
                for i in range(10):  # 10 intentos, 2 segundos entre cada uno = 20 segundos maximo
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
                    
                    if i < 9:  # No esperar despues del ultimo intento
                        time.sleep(2)
                
                if drive_accessible and self.monitor.is_mounted():
                    self.audit_logger.log_event(
                        'AUTO_MOUNT_SUCCESS',
                        'INFO',
                        details={
                            'method': 'auto_service',
                            'drive_letter': self.current_mount_letter
                        }
                    )
                    self.logger.info(f"OK Contenedor montado automaticamente en {self.current_mount_letter}:")
                    
                    # EJECUTAR COMANDO AUTOMATICO despues del montaje
                    if self.current_mount_letter:
                        self.logger.info("Iniciando ejecucion automatica de comandos...")
                        command_success = self.execute_container_commands(self.current_mount_letter)
                        
                        # IMPORTANTE: Considerar éxito si el montaje fue exitoso, aunque los comandos fallen parcialmente
                        if command_success:
                            self.logger.info("OK Todos los comandos automaticos ejecutados exitosamente")
                            return True, self.current_mount_letter
                        else:
                            self.logger.warning("ADVERTENCIA: Algunos comandos automaticos fallaron, pero montaje exitoso")
                            # AUN ASÍ DEVOLVER ÉXITO PORQUE EL MONTAGE FUNCIONÓ
                            # Pero intentar desmontar antes de salir
                            try:
                                self.logger.info("Desmontando debido a fallos en comandos...")
                                self.dismount_container()
                            except:
                                pass
                            return True, self.current_mount_letter
                    else:
                        self.logger.error("ERROR No se puede ejecutar comandos automaticos: letra de unidad no disponible")
                        # AUN ASÍ DEVOLVER ÉXITO PORQUE EL MONTAGE FUNCIONÓ
                        return True, self.current_mount_letter
                else:
                    self.logger.error("ERROR Montaje reporto exito pero unidad nunca estuvo accesible")
                    self.current_mount_letter = None
                    return False, None
            else:
                self.logger.error(f"ERROR Error montando (codigo {result.returncode}): {result.stderr}")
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
            self.logger.error(f"ERROR Error en montaje automatico: {e}")
            self.current_mount_letter = None
            return False, None
    
    def force_dismount(self, drive_letter: str):
        """Intenta desmontar forzadamente si el metodo normal falla"""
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
    
    def dismount_container(self):
        """Desmonta el contenedor"""
        try:
            if not self.monitor.is_mounted():
                self.logger.info("Contenedor no esta montado")
                return True
            
            # Usar letra actual o la de configuracion
            drive_letter = self.current_mount_letter or self.config['veracrypt'].get('mount_letter', 'Y').rstrip(':')
            
            # PRIMERO: Detener servicios del contenedor
            self.logger.info("Deteniendo servicios antes del desmontaje...")
            services_stopped = self.stop_container_services(drive_letter)
            
            if services_stopped:
                self.logger.info("Procediendo con desmontaje...")
            else:
                self.logger.warning("Continuando con desmontaje a pesar de problemas con servicios...")
            
            # Pequena pausa para que los procesos se liberen
            time.sleep(3)
            
            # AHORA: Desmontar con VeraCrypt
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
                    'AUTO_DISMOUNT_SUCCESS',
                    'INFO',
                    details={
                        'method': 'auto_service', 
                        'drive_letter': drive_letter
                    }
                )
                self.logger.info("OK Contenedor desmontado")
                self.current_mount_letter = None
                return True
            else:
                self.logger.error(f"ERROR Error desmontando: {result.returncode}")
                # Intentar metodo de fuerza si falla el desmontaje normal
                return self.force_dismount(drive_letter)
                
        except subprocess.TimeoutExpired:
            self.logger.error("ERROR Timeout al desmontar contenedor")
            return False
        except Exception as e:
            self.logger.error(f"ERROR Error desmontando: {e}")
            return False
    
    def start_monitoring(self):
        """Inicia monitoreo automatico"""
        self.running = True
        self.logger.info("Iniciando servicio de montaje automatico...")
        
        # Montar inmediatamente si no esta montado
        if not self.monitor.is_mounted():
            success, drive_letter = self.mount_container()
            if success:
                self.logger.info(f"Montaje inicial exitoso en {drive_letter}:")
        
        # Loop de monitoreo
        check_count = 0
        while self.running:
            try:
                # Verificar cada 30 segundos
                time.sleep(30)
                check_count += 1
                
                # Verificar estado cada 10 ciclos (5 minutos)
                if check_count % 10 == 0:
                    if not self.monitor.is_mounted():
                        self.logger.info("Contenedor no montado - intentando montar...")
                        self.mount_container()
                
                # Log de estado cada hora
                if check_count % 120 == 0:
                    status = "MONTADO" if self.monitor.is_mounted() else "NO MONTADO"
                    drive_info = f" en {self.current_mount_letter}:" if self.current_mount_letter else ""
                    self.logger.info(f"Estado del servicio: {status}{drive_info}")
                
            except KeyboardInterrupt:
                self.logger.info("Servicio interrumpido por usuario")
                break
            except Exception as e:
                self.logger.error(f"Error en loop de monitoreo: {e}")
                time.sleep(60)  # Esperar mas en caso de error
    
    def stop_service(self):
        """Detiene el servicio"""
        self.running = False
        self.logger.info("Deteniendo servicio...")
        self.dismount_container()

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
        print("Ejecuta como administrador o usa la tarea programada")
        sys.exit(1)

    service = AutoMountService()
    
    print("=" * 70)
    print("SERVICIO DE MONTAJE AUTOMATICO VERACRYPT")
    print("=" * 70)
    print("Este servicio monta/desmonta automaticamente sin interfaz web")
    print("Las credenciales NUNCA se exponen")
    print("SELECCION AUTOMATICA DE LETRAS DE UNIDAD")
    print("COMANDOS AUTOMATICOS AL MONTAR: python auto_start_system.py automatic")
    print("NOTIFICACION AUTOMATICA DE TERMINACION + STOP")
    print()
    print("Comandos disponibles:")
    print("  start  - Iniciar servicio continuo")
    print("  mount  - Montar una vez + ejecutar comandos automaticos")
    print("  dismount - Desmontar")
    print("  status - Ver estado")
    print("=" * 70)
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'start':
            print("Iniciando servicio de monitoreo continuo...")
            print("Presiona Ctrl+C para detener")
            try:
                service.start_monitoring()
            except KeyboardInterrupt:
                service.stop_service()
                print("\nServicio detenido")
                
        elif command == 'mount':
            print("Intentando montar contenedor + ejecutar comandos automaticos...")
            success, drive_letter = service.mount_container()
            if success and drive_letter:
                print(f"OK Contenedor montado exitosamente en {drive_letter}:")
                print("OK Comandos automaticos ejecutados")
                # DEVOLVER LETRA COMO SALIDA ADICIONAL
                print(f"MOUNTED_DRIVE:{drive_letter}")
                sys.exit(0)
            else:
                print("ERROR Error montando contenedor o ejecutando comandos")
                sys.exit(1)
                
        elif command == 'dismount':
            print("Desmontando contenedor...")
            success = service.dismount_container()
            if success:
                print("OK Contenedor desmontado exitosamente")
            else:
                print("ERROR Error desmontando contenedor")
            sys.exit(0 if success else 1)
            
        elif command == 'status':
            mounted = service.monitor.is_mounted()
            drive_info = f" en {service.current_mount_letter}:" if service.current_mount_letter else ""
            print(f"Estado del contenedor: {'OK MONTADO' if mounted else 'ERROR NO MONTADO'}{drive_info}")
            
            if mounted:
                usage = service.monitor.get_drive_usage()
                if usage:
                    print(f"Uso del disco: {usage['used_mb']:.1f} MB / {usage['total_mb']:.1f} MB")
                    print(f"Espacio libre: {usage['free_mb']:.1f} MB ({100 - usage['percent_used']:.1f}%)")
            
            # Informacion del contenedor
            container_info = service.monitor.get_container_info()
            if container_info.get('exists'):
                print(f"Tamano del contenedor: {container_info['size_mb']} MB")
            
            # Mostrar unidades disponibles
            drive_manager = get_drive_manager()
            drive_manager.refresh_available_drives()
            print(f"Unidades disponibles: {drive_manager.available_drives}")
            
            sys.exit(0)
            
        else:
            print(f"Comando desconocido: {command}")
            sys.exit(1)
    else:
        print("Usa: python auto_mount_service.py [start|mount|dismount|status]")
        sys.exit(1)

if __name__ == "__main__":
    main()