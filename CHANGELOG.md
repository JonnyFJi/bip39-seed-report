# Registro de cambios

## Unreleased

### CPython 3.13 como referencia Linux — 30 de diciembre de 2026

Cambio de entorno, CI y documentación. No cambia el núcleo (SHA-256
`daf1a69c66b9431416364beb7afae5d242daec33961e7a931f11602c63d763c8`), la salida del programa ni `requirements.txt`. No constituye una release formal ni una auditoría independiente.

- Motivo: CPython 3.10 terminó su soporte upstream el 1 de octubre de 2026 (última versión 3.10.22) y el `python3.10` de
  Linux Mint 21.3 (Ubuntu 22.04) solo recibe parches del distribuidor hasta abril de 2027. CPython 3.13 recibe correcciones
  de seguridad hasta octubre de 2029.
- Bloqueo sin cambios: con CPython 3.13.18 se instaló `requirements.txt` con `pip install --require-hashes -r requirements.txt`
  (21 paquetes, todos wheels, incluido `coincurve` 21.0.0) y `pip check` no encontró problemas. `uv pip compile --generate-hashes
  --python 3.13` sobre el mismo archivo solo cambió la cabecera y una anotación de comentario de `typing-extensions`.
- CI: `python-version` pasa de `"3.10"` a `"3.13"` en `.github/workflows/checks.yml`.
- Documentación: README, THIRD_PARTY_NOTICES, SECURITY, `docs/ALCANCE_SISTEMAS_OPERATIVOS.md`, `docs/USO_SIN_CONEXION.md` y las
  guías de instalación. Los ensayos históricos con CPython 3.10 se conservan con su versión.
- Evidencia local: Linux Mint 21.3 x86_64, CPython 3.13.18 (compilación independiente instalada con `uv python install 3.13`,
  fuera del repositorio); mnemonic 0.21, bip-utils 2.14.1, cryptography 51.0.1, pip 26.3.1.
  Batería `output/bateria_local_gvozzfvc`: 40 etapas, 799 métodos unittest, inventario del núcleo 184/184, 69 archivos
  protegidos sin cambios, código final 0. Ensayo manual con material ficticio: reporte de testnet en modo redundante y opción 1
  del inspector. Del inspector se ensayaron a mano con 3.13 las opciones 2 (ventana temporal), 4 (visor Tk), 5 (editor externo).
- CPython 3.14, explorado y no adoptado: con 3.14.11, `bip-utils` 2.14.1 instala `coincurve-fork` 22.0.0 en lugar de
  `coincurve` 21.0.0, porque `coincurve` aún no publica una versión para 3.14. La batería con 3.14.11 y ese bloqueo
  (`output/bateria_local_td8w8pw7`: 799 métodos, 184/184, 69 archivos protegidos, código 0) terminó bien, pero no se adoptó para
  no cambiar la biblioteca de la curva secp256k1 ni su procedencia. Se reevaluará cuando `coincurve` publique su versión 22.0.0.
- Límites: la instalación sin red desde `wheelhouse` (perfiles A y B de `docs/USO_SIN_CONEXION.md`) no se repitió con 3.13;
  Windows y macOS no se probaron con 3.13; no se repitió `pip-audit` desde el 14 de diciembre de 2026 (las versiones fijadas son
  las mismas). El CI sigue sin ejecutar la batería completa.
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor ejecutó
  las pruebas, revisó los cambios y los publica (véase «Uso de inteligencia artificial» en el README).

### CI más estricto y metadatos de pip en el ejecutor — 30 de diciembre de 2026

Cambio del flujo de CI, del ejecutor de la batería y de su suite. No cambia el núcleo (SHA-256
`daf1a69c66b9431416364beb7afae5d242daec33961e7a931f11602c63d763c8`) ni la salida del programa. No constituye una
release formal ni una auditoría independiente.

- CI (`.github/workflows/checks.yml`): se añade el paso «Coherencia de dependencias» (`python -m pip check`) tras instalar
  con hashes, y `py_compile` pasa de los `.py` de la raíz y el ejecutor a todos los `.py` rastreados
  (`git ls-files '*.py'`), incluidas las suites y los auxiliares de `entropy_helpers`.
- Ejecutor: `package_version()` devuelve «no instalado» cuando un paquete no tiene metadatos. Antes, un venv creado sin
  `pip` hacía que `metadata.version("pip")` lanzara `PackageNotFoundError` sin controlar, después de crear la carpeta de
  resultados y sin escribir un resumen. Ahora se registra el dato y `pip check` falla de forma controlada (código 3).
- Pruebas: `test/test_ejecutar_bateria_local.py` pasa de 41 a 42 métodos (clase nueva `BatteryEnvironmentTests`,
  `test_42`): el paquete ausente se registra como no instalado, el valor normal se conserva y `main` usa
  `package_version`. La batería pasa de 798 a 799 métodos.
- Evidencia local: Linux, `.venv-bloqueo`. Suite del ejecutor con 42 métodos en OK. Batería `output/bateria_local_hbabd_1o`: 40
  etapas, 799 métodos unittest, sin fallos, errores, omisiones, fallos esperados ni éxitos inesperados, inventario
  del núcleo 184/184, 69 archivos protegidos sin cambios, código final 0. Los pasos nuevos del CI se
  comprueban en la ejecución del propio PR.
- Límites: el CI sigue sin ejecutar la batería completa, que necesita Java, Node y las clases compiladas. `pip check` solo
  comprueba la coherencia entre los paquetes instalados, no que coincidan con el bloqueo.
- Documentación: `README.md` (corrida más reciente) y `test/README.md`.
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor ejecutó
  las pruebas, revisó los cambios y los publica (véase «Uso de inteligencia artificial» en el README).

### Integridad de auxiliares: registro de clases estricto, escritura sin restos e importación acotada — 30 de diciembre de 2026

Cambio de herramientas auxiliares (`entropy_integrity.py` y `entropy_cli_support.py`) y de una suite. No cambia el núcleo
(SHA-256 `daf1a69c66b9431416364beb7afae5d242daec33961e7a931f11602c63d763c8`), el formato de los reportes, las dependencias
ni la política de selección. No constituye una release formal ni una auditoría independiente.

- Registro de clases sin el hash de la fuente: `class_problem` aceptaba un registro sin el hash de
  `JavaEntropyProvider.java` y no detectaba clases compiladas de una fuente anterior. Ahora el proveedor Java se omite con
  aviso y la instrucción para registrar de nuevo. `preparar_runtimes_entropy.py --compilar` y
  `entropy_integrity.py --registrar-clases` ya escribían siempre ese hash.
- Compatibilidad: un registro anterior sin ese dato deja de valer. Hay que revisar las clases, borrar `classes.sha256` y
  ejecutar `--registrar-clases`; ese comando no sobrescribe un registro existente. Decisión del mantenedor: el programa
  sigue en etapa de prueba. El registro local del mantenedor ya incluía el hash.
- Escritura del registro: `write_class_record` creaba el archivo con `O_EXCL` y escribía después, de modo que un fallo de
  escritura dejaba un registro parcial que había que borrar a mano. Ahora escribe un temporal en la misma carpeta, hace
  `flush` y `fsync`, y lo publica con `os.link()`: no sobrescribe un registro existente (`FileExistsError`) y un fallo no
  deja registro ni temporal. Requiere enlaces duros, igual que la publicación de los reportes.
- Importación durante la generación: `_run_redundant` convertía cualquier `ImportError` en «Faltan módulos del modo
  redundante», también uno ocurrido durante la generación. Ahora ese caso informa «Fallo de importación durante la
  generación; operación detenida.» y el mensaje de módulos ausentes queda para las importaciones iniciales.
- Sin cambio, por decisión: las rutas fijas de Java (`/usr/lib/jvm/java-11-openjdk-amd64/bin/java`) y de Node en
  `entropy_java_config.py` y `entropy_all_config.py`. Hacerlas configurables ampliaría lo que el programa ejecuta; el
  asistente de runtimes ya muestra la ruta configurada.
- Pruebas: sin métodos nuevos en `test/test_integridad_auxiliares.py` (37). `test_30` pasa a comprobar que un registro sin
  la fuente desactiva Java, `test_16` comprueba que un fallo de escritura no deja registro ni temporal, `test_36` comprueba
  el mensaje del `ImportError` y el `Project` de la suite registra el hash de la fuente.
- Evidencia local: Linux, `.venv-bloqueo`. Suite de integridad con 37 métodos en OK. `entropy_integrity.py --verificar` con
  los cuatro proveedores en OK. Batería `output/bateria_local_wprkcg__`: 40 etapas, 798 métodos unittest, sin fallos, errores,
  omisiones, fallos esperados ni éxitos inesperados, inventario del núcleo 184/184, 69 archivos
  protegidos sin cambios, código final 0.
- Límites: el registro se publica con enlaces duros, sin alternativa para sistemas de archivos que no los admitan.
  La comprobación previa sigue sin eliminar la carrera entre verificar y ejecutar los binarios de Java y Node.
- Documentación: `SECURITY.md` (un registro sin el hash de la fuente se rechaza).
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor ejecutó
  las pruebas, revisó los cambios y los publica (véase «Uso de inteligencia artificial» en el README).

### Pruebas: ejecutables ficticios portables a rutas con espacios e imports sin uso — 30 de diciembre de 2026

Cambio de las pruebas. No cambia el núcleo (SHA-256
`daf1a69c66b9431416364beb7afae5d242daec33961e7a931f11602c63d763c8`) ni la salida del programa. No constituye una
release formal ni una auditoría independiente.

- Problema: `test/test_integridad_auxiliares.py` y `test/test_preparar_runtimes_entropy.py` creaban los `java`, `javac` y
  `node` ficticios con la línea `#!{sys.executable}`. En Linux eso falla si la ruta del intérprete tiene espacios o
  supera el límite de la línea shebang del kernel, de modo que las dos suites no pasaban al clonar el proyecto en una
  ruta así.
- Cambio: `make_tool` escribe un script de Python (`<nombre>_ficticio.py`) y un lanzador `#!/bin/sh` que ejecuta el
  intérprete con la ruta entre comillas (`shlex.quote`). Las dos suites crean sus carpetas temporales con un espacio en
  el nombre, de modo que todas sus pruebas ejercitan el caso sin métodos nuevos.
- Limpieza: se quitan siete imports sin uso que señaló pyflakes 4.0.3 en seis archivos de `test/`
  (`test_bip85_inspector.py`, `test_entropy_java_inspection.py`, `test_entropy_python_helpers.py`,
  `test_integridad_auxiliares.py`, `test_regresion_vectores_ultima_palabra.py` y `test_revision_integral_report.py`).
- Sin cambio: `bip39_seed_report.py` repite siete nombres ya importados (líneas 99 a 103, avisos de pyflakes). No se
  tocan porque cambiarlas cambia el hash del núcleo; quedan para el próximo cambio del núcleo.
- Pruebas: sin métodos nuevos (798 en la batería). Las suites `test_integridad_auxiliares.py` (37) y
  `test_preparar_runtimes_entropy.py` (35) pasan con las carpetas temporales con espacios.
- Evidencia local: Linux, `.venv-bloqueo`. Batería `output/bateria_local_p34_4aq1`: 40 etapas, 798 métodos unittest, sin
  fallos, errores, omisiones, fallos esperados ni éxitos inesperados, inventario del núcleo 184/184, 69 archivos
  protegidos sin cambios, código final 0.
- Límites: el lanzador requiere `/bin/sh`; no se probó una ruta que supere el límite del shebang, solo una con
  espacios. Windows y macOS siguen fuera del alcance (véase `docs/ALCANCE_SISTEMAS_OPERATIVOS.md`).
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor ejecutó
  las pruebas, revisó los cambios y los publica (véase «Uso de inteligencia artificial» en el README).

### Alcance por sistema operativo — 30 de diciembre de 2026

Cambio solo de documentación. No cambia el núcleo (SHA-256
`daf1a69c66b9431416364beb7afae5d242daec33961e7a931f11602c63d763c8`) ni las pruebas ni la salida del programa. No
constituye una release formal ni una auditoría independiente.

- Decisión: Linux es el único sistema operativo que el mantenedor prueba y mantiene. Windows y macOS no se prueban, no se declara
  soporte para ellos y cualquier uso o prueba fuera de Linux queda en manos del usuario final.
- Documento nuevo `docs/ALCANCE_SISTEMAS_OPERATIVOS.md`: evidencia histórica de Windows 10 Home (22 de octubre) y de Windows Server 2025
  (15 y 28 de diciembre), por qué esos resultados no son comparables (versiones, funciones, suites, dependencias y método distintos),
  causa probable de los fallos, copias conservadas como pre-release y qué hacer fuera de Linux.
- Enlaces y notas breves en README, SECURITY.md, `ANALISIS_COMPATIBILIDAD_SO.md`, `docs/INSTALACION_WINDOWS.md` y `test/README.md`.
- Límites: no se hicieron ejecuciones nuevas; la causa de los fallos de `integridad_auxiliares` y `preparar_runtimes_entropy` sale de
  leer el código de las pruebas y no está confirmada; los resultados antiguos conservan su versión y no se reinterpretan.
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor revisó el texto y lo publica.

### Robustez del ejecutor: salida de las etapas acotada a 16 MiB — 30 de diciembre de 2026

Cambio de las pruebas y del ejecutor de la batería. No cambia el núcleo (SHA-256
`daf1a69c66b9431416364beb7afae5d242daec33961e7a931f11602c63d763c8`) ni la salida del programa. No constituye una
release formal ni una auditoría independiente.

- Problema: el ejecutor capturaba la salida de cada etapa en memoria (`subprocess.run` con `PIPE`) y solo se detenía por
  el plazo de 900 s. Una suite que imprimiera sin parar podía agotar la memoria del equipo antes de ese plazo, el mismo
  riesgo del incidente de la etapa 7B. Además, al vencer el plazo solo se terminaba el proceso directo.
- Cambio: `run_stage` en `test/ejecutar_bateria_local.py` vuelca la salida al `.log` de la etapa en disco, corta la etapa
  al superar `MAX_STAGE_LOG_BYTES` (16 MiB) o el plazo (900 s) y termina todo el grupo de procesos de la etapa. Códigos
  de salida: 124 (plazo) y 125 (tope); el aviso queda al final del log. El esquema de `resumen.json` no cambia.
- Pruebas: `test/test_ejecutar_bateria_local.py` pasa de 34 a 41 métodos (clase nueva `BatteryStageRunnerTests`):
  constantes y uso de `run_stage` en `main`, salida normal y código, corte por tope, plazo, terminación de procesos hijos,
  límite exacto con salida binaria y exceso de salida de una etapa que termina sola dentro de un intervalo de sondeo.
- Evidencia local: Linux, `.venv-bloqueo`. Batería `output/bateria_local_gcivkye3`: 40 etapas, 798 métodos unittest,
  sin fallos, errores, omisiones, fallos esperados ni éxitos inesperados, inventario del núcleo 184/184, 69 archivos
  protegidos sin cambios, código final 0.
- Comprobación manual (una ejecución en Linux): una etapa ficticia que imprime sin parar, lanzada con el worker real de la
  batería, se cortó en 0,31 s con un log de 16 777 277 bytes (tope más aviso), un pico de memoria del ejecutor de
  36,0 MiB y ningún proceso vivo; la comprobación se repitió tras el último ajuste de `run_stage` y volvió a dar
  CORRECTO. Registro: `test/RESULTADOS_MANUALES_2026-12-30_robustez.md`.
- Documentación: README, `test/README.md` y `SECURITY.md` (el límite conocido sobre la captura de stdout sin tope se
  sustituye por el comportamiento nuevo) y el registro manual nuevo.
- Límites: la comprobación manual es de una sola ejecución en un equipo Linux; la rama de Windows (`proc.kill()`) no se
  probó; el tope se comprueba por sondeo cada 0,1 s y el log se recorta al tope, no es un límite a nivel de byte del
  proceso; los descendientes que sobrevivan a una etapa que termina sola, o que creen su propia sesión, no se
  terminan; la comprobación de dependencias y `pip check` siguen capturando su salida sin tope (es corta).
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor ejecutó
  las pruebas, revisó los cambios y los publicó (véase «Uso de inteligencia artificial» en el README).

### Detalles de BIP-85: texto del menú y rechazo temprano de `--silent-payments` con `xprv` — 30 de diciembre de 2026

Cambio del núcleo. No constituye una release formal ni una auditoría independiente.

- Texto: la primera frase del bloque «CLAVE HIJA BIP-85» del menú termina con punto (antes, con punto y coma).
- Rechazo temprano: `--bip85 xprv` con `--silent-payments` se rechaza en `validate_bip85_arguments` (línea de comandos) y,
  si la aplicación xprv se elige en el menú con la bandera, en `collect_bip85_selection`, antes de pedir la mnemonic padre.
  Antes el error llegaba después de pedir el padre y su passphrase (ensayo manual B19). El mensaje es común:
  `BIP85_XPRV_SILENT_PAYMENTS`.
- Pruebas: `test/test_bip85_interfaz.py` pasa de 22 a 26 métodos (clase nueva `SilentPaymentsWithXprvTests`).
- Núcleo: SHA-256 `daf1a69c66b9431416364beb7afae5d242daec33961e7a931f11602c63d763c8` (anterior: `39702a6b626f057c8229df070ca59a4d217dc9558eaa55d16cdc18e857f0baf4`), actualizado en `bip39_seed_report.py.sha256`, en
  `EXPECTED_SHA256` de la batería y en su suite.
- Evidencia local: Linux, `.venv-bloqueo` (`pip check` sin problemas). Batería `output/bateria_local_d03ukdyn`: 40 etapas,
  791 métodos unittest, sin fallos, errores, omisiones, fallos esperados ni éxitos inesperados, inventario del
  núcleo 184/184, 69 archivos protegidos sin cambios, código final 0.
- Documentación: README, `docs/INSTALACION_LINUX.md`, `docs/BIP85.md`, `test/README.md` y el registro
  `test/RESULTADOS_MANUALES_2026-12-29_8B.md`.
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor
  ejecutó las pruebas, revisó los cambios y los publicó (véase «Uso de inteligencia artificial» en el README).

### Documentación: README al día con BIP-85 y las suites de las etapas 31 a 40 — 29 de diciembre de 2026

Solo documentación; no cambia el código ni el hash del núcleo (`39702a6b626f057c8229df070ca59a4d217dc9558eaa55d16cdc18e857f0baf4`) y no se repitió la batería.
No constituye una release formal ni una auditoría independiente.

- README: las opciones `--bitcoin-core-legacy`, `--silent-payments`, `--bip85`, `--bip85-words` y `--bip85-index` en
  «Opciones generales»; el menú del ejemplo 3 (1-8) y el paso 3 del flujo interactivo; el ejemplo 12 (clave hija BIP-85); el
  alcance de la opción 1 del inspector con el bloque `bip85` y la re-derivación; las suites de las etapas 31 a 40 en la lista
  de pruebas; y los enlaces a los registros manuales de las etapas 7B, 7C y 8B.
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor revisó los
  cambios y los publicó (véase «Uso de inteligencia artificial» en el README).

### Documentación: ejecución de la batería en Windows Server 2025 — 28 de diciembre de 2026

Cambio exclusivamente documental, sin cambios de código, pruebas, dependencias o proveedores. El núcleo conserva el
SHA-256 `67af96742bbe0d0f23796411a068aa0c3f834326e6ae4df48f5154fa92a5d278`. No constituye una release formal ni una
auditoría independiente, y no cambia el alcance activo (Linux).

- Registro nuevo `test/RESULTADOS_WINDOWS_SERVER_2025_2026-12-28.md` con la ejecución de la batería con la revisión
  `62c55218ac78193878c36aadc55cf278905a0b6b` (etapa 7C, conservada en el pre-release `baseline-62c5521-2026-12-28`) en
  Windows Server 2025 Standard Evaluation 10.0.26100, x64, máquina virtual, con CPython 3.10.11. Siete fases, 36 suites,
  y ninguna prueba ni archivo del proyecto modificado (54 archivos `.py` sin cambios).
- Resultado: 435 métodos pasan, 47 fallan de forma estable, 12 métodos omitidos fallan al forzarlos y 3 pasan. Los 47
  corresponden a dos limitaciones del código en Windows ya conocidas (validación de rutas de la batería y modo `0o600`)
  y a suposiciones de POSIX en pruebas y configuración. La batería integrada se detiene tras 7 etapas.
- La edición en la misma terminal (7C) no está activada en Windows y sus comprobaciones pasan; no se ejercitó una
  consola real.
- `ANALISIS_COMPATIBILIDAD_SO.md`, `docs/INSTALACION_WINDOWS.md`, `README.md` y `test/README.md`: sección, fila y
  enlaces nuevos.
- Sin evidencia: los ensayos manuales, el lector con plazo de Windows en una consola real, Java, Node y la generación
  redundante. Pendiente, sin fecha: un diagnóstico con Java y Node reales o con ejecutables ficticios aptos para Windows.

### Etapas 8A y 8B: BIP-85, claves hijas de una mnemonic — 28 de diciembre de 2026

Cambio del núcleo y del inspector. No constituye una release formal ni una auditoría independiente.

- Funciones (8A): `bip85_path`, `bip85_entropy`, `bip85_mnemonic` (12, 18 o 24 palabras, inglés), `bip85_hd_seed_wif` y `bip85_xprv`
  (`tprv` en testnet), más `_bip85_secret`, que rechaza con un error una clave cero o mayor o igual que el orden de la curva
  (el BIP pide fallar y usar otro índice). Ruta `m/83696968'/aplicación'/parámetros'/índice'` y HMAC-SHA512 con la clave
  `bip-entropy-from-k`. Véase [docs/BIP85.md](docs/BIP85.md).
- Interfaz (8B-1): opción `[8]` del menú y las banderas `--bip85 {bip39,hd-seed-wif,xprv}`, `--bip85-words {12,18,24}` y
  `--bip85-index` (0 a 2147483647). El padre es una mnemonic existente (entrada oculta con revisión y edición) con passphrase
  opcional escrita por el usuario; no se genera ni se guarda. La mnemonic hija se crea sin passphrase propia. Con `xprv` no se hace
  la pregunta de pagos silenciosos. Las banderas se rechazan junto con `-w`, entropía, mnemonic incompleta y `--audit-passphrase`.
  El prompt del menú pasa de `Opción [1-7]` a `Opción [1-8]` y se ajustan dos pruebas existentes (`test_legacy_bip32_report.py` y
  `test_passphrase_generada.py`).
- Reporte: el hijo conserva su modo de entrada (mnemonic, seed BIP32 directa o clave extendida maestra) y el JSON gana la clave
  `bip85` con aplicación, índice, ruta, red, parámetros, huella maestra del padre y si usó passphrase; con la seed HD, también su
  WIF. No guarda la mnemonic, la passphrase ni la seed del padre. Se añaden tres notas a los avisos del reporte, un bloque en la
  vista compacta (sin el valor hijo) y la sección «CLAVE HIJA BIP-85» en el TXT.
- Inspector (8B-2): `bip85` pasa a ser una clave conocida; `verify_bip85_block` comprueba la coherencia del bloque con el hijo y
  `verify_bip85_parent` vuelve a derivar el hijo desde la mnemonic padre (y su passphrase), que la opción 1 del menú pide, de forma
  opcional, por entrada oculta. Los mensajes de error no repiten lo escrito.
- Pruebas: suites nuevas `test/test_bip85.py` (12 métodos; vectores publicados de BIP-85 y una referencia independiente en Python
  puro), `test/test_bip85_interfaz.py` (22) y `test/test_bip85_inspector.py` (10), etapas 38, 39 y 40 de la batería.
- Núcleo: SHA-256 `39702a6b626f057c8229df070ca59a4d217dc9558eaa55d16cdc18e857f0baf4` (tras la 8A: `e26320491c9fa5661a2a95cad159e2750f03ddcdab9ddd0a5e511240cb7e61f8`; anterior: `67af96742bbe0d0f23796411a068aa0c3f834326e6ae4df48f5154fa92a5d278`), actualizado en `bip39_seed_report.py.sha256`, en
  `EXPECTED_SHA256` de la batería y en su suite. La 8B-2 no cambia el núcleo.
- Evidencia local: Linux, Python 3.10.12; mnemonic 0.21, bip-utils 2.14.1, cryptography 51.0.1. Batería `output/bateria_local_odbmgg2r`:
  40 etapas, 787 métodos unittest, sin fallos, errores, omisiones, fallos esperados ni éxitos inesperados,
  inventario del núcleo 184/184, 69 archivos protegidos sin cambios, código final 0.
- Límites: ensayos manuales de la opción 8 limitados a un equipo Linux y un emulador de terminal
  ([test/RESULTADOS_MANUALES_2026-12-29_8B.md](test/RESULTADOS_MANUALES_2026-12-29_8B.md)); sin contraste con otra implementación de BIP-85 (solo
  vectores publicados y una referencia propia); mnemonics de 15 y 21 palabras, HEX, contraseñas, RSA, DICE y Nostr fuera de
  alcance; un hijo es tan secreto como el padre y comprometer al padre compromete a todos; el verificador de laboratorio no
  reconoce el bloque `bip85`; Windows y macOS no probados para esta función.
- Documentación: `docs/BIP85.md` (nuevo), README, SECURITY.md, THIRD_PARTY_NOTICES.md, `test/README.md` y guía Linux.
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor ejecutó las
  pruebas, revisó los cambios y los publicó (véase «Uso de inteligencia artificial» en el README).

### Etapa 7C: edición del valor en la misma terminal (V = «Ver y editar») — 28 de diciembre de 2026

Cambio del núcleo. No constituye una release formal ni una auditoría independiente.

- Solo en Linux, con `-i` y una terminal real: la opción `V` del menú V/C/R/Q pasa a ser «Ver y editar». Muestra el aviso y
  el valor en una línea editable (flechas, Inicio/Fin, Retroceso, Supr, Ctrl+A/E/K/U/W y pegado); Enter acepta, Esc o
  Ctrl+C cancelan, y al terminar se borra todo lo mostrado. El valor editado se valida de nuevo sin volver a pedirlo; si
  sigue siendo inválido, el menú no ofrece `C`. En la passphrase, el valor se normaliza (NFKD), se informa su longitud y, si
  queda vacío, no se usa ninguna. Véase [docs/ENTRADA_REVISABLE.md](docs/ENTRADA_REVISABLE.md).
- Antes del prompt oculto de las opciones 2 a 7 se imprime una ayuda breve (solo si la edición está activa). Pulsar Enter sin
  escribir nada abre el menú con un aviso neutro, y `V` permite escribir el valor viendo el texto.
- Editor de línea propio, solo con la biblioteca estándar: `termios` en modo cbreak, lectura de teclas con secuencias CSI y
  SS3, pegado entre marcadores (los saltos de línea se convierten en un espacio), redibujo completo del bloque en cada tecla
  con secuencias ANSI estándar y plazo de 360 segundos. No usa `readline`, por lo que no hay historial que limpiar.
- Alcance: `main` fija `args.edit_entries` solo si la revisión está activa y `_editing_available()` es verdadero (Linux, stdin y
  stdout en una terminal real, `TERM` distinto de `dumb`). En Windows y macOS `V` sigue siendo de solo lectura, como en la
  7B; no se incluye un lector de teclas para esos sistemas y queda pendiente de pruebas por quien los use. Si la ventana es
  demasiado baja, `V` vuelve a la vista de solo lectura. La contraseña de exportación sigue sin poder verse ni editarse.
- Núcleo: `_review_choice` devuelve ahora una pareja (`"c"`, `"r"` o `"e"` con el texto editado); cambian
  `get_reviewable_secure_input`, `get_secure_passphrase`, `resolve_input` y `main`. Funciones nuevas: `_line_layout`,
  `LineEditor`, `_parse_editor_keys`, `_EditorKeys`, `_editing_available`, `_editing_active`, `_entry_help_lines`,
  `_make_editor_keys`, `edit_line_in_place` y `edit_sensitive_value_temporarily`.
- Pruebas: suite nueva `test/test_edicion_en_terminal.py` (45 métodos), etapa 37 de la batería: emulador de terminal
  para el dibujo y el borrado, lector de teclas real sobre un seudoterminal dentro del proceso, y pruebas de la activación solo
  en Linux. Las suites existentes no cambian.
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`, en `EXPECTED_SHA256` de la batería y en su
  suite: `67af96742bbe0d0f23796411a068aa0c3f834326e6ae4df48f5154fa92a5d278`. Hash anterior: `bd061aa9b46a274d09c860c2c2c45e3f5bf1008d536bbfba9171ca6254037912`.
- Evidencia local: Linux, Python 3.10.12; mnemonic 0.21, bip-utils 2.14.1,
  cryptography 51.0.1. Suite nueva (45) y entrada revisable (34) con `OK`. Batería
  `output/bateria_local_7_ewyasj`: 37 etapas, 743 métodos unittest, sin fallos, errores, omisiones, fallos esperados ni éxitos
  inesperados, inventario del núcleo 169/169, 66 archivos protegidos sin cambios, código final 0.
- Ensayos manuales: registrados en [test/RESULTADOS_MANUALES_2026-12-28_7C.md](test/RESULTADOS_MANUALES_2026-12-28_7C.md).
  El diseño se ensayó antes con scripts desechables (GNOME Terminal, 40 y 169 columnas, caracteres anchos, pegado, Esc y plazo).
- Límites: cada pulsación redibuja el valor completo, de modo que una grabación de la terminal, un registro de tmux o una
  captura lo recogen varias veces; el texto vive en memoria de Python sin borrado garantizado; redimensionar la ventana
  durante la edición puede desordenar el dibujo; Ctrl con una flecha se trata como una flecha simple y las teclas con Alt se ignoran; el prompt oculto inicial sigue usando
  `getpass`, sin plazo. La ventana de terminal externa se descartó. Windows y macOS no están probados para esta función.
- Documentación: README, SECURITY.md, `docs/ENTRADA_REVISABLE.md`, `test/README.md`, guía Linux y el registro nuevo.
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor
  ejecutó las pruebas, revisó los cambios y los publicó (véase «Uso de inteligencia artificial» en el README).

### Etapa 7B: entrada revisable de material sensible (V/C/R/Q) — 27 de diciembre de 2026

Cambio del núcleo. No constituye una release formal ni una auditoría independiente.

- Modo interactivo: las entradas ocultas de las opciones 2 a 7 (entropía hexadecimal y binaria, mnemonic, mnemonic
  incompleta, seed BIP32 hexadecimal y clave extendida) y la passphrase BIP39 propia ofrecen, tras escribirlas, un menú
  V/C/R/Q: ver temporalmente, confirmar, reingresar o cancelar. «Ver» no vuelve a pedir el valor. Con una entrada inválida
  se muestra el motivo y se puede ver, reingresar o cancelar, pero no confirmar. La passphrase se muestra entre
  marcadores con su longitud tras NFKD. La contraseña de exportación no se puede ver. Véase
  [docs/ENTRADA_REVISABLE.md](docs/ENTRADA_REVISABLE.md).
- Vista temporal (`show_sensitive_value_temporarily`): cuenta las filas reales de pantalla (ancho de columna, caracteres
  anchos, saltos de línea y aviso de plazo), borra exactamente lo mostrado, no muestra el valor si la ventana es demasiado
  baja para ocultarlo después y avisa si no pudo limpiar. Antes borraba siempre 4 filas y dejaba parte del valor a la vista.
- Activación: `main` fija `args.review_entries` solo con `-i` y con stdin y stdout en una terminal real
  (`_review_enabled`). Un `Namespace` sin ese atributo conserva la lectura oculta anterior, de modo que las suites
  interactivas existentes no cambian. `get_secure_passphrase` y `select_passphrase_source` aceptan `review`.
- Tope contra bucles: `timed_menu_choice` cancela tras 20 respuestas inválidas seguidas (`MAX_INVALID_MENU_ANSWERS`).
  Motivo: en una primera versión de este cambio, una prueba que simulaba una respuesta fija inválida dejó un bucle sin fin
  que consumió toda la memoria del equipo; se corrigió activando la revisión solo en una terminal real y con este tope.
- Núcleo: 15 funciones nuevas (`_display_width`, `_terminal_size`, `_review_choice`, `_review_enabled`, seis validadores
  y cinco lectores revisables) y una retirada (`_validated_hidden_value`); `get_reviewable_secure_input` se reescribe.
- Pruebas: suite nueva `test/test_entrada_revisable.py` (34 métodos), etapa 36 de la batería, con un emulador de
  terminal para comprobar el borrado. La prueba 44 de `test/test_passphrase_generada.py` fijaba 4 filas borradas y ahora
  espera 8, con el tamaño de la terminal fijado; las suites restantes no cambian.
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`, en `EXPECTED_SHA256` de la batería y en su
  suite: `bd061aa9b46a274d09c860c2c2c45e3f5bf1008d536bbfba9171ca6254037912`. Hash anterior: `467a17f244452c96393144996db8033a363ebc9e9ab65a432a7d89d336bf24dc`.
- Evidencia local: Linux, Python 3.10.12; mnemonic 0.21, bip-utils 2.14.1,
  cryptography 51.0.1. Suite nueva (34) y passphrase generada (46) con `OK`. Batería
  `output/bateria_local_66cnut4t`: 36 etapas, 698 métodos unittest, sin fallos, errores, omisiones, fallos esperados ni éxitos
  inesperados, inventario del núcleo 151/151, 65 archivos protegidos sin cambios, código final 0.
- Ensayos manuales: 22 casos en GNOME Terminal 3.44.0, registrados en
  [test/RESULTADOS_MANUALES_2026-12-27_7B.md](test/RESULTADOS_MANUALES_2026-12-27_7B.md).
- Límites: la limpieza usa secuencias ANSI y no borra el historial de la terminal ni capturas; redimensionar la ventana con
  el valor a la vista puede dejar líneas solapadas. La contraseña de exportación no tiene plazo (se lee con `getpass`);
  ya era así. No se repitió la comparación con Sparrow: la derivación no cambia. La sesión en ventana temporal se descartó
  en la etapa 7C, que añade la edición en la misma terminal.
- Documentación: README, SECURITY.md, `docs/ENTRADA_REVISABLE.md` (nuevo), `test/README.md`, guía Linux y el registro nuevo.
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor
  ejecutó las pruebas, revisó los cambios y los publicó (véase «Uso de inteligencia artificial» en el README).

### Etapa 7A (verificación): núcleo final con el bloqueo de dependencias — 26 de diciembre de 2026

Solo documentación; no cambia el código ni el hash del núcleo. No constituye una release formal ni una auditoría independiente.

- Motivo: las pruebas de la 7A y su ajuste de orden se habían ejecutado en `.venv-verificacion`, con bip-utils 2.9.3, mientras
  `requirements.txt` fija bip-utils 2.14.1 (PR #69). `pip check` no detecta esa diferencia, porque no compara con el bloqueo.
- Entorno de verificación: venv nuevo `.venv-bloqueo` (CPython 3.10), creado con `pip install --require-hashes -r requirements.txt`
  (21 paquetes, bip-utils 2.14.1, cryptography 51.0.1, mnemonic 0.21); `pip check` sin problemas.
- Núcleo `71370c02ace09621cf843e808f1d71b372764ecf314404221e8037f51f015a42` (etapa 7A, antes del ajuste de orden): suite de la etapa 35, 13 métodos `OK`; batería
  `output/bateria_local_qnunb79v` con 35 etapas, inventario 136/136, archivos protegidos sin cambios y código 0.
- Núcleo `467a17f244452c96393144996db8033a363ebc9e9ab65a432a7d89d336bf24dc` (`main` tras el PR #100, commit `6708b8d`): `sha256sum -c` correcto; suite de la etapa 35, 15 métodos `OK`;
  batería `output/bateria_local_002b8e4w` con 35 etapas, inventario 137/137, archivos protegidos sin cambios y código 0.
- Límites: no se repitieron los ensayos manuales con el bloqueo ni tras el ajuste de orden; los registros anteriores
  conservan bip-utils 2.9.3. No se contrastó otra vez con Sparrow.
- Desarrollo asistido por IA: este registro se redactó con un asistente de inteligencia artificial; el mantenedor ejecutó
  las pruebas y publicó los cambios (véase «Uso de inteligencia artificial» en el README).

### Etapa 7A (ajuste): fingerprints al principio del JSON y ensayos manuales — 26 de diciembre de 2026

Cambio del núcleo. No constituye una release formal ni una auditoría independiente.

- Orden del reporte: `fingerprints` ocupa ahora el cuarto lugar del contexto y del JSON, justo después de `input_mode`
  (mnemonic, seed BIP32 directa y clave extendida maestra). En los ensayos manuales el bloque quedaba tras
  `derivations`, a cientos de líneas del inicio. El contenido no cambia; el inspector compara por contenido y no se modificó.
- Núcleo: nueva función `_insert_after_key`, que devuelve una copia del contexto con la clave insertada tras otra.
- Pruebas: `test/test_huellas_y_scan.py` pasa de 13 a 15 métodos (orden en los tres modos, ausencia en una clave no maestra y
  reglas de la función auxiliar).
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`, en `EXPECTED_SHA256` de la batería y en su
  suite: `467a17f244452c96393144996db8033a363ebc9e9ab65a432a7d89d336bf24dc`. Hash anterior: `71370c02ace09621cf843e808f1d71b372764ecf314404221e8037f51f015a42`.
- Evidencia local: Linux, Python 3.10.12; mnemonic 0.21, bip-utils 2.9.3,
  cryptography 51.0.1. Batería `output/bateria_local_3q5864jr`: 35 etapas, 664 métodos unittest, sin fallos,
  errores, omisiones, fallos esperados ni éxitos inesperados, inventario del núcleo 137/137, 64 archivos protegidos
  sin cambios, código final 0.
- Ensayos manuales de la 7A: seis casos con el núcleo `71370c02ace09621cf843e808f1d71b372764ecf314404221e8037f51f015a42`, registrados en
  [test/RESULTADOS_MANUALES_2026-12-26_7A.md](test/RESULTADOS_MANUALES_2026-12-26_7A.md). Los valores coinciden con los
  esperados; los reportes anteriores a la etapa se comportan según lo previsto.
- Límite: el cambio de orden no se repitió en un ensayo manual; lo cubren la suite y la batería. En los ensayos manuales
  no se capturaron los códigos de salida de cada comando.
- Documentación: README, `test/README.md`, guía Linux y el registro nuevo.
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor
  ejecutó las pruebas, revisó los cambios y los publicó (véase «Uso de inteligencia artificial» en el README).

### Etapa 7A: huellas (fingerprints) y clave de escaneo exportable — 26 de diciembre de 2026

Cambio del núcleo y del inspector. No constituye una release formal ni una auditoría independiente.

- Reporte: nueva clave de primer nivel `fingerprints` con la huella maestra y, por sección (BIP44, BIP49, BIP84, BIP86 y
  BIP32_LEGACY), la ruta de cuenta, su origen (por ejemplo `[73c5da0a/84'/1'/0']`) y su huella. Se calcula en mnemonic,
  seed BIP32 directa y clave extendida privada de profundidad 0; las demás claves extendidas no la llevan.
- Vista compacta: la línea «Red» añade la huella maestra. El reporte cifrado y la exportación TXT incluyen todas.
- Huella: primeros 32 bits del HASH160 de la clave pública comprimida (BIP32). RIPEMD-160 usa `hashlib` y, si la OpenSSL
  del equipo no lo ofrece, una implementación propia en Python puro.
- Perfil `SILENT_PAYMENTS`: añade `scan_key_export` (`spscan` en mainnet, `tspscan` en testnet): versión 0, clave privada de
  escaneo y clave pública de gasto. Es secreto: solo en el reporte cifrado, la exportación TXT y `--show-all`.
- Inspector: vuelve a derivar las huellas y las compara. Un reporte anterior sin huellas verifica y lo indica; un reporte
  con huellas distintas da un mensaje específico. Los reportes de pagos silenciosos creados antes de esta etapa dejan de
  verificar con el mensaje de versión anterior, porque el perfil gana un campo (decisión del mantenedor: etapa de prueba).
- Pruebas: suite nueva `test/test_huellas_y_scan.py` (13 métodos), etapa 35 de la batería. Incluye vectores de RIPEMD-160,
  el vector 1 de BIP32 y los valores de una mnemonic pública contrastados con Sparrow 2.5.7 y con una derivación BIP32
  independiente en Python puro. La prueba 09 de `test/test_ux_terminal_report.py` pasa de 20 a 21 claves de primer nivel.
- Comparación con Sparrow 2.5.7: la dirección, la clave de escaneo y la clave pública de gasto de una mnemonic pública
  coinciden en testnet; véase [test/RESULTADOS_SPARROW_2026-12-26.md](test/RESULTADOS_SPARROW_2026-12-26.md). Eso cubre
  parcialmente la limitación anotada en las etapas 6B y 6C («falta el ensayo con otra implementación»).
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`, en `EXPECTED_SHA256` de la batería y en su
  suite: `71370c02ace09621cf843e808f1d71b372764ecf314404221e8037f51f015a42`. Hash anterior: `1a199191c5fbfa844ea4697c02a810e7b270059f3e84615177903fbef2f29db9`.
- Evidencia local: Linux, Python 3.10.12; mnemonic 0.21, bip-utils 2.14.1,
  cryptography 51.0.1. Suites nueva (13), de UX (22) y del inspector (71) con `OK`. Batería
  `output/bateria_local_xo4d_jgi`: 35 etapas, 662 métodos unittest, sin fallos, errores, omisiones, fallos esperados ni éxitos
  inesperados, inventario del núcleo 136/136, 64 archivos protegidos sin cambios, código final 0.
- Límite: las huellas de cuenta se contrastaron con una derivación propia, no con otra implementación; con Sparrow solo
  se contrastó la huella maestra. No se hizo un ensayo manual de esta etapa en terminal.
- Documentación: README, SECURITY.md, `test/README.md`, guía Linux, `docs/PAGOS_SILENCIOSOS.md` y el registro nuevo.
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor
  ejecutó las pruebas, revisó los cambios y los publicó (véase «Uso de inteligencia artificial» en el README).

### Corrección documental: el inspector sí verifica el perfil de Bitcoin Core — 26 de diciembre de 2026

Solo documentación. No cambia el núcleo ni su hash y no se repitió la batería.

- `docs/PERFIL_BITCOIN_CORE_LEGACY.md` decía que el inspector no comprueba este perfil. Desde la etapa 6-0b la opción 1
  lo vuelve a derivar y lo compara; el verificador de laboratorio sigue sin comprobarlo.
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor
  revisó los cambios y los publicó (véase «Uso de inteligencia artificial» en el README).

### Etapa 6C: pregunta interactiva por el perfil de pagos silenciosos — 26 de diciembre de 2026

Cambio del núcleo. No constituye una release formal ni una auditoría independiente.

- Modo interactivo: tras elegir la red, y antes de la passphrase, el programa pregunta «¿Añadir el perfil de pagos
  silenciosos? [s/N]». Solo se pregunta con mnemonic o seed BIP32 directa, y solo si no se indicó `--silent-payments`.
  La respuesta por omisión es no; una respuesta inválida repite la pregunta y se aplica el plazo de 360 segundos.
- Una clave extendida importada (opción 7) nunca activa la pregunta. El perfil de Bitcoin Core no cambia y sigue
  activándose solo con `--bitcoin-core-legacy`.
- Compatibilidad: la pregunta solo se hace si `args.silent_payments` existe y vale `False` (la CLI siempre lo define);
  un `Namespace` sin ese atributo no la activa, de modo que las suites interactivas existentes no cambian.
- Núcleo: `ask_silent_payments_profile` y la constante `SILENT_PAYMENTS_PROMPT`; la ayuda de `--silent-payments`
  menciona la pregunta.
- Pruebas: suite nueva `test/test_pregunta_pagos_silenciosos.py` (10 métodos), etapa 34 de la batería.
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`, en `EXPECTED_SHA256` de la batería y en su
  suite: `1a199191c5fbfa844ea4697c02a810e7b270059f3e84615177903fbef2f29db9`. Hash anterior: `4869e6184d7b3892f05dba2693cb4f76adb8f5ce45c02edf44103e9979943832`.
- Evidencia local: Linux, Python 3.10.12; mnemonic 0.21, bip-utils 2.14.1,
  cryptography 51.0.1. Suite nueva (10), passphrase generada (46) y
  legacy BIP32 (41) con `OK`. Batería `output/bateria_local_1azevts6`: 34 etapas, 649 métodos unittest, sin fallos,
  errores, omisiones, fallos esperados ni éxitos inesperados, inventario del núcleo 127/127, 63 archivos
  protegidos sin cambios, código final 0.
- Límite: las pruebas simulan las respuestas del menú; el recorrido real en una terminal se registró por separado
  en [test/RESULTADOS_MANUALES_2026-12-26.md](test/RESULTADOS_MANUALES_2026-12-26.md) (cuatro casos correctos,
  sin comparación con otra implementación de BIP-352).
- Documentación: README, SECURITY.md, `test/README.md`, guía Linux, `docs/PAGOS_SILENCIOSOS.md` y
  `docs/CLAVES_EXTENDIDAS.md`.
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor
  ejecutó las pruebas, revisó los cambios y los publicó (véase «Uso de inteligencia artificial» en el README).

### Etapa 6B: perfil opcional de pagos silenciosos (BIP-352) — 26 de diciembre de 2026

Cambio del núcleo y del inspector. No constituye una release formal ni una auditoría independiente.

- Perfil opcional `SILENT_PAYMENTS` (bandera `--silent-payments`), registrado junto al de Bitcoin Core: receptor BIP-352
  sin etiquetas, cuenta 0, direcciones `sp` y `tsp`. Se admite con mnemonic y con seed BIP32 directa; con una clave
  extendida importada el programa se detiene con un mensaje claro.
- Vista compacta: rutas de escaneo y de gasto y dirección, sin claves. Las claves de escaneo y de gasto quedan en el
  reporte cifrado y se muestran en la exportación TXT y con `--show-all` en el recorrido BIP39.
- Núcleo: `derive_silent_payment_profile` y dos funciones de presentación; `_requested_profiles` combina las dos banderas.
- Inspector: la opción 1 re-deriva el perfil desde la seed guardada (mecanismo de la etapa 6-0b). Un desajuste del perfil
  produce un mensaje específico (alteración o versión anterior del programa) en lugar del genérico.
- Pruebas: suite nueva `test/test_perfil_pagos_silenciosos.py` (8 métodos), etapa 33 de la batería.
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`, en `EXPECTED_SHA256` de la batería y en su
  suite: `4869e6184d7b3892f05dba2693cb4f76adb8f5ce45c02edf44103e9979943832`. Hash anterior: `2846ce04ee36fa14ee45ffaf612272974b8802dbf48a4d0326ea3875d8a06425`.
- Evidencia local: Linux, Python 3.10.12; mnemonic 0.21, bip-utils 2.14.1,
  cryptography 51.0.1. Suites de pagos silenciosos (8), coherencia (10) e inspector
  (71) con `OK`. Batería `output/bateria_local_csjyirqn`: 33 etapas, 639 métodos unittest, sin fallos, errores,
  omisiones, fallos esperados ni éxitos inesperados, inventario del núcleo 126/126, 62 archivos protegidos
  sin cambios, código final 0.
- Límite: la derivación se contrasta con una referencia propia en Python puro y los vectores de BIP-352 cubren la
  codificación de la dirección; falta el ensayo manual con otra implementación.
- Documentación: `docs/PAGOS_SILENCIOSOS.md` (nuevo), README, SECURITY.md, `test/README.md`, guía Linux y
  `docs/CLAVES_EXTENDIDAS.md`. En SECURITY.md se corrige que el inspector no comprobaba el perfil de Bitcoin Core.
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor
  ejecutó las pruebas, revisó los cambios y los publicó (véase «Uso de inteligencia artificial» en el README).

### Etapa 6-0b: el inspector verifica los perfiles opcionales — 26 de diciembre de 2026

Cambio del núcleo y del inspector. No constituye una release formal ni una auditoría independiente.

- Inspector: en los modos mnemonic y seed BIP32 directa, la opción 1 vuelve a derivar `optional_profiles` desde la seed
  guardada y compara el resultado (`verify_optional_profiles`); el modo de clave extendida ya lo hacía. El resultado
  añade «Perfiles opcionales re-derivados y comparados».
- Núcleo: las dos notas del perfil de Bitcoin Core dejan de decir que el inspector no lo verifica y pasan a describir
  esa re-derivación, sin presentarla como verificación independiente.
- Compatibilidad: los reportes con ese perfil generados antes de este cambio llevan la nota anterior y ya no verifican
  en la opción 1 en ningún modo; en mnemonic y seed directa el inspector no comparaba el perfil hasta ahora. Decisión del
  mantenedor: el programa sigue en etapa de prueba y esos reportes se revisan con una versión anterior.
- Pruebas: la suite de la etapa 32 pasa a 10 métodos (verificación del perfil en tres reportes con detección de una
  dirección alterada, y texto de las notas).
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`, en `EXPECTED_SHA256` de la batería y en su
  suite: `2846ce04ee36fa14ee45ffaf612272974b8802dbf48a4d0326ea3875d8a06425`. Hash anterior: `3197a0ca7bfd90ea2f3bbab814089af5a26df305471efbeaf35a7604708c3abe`.
- Evidencia local: Linux, Python 3.10.12; mnemonic 0.21, bip-utils 2.14.1,
  cryptography 51.0.1. Suites de coherencia (10) e inspector (71) con `OK`. Batería
  `output/bateria_local_plq1ug48`: 32 etapas, 631 métodos unittest, sin fallos, errores, omisiones, fallos esperados ni éxitos
  inesperados, inventario del núcleo 123/123, 61 archivos protegidos sin cambios, código final 0.
- Desarrollo asistido por IA: este cambio se redactó con un asistente de inteligencia artificial; el mantenedor
  ejecutó las pruebas, revisó los cambios y los publicó (véase «Uso de inteligencia artificial» en el README).

### Etapa 6-0: correcciones preparatorias antes de la etapa 6B — 26 de diciembre de 2026

Cambio del núcleo y del inspector sin efecto en los reportes ya generados ni en su verificación. No añade funciones
visibles. No constituye una release formal ni una auditoría independiente.

- Perfiles opcionales: un perfil registrado en `OPTIONAL_PROFILES` sin implementación falla con un error interno
  explícito, tanto en `derive_optional_profiles` como en `derive_from_extended_key` (nuevo `_master_optional_profiles`).
  Antes el primero lo omitía en silencio y el segundo lo construía con el perfil de Bitcoin Core.
- Registro de modos de entrada: `MNEMONIC_INPUT_MODES`, `INPUT_MODES` e `INPUT_MODE_LABELS` en el núcleo; el inspector
  usa `KNOWN_INPUT_MODES` en su verificación y en `--input-mode`. Una prueba contrasta ambos registros.
- Inspector: la opción 1 informa de las claves de primer nivel de un reporte JSON que esta versión no verifica
  (`KNOWN_REPORT_KEYS`) en lugar de ignorarlas; no rechaza ningún reporte.
- Pagos silenciosos: `derive_silent_payment_keys_from_root` deriva desde un nodo raíz; `derive_silent_payment_keys`
  pasa a ser un envoltorio con la misma salida. `bech32m_decode` rechaza un HRP de más de 83 caracteres.
- Sin cambio, por decisión: el texto de la nota del perfil de Bitcoin Core de una clave maestra («El inspector no
  verifica este perfil opcional») no es exacto en el modo de clave extendida, donde el inspector sí lo compara.
  Cambiarlo invalidaría la verificación de los reportes de ese modo ya generados con el perfil, porque se comparan
  las notas. Queda documentado en `docs/CLAVES_EXTENDIDAS.md`.
- Pruebas: suite nueva `test/test_coherencia_modos.py` (8 métodos), etapa 32 de la batería; la prueba 4 de
  `test/test_silent_payments.py` comprueba el límite del HRP sin cambiar su cantidad de métodos.
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`, en `EXPECTED_SHA256` de la batería y en su
  suite: `3197a0ca7bfd90ea2f3bbab814089af5a26df305471efbeaf35a7604708c3abe`. Hash anterior: `ec757d26a76c92997798fe6ddeab359a6d37485d5486f32e783a63f676b0123c`.
- Evidencia local: Linux, Python 3.10.12; mnemonic 0.21, bip-utils 2.14.1,
  cryptography 51.0.1. Suites de coherencia (8), inspector (71) y ejecutor
  (34) con `OK`. Batería `output/bateria_local_ri1xew7y`: 32 etapas, 629 métodos unittest, sin fallos, errores,
  omisiones, fallos esperados ni éxitos inesperados, inventario del núcleo 123/123, 61 archivos protegidos
  sin cambios, código final 0.

### Etapa 6A: pagos silenciosos (BIP-352), solo funciones — 26 de diciembre de 2026

Cambio funcional del núcleo sin efecto visible: las funciones nuevas todavía no están conectadas al menú, a la CLI, al
reporte ni al inspector (etapa 6B). No constituye una release formal ni una auditoría independiente.

- Nueve funciones nuevas en `bip39_seed_report.py`, encabezadas por `derive_silent_payment_keys` y
  `silent_payment_address`: Bech32m sin el límite de 90 caracteres (`bech32m_encode`, `bech32m_decode`), dirección de
  versión 0 sin etiquetas con prefijos `sp` y `tsp` (`silent_payment_address`, `silent_payment_decode`) y derivación de
  las claves de escaneo y de gasto desde la raíz BIP32 (`m/352'/coin'/cuenta'/1'/0` y `m/352'/coin'/cuenta'/0'/0`, con
  el último índice sin endurecer). Solo receptor: no escanea transacciones, no gasta pagos y no consulta la red. No se
  retira ninguna función.
- Alcance: sin etiquetas; mnemonic BIP39 y seed BIP32 directa como entradas futuras; las claves públicas se validan por
  formato, no como puntos de la curva.
- Pruebas: suite nueva `test/test_silent_payments.py` (14 métodos), etapa 31 de la batería. Contiene las cadenas
  Bech32m publicadas de BIP-350, el vector 1 de BIP-32 para validar una referencia independiente en Python puro (solo
  `hashlib` y `hmac`) que contrasta la derivación en dos redes, tres semillas y tres cuentas, y los vectores oficiales
  de BIP-352 (`test/vectors_bip352.json`): direcciones a partir de claves públicas y de claves privadas. Esos vectores
  cubren la codificación de la dirección, no la derivación BIP-32.
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`, en `EXPECTED_SHA256` de la batería y en su
  suite: `ec757d26a76c92997798fe6ddeab359a6d37485d5486f32e783a63f676b0123c`. Hash anterior: `db649d9e0b3563ea061aa9b6bfa469e0b9328476b60d4380e9455682a2953d8d`.
- La suite del ejecutor pasa a esperar 31 etapas y el ejecutor protege `test/vectors_bip352.json` y su `.sha256`.
- Documentación: `test/README.md`, `docs/INSTALACION_LINUX.md` y `THIRD_PARTY_NOTICES.md` (origen y licencia de los
  vectores).
- Evidencia local: Linux, Python 3.10.12; mnemonic 0.21, bip-utils 2.14.1,
  cryptography 51.0.1 (bloqueo vigente de 21 paquetes). Suites de pagos silenciosos (14
  métodos) y del ejecutor (34) con `OK`. Batería `output/bateria_local_v20llwcr`: 31 etapas, 621 métodos
  unittest, sin fallos, errores, omisiones, fallos esperados ni éxitos inesperados, inventario del núcleo 121/121,
  60 archivos protegidos sin cambios, código final 0.
- Límite: la derivación de las rutas se contrasta con una referencia propia y no con otra cartera; ese ensayo manual
  queda para la etapa 6B.

### Registro de ensayos manuales de la revisión a9e1a4f — 19 de diciembre de 2026

Cambio exclusivamente documental, sin cambios de código, pruebas, dependencias o proveedores. El núcleo conserva el
SHA-256 `db649d9e0b3563ea061aa9b6bfa469e0b9328476b60d4380e9455682a2953d8d`. No constituye una release formal ni una
auditoría independiente.

- `test/RESULTADOS_MANUALES_2026-12-19.md`: siete ensayos manuales sobre testnet: carpeta de salida nueva con 0700 y
  carpeta existente sin cambios, módulo `entropy_cli_support.py` ausente, generación `redundant` y `current` con el
  verificador de laboratorio, auxiliar alterado en una copia desechable, inspector (opciones 1, 3 y 4) y passphrase
  generada en modo interactivo.
- `manual_terminal_tests` permanece pendiente en el resumen automático, por diseño; este registro no lo modifica.
- No se repitió la batería: solo cambian documentos.

### Coherencia documental de las cifras vigentes — 18 de diciembre de 2026

Cambio exclusivamente documental, sin cambios de código, pruebas, dependencias o proveedores.
El núcleo conserva el SHA-256 `db649d9e0b3563ea061aa9b6bfa469e0b9328476b60d4380e9455682a2953d8d`.
No constituye una release formal ni una auditoría independiente.

- `README.md`: la suite del inspector figura con 71 métodos (68 en la etapa 5B-2) y se registra la corrida más
  reciente, `output/bateria_local_ohq8kqhs`: 30 etapas, 607 métodos unittest, inventario del núcleo 112/112 y 57 archivos
  protegidos conservados, con código 0.
- `test/README.md`: se añaden la etapa 30, las suites vigentes (inspector 71, ejecutor 34, escritura 30, integración del
  CLI de entropy 18) y que el ejecutor protege `entropy_helpers.sha256`.
- `docs/INSTALACION_LINUX.md`: la nota del historial de hashes distingue las 29 etapas de hasta el 16 de diciembre de
  las 30 vigentes y actualiza las suites; se esperan 71 métodos del inspector y 34 del ejecutor, con 65 y 33
  conservados como referencia histórica.
- `SECURITY.md` y `CHANGELOG.md`: se reajustan los saltos de línea de dos párrafos del cambio anterior, sin cambiar
  su contenido.
- No se repitió la batería: solo cambian documentos.

### Núcleo: carpeta de salida privada y error claro si falta un módulo — 18 de diciembre de 2026

Cambio del núcleo, sin cambios en el formato de los reportes, las dependencias, los proveedores ni la política de
selección. No constituye una release formal ni una auditoría independiente.

- `bip39_seed_report.py`: `_write_report_payload` y `generate_sequential_path` crean con `mode=0o700` la carpeta de
  salida final cuando no existe (antes, con los permisos por defecto). Las carpetas intermedias que falten y las ya
  existentes no se modifican. Los reportes siguen publicándose con 0600.
- `bip39_seed_report.py`: si falta `entropy_cli_support.py` (instalación incompleta), `generate_automatic_entropy` lanza
  un `RuntimeError` con un mensaje claro; `main` lo gestiona con código 1 y sin exportar nada, en lugar de mostrar un
  traceback.
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`, en `EXPECTED_SHA256` de la batería y en su
  suite: `db649d9e0b3563ea061aa9b6bfa469e0b9328476b60d4380e9455682a2953d8d`
  Hash anterior: `1504b8ef4d9e5ef11702673261e7b351742b631b08eb33db8a6bde395a8e2ce1`
- Pruebas: tres métodos nuevos en `test/test_escritura_report.py` (30 en total) y uno en
  `test/test_entropy_cli_integration.py` (18).
- Documentación: `SECURITY.md` y el historial de hashes de `docs/INSTALACION_LINUX.md`.
- Evidencia local (Linux): suites de escritura (30 métodos) y de integración del CLI de entropy (18) con `OK`. Batería
  `output/bateria_local_ohq8kqhs`: 30 etapas, 607 métodos unittest, sin fallos, errores, omisiones ni fallos
  esperados; inventario del núcleo 112/112; 57 archivos protegidos conservados en contenido y conjunto;
  código final 0.

### Manifiesto de integridad entre los archivos protegidos — 18 de diciembre de 2026

Cambio de herramientas de prueba y documentación, sin cambios en el núcleo (su SHA-256 no cambia), en el formato de
los reportes, las dependencias ni la política de selección. No constituye una release formal ni una auditoría
independiente.

- `test/ejecutar_bateria_local.py`: `entropy_helpers.sha256` se añade a los archivos protegidos. Antes solo se
  protegían las fuentes (`.py`, `.java`, `.js`, `.cjs`, `.mjs`) y unos pocos archivos fijos; el manifiesto de
  integridad de los auxiliares quedaba fuera, de modo que un cambio suyo durante la corrida no se detectaba.
- `test/test_ejecutar_bateria_local.py`: un método nuevo (34). El manifiesto figura entre los archivos protegidos y su
  ausencia detiene la preparación.
- `SECURITY.md`: se indica que el manifiesto es un archivo protegido de la batería y se aclara qué comprueba
  `entropy_integrity.py --verificar` (respuesta de Java y Node a su consulta de versión) y qué evalúan los auxiliares al
  generar (perfil exacto del runtime), con la forma de consultar los runtimes configurados.
- Evidencia local (Linux): suite del ejecutor con 34 métodos en `OK`. Batería `output/bateria_local_oibsk9_j`:
  30 etapas, 603 métodos unittest, sin fallos, errores, omisiones ni fallos esperados; inventario del núcleo
  112/112; 57 archivos protegidos conservados en contenido y conjunto; código final 0.

### README: estado y pendientes actualizados — 18 de diciembre de 2026

Cambio solo de documentación, sin cambios en el núcleo (su SHA-256 no cambia). No constituye una release formal ni
una auditoría independiente.

- `README.md`: se elimina de «Pendientes y límites no resueltos» el punto «Completar el cierre del lote actual y
  registrar una nueva regresión después de los cambios pendientes del núcleo o de archivos protegidos». Ya no hay
  cambios pendientes del núcleo; repetir la batería tras tocarlo es una práctica del proyecto, no un pendiente.
- `README.md`: en «Estado local de la revisión de noviembre 19» se añade una nota posterior que enlaza la regresión
  posterior al refuerzo (`output/bateria_local_i4b0m0bz`, 413 métodos), la publicación del 21 de noviembre (PR #30,
  #31 y #32, commit de cierre `f7cfb757…`) y la verificación del 30 de noviembre (75 de 75 archivos idénticos). El
  texto original se conserva como registro histórico, con el mismo criterio de las notas del 21 de noviembre.

### Inspector de Node con `--configurado` y límites documentados — 18 de diciembre de 2026

Cambio de herramientas auxiliares y documentación, sin cambios en el núcleo (su SHA-256 no cambia), en el formato
de los reportes, las dependencias ni la política de selección. No constituye una release formal ni una auditoría
independiente.

- `inspect_node_entropy.py` acepta `--configurado` (el Node del proyecto, `NODE_EXECUTABLE` de
  `entropy_all_config.py`), excluyente con `--node`. El informe añade `configured_node_executable` y
  `matches_configured_node`. Sin opciones sigue buscando `node` en el `PATH`.
- Pruebas: 5 métodos nuevos en `test/test_entropy_node_inspection.py` (18).
- Documentación: `README.md` y `SECURITY.md`. Se registra que el lector temporizado de Windows
  (`msvcrt`) no aplica el límite de 4096 bytes del lector de Unix; solo atiende decisiones de menú visibles,
  Windows queda fuera del alcance activo y el comportamiento no se modificará.
- Revisión sin cambios en el núcleo: en `format_report`, la condición `and not show_all` no es redundante, porque
  `show_all` debe prevalecer cuando `hide_sensitive` llega en `True`; solo `print_report` pasa ambos valores
  coherentes. No se modifica.
- Evidencia local (Linux, Python 3.10.12): `inspect_node_entropy.py --configurado` y `--node` con la ruta configurada
  informaron `matches_configured_node` y `executable_matches` en `true`; `--node node` se rechazó con código 1 y
  `--node` junto con `--configurado`, con error de uso y código 2. Suite del inspector de Node (18 métodos) con `OK`.
  Batería `output/bateria_local_v8fbv7xr`: 30 etapas, 602 métodos unittest, sin fallos, errores, omisiones, fallos
  esperados ni éxitos inesperados; inventario del núcleo 112/112; archivos protegidos sin cambios; código final 0.

### Inspector de Java con `--java` y clase compilada no vacía — 18 de diciembre de 2026

Cambio de herramientas auxiliares, sin cambios en el núcleo (su SHA-256 no cambia), en el formato de los
reportes, las dependencias ni la política de selección. No constituye una release formal ni una auditoría
independiente.

- `inspect_java_entropy.py` acepta `--java RUTA` (ruta absoluta; `javac` debe estar en la misma carpeta) y
  `--configurado` (el Java del proyecto, `JAVA_EXECUTABLE`, el que usa la generación). Sin opciones conserva la
  búsqueda en el `PATH`. El informe añade `configured_java_executable` y `matches_configured_java`. Una ruta no
  válida se rechaza antes de lanzar ningún proceso.
- `entropy_java_config.build_python_java_commands` trata una `JavaEntropyProvider.class` vacía como no compilada
  (mismo mensaje que si falta). La clase de sondeo no se exige: la generación no la usa.
- Pruebas: 6 métodos nuevos en `test/test_entropy_java_inspection.py` y 1 en `test/test_integridad_auxiliares.py` (37).
- Documentación: `README.md`.
- Evidencia local (Linux, Python 3.10.12): `inspect_java_entropy.py --configurado` y `--java` con la ruta configurada
  informaron `matches_configured_java` y `same_bin_directory` en `true`; `--java java` se rechazó con código 1.
  Suites del inspector (14 métodos) y de integridad (37) con `OK`. Batería
  `output/bateria_local_43t4u9af`: 30 etapas, 597 métodos unittest, sin fallos, errores, omisiones, fallos esperados ni
  éxitos inesperados; inventario del núcleo 112/112; archivos protegidos sin cambios; código final 0.

### Los errores críticos nombran al proveedor — 17 de diciembre de 2026

Cambio de la capa auxiliar de entropía, sin cambios en el núcleo (su SHA-256 no cambia), en el formato de los
reportes, las dependencias ni la política de selección. No constituye una release formal ni una auditoría
independiente.

- `CoordinatorCriticalError` lleva `provider_id` y su mensaje nombra al proveedor afectado (protocolo inválido, error
  interno o respuesta inválida). Solo se usa el identificador interno: ni el mensaje ni la salida del auxiliar se
  exponen.
- `_run_redundant` añade a los errores críticos, a los de proveedores insuficientes y a los de configuración (por
  ejemplo, clases sin compilar o manifiesto inválido) la sugerencia de comprobar los runtimes con
  `preparar_runtimes_entropy.py` o de usar `--entropy-mode current` de forma explícita. Conservan su tipo; otros
  errores no cambian.
- El asistente de runtimes distingue el caso en que solo queda pendiente la integridad (R7): los proveedores se
  omitirían al generar y la política continuaría con los demás.
- Pruebas: 3 métodos nuevos en `test/test_entropy_coordinator.py`, 4 en `test/test_integridad_auxiliares.py` (36) y 2 en
  `test/test_preparar_runtimes_entropy.py` (35).
- Documentación: `SECURITY.md`.
- Evidencia local (Linux, Python 3.10.12): suites del coordinador (16 métodos), de integridad (36), del asistente (35),
  de integración de entropía (14) y del ejecutor de procesos (18) con `OK`. Batería
  `output/bateria_local_ekm6v79h`: 30 etapas, 590 métodos unittest, sin fallos, errores, omisiones, fallos esperados ni
  éxitos inesperados; inventario del núcleo 112/112; archivos protegidos sin cambios; código final 0.

### El asistente de runtimes registra y comprueba la integridad — 17 de diciembre de 2026

Cambio de herramientas auxiliares, sin cambios en el núcleo (su SHA-256 no cambia), en el formato de los
reportes, las dependencias ni la política de selección. No constituye una release formal ni una auditoría
independiente.

- `preparar_runtimes_entropy.py --compilar` escribe `build/entropy_java/classes.sha256` con los hashes de las dos
  clases y el de `JavaEntropyProvider.java` con que se compilaron. Si el registro no se puede escribir, no se
  publican las clases.
- Nueva comprobación R7 (integridad de auxiliares por proveedor) en el asistente: informa los proveedores que se
  omitirían y cómo corregirlo.
- `entropy_integrity.py`: si el registro incluye el hash de la fuente y no coincide con el manifiesto, el proveedor
  Java se omite hasta recompilar y registrar de nuevo. Un registro anterior sin ese dato sigue siendo válido;
  `--registrar-clases` lo escribe con el hash de la fuente actual (declara que las clases le corresponden).
- Pruebas: 5 métodos nuevos en `test/test_integridad_auxiliares.py` (32) y 8 en
  `test/test_preparar_runtimes_entropy.py` (33).
- Documentación: `SECURITY.md`, `docs/INSTALACION_LINUX.md`, `README.md`.
- Evidencia local (Linux, Python 3.10.12): el asistente informó R1 a R7 en `[OK]` y `LISTO` (código 0). Recompilación
  con `--compilar` (código 0): `JavaEntropyProbe.class` `46f002e8…bc0f` y `JavaEntropyProvider.class` `8a08aadb…0277`,
  iguales a las anteriores; `classes.sha256` con las dos clases y la fuente `JavaEntropyProvider.java`
  (`4c5ad725…70fd`, igual a la del manifiesto); `entropy_integrity.py --verificar` con los cuatro proveedores en
  `[OK]`. Suites de integridad (32 métodos) y del asistente (33) con `OK`. Batería
  `output/bateria_local_vo8gpo9_`: 30 etapas, 581 métodos unittest, sin fallos, errores, omisiones, fallos esperados ni
  éxitos inesperados; inventario del núcleo 112/112; archivos protegidos sin cambios; código final 0.

### Integridad de los auxiliares de entropía por proveedor — 17 de diciembre de 2026

Cambio de la preparación de la generación redundante, sin cambios en el núcleo (su SHA-256 no cambia), en el
formato de los reportes, las dependencias ni la política de selección. No constituye una release formal ni una
auditoría independiente.

- Nuevo `entropy_integrity.py`: antes de cada generación redundante comprueba, proveedor por proveedor, los hashes de
  sus auxiliares contra `entropy_helpers.sha256` (versionado), el registro local de las clases Java
  (`build/entropy_java/classes.sha256`) y la respuesta de los runtimes (Java 11 o posterior; Node).
- Un proveedor que no pasa la comprobación no se ejecuta: queda como no disponible, la política continúa con los demás
  y se muestra un aviso con el motivo. El auxiliar de Python lo comparten `python_os` y `python_secrets`: si no
  coincide se omiten ambos. Un manifiesto ausente o inválido detiene la operación.
- Sin registro de clases (instalaciones existentes o compiladas a mano) el proveedor Java se omite con aviso hasta ejecutar
  `python3 entropy_integrity.py --registrar-clases`, que no sobrescribe un registro. `--verificar` comprueba sin
  generar y `--actualizar-manifiesto` reescribe el manifiesto tras cambiar un auxiliar.
- Límites: el manifiesto y el registro están junto a lo que protegen y no resisten a quien pueda escribir en la carpeta; la
  comprobación previa no elimina la carrera entre verificar y ejecutar; los binarios de Java y Node no se fijan por hash.
- Pruebas: nueva suite `test/test_integridad_auxiliares.py` (27 métodos, etapa 30 de la batería), que incluye la
  coincidencia del manifiesto versionado con los auxiliares reales.
- Documentación: `SECURITY.md` y `docs/INSTALACION_LINUX.md`.
- Evidencia local (Linux, Python 3.10.12): clases Java registradas con `entropy_integrity.py --registrar-clases`
  (`JavaEntropyProbe.class` `46f002e8…bc0f`, `JavaEntropyProvider.class` `8a08aadb…0277`); `--verificar` con los
  cuatro proveedores en `[OK]` y código 0. Ensayo manual sin secretos: con `webcrypto_provider.cjs` alterado,
  `--verificar` informó `javascript_webcrypto` omitido (código 3) y, al restaurarlo, los cuatro en `[OK]`.
  Suites de integridad (27 métodos), integración del CLI (17) y ejecutor (33) con `OK`. Batería
  `output/bateria_local_k8qitg21`: 30 etapas, 568 métodos unittest, sin fallos, errores, omisiones, fallos esperados ni
  éxitos inesperados; inventario del núcleo 112/112; archivos protegidos sin cambios; código final 0.

### Corrección: un desajuste de runtime cuenta como proveedor no disponible — 17 de diciembre de 2026

Cambio de los auxiliares de entropía, sin cambios en el núcleo (su SHA-256 no cambia), en el formato de los
reportes, las dependencias ni la política de selección. No constituye una release formal ni una auditoría
independiente.

- Decisión: no se conoce la configuración de los equipos donde se ejecute el programa ni las futuras versiones
  de Java y Node. Un desajuste del perfil del runtime ya no detiene la generación: el proveedor se registra como
  no disponible y la política continúa con los demás, con aviso. Antes terminaba como error de protocolo y
  detenía la operación.
- `webcrypto_provider.cjs`: versión de Node y de OpenSSL, plataforma, arquitectura y modo FIPS distintos de los
  esperados terminan con el código 11 (no disponible). Las opciones del runtime (`execArgv`), las tuberías y los
  argumentos siguen terminando con el 12 (protocolo) y detienen la operación.
- `JavaEntropyProvider.java`: un algoritmo o proveedor fuerte distinto de `NativePRNGBlocking`/`SUN` termina con
  `EXIT_UNAVAILABLE` (11). Los argumentos inválidos y las salidas que no son tuberías siguen siendo protocolo.
- Las clases Java compiladas deben regenerarse tras este cambio (fuente modificada).
- Pruebas: la prueba de cambio de perfil de Web Crypto y las dos de cambio de algoritmo de Java pasan a esperar
  «no disponible» y la continuación con los demás proveedores; dos pruebas nuevas fijan que los errores de
  protocolo siguen siendo críticos. La unidad JavaScript conserva sus 14 comprobaciones.
- Documentación: `SECURITY.md` y `test/README.md`.
- Evidencia local (Linux, Python 3.10.12): clases Java regeneradas con `preparar_runtimes_entropy.py --compilar`
  (código 0; `JavaEntropyProbe.class` `46f002e8…bc0f`, `JavaEntropyProvider.class` `8a08aadb…0277`). Unidad
  JavaScript con 14 comprobaciones; suites de Web Crypto (14 métodos) y del proveedor Java (11) con `OK`. Batería
  `output/bateria_local_tfc_tdab`: 29 etapas, 541 métodos unittest, sin fallos, errores, omisiones, fallos esperados ni
  éxitos inesperados; inventario del núcleo 112/112; archivos protegidos sin cambios; código final 0.

### Corrección: entorno mínimo del asistente de runtimes y plazo en el inspector — 17 de diciembre de 2026

Cambio de herramientas auxiliares, sin cambios en el núcleo (su SHA-256 no cambia), en el formato de los reportes,
las dependencias ni los proveedores. No constituye una release formal ni una auditoría independiente.

- `preparar_runtimes_entropy.py` lanzaba `java`, `javac` y `node` con el entorno heredado, a diferencia del ejecutor
  de entropía y de `inspect_java_entropy.py`/`inspect_node_entropy.py`. Variables como `JAVA_TOOL_OPTIONS`,
  `JDK_JAVAC_OPTIONS` o `NODE_OPTIONS` podían alterar la consulta de versiones o la compilación de las clases Java
  que luego ejecuta el generador. Ahora se usa el mismo entorno mínimo (`PATH`, `LANG`, `LC_ALL`).
- Inspector, opción 3: la confirmación «¿Revelar aquí?» usaba `input()` sin plazo. Ahora usa `timed_input` con el plazo
  de 360 segundos y, al agotarse, cancela sin descifrar. La pausa final de la opción 5 (esperar el cierre del editor
  externo) sigue sin plazo a propósito y queda documentada en `SECURITY.md`.
- Pruebas: tres métodos nuevos en `test/test_preparar_runtimes_entropy.py` (25 en total) y tres en
  `test/test_inspeccionar_reporte_cifrado.py`; cinco pruebas existentes del inspector (07, 08, 24, 32 y 42) se
  adaptan a la lectura temporizada.
- Documentación: `SECURITY.md`.
- Evidencia local (Linux, Python 3.10.12): suites del asistente de runtimes (25 métodos) e inspector (71) con `OK`.
  Batería `output/bateria_local_4edi1oym`: 29 etapas, 539 métodos unittest, sin fallos, errores, omisiones, fallos
  esperados ni éxitos inesperados; inventario del núcleo 112/112; archivos protegidos sin cambios; código final 0.
  Ensayo manual sin secretos: con `JAVA_TOOL_OPTIONS` y `NODE_OPTIONS` definidas, `preparar_runtimes_entropy.py`
  informa la versión real de Java, sin «Picked up», y termina con código 0.

### Corrección: alcance de --show-all y salida a una carpeta — 17 de diciembre de 2026

Cambio funcional menor del núcleo, sin cambios en el formato de los reportes, las dependencias ni los
proveedores. No constituye una release formal ni una auditoría independiente.

- `--show-all`: el comportamiento no cambia. Con seed BIP32 directa o clave extendida la vista de terminal
  sigue siendo compacta (el material privado queda solo en el reporte cifrado), pero la ayuda y el aviso de
  `main` prometían revelar secretos. Se corrigen el texto de `--help`, el aviso y la documentación
  (`SECURITY.md`, `README.md`).
- `-o` apuntando a una carpeta existente: antes el exportador publicaba `<carpeta>_001` junto a ella con éxito
  aparente. Ahora `check_report_destination` y `_write_report_payload` lanzan `IsADirectoryError`, y `main`
  se detiene con código 1 antes de pedir secretos.
- Pruebas: seis métodos nuevos en `test/test_escritura_report.py` (27 en total).
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`, en `EXPECTED_SHA256` de la batería y en
  su suite: `1504b8ef4d9e5ef11702673261e7b351742b631b08eb33db8a6bde395a8e2ce1`
  Hash anterior: `0dbfeddae31dafc082166773feadc9ba2d4c26dd01ac75b28ec908ebc27c8935`
- Documentación: `SECURITY.md`, `README.md` y fecha del historial de hashes en `docs/INSTALACION_LINUX.md`.
- Evidencia local (Linux, Python 3.10.12): suites de escritura (27 métodos) y ejecutor (33) con `OK`. Batería
  `output/bateria_local_51gxh5vo`: 29 etapas, 533 métodos unittest, sin fallos, errores, omisiones, fallos esperados ni
  éxitos inesperados; inventario del núcleo 112/112; archivos protegidos sin cambios; código final 0. Ensayos
  manuales sin secretos: `-o` a una carpeta existente se detiene con código 1 antes de pedir la contraseña, y la
  ayuda de `--show-all` indica su alcance.

### Corrección: mnemonic con separadores irregulares — 16 de diciembre de 2026

Cambio funcional menor del núcleo, sin cambios en el formato de los reportes, las dependencias ni los
proveedores. No constituye una release formal ni una auditoría independiente.

- `Mnemonic.check()` de la librería separa por un único espacio, de modo que una mnemonic correcta con
  espacios dobles, tabuladores o saltos de línea (por ejemplo, al pegarla) se rechazaba con «no es válida o su
  checksum no coincide», y la opción 5 respondía «no se encontró ninguna palabra válida». Ahora
  `validate_mnemonic_text`, la ruta de `--mnemonic-incomplete`, `analizar_indicadores_mnemonic` y
  `find_last_word` canonicalizan los separadores a un único espacio tras la normalización NFKD. Con entrada
  de un solo espacio la mnemonic y la seed no cambian. Las mayúsculas, las palabras desconocidas y los
  checksums inválidos siguen rechazándose.
- Pruebas: cuatro métodos nuevos en `test/test_revision_integral_report.py`.
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`, en `EXPECTED_SHA256` de la batería y en
  su suite: `0dbfeddae31dafc082166773feadc9ba2d4c26dd01ac75b28ec908ebc27c8935`
  Hash anterior: `dcab57a9af4b1f12a8c132b48a54cfaf7ec75fd9762c322e56e363e0c251aa68`
- Documentación: fecha de actualización del historial de hashes en `docs/INSTALACION_LINUX.md`.
- Evidencia local (Linux, Python 3.10.12): suites integral (43 métodos) y ejecutor (33) con `OK`. Batería
  `output/bateria_local_7o8ht8lv`: 29 etapas, 527 métodos unittest, sin fallos, errores, omisiones, fallos
  esperados ni éxitos inesperados; inventario del núcleo 112/112; archivos protegidos sin cambios; código
  final 0. Las pruebas nuevas se ejecutaron con la librería `mnemonic` 0.21 real.

### Corrección: comprobación previa de la carpeta de salida — 16 de diciembre de 2026

Cambio funcional menor del núcleo, sin cambios en el formato de los reportes, las dependencias ni los
proveedores. No constituye una release formal ni una auditoría independiente.

- Función nueva `check_report_destination`: antes de mostrar el banner y de pedir la contraseña, `main` crea y
  elimina un temporal con un enlace duro en la carpeta de salida (o en su ancestro existente más cercano). Si
  el destino no admite enlaces duros o no se puede escribir, el programa se detiene con código 1 sin pedir
  secretos ni generar material. No crea carpetas, no toca el destino y no cubre disco lleno, cuotas ni cambios
  posteriores. Antes el fallo aparecía al final del flujo, cuando el material ya se había generado.
- Pruebas: seis métodos nuevos en `test/test_escritura_report.py` (21 en total) para la comprobación previa y su
  integración en `main`.
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`, en `EXPECTED_SHA256` de la batería y en
  su suite: `dcab57a9af4b1f12a8c132b48a54cfaf7ec75fd9762c322e56e363e0c251aa68`
  Hash anterior: `3fb1c607934870f41b76051f132232a2d0d43cbfe7d29a56533eed8f15f7ab75`
- Documentación: `README.md` y `docs/INSTALACION_LINUX.md`.
- Evidencia local (Linux, Python 3.10.12): suites de escritura (21 métodos), integral (39) y
  ejecutor (33) con `OK`. Batería `output/bateria_local_edkna59x`: 29 etapas, 523 métodos unittest, sin
  fallos, errores, omisiones, fallos esperados ni éxitos inesperados; inventario del núcleo 112/112;
  54 archivos protegidos con hashes y conjunto conservados; código final 0. No quedaron archivos
  `.bip39-probe-*`. Ensayo manual con una carpeta sin permiso de escritura: mensaje de error, código 1 y
  ninguna contraseña solicitada. No prueba un sistema de archivos real sin enlaces duros ni Windows o macOS.

### Documentación: ejecución de la batería en Windows Server 2025 — 15 de diciembre de 2026

Cambio exclusivamente documental, sin cambios de código, pruebas, dependencias o proveedores. El núcleo conserva el
SHA-256 `3fb1c607934870f41b76051f132232a2d0d43cbfe7d29a56533eed8f15f7ab75`. No constituye una release formal ni una
auditoría independiente, y no cambia el alcance activo (Linux).

- Registro nuevo `test/RESULTADOS_WINDOWS_SERVER_2025_2026-12-15.md` con la ejecución de la batería con la revisión
  `7bb5a259f26525e88dae239df48b00ee6edc2c92` en Windows Server 2025 Standard Evaluation 10.0.26100, x64, máquina
  virtual, con CPython 3.10.11. Se ejecutaron 31 suites en cuatro grupos (referencia, ampliada, exploratoria y
  registro) y no se modificó ninguna prueba ni archivo del proyecto (45 archivos `.py` sin cambios).
- Resultado: en los grupos que deciden el código final, 12 suites pasan, 1 pasa con omisiones y 3 fallan
  (`inspector_simulado`, `ejecutor_bateria` y `revision_integral`); en el grupo de solo registro, 3 pasan, 8 pasan con
  omisiones (siete por completo) y 4 fallan, incluida la batería integrada, que se detiene en la etapa 07.
- Causas identificadas: dos limitaciones del código en Windows (`Path('/outside.py')` no es absoluta y el modo `0o600`
  se ignora) y suposiciones de POSIX en las pruebas (`select` sobre tuberías, separador `/`, rutas `/usr/bin/node`,
  borrado del directorio actual y simulaciones de ejecutables al estilo Linux). La causa de las fallas de
  `test/test_preparar_runtimes_entropy.py` es una inferencia, no se analizó su código.
- `ANALISIS_COMPATIBILIDAD_SO.md`: sección y fila nuevas en la matriz de resultados.
- `docs/INSTALACION_WINDOWS.md`: subsección nueva; actualiza el aviso inicial, que decía que no había ninguna ejecución
  Windows nueva, y anota que las dos suites de la sección 4 terminan con código 1 en Windows.
- `README.md` y `test/README.md`: enlace al registro.
- Sin evidencia: el lector con plazo de Windows en una consola real, Java, Node y la generación redundante en Windows.

### CI: suites herméticas adicionales — 14 de diciembre de 2026

Cambio exclusivamente de configuración de CI, sin cambios de código, pruebas, dependencias o proveedores. El núcleo
conserva el SHA-256 `3fb1c607934870f41b76051f132232a2d0d43cbfe7d29a56533eed8f15f7ab75`. No constituye una release
formal ni una auditoría independiente.

- El paso «Suites sin Java ni Node» de `.github/workflows/checks.yml` pasa de 9 suites fijas a un bucle sobre
  `test/test_*.py`: 25 suites, 16 más que antes (política, combinador, coordinador, generación, ejecutor de procesos y
  ayudantes de entropía; integración de la CLI de entropy; selección e inspección de Java y Node; inspector; UX de
  terminal; lectura temporizada y preparación de runtimes).
- Se excluyen tres suites: `test_entropy_java_provider.py`, `test_entropy_webcrypto_provider.py` y
  `test_entropy_generation_bip39.py`. Fallaron en un clon limpio sin la clase Java compilada ni la preparación de Node y se
  ejecutan en la batería local.
- Las 25 suites pasaron el 14 de diciembre de 2026 en el equipo de trabajo, en un clon limpio de `main`, con un entorno
  nuevo creado desde `requirements.txt` y sin terminal (entrada estándar desde `/dev/null`). El resultado en el runner
  `ubuntu-22.04` queda registrado por el propio CI de este cambio.
- Una suite nueva en `test/` entra sola al CI; si necesita Java o Node, debe añadirse a las exclusiones.
- El CI no sustituye la batería local: esta añade proveedores reales, inventario del núcleo y control de archivos
  protegidos.

### Corrección de .gitignore: marcadores de conflicto — 14 de diciembre de 2026

Cambio exclusivamente de configuración, sin cambios de código, pruebas, dependencias o proveedores. El núcleo conserva el
SHA-256 `3fb1c607934870f41b76051f132232a2d0d43cbfe7d29a56533eed8f15f7ab75`.

- `.gitignore` conservaba los marcadores de una fusión sin resolver (`<<<<<<< HEAD`, `=======` y `>>>>>>> c56435d`) y el
  directorio `/wheelhouse/` duplicado. Se eliminan los marcadores y la duplicación y se conservan las tres reglas útiles:
  `/parche_*.py`, `/wheelhouse/` y `*.whl`. Los marcadores no coincidían con ningún archivo, por lo que no había efecto
  sobre lo que Git ignoraba.

### Documentación: fechas, kernel de referencia y enlaces cruzados — 14 de diciembre de 2026

Cambio exclusivamente documental, sin cambios de código, pruebas, dependencias o proveedores. El núcleo conserva el
SHA-256 `3fb1c607934870f41b76051f132232a2d0d43cbfe7d29a56533eed8f15f7ab75`. No constituye una release formal ni una
auditoría independiente.

- `docs/INSTALACION_LINUX.md`: la nota de la etapa 5B-2 pasa del 11 al 12 de diciembre de 2026, fecha del PR #56 y de la
  entrada de esa etapa en este registro. La nota del 5 de diciembre aclara que su historial de hashes se actualizó el 12 de
  diciembre: el hash «vigente» que cita no era el del 5 de diciembre.
- `ANALISIS_COMPATIBILIDAD_SO.md`: el kernel de referencia pasa de `5.15.0-202-generic` a `5.15.0-203-generic`, el valor
  que registra el `entorno.json` de `bateria_local_8jy797o3` (10 de noviembre de 2026) y que ya citaban el resto de sus
  tablas, el README y este registro. No se encontró ninguna fuente para `-202`. Las corridas posteriores registran
  `5.15.0-204-generic` y `5.15.0-208-generic` por actualizaciones del kernel del equipo de trabajo; los registros históricos
  conservan el suyo.
- `docs/RECUPERACION_REPORTES.md` y `docs/USO_SIN_CONEXION.md`: enlaces cruzados que distinguen la instantánea del entorno
  con `pip freeze` (autenticar un reporte existente) del `wheelhouse` generado desde `requirements.txt` (preparar un equipo
  aislado).

### Dependencias: bip-utils 2.14.1 y bloqueo de 21 paquetes — 14 de diciembre de 2026

Cambio de dependencias y documentación; no modifica el núcleo, el inspector ni las pruebas. El núcleo conserva el
SHA-256 `3fb1c607934870f41b76051f132232a2d0d43cbfe7d29a56533eed8f15f7ab75`. No constituye una release formal ni una
auditoría independiente.

- PR #69 (propuesta de Dependabot, fusionada el 14 de diciembre de 2026): `bip-utils` pasa de 2.9.3 a 2.14.1 y
  `requirements.txt` pasa de 15 a 21 paquetes con hashes. Salen `ecdsa`, `crcmod`, `ed25519-blake2b` y `six`; entran
  `bitarray`, `certifi`, `charset-normalizer`, `ed25519-blake2b-fork`, `idna`, `pycryptodomex`, `pytoniq-core-fork`,
  `requests`, `urllib3` y `x25519`. En CPython 3.10 sobre Linux x86_64 todos se instalan como wheels: `pip` ya no
  construye ningún paquete.
- Según las notas de versión de `bip-utils`: 2.14.0 sustituye `ecdsa` por `cryptography` para P-256 y elimina su
  implementación de secp256k1; 2.12.3 elimina `crcmod` y evita incluir palabras del mnemonic en los mensajes de excepción;
  2.13.0 corrige la derivación SLIP-0010 cuando la clave hija es inválida. No se encontraron referencias a `ecdsa`,
  `coincurve` ni `crcmod` en los módulos Python del proyecto.

#### Evidencia local

- Rama de prueba con el bloqueo del #69: `pip install --require-hashes -r requirements.txt` y `pip check` sin problemas;
  24 vectores BIP39; batería `output/bateria_local_g7qak1_m`: 29 etapas con código 0, inventario del núcleo 111/111 y
  archivos protegidos sin cambios.
- `pip-audit --no-deps --disable-pip -r requirements.txt`: «No known vulnerabilities found». La alerta n.º 6 de Dependabot
  (`ecdsa`) figura como «fixed».
- Casos manuales A (`zprv` de cuenta) y E (`xprv` maestra con `--bitcoin-core-legacy`) de la opción 7: salida idéntica con
  2.9.3 y 2.14.1, salvo fechas, número de reporte y ruta del intérprete; B (`xpub`) coincide con la salida de 2.9.3; la
  opción 1 del inspector verificó los reportes A, B y E. C (`Zpub`) y D (`zprv` con `-n testnet`) se ejecutaron con 2.14.1
  (rechazos esperados) y no se repitieron con 2.9.3.
- Clon limpio de `main` (`fcae63f`), entorno de proceso vacío, sin terminal y con `PATH` sin `java`, `javac` ni `node`: las
  seis suites que entraron al CI en el #70 terminaron con código 0.
- Con `unshare -rn`: 24 vectores BIP39 y una instalación desde un directorio local de 21 wheels (`--no-index
  --require-hashes -r requirements.txt`) con `pip check` sin problemas, en el equipo de trabajo (CPython 3.10.12). No se
  repitió en otro equipo aislado.
- Al importar `bip_utils` se carga `pytoniq_core`, pero no `requests`, `urllib3` ni `certifi`.
- Licencias (metadatos y archivos del entorno): `x25519` 0.0.2 no incluye archivo de licencia y su `setup.cfg` declara
  `License :: Public Domain`; `certifi` declara MPL-2.0; `ed25519-blake2b-fork` y `pytoniq-core-fork` figuran con Emanuele
  Bellocchia, autor de `bip-utils`, entre sus autores.
- Documentación actualizada: `README.md`, `SECURITY.md`, `THIRD_PARTY_NOTICES.md` y `docs/USO_SIN_CONEXION.md`. Las
  entradas históricas y los análisis fechados no se reescriben.

### CI: seis suites adicionales y `py_compile` ampliado — 14 de diciembre de 2026

Cambio exclusivamente de CI, sin cambios de código, pruebas, dependencias o proveedores. El núcleo conserva el
SHA-256 `3fb1c607934870f41b76051f132232a2d0d43cbfe7d29a56533eed8f15f7ab75`. No constituye una release formal ni una
auditoría independiente.

- `.github/workflows/checks.yml`: `py_compile` pasa de 3 archivos a todos los módulos `*.py` de la raíz más
  `test/ejecutar_bateria_local.py`, y el paso «Suites sin Java ni Node» pasa de 3 a 9 suites. Se añaden
  `test_cifrado_report.py`, `test_contenedor_report.py`, `test_escritura_report.py`, `test_entrada_segura.py`,
  `test_regresion_vectores_ultima_palabra.py` y `test_legacy_bip32_report.py`. El trabajo sigue llamándose `checks`, por lo
  que la protección de `main` no cambia.
- Comprobación local previa (14 de diciembre de 2026): clon limpio de `main` (`fcae63f`), entorno nuevo con
  `pip install --require-hashes -r requirements.txt` (21 paquetes, `pip check` sin problemas), `PATH` sin `java`, `javac`
  ni `node`, entorno de proceso vacío y sin terminal. Todas las suites terminaron con código 0: cifrado, 12 comprobaciones;
  contenedor, 18 pruebas; escritura, 15 pruebas (tres ejecuciones sin intermitencias); entrada segura, completada; última
  palabra, 9 pruebas; legacy BIP32, 41 pruebas. Las suites con `unittest` no informaron pruebas omitidas.
- Duración local de las seis suites: unos 55 s.
- Las demás suites siguen ejecutándose solo en la batería local de 29 etapas.

### CI: actualizaciones de versión con Dependabot — 14 de diciembre de 2026

Cambio exclusivamente de configuración, sin cambios de código, pruebas, dependencias o proveedores. El núcleo conserva el
SHA-256 `3fb1c607934870f41b76051f132232a2d0d43cbfe7d29a56533eed8f15f7ab75`. No constituye una release formal ni una
auditoría independiente.

- Nuevo `.github/dependabot.yml`: actualizaciones semanales de `github-actions` (agrupadas) y de `pip`, con una espera de
  7 días antes de proponer versiones recién publicadas. Mantiene al día las acciones fijadas por SHA.
- Los PR de Dependabot no se fusionan automáticamente: cada uno pasa por el check `checks` y por revisión manual.

### Documentación: uso sin conexión con tres perfiles — 13 de diciembre de 2026

Cambio exclusivamente documental, sin cambios de código, pruebas, dependencias o proveedores. El núcleo conserva el
SHA-256 `3fb1c607934870f41b76051f132232a2d0d43cbfe7d29a56533eed8f15f7ab75`. No constituye una release formal ni una
auditoría independiente.

- Guía nueva `docs/USO_SIN_CONEXION.md` con tres perfiles: preparar y desconectar el mismo equipo, equipo que nunca
  tendrá red y solo el modo `current`. Incluye el procedimiento del `wheelhouse` y la comprobación de Java y Node con
  `preparar_runtimes_entropy.py`.
- README: el párrafo sobre el directorio de wheels se sustituye por un enlace a la guía.
- Se documenta que instalar `wheel` antes de construir evita el error `invalid command 'bdist_wheel'` con `crcmod` y
  `ed25519-blake2b`.
- Instalación desde el `wheelhouse` probada el 13 de diciembre de 2026 en otro equipo Linux Mint x86_64 sin red
  (CPython 3.10.12, glibc 2.35): sumas de verificación, `pip check`, 24 vectores BIP39 y tres suites (33, 46 y 39
  pruebas) sin fallos. Resuelve el pendiente anotado el 12 de diciembre.
- Sin probar: la instalación de Java y Node sin red, que depende de la arquitectura y del sistema operativo, y otras
  plataformas.

### Dependencias con hashes y cryptography 51.0.1 (12 de diciembre de 2026)

- Cambio de dependencias y documentación; no modifica el núcleo ni el inspector.
- `requirements.in` declara las tres dependencias directas y `requirements.txt` se genera con `pip-compile --generate-hashes`:
  15 paquetes con hashes SHA-256. cryptography pasa de 50.0.0 a 51.0.1.
- El CI instala con `--require-hashes`.
- Entorno nuevo con pip 26.3.1 y setuptools 84.2.1; `pip check` sin problemas.
- Vectores BIP39 (24 casos) ejecutados sin interfaz de red con `unshare -rn`.
- Directorio de wheels de 15 archivos con `SHA256SUMS` verificado; instalación sin red probada en el mismo equipo.
- Pendiente: probar la instalación en otro equipo aislado, por ejemplo mediante USB.
- `pip-audit` (12 de diciembre de 2026) solo marcó `ecdsa` 0.19.2: PYSEC-2026-1325 (CVE-2024-23342), ataque de
  temporización Minerva sobre P-256 sin versión corregida; se documenta en SECURITY.md y THIRD_PARTY_NOTICES.md.
- Alerta de Dependabot n.º 6 (el mismo aviso de `ecdsa`): con `coincurve` 21.0.0 instalado, `bip-utils` usa su clase de
  claves secp256k1 basada en `coincurve` y derivar direcciones BIP44, BIP84 y BIP86 de un vector público no ejecutó
  funciones de `ecdsa`. La comprobación no cubre todas las rutas del programa; se documenta en SECURITY.md.
- Se documenta que `--require-hashes` no cubre las dependencias de compilación de `crcmod` y `ed25519-blake2b`, y que
  `wheelhouse/` y `*.whl` quedan ignorados por Git.
- La batería `output/bateria_local_aidgdxhb` terminó con 29 etapas, 517 métodos unittest, inventario del núcleo 111/111 y 54 archivos protegidos conservados, con código 0.
- `THIRD_PARTY_NOTICES.md`: fila de cryptography 51.0.1, inventario del entorno y línea de actualización.
- README y SECURITY.md aclaran que la instalación requiere conexión y que el uso previsto no la necesita.

### Etapa 5B-2: importación de claves extendidas en el menú, el reporte y el inspector — 12 de diciembre de 2026

Cambio funcional del núcleo y del inspector. No constituye una release formal ni
una auditoría independiente.

#### Cambios

- Opción **[7] Importar clave extendida** en el menú ENTRADA, solo interactivo: lectura sin
  eco con comprobación de TTY; el plazo de 360 segundos aplica a la elección del menú, no a
  la lectura de la clave. No hay opción de CLI. La red se toma
  de la clave y un `-n` contradictorio es un error. Las opciones de passphrase BIP39 no son
  compatibles con esta entrada. El mensaje de selección pasa de `[1-6]` a `[1-7]`.
- Modo de entrada `extended_key`: función nueva `build_extended_key_context` y reporte
  JSON y TXT con la clave importada, sus metadatos, la clave pública extendida, las notas y
  las derivaciones. La vista compacta oculta la clave privada, los WIF y las claves públicas
  por dirección, y etiqueta como «indeterminado» el tipo cuando el prefijo no lo declara.
  El comando de inspección usa `--input-mode extended_key` y omite `--words`.
- Inspector: acepta `--input-mode extended_key` y la opción 1 vuelve a derivar desde la clave
  guardada para comprobar modo, metadatos, claves públicas, derivaciones, notas y perfiles.
  Rechaza campos de mnemonic o de seed en este modo. En TXT comprueba el modo de entrada.
- Pruebas: cuatro métodos nuevos en la suite legacy BIP32 (41 en total), dos en la suite
  del inspector (68 en total) y un ajuste del texto del menú en la suite de passphrase generada.
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`, en
  `EXPECTED_SHA256` de la batería y en su suite:
  `3fb1c607934870f41b76051f132232a2d0d43cbfe7d29a56533eed8f15f7ab75`
  Hash anterior: `d33bb10fc10aadd7dc93c027b5af05b876edd901b8871d2226578eb9047a4551`
- Documentación: guía nueva `docs/CLAVES_EXTENDIDAS.md`, `README.md`, `SECURITY.md`,
  `docs/PERFIL_BITCOIN_CORE_LEGACY.md`, `test/README.md` y la guía Linux.

#### Evidencia local

- Suite legacy BIP32: 41 métodos. Suite del inspector: 68 métodos.
- Batería completa: 29 etapas, 517 métodos unittest, inventario del núcleo 111/111,
  54 archivos protegidos conservados y código `0`.
- Corrida `output/bateria_local_wda8m24z`, en el clon de trabajo y con el entorno virtual
  existente.
- Entorno observado el 12 de diciembre de 2026 con importlib.metadata: mnemonic 0.21,
  bip-utils 2.9.3 y cryptography 50.0.0, esta última fijada por Dependabot el 5 de
  diciembre (PR #49).
- Pruebas manuales de terminal de la opción 7 (12 de diciembre de 2026), con claves
  ficticias de vectores públicos: A (`zprv` de cuenta), B (`xpub` de cuenta), C (`Zpub`,
  rechazada), D (`zprv` con `-n testnet`, rechazada) y E (`xprv` maestra con
  `--bitcoin-core-legacy`) coincidieron con lo esperado; la opción 1 del inspector
  verificó los reportes A, B y E.

### Etapa 5B-1: claves extendidas importadas, validación y derivación — 11 de diciembre de 2026

Cambio funcional del núcleo sin efecto visible: las funciones nuevas todavía no
están conectadas al menú, a la CLI, al reporte ni al inspector (etapa 5B-2). No
constituye una release formal ni una auditoría independiente.

#### Cambios

- Doce funciones nuevas y una excepción (`ExtendedKeyError`) en
  `bip39_seed_report.py`, encabezadas por `parse_extended_key` y
  `derive_from_extended_key`. No se retira ni se modifica ninguna función
  existente; solo se añade el import `P2TRAddrEncoder` de bip_utils.
- Versiones SLIP-0132 de Bitcoin para clave única: xpub/xprv, ypub/yprv,
  zpub/zprv y sus equivalentes de testnet. Las variantes de multifirma (Ypub,
  Zpub, Upub, Vpub y sus claves privadas) se rechazan con un mensaje claro.
- Validación: Base58Check, 78 bytes, versión conocida, red solicitada, rango de
  la clave privada, clave pública comprimida, coherencia de la profundidad 0 y
  punto de la curva. Los mensajes de error no incluyen la clave.
- Clave privada de profundidad 0: las cinco secciones del reporte, idénticas a
  las derivadas de la seed, y los perfiles opcionales sin `hdseed_wif`.
- Resto de claves: cadenas 0/i y 1/i relativas a la clave, con el tipo que
  declara el prefijo. Con `xpub` o `tpub` se muestran cuatro formatos (P2PKH,
  P2WPKH-P2SH, P2WPKH y P2TR) etiquetados como tipo indeterminado. Una clave
  pública no produce WIF.
- Pruebas: nueve métodos nuevos en la suite legacy BIP32 (37 en total) con
  vectores de SLIP-0132, BIP49 y BIP86, claves malformadas, multifirma, claves
  maestras contrastadas con la derivación desde la seed y valores cruzados con
  Bitcoin Core v32.1.
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`, en
  `EXPECTED_SHA256` de la batería y en su suite:
  `d33bb10fc10aadd7dc93c027b5af05b876edd901b8871d2226578eb9047a4551`
  Hash anterior: `2e91246bfbdfb807f6896d5ee6f6793be2a1e3a33ff9bf12c2657e22360207c8`
- Documentación: README, README de pruebas, `THIRD_PARTY_NOTICES.md` y guía
  Linux. La documentación de uso (menú, CLI y reporte) llega con la 5B-2.

#### Evidencia local

- Suite legacy BIP32: 37 métodos.
- Batería completa: 29 etapas, 511 métodos unittest, inventario del núcleo
  110/110, 54 archivos protegidos conservados y código `0`.
- Corrida `output/bateria_local_2mn_50xp`, en el clon de trabajo y con el entorno virtual
  existente.

### Documentación posterior a la 5A-v — 11 de diciembre de 2026

Cambio exclusivamente documental, sin nueva ejecución de la batería ni cambios
de código, pruebas, dependencias o proveedores. El núcleo conserva el SHA-256
`2e91246bfbdfb807f6896d5ee6f6793be2a1e3a33ff9bf12c2657e22360207c8`.

- `docs/PERFIL_BITCOIN_CORE_LEGACY.md`: registra la comprobación con descriptores
  en Core v25.0.0 (BIP84) y v32.1.0 (BIP44, BIP49, BIP84 y BIP86), con sus
  checksums y límites, y retira la frase que decía que no se había ejecutado.
- Entrada de la etapa 5A: aclara que la parte opcional con Core v32 se ejecutó
  después. No se reescribe el resto de la entrada.
- `README.md`: 29 etapas, comandos de las suites 27, 29 y legacy BIP32, párrafo
  sobre los vectores fijos y la pendiente de vectores independientes.
- `SECURITY.md`: elimina la referencia a incidentes de terceros sin fuente y
  conserva las advertencias sobre reutilización de direcciones y claves
  públicas extendidas.
- `THIRD_PARTY_NOTICES.md` y la guía Linux: fechas de la actualización.

### Etapa 5A-v: vectores oficiales de derivación — 11 de diciembre de 2026

Cambio solo de pruebas y documentación: el núcleo no cambia (SHA-256
`2e91246bfbdfb807f6896d5ee6f6793be2a1e3a33ff9bf12c2657e22360207c8`). No constituye una release formal ni una auditoría
independiente.

#### Cambios

- Seis métodos nuevos en `test/test_legacy_bip32_report.py` (28 en total) con
  vectores fijos:
  - BIP49 en testnet, BIP84 y BIP86 en mainnet: claves de cuenta, direcciones,
    WIF y claves públicas publicados en los propios BIP, incluidas tres
    direcciones Taproot y su clave interna.
  - BIP44, que no publica vectores propios, y direcciones adicionales de BIP49 y
    BIP84: valores de una referencia independiente en Python puro, validada
    contra los vectores anteriores.
  - Semilla ficticia de 32 bytes en testnet: claves de cuenta y direcciones de
    las cuatro familias (recepción 0 a 2 y cambio 0), cruzadas con Bitcoin Core
    v32.1 mediante `deriveaddresses` y con el reporte de la herramienta.
  - Las 100 direcciones de una derivación completa son distintas entre
    familias.
- Documentación: `SECURITY.md`, `ANALISIS_ENTROPIA_BIP39.md`,
  `THIRD_PARTY_NOTICES.md`, `test/README.md` y la guía Linux.

#### Evidencia local

- Suite legacy BIP32: 28 métodos.
- Batería completa: 29 etapas, 502 métodos unittest, inventario del núcleo
  98/98, 54 archivos protegidos conservados y código `0`.
- Corrida `output/bateria_local_8ownnkdj`, en el clon de trabajo y con el entorno virtual
  existente.
- Cruce con Bitcoin Core v25.0.0 y v32.1.0 en regtest (10 y 11 de diciembre de
  2026): checksums y direcciones de BIP44, BIP49, BIP84 y BIP86 coinciden;
  v25.0.0 cubrió BIP84 y el perfil legacy.

### Etapa 5A: perfil opcional de Bitcoin Core (billetera HD no descriptor) — 5 de diciembre de 2026

Cambio funcional del núcleo, opcional: sin la bandera, el reporte no cambia. No
constituye una release formal ni una auditoría independiente.

#### Cambios

- Nueva bandera `--bitcoin-core-legacy`: añade el perfil `BITCOIN_CORE_LEGACY`
  con el keypath fijo de las billeteras HD no descriptor de Bitcoin Core,
  `m/0'/0'/k'` (recepción) y `m/0'/1'/k'` (cambio), todos endurecidos. Diez
  direcciones por cadena, con P2PKH, P2SH-P2WPKH y P2WPKH, WIF y clave pública.
- El perfil se guarda en `optional_profiles`; las cinco secciones y el
  contenedor no cambian. El inspector y el verificador no lo comprueban, pero
  tampoco rechazan reportes que lo incluyan.
- `BIP32_LEGACY` (`m/0'/c/i`) no es el perfil de Core; la documentación lo
  distingue. Los descriptores de Core (`m/44'`, `49'`, `84'`, `86'`) ya estaban
  cubiertos por las secciones BIP44, BIP49, BIP84 y BIP86.
- Con una seed de 32 bytes (entrada BIP32 directa) el reporte privado incluye
  el WIF para `sethdseed`; con otras longitudes no se genera y el perfil lo
  advierte.
- Seis funciones nuevas: `bitcoin_core_hdseed_wif`,
  `derive_addresses_bitcoin_core_legacy`, `derive_optional_profiles`,
  `_requested_profiles`, `optional_profile_summary_lines` y
  `optional_profile_report_lines`. No se retira ninguna.
- Pruebas: nueve métodos nuevos en `test/test_legacy_bip32_report.py`
  (22 en total), con vectores fijos de una referencia independiente
  en Python puro, codificaciones, WIF de `sethdseed`, entradas inválidas,
  integración con el contexto y el inspector, vistas y ayuda de la CLI.
- Documentación: `docs/PERFIL_BITCOIN_CORE_LEGACY.md` (rutas de Core, uso,
  límites y prueba cruzada), `SECURITY.md`, README y guía Linux.
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`,
  en `EXPECTED_SHA256` de la batería y en su suite:

```text
2e91246bfbdfb807f6896d5ee6f6793be2a1e3a33ff9bf12c2657e22360207c8
```

  Hash anterior: `56f3ad3ce9f571861fc4bf1ad362b7770cfb8081930a464a751c93d569c1d97b`.

#### Evidencia local

- Suite legacy BIP32: 22 métodos.
- Batería completa: 29 etapas, 496 métodos unittest, inventario del núcleo
  98/98, 54 archivos protegidos conservados y código `0`.
- Corrida `output/bateria_local_x6sut7k7`, en el clon de trabajo y con el entorno virtual
  existente.
- Prueba cruzada con Bitcoin Core v25.0.0 (regtest, billetera no descriptor,
  10 de diciembre de 2026): con la seed ficticia `000102…1f` coinciden
  `hdkeypath`, `pubkey` y direcciones de recepción 0 a 2 (P2PKH, P2SH-P2WPKH
  y P2WPKH, esta última salvo el prefijo `bcrt`), la dirección de cambio 0 y
  el WIF de la clave 0. La parte opcional con Core v32 no se ejecutó entonces; se ejecutó el 11 de diciembre de 2026 (etapa 5A-v).
  Procedimiento en `docs/PERFIL_BITCOIN_CORE_LEGACY.md`.

### Dependencias y comprobaciones automáticas — 5 de diciembre de 2026

El núcleo no cambia (SHA-256 `56f3ad3ce9f571861fc4bf1ad362b7770cfb8081930a464a751c93d569c1d97b`).
No constituye una release formal ni una auditoría independiente.

#### Cambios

- `cryptography` pasa de 44.0.3 a 50.0.0 (#49, propuesta de Dependabot). La
  versión 50.0.0 corrige CVE-2026-69247 (descifrado PKCS#7), una API que el
  núcleo no utiliza: solo emplea `AESGCM` e `InvalidTag`. `mnemonic` 0.21 y
  `bip-utils` 2.9.3 no cambian.
- Flujo `checks` de GitHub Actions (#50): comprueba el hash del núcleo,
  `py_compile`, los vectores BIP39 y tres suites que no requieren Java ni Node.
- El #49 se fusionó antes de existir el flujo y antes de la batería local; la
  verificación se hizo después, sobre `main`. Las descripciones de #49 y #50
  quedaron intercambiadas en sus mensajes de commit; este registro es la
  referencia.

#### Evidencia local

- Venv nuevo con `pip check` correcto y `cryptography` 50.0.0.
- Batería `output/bateria_local_ul68f6he`: 29 etapas, 487 métodos
  unittest, inventario 92/92, 54 archivos protegidos conservados y código `0`.
- Un reporte cifrado creado con 44.0.3 se autenticó y verificó con 50.0.0
  mediante la opción 1 del inspector. No se probó el sentido inverso.

### Etapa 4A-c: menús con plazo y correcciones documentales — 4 de diciembre de 2026

Cambio funcional del núcleo sobre la etapa 4A-b. No constituye una release
formal ni una auditoría independiente.

#### Cambios

- Los menús ENTRADA, Longitud y Red y la selección de la última palabra pasan
  de `input()` a `timed_input()`, con el plazo de 360 segundos de los demás
  menús. Al agotarse, la operación se cancela sin exportar. Exigen una terminal
  real; con la entrada cerrada (EOF), la selección de la última palabra
  conserva su mensaje actual.
- La utilidad de vista temporal de un valor sensible oculta la pantalla al
  agotarse el plazo, en lugar de esperar sin límite. El flujo principal no la
  utiliza hoy.
- La entrada visible de texto (`get_visible_input_with_acknowledgement`) sigue
  usando `input()` sin plazo y queda documentada como la única excepción; el
  flujo principal tampoco la utiliza.
- El encabezado de la passphrase generada pasa a «una sola vez (salvo error)»
  y avisa de las dos vistas adicionales. README y `SECURITY.md` recogen el
  mismo texto.
- Documentación: fechas de la etapa 4A-b y de la nota de la guía Linux
  corregidas a 4 de diciembre, «log2 de 5×lotes», lista completa de menús en
  `SECURITY.md` con la advertencia de que el tope de lotes no impide reiniciar
  el programa, y redacción de la corrida `vflyg_b7` de la etapa 4A y de su
  registro de resultados (clon de trabajo y entorno virtual existente).
- Pruebas: seis métodos nuevos en `test/test_passphrase_generada.py` (46 en
  total): menús con plazo, tiempo agotado en cada menú, última palabra, vista
  temporal, encabezado y comprobación estática de que solo la entrada visible
  usa `input()`. En la suite integral, `test_08`, `test_09`, `test_17`,
  `test_37`, `test_38` y `test_39` simulan `timed_input` en lugar de `input`.
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`,
  en `EXPECTED_SHA256` de la batería y en su suite:

```text
56f3ad3ce9f571861fc4bf1ad362b7770cfb8081930a464a751c93d569c1d97b
```

  Hash anterior: `c370d13ed9f3c503980e105e999d8f3fda9907243ae1109a415071f965fb0bb1`.

#### Evidencia local

- Suite de passphrase generada: 46 métodos.
- Batería completa: 29 etapas, 487 métodos unittest, inventario del núcleo 92/92,
  54 archivos protegidos conservados y código `0`.
- Corrida `output/bateria_local_ynrnrv3m`, en el clon de trabajo y con el entorno virtual
  existente.
- Pruebas manuales de terminal (M10 a M13): `test/RESULTADOS_MENUS_PLAZO_2026-12-04.md`.

### Etapa 4A-b: lotes de candidatos y documentación — 4 de diciembre de 2026

Cambio funcional del núcleo sobre la etapa 4A. No constituye una release
formal ni una auditoría independiente.

#### Cambios

- La estimación de entropía de la passphrase generada contaba un solo lote de
  cinco candidatos, pero `[N]` permitía pedir lotes sin límite. Ahora se
  admiten hasta tres lotes, se muestra «Lote k de 3» y, al llegar al límite,
  la opción `[N]` deja de ofrecerse.
- El mínimo de entropía descuenta, como cota superior, la pérdida por elegir
  entre lo visto: log2 de 5×lotes en elección manual (3, 4 y 4 bits con
  uno, dos y tres lotes) y log2 de los lotes en sorteo (0, 1 y 2 bits). El
  reporte registra `batches_shown`, el total de candidatos vistos y el mínimo.
- `passphrase_generation` pasa a la versión 2. Función nueva:
  `passphrase_entropy_loss_bits`. El aviso del reporte, la línea del reporte
  privado y la nota de auditoría mencionan los lotes.
- La suite `test/test_passphrase_generada.py` pasa de 34 a 40 métodos: cota
  por lotes, lotes inválidos, flujo de tres lotes, límite, sorteo tras dos
  lotes y aviso del reporte.
- Documentación: README (estimación por lotes), guía Linux (fecha de la nota,
  hash vigente y 40 métodos) y `SECURITY.md` (sección nueva sobre la
  passphrase generada, sus límites y los menús que aún no tienen plazo).
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`,
  en `EXPECTED_SHA256` de la batería y en su suite:

```text
c370d13ed9f3c503980e105e999d8f3fda9907243ae1109a415071f965fb0bb1
```

  Hash anterior: `4fb8d071e5892e4035f23c3cfbc00991dcc4bb426dbe8dbeb471cd19b64d3db8`.

#### Evidencia local

- Suite de passphrase generada: 40 métodos.
- Batería completa: 29 etapas, 481 métodos unittest, inventario del núcleo 92/92,
  54 archivos protegidos conservados y código `0`.
- Corrida `output/bateria_local_e2po2nq0`, en el clon de trabajo y con el entorno virtual
  existente.
- Pruebas manuales de terminal M1 a M9; detalle y límites en
  [Resultados de los lotes de la passphrase generada](test/RESULTADOS_PASSPHRASE_LOTES_2026-12-04.md).

### Etapa 4A: passphrase generada en el modo interactivo — 1 de diciembre de 2026

Cambio funcional del núcleo. No constituye una release formal ni una auditoría
independiente.

#### Cambios

- El modo interactivo ofrece un menú temporizado de passphrase: ingresar una
  propia (flujo anterior, sin cambios), generar una aleatoria o no usar ninguna.
- La generación usa solo la lista BIP39 en inglés ya embebida, con espacios
  entre palabras, de 6, 8, 10 o 12 palabras (66, 88, 110 o 132 bits) y cinco
  candidatos por generación. Los índices se obtienen de `os.urandom` por
  muestreo con rechazo, sin usar el modo redundante de entropía.
- El candidato se elige por número o por sorteo entre los cinco. Una elección
  manual puede reducir la estimación hasta unos 3 bits; el reporte lo registra.
- La passphrase se muestra una sola vez, con advertencia de pérdida de fondos,
  y se exige reescribirla dos veces sin eco antes de continuar. Tras una
  discrepancia se permiten hasta dos vistas adicionales o cancelar.
- La passphrase no se guarda en ningún formato del reporte. Se registran solo
  metadatos no secretos (`passphrase_generation`), un aviso y, con
  `--audit-passphrase`, su clasificación y entropía estimada.
- Nueva suite `test/test_passphrase_generada.py`, registrada como etapa 29.
- La suite integral adapta `test_09_interactive_menu_and_network` al nuevo menú:
  simula la elección «ingresar una propia» y comprueba que no se registra
  generación; el resto de la prueba no cambia.
- Documentación: README (flujo interactivo y menú guiado), README de pruebas
  (etapa 29) y guía Linux (29 etapas, 34 métodos nuevos y hash anterior).
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`,
  en `EXPECTED_SHA256` de la batería y en su suite:

```text
4fb8d071e5892e4035f23c3cfbc00991dcc4bb426dbe8dbeb471cd19b64d3db8
```

  Hash anterior: `1590598a673144d59f6f9bf1c180d4f9ae31d1d46dc193809281779a1f81a9a8`.

#### Evidencia local

- Suite nueva: 34 métodos. Suite integral adaptada: 39 métodos. Suite del
  ejecutor: 33 métodos.
- Batería completa: 29 etapas, 475 métodos unittest, inventario del núcleo 91/91,
  54 archivos protegidos conservados y código `0`.
- Corrida `output/bateria_local_vflyg_b7`, en el clon de trabajo y con el entorno
  virtual existente.
- Pruebas manuales de terminal M1 a M7 satisfactorias; detalle en
  [Resultados de la passphrase generada](test/RESULTADOS_PASSPHRASE_2026-12-01.md).

### Verificación de primer uso, `-proc:none` y batería de 28 etapas — 30 de noviembre de 2026

Revisión posterior a la publicación del 21 de noviembre. No constituye una
release formal ni una auditoría independiente.

#### Cambios

- Compilación Java con `-proc:none` en el asistente `--compilar`, en el comando
  manual de la guía y en las pruebas del asistente, que siguen en 22 métodos.
  El núcleo no cambia en este punto.
- Aviso de contraseña corta: un `ValueError` del lector temporizado cancela con
  código 1 y un mensaje fijo, sin repetir la entrada. Prueba nueva; la suite UX
  pasa de 21 a 22 métodos.
- Batería de 26 a 28 etapas: se registran `27_lectura_temporizada` y
  `28_preparar_runtimes`.
- Nuevo SHA-256 del núcleo, actualizado en `bip39_seed_report.py.sha256`,
  en `EXPECTED_SHA256` de la batería y en su suite:

```text
1590598a673144d59f6f9bf1c180d4f9ae31d1d46dc193809281779a1f81a9a8
```

  Hash anterior: `32de984e3a7d88749c2d6f12b3ad7956a4555a5f22b0381e006c78518634d2e2`.
- Guía Linux: orden de preparación de Java (instalar, compilar y volver a
  ejecutar `preparar_runtimes_entropy.py` hasta `LISTO`), advertencia sobre
  copiar completo el bloque de compilación y nota sobre clon y ZIP.

#### Evidencia local

- Descarga de GitHub comparada con el commit remoto: 75 de 75 archivos idénticos.
- Batería completa con los dos cambios: 28 etapas, 441 métodos unittest,
  inventario del núcleo 80/80, 53 archivos protegidos conservados y código `0`.
- Verificación de primer uso sobre un clon y sobre un ZIP de `main`.

Detalle y límites:
[Verificación del 30 de noviembre de 2026](test/RESULTADOS_VERIFICACION_2026-11-30.md).

La verificación se hizo en el mismo equipo y con un entorno virtual existente.
No acredita una instalación desde cero, otra distribución, Windows ni macOS.

### Runtimes y perfiles GNOME — 23 de noviembre de 2026

- Registro separado de las versiones de runtimes observadas
  el 23 de noviembre, sin sustituir inventarios históricos.
- Consultas de solo lectura para comprobar los perfiles
  de GNOME Terminal antes de preparar la opción 2 del inspector.
- Enlace desde el README al inventario actualizado.
- Cambio exclusivamente documental, sin nueva ejecución de
  la batería ni cambios de código, dependencias o proveedores.

La actualización de los tres documentos se publicó mediante
la solicitud #36. La revisión posterior de la solicitud #37
no encontró archivos modificados adicionales.

La revisión posterior identificó mejoras de trazabilidad y de orden
de las instrucciones. Este ajuste añade la entrada al registro de
cambios y aclara que deben consultarse los perfiles existentes
antes de crear uno nuevo.

No constituye una release formal ni una instalación completa
de runtimes desde cero acreditada por este laboratorio.


### BIP32, inspector y cierre Linux — publicación del 21 de noviembre de 2026

Integración en la rama principal mediante los pull requests #30, #31
y #32. Revisión de cierre de la publicación:
`f7cfb7578773399d212c28004d550a16874c2219`.
No constituye una release formal.

#### Funcionalidad y pruebas

- Incorporación de recepción y cambio, con diez direcciones por cadena
  en las cinco secciones de derivación del reporte privado.
- Incorporación de la sección legacy BIP32 basada en `m/0'`.
- Claves extendidas privadas y públicas de raíz y cuenta legacy
  en el reporte privado.
- Entrada directa de seed BIP32 hexadecimal, sin mnemonic
  ni passphrase BIP39.
- Ampliación del inspector a cinco opciones, incluido el visor
  integrado y la apertura externa con advertencia de copia temporal
  sin cifrar.
- Refuerzo de las pruebas de errores y limpieza del editor externo.
- Batería ampliada a 26 etapas, incluida la suite legacy BIP32.

#### Evidencia local anterior a la publicación

La corrida Linux `output/bateria_local_i4b0m0bz` registró 413 métodos
unittest, inventario del núcleo 80/80, 50 archivos protegidos conservados
y código final `0`. La suite del inspector registró 66 métodos.

SHA-256 del núcleo ensayado:

`b31741cc898b86394c2e103effe25db14bff4f54361f31928e19387688283fcd`

Los manuales y la conservación adicional de las clases Java se
registran separadamente. La publicación no acredita por sí sola
una repetición de la batería sobre una descarga de GitHub.

Detalle:
[Cierre local del 19 de noviembre de 2026](docs/CIERRE_LOCAL_2026-11-19.md).

Se conservan las corridas históricas de 411 y 412 métodos.
No se acredita soporte nuevo para Windows ni macOS; los resultados
Windows 10 siguen perteneciendo a su revisión histórica.

### Enlaces y precisión documental — 21 de noviembre de 2026

- Distinción entre las 26 etapas de la configuración publicada
  y las 25 etapas de la integración histórica de noviembre 10.
- Enlaces al cierre de 413 métodos desde el README, la guía Linux
  y el README de pruebas.
- Sin cambios de código, pruebas, proveedores o checksums.
- Sin modificación retrospectiva de evidencias o manifiestos.

### Revisión documental local — 11 de noviembre de 2026

- Actualización de los análisis de compatibilidad y entropy para incorporar
  la preparación y comprobación de otra copia, sin reinterpretar los
  resultados históricos.
- Distinción entre el entorno original con pip 26.3 y el venv nuevo
  con pip 22.0.2.
- Separación entre inventario de runtimes, reinstalación de paquetes Python
  y recompilación Java; no se declara instalación completa desde cero.
- Conservación por separado de las baterías automáticas, los seis ensayos
  manuales originales y los tres casos manuales posteriores.
- Actualización de exclusiones locales para compilación, dependencias,
  respaldos, evidencia y auxiliares de preparación de la publicación.
- Alineación del cierre del análisis de entropy con la advertencia editorial:
  el proyecto permanece educativo y no ha sido auditado de forma independiente
  para custodia o producción. La decisión de uso corresponde al usuario.
  Los resultados y pruebas no se presentan como certificación de seguridad
  para custodiar fondos.

Estos cambios documentales y de exclusiones no modifican el núcleo
ni convierten las pruebas locales en una release o auditoría independiente.

### Inventario de runtimes y comprobación de otra copia — 10 de noviembre de 2026

Estado: ensayos locales posteriores a la integración, con el mismo núcleo
b29675e5d91f52fd6c109a777b820945c01c12ef88e6f9926f61cc6e204e20d6.
Sin atribuir commit remoto ni release.

#### Inventario posterior

- Registro separado de Python 3.10.12, OpenJDK 11.0.33, javac 11.0.33
  y Node v24.22.2, con consultas terminadas en código 0.
- Identificación de ejecutables, configuración y clase Java existente.
- Conservación de los hashes de seis fuentes y configuraciones
  respecto del manifiesto de la batería original.
- El inventario no instala runtimes ni recompila la clase existente.
- Los datos posteriores no se incorporan retrospectivamente al
  entorno.json ni al manifiesto de la batería original.

Detalle:
[Inventario de runtimes Linux](docs/RUNTIMES_ENTROPY_LINUX_2026-11-10.md).

#### Preparación de otra copia

- 64 archivos seleccionados copiados y verificados en un laboratorio
  separado del proyecto de referencia.
- Venv nuevo e instalación de dependencias desde requirements.txt,
  con pip check e importaciones principales satisfactorios.
- CPython 3.10.12; mnemonic 0.21; bip-utils 2.9.3; cryptography 44.0.3.
- pip 22.0.2 en la copia, frente a pip 26.3 en la batería original.
- Recompilación de las dos fuentes Java para el classpath de la copia,
  con código 0 y hashes de clases registrados antes de la batería.
- Reutilización de los runtimes base existentes del mismo equipo.
- Sin identidad binaria entre la clase Java histórica y la recompilada;
  no se atribuye una causa concreta ni se declara compilación reproducible.
- Las clases compiladas no forman parte del manifiesto de 49 archivos.

#### Evidencia automática

- Suite individual del ejecutor: 33 métodos satisfactorios y código 0.
- Batería proyecto/output/bateria_local_zelv2gy3:
  25 etapas, 362 métodos unittest, inventario 73/73 y código 0.
- Cero fallos, errores, omisiones, fallos esperados, éxitos inesperados
  o errores de registro; ninguna etapa incompleta.
- Conservación de los 49 nombres y hashes del manifiesto.
- Antes de los manuales: 71 archivos registrados del origen sin cambios
  y ninguna ausencia; no se declara comprobación posterior a esos manuales.
- Los conteos de 64 archivos copiados, 49 entradas protegidas y
  71 archivos del origen corresponden a conjuntos distintos.
- Los 33 métodos individuales no se suman otra vez a 362.
  La repetición de la batería no representa 724 métodos distintos.

#### Evidencia manual separada

- Redundante, 12 palabras, testnet: cuatro proveedores aceptados y utilizados;
  generación y verificador con código 0.
- Current explícito, 12 palabras, testnet: solo python_os y los otros tres
  proveedores no intentados; creación y verificación satisfactorias por
  mensajes, sin códigos separados capturados para ambas invocaciones.
- Interactivo, 24 palabras, testnet y passphrase BIP39 vacía:
  cuatro proveedores utilizados, verificación satisfactoria e inspector
  terminado con código 0.
- El mantenedor confirmó que la ventana temporal se abrió, mostró
  el reporte y se cerró al pulsar Enter.
- No se declara repetición de todos los casos del menú, timeout
  o cancelación, ni borrado seguro.
- Los tres casos nuevos no sustituyen los seis manuales anteriores
  ni reescriben manual_terminal_tests del resumen automático.

Detalle:
[Resultados de preparación de otra copia](test/RESULTADOS_COPIA_ENTROPY_2026-11-10.md).

La comprobación corresponde a otra copia en el mismo equipo, con paquetes
Python instalados de nuevo y Java recompilado sobre runtimes existentes.
No acredita instalación completa desde cero, recuperación offline de
un reporte antiguo en otro equipo ni soporte nuevo Windows/macOS.
Tampoco prueba independencia de fuentes, imprevisibilidad ni verificación
independiente de todas las derivaciones.

### Integración entropy CLI y manifiesto JavaScript — 10 de noviembre de 2026

Estado de la integración original: revisión local ensayada; sin atribuir
commit remoto ni release. Esta entrada no documenta una instalación limpia;
el inventario y la preparación posterior de otra copia se registran por separado.

#### Generación e interfaz

- Generación nueva con `--entropy-mode redundant` predeterminado, experimental.
- Proveedores: `python_os`, `java_secure_random`, `javascript_webcrypto`
  y `python_secrets`, sujetos a la política de selección.
- `--entropy-mode current` explícito conserva `os.urandom()` y no intenta
  los otros proveedores.
- `--entropy-timeout`: positivo y finito, 10 segundos por proveedor por defecto;
  no es un plazo global.
- Registro de modos, método, versiones y estados en `entropy_generation`;
  descripción en TXT y avisos dentro del reporte privado.
- La importación de material y la búsqueda de última palabra no se mezclan
  con generación nueva por estas opciones.
- Se conservan conversiones BIP39, seed, derivaciones, perfil scrypt,
  AES-GCM y publicación sin reemplazo; la integración sí modifica el núcleo
  respecto del hito histórico de noviembre 5.

SHA-256 del núcleo local ensayado:

```text
b29675e5d91f52fd6c109a777b820945c01c12ef88e6f9926f61cc6e204e20d6
```

#### Batería y corrección posterior

- Se mantienen las diez etapas anteriores y se añaden quince suites entropy.
- Validación de configuración e inventario; fuentes y archivos obligatorios
  protegidos, incluidos ejecutor, su suite y README de pruebas.
- Fuentes `.py`, `.java`, `.js`, `.cjs` y `.mjs`; exclusiones documentadas.
- Los auxiliares `node_entropy_probe.cjs` y `webcrypto_provider.cjs` pasan
  a ser obligatorios. También se descubre `test/js/test_webcrypto_provider.cjs`.
- La suite del ejecutor pasa de 20 a 31 y luego a 33 métodos.
- Batería previa `bateria_local_082q7ze7`: 25 etapas, 360 métodos, 46 archivos.
- Batería corregida `bateria_local_8jy797o3`: 25 etapas, 362 métodos,
  inventario 73/73, 49 archivos y conjunto conservados, código 0.
- Cero fallos, errores, omisiones, fallos esperados, éxitos inesperados
  o registros rechazados en la batería corregida.

#### Entorno y alcance

Linux Mint 21.3, x86_64, kernel 5.15.0-203-generic; CPython 3.10.12;
mnemonic 0.21, bip-utils 2.9.3, cryptography 44.0.3 y pip 26.3.
Datos del `entorno.json` de la batería corregida. No registra versiones
ni hashes completos de Java/Node; no se deducen del nombre de una carpeta.

Seis ensayos manuales originales comunicados y consolidados por separado;
no se reescribe `manual_terminal_tests`. La incidencia inicial TXT
correspondió al verificador auxiliar y la repetición utilizó el mismo reporte.
Estos seis ensayos no acreditan una repetición del menú GNOME.
La comprobación visual posterior de la ventana se registra en el ensayo
de otra copia; no se declara soporte nuevo Windows/macOS.

Detalle: [Resultados de integración entropy CLI](test/RESULTADOS_ENTROPY_CLI_2026-11-10.md).

El combinador sigue siendo experimental, sin auditoría independiente.
Las interfaces pueden compartir fuentes; metadatos y suites no certifican
independencia, imprevisibilidad ni todas las derivaciones. Los historiales
siguientes conservan sus identidades y conteos.

### Endurecimiento del inspector y del ejecutor — 5 de noviembre de 2026

#### Inspector

- Rechazo de claves JSON duplicadas en raíz y objetos anidados.
- Rechazo de NaN e infinitos en el contenido JSON interno.
- Tipos exactos para bits e índices, excluyendo booleanos y flotantes.
- Validación de objetos, listas, rutas y direcciones como texto no vacío.
- Conservación de extensiones legítimas del reporte.
- Ampliación de la suite de 32 a 42 métodos sin retirar los anteriores.
- Conservación del menú, timeout y política de revelación.

#### Ejecutor

- Registro del worker obligatorio, acotado y validado estrictamente.
- Correspondencia entre código registrado y código del proceso.
- Evaluación de fallos, errores y éxitos inesperados unittest.
- Detección de suites vacías, omisiones y fallos esperados.
- Distinción de etapas que no utilizan unittest.
- Normalización de códigos de salida booleanos a enteros.
- Nueva suite de 20 métodos e incorporación de la décima etapa.
- Manifiesto ampliado de 13 a 14 archivos protegidos.

#### Evidencia automática

- Dos ejecuciones individuales del inspector con 42 métodos OK.
- Dos baterías de diez etapas satisfactorias.
- Inventario del núcleo 70/70 y archivos protegidos sin cambios.
- Código final 0 en ambas baterías.
- Python 3.10.12 y pip check satisfactorio en el venv comunicado.

#### Evidencia manual separada

- Intento inicial del auxiliar con ruta inexistente: FileNotFoundError.
- Repetición sobre un export JSON testnet existente: autenticación,
  BIP39, seed y estructura satisfactorias, sin imprimir secretos.
- Código de salida de la repetición: 0.
- No se declara una repetición completa de los nueve casos del menú
  registrados el 4 de noviembre.

Detalle:
[test/RESULTADOS_ENDURECIMIENTO_2026-11-05.md](test/RESULTADOS_ENDURECIMIENTO_2026-11-05.md).

El núcleo, su checksum, generación, derivaciones, KDF, cifrado y escritura
se conservan. La documentación se actualiza sin reinterpretar los
resultados históricos.

SHA-256 del núcleo:

```text
b09fcc4f292283b8d5e6f4470dc3858a079b209b1c3ccb579be27cdec51b5174
```

No constituye una release formal ni una auditoría independiente.

### Inspector de reportes y finalización del menú — noviembre de 2026

#### Funcionalidad

- Incorporación de inspeccionar_reporte_cifrado.py como auxiliar distribuido.
- Sustitución del pie de dos comandos por un único comando de inspección.
- Comando construido con el intérprete de ejecución y las rutas resueltas
  del inspector y del reporte final, sin contraseñas en argv.
- Menú para verificar sin imprimir, revisar en ventana temporal
  o revelar en la terminal actual con confirmación.
- Validación del perfil GNOME BIP39-revision antes de abrir el visor.
- Escape de caracteres de control al presentar contenido.
- Selección temporizada de 360 segundos.
- Finalización del inspector después de completar la opción 2 o la 3.
- Retorno al menú tras revelación rechazada, errores de autenticación
  o revisión de ventana no completada, sin revelación automática alternativa.
- Conservación del contenedor versión 1, perfil scrypt, AES-256-GCM,
  generación, derivaciones y escritura.

#### Advertencias editoriales

- Revisión intencional de la advertencia general de uso del programa.
- Se conserva su carácter educativo y experimental y la ausencia
  de auditoría independiente para producción.
- La decisión de uso corresponde al usuario; no se presenta el proyecto
  como certificado para custodiar fondos.
- Se conservan las advertencias técnicas y el uso de datos ficticios
  en las pruebas.

#### Evidencia automática comunicada el 4 de noviembre de 2026

- Suite del inspector: 32 métodos satisfactorios; código 0.
- Batería local: nueve etapas OK, sin omisiones informadas.
- Inventario del núcleo: 70/70 entradas alcanzadas.
- Trece archivos protegidos sin cambios durante la batería.
- Ejecución posterior al parche: bateria_local_zikvxpur.
- Entorno automático: .venv-verificacion.

#### Evidencia manual comunicada por separado

- Nueve casos del menú satisfactorios.
- Cierre visual de la ventana con Enter confirmado por el mantenedor.
- Plazo de 360 segundos confirmado manualmente.
- Finalización directa después de las opciones 2 y 3 completadas.
- Errores y rechazos sin revelación automática.
- Q con código 0; timeout y Ctrl+C con código 1.
- Entorno manual observado: /usr/bin/python3 en Linux.

Detalle:
[test/RESULTADOS_INSPECTOR_2026-11-04.md](test/RESULTADOS_INSPECTOR_2026-11-04.md).

SHA-256 del núcleo correspondiente:

```text
b09fcc4f292283b8d5e6f4470dc3858a079b209b1c3ccb579be27cdec51b5174
```

El parche final de timeout modifica únicamente el inspector y su suite.
La actualización completa también incluye el pie del núcleo, su checksum,
la adaptación de la suite UX y la novena etapa de la batería.

No constituye una release formal ni una auditoría. Los resultados
históricos de otras versiones se conservan sin reinterpretarlos.

### UX compacta y batería Linux — ensayos del 31 de octubre y 2 de noviembre de 2026

- Vista compacta por defecto sin secretos, estadísticas extensas ni GAP limit.
- --show-all conserva la primera dirección de cada familia y revela
  los secretos de esa vista, sin convertirse en un volcado JSON completo.
- Verificación de lista embebida y efectiva conservada; solo se reducen
  mensajes de éxito. Errores y decisiones operativas permanecen visibles.
- Incorporación de report_notices al contexto privado normal, con avisos
  generales, de entrada y privacidad. Se mantiene el contenedor versión 1,
  su perfil scrypt y AES-256-GCM.
- TXT conserva su contenido anterior y añade avisos; JSON conserva campos.
- Pie posterior a la publicación con la ruta final y comandos escapados.
  No incluye contraseñas ni la passphrase BIP39 privada en argv.
- Suite UX de 18 métodos, suite complementaria de 28 y ejecutor local
  secuencial con inventario y control de hashes.
- Dos baterías Linux satisfactorias: ocho etapas, sin omisiones,
  70/70 entradas alcanzadas y 11 archivos protegidos sin cambios.
- Se conservan las 65 funciones anteriores y se añaden cuatro helpers.
  Generación, derivaciones, KDF, cifrado, descifrado y escritura se mantienen.
- Alcance activo Linux. Windows y macOS quedan diferidos, no aprobados
  para esta versión y sin bloquear el hito Linux.

SHA-256 del script ensayado:

```text
1f92a16c69c1566b9e228a9d7ca1d9cc3b066cad01ce0bc76be05b0fee88816f
```

El inventario alcanzado no equivale a todas las ramas o a una auditoría.
Los ensayos manuales y resultados históricos se conservan por separado.
La publicación en main no constituye una release formal.

### Captura de salida de la suite de regresión — 24 de octubre de 2026

- Corrección de test_05_mismatches_do_not_print_success:
  captura directamente stdout al ejecutar el runner.
- Eliminación de la llamada a execute() dentro de esa prueba,
  evitando que su captura interior deje sin contenido el buffer
  comprobado por la aserción exterior.
- Conservación de los tres subcasos de discrepancia:
  mnemonic, seed y round-trip.
- Incorporación de test_09_detects_success_printed_before_failure:
  comprueba que la prueba 05 detecta un runner ficticio que imprime
  éxito antes de lanzar AssertionError.
- La prueba de mutación recoge los tres fallos deliberados en un
  TestResult independiente, sin modificar el runner real.
- Ensayo local Linux con Python 3.10.12: sintaxis correcta y nueve
  métodos satisfactorios en 0,570 segundos, con código de salida 0.
- Vectores BIP39 distribuidos: 24 casos correctos y código de salida 0.
- Actualización de la descripción actual de la suite a nueve métodos.
- Conservación del registro histórico de ocho métodos del 23 de octubre.
- Sin cambios en bip39_seed_report.py, su checksum ni test/vectors.json.

La corrección fortalece una comprobación del test. No corresponde
a un cambio de lógica del script ni a una reducción de las expectativas
para aceptar un comportamiento incorrecto.

No se atribuye a este ensayo una nueva ejecución de las demás suites
ni una comprobación Windows.

### Runner BIP39 y recuperación: ensayo Linux — 23 de octubre de 2026

- Rechazo de suites vacías y de raíces o bloques de vectores con tipos
  incorrectos.
- Exigencia del bloque english cuando la raíz del archivo es un objeto;
  se conserva la aceptación de listas directas de vectores ingleses.
- Eliminación de la selección automática del primer bloque de idioma.
- Validación de toda la estructura antes de ejecutar las conversiones:
  vectores de tres o cuatro campos, textos no vacíos, entropy hexadecimal
  de longitud BIP39 y seed esperada de 64 bytes.
- Comparación de entropy y seed como bytes, admitiendo hexadecimal
  en mayúsculas o minúsculas.
- Manejo de errores de lectura, UTF-8 y JSON mediante errores controlados.
- Salida CLI por stderr y código 1 ante errores previstos de la suite
  o discrepancias en los resultados.
- Mensaje de éxito basado en los casos realmente completados.
- Aclaración en find_last_word(): los valores posibles del checksum
  no representan la cantidad de palabras candidatas.
- Conservación del algoritmo de búsqueda y del flujo de selección
  de candidatos.
- Incorporación de test/test_regresion_vectores_ultima_palabra.py:
  ocho métodos con subcasos y datos ficticios o públicos.
- Ensayo local Linux con Python 3.10.12: sintaxis correcta, 24 vectores
  BIP39, ocho métodos nuevos, 12 comprobaciones de cifrado, pruebas
  de entrada segura, 18 métodos del contenedor y 15 de escritura
  satisfactorios.
- Rechazo de una suite vacía desde la CLI con el mensaje previsto
  y código de salida 1.
- Sin cambios en generación, derivaciones, cifrado, contenedor o escritura.

SHA-256 del script correspondiente al ensayo:

```text
a0239df849b808f32ee097af7dc1052d3c899e1ceb8f27357b9c323795411538
```

El cuarto campo de los vectores se admite como texto no vacío, pero no
se verifica como clave extendida BIP32. Los resultados de esta versión
no se extrapolan a Windows ni a otros entornos.

### Resultados Windows — comunicados el 22 de octubre de 2026

- Ensayo en Windows 10 Home x64, versión 10.0.19045, con Python 3.10.11.
- Instalación satisfactoria de las dependencias directas fijadas y
  pip check sin requisitos rotos.
- Vectores BIP39, cifrado, entrada segura y contenedor satisfactorios.
- Suite de escritura: 10 métodos aprobados y 5 omitidos.
- Omisiones: dos métodos POSIX, dos de enlaces simbólicos no disponibles
  y uno multiproceso específico de Linux.
- Batería manual: 17 exportaciones y 14 verificaciones posteriores
  satisfactorias; tres exports adicionales sin verificación visible.
- Preservación del primer export comprobada mediante hash en una
  ejecución sucesiva con nombre repetido.
- Los dos errores de consulta de versiones mediante Python -c se
  atribuyen al comando auxiliar de PowerShell, no al script.
- Evidencia y límites registrados en ANALISIS_COMPATIBILIDAD_SO.md.

### Escritura sin reemplazo — octubre de 2026

- Sustitución de la publicación mediante os.replace() por os.link()
  sobre un temporal completo, sincronizado y situado junto al destino.
- Reintentos secuenciales ante colisiones sin repetir el cifrado.
- Ausencia de alternativa con reemplazo si fallan los enlaces duros.
- write_secure_file() falla si su destino exacto ya existe.
- generate_sequential_path() se conserva como propuesta de nombre,
  no como reserva exclusiva.
- Resolución del padre sin seguir el enlace del nombre final.
- Aplicación de 0o600 mediante fchmod antes de publicar en POSIX,
  propagando sus errores.
- Incorporación de test/test_escritura_report.py con 15 métodos.
- Ensayo Linux comunicado: 15 métodos correctos, sin omisiones,
  con Python 3.10.12.
- Dos exports reales sucesivos autenticados y verificados.

### Auxiliar manual de laboratorio

- Incorporación de test/verificar_export_laboratorio.py.
- Lectura exterior limitada y contraseña de exportación sin eco.
- Comprobaciones JSON de BIP39, seed y estructura de derivaciones.
- Comprobaciones de autenticación, cabecera y red para texto.
- No imprime plaintext ni constituye verificación independiente
  de todas las direcciones.

### Endurecimiento del contenedor cifrado — octubre de 2026

- Rechazo de claves JSON duplicadas, incluidas claves anidadas,
  y de constantes NaN e infinitos.
- Validación de las claves exactas del contenedor versión 1 y de sus
  objetos cipher y kdf.
- Comprobaciones de tipos, algoritmos y perfil scrypt admitido.
- Límites de tamaño para el contenedor, plaintext y datos base64.
- Validación de longitudes de salt, nonce y ciphertext antes de
  ejecutar la KDF.
- Límites equivalentes para la lectura del formato histórico,
  conservando su derivación de contraseña y su alias de compatibilidad.
- Conservación de la versión 1 del formato, el perfil scrypt,
  AES-256-GCM y la construcción de AAD existentes.

### Pruebas del contenedor — 15 de octubre de 2026

- Incorporación de test/test_contenedor_report.py con 18 métodos
  de prueba y múltiples subcasos.
- Comprobaciones de rechazo antes de llamar a la KDF y control positivo
  que confirma su acceso cuando la estructura es admisible.
- Pruebas de fronteras con límites temporales y mocks.
- Round-trip con scrypt real y Unicode.
- Pruebas de compatibilidad histórica y del alias de descifrado.
- Dos ejecuciones satisfactorias comunicadas por el mantenedor en
  Linux con Python 3.10.12; ambas finalizaron con código de salida 0.
- Actualización de test/README.md con ejecución, alcance y limitaciones.

Tras estos cambios permanecen pendientes la durabilidad del directorio,
la lectura limitada desde disco para todos los consumidores, las ACL
de Windows y la cobertura de los casos omitidos en esa plataforma.

La publicación sin reemplazo requiere enlaces duros y una carpeta
de confianza; no protege frente a modificaciones hostiles del padre.

### Organización aplicada en la rama principal

- Movimiento de la suite a test/vectors.json.
- Ruta predeterminada relativa a la ubicación del script.
- Documentación de seguridad y mantenimiento.
- Registro de versiones directas del entorno utilizado para las pruebas.
- Instalación y suites verificadas en el entorno virtual Linux comunicado
  por el mantenedor el 12 de octubre de 2026.
- Plantillas de issues y pull requests.
- Licencia MIT para el código original del proyecto.
- Advertencias y procedimiento de contribuciones en README.
- SECURITY.md y exclusiones locales mediante .gitignore.
- Configuración descriptiva mínima en pyproject.toml.
- Versiones directas declaradas en requirements.txt.
- Inventario inicial y avisos de terceros en THIRD_PARTY_NOTICES.md.

Esta sección no representa una release formal.

## Base de desarrollo revisada — octubre de 2026

- Identidad de aplicación bip39-seed-report.
- Eliminación del filtro de palabras repetidas.
- Sustitución del score por indicadores descriptivos.
- Exportación nueva con scrypt y AES-256-GCM.
- Compatibilidad de descifrado histórico.
- Comprobación de wordlist embebida y efectiva.
- Entrada oculta centralizada, TTY y rechazo de GetPassWarning.
- Confirmación de passphrase NFKD y cancelación inicial.
- Permiso explícito para secretos por CLI.
- Pruebas BIP39, cifrado y entrada segura.
- Documentación de límites y trabajo pendiente.

No constituye una auditoría independiente para producción.
