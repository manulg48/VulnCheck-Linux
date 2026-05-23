from abc import ABC, abstractmethod

class BaseAudit(ABC):
    # Constructor
    def __init__(self,use_sudo=False):
        self.detalles = ""
        self.use_sudo = use_sudo

    # Metodo para ejecutar la herramienta y obtener los resultados
    @abstractmethod
    def ejecutar(self, host):
        pass
