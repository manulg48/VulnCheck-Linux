from modules.lynis import LynisAudit
from modules.lynis_parser import LynisParser

MODULOS = {
    "lynis": {
        "nombre": "Lynis",
        "audit_cls": LynisAudit,
        "parser_cls": LynisParser,
        "dir_logs": "auditoría_lynis",
    },
}
