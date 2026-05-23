import copy
import json
import os

_RUTA_CONFIG = os.path.join(os.path.dirname(__file__), '..', 'config.json')
_RUTA_CONFIG = os.path.normpath(_RUTA_CONFIG)

_ESTRUCTURA_INICIAL = {"hosts": []}


def _leer() -> dict:
    if not os.path.exists(_RUTA_CONFIG):
        _escribir(_ESTRUCTURA_INICIAL)
        return copy.deepcopy(_ESTRUCTURA_INICIAL)
    with open(_RUTA_CONFIG, 'r', encoding='utf-8') as f:
        return json.load(f)


def _escribir(datos: dict) -> None:
    with open(_RUTA_CONFIG, 'w', encoding='utf-8') as f:
        json.dump(datos, f, indent=2, ensure_ascii=False)


def cargar_hosts() -> list:
    return _leer().get('hosts', [])


def guardar_hosts(hosts: list) -> None:
    datos = _leer()
    datos['hosts'] = hosts
    _escribir(datos)


def añadir_host(host: dict) -> None:
    hosts = cargar_hosts()
    hosts.append(host)
    guardar_hosts(hosts)


def eliminar_host(nombre: str) -> None:
    hosts = [h for h in cargar_hosts() if h['nombre'] != nombre]
    guardar_hosts(hosts)
