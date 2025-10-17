#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AUTO_MOUNT_EXECUTOR.py - Ejecuta automáticamente al montar contenedor VeraCrypt
================================================================================
Ejecuta: python auto_start_system.py start
"""

import os
import sys
import time
import logging
import subprocess
from pathlib import Path
from datetime import datetime

# CONFIGURACIÓN
CONTAINER_DRIVE = "Y:"  # Cambia según tu letra de unidad
SYSTEM_SCRIPT = "auto_start_system.py"
CHECK_INTERVAL = 5  # Segundos entre verificaciones

def setup_logging():
    """Configura el sistema de logs"""
    log_file = Path.home() / "mount_executor.log"
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger('AutoMountExecutor')

def is_container_mounted():
    """Verifica si el contenedor está montado y tiene el archivo"""
    if not os.path.exists(CONTAINER_DRIVE):
        return False
    
    # Verificar que existe el script del sistema
    system_script_path = Path(CONTAINER_DRIVE) / SYSTEM_SCRIPT
    return system_script_path.exists()

def ejecutar_sistema_automaticamente():
    """Ejecuta el sistema automáticamente cuando se detecta el montaje"""
    logger = logging.getLogger('AutoMountExecutor')
    
    try:
        logger.info(" DETECTADO CONTENEDOR MONTADO - VERIFICANDO SISTEMA...")
        
        # Verificar que el script existe
        system_script_path = Path(CONTAINER_DRIVE) / SYSTEM_SCRIPT
        if not system_script_path.exists():
            logger.error(f" No se encuentra {SYSTEM_SCRIPT} en {CONTAINER_DRIVE}")
            return False
        
        logger.info(f" Sistema encontrado: {system_script_path}")
        
        # EJECUTAR EL COMANDO CORRECTO: python auto_start_system.py start
        logger.info(" INICIANDO SISTEMA: python auto_start_system.py start")
        
        # Usar Popen para ejecutar en segundo plano
        process = subprocess.Popen([
            'python', SYSTEM_SCRIPT, 'start'
        ], cwd=CONTAINER_DRIVE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        # Esperar a que inicie (30 segundos)
        logger.info(" Esperando inicio del sistema (30 segundos)...")
        
        for i in range(6):  # 6 * 5 segundos = 30 segundos
            time.sleep(5)
            if process.poll() is not None:
                break
            logger.info(f" Esperando... {i*5} segundos")
        
        # Verificar estado del proceso
        if process.poll() is None:
            logger.info(" Sistema iniciado correctamente y ejecutándose")
            logger.info(" Servicios activos:")
            logger.info("   - WhatsApp Server (puerto 3001)")
            logger.info("   - Servidor Web (puerto 5002)") 
            logger.info("   - Sincronizador DBF")
            logger.info("   - Ejecutor de Notificaciones")
            logger.info(f" Panel web disponible en: http://localhost:5002")
        else:
            # El proceso terminó - verificar resultado
            stdout, stderr = process.communicate()
            if process.returncode == 0:
                logger.info(" Sistema ejecutado y completado correctamente")
            else:
                logger.error(f" Error ejecutando sistema (código: {process.returncode})")
                if stderr:
                    logger.error(f" Detalles error: {stderr}")
                return False
        
        return True
        
    except Exception as e:
        logger.error(f" Error en ejecución automática: {e}")
        import traceback
        logger.error(f" Traceback: {traceback.format_exc()}")
        return False

def verificar_sistema_activo():
    """Verifica si el sistema ya está ejecutándose"""
    try:
        # Verificar si los puertos están en uso
        result = subprocess.run([
            'netstat', '-an'
        ], capture_output=True, text=True, timeout=10)
        
        puertos_activos = []
        if ':3001' in result.stdout:
            puertos_activos.append('WhatsApp (3001)')
        if ':5002' in result.stdout:
            puertos_activos.append('Web (5002)')
            
        return puertos_activos
    except:
        return []

def main():
    """Función principal del ejecutor automático"""
    logger = setup_logging()
    
    logger.info("=" * 70)
    logger.info("   EJECUTOR AUTOMÁTICO VERA CRYPT")
    logger.info("=" * 70)
    logger.info(f"Contenedor: {CONTAINER_DRIVE}")
    logger.info(f"Comando: python {SYSTEM_SCRIPT} start")
    logger.info(f"Verificación cada: {CHECK_INTERVAL} segundos")
    logger.info("=" * 70)
    logger.info("Este monitor:")
    logger.info(" Detecta automáticamente el montaje del contenedor")
    logger.info(" Verifica que exista auto_start_system.py") 
    logger.info(" Ejecuta: python auto_start_system.py start")
    logger.info(" Inicia todos los servicios automáticamente")
    logger.info("=" * 70)
    
    # Verificar si ya está montado al iniciar
    if is_container_mounted():
        logger.info(" Contenedor ya montado - verificando sistema...")
        servicios_activos = verificar_sistema_activo()
        if servicios_activos:
            logger.info(f" Sistema ya activo - Puertos: {', '.join(servicios_activos)}")
        else:
            logger.info(" Sistema no activo - ejecutando automáticamente...")
            ejecutar_sistema_automaticamente()
    
    logger.info(" Iniciando monitoreo continuo...")
    logger.info("=" * 70)
    
    estado_anterior = False
    ejecucion_actual = False
    
    try:
        while True:
            montado_actualmente = is_container_mounted()
            
            # DETECTAR NUEVO MONTAJE
            if montado_actualmente and not estado_anterior and not ejecucion_actual:
                logger.info(" NUEVO MONTAJE DETECTADO - INICIANDO EJECUCIÓN...")
                ejecucion_actual = True
                
                # Pequeña pausa para asegurar que el sistema de archivos esté listo
                time.sleep(3)
                
                if ejecutar_sistema_automaticamente():
                    logger.info(" EJECUCIÓN AUTOMÁTICA COMPLETADA - Servicios activos")
                else:
                    logger.error(" EJECUCIÓN AUTOMÁTICA FALLÓ")
                
                ejecucion_actual = False
            
            # DETECTAR DESMONTAJE
            elif not montado_actualmente and estado_anterior:
                logger.info(" Contenedor desmontado - servicios detenidos")
            
            estado_anterior = montado_actualmente
            
            # Mostrar estado periódicamente (cada 30 segundos)
            if int(time.time()) % 30 == 0:
                if ejecucion_actual:
                    logger.info(" Estado: Ejecución en curso...")
                elif montado_actualmente:
                    servicios = verificar_sistema_activo()
                    if servicios:
                        logger.info(f" Estado: Contenedor montado - Servicios: {', '.join(servicios)}")
                    else:
                        logger.info("  Estado: Contenedor montado - Sistema inactivo")
                else:
                    logger.info("  Estado: Esperando montaje del contenedor")
            
            time.sleep(CHECK_INTERVAL)
            
    except KeyboardInterrupt:
        logger.info(" Monitor detenido por el usuario")
    except Exception as e:
        logger.error(f" Error crítico: {e}")
    finally:
        logger.info(" Ejecutor automático finalizado")

if __name__ == "__main__":
    main()
    