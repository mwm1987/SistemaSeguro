#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
start_container_system.py
=========================
Script mejorado para iniciar el sistema después del montaje
"""

import os
import sys
import time
import logging
import subprocess
from pathlib import Path

def setup_logging():
    """Configura logging"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('container_start.log', encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger('ContainerStart')

def wait_for_drive_ready(drive_letter, max_attempts=30, delay=2):
    """Espera a que la unidad esté completamente accesible"""
    logger = logging.getLogger('ContainerStart')
    drive_path = f"{drive_letter}:\\"
    
    for attempt in range(max_attempts):
        try:
            if os.path.exists(drive_path):
                # Intentar listar el contenido
                contents = os.listdir(drive_path)
                logger.info(f"Unidad {drive_letter}: lista y accesible. Contenido: {contents}")
                return True
            else:
                logger.info(f"Intento {attempt + 1}: Unidad {drive_letter}: no existe aún")
        except Exception as e:
            logger.info(f"Intento {attempt + 1}: Unidad {drive_letter}: error de acceso: {e}")
        
        if attempt < max_attempts - 1:
            time.sleep(delay)
    
    logger.error(f"Unidad {drive_letter}: nunca estuvo accesible")
    return False

def main():
    logger = setup_logging()
    
    if len(sys.argv) != 2:
        logger.error("Uso: python start_container_system.py <drive_letter>")
        sys.exit(1)
    
    drive_letter = sys.argv[1].upper().rstrip(':')
    
    logger.info(f"Iniciando sistema en unidad {drive_letter}:")
    
    # Esperar a que la unidad esté lista
    if not wait_for_drive_ready(drive_letter):
        sys.exit(1)
    
    # Cambiar a la unidad montada
    container_path = f"{drive_letter}:\\"
    notificaciones_path = os.path.join(container_path, "NotificacionesBD")
    
    if not os.path.exists(notificaciones_path):
        logger.error(f"No se encuentra NotificacionesBD en {drive_letter}:")
        sys.exit(1)
    
    # Ejecutar el sistema principal
    os.chdir(notificaciones_path)
    
    if os.path.exists("auto_start_system.py"):
        logger.info("Ejecutando: python auto_start_system.py start")
        try:
            process = subprocess.Popen([
                'python', 'auto_start_system.py', 'start'
            ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            
            # Esperar un poco para ver si inicia correctamente
            time.sleep(10)
            
            if process.poll() is None:
                logger.info("Sistema iniciado correctamente")
            else:
                stdout, stderr = process.communicate()
                logger.error(f"Error iniciando sistema: {stderr}")
                
        except Exception as e:
            logger.error(f"Error ejecutando sistema: {e}")
    else:
        logger.error("No se encuentra auto_start_system.py")

if __name__ == "__main__":
    main()