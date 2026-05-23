import os
from datetime import datetime
import questionary
from core.registro import MODULOS


def _limpiar():
    os.system('cls' if os.name == 'nt' else 'clear')


class MenuVista:

    # ------------------------------------------------------------------
    # Menú principal
    # ------------------------------------------------------------------

    def menu_principal(self) -> str:
        _limpiar()
        return questionary.select(
            "¿Qué deseas hacer?",
            choices=[
                questionary.Choice("Nueva auditoría",  value="auditoria"),
                questionary.Choice("Ver logs guardados", value="logs"),
                questionary.Choice("Gestionar hosts",  value="hosts"),
                questionary.Choice("Salir",             value="salir"),
            ],
            use_indicator=True,
        ).ask()

    # ------------------------------------------------------------------
    # Selección de host
    # ------------------------------------------------------------------

    def seleccionar_host(self, hosts: list, mostrar_añadir: bool = True) -> dict | None:
        """
        Muestra la lista de hosts guardados.
        mostrar_añadir=True  → añade opción "[ + ] Añadir nuevo host" (devuelve None).
        mostrar_añadir=False → añade opción "← Volver" (devuelve None).
        """
        if not hosts:
            if mostrar_añadir:
                return questionary.select(
                    "No hay hosts guardados.",
                    choices=[
                        questionary.Choice("[ + ] Añadir nuevo host", value=""),
                        questionary.Choice("← Volver",                value="volver"),
                    ],
                    use_indicator=True,
                ).ask()
            else:
                questionary.select(
                    "No hay hosts guardados.",
                    choices=[questionary.Choice("← Volver", value="")],
                    use_indicator=True,
                ).ask()
                return ""

        opciones = [
            questionary.Choice(
                f"{h['nombre']}  ({h['ip']})",
                value=h,
            )
            for h in hosts
        ]
        if mostrar_añadir:
            opciones.append(questionary.Choice("[ + ] Añadir nuevo host", value=""))
        else:
            opciones.append(questionary.Choice("← Volver", value=""))

        return questionary.select(
            "Selecciona un host:",
            choices=opciones,
            use_indicator=True,
        ).ask()

    # ------------------------------------------------------------------
    # Credencial en tiempo de conexión
    # ------------------------------------------------------------------

    def pedir_credencial(self, host: dict, use_sudo: bool = False) -> dict | None:
        """
        Pide las credenciales necesarias según el método elegido por el usuario.
        Devuelve un dict con 'password', 'key_path' y 'passphrase',
        o None si el usuario cancela.
        """
        cred = {'password': None, 'key_path': None, 'passphrase': None}

        metodo = questionary.select(
            f"Método de autenticación para {host['usuario']}@{host['ip']}:",
            choices=[
                questionary.Choice("Contraseña", value="password"),
                questionary.Choice("Clave SSH",  value="key"),
                questionary.Choice("← Volver",   value=""),
            ],
            use_indicator=True,
        ).ask()

        if not metodo:
            return None

        if metodo == "key":
            default_key = host.get('key_path') or os.path.expanduser("~/.ssh/id_rsa")
            key = questionary.text(
                "Ruta a la clave SSH:",
                default=default_key,
            ).ask()
            if not key:
                return None
            cred['key_path'] = key

            passphrase = questionary.password(
                "Passphrase de la clave (dejar vacío si no tiene):",
            ).ask()
            if passphrase:
                cred['passphrase'] = passphrase

            if use_sudo:
                password = questionary.password(
                    f"Contraseña de sudo para {host['usuario']}:",
                ).ask()
                if password:
                    cred['password'] = password
        else:
            password = questionary.password(
                f"Contraseña para {host['usuario']}@{host['ip']}:",
            ).ask()
            if not password:
                return None
            cred['password'] = password

        return cred

    # ------------------------------------------------------------------
    # Selección de módulo
    # ------------------------------------------------------------------

    def seleccionar_modulo(self) -> str:
        choices = [
            questionary.Choice(info["nombre"], value=clave)
            for clave, info in MODULOS.items()
        ]
        choices.append(questionary.Choice("← Volver", value=""))
        return questionary.select(
            "Selecciona el módulo de auditoría:",
            choices=choices,
            use_indicator=True,
        ).ask()

    def preguntar_sudo(self) -> bool:
        return questionary.confirm(
            "¿Ejecutar auditoría con sudo (root)?", default=True
        ).ask()

    # ------------------------------------------------------------------
    # Ver logs guardados
    # ------------------------------------------------------------------

    def seleccionar_log(self, logs: list) -> str | None:
        """
        logs: lista de rutas absolutas a archivos de log.
        Devuelve la ruta seleccionada o None.
        """
        if not logs:
            questionary.select(
                "No hay logs guardados para este host.",
                choices=[questionary.Choice("← Volver", value=None)],
                use_indicator=True,
            ).ask()
            return None

        def _formatear_nombre(ruta):
            nombre = os.path.basename(ruta).replace("audit_", "").replace(".log", "")
            try:
                dt = datetime.strptime(nombre, "%Y%m%d_%H%M%S")
                return dt.strftime("%d/%m/%Y  %H:%M:%S")
            except ValueError:
                return nombre

        opciones = [
            questionary.Choice(_formatear_nombre(ruta), value=ruta)
            for ruta in sorted(logs, reverse=True)
        ]
        opciones.append(questionary.Choice("← Volver", value=""))
        return questionary.select(
            "Selecciona el log a visualizar:",
            choices=opciones,
            use_indicator=True,
        ).ask()

    # ------------------------------------------------------------------
    # Gestión de hosts
    # ------------------------------------------------------------------

    def menu_gestion_hosts(self) -> str:
        _limpiar()
        return questionary.select(
            "Gestión de hosts:",
            choices=[
                questionary.Choice("Añadir host",    value="añadir"),
                questionary.Choice("Eliminar host",  value="eliminar"),
                questionary.Choice("Volver",          value="volver"),
            ],
            use_indicator=True,
        ).ask()

    def formulario_nuevo_host(self) -> dict | None:
        """Recoge los datos de un nuevo host con una serie de preguntas."""
        nombre = questionary.text("Nombre del host (identificador):").ask()
        if not nombre:
            return None

        ip = questionary.text("Dirección IP o hostname:").ask()
        if not ip:
            return None

        usuario = questionary.text("Usuario SSH:").ask()
        if not usuario:
            return None

        usar_clave = questionary.confirm(
            "¿Usar autenticación por clave SSH?", default=False
        ).ask()

        key_path = None
        if usar_clave:
            key_path = questionary.text(
                "Ruta al archivo de clave privada:",
                default=os.path.expanduser("~/.ssh/id_rsa"),
            ).ask()

        return {
            "nombre":   nombre.strip(),
            "ip":       ip.strip(),
            "usuario":  usuario.strip(),
            "key_path": key_path,
        }

    def seleccionar_host_eliminar(self, hosts: list) -> str | None:
        """Devuelve el nombre del host a eliminar, o None si cancela."""
        if not hosts:
            print("\nNo hay hosts guardados.\n")
            return None

        opciones = [
            questionary.Choice(f"{h['nombre']}  ({h['ip']})", value=h['nombre'])
            for h in hosts
        ]
        opciones.append(questionary.Choice("Cancelar", value=None))

        return questionary.select(
            "¿Qué host deseas eliminar?",
            choices=opciones,
            use_indicator=True,
        ).ask()
