from core.base_abstracta import BaseAudit

class LynisAudit(BaseAudit):
    @property
    def nombre(self): return "Auditoría Lynis"

    def ejecutar(self, host):
        # Ejecuta lynis en modo root o no según se haya pasado sudo al comando
        prefijo = "sudo -S " if self.use_sudo else ""
        comando = f"{prefijo}lynis audit system --nocolors --quick"

        out, err = host.ejecutar_comando(comando)

        self.detalles = out
