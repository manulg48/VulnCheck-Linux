"""Pruebas unitarias para `core.test_entry.TestEntry`.

Esta clase es el modelo elemental del dominio: representa cada uno de los
"hallazgos" que muestra Lynis. Su corrección es crítica porque dos métodos
internos derivan información que se enseña al usuario en la TUI:
`_limpiar_texto` (saneado de los códigos de control que Lynis emite por
terminal) y `_determinar_riesgo` (clasificación heurística del riesgo a
partir de palabras clave del log).
"""

import pytest

from core.test_entry import TestEntry


CATEGORIA_DEMO = "Auth"
DESCRIPCION_DEMO = "Comprobación SSH"


# ---------------------------------------------------------------------------
# Construcción
# ---------------------------------------------------------------------------

@pytest.mark.unit
class TestConstruccionEntry:
    """Verifica que el constructor compone correctamente cada atributo."""

    def test_construccion_almacena_categoria_descripcion_y_resultado_normales(self):
        """Una entrada normal debe conservar todos sus campos sin alteración."""
        # Arrange
        categoria = CATEGORIA_DEMO
        descripcion = DESCRIPCION_DEMO
        resultado = "OK"

        # Act
        entry = TestEntry(categoria, descripcion, resultado)

        # Assert
        assert entry.categoria == categoria
        assert entry.descripcion == descripcion
        assert entry.resultado == resultado

    def test_construccion_calcula_riesgo_durante_la_inicializacion(self):
        """El riesgo debe quedar derivado en `__init__`, no diferido."""
        # Arrange / Act
        entry = TestEntry(CATEGORIA_DEMO, DESCRIPCION_DEMO, "WARNING")

        # Assert
        assert hasattr(entry, "riesgo") and entry.riesgo == "ALTO"


# ---------------------------------------------------------------------------
# Limpieza de secuencias ANSI y códigos residuales de Lynis
# ---------------------------------------------------------------------------

@pytest.mark.unit
class TestLimpiezaTexto:
    """
    Lynis emite el log con códigos de control que deben eliminarse antes de
    mostrarse al usuario en la TUI.
    """

    def test_limpiar_texto_elimina_secuencias_ansi_estandar(self):
        """`\\x1b[31m`, `\\x1b[0m` y similares deben desaparecer."""
        # Arrange
        descripcion = "\x1b[31mTexto rojo\x1b[0m"

        # Act
        entry = TestEntry(CATEGORIA_DEMO, descripcion, "OK")

        # Assert
        assert entry.descripcion == "Texto rojo"

    def test_limpiar_texto_elimina_codigos_de_cursor_de_lynis(self):
        """Los marcadores `[2C-`, `[31C` propios de Lynis deben eliminarse y
        después aplicarse strip de los espacios circundantes."""
        # Arrange
        descripcion = "[2C- Detecting OS... [41C"

        # Act
        entry = TestEntry(CATEGORIA_DEMO, descripcion, "OK")

        # Assert
        assert entry.descripcion == "Detecting OS..."

    def test_limpiar_texto_aplica_strip_al_final(self):
        """El texto resultante no debe contener espacios externos."""
        # Arrange
        resultado = "   \x1b[1mDONE\x1b[0m   "

        # Act
        entry = TestEntry(CATEGORIA_DEMO, DESCRIPCION_DEMO, resultado)

        # Assert
        assert entry.resultado == "DONE"

    def test_limpiar_texto_no_altera_cadena_sin_secuencias_de_control(self):
        """Una cadena ya limpia debe permanecer idéntica salvo por strip."""
        # Arrange
        descripcion = "Comprobación habitual"

        # Act
        entry = TestEntry(CATEGORIA_DEMO, descripcion, "OK")

        # Assert
        assert entry.descripcion == descripcion


# ---------------------------------------------------------------------------
# Clasificación de riesgo
# ---------------------------------------------------------------------------

PALABRAS_RIESGO_ALTO = ["PELIGRO", "WARNING", "INSEGURO", "EXPUESTO", "DIFERENTE"]
PALABRAS_RIESGO_MEDIO = ["SUGERENCIA", "SUGGESTION", "DÉBIL"]


@pytest.mark.unit
class TestClasificacionRiesgo:
    """
    `_determinar_riesgo` aplica una heurística por palabras clave que
    determina cómo se colorea cada fila en la TUI. La cobertura de cada
    término es imprescindible para garantizar la coherencia visual.
    """

    @pytest.mark.parametrize("palabra", PALABRAS_RIESGO_ALTO)
    def test_determinar_riesgo_devuelve_alto_para_cada_palabra_critica(self, palabra):
        """Todas las palabras configuradas como críticas deben elevar el riesgo a ALTO."""
        # Arrange / Act
        entry = TestEntry(CATEGORIA_DEMO, DESCRIPCION_DEMO, palabra)

        # Assert
        assert entry.riesgo == "ALTO"

    @pytest.mark.parametrize("palabra", PALABRAS_RIESGO_MEDIO)
    def test_determinar_riesgo_devuelve_medio_para_palabras_de_aviso(self, palabra):
        """Las palabras consideradas avisos deben clasificarse como MEDIO."""
        # Arrange / Act
        entry = TestEntry(CATEGORIA_DEMO, DESCRIPCION_DEMO, palabra)

        # Assert
        assert entry.riesgo == "MEDIO"

    @pytest.mark.parametrize("texto", ["OK", "DONE", "FOUND", "ENCONTRADO", "NINGUNO"])
    def test_determinar_riesgo_devuelve_bajo_cuando_no_hay_palabras_clave(self, texto):
        """En ausencia de palabras clave el riesgo debe ser BAJO (caso por defecto)."""
        # Arrange / Act
        entry = TestEntry(CATEGORIA_DEMO, DESCRIPCION_DEMO, texto)

        # Assert
        assert entry.riesgo == "BAJO"

    @pytest.mark.parametrize(
        "texto_mixto",
        ["warning", "Warning", "wArNiNg", "  Peligro inminente "],
    )
    def test_determinar_riesgo_es_insensible_a_mayusculas_y_minusculas(self, texto_mixto):
        """La heurística debe reconocer la palabra independientemente de la caja."""
        # Arrange / Act
        entry = TestEntry(CATEGORIA_DEMO, DESCRIPCION_DEMO, texto_mixto)

        # Assert
        assert entry.riesgo == "ALTO"

    def test_determinar_riesgo_palabra_critica_tiene_prioridad_sobre_aviso(self):
        """
        Cuando aparecen simultáneamente una palabra crítica y una de aviso,
        debe imponerse la primera porque la rama "ALTO" se evalúa antes que
        la rama "MEDIO" en la implementación.
        """
        # Arrange
        resultado = "WARNING y SUGERENCIA"

        # Act
        entry = TestEntry(CATEGORIA_DEMO, DESCRIPCION_DEMO, resultado)

        # Assert
        assert entry.riesgo == "ALTO"
