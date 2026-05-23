import os
import shutil
from datetime import datetime

from core.config import cargar_hosts, añadir_host, eliminar_host
from core.host import Host
from core.registro import MODULOS
from rich.console import Console

from views.cli import MenuVista
from views.resultados import mostrar_resultados


class AppController:

    def __init__(self):
        self.menu = MenuVista()
        self.console = Console()

    def _logs_de_host(self, host: dict, modulo: str) -> list:
        """Devuelve las rutas de logs guardados para un host y módulo."""
        ruta_dir = os.path.join("logs", host['ip'], modulo)
        if not os.path.isdir(ruta_dir):
            return []
        return [
            os.path.join(ruta_dir, f)
            for f in os.listdir(ruta_dir)
            if f.endswith('.log')
        ]

    def flujo_auditoria(self):
        hosts = cargar_hosts()
        host_cfg = self.menu.seleccionar_host(hosts)

        if host_cfg == "volver":
            return
        if not isinstance(host_cfg, dict):
            # Usuario eligió "Añadir nuevo host"
            host_cfg = self.menu.formulario_nuevo_host()
            if not host_cfg:
                return
            añadir_host(host_cfg)

        modulo = self.menu.seleccionar_modulo()
        if not modulo:
            return

        use_sudo = self.menu.preguntar_sudo()

        credencial = self.menu.pedir_credencial(host_cfg, use_sudo)
        if not credencial:
            return

        # Conectar y ejecutar
        host = Host(
            host_cfg['ip'],
            host_cfg['usuario'],
            password=credencial['password'],
            key_path=credencial['key_path'],
            passphrase=credencial['passphrase'],
        )

        try:
            with self.console.status(f"Conectando a {host_cfg['ip']}..."):
                host.conectar()

            info_mod = MODULOS[modulo]
            audit = info_mod['audit_cls'](use_sudo=use_sudo)
            with self.console.status(f"Ejecutando {info_mod['nombre']} (esto puede tardar unos minutos)..."):
                audit.ejecutar(host)

            # Guardar log
            nombre_mod = audit.nombre.lower().replace(" ", "_")
            ruta_dir   = os.path.join("logs", host_cfg['ip'], nombre_mod)
            os.makedirs(ruta_dir, exist_ok=True)
            fecha_hora = datetime.now().strftime("%Y%m%d_%H%M%S")
            ruta_log   = os.path.join(ruta_dir, f"audit_{fecha_hora}.log")
            with open(ruta_log, 'w', encoding='utf-8') as f:
                f.write(audit.detalles)
            print(f"Log guardado en: {ruta_log}\n")

            # Parsear y mostrar
            resultado = info_mod['parser_cls']().parsear(ruta_log)
            mostrar_resultados(
                resultado,
                host_ip=host_cfg['ip'],
                audit_date=fecha_hora,
                use_sudo=use_sudo,
            )

        except Exception as e:
            print(f"\nError durante la auditoría: {e}\n")
        finally:
            host.cerrar()

    def flujo_ver_logs(self):
        hosts = cargar_hosts()
        host_cfg = self.menu.seleccionar_host(hosts, mostrar_añadir=False)
        if not isinstance(host_cfg, dict):
            return

        modulo = self.menu.seleccionar_modulo()
        if not modulo:
            return

        info_mod = MODULOS[modulo]
        logs = self._logs_de_host(host_cfg, info_mod['dir_logs'])
        ruta_log = self.menu.seleccionar_log(logs)
        if not ruta_log:
            return

        resultado = info_mod['parser_cls']().parsear(ruta_log)
        audit_date = os.path.basename(ruta_log).replace("audit_", "").replace(".log", "")
        mostrar_resultados(
            resultado,
            host_ip=host_cfg['ip'],
            audit_date=audit_date,
            use_sudo=False,
        )

    def flujo_gestion_hosts(self):
        while True:
            accion = self.menu.menu_gestion_hosts()

            if accion == "añadir":
                host_cfg = self.menu.formulario_nuevo_host()
                if host_cfg:
                    añadir_host(host_cfg)
                    print(f"\nHost '{host_cfg['nombre']}' añadido.\n")

            elif accion == "eliminar":
                hosts = cargar_hosts()
                nombre = self.menu.seleccionar_host_eliminar(hosts)
                if nombre:
                    ip = next((h['ip'] for h in hosts if h['nombre'] == nombre), None)
                    eliminar_host(nombre)
                    if ip:
                        ruta_logs = os.path.join("logs", ip)
                        if os.path.isdir(ruta_logs):
                            shutil.rmtree(ruta_logs)
                    print(f"\nHost '{nombre}' eliminado.\n")

            elif accion == "volver" or accion is None:
                break

    def run(self):
        while True:
            opcion = self.menu.menu_principal()

            if opcion == "auditoria":
                self.flujo_auditoria()
            elif opcion == "logs":
                self.flujo_ver_logs()
            elif opcion == "hosts":
                self.flujo_gestion_hosts()
            elif opcion == "salir" or opcion is None:
                break
