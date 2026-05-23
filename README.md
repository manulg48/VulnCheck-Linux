# Auditoría de hardening Linux

Aplicación de consola para auditar el nivel de hardening de equipos Linux remotos. Se conecta por SSH al host objetivo, ejecuta una herramienta de auditoría (actualmente [Lynis](https://github.com/CISOfy/lynis)), guarda el log generado y muestra los resultados de forma interactiva en una interfaz de terminal.

## Requisitos

- Python 3.10 o superior
- Acceso SSH al host objetivo (autenticación por contraseña o por clave)
- `lynis` instalado en el host remoto

## Instalación

```bash
git clone https://github.com/manulg48/tfg-linux-hardening.git
cd tfg-linux-hardening
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Uso

```bash
python3 main.py
```

El menú principal ofrece cuatro opciones:

- **Nueva auditoría** — selecciona o crea un host, elige el módulo de auditoría, introduce las credenciales y lanza la ejecución remota. Al terminar, el resultado se muestra en una interfaz por pestañas (Avisos, Sugerencias, Por categoría, Información del sistema).
- **Ver logs guardados** — vuelve a abrir un log previo de un host concreto y lo muestra en la misma interfaz, sin volver a conectarse.
- **Gestionar hosts** — añade o elimina hosts de la configuración (`config.json`).
- **Salir** — cierra la aplicación.

Dentro de la vista de resultados se puede navegar entre pestañas con las teclas `1`–`4` y salir con `q`.

Los logs se almacenan en `logs/<ip-del-host>/<directorio-del-modulo>/audit_<fecha>.log`.

## Arquitectura

El proyecto sigue una separación MVC clásica:

```
core/         Modelos y abstracciones (Host SSH, parsers base, configuración, registro de módulos)
modules/      Módulos de auditoría concretos (ejecutor + parser por herramienta)
controllers/  Orquestación de los flujos (auditoría, ver logs, gestión de hosts)
views/        Capa de presentación (menús con Questionary, resultados con Textual + Rich)
```

Punto de entrada: `main.py` → `controllers/app_controller.py::AppController.run()`.

## Cómo añadir una nueva herramienta de auditoría

1. Crear `modules/<herramienta>.py` con una clase que herede de `core.base_abstracta.BaseAudit` e implemente `ejecutar(self, host)` guardando la salida en `self.detalles`.
2. Crear `modules/<herramienta>_parser.py` con una clase que herede de `core.base_parser.BaseParser` e implemente `parsear(self, ruta_log)` devolviendo un `core.resultado.ResultadoAuditoria`.
3. Registrar la herramienta en `core/registro.py::MODULOS` con su nombre legible, las dos clases anteriores y el directorio donde se guardarán los logs.

A partir de ese momento la nueva herramienta aparece automáticamente en los menús de selección.

## Estructura del proyecto

```
.
├── main.py
├── config.json                # Hosts guardados (no versionado)
├── requirements.txt
├── controllers/
│   └── app_controller.py
├── core/
│   ├── base_abstracta.py
│   ├── base_parser.py
│   ├── config.py
│   ├── host.py
│   ├── registro.py
│   ├── resultado.py
│   └── test_entry.py
├── modules/
│   ├── lynis.py
│   └── lynis_parser.py
├── views/
│   ├── cli.py
│   └── resultados.py
└── logs/                      # Logs de auditorías (generado en tiempo de ejecución)
```

## Licencia

MIT — ver el archivo `LICENSE`.
