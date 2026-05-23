"""Pruebas unitarias para `modules.lynis_parser.LynisParser`.

`LynisParser` concentra la lógica más compleja del proyecto: traducir el
log textual de Lynis a un `ResultadoAuditoria` estructurado mediante una
batería de expresiones regulares. Las pruebas siguen tres ejes:

  1. **Casos completos**: se ejecutan sobre los logs `lynis_log_*.log`
     ubicados en `tests/fixtures/` (mínimo, vacío, corrupto y completo).
  2. **Casos parametrizados**: pares (línea de entrada → resultado
     esperado) para los regex más críticos.
  3. **Robustez**: el parser nunca debe lanzar excepción ante un fichero
     vacío o líneas malformadas.
"""

import re

import pytest

from modules.lynis_parser import (
    LynisParser,
    _RE_HARDENING,
    _RE_LYNIS_VER,
    _RE_SECCION,
    _RE_SUGERENCIA,
    _RE_TEST,
    _RE_TESTS,
    _RE_WARNING,
)
from core.resultado import ResultadoAuditoria
from core.test_entry import TestEntry


# ---------------------------------------------------------------------------
# Casos completos: log mínimo
# ---------------------------------------------------------------------------

@pytest.mark.unit
class TestLogMinimo:
    """Validación del fixture mínimo, construido a propósito para cubrir todas las ramas."""

    def test_parsear_log_minimo_devuelve_resultado_auditoria(self, ruta_log_minimo):
        """El parser debe devolver siempre un `ResultadoAuditoria`."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_minimo))

        # Assert
        assert isinstance(resultado, ResultadoAuditoria)
        assert resultado.herramienta == "Lynis"

    def test_parsear_log_minimo_detecta_la_unica_entrada_de_test(self, ruta_log_minimo):
        """El log mínimo contiene una única línea de test válida."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_minimo))

        # Assert
        assert len(resultado.entries) == 1
        assert isinstance(resultado.entries[0], TestEntry)

    def test_parsear_log_minimo_extrae_el_aviso(self, ruta_log_minimo):
        """El parser debe ubicar el bloque `Warnings (N)` y extraer su contenido."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_minimo))

        # Assert
        assert resultado.avisos == [
            {"descripcion": "Found one or more vulnerable packages.", "test_id": "PKGS-7392"}
        ]

    def test_parsear_log_minimo_extrae_la_sugerencia(self, ruta_log_minimo):
        """El parser debe ubicar el bloque `Suggestions (N)` y extraer su contenido."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_minimo))

        # Assert
        assert resultado.sugerencias == [
            {
                "descripcion": (
                    "Install fail2ban to automatically ban hosts that "
                    "commit multiple authentication errors."
                ),
                "test_id": "DEB-0880",
            }
        ]

    def test_parsear_log_minimo_extrae_hardening_index_y_total_tests(self, ruta_log_minimo):
        """`Hardening index` y `Tests performed` deben quedar reflejados como enteros."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_minimo))

        # Assert
        assert resultado.puntuacion == 50 and resultado.total_tests == 100

    def test_parsear_log_minimo_rellena_metadatos_del_sistema(self, ruta_log_minimo):
        """Los campos del bloque `Program version / Operating system / ...` deben leerse."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_minimo))

        # Assert
        assert resultado.sistema["hostname"] == "host-pruebas-minimo"
        assert resultado.sistema["os_nombre"] == "Ubuntu"
        assert resultado.sistema["os_version"] == "24.04"
        assert resultado.sistema["kernel"] == "6.14.0"
        assert resultado.sistema["hardware"] == "x86_64"
        assert resultado.sistema["herramienta_version"] == "3.0.9"


# ---------------------------------------------------------------------------
# Casos de robustez: log vacío y corrupto
# ---------------------------------------------------------------------------

@pytest.mark.unit
class TestRobustez:
    """El parser debe sobrevivir a entradas anormales sin lanzar excepción."""

    def test_parsear_log_vacio_no_lanza_excepcion(self, ruta_log_vacio):
        """Un fichero vacío debe devolver un `ResultadoAuditoria` con listas vacías."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_vacio))

        # Assert
        assert resultado.entries == [] and resultado.avisos == [] and resultado.sugerencias == []
        assert resultado.puntuacion == 0 and resultado.total_tests == 0

    def test_parsear_log_corrupto_ignora_lineas_malformadas(self, ruta_log_corrupto):
        """
        Las líneas que no se ajustan a ningún patrón deben omitirse en
        silencio: el parser nunca debe propagar excepción al controlador.
        Definimos «log corrupto» como un fichero con (i) líneas que no
        cumplen ninguno de los regex documentados, (ii) campos numéricos
        inválidos como `Hardening index : no_es_numero` y (iii) residuos
        ANSI mal formados. La justificación de esta definición figura en
        la sección «Estrategia» del README de pruebas.
        """
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_corrupto))

        # Assert
        assert isinstance(resultado, ResultadoAuditoria)
        assert resultado.puntuacion == 0
        assert resultado.total_tests == 0


# ---------------------------------------------------------------------------
# Casos parametrizados: regex de tests, warnings y sugerencias
# ---------------------------------------------------------------------------

LINEAS_TEST_VALIDAS = [
    ("[2C- Detecting OS... [41C [ DONE ]",     ("Detecting OS...", "DONE")),
    ("[8C- ModemManager.service:[30C [ MEDIO ]", ("ModemManager.service:", "MEDIO")),
    ("[8C- alsa-state.service:[32C [ INSEGURO ]", ("alsa-state.service:", "INSEGURO")),
    ("[4C- Checking /bin... [38C [ FOUND ]",   ("Checking /bin...", "FOUND")),
]

LINEAS_TEST_INVALIDAS = [
    "",
    "texto sin formato",
    "* Sugerencia parecida pero sin corchete",
    "- texto pero falta el cierre [SIN-CERRAR",
]


@pytest.mark.unit
class TestRegexTest:
    """`_RE_TEST` debe casar las líneas que representan resultados de tests."""

    @pytest.mark.parametrize("linea, esperado", LINEAS_TEST_VALIDAS)
    def test_regex_test_extrae_descripcion_y_resultado(self, linea, esperado):
        """La descripción y el resultado deben capturarse en los grupos 1 y 2."""
        # Arrange / Act
        m = _RE_TEST.search(linea)

        # Assert
        assert m is not None
        descripcion_limpia = TestEntry("c", m.group(1), m.group(2))
        assert (descripcion_limpia.descripcion, descripcion_limpia.resultado) == esperado

    @pytest.mark.parametrize("linea_invalida", LINEAS_TEST_INVALIDAS)
    def test_regex_test_no_casa_lineas_invalidas(self, linea_invalida):
        """Líneas que no representan un resultado de test no deben casarse."""
        # Arrange / Act
        m = _RE_TEST.search(linea_invalida)

        # Assert
        assert m is None


LINEAS_WARNING_VALIDAS = [
    ("! Vulnerable package found. [PKGS-7392]", "Vulnerable package found.", "PKGS-7392"),
    ("! Risky permission detected. [FILE-7524]", "Risky permission detected.", "FILE-7524"),
]

LINEAS_SUGERENCIA_VALIDAS = [
    (
        "* Install fail2ban to automatically ban hosts. [DEB-0880]",
        "Install fail2ban to automatically ban hosts.",
        "DEB-0880",
    ),
    (
        "* Consider hardening system services [BOOT-5264]",
        "Consider hardening system services",
        "BOOT-5264",
    ),
]


@pytest.mark.unit
class TestRegexAvisosYSugerencias:
    """Validación independiente de `_RE_WARNING` y `_RE_SUGERENCIA`."""

    @pytest.mark.parametrize("linea, descripcion, test_id", LINEAS_WARNING_VALIDAS)
    def test_regex_warning_extrae_descripcion_y_test_id(self, linea, descripcion, test_id):
        """Los warnings deben separar descripción y `test_id` (mayúsculas-numérico)."""
        # Arrange / Act
        m = _RE_WARNING.search(linea)

        # Assert
        assert m is not None
        assert m.group(1).strip() == descripcion and m.group(2) == test_id

    @pytest.mark.parametrize("linea, descripcion, test_id", LINEAS_SUGERENCIA_VALIDAS)
    def test_regex_sugerencia_extrae_descripcion_y_test_id(self, linea, descripcion, test_id):
        """Las sugerencias siguen un patrón análogo pero comenzando por `*`."""
        # Arrange / Act
        m = _RE_SUGERENCIA.search(linea)

        # Assert
        assert m is not None
        assert m.group(1).strip() == descripcion and m.group(2) == test_id


# ---------------------------------------------------------------------------
# Casos parametrizados: regex de sección, versión y métricas globales
# ---------------------------------------------------------------------------

@pytest.mark.unit
class TestRegexMetadatos:
    """Otros regex auxiliares: sección, versión Lynis, hardening index y total tests."""

    @pytest.mark.parametrize(
        "linea, categoria_esperada",
        [
            ("[+] Initializing program", "Initializing program"),
            ("[+] Arranque y servicios", "Arranque y servicios"),
        ],
    )
    def test_regex_seccion_captura_nombre_de_categoria(self, linea, categoria_esperada):
        """`[+] <nombre>` define la categoría activa para los entries siguientes."""
        # Arrange / Act
        m = _RE_SECCION.match(linea)

        # Assert
        assert m is not None and m.group(1).strip() == categoria_esperada

    def test_regex_lynis_version_se_extrae_correctamente(self):
        """`[ Lynis X.Y.Z ]` debe permitir recuperar la versión exacta."""
        # Arrange / Act
        m = _RE_LYNIS_VER.search("[ Lynis 3.0.9 ]")

        # Assert
        assert m is not None and m.group(1) == "3.0.9"

    def test_regex_hardening_index_devuelve_un_entero(self):
        """El hardening index se exporta como entero, no como string."""
        # Arrange / Act
        m = _RE_HARDENING.search("Hardening index : 61 [############        ]")

        # Assert
        assert m is not None and int(m.group(1)) == 61

    def test_regex_tests_performed_devuelve_un_entero(self):
        """`Tests performed : N` se exporta como entero."""
        # Arrange / Act
        m = _RE_TESTS.search("Tests performed : 238")

        # Assert
        assert m is not None and int(m.group(1)) == 238


# ---------------------------------------------------------------------------
# Casos completos: log Lynis completo (procedente de una auditoría real)
# ---------------------------------------------------------------------------

@pytest.mark.unit
class TestLogCompleto:
    """
    Validación sobre el log real (`lynis_log_completo.log`). Estos
    valores se calcularon ejecutando el parser sobre el fichero; sirven
    como prueba de regresión: si los regex se modificaran en el futuro,
    estos números cambiarían y la prueba lo detectaría.
    """

    def test_parsear_log_completo_extrae_metricas_globales(self, ruta_log_completo):
        """Hardening index y total de tests del log real."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_completo))

        # Assert
        assert resultado.puntuacion == 61
        assert resultado.total_tests == 238

    def test_parsear_log_completo_identifica_metadatos_del_sistema(self, ruta_log_completo):
        """El hostname y la versión de Lynis del log real."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_completo))

        # Assert
        assert resultado.sistema["hostname"] == "ubuntu-tfg"
        assert resultado.sistema["herramienta_version"] == "3.0.9"
        assert resultado.sistema["os_nombre"] == "Ubuntu"

    def test_parsear_log_completo_genera_listas_no_vacias_de_entries_y_sugerencias(self, ruta_log_completo):
        """El log real contiene cientos de entries y decenas de sugerencias."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_completo))

        # Assert
        assert len(resultado.entries) > 100
        assert len(resultado.sugerencias) == 41

    def test_parsear_log_completo_no_genera_avisos_cuando_lynis_dice_great_no_warnings(
        self, ruta_log_completo
    ):
        """
        El log real muestra «Great, no warnings» sin sección `Warnings (N)`.
        En consecuencia la lista de avisos debe quedar vacía.
        """
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_completo))

        # Assert
        assert resultado.avisos == []
