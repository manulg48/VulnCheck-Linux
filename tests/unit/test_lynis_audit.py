"""Pruebas unitarias para `modules.lynis.LynisAudit`.

`LynisAudit` es la clase concreta de auditoría: construye el comando que
debe lanzarse contra el host SSH y guarda su salida en `self.detalles`.
Las pruebas usan un host mockeado: no hay conexión real ni dependencia
de la herramienta `lynis` instalada en el sistema.
"""

from unittest.mock import MagicMock

import pytest

from modules.lynis import LynisAudit


COMANDO_LYNIS_BASE = "lynis audit system --nocolors --quick"
SALIDA_LYNIS_FALSA = "[+] Initializing program\n"


def _host_falso(salida_stdout: str = SALIDA_LYNIS_FALSA) -> MagicMock:
    """Construye un mock que se comporta como un `core.host.Host`."""
    h = MagicMock(name="HostFalso")
    h.ejecutar_comando.return_value = (salida_stdout, "")
    return h


@pytest.mark.unit
class TestPropiedadNombre:
    """`nombre` se utiliza al construir la ruta de log y la cabecera de la TUI."""

    def test_nombre_devuelve_la_cadena_documentada(self):
        """El nombre legible del módulo debe ser exactamente 'Auditoría Lynis'."""
        # Arrange / Act
        audit = LynisAudit()

        # Assert
        assert audit.nombre == "Auditoría Lynis"


@pytest.mark.unit
class TestConstruccionDelComando:
    """`LynisAudit.ejecutar` debe construir el comando con o sin `sudo -S` según `use_sudo`."""

    def test_ejecutar_sin_sudo_lanza_el_comando_base(self):
        """Por defecto, el comando se ejecuta sin escalado de privilegios."""
        # Arrange
        audit = LynisAudit(use_sudo=False)
        host = _host_falso()

        # Act
        audit.ejecutar(host)

        # Assert
        host.ejecutar_comando.assert_called_once_with(COMANDO_LYNIS_BASE)

    def test_ejecutar_con_sudo_antepone_el_prefijo_sudo_s(self):
        """Cuando `use_sudo=True`, el comando debe iniciar por `sudo -S `."""
        # Arrange
        audit = LynisAudit(use_sudo=True)
        host = _host_falso()

        # Act
        audit.ejecutar(host)

        # Assert
        host.ejecutar_comando.assert_called_once_with(f"sudo -S {COMANDO_LYNIS_BASE}")


@pytest.mark.unit
class TestPersistenciaDeDetalles:
    """`self.detalles` debe contener la salida bruta que devuelva el host."""

    def test_ejecutar_almacena_stdout_en_detalles(self):
        """El log que se persiste a disco proviene de `detalles`, no de `stderr`."""
        # Arrange
        audit = LynisAudit()
        host = _host_falso(salida_stdout="contenido-largo-del-log")

        # Act
        audit.ejecutar(host)

        # Assert
        assert audit.detalles == "contenido-largo-del-log"

    def test_ejecutar_descarta_stderr_y_solo_guarda_stdout(self):
        """`stderr` no debe contaminar `detalles`, ni siquiera concatenado."""
        # Arrange
        audit = LynisAudit()
        host = MagicMock()
        host.ejecutar_comando.return_value = ("stdout-real", "STDERR-NO-DEBE-APARECER")

        # Act
        audit.ejecutar(host)

        # Assert
        assert "STDERR" not in audit.detalles and audit.detalles == "stdout-real"
