import re
from core.base_parser import BaseParser
from core.resultado import ResultadoAuditoria
from core.test_entry import TestEntry

_RE_TEST       = re.compile(r'-\s+(.+)\s+\[\s*(.*?)\s*\]$')
_RE_SECCION    = re.compile(r'^\[\+\]\s+(.+)')
_RE_WARNING    = re.compile(r'!\s+(.*?)\s+\[([A-Z0-9-]+)\]\s*$')
_RE_SUGERENCIA = re.compile(r'\*\s+(.*?)\s+\[([A-Z0-9-]+)\]\s*$')
_RE_HARDENING  = re.compile(r'Hardening index\s*:\s*(\d+)')
_RE_TESTS      = re.compile(r'Tests performed\s*:\s*(\d+)')

_RE_LYNIS_VER  = re.compile(r'\[\s*Lynis\s+([\d.]+)\s*\]')
_RE_SYS_FIELDS = {
    'os_nombre':  re.compile(r'Operating system name:\s+(.+)'),
    'os_version': re.compile(r'Operating system version:\s+(.+)'),
    'kernel':     re.compile(r'Kernel version:\s+(.+)'),
    'hardware':   re.compile(r'Hardware platform:\s+(.+)'),
    'hostname':   re.compile(r'Hostname:\s+(.+)'),
}


class LynisParser(BaseParser):

    def parsear(self, ruta_log: str) -> ResultadoAuditoria:
        entries = []
        avisos = []
        sugerencias = []
        hardening_index = 0
        total_tests = 0
        sistema = {
            'herramienta_version': '',
            'os_nombre':           '',
            'os_version':          '',
            'kernel':              '',
            'hardware':            '',
            'hostname':            '',
        }

        categoria_actual = "General"
        en_warnings = False
        en_sugerencias = False

        with open(ruta_log, 'r', encoding='utf-8') as f:
            for linea in f:
                linea_strip = linea.strip()

                # --- Sistema info ---
                m = _RE_LYNIS_VER.search(linea_strip)
                if m:
                    sistema['herramienta_version'] = m.group(1)

                for campo, patron in _RE_SYS_FIELDS.items():
                    m = patron.search(linea_strip)
                    if m:
                        sistema[campo] = m.group(1).strip()

                if re.search(r'Warnings\s+\(\d+\)', linea_strip):
                    en_warnings = True
                    en_sugerencias = False
                    continue
                if re.search(r'Suggestions\s+\(\d+\)', linea_strip):
                    en_sugerencias = True
                    en_warnings = False
                    continue

                m = _RE_HARDENING.search(linea_strip)
                if m:
                    hardening_index = int(m.group(1))
                    continue

                m = _RE_TESTS.search(linea_strip)
                if m:
                    total_tests = int(m.group(1))
                    continue

                if en_warnings:
                    m = _RE_WARNING.search(linea_strip)
                    if m:
                        avisos.append({'descripcion': m.group(1).strip(), 'test_id': m.group(2)})
                    continue

                if en_sugerencias:
                    m = _RE_SUGERENCIA.search(linea_strip)
                    if m:
                        sugerencias.append({'descripcion': m.group(1).strip(), 'test_id': m.group(2)})
                    continue

                m = _RE_SECCION.match(linea_strip)
                if m:
                    categoria_actual = m.group(1).strip()
                    continue

                m = _RE_TEST.search(linea_strip)
                if m:
                    entries.append(TestEntry(
                        categoria=categoria_actual,
                        descripcion=m.group(1),
                        resultado=m.group(2),
                    ))

        return ResultadoAuditoria(
            herramienta='Lynis',
            entries=entries,
            avisos=avisos,
            sugerencias=sugerencias,
            puntuacion=hardening_index,
            total_tests=total_tests,
            sistema=sistema,
        )
