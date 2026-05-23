"""Pruebas unitarias para `core.host.Host`.

`Host` envuelve a `paramiko.SSHClient` para abstraer la conexión SSH al
equipo auditado. Las pruebas mockean `paramiko.SSHClient` por completo
(no hay tráfico de red real) para verificar:

  * que `conectar` invoca a `connect` con los argumentos correctos,
  * que `ejecutar_comando` reabre la conexión si no se invocó `conectar`,
  * que la contraseña se envía por `stdin` cuando el comando contiene `sudo`,
  * que `cerrar` sólo intenta cerrar si hay cliente.

El módulo `paramiko` se importa de manera lazy en `core.host`; los mocks
se aplican con `pytest-mock` sustituyendo el atributo expuesto por la
biblioteca antes de la primera llamada.
"""

from unittest.mock import MagicMock

import pytest

from core.host import Host


IP_DEMO = "192.168.56.101"
USER_DEMO = "manuel"
PASSWORD_DEMO = "secreto"
KEY_PATH_DEMO = "/home/manuel/.ssh/id_ed25519"
PASSPHRASE_DEMO = "frase-secreta"


def _construir_cliente_mockeado(mocker, stdout=b"", stderr=b""):
    """Helper: prepara `paramiko.SSHClient` para devolver flujos controlados."""
    instancia = MagicMock(name="SSHClientInstance")

    stdin = MagicMock(name="stdin")
    stdout_flujo = MagicMock(name="stdout")
    stdout_flujo.read.return_value = stdout
    stderr_flujo = MagicMock(name="stderr")
    stderr_flujo.read.return_value = stderr
    instancia.exec_command.return_value = (stdin, stdout_flujo, stderr_flujo)

    mocker.patch("core.host.paramiko.SSHClient", return_value=instancia)
    mocker.patch("core.host.paramiko.AutoAddPolicy", return_value=MagicMock())
    return instancia, stdin


# ---------------------------------------------------------------------------
# Conexión
# ---------------------------------------------------------------------------

@pytest.mark.unit
class TestConectar:
    """`Host.conectar` debe construir el cliente y llamar a `connect` con los parámetros adecuados."""

    def test_conectar_con_contrasena_pasa_los_parametros_esperados_a_paramiko(self, mocker):
        """Autenticación por contraseña: el cliente recibe `password`."""
        # Arrange
        instancia, _ = _construir_cliente_mockeado(mocker)
        host = Host(IP_DEMO, USER_DEMO, password=PASSWORD_DEMO)

        # Act
        host.conectar()

        # Assert
        instancia.connect.assert_called_once_with(
            IP_DEMO,
            username=USER_DEMO,
            password=PASSWORD_DEMO,
            key_filename=None,
            passphrase=None,
        )

    def test_conectar_con_clave_ssh_pasa_la_ruta_y_la_passphrase(self, mocker):
        """Autenticación por clave SSH: el cliente recibe `key_filename` y `passphrase`."""
        # Arrange
        instancia, _ = _construir_cliente_mockeado(mocker)
        host = Host(
            IP_DEMO,
            USER_DEMO,
            key_path=KEY_PATH_DEMO,
            passphrase=PASSPHRASE_DEMO,
        )

        # Act
        host.conectar()

        # Assert
        instancia.connect.assert_called_once_with(
            IP_DEMO,
            username=USER_DEMO,
            password=None,
            key_filename=KEY_PATH_DEMO,
            passphrase=PASSPHRASE_DEMO,
        )

    def test_conectar_acepta_la_politica_auto_add_para_hosts_desconocidos(self, mocker):
        """El cliente debe aceptar implícitamente claves de host no conocidas."""
        # Arrange
        instancia, _ = _construir_cliente_mockeado(mocker)
        host = Host(IP_DEMO, USER_DEMO, password=PASSWORD_DEMO)

        # Act
        host.conectar()

        # Assert
        instancia.set_missing_host_key_policy.assert_called_once()


# ---------------------------------------------------------------------------
# Ejecución de comandos
# ---------------------------------------------------------------------------

@pytest.mark.unit
class TestEjecutarComando:
    """`Host.ejecutar_comando` orquesta `exec_command` y el envío del sudo password."""

    def test_ejecutar_comando_conecta_automaticamente_si_no_hay_cliente(self, mocker):
        """Cuando `client` es None, debe invocarse `conectar()` antes de ejecutar."""
        # Arrange
        instancia, _ = _construir_cliente_mockeado(mocker, stdout=b"hola", stderr=b"")
        host = Host(IP_DEMO, USER_DEMO, password=PASSWORD_DEMO)
        assert host.client is None

        # Act
        host.ejecutar_comando("uname -a")

        # Assert
        instancia.connect.assert_called_once()

    def test_ejecutar_comando_devuelve_stdout_y_stderr_decodificados(self, mocker):
        """La salida del proceso debe regresar como tupla de strings."""
        # Arrange
        _construir_cliente_mockeado(mocker, stdout=b"linea1\n", stderr=b"err\n")
        host = Host(IP_DEMO, USER_DEMO, password=PASSWORD_DEMO)

        # Act
        out, err = host.ejecutar_comando("uname -a")

        # Assert
        assert out == "linea1\n" and err == "err\n"

    def test_ejecutar_comando_con_sudo_envia_la_contrasena_por_stdin(self, mocker):
        """Comandos con `sudo` deben recibir la contraseña por la entrada estándar."""
        # Arrange
        _, stdin = _construir_cliente_mockeado(mocker)
        host = Host(IP_DEMO, USER_DEMO, password=PASSWORD_DEMO)

        # Act
        host.ejecutar_comando("sudo -S lynis audit system")

        # Assert
        stdin.write.assert_called_once_with(PASSWORD_DEMO + "\n")
        stdin.flush.assert_called_once()

    def test_ejecutar_comando_sin_sudo_no_escribe_en_stdin(self, mocker):
        """Comandos sin `sudo` no deben filtrar la contraseña por stdin."""
        # Arrange
        _, stdin = _construir_cliente_mockeado(mocker)
        host = Host(IP_DEMO, USER_DEMO, password=PASSWORD_DEMO)

        # Act
        host.ejecutar_comando("ls /etc")

        # Assert
        stdin.write.assert_not_called()

    def test_ejecutar_comando_con_sudo_sin_password_no_intenta_escribir_en_stdin(self, mocker):
        """Si no hay contraseña configurada, no debe haber write a stdin."""
        # Arrange
        _, stdin = _construir_cliente_mockeado(mocker)
        host = Host(IP_DEMO, USER_DEMO, password=None)
        # Para evitar que `ejecutar_comando` llame a `conectar` y falle,
        # simulamos que ya hay cliente.
        host.client = MagicMock()
        host.client.exec_command.return_value = (stdin, MagicMock(read=lambda: b""), MagicMock(read=lambda: b""))

        # Act
        host.ejecutar_comando("sudo -S lynis audit system")

        # Assert
        stdin.write.assert_not_called()


# ---------------------------------------------------------------------------
# Cierre
# ---------------------------------------------------------------------------

@pytest.mark.unit
class TestCerrar:
    """`cerrar` debe ser idempotente: nunca debe fallar si no hay cliente."""

    def test_cerrar_invoca_close_cuando_hay_cliente(self, mocker):
        """Con cliente abierto, `cerrar` debe propagarse al `close()` de paramiko."""
        # Arrange
        instancia, _ = _construir_cliente_mockeado(mocker)
        host = Host(IP_DEMO, USER_DEMO, password=PASSWORD_DEMO)
        host.conectar()

        # Act
        host.cerrar()

        # Assert
        instancia.close.assert_called_once()

    def test_cerrar_no_falla_si_no_hay_cliente(self):
        """Si nunca se invocó `conectar`, `cerrar` debe ser un no-op silencioso."""
        # Arrange
        host = Host(IP_DEMO, USER_DEMO, password=PASSWORD_DEMO)
        assert host.client is None

        # Act / Assert (no debe lanzar)
        host.cerrar()
