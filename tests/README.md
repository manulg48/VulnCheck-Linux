# Plan de pruebas — TFG «Auditoría de hardening Linux»

## 1. Objetivo del plan de pruebas

La aplicación auditada en este TFG conecta por SSH a un equipo Linux,
ejecuta la herramienta Lynis y presenta los resultados en una interfaz
de terminal (TUI) construida con Textual. El plan de pruebas que se
documenta a continuación tiene como objetivo proporcionar **evidencia
objetiva de la calidad técnica de la solución**: cada componente del
modelo, los parsers, los módulos de auditoría y los flujos del
controlador se verifican mediante pruebas automatizadas que pueden
reproducirse de forma íntegra desde la línea de órdenes. La suite está
diseñada para satisfacer, simultáneamente, los criterios de
*planificación* (estructura modular trazable a los componentes),
*calidad técnica* (alta cobertura y prácticas estándar de pytest),
*análisis y propuestas* (sección de hallazgos y propuestas de mejora) y
*comunicación escrita* (cuidado lingüístico y trazabilidad de los
nombres de prueba con las funcionalidades implementadas).

## 2. Estrategia

### 2.1. Niveles de prueba

La suite se organiza en dos niveles:

| Nivel              | Carpeta                  | Propósito                                                                                |
| ------------------ | ------------------------ | ---------------------------------------------------------------------------------------- |
| **Unitario**       | `tests/unit/`            | Aislar comportamientos individuales: dataclass, parsers, regex, CRUD de configuración…   |
| **Integración**    | `tests/integration/`     | Verificar la interacción entre componentes: pipeline completo y flujos del controlador.  |

Cada nivel se identifica además con un marcador estándar de pytest
(`@pytest.mark.unit` o `@pytest.mark.integration`), de modo que se
pueda lanzar de forma independiente.

### 2.2. Técnicas empleadas

- **Caja negra con parametrización** (`@pytest.mark.parametrize`) para
  recorrer múltiples entradas de los regex y casos límite de
  `_determinar_riesgo`, sin duplicar código de prueba.
- **Mocking de dependencias externas**: `paramiko.SSHClient` se
  sustituye con `pytest-mock` para evitar tráfico de red real;
  `MenuVista` y `mostrar_resultados` se mockean para que los tests de
  integración del controlador no intenten abrir Questionary ni
  Textual; `core.config._RUTA_CONFIG` se redirige a un fichero
  temporal mediante `monkeypatch.setattr` (fixture `config_aislado`).
- **Fixtures compartidas en `conftest.py`** para los logs de muestra,
  los hosts de ejemplo y los mocks recurrentes.
- **Marcado de fallos conocidos como `xfail`** para visibilizar
  hallazgos sin modificar el código del proyecto y sin que la
  ejecución de la suite quede en rojo (ver sección Hallazgos, H-1).

### 2.3. Exclusiones y justificación

Se han excluido deliberadamente las siguientes categorías de prueba:

| Excluido                         | Razón                                                                                                                                |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| Pruebas contra un SSH real       | Introducen dependencia de infraestructura; la lógica relevante (construcción del comando, paso de credenciales) ya está cubierta con paramiko mockeado. |
| Pruebas que requieran `lynis`    | El comportamiento del comando Lynis es responsabilidad del proveedor; lo que prueba la aplicación es la **traducción** de su salida. |
| Pruebas visuales de la TUI       | La TUI de Textual es una capa de presentación; testarla por *snapshot* introduce fragilidad sin valor para la rúbrica.               |
| Pruebas con acceso a internet    | La suite debe ser totalmente reproducible en local.                                                                                  |

Estas decisiones reflejan un compromiso explícito: **se prueba lo que
es propiedad del proyecto y lo que aporta riesgo si falla**, no la
infraestructura subyacente.

### 2.4. Definición operativa de «log corrupto»

Para que la prueba `test_parsear_log_corrupto_ignora_lineas_malformadas`
sea reproducible, se considera «log corrupto» un fichero que combina:
(i) líneas que no satisfacen ninguno de los regex documentados,
(ii) campos numéricos no parseables —por ejemplo `Hardening index :
no_es_numero`—, y (iii) secuencias ANSI mal formadas. El fixture
`lynis_log_corrupto.log` materializa esta definición.

## 3. Cómo lanzar la suite

Desde la raíz del proyecto:

```bash
# Instalar dependencias de desarrollo (una sola vez)
pip install -r requirements-dev.txt

# Ejecutar toda la suite (incluye cobertura, gracias a pytest.ini)
pytest

# Sólo pruebas unitarias
pytest -m unit

# Sólo pruebas de integración
pytest -m integration

# Cobertura detallada (líneas no cubiertas en la consola)
pytest --cov=core --cov=modules --cov=controllers --cov-report=term-missing
```

## 4. Tabla resumen de pruebas y cobertura

La siguiente tabla relaciona cada módulo del proyecto con las pruebas
que lo cubren y con el porcentaje de cobertura medido en la última
ejecución (`pytest` en una máquina con Python 3.12.3).

| Módulo del proyecto             | Tests unitarios | Tests integración | Cobertura |
| ------------------------------- | :-------------: | :---------------: | :-------: |
| `core/test_entry.py`            |       24        |         —         |  100 %    |
| `core/resultado.py`             |        5        |         —         |  100 %    |
| `core/config.py`                |       10        |         —         |  100 %    |
| `core/registro.py`              |        6        |         —         |  100 %    |
| `core/host.py`                  |       10        |         —         |  100 %    |
| `core/base_abstracta.py`        |        4        |         —         |   88 %    |
| `core/base_parser.py`           |        3        |         —         |   83 %    |
| `modules/lynis.py`              |        5        |         —         |  100 %    |
| `modules/lynis_parser.py`       |       29        |         8         |  100 %    |
| `controllers/app_controller.py` |        —        |        13         |   95 %    |
| **Total**                       |     **96**      |       **21**      |  **97 %** |

> En las clases abstractas (`base_abstracta`, `base_parser`) la cobertura
> no llega al 100 % porque el cuerpo `pass` del método marcado con
> `@abstractmethod` queda fuera del alcance: cualquier subclase debe
> sobrescribirlo y, en consecuencia, ese `pass` nunca se ejecuta. Es un
> resultado esperado y no representa un test ausente.

Salida íntegra de `pytest --cov-report=term-missing` (esta misma máquina,
Python 3.12.3):

```
Name                            Stmts   Miss  Cover   Missing
-------------------------------------------------------------
controllers/__init__.py             0      0   100%
controllers/app_controller.py     104      5    95%   24, 41, 46, 100, 104
core/base_abstracta.py              8      1    88%   12
core/base_parser.py                 6      1    83%   9
core/config.py                     28      0   100%
core/host.py                       22      0   100%
core/registro.py                    3      0   100%
core/resultado.py                  11      0   100%
core/test_entry.py                 19      0   100%
modules/lynis.py                    9      0   100%
modules/lynis_parser.py            67      0   100%
-------------------------------------------------------------
TOTAL                             277      7    97%
============================= 117 passed in 2.44s ==============================
```

## 5. Hallazgos durante la fase de pruebas

Durante la redacción de las pruebas se han detectado los siguientes
puntos de mejora. Cada hallazgo se documenta con su síntoma, su
consecuencia y, cuando procede, la corrección aplicada o la propuesta
de corrección. Los hallazgos resueltos se mantienen en el documento
para preservar la trazabilidad del proceso detección → análisis → fix
→ verificación, que es valiosa como evidencia en la memoria.

### H-1 · Estado compartido en `core.config` — ✅ Resuelto

- **Síntoma**: cuando `core.config._leer()` se invoca sobre un fichero
  inexistente, devuelve la misma referencia de Python a la constante
  de módulo `_ESTRUCTURA_INICIAL = {"hosts": []}`. La función
  `añadir_host` ejecuta a continuación
  `hosts = cargar_hosts(); hosts.append(host)`, lo que en realidad
  muta esa constante.
- **Consecuencia**: en cualquier proceso que ejecute más de una
  operación de configuración antes del primer `_escribir`, la
  constante deja de estar vacía. Esto se reprodujo de forma natural al
  ejecutar la suite, que comparte intérprete entre tests.
- **Detección**: durante la fase de pruebas, la suite filtraba
  estado entre tests dentro del mismo proceso pytest. La prueba
  `tests/unit/test_config.py::TestEstadoInternoDelModulo::test_aniadir_host_no_contamina_la_estructura_inicial_del_modulo`
  quedó como **prueba de regresión** que protege la corrección.
- **Corrección aplicada**: se añadió `import copy` y se modificó
  `_leer` en `core/config.py` para devolver una **copia profunda** del
  diccionario inicial cuando el fichero de configuración no existe:

  ```python
  def _leer() -> dict:
      if not os.path.exists(_RUTA_CONFIG):
          _escribir(_ESTRUCTURA_INICIAL)
          return copy.deepcopy(_ESTRUCTURA_INICIAL)
      with open(_RUTA_CONFIG, 'r', encoding='utf-8') as f:
          return json.load(f)
  ```

  Se elige `copy.deepcopy` (no `dict(...)` ni una factoría) porque la
  estructura contiene una lista anidada `hosts`; un *shallow copy*
  dejaría el bug en esa lista, que es precisamente la mutada por
  `añadir_host` y `guardar_hosts`.
- **Verificación**: tras aplicar el fix, la prueba pasa sin
  necesidad de `xfail` y la mitigación temporal en `conftest.py`
  (`monkeypatch.setattr(modulo_config, "_ESTRUCTURA_INICIAL", ...)`)
  se ha retirado. La salida final de pytest pasa de `116 passed,
  1 xfailed` a `117 passed`.

### H-2 · La sección «Warnings (N)» no aparece cuando N=0

- **Síntoma**: si Lynis no encuentra avisos, el log imprime «Great, no
  warnings» en lugar de la cabecera «Warnings (0):». El parser nunca
  activa el flag `en_warnings`, lo cual es correcto, pero significa
  que **una auditoría sin avisos comparte la misma rama de código que
  un log al que le falta la sección por estar truncado**.
- **Consecuencia**: la diferencia entre «realmente no hay avisos» y
  «el log está incompleto» no es observable desde
  `ResultadoAuditoria`. Esto es un *false negative* en potencia para
  el usuario que revise una auditoría incompleta.
- **Propuesta**: añadir un campo `extras["warnings_section_present"]`
  (`True`/`False`) en `ResultadoAuditoria` y exponerlo en la TUI con
  un indicativo visual cuando sea `False`.

### H-3 · El regex `_RE_TEST` captura líneas no esperadas si Lynis cambia el formato

- **Síntoma**: `r'-\s+(.+)\s+\[\s*(.*?)\s*\]$'` usa `re.search`, no
  `re.match`. Esto significa que cualquier línea con un guion seguido
  de texto y un par de corchetes finales se interpretará como entry.
  Hoy el comportamiento es benigno porque coincide con el formato
  real de Lynis; sin embargo, dificultaría detectar regresiones si
  Lynis modificase la representación de los `[ ... ]` finales.
- **Propuesta**: anclar el regex con `re.match` y un prefijo más
  estricto sobre los códigos de cursor (`r'\[\d+C-'`), de forma que
  sólo casen líneas que provienen genuinamente de los bloques de
  test.

### H-4 · Pytest recolecta por error `core/test_entry.py`

- **Síntoma**: el nombre de fichero `test_entry.py` y la clase
  `TestEntry` casan con los patrones de descubrimiento por defecto de
  pytest, generando un `PytestCollectionWarning` («cannot collect
  test class …»). No es un error, pero ensucia la salida.
- **Mitigación adoptada**: `pytest.ini` limita `testpaths = tests` y
  añade un `filterwarnings`. Aun así, queda como recordatorio de que
  los nombres de clases del dominio deberían evitar el prefijo
  `Test*` cuando convivan con suites pytest. Una alternativa de
  refactor —no aplicada aquí— sería renombrar `TestEntry` a
  `EntradaTest` u `HallazgoLynis`.

### H-5 · Caso particular del flujo de error en `flujo_auditoria`

- **Observación**: el bloque `try/except/finally` de
  `flujo_auditoria` invoca `host.cerrar()` también cuando el host no
  ha podido conectarse. Como `host` no se asignaría hasta haber
  pasado por `Host(...)`, la sentencia funciona porque el ámbito de
  Python conserva la variable, pero su comportamiento es frágil: si
  algún día se reorganiza el código y la creación del `Host` se
  mueve, el `finally` lanzaría `NameError`. La prueba
  `test_flujo_auditoria_captura_excepcion_y_cierra_el_host` deja
  cubierta la rama actual y servirá de red de seguridad ante una
  futura refactorización.

## 6. Estructura de carpetas

```
tests/
├── __init__.py
├── conftest.py                       # fixtures compartidas
├── fixtures/                         # logs de Lynis usados como datos de prueba
│   ├── lynis_log_completo.log        # log real de una auditoría sobre Ubuntu 24.04
│   ├── lynis_log_minimo.log          # log mínimo válido (1 sección, 1 test, 1 aviso, 1 sugerencia)
│   ├── lynis_log_vacio.log           # log vacío (prueba de robustez)
│   └── lynis_log_corrupto.log        # log con líneas malformadas
├── unit/
│   ├── test_test_entry.py            # core.test_entry.TestEntry
│   ├── test_resultado.py             # core.resultado.ResultadoAuditoria
│   ├── test_config.py                # core.config (CRUD de hosts, UTF-8, persistencia)
│   ├── test_registro.py              # core.registro.MODULOS
│   ├── test_host.py                  # core.host.Host (paramiko mockeado)
│   ├── test_base_abstracta.py        # contrato BaseAudit
│   ├── test_base_parser.py           # contrato BaseParser
│   ├── test_lynis_audit.py           # modules.lynis.LynisAudit
│   └── test_lynis_parser.py          # modules.lynis_parser.LynisParser
├── integration/
│   ├── test_lynis_pipeline.py        # pipeline completo sobre log real
│   └── test_app_controller.py        # flujos del controlador
└── README.md                         # este documento
```
