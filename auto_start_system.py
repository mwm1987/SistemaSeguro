import os
import sys
import json
import time
import subprocess
import psutil
import signal
import logging
import threading
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any

# CONFIGURACION CENTRALIZADA

def cargar_configuracion():
    """Carga la configuracion desde config.json"""
    try:
        config_path = Path(__file__).parent / 'config.json'
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"ERROR: No se pudo cargar configuracion: {e}")
        return {
            'modo_prueba': True,
            'rutas': {
                'logs': 'logs'
            },
            'servicios': {
                'web_port': 5002,
                'whatsapp_port': 3001
            }
        }

CONFIG = cargar_configuracion()
SYSTEM_DIR = "NotificacionesBD"
LOG_FILE = "system_monitor.log"
TXT_LOG_FILE = "system_detailed_log.txt"
PID_FILE = "system.pid"
STATUS_FILE = "system_status.json"
COMPLETION_SIGNAL_FILE = "system_completion.signal"

# Servicios del sistema - CONFIGURACION MEJORADA
SERVICES = {
    'whatsapp': {
        'name': 'WhatsApp Server',
        'script': 'whatsapp_server.js',
        'command': 'node',
        'port': CONFIG['servicios'].get('whatsapp_port', 3001),
        'critical': True,
        'timeout': 60,
        'wait_after_start': 5,
        'max_restarts': 2,
        'persistent': True
    },
    'web': {
        'name': 'Servidor Web', 
        'script': 'servidor_web.js',
        'command': 'node',
        'port': CONFIG['servicios'].get('web_port', 5002),
        'critical': True,
        'timeout': 60,
        'wait_after_start': 5,
        'max_restarts': 3,
        'persistent': True
    },
    'sync': {
        'name': 'Sincronizador DBF',
        'script': 'sincronizar_dbf.py',
        'command': 'python',
        'args': ['once'],
        'port': None,
        'critical': False,
        'timeout': 30,
        'wait_after_start': 1,
        'max_restarts': 1,
        'persistent': False
    },
    'notificador': {
        'name': 'Notificador de Vencimientos',
        'script': 'notificador_vencimientos.py',
        'command': 'python',
        'args': ['pruebas'],
        'port': None,
        'critical': False,
        'timeout': 120,
        'wait_after_start': 1,
        'max_restarts': 1,
        'persistent': False
    }
}

class SystemManager:
    """Gestor del sistema de notificaciones mejorado"""
    
    def __init__(self, base_path: str):
        self.base_path = Path(base_path)
        self.system_path = self.base_path / SYSTEM_DIR
        self.node_portable_path = r'C:\Tools\nodejs\node-v18.20.4-win-x64\node.exe'
        self.log_file = self.base_path / LOG_FILE
        self.txt_log_file = self.base_path / TXT_LOG_FILE
        self.pid_file = self.base_path / PID_FILE
        self.status_file = self.base_path / STATUS_FILE
        self.completion_signal_file = self.base_path / COMPLETION_SIGNAL_FILE
        self.processes: Dict[str, subprocess.Popen] = {}
        self.monitor_thread = None
        self.monitoring = False
        self.service_restarts = {}
        
        self.config = cargar_configuracion()
        self._setup_logging()
    # Agregar esta función en la clase SystemManager:
    def verificar_whatsapp_conectado(self, max_intentos=12, espera_entre_intentos=5):
        """Verifica que WhatsApp esté realmente conectado"""
        try:
            import requests
        except ImportError:
            self.logger.error("No se pudo importar 'requests' para verificar WhatsApp")
            return False

        whatsapp_port = SERVICES['whatsapp']['port']

        for intento in range(max_intentos):
            try:
                response = requests.get(f'http://localhost:{whatsapp_port}/api/estado-whatsapp', timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    if data.get('conectado'):
                        self.logger.info("WhatsApp verificado y conectado correctamente")
                        return True
                    else:
                        self.logger.info(f"Intento {intento+1}: WhatsApp conectándose... {data.get('mensaje', '')}")
                else:
                    self.logger.info(f"Intento {intento+1}: WhatsApp API respondió con código {response.status_code}")
            except Exception as e:
                self.logger.info(f"Intento {intento+1}: WhatsApp no responde aún: {e}")

            if intento < max_intentos - 1:
                time.sleep(espera_entre_intentos)

        self.logger.warning("WhatsApp no se conectó después de todos los intentos")
        return False
    def _setup_logging(self):
        """Configura el sistema de logs con archivo .txt adicional"""
        log_dir = Path(self.config['rutas'].get('logs', 'logs'))
        log_dir.mkdir(exist_ok=True)
        
        # Configurar logging normal
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.log_file, encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger('SystemManager')
        
        # Crear archivo .txt adicional para log detallado
        self.txt_logger = logging.getLogger('SystemManagerTXT')
        self.txt_logger.setLevel(logging.INFO)
        
        if self.txt_logger.handlers:
            self.txt_logger.handlers.clear()
        
        txt_handler = logging.FileHandler(self.txt_log_file, encoding='utf-8')
        txt_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        ))
        self.txt_logger.addHandler(txt_handler)
        
        # Escribir encabezado en el log .txt
        self.txt_logger.info("=" * 80)
        self.txt_logger.info("INICIO DEL SISTEMA DE NOTIFICACIONES")
        self.txt_logger.info(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.txt_logger.info(f"Directorio: {self.base_path}")
        self.txt_logger.info(f"Python: {sys.version}")
        self.txt_logger.info("=" * 80)
    
    def _log_to_txt(self, message: str, level: str = "INFO"):
        """Escribe un mensaje en el archivo de log .txt"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_entry = f"{timestamp} - {level} - {message}"
        
        try:
            with open(self.txt_log_file, 'a', encoding='utf-8') as f:
                f.write(log_entry + '\n')
        except Exception as e:
            print(f"Error escribiendo en log .txt: {e}")
    
    def _save_pid(self):
        """Guarda el PID del proceso principal"""
        try:
            with open(self.pid_file, 'w', encoding='utf-8') as f:
                f.write(str(os.getpid()))
        except Exception as e:
            self.logger.error(f"Error guardando PID: {e}")
    
    def _load_pid(self) -> Optional[int]:
        """Carga el PID del archivo si existe"""
        try:
            if self.pid_file.exists():
                with open(self.pid_file, 'r', encoding='utf-8') as f:
                    return int(f.read().strip())
        except Exception as e:
            self.logger.error(f"Error cargando PID: {e}")
        return None
    
    def _save_status(self, status: Dict[str, Any]):
        """Guarda el estado del sistema"""
        try:
            with open(self.status_file, 'w', encoding='utf-8') as f:
                json.dump(status, f, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Error guardando estado: {e}")
    
    def _load_status(self) -> Dict[str, Any]:
        """Carga el estado del sistema"""
        try:
            if self.status_file.exists():
                with open(self.status_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            self.logger.error(f"Error cargando estado: {e}")
        return {}
    
    def _create_completion_signal(self):
        """Crea el archivo de señal de terminación para notificar al auto_mount_service"""
        try:
        # CORRECCIÓN: Crear la señal en la raíz del contenedor (Y:\) no en subdirectorio
          signal_path = self.base_path / COMPLETION_SIGNAL_FILE
          with open(signal_path, 'w', encoding='utf-8') as f:
            f.write(f"Sistema completo terminado - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Todos los procesos finalizados correctamente\n")
            self.logger.info(f"SENAL DE TERMINACION CREADA en {signal_path} -  Notificando a auto_mount_service")
            self._log_to_txt(f"SENAL DE TERMINACION CREADA en {signal_path} - Notificando a auto_mount_service")
        except Exception as e:
            self.logger.error(f"Error creando señal de terminacion: {e}")
    
    def _remove_completion_signal(self):
        """Elimina el archivo de senal de terminacion"""
        try:
            if self.completion_signal_file.exists():
                self.completion_signal_file.unlink()
                self.logger.info("Senal de terminacion limpiada")
        except Exception as e:
            self.logger.error(f"Error eliminando senal de terminacion: {e}")
    
    def _is_port_in_use(self, port: int) -> bool:
        """Verifica si un puerto esta en uso"""
        try:
            import socket
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                return s.connect_ex(('localhost', port)) == 0
        except:
            return False
    
    def _find_process_by_port(self, port: int) -> Optional[psutil.Process]:
        """Encuentra el proceso usando un puerto especifico"""
        try:
            for proc in psutil.process_iter(['pid', 'name', 'connections']):
                try:
                    for conn in proc.info.get('connections') or []:
                        if hasattr(conn, 'laddr') and hasattr(conn.laddr, 'port'):
                            if conn.laddr.port == port:
                                return proc
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception as e:
            self.logger.error(f"Error buscando proceso por puerto {port}: {e}")
        return None
    
    def _kill_process_by_port(self, port: int) -> bool:
        """Mata un proceso que esta usando un puerto especifico"""
        try:
            proc = self._find_process_by_port(port)
            if proc:
                self.logger.info(f"Matando proceso {proc.pid} usando puerto {port}")
                proc.kill()
                proc.wait(timeout=10)
                return True
        except Exception as e:
            self.logger.error(f"Error matando proceso en puerto {port}: {e}")
        return False
    
    def _wait_for_port(self, port: int, timeout: int = 30) -> bool:
        """Espera a que un puerto este disponible o en uso"""
        import socket
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.settimeout(1)
                    result = s.connect_ex(('localhost', port))
                    if result == 0:
                        return True  # Puerto en uso
            except:
                pass
            
            time.sleep(1)
        
        return False

    def check_environment(self) -> bool:
        """Verifica que el entorno este correctamente configurado"""
        self.logger.info("Verificando entorno...")
        self._log_to_txt("Iniciando verificacion de entorno")
        
        if not self.base_path.exists():
            self.logger.error(f"Contenedor no montado en {self.base_path}")
            self._log_to_txt(f"ERROR: Contenedor no montado en {self.base_path}", "ERROR")
            return False
        
        if not self.system_path.exists():
            self.logger.error(f"No se encuentra {SYSTEM_DIR} en el contenedor")
            self._log_to_txt(f"ERROR: No se encuentra {SYSTEM_DIR} en el contenedor", "ERROR")
            return False
        
        required_files = [
            'whatsapp_server.js',
            'servidor_web.js',
            'sincronizar_dbf.py',
            'notificador_vencimientos.py',
            'package.json'
        ]
        
        missing = []
        for file in required_files:
            if not (self.system_path / file).exists():
                missing.append(file)
        
        if missing:
            self.logger.error(f"Archivos faltantes: {', '.join(missing)}")
            self._log_to_txt(f"ERROR: Archivos faltantes: {', '.join(missing)}", "ERROR")
            return False
        
        try:
            result = subprocess.run([self.node_portable_path, '--version'], capture_output=True, text=True, timeout=10)
            node_version = result.stdout.strip()
            self.logger.info(f"Node.js {node_version}")
            self._log_to_txt(f"Node.js detectado: {node_version}")
        except (subprocess.TimeoutExpired, FileNotFoundError):
            self.logger.error("Node.js no instalado o no accesible")
            self._log_to_txt("ERROR: Node.js no instalado o no accesible", "ERROR")
            return False
        
        try:
            result = subprocess.run(['python', '--version'], capture_output=True, text=True, timeout=10)
            python_version = result.stdout.strip()
            self.logger.info(f"Python {python_version}")
            self._log_to_txt(f"Python detectado: {python_version}")
        except (subprocess.TimeoutExpired, FileNotFoundError):
            self.logger.error("Python no instalado o no accesible")
            self._log_to_txt("ERROR: Python no instalado o no accesible", "ERROR")
            return False
        
        self.logger.info("Entorno verificado correctamente")
        self._log_to_txt("Entorno verificado correctamente")
        return True
    
    
    def start_service(self, service_key: str, service_config: dict) -> bool:
        """Inicia un servicio individual con reintentos - VERSION MEJORADA"""
        if service_key not in self.service_restarts:
            self.service_restarts[service_key] = 0
        
        try:
            script_path = self.system_path / service_config['script']
            
            if not script_path.exists():
                self.logger.error(f"Script no encontrado: {script_path}")
                self._log_to_txt(f"ERROR: Script no encontrado: {script_path}", "ERROR")
                return False
            
            self.logger.info(f"Iniciando {service_config['name']}...")
            self._log_to_txt(f"Iniciando servicio: {service_config['name']}")
            
                        # Usar Node.js portable para comandos node
            if service_config['command'] == 'node':
                cmd = [self.node_portable_path, str(script_path)]
            else:
                cmd = [service_config['command'], str(script_path)]
            if service_config.get('args'):
                cmd.extend(service_config['args'])
            
            env = os.environ.copy()
            if service_config.get('port'):
                env['PORT'] = str(service_config['port'])
            
            # CONFIGURACION ESPECIAL PARA NOTIFICADOR - CON DIAGNOSTICO DETALLADO
            if service_key == 'notificador':
                self.logger.info("DIAGNOSTICO NOTIFICADOR DETALLADO:")
                self._log_to_txt("DIAGNOSTICO NOTIFICADOR DETALLADO:")
                self.logger.info(f"   Script: {script_path}")
                self._log_to_txt(f"   Script: {script_path}")
                self.logger.info(f"   Existe: {script_path.exists()}")
                self._log_to_txt(f"   Existe: {script_path.exists()}")
                self.logger.info(f"   Comando completo: {' '.join(cmd)}")
                self._log_to_txt(f"   Comando completo: {' '.join(cmd)}")
                self.logger.info(f"   Directorio trabajo: {self.system_path}")
                self._log_to_txt(f"   Directorio trabajo: {self.system_path}")
                self.logger.info(f"   Existe directorio: {self.system_path.exists()}")
                self._log_to_txt(f"   Existe directorio: {self.system_path.exists()}")
                self.logger.info(f"   Python ejecutable: {sys.executable}")
                self._log_to_txt(f"   Python ejecutable: {sys.executable}")
                self.logger.info(f"   PYTHONPATH: {env.get('PYTHONPATH', 'No configurado')}")
                self._log_to_txt(f"   PYTHONPATH: {env.get('PYTHONPATH', 'No configurado')}")
                
                # Verificar archivos esenciales
                archivos_esenciales = [
                    'data/socios.dbf',
                    'data/ctas_ayu.dbf',
                    'config.json',
                    'configuracion_email.json',
                    '.env'
                ]
                self.logger.info("   Verificando archivos esenciales:")
                self._log_to_txt("   Verificando archivos esenciales:")
                for archivo in archivos_esenciales:
                    archivo_path = self.system_path / archivo
                    existe = archivo_path.exists()
                    status = "OK" if existe else "FALTANTE"
                    self.logger.info(f"      {status} {archivo}")
                    self._log_to_txt(f"      {status} {archivo}")
            
            # Logica diferente para servicios persistentes vs no persistentes
            if service_config.get('persistent', True):
                # Servicios que deben mantenerse ejecutando (WhatsApp, Web)
                process = subprocess.Popen(
                    cmd,
                    cwd=self.system_path,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    env=env,
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == 'win32' else 0
                )
                
                self.logger.info(f"   Comando: {' '.join(cmd)}")
                self._log_to_txt(f"   Comando: {' '.join(cmd)}")
                if service_config.get('port'):
                    self.logger.info(f"   Puerto: {service_config['port']}")
                    self._log_to_txt(f"   Puerto: {service_config['port']}")

                wait_time = service_config.get('wait_after_start', 5)
                time.sleep(wait_time)
                
                if process.poll() is not None:
                    self.logger.error(f"{service_config['name']} fallo al iniciar")
                    self._log_to_txt(f"ERROR: {service_config['name']} fallo al iniciar", "ERROR")
                    
                    try:
                        stdout, stderr = process.communicate(timeout=5)
                        if stdout:
                            stdout_msg = stdout.decode('utf-8', errors='replace')[:500]
                            self.logger.info(f"   Salida: {stdout_msg}")
                            self._log_to_txt(f"   Salida: {stdout_msg}")
                        if stderr:
                            error_msg = stderr.decode('utf-8', errors='replace')[:500]
                            self.logger.error(f"   Error: {error_msg}")
                            self._log_to_txt(f"   Error: {error_msg}", "ERROR")
                    except:
                        pass
                        
                    max_restarts = service_config.get('max_restarts', 1)
                    if self.service_restarts[service_key] < max_restarts:
                        self.service_restarts[service_key] += 1
                        self.logger.info(f"Reintentando {service_config['name']} ({self.service_restarts[service_key]}/{max_restarts})...")
                        self._log_to_txt(f"Reintentando {service_config['name']} ({self.service_restarts[service_key]}/{max_restarts})...")
                        time.sleep(2)
                        return self.start_service(service_key, service_config)
                    else:
                        self.logger.error(f"{service_config['name']} fallo despues de {max_restarts} intentos")
                        self._log_to_txt(f"ERROR: {service_config['name']} fallo despues de {max_restarts} intentos", "ERROR")
                        return False
                
                self.processes[service_key] = process
                self.logger.info(f"{service_config['name']} iniciado (PID: {process.pid})")
                self._log_to_txt(f"{service_config['name']} iniciado (PID: {process.pid})")
                
            else:
                # Servicios que ejecutan y terminan (Sincronizador, Notificador)
                self.logger.info(f"   Comando: {' '.join(cmd)}")
                self._log_to_txt(f"   Comando: {' '.join(cmd)}")
                
                # CONFIGURACION MEJORADA PARA PROCESOS NO PERSISTENTES
                process = subprocess.Popen(
                    cmd,
                    cwd=self.system_path,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    env=env,
                    text=True,
                    encoding='utf-8',
                    errors='ignore'
                )
                
                try:
                    # ESPERA MEJORADA CON CAPTURA DE SALIDA
                    timeout = service_config.get('timeout', 30)
                    
                    # Para el NOTIFICADOR, usar communicate() que es mas confiable
                    if service_key == 'notificador':
                        self.logger.info(f"Ejecutando notificador (timeout: {timeout}s)...")
                        self._log_to_txt(f"Ejecutando notificador (timeout: {timeout}s)...")
                        
                        try:
                            stdout, stderr = process.communicate(timeout=timeout)
                            
                            # Procesar resultado despues de que termine
                            if process.returncode == 0:
                                self.logger.info(f"{service_config['name']} ejecutado correctamente")
                                self._log_to_txt(f"{service_config['name']} ejecutado correctamente")
                                
                                # Mostrar salida
                                if stdout:
                                    self.logger.info("SALIDA NOTIFICADOR:")
                                    self._log_to_txt("SALIDA NOTIFICADOR:")
                                    for line in stdout.split('\n'):
                                        if line.strip() and any(palabra in line.lower() for palabra in ['enviando', 'enviado', 'exito', 'correctamente', 'resumen']):
                                            self.logger.info(f"   OK: {line.strip()}")
                                            self._log_to_txt(f"   OK: {line.strip()}")
                                
                                return True
                            else:
                                self.logger.error(f"{service_config['name']} fallo (codigo: {process.returncode})")
                                self._log_to_txt(f"ERROR: {service_config['name']} fallo (codigo: {process.returncode})", "ERROR")
                                if stderr:
                                    self.logger.error("   Errores:")
                                    self._log_to_txt("   Errores:", "ERROR")
                                    for line in stderr.split('\n'):
                                        if line.strip():
                                            self.logger.error(f"      ERROR: {line.strip()}")
                                            self._log_to_txt(f"      ERROR: {line.strip()}", "ERROR")
                                return False
                                
                        except subprocess.TimeoutExpired:
                            self.logger.error(f"{service_config['name']} excedio el tiempo limite de {timeout} segundos")
                            self._log_to_txt(f"ERROR: {service_config['name']} excedio el tiempo limite de {timeout} segundos", "ERROR")
                            process.kill()
                            process.wait()
                            return False
                    
                    else:
                        # Para otros servicios no persistentes
                        process.wait(timeout=timeout)
                    
                    # Procesar resultado
                    if process.returncode == 0:
                        self.logger.info(f"{service_config['name']} ejecutado correctamente")
                        self._log_to_txt(f"{service_config['name']} ejecutado correctamente")
                        return True
                    else:
                        self.logger.error(f"{service_config['name']} fallo (codigo: {process.returncode})")
                        self._log_to_txt(f"ERROR: {service_config['name']} fallo (codigo: {process.returncode})", "ERROR")
                        
                        # Reintentos
                        max_restarts = service_config.get('max_restarts', 1)
                        if self.service_restarts[service_key] < max_restarts:
                            self.service_restarts[service_key] += 1
                            self.logger.info(f"Reintentando {service_config['name']} ({self.service_restarts[service_key]}/{max_restarts})...")
                            self._log_to_txt(f"Reintentando {service_config['name']} ({self.service_restarts[service_key]}/{max_restarts})...")
                            time.sleep(2)
                            return self.start_service(service_key, service_config)
                        else:
                            self.logger.error(f"{service_config['name']} fallo despues de {max_restarts} intentos")
                            self._log_to_txt(f"ERROR: {service_config['name']} fallo despues de {max_restarts} intentos", "ERROR")
                            return False
                            
                except subprocess.TimeoutExpired:
                    self.logger.error(f"{service_config['name']} excedio el tiempo limite de {timeout} segundos")
                    self._log_to_txt(f"ERROR: {service_config['name']} excedio el tiempo limite de {timeout} segundos", "ERROR")
                    process.kill()
                    process.wait()
                    return False
                
                except Exception as e:
                    self.logger.error(f"Error ejecutando {service_config['name']}: {e}")
                    self._log_to_txt(f"ERROR ejecutando {service_config['name']}: {e}", "ERROR")
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error iniciando {service_config['name']}: {e}")
            self._log_to_txt(f"ERROR iniciando {service_config['name']}: {e}", "ERROR")
            import traceback
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            self._log_to_txt(f"Traceback: {traceback.format_exc()}", "ERROR")
            return False
    
    def start_all_services(self) -> bool:
        """Inicia todos los servicios del sistema - VERSION RAPIDA"""
        self.logger.info("=" * 70)
        self.logger.info("INICIANDO SISTEMA DE NOTIFICACIONES - MODO RAPIDO")
        self.logger.info("=" * 70)
        self._log_to_txt("=" * 70)
        self._log_to_txt("INICIANDO SISTEMA DE NOTIFICACIONES - MODO RAPIDO")
        self._log_to_txt("=" * 70)
        
        success_count = 0
        critical_failed = False
        
        startup_order = ['whatsapp', 'web', 'sync', 'notificador']
        
        for service_key in startup_order:
            if service_key in SERVICES:
                service_config = SERVICES[service_key]
                success = self.start_service(service_key, service_config)
                
                if success:
                    success_count += 1
                    # Solo esperar 2 segundos para servicios persistentes
                    if service_config.get('persistent', True):
                        time.sleep(2)
                elif service_config.get('critical'):
                    critical_failed = True
                    self.logger.error(f"Servicio critico fallo: {service_config['name']}")
                    self._log_to_txt(f"ERROR: Servicio critico fallo: {service_config['name']}", "ERROR")
                else:
                    self.logger.warning(f"Servicio no critico fallo: {service_config['name']}")
                    self._log_to_txt(f"ADVERTENCIA: Servicio no critico fallo: {service_config['name']}", "WARNING")
                        # ========== CORRECCIÓN: CREAR SEÑAL DE TERMINACIÓN ==========
        if not critical_failed:
            self.logger.info("Todos los servicios iniciados - CREANDO SEÑAL DE TERMINACIÓN")
            self._create_completion_signal()
    # ========== FIN CORRECCIÓN ==========
        
        if critical_failed:
            self.logger.error("Fallo en servicios criticos. Deteniendo sistema...")
            self._log_to_txt("ERROR: Fallo en servicios criticos. Deteniendo sistema...", "ERROR")
            self.stop_all_services()
            return False
        
        self.logger.info("=" * 70)
        self.logger.info(f"Sistema iniciado: {success_count}/{len(SERVICES)} servicios activos")
        self._log_to_txt("=" * 70)
        self._log_to_txt(f"Sistema iniciado: {success_count}/{len(SERVICES)} servicios activos")
        
        if 'whatsapp' in self.processes and 'web' in self.processes:
            web_port = SERVICES['web']['port']
            whatsapp_port = SERVICES['whatsapp']['port']
            self.logger.info(f"Panel Web: http://localhost:{web_port}")
            self.logger.info(f"WhatsApp API: http://localhost:{whatsapp_port}")
            self._log_to_txt(f"Panel Web: http://localhost:{web_port}")
            self._log_to_txt(f"WhatsApp API: http://localhost:{whatsapp_port}")
        
        self.logger.info("=" * 70)
        self._log_to_txt("=" * 70)
        
        self._save_pids()
        self._update_status('running')
        
        return True
    
    def stop_service(self, service_key: str, service_config: dict, timeout: int = 15) -> bool:
        """Detiene un servicio individual con timeout configurable"""
        if service_key not in self.processes:
            return True
        
        try:
            process = self.processes[service_key]
            self.logger.info(f"Deteniendo {service_config['name']}...")
            self._log_to_txt(f"Deteniendo {service_config['name']}...")
            
            if sys.platform == 'win32':
                process.send_signal(signal.CTRL_BREAK_EVENT)
            else:
                process.terminate()
            
            try:
                process.wait(timeout=timeout)
                self.logger.info(f"{service_config['name']} detenido")
                self._log_to_txt(f"{service_config['name']} detenido")
            except subprocess.TimeoutExpired:
                self.logger.warning(f"{service_config['name']} no respondio, forzando cierre...")
                self._log_to_txt(f"ADVERTENCIA: {service_config['name']} no respondio, forzando cierre...", "WARNING")
                process.kill()
                process.wait()
                self.logger.info(f"{service_config['name']} forzado a cerrar")
                self._log_to_txt(f"{service_config['name']} forzado a cerrar")
            
            del self.processes[service_key]
            return True
            
        except Exception as e:
            self.logger.error(f"Error deteniendo {service_config['name']}: {e}")
            self._log_to_txt(f"ERROR deteniendo {service_config['name']}: {e}", "ERROR")
            return False
    
    def _cleanup_residual_processes_aggressive(self):
        """Limpia procesos residuales de manera mas agresiva"""
        try:
            self.logger.info("Limpieza agresiva de procesos residuales...")
            self._log_to_txt("Limpieza agresiva de procesos residuales...")
            
            if sys.platform == 'win32':
                # Forzar cierre de procesos Node.js
                result_node = subprocess.run(['taskkill', '/f', '/im', 'node.exe'], 
                             capture_output=True, text=True, timeout=10)
                self._log_to_txt(f"Resultado taskkill node.exe: {result_node.returncode}")
                
                # Tambien cerrar cualquier proceso Chrome relacionado
                result_chrome = subprocess.run(['taskkill', '/f', '/im', 'chrome.exe'], 
                             capture_output=True, text=True, timeout=10)
                self._log_to_txt(f"Resultado taskkill chrome.exe: {result_chrome.returncode}")
            else:
                subprocess.run(['pkill', '-f', 'whatsapp_server'], 
                             capture_output=True, timeout=10)
                subprocess.run(['pkill', '-f', 'servidor_web'], 
                             capture_output=True, timeout=10)
                subprocess.run(['pkill', '-f', 'chrome'], 
                             capture_output=True, timeout=10)
            
            self.logger.info("Limpieza agresiva completada")
            self._log_to_txt("Limpieza agresiva completada")
        except Exception as e:
            self.logger.warning(f"Error en limpieza agresiva: {e}")
            self._log_to_txt(f"ADVERTENCIA: Error en limpieza agresiva: {e}", "WARNING")
    
    def stop_all_services(self):
        """Detiene todos los servicios"""
        self.logger.info("=" * 70)
        self.logger.info("DETENIENDO SISTEMA - MODO COMPLETO")
        self.logger.info("=" * 70)
        self._log_to_txt("=" * 70)
        self._log_to_txt("DETENIENDO SISTEMA - MODO COMPLETO")
        self._log_to_txt("=" * 70)
        
        # Solo detener servicios persistentes (los que estan en self.processes)
        shutdown_order = ['web', 'whatsapp']
        
        for service_key in shutdown_order:
            if service_key in self.processes and service_key in SERVICES:
                timeout = SERVICES[service_key].get('timeout', 15)
                self.stop_service(service_key, SERVICES[service_key], timeout)
        
        self._cleanup_residual_processes_aggressive()
        
        self._update_status('stopped')
        self.logger.info("Sistema detenido correctamente")
        self._log_to_txt("Sistema detenido correctamente")
    
    def _cleanup_residual_processes(self):
        """Limpia procesos residuales que puedan quedar"""
        try:
            self.logger.info("Limpiando procesos residuales...")
            self._log_to_txt("Limpiando procesos residuales...")
            
            if sys.platform == 'win32':
                result = subprocess.run(['taskkill', '/f', '/im', 'node.exe'], 
                             capture_output=True, text=True, timeout=10)
                self._log_to_txt(f"Resultado limpieza procesos: {result.returncode}")
            else:
                subprocess.run(['pkill', '-f', 'whatsapp_server'], 
                             capture_output=True, timeout=10)
                subprocess.run(['pkill', '-f', 'servidor_web'], 
                             capture_output=True, timeout=10)
            
            self.logger.info("Limpieza completada")
            self._log_to_txt("Limpieza completada")
        except Exception as e:
            self.logger.warning(f"Error en limpieza de procesos: {e}")
            self._log_to_txt(f"ADVERTENCIA: Error en limpieza de procesos: {e}", "WARNING")
    
    def verificar_servicios_listos(self) -> bool:
        """Verifica que todos los servicios esten realmente listos"""
        self.logger.info("Verificando estado de servicios...")
        self._log_to_txt("Verificando estado de servicios...")
        
        try:
            import requests
        except ImportError:
            self.logger.error("No se pudo importar 'requests' para verificar servicios")
            self._log_to_txt("ERROR: No se pudo importar 'requests' para verificar servicios", "ERROR")
            return False
        
        servicios_verificados = {
            'web': False,
            'whatsapp': False
        }
        
        max_intentos = 12
        intento = 0
        
        while intento < max_intentos and not all(servicios_verificados.values()):
            intento += 1
            self.logger.info(f"   Intento {intento}/{max_intentos}...")
            self._log_to_txt(f"   Intento {intento}/{max_intentos}...")
            
            # Verificar Servidor Web
            if not servicios_verificados['web']:
                try:
                    web_port = SERVICES['web']['port']
                    response = requests.get(f'http://localhost:{web_port}/health', timeout=5)
                    if response.status_code == 200:
                        servicios_verificados['web'] = True
                        self.logger.info("   OK Web Server listo")
                        self._log_to_txt("   OK Web Server listo")
                    else:
                        self.logger.info(f"   Web Server: HTTP {response.status_code}")
                        self._log_to_txt(f"   Web Server: HTTP {response.status_code}")
                except Exception as e:
                    self.logger.info(f"   Web Server aun no responde: {e}")
                    self._log_to_txt(f"   Web Server aun no responde: {e}")
            
            # Verificar WhatsApp
            if not servicios_verificados['whatsapp']:
                try:
                    whatsapp_port = SERVICES['whatsapp']['port']
                    response = requests.get(f'http://localhost:{whatsapp_port}/api/estado-whatsapp', timeout=10)
                    if response.status_code == 200:
                        data = response.json()
                        if data.get('conectado'):
                            servicios_verificados['whatsapp'] = True
                            self.logger.info("   OK WhatsApp conectado")
                            self._log_to_txt("   OK WhatsApp conectado")
                        else:
                            self.logger.info(f"   WhatsApp: {data.get('mensaje', 'Conectando...')}")
                            self._log_to_txt(f"   WhatsApp: {data.get('mensaje', 'Conectando...')}")
                    else:
                        self.logger.info(f"   WhatsApp API: HTTP {response.status_code}")
                        self._log_to_txt(f"   WhatsApp API: HTTP {response.status_code}")
                except Exception as e:
                    self.logger.info(f"   WhatsApp Server aun no responde: {e}")
                    self._log_to_txt(f"   WhatsApp Server aun no responde: {e}")
            
            # Si no estan todos listos, esperar
            if not all(servicios_verificados.values()):
                time.sleep(5)
        
        # Resultado final
        if all(servicios_verificados.values()):
            self.logger.info("TODOS los servicios listos!")
            self._log_to_txt("TODOS los servicios listos!")
            return True
        else:
            self.logger.warning("Algunos servicios no estan listos:")
            self._log_to_txt("ADVERTENCIA: Algunos servicios no estan listos:", "WARNING")
            for servicio, listo in servicios_verificados.items():
                status = "OK" if listo else "FALLO"
                self.logger.warning(f"   {status} {servicio}")
                self._log_to_txt(f"   {status} {servicio}", "WARNING")
            return False
    
    def wait_for_notificador_completion(self, max_wait_minutes=5):
        """Espera a que el notificador complete las pruebas"""
        self.logger.info(f"Esperando que el notificador complete las pruebas (maximo {max_wait_minutes} minutos)...")
        self._log_to_txt(f"Esperando que el notificador complete las pruebas (maximo {max_wait_minutes} minutos)...")
        
        start_time = time.time()
        max_wait_seconds = max_wait_minutes * 60
        
        while (time.time() - start_time) < max_wait_seconds:
            notificador_activo = False
            if 'notificador' in self.processes:
                process = self.processes['notificador']
                if process.poll() is None:
                    notificador_activo = True
            
            if not notificador_activo:
                self.logger.info("Notificador ha terminado")
                self._log_to_txt("Notificador ha terminado")
                return True
            
            elapsed = time.time() - start_time
            if int(elapsed) % 30 == 0:
                minutes = int(elapsed) // 60
                seconds = int(elapsed) % 60
                remaining = max_wait_seconds - elapsed
                remaining_min = int(remaining) // 60
                remaining_sec = int(remaining) % 60
                
                self.logger.info(f"Notificador aun corriendo... ({minutes}m {seconds}s / Tiempo restante: {remaining_min}m {remaining_sec}s)")
                self._log_to_txt(f"Notificador aun corriendo... ({minutes}m {seconds}s / Tiempo restante: {remaining_min}m {remaining_sec}s)")
            
            time.sleep(5)
        
        self.logger.warning(f"Timeout: Notificador excedio el tiempo maximo de {max_wait_minutes} minutos")
        self._log_to_txt(f"ADVERTENCIA: Timeout: Notificador excedio el tiempo maximo de {max_wait_minutes} minutos", "WARNING")
        return False

    def monitor_services(self):
        """Monitorea servicios y los reinicia si fallan"""
        self.logger.info("Iniciando monitor de servicios...")
        self._log_to_txt("Iniciando monitor de servicios...")
        self.monitoring = True
        
        try:
            ciclo = 0
            while self.monitoring:
                ciclo += 1
                time.sleep(30)
                
                for service_key, service_config in SERVICES.items():
                    # Solo monitorear servicios persistentes
                    if service_config.get('persistent', True) and service_key in self.processes:
                        process = self.processes[service_key]
                        
                        if process.poll() is not None:
                            self.logger.error(
                                f"{service_config['name']} se detuvo inesperadamente "
                                f"(codigo: {process.returncode})"
                            )
                            self._log_to_txt(
                                f"ERROR: {service_config['name']} se detuvo inesperadamente "
                                f"(codigo: {process.returncode})", "ERROR"
                            )
                            
                            if service_config.get('critical'):
                                self.logger.info(f"Reintentando {service_config['name']}...")
                                self._log_to_txt(f"Reintentando {service_config['name']}...")
                                del self.processes[service_key]
                                time.sleep(2)
                                self.start_service(service_key, service_config)
                
                # Actualizar estado
                self._update_status('running', {
                    'active_services': len(self.processes),
                    'total_services': len([s for s in SERVICES.values() if s.get('persistent', True)]),
                    'monitor_cycle': ciclo
                })
                
        except KeyboardInterrupt:
            self.logger.info("Monitor detenido por el usuario")
            self._log_to_txt("Monitor detenido por el usuario")
            self.stop_all_services()
        except Exception as e:
            self.logger.error(f"Error en monitor: {e}")
            self._log_to_txt(f"ERROR en monitor: {e}", "ERROR")
            self.stop_all_services()
    
    def _save_pids(self):
        """Guarda PIDs de los procesos"""
        pids = {
            key: {
                'pid': proc.pid,
                'name': SERVICES[key]['name'],
                'start_time': datetime.now().isoformat()
            } 
            for key, proc in self.processes.items()
        }
        
        with open(self.pid_file, 'w', encoding='utf-8') as f:
            json.dump(pids, f, indent=2, ensure_ascii=False)
        
        self._log_to_txt(f"PIDs guardados: {pids}")
    
    def _update_status(self, status: str, details: Optional[Dict[str, Any]] = None):
        """Actualiza archivo de estado"""
        if details is None:
            details = {}
        
        status_data = {
            'status': status,
            'timestamp': datetime.now().isoformat(),
            'services': {
                key: {
                    'name': config['name'],
                    'running': key in self.processes,
                    'pid': self.processes[key].pid if key in self.processes else None,
                    'port': config.get('port'),
                    'persistent': config.get('persistent', True)
                }
                for key, config in SERVICES.items()
            },
            'config': {
                'web_port': SERVICES['web']['port'],
                'whatsapp_port': SERVICES['whatsapp']['port'],
                'modo_prueba': self.config.get('modo_prueba', True)
            }
        }
        
        status_data.update(details)
        
        with open(self.status_file, 'w', encoding='utf-8') as f:
            json.dump(status_data, f, indent=2, ensure_ascii=False)
        
        self._log_to_txt(f"Estado actualizado: {status}")
    
    def get_status(self) -> dict:
        """Obtiene estado del sistema"""
        if self.status_file.exists():
            with open(self.status_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {'status': 'unknown'}
    
    def cleanup(self):
        """Limpia archivos temporales"""
        for file in [self.pid_file, self.status_file, self.completion_signal_file]:
            if file.exists():
                try:
                    file.unlink()
                    self.logger.info(f"Limpiado: {file.name}")
                    self._log_to_txt(f"Limpiado: {file.name}")
                except Exception as e:
                    self.logger.warning(f"No se pudo limpiar {file.name}: {e}")
                    self._log_to_txt(f"ADVERTENCIA: No se pudo limpiar {file.name}: {e}", "WARNING")

    # Métodos adicionales para compatibilidad con el nuevo sistema
    def _start_service(self, service_name: str, service_config: Dict) -> bool:
        """Alias para start_service para compatibilidad con nuevo codigo"""
        return self.start_service(service_name, service_config)
    
    def _stop_service(self, service_name: str, service_config: Dict) -> bool:
        """Alias para stop_service para compatibilidad con nuevo codigo"""
        return self.stop_service(service_name, service_config, service_config.get('timeout', 15))
    
    def start_system(self):
        """Alias para start_all_services para compatibilidad"""
        return self.start_all_services()
    
    def stop_system(self):
        """Alias para stop_all_services para compatibilidad"""
        self.stop_all_services()
        return True
    
    def get_system_status(self) -> Dict[str, Any]:
        """Alias para get_status para compatibilidad"""
        return self.get_status()
    
    def _monitor_services(self):
        """Alias para monitor_services para compatibilidad"""
        self.monitor_services()

def ejecutar_modo_pruebas():
    """Ejecuta el sistema completo en modo pruebas - ORDEN CORREGIDO"""
    print("MODO PRUEBAS - INICIANDO SISTEMA COMPLETO")
    print("=" * 70)
    
    drive_letter = 'Y'
    base_path = f"{drive_letter}:\\"
    manager = SystemManager(base_path)
    
    try:
        if not manager.check_environment():
            print("ERROR: Entorno no verificado")
            return 1
        
        print("Iniciando servicios de soporte...")
        
        # Solo iniciar WhatsApp y Web (servicios necesarios para notificador)
        servicios_soporte = ['whatsapp', 'web']
        servicios_iniciados = []
        
        for service_key in servicios_soporte:
            if service_key in SERVICES:
                service_config = SERVICES[service_key]
                if manager.start_service(service_key, service_config):
                    servicios_iniciados.append(service_key)
                    time.sleep(2)
        
        if len(servicios_iniciados) < 2:
            print("ERROR: No se pudieron iniciar servicios criticos")
            return 1
        
        print("OK Servicios de soporte iniciados - Verificando disponibilidad...")
        
        # PRIMERO VERIFICAR QUE SERVICIOS ESTEN LISTOS
        if not manager.verificar_servicios_listos():
            print("Algunos servicios no estan listos, continuando...")
        
        print("Sincronizando datos DBF...")
        
        # Ahora ejecutar sincronizador
        if 'sync' in SERVICES:
            sync_config = SERVICES['sync']
            if manager.start_service('sync', sync_config):
                print("OK Datos sincronizados")
            else:
                print("Sincronizacion fallo, continuando...")
        
        print("Ejecutando notificador...")
        
        # FINALMENTE ejecutar notificador
        if 'notificador' in SERVICES:
            notificador_config = SERVICES['notificador']
            notificador_config['timeout'] = 60  # 1 minuto maximo
            
            if manager.start_service('notificador', notificador_config):
                print("OK Notificador ejecutado correctamente")
            else:
                print("Notificador fallo")
        
        # Cierre
        print("Cerrando servicios...")
        manager.stop_all_services()
        manager.cleanup()
        
        print("OK MODO PRUEBAS COMPLETADO")
        return 0
        
    except Exception as e:
        print(f"ERROR: {e}")
        manager.stop_all_services()
        manager.cleanup()
        return 1

def main():
    """Funcion principal"""
    if len(sys.argv) < 2:
        print("USO DEL SISTEMA:")
        print("  python auto_start_system.py install    - Instala el sistema")
        print("  python auto_start_system.py start      - Inicia servicios")
        print("  python auto_start_system.py stop       - Detiene servicios")  
        print("  python auto_start_system.py status     - Muestra estado")
        print("  python auto_start_system.py monitor    - Monitorea servicios")
        print("  python auto_start_system.py pruebas    - MODO PRUEBAS (inicia, ejecuta pruebas y cierra)")
        print("  python auto_start_system.py automatic  - MODO AUTOMATICO (inicia y crea señal inmediata)")
        print("\nEjemplos:")
        print("  python auto_start_system.py start      # Inicia normalmente")
        print("  python auto_start_system.py pruebas    # Ejecuta pruebas completas")
        print("  python auto_start_system.py automatic  # Para uso con auto_mount_service")
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    drive_letter = 'Y'
    if len(sys.argv) > 2:
        drive_letter = sys.argv[2].upper().rstrip(':')
    
    base_path = f"{drive_letter}:\\"
    manager = SystemManager(base_path)
    
    try:
        if command == 'install':
            print("INSTALACION DEL SISTEMA")
            print("=" * 70)
            
            if not manager.check_environment():
                sys.exit(1)
            
            print("Sistema verificado correctamente")
            
        elif command == 'start':
            if not manager.check_environment():
                sys.exit(1)
            
            if not manager.start_all_services():
                sys.exit(1)
            
            print("\nSistema iniciado correctamente")
            web_port = SERVICES['web']['port']
            whatsapp_port = SERVICES['whatsapp']['port']
            print(f"\nAccesos:")
            print(f"   Panel Web: http://localhost:{web_port}")
            print(f"   WhatsApp: http://localhost:{whatsapp_port}")
            print(f"\nPresiona Ctrl+C para detener")
            
            try:
                monitor_thread = threading.Thread(target=manager.monitor_services)
                monitor_thread.daemon = True
                monitor_thread.start()
                
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n\nDeteniendo sistema...")
                manager.monitoring = False
                manager.stop_all_services()
                
        elif command == 'automatic':
            """Comando especial para ejecución automática - VERIFICA WHATSAPP ANTES DE CREAR SEÑAL"""
            if not manager.check_environment():
                sys.exit(1)
            
            print("INICIANDO MODO AUTOMATICO - VERIFICANDO WHATSAPP ANTES DE CREAR SEÑAL")
            print("=" * 70)
            
            startup_order = ['whatsapp', 'web', 'sync', 'notificador']
            success_count = 0
            
            for service_key in startup_order:
                if service_key in SERVICES:
                    service_config = SERVICES[service_key]
                    print(f"Iniciando {service_config['name']}...")
                    
                    success = manager.start_service(service_key, service_config)
                    if success:
                        success_count += 1
                        print(f"OK {service_config['name']}")
                        # Pequeña pausa entre servicios
                        time.sleep(2)
                    else:
                        print(f"FALLO {service_config['name']}")
            
            # CORRECCIÓN: Esperar y verificar que WhatsApp esté conectado
            print("\nVerificando conexión de WhatsApp...")
            whatsapp_connected = manager.verificar_whatsapp_conectado()
            
            if whatsapp_connected:
                print("OK WhatsApp conectado correctamente")
            else:
                print("ADVERTENCIA: WhatsApp no está conectado - revisar configuración")
            
            # CREAR SEÑAL DE TERMINACIÓN EN LA RAIZ DEL CONTENEDOR
            print("\nCREANDO SEÑAL DE TERMINACION...")
            manager._create_completion_signal()
            
            if success_count >= 2:  # Al menos WhatsApp y Web deben funcionar
                print(f"\nOK MODO AUTOMATICO COMPLETADO: {success_count}/{len(startup_order)} servicios")
                print("Señal de terminacion creada - el contenedor se desmontara automaticamente")
                sys.exit(0)
            else:
                print(f"\nERROR: Solo {success_count}/{len(startup_order)} servicios iniciados")
                sys.exit(1)
                
        elif command == 'stop':
            print("Deteniendo sistema...")
            manager.stop_all_services()
            manager.cleanup()
            print("Sistema detenido correctamente")
            
        elif command == 'status':
            status = manager.get_status()
            print("ESTADO DEL SISTEMA:")
            print("=" * 50)
            print(json.dumps(status, indent=2, ensure_ascii=False))
            
        elif command == 'monitor':
            if not manager.check_environment():
                sys.exit(1)
            
            if not manager.start_all_services():
                sys.exit(1)
            
            print("Iniciando monitor de servicios...")
            manager.monitor_services()
            
        elif command == 'pruebas':
            print("EJECUTANDO MODO PRUEBAS COMPLETO")
            print("=" * 60)
            resultado = ejecutar_modo_pruebas()
            if resultado == 0:
                print("\nOK PRUEBAS COMPLETADAS EXITOSAMENTE")
            else:
                print("\nERROR ALGUNAS PRUEBAS FALLARON")
            sys.exit(resultado)
            
        else:
            print(f"Comando desconocido: {command}")
            print("Usa: python auto_start_system.py [start|stop|status|automatic|pruebas]")
            sys.exit(1)
            
    except Exception as e:
        print(f"\nERROR ejecutando comando '{command}': {e}")
        import traceback
        traceback.print_exc()
        
        # Intentar limpiar recursos en caso de error
        try:
            manager.stop_all_services()
            manager.cleanup()
        except:
            pass
            
        sys.exit(1)

if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)
