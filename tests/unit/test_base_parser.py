"""Pruebas de la clase abstracta `core.base_parser.BaseParser`.

`BaseParser` formaliza el segundo eslabón del pipeline: traducir el log
crudo a un `ResultadoAuditoria`. Las pruebas verifican que la clase no es
instanciable directamente y que la firma del método obligatorio `parsear`
se respeta en cualquier subclase.
"""

import pytest

from core.base_parser import BaseParser
from core.resultado import ResultadoAuditoria


@pytest.mark.unit
class TestNoInstanciable:
    """`BaseParser` no debe poder construirse directamente."""

    def test_instanciar_base_parser_directamente_lanza_typeerror(self):
        """Python debe rechazar la instanciación de la clase abstracta."""
        # Arrange / Act / Assert
        with pytest.raises(TypeError):
            BaseParser()  # type: ignore[abstract]


@pytest.mark.unit
class TestSubclaseConcreta:
    """Cualquier subclase concreta puede instanciarse y se ajusta al contrato."""

    def test_subclase_que_implementa_parsear_se_instancia(self):
        """Implementar `parsear` satisface el contrato abstracto."""
        # Arrange
        class ParserFalso(BaseParser):
            def parsear(self, ruta_log: str) -> ResultadoAuditoria:
                return ResultadoAuditoria(
                    herramienta="falso", entries=[], avisos=[], sugerencias=[]
                )

        # Act
        parser = ParserFalso()

        # Assert
        assert isinstance(parser, BaseParser)

    def test_subclase_devuelve_un_resultadoauditoria(self):
        """El tipo de retorno declarado debe respetarse para que el flujo funcione."""
        # Arrange
        class ParserFalso(BaseParser):
            def parsear(self, ruta_log: str) -> ResultadoAuditoria:
                return ResultadoAuditoria(
                    herramienta="falso", entries=[], avisos=[], sugerencias=[]
                )

        # Act
        resultado = ParserFalso().parsear("ruta-irrelevante")

        # Assert
        assert isinstance(resultado, ResultadoAuditoria)
