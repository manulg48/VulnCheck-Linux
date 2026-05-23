"""Pruebas de la clase abstracta `core.base_abstracta.BaseAudit`.

`BaseAudit` define el contrato que cumple todo módulo de auditoría: estado
inicial (`detalles`, `use_sudo`) y método obligatorio `ejecutar`. Las
pruebas verifican que la abstracción funciona como tal —la clase no es
instanciable directamente— y que el contrato puede materializarse mediante
una subclase concreta.
"""

import pytest

from core.base_abstracta import BaseAudit


@pytest.mark.unit
class TestNoInstanciable:
    """`BaseAudit` no debe poder construirse directamente."""

    def test_instanciar_base_audit_directamente_lanza_typeerror(self):
        """Python debe rechazar la instanciación de la clase abstracta."""
        # Arrange / Act / Assert
        with pytest.raises(TypeError):
            BaseAudit()  # type: ignore[abstract]


@pytest.mark.unit
class TestSubclaseConcreta:
    """Una subclase que implemente `ejecutar` ya puede instanciarse."""

    def test_subclase_concreta_se_puede_instanciar(self):
        """Implementar `ejecutar` satisface el contrato abstracto."""
        # Arrange
        class AuditFalso(BaseAudit):
            def ejecutar(self, host):
                return None

        # Act
        instancia = AuditFalso()

        # Assert
        assert isinstance(instancia, BaseAudit)

    def test_constructor_inicializa_detalles_vacio_y_sudo_falso_por_defecto(self):
        """El estado inicial debe estar bien definido (UX consistente entre módulos)."""
        # Arrange
        class AuditFalso(BaseAudit):
            def ejecutar(self, host):
                return None

        # Act
        instancia = AuditFalso()

        # Assert
        assert instancia.detalles == "" and instancia.use_sudo is False

    def test_constructor_acepta_use_sudo_true(self):
        """El parámetro `use_sudo=True` debe propagarse al atributo."""
        # Arrange
        class AuditFalso(BaseAudit):
            def ejecutar(self, host):
                return None

        # Act
        instancia = AuditFalso(use_sudo=True)

        # Assert
        assert instancia.use_sudo is True
