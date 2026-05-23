from dataclasses import dataclass, field


@dataclass
class ResultadoAuditoria:
    herramienta: str
    entries: list
    avisos: list
    sugerencias: list
    puntuacion: int = 0
    total_tests: int = 0
    sistema: dict = field(default_factory=dict)
    extras: dict = field(default_factory=dict)
