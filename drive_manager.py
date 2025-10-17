#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
drive_manager.py
================
Gestor de letras de unidad disponibles para VeraCrypt
"""

import os
import string
import logging
from typing import List, Optional
import ctypes
from ctypes import wintypes

logger = logging.getLogger(__name__)

class DriveManager:
    """Gestor de unidades de disco disponibles"""
    
    def __init__(self):
        self.available_drives = self._get_available_drives()
    
    def _get_available_drives(self) -> List[str]:
        """Obtiene letras de unidad disponibles usando Windows API"""
        available = []
        
        # Letras posibles (C: a Z:)
        for letter in string.ascii_uppercase[2:]:  # Excluir A: y B:
            drive_path = f"{letter}:\\"
            if not os.path.exists(drive_path):
                available.append(letter)
        
        logger.info(f"Unidades disponibles: {available}")
        return available
    
    def get_next_available_drive(self, preferred: Optional[str] = None) -> Optional[str]:
        """
        Obtiene la siguiente unidad disponible
        Args:
            preferred: Letra preferida (si está disponible)
        """
        # Si hay una letra preferida y está disponible, usarla
        if preferred and preferred.upper() in self.available_drives:
            logger.info(f"Usando letra preferida disponible: {preferred}")
            return preferred.upper()
        
        # Orden de preferencia para letras
        preferred_order = ['Y', 'Z', 'X', 'W', 'V', 'U', 'T']
        
        # Buscar en orden de preferencia
        for letter in preferred_order:
            if letter in self.available_drives:
                logger.info(f"Usando letra preferencial: {letter}")
                return letter
        
        # Si no hay letras preferidas, usar la primera disponible
        if self.available_drives:
            first_available = self.available_drives[0]
            logger.info(f"Usando primera disponible: {first_available}")
            return first_available
        
        logger.error("No hay letras de unidad disponibles")
        return None
    
    def is_drive_available(self, drive_letter: str) -> bool:
        """Verifica si una letra de unidad está disponible"""
        drive_letter = drive_letter.upper().rstrip(':')
        return drive_letter in self.available_drives
    
    def reserve_drive(self, drive_letter: str) -> bool:
        """
        'Reserva' una unidad marcándola como no disponible
        Esto es lógico, no físico
        """
        drive_letter = drive_letter.upper().rstrip(':')
        if drive_letter in self.available_drives:
            self.available_drives.remove(drive_letter)
            logger.info(f"Unidad {drive_letter} reservada")
            return True
        return False
    
    def refresh_available_drives(self):
        """Actualiza la lista de unidades disponibles"""
        self.available_drives = self._get_available_drives()
        logger.info(f"Unidades disponibles actualizadas: {self.available_drives}")

# Instancia global
_drive_manager_instance: Optional[DriveManager] = None

def get_drive_manager() -> DriveManager:
    """Obtiene instancia singleton del drive manager"""
    global _drive_manager_instance
    if _drive_manager_instance is None:
        _drive_manager_instance = DriveManager()
    return _drive_manager_instance