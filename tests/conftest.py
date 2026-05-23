"""Fixtures comunes a toda la suite de pruebas.

Centralizar aquí los datos reutilizables (rutas a logs de muestra, hosts de
ejemplo, factorías de mocks de paramiko) reduce la duplicación y mejora la
trazabilidad de cada prueba con respecto al diseño de la aplicación.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest


# ---------------------------------------------------------------------------
# Configuración de rutas: añadir la raíz del proyecto al sys.path para que los
# imports `core.*`, `modules.*`, `controllers.*` funcionen igual que en main.py.
# ---------------------------------------------------------------------------

_RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
if str(_RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(_RAIZ_PROYECTO))


# ---------------------------------------------------------------------------
# Rutas a los logs de muestra (fixtures estáticos)
# ---------------------------------------------------------------------------

DIR_FIXTURES = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture(scope="session")
def ruta_log_completo() -> Path:
    """Log Lynis real procedente de una auditoría sobre Ubuntu 24.04."""
    return DIR_FIXTURES / "lynis_log_completo.log"


@pytest.fixture(scope="session")
def ruta_log_minimo() -> Path:
    """Log Lynis mínimo válido: una sección, un test, un aviso y una sugerencia."""
    return DIR_FIXTURES / "lynis_log_minimo.log"


@pytest.fixture(scope="session")
def ruta_log_vacio() -> Path:
    """Log Lynis vacío para validar la robustez del parser ante ausencia total de datos."""
    return DIR_FIXTURES / "lynis_log_vacio.log"


@pytest.fixture(scope="session")
def ruta_log_corrupto() -> Path:
    """Log Lynis con líneas malformadas y restos de códigos ANSI."""
    return DIR_FIXTURES / "lynis_log_corrupto.log"


# ---------------------------------------------------------------------------
# Hosts de ejemplo
# ---------------------------------------------------------------------------

@pytest.fixture
def host_password_ejemplo() -> dict:
    """Host configurado para autenticación por contraseña."""
    return {
        "nombre": "ubuntu_pruebas",
        "ip": "192.168.56.101",
        "usuario": "manuel",
        "key_path": None,
    }


@pytest.fixture
def host_clave_ejemplo() -> dict:
    """Host configurado para autenticación por clave SSH."""
    return {
        "nombre": "ubuntu_clave",
        "ip": "10.0.0.42",
        "usuario": "auditor",
        "key_path": "/home/auditor/.ssh/id_ed25519",
    }


# ---------------------------------------------------------------------------
# Mocks reutilizables de paramiko
# ---------------------------------------------------------------------------

@pytest.fixture
def cliente_ssh_mockeado(mocker):
    """
    Sustituye `paramiko.SSHClient` por un MagicMock con stdin/stdout/stderr
    configurables. Devuelve la instancia ya construida para que cada prueba
    pueda parametrizar la salida que devuelve `exec_command`.
    """
    instancia = MagicMock()
    instancia.exec_command.return_value = (
        MagicMock(),                                # stdin
        _flujo_simulado(b""),                       # stdout
        _flujo_simulado(b""),                       # stderr
    )
    mocker.patch("paramiko.SSHClient", return_value=instancia)
    mocker.patch("paramiko.AutoAddPolicy", return_value=MagicMock())
    return instancia


def _flujo_simulado(contenido: bytes) -> MagicMock:
    """Simula un flujo de paramiko (`Channel.makefile`) cuyo `read` devuelve `contenido`."""
    flujo = MagicMock()
    flujo.read.return_value = contenido
    return flujo


# ---------------------------------------------------------------------------
# Aislamiento de core.config: redirige _RUTA_CONFIG a un fichero temporal.
# ---------------------------------------------------------------------------

@pytest.fixture
def config_aislado(tmp_path, monkeypatch):
    """
    Redirige el fichero de configuración del módulo `core.config` a un
    fichero dentro de `tmp_path`, garantizando que las pruebas nunca
    tocan el `config.json` real del proyecto.
    """
    from core import config as modulo_config

    ruta_temporal = tmp_path / "config.json"
    monkeypatch.setattr(modulo_config, "_RUTA_CONFIG", str(ruta_temporal))
    return ruta_temporal
