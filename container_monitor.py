#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
container_monitor.py
====================
Monitor de integridad y estado del contenedor VeraCrypt
"""

import hashlib
import os
import shutil
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, Tuple
import logging

logger = logging.getLogger(__name__)


class ContainerMonitor:
    """Monitor de integridad y estado del contenedor"""
    
    HASH_FILE = "container_hash.json"
    
    def __init__(self, container_path: str, mount_letter: str = "Y"):
        self.container_path = Path(container_path)
        self.mount_letter = mount_letter.rstrip(':')
        self.hash_file = Path("C:\\SistemaSeguro") / self.HASH_FILE
    
    def update_mount_letter(self, new_letter: str):
        """Actualiza la letra de montaje - NUEVO"""
        old_letter = self.mount_letter
        self.mount_letter = new_letter.rstrip(':')
        logger.info(f"Letra de montaje actualizada: {old_letter} -> {self.mount_letter}")
    
    def calculate_file_hash(self, chunk_size: int = 8192) -> str:
        """
        Calcula SHA-256 del archivo del contenedor
        Lee por bloques para no cargar todo en memoria
        """
        try:
            sha256 = hashlib.sha256()
            
            with open(self.container_path, 'rb') as f:
                while True:
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break
                    sha256.update(chunk)
            
            return sha256.hexdigest()
            
        except Exception as e:
            logger.error(f"Error calculando hash: {e}")
            raise
    
    def save_baseline_hash(self) -> str:
        """Guarda el hash actual como línea base"""
        try:
            current_hash = self.calculate_file_hash()
            
            baseline = {
                'hash': current_hash,
                'timestamp': datetime.now().isoformat(),
                'file_size': self.container_path.stat().st_size,
                'file_path': str(self.container_path),
                'mount_letter': self.mount_letter  # NUEVO: Incluir letra de montaje
            }
            
            with open(self.hash_file, 'w', encoding='utf-8') as f:
                json.dump(baseline, f, indent=2)
            
            logger.info(f"Línea base guardada: {current_hash[:16]}... (unidad: {self.mount_letter})")
            return current_hash
            
        except Exception as e:
            logger.error(f"Error guardando línea base: {e}")
            raise
    
    def verify_integrity(self) -> Tuple[bool, Optional[str]]:
        """
        Verifica integridad del contenedor contra la línea base
        
        Returns:
            Tuple[bool, Optional[str]]: (integrity_ok, error_message)
        """
        try:
            if not self.hash_file.exists():
                logger.warning("No existe línea base. Creándola...")
                self.save_baseline_hash()
                return True, None
            
            # Leer línea base
            with open(self.hash_file, 'r', encoding='utf-8') as f:
                baseline = json.load(f)
            
            baseline_hash = baseline['hash']
            current_hash = self.calculate_file_hash()
            
            if current_hash != baseline_hash:
                error_msg = (
                    f" ALERTA: Contenedor modificado externamente!\n"
                    f"Hash esperado: {baseline_hash[:16]}...\n"
                    f"Hash actual:   {current_hash[:16]}...\n"
                    f"Unidad: {self.mount_letter}"
                )
                logger.critical(error_msg)
                return False, error_msg
            
            logger.debug(f"Integridad del contenedor verificada ✓ (unidad: {self.mount_letter})")
            return True, None
            
        except Exception as e:
            error_msg = f"Error verificando integridad: {e}"
            logger.error(error_msg)
            return False, error_msg
    
    def get_container_info(self) -> Dict:
        """Obtiene información del contenedor"""
        try:
            stat = self.container_path.stat()
            
            return {
                'path': str(self.container_path),
                'exists': True,
                'size_bytes': stat.st_size,
                'size_mb': round(stat.st_size / (1024 * 1024), 2),
                'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'accessed': datetime.fromtimestamp(stat.st_atime).isoformat(),
                'mount_letter': self.mount_letter  # NUEVO: Incluir letra
            }
            
        except FileNotFoundError:
            return {
                'path': str(self.container_path),
                'exists': False,
                'error': 'Contenedor no encontrado',
                'mount_letter': self.mount_letter  # NUEVO: Incluir letra incluso si no existe
            }
        except Exception as e:
            return {
                'path': str(self.container_path),
                'exists': False,
                'error': str(e),
                'mount_letter': self.mount_letter  # NUEVO: Incluir letra incluso si error
            }
    
    def is_mounted(self) -> bool:
        """Verifica si el contenedor está montado"""
        drive_path = f"{self.mount_letter}:\\"
        return os.path.exists(drive_path)
    
    def get_drive_usage(self) -> Optional[Dict]:
        """Obtiene uso de espacio en la unidad montada"""
        try:
            if not self.is_mounted():
                return None
            
            drive_path = f"{self.mount_letter}:\\"
            usage = shutil.disk_usage(drive_path)
            
            return {
                'total_bytes': usage.total,
                'used_bytes': usage.used,
                'free_bytes': usage.free,
                'total_mb': round(usage.total / (1024 * 1024), 2),
                'used_mb': round(usage.used / (1024 * 1024), 2),
                'free_mb': round(usage.free / (1024 * 1024), 2),
                'percent_used': round((usage.used / usage.total) * 100, 2),
                'drive_letter': self.mount_letter  # NUEVO: Incluir letra
            }
            
        except Exception as e:
            logger.error(f"Error obteniendo uso de disco ({self.mount_letter}): {e}")
            return None
    
    def get_mount_duration(self, mount_time: Optional[datetime] = None) -> Optional[timedelta]:
        """
        Calcula tiempo que lleva montado el contenedor
        mount_time debe ser proporcionado externamente
        """
        if not self.is_mounted() or not mount_time:
            return None
        
        return datetime.now() - mount_time
    
    def should_auto_dismount(self, mount_time: datetime, 
                            max_hours: int = 8) -> bool:
        """
        Determina si el contenedor debe desmontarse por inactividad
        
        Args:
            mount_time: Momento en que se montó
            max_hours: Horas máximas antes de auto-dismount
        """
        if not self.is_mounted():
            return False
        
        duration = self.get_mount_duration(mount_time)
        if not duration:
            return False
        
        return duration > timedelta(hours=max_hours)
    
    def backup_container(self, backup_dir: str = "C:\\SistemaSeguro\\backups") -> Optional[str]:
        """
        Crea backup del contenedor
        
        Returns:
            Path del backup o None si falla
        """
        try:
            if self.is_mounted():
                logger.warning(f"Contenedor montado en {self.mount_letter}:. Se recomienda desmontarlo antes del backup")
            
            backup_path = Path(backup_dir)
            backup_path.mkdir(parents=True, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = backup_path / f"container_backup_{timestamp}.hc"
            
            logger.info(f"Creando backup desde {self.mount_letter}: -> {backup_file.name}...")
            
            # Copiar archivo
            shutil.copy2(self.container_path, backup_file)
            
            # Verificar copia
            original_hash = self.calculate_file_hash()
            
            # Temporalmente cambiar container_path para calcular hash del backup
            original_container = self.container_path
            self.container_path = backup_file
            backup_hash = self.calculate_file_hash()
            self.container_path = original_container
            
            if original_hash != backup_hash:
                backup_file.unlink()
                raise Exception("Verificación de backup falló")
            
            logger.info(f" Backup creado exitosamente: {backup_file}")
            
            return str(backup_file)
            
        except Exception as e:
            logger.error(f"Error creando backup ({self.mount_letter}): {e}")
            return None
    
    def cleanup_old_backups(self, backup_dir: str = "C:\\SistemaSeguro\\backups",
                           keep_days: int = 30, keep_min: int = 3) -> int:
        """
        Limpia backups antiguos
        
        Args:
            backup_dir: Directorio de backups
            keep_days: Mantener backups de últimos N días
            keep_min: Mantener mínimo N backups (incluso si son viejos)
        
        Returns:
            Cantidad de backups eliminados
        """
        try:
            backup_path = Path(backup_dir)
            if not backup_path.exists():
                return 0
            
            # Obtener todos los backups ordenados por fecha (más reciente primero)
            backups = sorted(
                backup_path.glob("container_backup_*.hc"),
                key=lambda x: x.stat().st_mtime,
                reverse=True
            )
            
            if len(backups) <= keep_min:
                logger.info(f"Solo hay {len(backups)} backups, no se elimina ninguno")
                return 0
            
            cutoff = datetime.now() - timedelta(days=keep_days)
            deleted = 0
            
            # Mantener los keep_min más recientes
            for backup in backups[keep_min:]:
                backup_time = datetime.fromtimestamp(backup.stat().st_mtime)
                
                if backup_time < cutoff:
                    size_mb = backup.stat().st_size / (1024 * 1024)
                    backup.unlink()
                    deleted += 1
                    logger.info(
                        f"Backup antiguo eliminado: {backup.name} "
                        f"({size_mb:.2f} MB, {(datetime.now() - backup_time).days} días)"
                    )
            
            return deleted
            
        except Exception as e:
            logger.error(f"Error limpiando backups: {e}")
            return 0
    
    def get_status_report(self, mount_time: Optional[datetime] = None) -> Dict:
        """Genera reporte completo del estado"""
        report = {
            'timestamp': datetime.now().isoformat(),
            'container': self.get_container_info(),
            'mounted': self.is_mounted(),
            'integrity_check': None,
            'drive_usage': None,
            'mount_duration': None,
            'current_mount_letter': self.mount_letter  # NUEVO: Incluir en reporte
        }
        
        # Verificar integridad
        integrity_ok, error_msg = self.verify_integrity()
        report['integrity_check'] = {
            'passed': integrity_ok,
            'error': error_msg
        }
        
        # Uso de disco si está montado
        if report['mounted']:
            report['drive_usage'] = self.get_drive_usage()
            
            if mount_time:
                duration = self.get_mount_duration(mount_time)
                if duration:
                    report['mount_duration'] = {
                        'seconds': int(duration.total_seconds()),
                        'formatted': str(duration).split('.')[0]
                    }
        
        return report


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Prueba del monitor
    monitor = ContainerMonitor("C:\\SistemaSeguro\\secure_container.hc")
    
    print("Monitor de Contenedor VeraCrypt")
    print("=" * 50)
    
    print(f"\nLetra de montaje actual: {monitor.mount_letter}")
    
    print("\n1. Información del contenedor:")
    info = monitor.get_container_info()
    for key, value in info.items():
        print(f"   {key}: {value}")
    
    print("\n2. Verificando integridad...")
    integrity, error = monitor.verify_integrity()
    if integrity:
        print("    Integridad OK")
    else:
        print(f"    {error}")
    
    print("\n3. Estado de montaje:")
    if monitor.is_mounted():
        print(f"    Contenedor montado en {monitor.mount_letter}:")
        usage = monitor.get_drive_usage()
        if usage:
            print(f"   Usado: {usage['used_mb']} MB de {usage['total_mb']} MB "
                  f"({usage['percent_used']}%)")
    else:
        print(f"    Contenedor no montado en {monitor.mount_letter}:")
    
    print("\n4. Probando cambio de letra...")
    monitor.update_mount_letter("Z")
    print(f"   Nueva letra: {monitor.mount_letter}")
    
    print("\n5. Reporte completo:")
    report = monitor.get_status_report()
    print(json.dumps(report, indent=2, ensure_ascii=False))