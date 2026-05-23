"""Pruebas unitarias del dataclass `core.resultado.ResultadoAuditoria`.

`ResultadoAuditoria` es la representación canónica que el parser entrega a
la vista. Es importante validar que sus valores por defecto y que las
factorías de campos (`field(default_factory=dict)`) no generen el clásico
problema de "estado mutable compartido entre instancias".
"""

import pytest

from core.resultado import ResultadoAuditoria


@pytest.mark.unit
class TestValoresPorDefecto:
    """Comprueba los valores iniciales del dataclass."""

    def test_puntuacion_y_total_tests_arrancan_a_cero(self):
        """`puntuacion` y `total_tests` deben tener valor por defecto 0."""
        # Arrange / Act
        resultado = ResultadoAuditoria(
            herramienta="Lynis", entries=[], avisos=[], sugerencias=[]
        )

        # Assert
        assert resultado.puntuacion == 0 and resultado.total_tests == 0

    def test_sistema_y_extras_son_diccionarios_vacios_por_defecto(self):
        """`sistema` y `extras` deben construirse como dicts vacíos."""
        # Arrange / Act
        resultado = ResultadoAuditoria(
            herramienta="Lynis", entries=[], avisos=[], sugerencias=[]
        )

        # Assert
        assert resultado.sistema == {} and resultado.extras == {}


@pytest.mark.unit
class TestAislamientoDeFactoriasDeCampo:
    """
    Asegura que el uso de `field(default_factory=dict)` no acopla las
    instancias entre sí (regresión clásica de mutables como default).
    """

    def test_modificar_sistema_no_afecta_a_otra_instancia(self):
        """Cada instancia debe disponer de un dict `sistema` propio."""
        # Arrange
        primera = ResultadoAuditoria(
            herramienta="Lynis", entries=[], avisos=[], sugerencias=[]
        )
        segunda = ResultadoAuditoria(
            herramienta="Lynis", entries=[], avisos=[], sugerencias=[]
        )

        # Act
        primera.sistema["hostname"] = "host-a"

        # Assert
        assert "hostname" not in segunda.sistema

    def test_modificar_extras_no_afecta_a_otra_instancia(self):
        """Cada instancia debe disponer de un dict `extras` propio."""
        # Arrange
        primera = ResultadoAuditoria(
            herramienta="Lynis", entries=[], avisos=[], sugerencias=[]
        )
        segunda = ResultadoAuditoria(
            herramienta="Lynis", entries=[], avisos=[], sugerencias=[]
        )

        # Act
        primera.extras["clave"] = "valor"

        # Assert
        assert segunda.extras == {}


@pytest.mark.unit
class TestAsignacionDeCamposPosicionales:
    """Verifica que los campos obligatorios respetan el orden documentado."""

    def test_campos_obligatorios_se_asignan_por_posicion(self):
        """Los cuatro primeros parámetros del dataclass son posicionales."""
        # Arrange
        entries = [object()]
        avisos = [{"test_id": "X-1", "descripcion": "x"}]
        sugerencias = [{"test_id": "Y-1", "descripcion": "y"}]

        # Act
        resultado = ResultadoAuditoria("Lynis", entries, avisos, sugerencias)

        # Assert
        assert resultado.herramienta == "Lynis"
        assert resultado.entries is entries
        assert resultado.avisos is avisos
        assert resultado.sugerencias is sugerencias
