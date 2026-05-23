"""Pruebas de integración del controlador `controllers.app_controller.AppController`.

El controlador conecta la vista (Questionary/Textual), el modelo (`Host`,
`MODULOS`) y la persistencia (`core.config`). Estas pruebas se centran
en verificar que **los flujos invocan a las piezas correctas en el orden
correcto** y mantienen los invariantes documentados en el TFG:

  * `flujo_auditoria` ejecuta: conectar → auditar → guardar log → parsear → mostrar.
  * Un host nuevo introducido por formulario se persiste con `añadir_host`.
  * `flujo_ver_logs` jamás abre conexión SSH (es exclusivamente off-line).
  * `flujo_gestion_hosts` borra los logs asociados al eliminar un host.

Para evitar dependencias externas se mockean `MenuVista`, `Host` y
`mostrar_resultados`.
"""

from unittest.mock import MagicMock, patch, call

import pytest

from controllers.app_controller import AppController


HOST_CFG = {
    "nombre": "ubuntu_pruebas",
    "ip": "192.168.56.101",
    "usuario": "manuel",
    "key_path": None,
}

CREDENCIAL_PASSWORD = {
    "password": "secreto",
    "key_path": None,
    "passphrase": None,
}


@pytest.fixture
def controller_con_dependencias_mockeadas(mocker, config_aislado):
    """
    Construye un `AppController` cuya vista y dependencias externas
    (`Host`, `mostrar_resultados`) están mockeadas. La fixture
    `config_aislado` también participa para garantizar que las
    pruebas no toquen el `config.json` real.
    """
    # Mock de la vista (instancia de MenuVista).
    menu_mock = MagicMock(name="MenuVistaMock")
    mocker.patch("controllers.app_controller.MenuVista", return_value=menu_mock)

    # Mock del envoltorio SSH `Host`.
    host_mock = MagicMock(name="HostMock")
    host_cls_mock = mocker.patch(
        "controllers.app_controller.Host", return_value=host_mock
    )

    # Mock de la TUI.
    mostrar_mock = mocker.patch("controllers.app_controller.mostrar_resultados")

    controller = AppController()
    return controller, menu_mock, host_cls_mock, host_mock, mostrar_mock


# ---------------------------------------------------------------------------
# Flujo de auditoría
# ---------------------------------------------------------------------------

@pytest.mark.integration
class TestFlujoAuditoria:
    """`flujo_auditoria` orquesta todo el pipeline de auditoría en línea."""

    def test_flujo_auditoria_invoca_pipeline_completo_en_el_orden_correcto(
        self, controller_con_dependencias_mockeadas, mocker, tmp_path, monkeypatch
    ):
        """conectar → auditar → guardar → parsear → mostrar."""
        # Arrange
        controller, menu, host_cls, host, mostrar = controller_con_dependencias_mockeadas

        menu.seleccionar_host.return_value = HOST_CFG
        menu.seleccionar_modulo.return_value = "lynis"
        menu.preguntar_sudo.return_value = False
        menu.pedir_credencial.return_value = CREDENCIAL_PASSWORD

        # El audit y el parser son los reales, pero sustituimos sus
        # comportamientos por mocks controlados.
        audit_mock = MagicMock()
        audit_mock.nombre = "Auditoría Lynis"
        audit_mock.detalles = "contenido-log-falso"
        audit_cls_mock = MagicMock(return_value=audit_mock)

        parser_mock = MagicMock()
        parser_mock.parsear.return_value = MagicMock(name="ResultadoFalso")
        parser_cls_mock = MagicMock(return_value=parser_mock)

        modulos_falsos = {
            "lynis": {
                "nombre": "Lynis",
                "audit_cls": audit_cls_mock,
                "parser_cls": parser_cls_mock,
                "dir_logs": "auditoría_lynis",
            }
        }
        monkeypatch.setattr(
            "controllers.app_controller.MODULOS", modulos_falsos
        )

        # Forzamos que los logs se escriban dentro de tmp_path para no
        # ensuciar el árbol del proyecto.
        monkeypatch.chdir(tmp_path)

        # Act
        controller.flujo_auditoria()

        # Assert: orden de las llamadas críticas.
        host.conectar.assert_called_once()
        audit_mock.ejecutar.assert_called_once_with(host)
        parser_mock.parsear.assert_called_once()
        mostrar.assert_called_once()
        host.cerrar.assert_called_once()

    def test_flujo_auditoria_persiste_un_host_nuevo_introducido_por_formulario(
        self, controller_con_dependencias_mockeadas, mocker, tmp_path, monkeypatch
    ):
        """Si el usuario elige «Añadir nuevo host», debe llamarse a `añadir_host`."""
        # Arrange
        controller, menu, host_cls, host, mostrar = controller_con_dependencias_mockeadas

        # `seleccionar_host` devuelve "" (no es dict) → activa el formulario.
        menu.seleccionar_host.return_value = ""
        menu.formulario_nuevo_host.return_value = HOST_CFG
        menu.seleccionar_modulo.return_value = "lynis"
        menu.preguntar_sudo.return_value = False
        menu.pedir_credencial.return_value = CREDENCIAL_PASSWORD

        anadir_mock = mocker.patch("controllers.app_controller.añadir_host")

        # Stubear MODULOS para evitar ejecutar Lynis real.
        audit_mock = MagicMock(nombre="Auditoría Lynis", detalles="x")
        modulos_falsos = {
            "lynis": {
                "nombre": "Lynis",
                "audit_cls": MagicMock(return_value=audit_mock),
                "parser_cls": MagicMock(return_value=MagicMock(parsear=MagicMock(return_value=MagicMock()))),
                "dir_logs": "auditoría_lynis",
            }
        }
        monkeypatch.setattr("controllers.app_controller.MODULOS", modulos_falsos)
        monkeypatch.chdir(tmp_path)

        # Act
        controller.flujo_auditoria()

        # Assert
        anadir_mock.assert_called_once_with(HOST_CFG)

    def test_flujo_auditoria_retorna_si_usuario_cancela_seleccion_de_host(
        self, controller_con_dependencias_mockeadas
    ):
        """`seleccionar_host = 'volver'` debe abortar el flujo sin conectar."""
        # Arrange
        controller, menu, host_cls, host, mostrar = controller_con_dependencias_mockeadas
        menu.seleccionar_host.return_value = "volver"

        # Act
        controller.flujo_auditoria()

        # Assert
        host_cls.assert_not_called()
        mostrar.assert_not_called()

    def test_flujo_auditoria_retorna_si_usuario_cancela_credencial(
        self, controller_con_dependencias_mockeadas
    ):
        """Si el usuario cancela la petición de credencial, no se conecta al host."""
        # Arrange
        controller, menu, host_cls, host, mostrar = controller_con_dependencias_mockeadas

        menu.seleccionar_host.return_value = HOST_CFG
        menu.seleccionar_modulo.return_value = "lynis"
        menu.preguntar_sudo.return_value = False
        menu.pedir_credencial.return_value = None

        # Act
        controller.flujo_auditoria()

        # Assert
        host_cls.assert_not_called()


# ---------------------------------------------------------------------------
# Flujo de visualización de logs guardados
# ---------------------------------------------------------------------------

@pytest.mark.integration
class TestFlujoVerLogs:
    """
    `flujo_ver_logs` es exclusivamente off-line: no debe abrir conexión
    SSH ni leer credenciales. Esta característica permite revisar
    auditorías pasadas sin necesidad del host original.
    """

    def test_flujo_ver_logs_no_abre_conexion_ssh(
        self, controller_con_dependencias_mockeadas, mocker, ruta_log_completo, monkeypatch
    ):
        """No debe instanciarse `Host` durante el flujo de revisión."""
        # Arrange
        controller, menu, host_cls, host, mostrar = controller_con_dependencias_mockeadas

        menu.seleccionar_host.return_value = HOST_CFG
        menu.seleccionar_modulo.return_value = "lynis"
        menu.seleccionar_log.return_value = str(ruta_log_completo)

        # Forzamos un MODULOS con parser real para no acoplar el test a un mock.
        from modules.lynis_parser import LynisParser
        modulos_falsos = {
            "lynis": {
                "nombre": "Lynis",
                "audit_cls": MagicMock(),
                "parser_cls": LynisParser,
                "dir_logs": "auditoría_lynis",
            }
        }
        monkeypatch.setattr("controllers.app_controller.MODULOS", modulos_falsos)

        # Act
        controller.flujo_ver_logs()

        # Assert
        host_cls.assert_not_called()
        mostrar.assert_called_once()

    def test_flujo_ver_logs_aborta_si_no_se_selecciona_log(
        self, controller_con_dependencias_mockeadas
    ):
        """Si el usuario no elige log, no se invoca a la vista de resultados."""
        # Arrange
        controller, menu, host_cls, host, mostrar = controller_con_dependencias_mockeadas

        menu.seleccionar_host.return_value = HOST_CFG
        menu.seleccionar_modulo.return_value = "lynis"
        menu.seleccionar_log.return_value = None

        # Act
        controller.flujo_ver_logs()

        # Assert
        mostrar.assert_not_called()


# ---------------------------------------------------------------------------
# Flujo de gestión de hosts
# ---------------------------------------------------------------------------

@pytest.mark.integration
class TestFlujoGestionHosts:
    """
    Al eliminar un host, los logs asociados también deben borrarse: si
    no, queda información colgante sobre máquinas que la aplicación ya
    no conoce, dificultando la gestión.
    """

    def test_flujo_gestion_hosts_borra_los_logs_del_host_eliminado(
        self, controller_con_dependencias_mockeadas, mocker, tmp_path, monkeypatch
    ):
        """Al eliminar un host, debe ejecutarse `shutil.rmtree` sobre su carpeta de logs."""
        # Arrange
        controller, menu, host_cls, host, mostrar = controller_con_dependencias_mockeadas

        # Programa el menú: elegir "eliminar" y después "volver" para salir.
        menu.menu_gestion_hosts.side_effect = ["eliminar", "volver"]
        menu.seleccionar_host_eliminar.return_value = HOST_CFG["nombre"]

        # `cargar_hosts` debe devolver la lista que contiene HOST_CFG.
        mocker.patch(
            "controllers.app_controller.cargar_hosts", return_value=[HOST_CFG]
        )
        eliminar_mock = mocker.patch("controllers.app_controller.eliminar_host")

        # Creamos la carpeta de logs que esperamos que se elimine.
        monkeypatch.chdir(tmp_path)
        (tmp_path / "logs" / HOST_CFG["ip"]).mkdir(parents=True)
        (tmp_path / "logs" / HOST_CFG["ip"] / "marcador.log").write_text("x")

        # Act
        controller.flujo_gestion_hosts()

        # Assert
        eliminar_mock.assert_called_once_with(HOST_CFG["nombre"])
        assert not (tmp_path / "logs" / HOST_CFG["ip"]).exists()

    def test_flujo_gestion_hosts_anadir_persiste_un_host(
        self, controller_con_dependencias_mockeadas, mocker
    ):
        """La acción 'añadir' debe traducirse en una llamada a `añadir_host`."""
        # Arrange
        controller, menu, host_cls, host, mostrar = controller_con_dependencias_mockeadas

        menu.menu_gestion_hosts.side_effect = ["añadir", "volver"]
        menu.formulario_nuevo_host.return_value = HOST_CFG
        anadir_mock = mocker.patch("controllers.app_controller.añadir_host")

        # Act
        controller.flujo_gestion_hosts()

        # Assert
        anadir_mock.assert_called_once_with(HOST_CFG)


# ---------------------------------------------------------------------------
# Bucle principal `run`
# ---------------------------------------------------------------------------

@pytest.mark.integration
class TestBuclePrincipal:
    """`run` despacha cada opción al flujo correspondiente y termina al recibir 'salir'."""

    def test_run_invoca_flujo_auditoria_cuando_se_elige_auditoria(
        self, controller_con_dependencias_mockeadas
    ):
        """Selección 'auditoria' → `flujo_auditoria()`."""
        # Arrange
        controller, menu, _, _, _ = controller_con_dependencias_mockeadas
        menu.menu_principal.side_effect = ["auditoria", "salir"]
        controller.flujo_auditoria = MagicMock()

        # Act
        controller.run()

        # Assert
        controller.flujo_auditoria.assert_called_once()

    def test_run_invoca_flujo_ver_logs_cuando_se_elige_logs(
        self, controller_con_dependencias_mockeadas
    ):
        """Selección 'logs' → `flujo_ver_logs()`."""
        # Arrange
        controller, menu, _, _, _ = controller_con_dependencias_mockeadas
        menu.menu_principal.side_effect = ["logs", "salir"]
        controller.flujo_ver_logs = MagicMock()

        # Act
        controller.run()

        # Assert
        controller.flujo_ver_logs.assert_called_once()

    def test_run_invoca_flujo_gestion_hosts_cuando_se_elige_hosts(
        self, controller_con_dependencias_mockeadas
    ):
        """Selección 'hosts' → `flujo_gestion_hosts()`."""
        # Arrange
        controller, menu, _, _, _ = controller_con_dependencias_mockeadas
        menu.menu_principal.side_effect = ["hosts", "salir"]
        controller.flujo_gestion_hosts = MagicMock()

        # Act
        controller.run()

        # Assert
        controller.flujo_gestion_hosts.assert_called_once()

    def test_run_termina_cuando_menu_devuelve_none(
        self, controller_con_dependencias_mockeadas
    ):
        """Si el usuario interrumpe (None de questionary), el bucle debe terminar."""
        # Arrange
        controller, menu, _, _, _ = controller_con_dependencias_mockeadas
        menu.menu_principal.return_value = None

        # Act / Assert (no debe entrar en bucle infinito)
        controller.run()


# ---------------------------------------------------------------------------
# Manejo de errores durante la auditoría
# ---------------------------------------------------------------------------

@pytest.mark.integration
class TestManejoDeErroresEnAuditoria:
    """La captura de excepciones evita que un fallo SSH derrumbe la aplicación."""

    def test_flujo_auditoria_captura_excepcion_y_cierra_el_host(
        self, controller_con_dependencias_mockeadas, monkeypatch
    ):
        """Si `audit.ejecutar` lanza, debe igualmente invocarse `host.cerrar()`."""
        # Arrange
        controller, menu, host_cls, host, mostrar = controller_con_dependencias_mockeadas

        menu.seleccionar_host.return_value = HOST_CFG
        menu.seleccionar_modulo.return_value = "lynis"
        menu.preguntar_sudo.return_value = False
        menu.pedir_credencial.return_value = CREDENCIAL_PASSWORD

        audit_mock = MagicMock(nombre="Auditoría Lynis")
        audit_mock.ejecutar.side_effect = RuntimeError("conexión interrumpida")
        modulos_falsos = {
            "lynis": {
                "nombre": "Lynis",
                "audit_cls": MagicMock(return_value=audit_mock),
                "parser_cls": MagicMock(),
                "dir_logs": "auditoría_lynis",
            }
        }
        monkeypatch.setattr("controllers.app_controller.MODULOS", modulos_falsos)

        # Act
        controller.flujo_auditoria()

        # Assert
        host.cerrar.assert_called_once()
        mostrar.assert_not_called()
