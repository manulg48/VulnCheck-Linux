from collections import defaultdict

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import box

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import ScrollableContainer
from textual.widgets import Footer, Static, TabbedContent, TabPane

from core.resultado import ResultadoAuditoria

_COLOR_RIESGO = {"ALTO": "bold red", "MEDIO": "bold yellow", "BAJO": "green"}
_ICONO_RIESGO = {"ALTO": "✖", "MEDIO": "⚠", "BAJO": "✔"}

_PREFIJO_CATEGORIA = {
    "ACCT":  "Contabilidad",
    "AUTH":  "Usuarios, grupos y autenticación",
    "BANN":  "Banners e identificación",
    "BOOT":  "Arranque y servicios",
    "DEB":   "Debian Tests",
    "FILE":  "Sistemas de ficheros",
    "FINT":  "Software: integridad de ficheros",
    "HRDN":  "Bastionado",
    "KRNL":  "Kernel",
    "LOGG":  "Logging y ficheros",
    "LYNIS": "Initializing program",
    "NAME":  "Servicios de nombres",
    "NETW":  "Conectividad",
    "PKGS":  "Puertos y paquetes",
    "PRNT":  "Impresoras y spools",
    "SSH":   "Soporte SSH",
    "TOOL":  "Software: Herramientas del sistema",
    "USB":   "Dispositivos USB",
}


# ---------------------------------------------------------------------------
# Rich renderable builders (return objects, do not print)
# ---------------------------------------------------------------------------

def _barra_hardening(indice: int) -> Text:
    lleno = round(indice / 5)
    vacio = 20 - lleno
    color = "red" if indice < 50 else ("yellow" if indice < 75 else "green")
    t = Text()
    t.append(f"[{'█' * lleno}{'░' * vacio}]", style=color)
    t.append(f"  {indice}/100", style=f"bold {color}")
    return t


def _build_resumen(resultado, host_ip, audit_date, use_sudo) -> Panel:
    titulo = f"Auditoría {resultado.herramienta}"
    if host_ip:
        titulo += f" — {host_ip}"
    if audit_date:
        titulo += f"  ({audit_date})"

    tipo_scan = "Root (sudo)" if use_sudo else "Usuario"

    cuerpo = Text()
    cuerpo.append("Puntuación        ", style="bold")
    cuerpo.append_text(_barra_hardening(resultado.puntuacion))
    cuerpo.append("\n\n")
    cuerpo.append("⚠ Warnings     ", style="bold red")
    cuerpo.append(f"{len(resultado.avisos)}", style="bold red")
    cuerpo.append("   ★ Sugerencias  ", style="bold yellow")
    cuerpo.append(f"{len(resultado.sugerencias)}\n", style="bold yellow")
    cuerpo.append("\n")
    cuerpo.append("Tests realizados  ", style="bold")
    cuerpo.append(f"{resultado.total_tests}   ", style="white")
    cuerpo.append("Tipo de análisis  ", style="bold")
    cuerpo.append(tipo_scan, style="cyan")

    return Panel(cuerpo, title=titulo, border_style="cyan", expand=True)


def _build_warnings(warnings) -> Table:
    t = Table(title="[bold red]⚠ Warnings[/bold red]", box=box.ROUNDED,
              header_style="bold red", show_lines=True, expand=True)
    t.add_column("Test ID", style="bold red", width=14, no_wrap=True)
    t.add_column("Descripción")
    for w in warnings:
        t.add_row(w['test_id'], w['descripcion'])
    return t


def _build_sugerencias(suggestions) -> Table:
    t = Table(title="[bold yellow]★ Sugerencias[/bold yellow]", box=box.ROUNDED,
              header_style="bold yellow", show_lines=True, expand=True)
    t.add_column("Test ID",   style="bold yellow", width=14, no_wrap=True)
    t.add_column("Categoría", style="cyan",        width=32, no_wrap=True)
    t.add_column("Descripción")
    for s in suggestions:
        prefijo   = s['test_id'].split('-')[0]
        categoria = _PREFIJO_CATEGORIA.get(prefijo, prefijo)
        t.add_row(s['test_id'], categoria, s['descripcion'])
    return t


def _build_categorias(cats_ordenadas) -> list:
    """Returns a list of Rich Tables, one per category."""
    orden = {"ALTO": 0, "MEDIO": 1, "BAJO": 2}
    tablas = []
    for categoria, items in cats_ordenadas:
        items_ord = sorted(items, key=lambda e: orden.get(e.riesgo, 3))
        t = Table(title=f"[bold cyan]{categoria}[/bold cyan]", box=box.SIMPLE_HEAD,
                  header_style="cyan", show_lines=False, expand=True)
        t.add_column("Riesgo",      width=9,  justify="center", no_wrap=True)
        t.add_column("Descripción", min_width=30)
        t.add_column("Resultado",   width=22, no_wrap=True)
        for entry in items_ord:
            color = _COLOR_RIESGO.get(entry.riesgo, "white")
            icono = _ICONO_RIESGO.get(entry.riesgo, "?")
            t.add_row(
                Text(f"{icono} {entry.riesgo}", style=color),
                entry.descripcion,
                Text(entry.resultado, style=color),
            )
        tablas.append(t)
    return tablas


def _build_sistema(sistema) -> Panel:
    if not sistema:
        return Panel("[yellow]Información del sistema no disponible.[/yellow]",
                     border_style="blue")
    os_str = f"{sistema.get('os_nombre', '?')} {sistema.get('os_version', '')}".strip()
    cuerpo = Text()
    cuerpo.append("Sistema operativo  ", style="bold")
    cuerpo.append(f"{os_str}\n")
    cuerpo.append("Kernel             ", style="bold")
    cuerpo.append(f"{sistema.get('kernel', '?')}\n")
    cuerpo.append("Hostname           ", style="bold")
    cuerpo.append(f"{sistema.get('hostname', '?')}\n")
    cuerpo.append("Hardware           ", style="bold")
    cuerpo.append(f"{sistema.get('hardware', '?')}\n")
    cuerpo.append("Versión herramienta ", style="bold")
    cuerpo.append(f"{sistema.get('herramienta_version', '?')}")
    return Panel(cuerpo, title="Info del sistema", border_style="blue", expand=False)


# ---------------------------------------------------------------------------
# Textual app
# ---------------------------------------------------------------------------

class LynisApp(App):

    CSS = """
    #resumen {
        height: auto;
        padding: 0 1;
    }
    TabbedContent {
        height: 1fr;
    }
    TabPane {
        padding: 1 1;
    }
    #scroll-hint {
        height: 1;
        background: $panel;
        color: $text-muted;
        content-align: center middle;
    }
    """

    BINDINGS = [
        Binding("1", "switch_tab('warnings')",    "Warnings",          show=True),
        Binding("2", "switch_tab('sugerencias')",  "Sugerencias",       show=True),
        Binding("3", "switch_tab('categorias')",   "Por categoría",     show=True),
        Binding("4", "switch_tab('sistema')",      "Info del sistema",  show=True),
        Binding("q", "quit",                       "Salir",             show=True),
    ]

    def __init__(self, resultado: ResultadoAuditoria,
                 host_ip=None, audit_date=None, use_sudo=False):
        super().__init__()
        self._resultado = resultado
        self._host_ip = host_ip
        self._audit_date = audit_date
        self._use_sudo = use_sudo

        cats_dict = defaultdict(list)
        for entry in resultado.entries:
            cats_dict[entry.categoria].append(entry)
        self._cats_ordenadas = list(cats_dict.items())

    def compose(self) -> ComposeResult:
        yield Static(
            _build_resumen(self._resultado, self._host_ip, self._audit_date, self._use_sudo),
            id="resumen",
        )

        with TabbedContent(initial="warnings"):
            with TabPane("Warnings", id="warnings"):
                with ScrollableContainer():
                    if self._resultado.avisos:
                        yield Static(_build_warnings(self._resultado.avisos))
                    else:
                        yield Static("[green]No se encontraron warnings.[/green]")

            with TabPane("Sugerencias", id="sugerencias"):
                with ScrollableContainer():
                    if self._resultado.sugerencias:
                        yield Static(_build_sugerencias(self._resultado.sugerencias))
                    else:
                        yield Static("[green]No se encontraron sugerencias.[/green]")

            with TabPane("Por categoría", id="categorias"):
                with ScrollableContainer():
                    if self._cats_ordenadas:
                        for tabla in _build_categorias(self._cats_ordenadas):
                            yield Static(tabla)
                    else:
                        yield Static("[yellow]No se encontraron resultados.[/yellow]")

            with TabPane("Info del sistema", id="sistema"):
                with ScrollableContainer():
                    yield Static(_build_sistema(self._resultado.sistema))

        yield Static("↑ ↓  Desplazar contenido", id="scroll-hint")
        yield Footer()

    def on_tabbed_content_tab_activated(self, event: TabbedContent.TabActivated) -> None:
        if event.pane:
            containers = event.pane.query(ScrollableContainer)
            if containers:
                containers.first().focus()

    def action_switch_tab(self, tab_id: str) -> None:
        self.query_one(TabbedContent).active = tab_id


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def mostrar_resultados(resultado: ResultadoAuditoria,
                       host_ip=None, audit_date=None, use_sudo=False):
    """Abre la interfaz TUI de resultados de la auditoría."""
    LynisApp(resultado, host_ip, audit_date, use_sudo).run()
