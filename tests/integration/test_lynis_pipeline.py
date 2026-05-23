"""Pruebas de integración del pipeline `LynisParser → ResultadoAuditoria`.

A diferencia de los tests unitarios, aquí no se inspeccionan regex
aisladas: se ejecuta el parser sobre el log real completo (fichero copia
de `logs/192.168.56.101/auditoría_lynis/audit_*.log`) y se verifican las
**invariantes globales** que la TUI espera recibir.
"""

import pytest

from modules.lynis_parser import LynisParser
from core.resultado import ResultadoAuditoria
from core.test_entry import TestEntry


NUMERO_MINIMO_DE_ENTRIES = 100
NIVELES_DE_RIESGO_VALIDOS = {"ALTO", "MEDIO", "BAJO"}


@pytest.mark.integration
class TestInvariantesDelPipeline:
    """
    El pipeline debe respetar contratos globales que la vista asume:
      * tipos correctos en cada campo,
      * valores numéricos dentro de rango,
      * homogeneidad de los elementos de las listas.
    """

    def test_pipeline_devuelve_resultadoauditoria(self, ruta_log_completo):
        """Tipo de retorno del pipeline completo."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_completo))

        # Assert
        assert isinstance(resultado, ResultadoAuditoria)

    def test_pipeline_genera_al_menos_n_entries_para_un_log_real(self, ruta_log_completo):
        """Un log real de Ubuntu 24.04 produce abundantes entries."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_completo))

        # Assert
        assert len(resultado.entries) >= NUMERO_MINIMO_DE_ENTRIES

    def test_pipeline_hardening_index_dentro_de_rango_oficial(self, ruta_log_completo):
        """Lynis garantiza que `Hardening index` ∈ [0, 100]."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_completo))

        # Assert
        assert 0 <= resultado.puntuacion <= 100

    def test_pipeline_total_tests_es_un_entero_positivo(self, ruta_log_completo):
        """`Tests performed` siempre debe ser > 0 en un log real."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_completo))

        # Assert
        assert isinstance(resultado.total_tests, int) and resultado.total_tests > 0

    def test_pipeline_hostname_no_vacio(self, ruta_log_completo):
        """La identificación del equipo es imprescindible para la cabecera de la TUI."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_completo))

        # Assert
        assert resultado.sistema.get("hostname")

    def test_pipeline_todas_las_entries_son_testentry(self, ruta_log_completo):
        """La lista de entries debe ser homogénea en tipo."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_completo))

        # Assert
        assert all(isinstance(e, TestEntry) for e in resultado.entries)

    def test_pipeline_todas_las_entries_clasifican_riesgo_valido(self, ruta_log_completo):
        """El riesgo debe pertenecer al conjunto definido por `_determinar_riesgo`."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_completo))

        # Assert
        riesgos = {e.riesgo for e in resultado.entries}
        assert riesgos.issubset(NIVELES_DE_RIESGO_VALIDOS)

    def test_pipeline_avisos_y_sugerencias_tienen_test_id_no_vacio(self, ruta_log_completo):
        """Cada aviso/sugerencia debe llevar siempre un `test_id` legible."""
        # Arrange / Act
        resultado = LynisParser().parsear(str(ruta_log_completo))

        # Assert
        for item in resultado.avisos + resultado.sugerencias:
            assert item["test_id"]
            assert item["descripcion"]
