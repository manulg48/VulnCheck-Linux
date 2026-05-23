import re
import os

class TestEntry:
    def __init__(self, categoria, descripcion, resultado):
        self.categoria = categoria
        self.descripcion = self._limpiar_texto(descripcion)
        self.resultado = self._limpiar_texto(resultado)
        self.riesgo = self._determinar_riesgo(self.resultado)

    def _limpiar_texto(self, texto):
        """Elimina códigos de escape de terminal como [2C-, [31C, secuencias ANSI, etc."""
        texto = re.sub(r'\x1b\[[0-9;]*[a-zA-Z]', '', texto)  # secuencias ANSI completas
        texto = re.sub(r'\[\d+C-?', '', texto)                # códigos de cursor restantes
        return texto.strip()

    def _determinar_riesgo(self, res):
        """Clasifica el riesgo según las palabras clave del log"""
        res_upper = res.upper()
        if any(x in res_upper for x in ["PELIGRO", "WARNING", "INSEGURO", "EXPUESTO", "DIFERENTE"]):
            return "ALTO"
        if any(x in res_upper for x in ["SUGERENCIA", "SUGGESTION", "MEDIO", "DÉBIL"]):
            return "MEDIO"
        return "BAJO"
