"""Pruebas unitarias del módulo `core.config`.

`core.config` implementa la persistencia mínima del proyecto: el catálogo de
hosts auditables, almacenado en `config.json`. Las pruebas usan la fixture
`config_aislado` (definida en `conftest.py`) que redirige `_RUTA_CONFIG` a
un fichero temporal mediante `monkeypatch`, garantizando que la suite no
modifica el `config.json` real.
"""

import json

import pytest

from core import config


HOST_DEMO = {
    "nombre": "ubuntu_pruebas",
    "ip": "192.168.56.101",
    "usuario": "manuel",
    "key_path": None,
}

HOST_DEMO_ACENTOS = {
    "nombre": "ñandú-revisión",
    "ip": "10.0.0.1",
    "usuario": "auditor",
    "key_path": None,
}


@pytest.mark.unit
class TestInicializacionFichero:
    """
    El módulo debe ser capaz de operar incluso cuando el fichero de
    configuración aún no existe (primera ejecución de la aplicación).
    """

    def test_cargar_hosts_crea_fichero_inicial_cuando_no_existe(self, config_aislado):
        """Si no hay `config.json`, `cargar_hosts` lo crea y devuelve lista vacía."""
        # Arrange
        assert not config_aislado.exists()

        # Act
        hosts = config.cargar_hosts()

        # Assert
        assert hosts == [] and config_aislado.exists()

    def test_cargar_hosts_devuelve_lista_vacia_con_estructura_minima(self, config_aislado):
        """Tras crear el fichero, su contenido debe ser `{"hosts": []}`."""
        # Arrange
        config.cargar_hosts()  # provoca la creación

        # Act
        contenido = json.loads(config_aislado.read_text(encoding="utf-8"))

        # Assert
        assert contenido == {"hosts": []}


@pytest.mark.unit
class TestAniadirHost:
    """Comprobaciones del CRUD: alta de hosts."""

    def test_aniadir_host_persiste_la_entrada_en_disco(self, config_aislado):
        """Tras `añadir_host`, el contenido en disco debe incluir la entrada."""
        # Arrange / Act
        config.añadir_host(HOST_DEMO)

        # Assert
        contenido = json.loads(config_aislado.read_text(encoding="utf-8"))
        assert contenido["hosts"] == [HOST_DEMO]

    def test_aniadir_varios_hosts_los_acumula_en_orden(self, config_aislado):
        """Hosts añadidos en serie se conservan en el mismo orden de inserción."""
        # Arrange
        primero = {**HOST_DEMO, "nombre": "primero"}
        segundo = {**HOST_DEMO, "nombre": "segundo"}

        # Act
        config.añadir_host(primero)
        config.añadir_host(segundo)

        # Assert
        nombres = [h["nombre"] for h in config.cargar_hosts()]
        assert nombres == ["primero", "segundo"]


@pytest.mark.unit
class TestEliminarHost:
    """Comprobaciones del CRUD: baja de hosts."""

    def test_eliminar_host_existente_retira_la_entrada(self, config_aislado):
        """`eliminar_host` retira el host por nombre."""
        # Arrange
        config.añadir_host(HOST_DEMO)

        # Act
        config.eliminar_host(HOST_DEMO["nombre"])

        # Assert
        assert config.cargar_hosts() == []

    def test_eliminar_host_inexistente_es_idempotente(self, config_aislado):
        """Eliminar un host que no existe no debe lanzar excepción ni alterar el resto."""
        # Arrange
        config.añadir_host(HOST_DEMO)
        antes = config.cargar_hosts()

        # Act
        config.eliminar_host("no-existe")

        # Assert
        assert config.cargar_hosts() == antes


@pytest.mark.unit
class TestPersistenciaUTF8:
    """
    Justifica el uso de `ensure_ascii=False`: los nombres de host con
    acentos y eñes son válidos en castellano y deben conservarse legibles
    en disco.
    """

    def test_persistencia_de_nombres_con_acentos_y_enie_es_correcta(self, config_aislado):
        """Los caracteres no-ASCII se preservan tras escritura y relectura."""
        # Arrange / Act
        config.añadir_host(HOST_DEMO_ACENTOS)
        cargado = config.cargar_hosts()

        # Assert
        assert cargado == [HOST_DEMO_ACENTOS]

    def test_fichero_almacena_caracteres_no_ascii_en_su_forma_original(self, config_aislado):
        """El JSON en disco debe contener `ñ` y `ó` literalmente, no escapados."""
        # Arrange
        config.añadir_host(HOST_DEMO_ACENTOS)

        # Act
        contenido_bruto = config_aislado.read_text(encoding="utf-8")

        # Assert
        assert "ñandú-revisión" in contenido_bruto


@pytest.mark.unit
class TestEstadoInternoDelModulo:
    """
    Prueba de regresión del hallazgo H-1, ya corregido. Verifica que
    `core.config._leer()` no devuelve la misma referencia que la
    constante `_ESTRUCTURA_INICIAL`, de modo que `añadir_host` y
    `guardar_hosts` no pueden mutarla por error. El fix consiste en
    devolver `copy.deepcopy(_ESTRUCTURA_INICIAL)` cuando el fichero
    de configuración no existe.
    """

    def test_aniadir_host_no_contamina_la_estructura_inicial_del_modulo(self, config_aislado):
        """Tras añadir un host, `_ESTRUCTURA_INICIAL` debe seguir vacía."""
        # Arrange / Act
        config.añadir_host(HOST_DEMO)

        # Assert
        assert config._ESTRUCTURA_INICIAL == {"hosts": []}


@pytest.mark.unit
class TestGuardarHosts:
    """`guardar_hosts` reemplaza la lista completa preservando otras claves."""

    def test_guardar_hosts_reemplaza_la_lista_completa(self, config_aislado):
        """La nueva lista sobrescribe a la anterior."""
        # Arrange
        config.añadir_host(HOST_DEMO)
        nueva_lista = [HOST_DEMO_ACENTOS]

        # Act
        config.guardar_hosts(nueva_lista)

        # Assert
        assert config.cargar_hosts() == nueva_lista
