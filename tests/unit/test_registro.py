"""Pruebas unitarias del registro de módulos `core.registro`.

`MODULOS` es la tabla de módulos de auditoría disponibles. Su contrato es
estable: cada entrada debe exponer las claves esperadas por el controlador
para poder instanciar el flujo completo.
"""

import inspect

import pytest

from core.base_abstracta import BaseAudit
from core.base_parser import BaseParser
from core.registro import MODULOS


CLAVES_OBLIGATORIAS = {"nombre", "audit_cls", "parser_cls", "dir_logs"}


@pytest.mark.unit
class TestEstructuraDelRegistro:
    """Cada entrada del registro respeta el contrato esperado por el controlador."""

    def test_existe_al_menos_un_modulo_registrado(self):
        """El registro no debe estar vacío: la app no podría operar."""
        # Arrange / Act / Assert
        assert len(MODULOS) >= 1

    def test_lynis_es_un_modulo_registrado(self):
        """Lynis es el módulo de referencia del TFG y debe estar presente."""
        # Arrange / Act / Assert
        assert "lynis" in MODULOS

    @pytest.mark.parametrize("clave_modulo", list(MODULOS.keys()))
    def test_cada_modulo_define_las_claves_obligatorias(self, clave_modulo):
        """Cada entrada de `MODULOS` debe exponer las cuatro claves del contrato."""
        # Arrange
        modulo = MODULOS[clave_modulo]

        # Act
        claves_presentes = set(modulo.keys())

        # Assert
        assert CLAVES_OBLIGATORIAS.issubset(claves_presentes)


@pytest.mark.unit
class TestTiposDelContrato:
    """Las clases registradas heredan de las abstractas correspondientes."""

    @pytest.mark.parametrize("clave_modulo", list(MODULOS.keys()))
    def test_audit_cls_es_subclase_de_base_audit(self, clave_modulo):
        """`audit_cls` debe ser una subclase concreta de `BaseAudit`."""
        # Arrange
        cls = MODULOS[clave_modulo]["audit_cls"]

        # Act / Assert
        assert inspect.isclass(cls) and issubclass(cls, BaseAudit)

    @pytest.mark.parametrize("clave_modulo", list(MODULOS.keys()))
    def test_parser_cls_es_subclase_de_base_parser(self, clave_modulo):
        """`parser_cls` debe ser una subclase concreta de `BaseParser`."""
        # Arrange
        cls = MODULOS[clave_modulo]["parser_cls"]

        # Act / Assert
        assert inspect.isclass(cls) and issubclass(cls, BaseParser)

    @pytest.mark.parametrize("clave_modulo", list(MODULOS.keys()))
    def test_nombre_y_dir_logs_son_cadenas_no_vacias(self, clave_modulo):
        """Los campos textuales del registro no pueden quedar en blanco."""
        # Arrange
        modulo = MODULOS[clave_modulo]

        # Act / Assert
        assert isinstance(modulo["nombre"], str) and modulo["nombre"]
        assert isinstance(modulo["dir_logs"], str) and modulo["dir_logs"]
