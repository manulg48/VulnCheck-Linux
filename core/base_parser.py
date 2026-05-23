from abc import ABC, abstractmethod
from core.resultado import ResultadoAuditoria


class BaseParser(ABC):

    @abstractmethod
    def parsear(self, ruta_log: str) -> ResultadoAuditoria:
        pass
