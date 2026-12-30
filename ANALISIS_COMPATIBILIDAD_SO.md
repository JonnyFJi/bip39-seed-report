# Compatibilidad esperada y comprobaciones por entorno

## Actualización Linux local — 10 de noviembre de 2026

Núcleo ensayado: `b29675e5d91f52fd6c109a777b820945c01c12ef88e6f9926f61cc6e204e20d6`. No se atribuye un commit remoto a este registro.
La evidencia de esta primera ejecución es `output/bateria_local_8jy797o3`
y su `entorno.json`, registrado el 10 de noviembre de 2026 a las
19:11:17 UTC. Los datos de esta subsección corresponden al entorno
original; la preparación posterior de otra copia se registra por separado.

| Campo | Valor observado |
|---|---|
| Sistema | Linux Mint 21.3 Virginia |
| Arquitectura | x86_64 |
| Kernel | 5.15.0-203-generic |
| Intérprete | CPython 3.10.12 |
| Dependencias directas | mnemonic 0.21; bip-utils 2.9.3; cryptography 44.0.3 |
| pip | 26.3 |
| Entorno indicado en los comandos | `.venv-regresion-entropy-cli` |
| Batería | 25 etapas, 362 métodos unittest, código 0 |
| Inventario y manifiesto | 73/73; 49 archivos y conjunto conservados |

El `entorno.json` de esta batería no registra versiones ni hashes de
Java/Node. El inventario posterior de runtimes, documentado más abajo,
aporta referencias separadas; no se deducen del nombre de las carpetas
ni se incorporan retrospectivamente a ese JSON. Instalar solo
`requirements.txt` no prepara todos los proveedores del modo redundante.

La CLI utiliza generación redundante experimental por defecto y `current`
explícito mediante `os.urandom()`. Python, Java y Node pueden tener rutas
fijadas en módulos de configuración: `PATH` y `JAVA_HOME` no demuestran
por sí solos qué ejecutable se utiliza. Node se configura en una carpeta
aislada de usuario; esto no equivale a un sandbox.

La suite del ejecutor tiene 33 métodos. Los 362 métodos ya la incluyen;
no se suman otra vez los ensayos individuales. Los seis ensayos manuales
de la integración original se conservan aparte. Esta primera batería no
acredita una nueva prueba de ventana GNOME ni instalación desde cero.
La preparación posterior de otra copia y su prueba visual se describen
en la subsección correspondiente; no se comunica una ejecución Windows/macOS.

El nuevo kernel identifica este ensayo, no reemplaza los kernels históricos
ni certifica mantenimiento o seguridad. Windows y macOS permanecen fuera
del alcance activo. Detalle: [Resultados de integración entropy CLI](test/RESULTADOS_ENTROPY_CLI_2026-11-10.md).

### Inventario posterior de runtimes

El diagnóstico posterior registró Python 3.10.12, OpenJDK 11.0.33,
javac 11.0.33 y Node v24.22.2. Las cuatro consultas terminaron con
código 0, la configuración completa pudo construirse y la clase Java
estaba presente.

Seis fuentes y configuraciones conservan los hashes del manifiesto
de la batería. Los binarios y la clase se identifican en este registro
posterior; no se incorporan retrospectivamente al manifiesto anterior.

Detalle:
[Inventario de runtimes Linux](docs/RUNTIMES_ENTROPY_LINUX_2026-11-10.md).

Este inventario no instaló runtimes ni recompiló la clase Java existente.
La recompilación posterior pertenece al ensayo de otra copia descrito
a continuación. El `entorno.json` de la batería original conserva su
contenido y no se reescribe.

### Preparación y comprobación de otra copia — 10 de noviembre de 2026

Después de la batería y del inventario anteriores, se preparó el laboratorio
`laboratorio_entropy_3VPhWzUX`, fuera del proyecto de referencia. Dentro del
laboratorio, `proyecto/` contiene la copia ejecutada y `evidencia/` conserva
los registros de preparación, al mismo nivel que `proyecto/`.

El núcleo conserva SHA-256
`b29675e5d91f52fd6c109a777b820945c01c12ef88e6f9926f61cc6e204e20d6`.
No se atribuye un commit remoto a esta ejecución local.

#### Preparación y entorno de la copia

- 64 archivos seleccionados copiados y verificados; código de preparación 0.
- No se trasladaron el venv, el directorio build ni los reportes cifrados anteriores.
- Venv nuevo `.venv-instalacion-limpia`, con ejecutable y prefijo dentro de la copia.
- Instalación desde `requirements.txt` con código 0, `pip check` satisfactorio
  e importaciones principales correctas.
- `crcmod` y `ed25519-blake2b` se instalaron mediante `setup.py install`,
  con resultado satisfactorio; no fue una instalación exclusivamente desde wheels.

| Campo | Valor registrado en la copia |
|---|---|
| Fecha UTC de entorno.json | 2026-11-10T21:18:44.892700+00:00 |
| Sistema y arquitectura | Linux Mint 21.3 Virginia, x86_64 |
| Kernel | 5.15.0-203-generic |
| Intérprete | CPython 3.10.12, GCC 11.4.0 |
| Dependencias directas | mnemonic 0.21; bip-utils 2.9.3; cryptography 44.0.3 |
| pip | 22.0.2 |
| Entorno indicado en los comandos | `.venv-instalacion-limpia` |

La batería original usó pip 26.3; la copia nueva usó pip 22.0.2.
Se conserva la diferencia, sin actualizar ni igualar retrospectivamente los entornos.
Las versiones son datos del ensayo, no recomendaciones universales.

#### Java recompilado y comandos de proveedor

Las consultas de terminal registraron OpenJDK 11.0.33, javac 11.0.33 y
Node v24.22.2. Son datos separados: no aparecen como campos del `entorno.json`.

Se compilaron las dos fuentes Java con `-encoding UTF-8 --release 11`
y destino `build/entropy_java`, dentro de la copia. La compilación terminó
con código 0. Los hashes se registraron después de compilar, antes de la batería:

| Clase | Bytes comunicados | SHA-256 registrado |
|---|---:|---|
| JavaEntropyProbe.class | 3317 | 46f002e8228d7cd3865f9b405a1ad1ba94a4b84ddadddc83d0f480d8cc88bc0f |
| JavaEntropyProvider.class | 3357 | ac5f2d5e227886c7b09aa262beada337f9cda2b581d64e8166276cbd60abe27e |

La clase histórica `JavaEntropyProvider.class` tenía 2999 bytes y SHA-256
`714288785a6afa16da5efba45594a3c7eabfb9e616fa00e3c305a4fa5410cddb`.
No hay identidad binaria entre ambas. No se atribuye una causa concreta a
la diferencia ni se declara compilación reproducible byte a byte.
No se comunicó un segundo hash de clases después de todos los ensayos.

Los comandos configurados seleccionaron el Python y los auxiliares de la
copia, además de su classpath Java. Los ejecutables base de Java y Node
fueron los existentes del entorno inventariado, no instalaciones nuevas.

#### Batería automática y conservación del origen

La suite individual del ejecutor terminó con 33 métodos, `OK` y código 0.
La batería `proyecto/output/bateria_local_zelv2gy3` registró:

- 25 etapas satisfactorias y 362 métodos unittest acumulados.
- Cero fallos, errores, omisiones, fallos esperados, éxitos inesperados
  o errores de registro; ninguna etapa incompleta.
- Inventario del núcleo 73/73 y código final 0.
- 49 nombres y hashes idénticos en los manifiestos anterior y posterior.

Los 33 métodos individuales no se suman otra vez a 362. Las primeras tres
etapas no se cuentan como métodos unittest. Las clases `.class` no forman
parte del manifiesto de 49 archivos; sus hashes se registraron por separado.

Antes de los casos manuales, la comprobación del origen terminó con código 0:
71 archivos registrados sin cambios y ninguna ausencia. No acredita una
comprobación posterior a los casos manuales ni conservación de todo el sistema.
Los 64 archivos copiados, las 49 entradas del manifiesto y los 71 archivos
comprobados del origen corresponden a conjuntos diferentes.

#### Tres casos manuales nuevos

| Caso | Resultado comunicado | Límite del registro |
|---|---|---|
| Redundante, 12 palabras, testnet | Cuatro proveedores aceptados y utilizados; generación y verificador con código 0 | No prueba independencia de fuentes ni imprevisibilidad |
| Current explícito, 12 palabras, testnet | Solo python_os; los otros tres no intentados; reporte creado y verificador con mensaje OK | No se capturaron códigos separados de generación y verificación |
| Interactivo, 24 palabras, testnet, passphrase BIP39 vacía | Cuatro proveedores utilizados; opción 1 del inspector satisfactoria, opción 2 finalizada e inspector con código 0 | No verifica independientemente todas las direcciones |

El mantenedor confirmó visualmente que la ventana temporal del tercer caso
se abrió, mostró el reporte y se cerró al pulsar Enter. No demuestra borrado seguro.
No se declara repetición de la espera de timeout ni de todos los casos del menú.

La verificación JSON comprobó autenticación, BIP39, seed con passphrase vacía
y estructura. Los tres casos no sustituyen los seis manuales anteriores ni
cambian el estado `manual_terminal_tests` del resumen automático.

#### Alcance del cierre

Se comprobó una copia nueva con paquetes Python instalados de nuevo y
fuentes Java recompiladas sobre los runtimes existentes del mismo equipo.
No constituye reinstalación de Python base, Java, Node o sistema operativo,
recuperación sin red ni recuperación de un reporte antiguo trasladado a otro equipo.
No se declara soporte nuevo Windows/macOS ni auditoría independiente.

Detalle:
[Resultados de preparación de otra copia](test/RESULTADOS_COPIA_ENTROPY_2026-11-10.md).

## Alcance por sistema operativo — decisión del 30 de diciembre de 2026

Linux es el único sistema operativo que el mantenedor prueba y mantiene. Windows y macOS no se prueban y no se declara soporte para
ellos. Cualquier uso o prueba fuera de Linux queda en manos del usuario final, que puede partir de las copias conservadas como
pre-release (`baseline-5-2026-11-14`, `baseline-68d3a92-2026-11-26` y `baseline-62c5521-2026-12-28`). Este análisis conserva los
resultados históricos de Windows con su versión y sus omisiones.

Los resultados de Windows 10 Home (22 de octubre de 2026) y de Windows Server 2025 (15 y 28 de diciembre de 2026) no son comparables
entre sí: el script de diciembre incluye funciones que no existían en el de octubre, las suites ejecutadas y las dependencias
(`bip-utils`, `cryptography`) difieren y el método de ejecución cambió. Por eso no se puede atribuir un fallo al sistema, al código
añadido o a suposiciones de Linux en las pruebas. La causa probable de los fallos de `integridad_auxiliares` y
`preparar_runtimes_entropy` (ejecutables ficticios con línea shebang que Windows no puede lanzar) es una lectura del código, no un
diagnóstico confirmado con una nueva ejecución, y no se prevé hacerla. Detalle y limitaciones en
[docs/ALCANCE_SISTEMAS_OPERATIVOS.md](docs/ALCANCE_SISTEMAS_OPERATIVOS.md).

## Resultados Windows Server 2025 — 15 de diciembre de 2026

Primera ejecución registrada de la batería con la revisión
`7bb5a259f26525e88dae239df48b00ee6edc2c92` (núcleo
`3fb1c607934870f41b76051f132232a2d0d43cbfe7d29a56533eed8f15f7ab75`) en
Windows Server 2025 Standard Evaluation 10.0.26100, x64, máquina virtual,
con CPython 3.10.11. No se modificó ninguna prueba ni archivo del proyecto:
el inventario de 45 archivos `.py` no cambió.

- Grupos R, E y X (cuentan para el código final): 12 suites pasan, 1 pasa
  con omisiones (`escritura`: 15 métodos, 5 omitidos) y 3 fallan
  (`inspector_simulado`, `ejecutor_bateria` y `revision_integral`). Código
  final 1.
- Grupo T (solo registro, el resto de las suites de `test/` y la batería
  integrada): 3 pasan, 8 pasan con omisiones y 4 fallan. Siete suites se
  omitieron por completo y no aportan evidencia.
- Dos limitaciones del código en Windows: la validación de rutas de la
  batería no rechaza `/outside.py` (`Path('/outside.py').is_absolute()` es
  falso) y el modo `0o600` del temporal del editor externo se ignora.
- El resto de los fallos corresponde a suposiciones de POSIX en las pruebas:
  lector con `select` sobre una tubería, separador `/` en una ruta esperada,
  rutas `/usr/bin/node`, limpieza de un directorio temporal que es el
  directorio actual y simulaciones de ejecutables al estilo Linux.
- La batería integrada se detiene en la etapa 07 por una de esas pruebas;
  alcanzó 54 de 111 funciones.
- Sin evidencia en Windows real: el lector con plazo de Windows y los 360
  segundos de los menús, Java, Node y la generación redundante.

Esta ejecución no cambia el alcance activo (Linux) ni declara soporte nuevo
de Windows. Detalle y tabla de suites:
[test/RESULTADOS_WINDOWS_SERVER_2025_2026-12-15.md](test/RESULTADOS_WINDOWS_SERVER_2025_2026-12-15.md).

## Resultados Windows Server 2025 — 28 de diciembre de 2026

Segunda ejecución registrada de la batería en Windows Server 2025, con la
revisión `62c55218ac78193878c36aadc55cf278905a0b6b` (etapa 7C; pre-release
`baseline-62c5521-2026-12-28`) y el núcleo
`67af96742bbe0d0f23796411a068aa0c3f834326e6ae4df48f5154fa92a5d278`, en
Windows Server 2025 Standard Evaluation 10.0.26100, x64, máquina virtual,
con CPython 3.10.11. No se modificó ninguna prueba ni archivo del proyecto
(54 archivos `.py` sin cambios).

- Las siete comprobaciones previas pasan, incluida la de que la edición en
  la misma terminal solo existe en Linux.
- Pasan sin fallos las suites de la entrada revisable (34 métodos), la
  passphrase generada (46), BIP32 legacy (41), huellas (15), pagos
  silenciosos (14, 8 y 10), coherencia de modos (10), contenedor (18) y la
  regresión de la última palabra (9). `test_edicion_en_terminal.py`: 42
  correctos y 3 omitidos, que pasan al forzarlos.
- 47 métodos fallan de forma estable: las dos limitaciones del código ya
  conocidas (la validación de rutas de la batería y el modo `0o600`) y
  suposiciones de POSIX en pruebas y configuración (`select` sobre tuberías,
  separador `/`, rutas `/usr/bin/node`, ejecutables ficticios con línea
  shebang y rutas de Linux fijadas en la configuración).
- Siguen sin aportar evidencia las suites de proveedores reales y
  `lectura_temporizada`; tampoco hubo ensayos manuales.
- La batería integrada se detiene tras 7 etapas (código 1), como el 15 de
  diciembre.

Esta ejecución no cambia el alcance activo (Linux) ni declara soporte nuevo
de Windows. Detalle y tabla de suites:
[test/RESULTADOS_WINDOWS_SERVER_2025_2026-12-28.md](test/RESULTADOS_WINDOWS_SERVER_2025_2026-12-28.md).

## Referencia del análisis

- Creación del documento: 10 de agosto de 2026.
- Base histórica actualizada a 5 de noviembre de 2026; se añaden los registros
  locales de integración, inventario y preparación de otra copia del
  10 de noviembre de 2026 sin reinterpretar los anteriores.
- Archivo analizado: bip39_seed_report.py.
- Repositorio: JonnyFJi/bip39-seed-report.
- Commit de referencia:
  `bbcff63daf5ca10b5a0f94218a660fc007e93b72`.
- SHA-256 del script de referencia:
  `365fafdfa71f9c0a91c088c4428335a5b96fbbce99434bff112d7152736bf55e`.

El hash identifica el script analizado, no este documento.
No certifica procedencia ni seguridad del entorno.

### Actualización posterior de referencia

Este análisis conserva como base la versión y el hash indicados arriba.

El commit 103c19637ed5b8c50c3117bf937a9c5332196059 incorpora posteriormente
el endurecimiento del contenedor cifrado y su suite de regresión.

La versión del parche de contenedor incorporada en ese commit tiene SHA-256:

7e108699d9625054fbe2ba3750afa2b932f4b1903bda058a278c255bb23fc21a

Los pendientes históricos deben interpretarse respecto de la base
analizada. El estado actual del contenedor y sus pruebas se documenta
en CHANGELOG.md y test/README.md.

### Versión del ensayo Windows y escritura sin sobrescritura

Los resultados Windows comunicados el 22 de octubre de 2026 corresponden
al script con el parche de escritura mediante enlaces duros. Su SHA-256,
comprobado en Windows y contrastado con el archivo .sha256, es:

```text
df80621c8a2f2adef15c370783319c88ba4593f31ed92c03c08a0d5248cc9d3f
```

La publicación de esa versión fue identificada en la revisión anterior
en el commit `5df71bc4573d9fbbc57f2c7be466409a30fb67eb`.
El registro Windows identifica los bytes mediante el hash anterior;
no registra directamente su HEAD Git.

Se conserva el hash `7e108699...` del ensayo anterior del contenedor y
la base histórica `365fafdf...`. No representan discrepancias: identifican
revisiones distintas. Este documento no modifica ni el script ni sus hashes.

## Objetivo y alcance

Documentar las condiciones necesarias para instalar, probar y ejecutar
el programa, separando compatibilidad esperada de resultados realmente
observados.

Este análisis no certifica todas las versiones de Python, sistemas
operativos, arquitecturas, terminales o dependencias.

## Alcance e identidad del parche UX histórico

El desarrollo y la verificación activa de esta etapa se realizan en Linux.
La referencia comprobada es Linux Mint 21.3 Virginia, x86_64, kernel
5.15.0-203-generic y CPython 3.10.12, con mnemonic 0.21,
bip-utils 2.9.3 y cryptography 44.0.3 (registro de octubre y noviembre de 2026;
`requirements.txt` fijó cryptography 50.0.0 el 5 de diciembre de 2026 y 51.0.1 el 12 de diciembre de 2026).

Windows y macOS quedan fuera del alcance activo y no bloquean este hito.
Su revisión queda diferida a quien ejecute el programa en esos sistemas.
Los resultados Windows históricos se conservan con su versión y sus
omisiones; no certifican el parche actual. La simulación de consola Windows
en Linux no constituye una ejecución Windows real.

El parche UX ensayado se identifica por SHA-256:

```text
1f92a16c69c1566b9e228a9d7ca1d9cc3b066cad01ce0bc76be05b0fee88816f
```

El kernel anterior identifica el entorno del ensayo; no certifica un
sistema actualizado o libre de vulnerabilidades. Su mantenimiento de
seguridad se gestiona con los avisos de la distribución.

## Resumen

El proyecto está pensado para ejecutarse en distintos sistemas, pero el
soporte debe comprobarse para una combinación concreta de sistema,
arquitectura, Python, dependencias y terminal.

Existen ensayos comunicados en Linux y en Windows 10 Home x64. El ensayo
Windows tiene resultados satisfactorios para las suites y flujos descritos,
con cinco métodos de escritura omitidos y tres exports adicionales sin
verificación posterior visible. No constituye soporte universal de Windows,
macOS, BSD ni de todas las distribuciones Linux.

El 15 de diciembre de 2026 se registró además una ejecución de la batería en
Windows Server 2025 con la revisión `7bb5a259…`: tuvo fallos, con causas
documentadas, y no amplía el soporte declarado. Ver «Resultados Windows
Server 2025 — 15 de diciembre de 2026».

El 28 de diciembre de 2026 se registró una segunda ejecución en Windows
Server 2025, con la revisión `62c55218…` (etapa 7C): mantiene los mismos
fallos de fondo, sin soporte nuevo. Ver «Resultados Windows Server 2025 — 28
de diciembre de 2026».

Pasar los vectores BIP39 no prueba por sí solo la entrada de terminal,
el cifrado, los permisos ni la escritura de archivos.

---

## Componentes que condicionan la compatibilidad

| Componente | Uso en el proyecto | Qué debe verificarse |
|---|---|---|
| Python | Intérprete, biblioteca estándar, terminal y archivos | Versión concreta y ejecución de todos los flujos |
| mnemonic | Wordlist y conversiones BIP39 | Versión instalada, lista efectiva y vectores |
| bip-utils | Seed y derivaciones | Versión instalada y resultados de referencia |
| cryptography | AES-256-GCM | Importación y ensayos de cifrado/autenticación |
| hashlib.scrypt | KDF del export | Disponibilidad y ejecución del perfil configurado |
| Java | Proveedor java_secure_random del modo redundante | Ejecutable configurado, classpath y clase compilada desde las fuentes seleccionadas |
| Node.js | Proveedor javascript_webcrypto del modo redundante | Ejecutable configurado y auxiliar WebCrypto de la revisión elegida |
| Configuración de proveedores | Selección de comandos Python, Java y Node | Rutas efectivas, archivos requeridos y estados de adquisición; no basta con PATH |
| Terminal | Lectura oculta y decisiones | TTY, ausencia de eco, cancelación y timeout |
| Sistema de archivos | Temporales, publicación sin reemplazo y permisos | Enlaces duros, colisiones y comportamiento en el destino real |

`requirements.txt` fija las tres dependencias directas del entorno
de referencia.

Todavía no existe un bloqueo completo de dependencias transitivas
ni una instalación con verificación de hashes.

El 12 de octubre de 2026, el mantenedor comunicó una instalación
satisfactoria en .venv-verificacion y resultados correctos de pip check,
compilación, 24 vectores BIP39, 12 comprobaciones de cifrado y las
pruebas de GetPassWarning y normalización Unicode.

La evidencia corresponde a ese entorno Linux. No establece soporte
universal ni una instalación reproducible con hashes.

---

## Matriz de resultados registrados

| Entorno | Python y dependencias | Evidencia | Estado |
|---|---|---|---|
| Entorno local Linux inicial | Registro completo pendiente | Ensayos anteriores comunicados, incluidos flujos manuales | Limitado a esos ensayos |
| Entorno virtual Linux .venv-verificacion | mnemonic 0.21; bip-utils 2.9.3; cryptography 44.0.3. Python exacto, distribución y arquitectura pendientes de registrar | Instalación, pip check, compilación, 24 vectores BIP39, 12 comprobaciones de cifrado y pruebas de entrada segura | Satisfactorio para las comprobaciones comunicadas |
| Linux local, ensayo del 23 de octubre de 2026 | Python 3.10.12; mnemonic 0.21; bip-utils 2.9.3; cryptography 44.0.3; pip 22.0.2 | Instalación, pip check, sintaxis, 24 vectores, ocho métodos nuevos, cifrado, entrada segura, contenedor, escritura y rechazo CLI de suite vacía | Satisfactorio para los casos ejecutados; script a0239df8…; ver ensayo Linux de esta versión |
| Linux Mint 21.3 x86_64, 31/10/2026 | CPython 3.10.12; mnemonic 0.21; bip-utils 2.9.3; cryptography 44.0.3 | Ocho etapas, 70/70 entradas, 11 archivos protegidos | Satisfactorio; hash 1f92a16c…; 54,159 s externos |
| Linux Mint 21.3 x86_64, 02/11/2026 | CPython 3.10.12; mnemonic 0.21; bip-utils 2.9.3; cryptography 44.0.3 | Ocho etapas, 70/70 entradas, 11 archivos protegidos | Satisfactorio; mismo hash; 53,092 s externos |
| Linux local, inspector, 04/11/2026 — automático | .venv-verificacion; detalles en entorno.json local | 32 métodos del inspector; nueve etapas; 70/70; 13 archivos protegidos | Satisfactorio para los casos registrados; núcleo b09fcc4f… |
| Linux local, inspector, 04/11/2026 — manual | /usr/bin/python3; GNOME Terminal | Nueve casos del menú; cierre de ventana y timeout confirmados | Satisfactorio para los flujos descritos; no equivale al entorno del venv |
| Linux local, endurecimiento, 05/11/2026 | Python 3.10.12; pip 22.0.2; venv; mnemonic 0.21; bip-utils 2.9.3; cryptography 44.0.3 | Inspector de 42 métodos; suite del ejecutor de 20; dos baterías de diez etapas; 70/70; manifiesto de 14 archivos | Satisfactorio para los casos comunicados; ver registro del 5 de noviembre |
| Linux Mint 21.3 x86_64, 10/11/2026 — entropy CLI | CPython 3.10.12; mnemonic 0.21; bip-utils 2.9.3; cryptography 44.0.3; pip 26.3; kernel 5.15.0-203-generic | 25 etapas; 362 métodos; 73/73; 49 archivos conservados | Satisfactorio para los casos registrados; núcleo b29675e5…; seis ensayos manuales separados |
| Linux Mint 21.3 x86_64, 10/11/2026 — otra copia | CPython 3.10.12; mnemonic 0.21; bip-utils 2.9.3; cryptography 44.0.3; pip 22.0.2; kernel 5.15.0-203-generic | Venv nuevo, instalación y Java recompilado; 25 etapas, 362 métodos, 73/73 y 49 entradas conservadas; tres casos manuales separados | Satisfactorio para los casos registrados; núcleo b29675e5…; runtimes base reutilizados |
| Windows 10 Home x64, 10.0.19045, compilación registrada 19045 | Python 3.10.11; mnemonic 0.21; bip-utils 2.9.3; cryptography 44.0.3; pip 23.0.1 | Vectores BIP39, cifrado, entrada segura, contenedor, escritura y verificación manual de exports | Satisfactorio para los casos ejecutados; escritura: 10 aprobados y 5 omitidos; ver detalle Windows. Revisión actual diferida; fuera del alcance activo |
| Windows Server 2025 Standard Evaluation 10.0.26100, x64 (máquina virtual) | Python 3.10.11; paquetes instalados por el script de preparación, con lista en un `pip_freeze.txt` local fuera del repositorio | Batería de 31 suites en cuatro grupos, revisión `7bb5a259…`, núcleo `3fb1c607…`; R, E y X: 12 pasan, 1 con omisiones y 3 fallan; T (solo registro): 3 pasan, 8 con omisiones y 4 fallan | Con fallos; causas en `test/RESULTADOS_WINDOWS_SERVER_2025_2026-12-15.md`. Revisión actual diferida; fuera del alcance activo |
| Windows Server 2025 Standard Evaluation 10.0.26100, x64 (máquina virtual) | Python 3.10.11; paquetes instalados desde `requirements.txt` (21 paquetes) | Batería de 36 suites, revisión `62c55218…` (etapa 7C), núcleo `67af9674…`; 435 métodos pasan, 47 fallan de forma estable, 12 omitidos fallan al forzarlos y las suites de proveedores reales se omiten | Con fallos; causas en `test/RESULTADOS_WINDOWS_SERVER_2025_2026-12-28.md`. Revisión actual diferida; fuera del alcance activo |
| macOS | Sin combinación registrada | Sin ejecución comunicada | Compatibilidad por comprobar. Revisión actual diferida; fuera del alcance activo |
| BSD u otros | Sin combinación registrada | Sin ejecución comunicada | No establecido |

### Actualización del ensayo del contenedor — 15 de octubre de 2026

Para el ensayo del contenedor se registró Python 3.10.12 y el SHA-256
indicado en la sección «Actualización posterior de referencia».
La suite test/test_contenedor_report.py terminó con 18 métodos correctos
y código de salida 0 en las dos ejecuciones comunicadas.

Este resultado corresponde al ensayo del 15 de octubre de 2026.
No atribuye retrospectivamente esa versión de Python a los ensayos
anteriores registrados en la matriz.

La distribución y arquitectura exactas de ese ensayo siguen pendientes
de registrar.

La fila Linux no representa todas las distribuciones ni todas las
arquitecturas. Deben añadirse distribución, versión, arquitectura,
Python y versiones de paquetes antes de usarla como matriz reproducible.

Los tests con mocks comprueban la política programada de rechazo y
normalización; no recrean todos los comportamientos de una terminal real.

---

## Actualización Linux: endurecimiento — 5 de noviembre de 2026

La publicación revisada se identifica por el commit
107e527b8507e8f257ee0a093ff1a90ce02744ad.

El núcleo conserva el SHA-256 b09fcc4f292283b8d5e6f4470dc3858a079b209b1c3ccb579be27cdec51b5174.

### Evidencia automática

Entorno comunicado: Linux, Python 3.10.12, pip 22.0.2 y
.venv-verificacion. Dependencias directas presentes y pip check correcto.

La instalación informa Requirement already satisfied; no se documenta
una instalación limpia desde cero.

La suite del inspector terminó con 42 métodos correctos en dos
ejecuciones individuales. La suite del protocolo del ejecutor contiene
20 métodos y se integra como décima etapa.

Las baterías bateria_local_l3fhi573 y bateria_local_s6olai6g terminaron
con diez etapas OK, inventario del núcleo 70/70, archivos protegidos
sin cambios y código final 0.

El manifiesto de ese hito histórico define 14 archivos. No incluye el
propio ejecutor ni toda la documentación; no describe el manifiesto de
49 entradas de la integración posterior.

### Evidencia manual separada

Un primer comando utilizó una ruta de ejemplo inexistente y terminó
con FileNotFoundError.

La repetición sobre bip39_seed_report_027.json, generado con 12 palabras
en testnet y sin passphrase BIP39, terminó con autenticación, BIP39,
seed y estructura satisfactorias y código 0.

La generación utilizó /usr/bin/python3 y la verificación "$PY".
No se atribuye automáticamente el mismo entorno a ambos procesos.

### Alcance por plataforma

No se comunica una nueva ejecución Windows o macOS.
Los resultados históricos de esas plataformas conservan su identidad
y no se atribuyen a esta actualización.

Detalle:
[test/RESULTADOS_ENDURECIMIENTO_2026-11-05.md](test/RESULTADOS_ENDURECIMIENTO_2026-11-05.md).

---

## Actualización Linux: inspector — 4 de noviembre de 2026

El núcleo de esta actualización se identifica por SHA-256:

```text
b09fcc4f292283b8d5e6f4470dc3858a079b209b1c3ccb579be27cdec51b5174
```

Este hash es distinto de la referencia UX histórica 1f92a16c…;
identifica otra revisión y no reemplaza los registros anteriores.

### Evidencia automática

Ejecución mediante .venv-verificacion/bin/python.

Sintaxis correcta, suite individual del inspector con 32 métodos
satisfactorios y batería de nueve etapas OK, sin omisiones informadas,
inventario del núcleo 70/70 y 13 archivos protegidos sin cambios.
Código final 0.

Referencia local posterior al parche: bateria_local_zikvxpur.

Los detalles adicionales del entorno se conservan en su entorno.json.
No se trasladan automáticamente los datos de distribución, kernel
o paquetes de un ensayo histórico a esta nueva ejecución.

### Evidencia manual

Nueve casos del inspector comunicados en Linux mediante /usr/bin/python3.

Se comprobaron verificación, ventana correcta, contraseña incorrecta,
rechazo y aceptación de revelación, timeout, Q y Ctrl+C.

El mantenedor confirmó el cierre de la ventana con Enter y una espera
de 360 segundos antes de la cancelación automática.

El entorno manual es distinto del venv de la batería. Sus resultados
de interacción no acreditan por sí solos la consistencia de paquetes
del Python del sistema.

### Dependencias de terminal

El inspector actual exige Linux y TTY en entrada y salida.

La opción 2 requiere GNOME Terminal, gsettings, sesión gráfica y un
perfil BIP39-revision con cierre al terminar y sin comando personalizado.

No se atribuye esta funcionalidad a cualquier emulador de terminal.
Windows y macOS permanecen fuera de la validación actual del inspector.

Detalle de evidencias y límites:
[test/RESULTADOS_INSPECTOR_2026-11-04.md](test/RESULTADOS_INSPECTOR_2026-11-04.md).

---

## Resultados Linux: UX y batería integral — 31 de octubre y 2 de noviembre de 2026

Versión del script ensayado: 97.076 bytes.

SHA-256:

```text
1f92a16c69c1566b9e228a9d7ca1d9cc3b066cad01ce0bc76be05b0fee88816f
```

Etapas satisfactorias: 24 vectores BIP39, cifrado, entrada segura,
18 métodos del contenedor, 15 de escritura, nueve de regresión,
18 de UX y 28 de la suite complementaria. Las cinco suites unittest
contabilizan 88 métodos; no sumar esos métodos a vectores y comprobaciones
como si fueran unidades homogéneas.

Se conservaron los hashes de los 11 archivos protegidos. El inventario
registró 70/70 entradas alcanzadas: 69 funciones superiores y un método
de clase. Esto no significa cobertura completa de líneas, ramas,
plataformas ni validez criptográfica independiente.

| Fecha del registro | Hora UTC de entorno.json | Suma de etapas externas | Resultado |
|---|---|---:|---|
| 31 de octubre de 2026 | 22:05:40 | 54,159 s | Ocho etapas, código 0, sin omisiones |
| 2 de noviembre de 2026 | 19:10:19 | 53,092 s | Ocho etapas, código 0, sin omisiones |

Son dos ejecuciones distintas sobre el mismo hash. La suma de etapas no
incluye toda la preparación; los tiempos internos de unittest no son
los mismos que la duración externa del proceso.

Los ensayos manuales comunicados el 31 de octubre incluyen compacto,
--show-all, TXT, passphrase no vacía y comandos de autenticación/revelación.
Se observaron autenticación del JSON visible y del TXT con el auxiliar,
y autenticación del JSON con passphrase no vacía mediante el comando
que no contrasta independientemente la seed. Los resultados no validan
retrospectivamente otros exports no comprobados.

manual_terminal_tests permanece PENDIENTES en el resumen automático
por diseño. Los casos manuales se registran aparte; no se inventan
pruebas de timeout real o de otras plataformas.

### Duración externa de las ocho etapas

| Etapa | 31/10/2026 | 02/11/2026 |
|---|---:|---:|
| Vectores | 1,784 s | 1,889 s |
| Cifrado | 20,683 s | 20,094 s |
| Entrada | 1,927 s | 1,344 s |
| Contenedor | 7,382 s | 7,205 s |
| Escritura | 2,697 s | 2,656 s |
| Regresión | 3,122 s | 3,055 s |
| UX | 12,383 s | 12,338 s |
| Integral | 4,181 s | 4,511 s |

En ambos registros: código global 0, sin fallos/omisiones y sin funciones
pendientes de alcanzar. Los JSON internos de unittest pueden representar
su salida satisfactoria como false; el proceso termina con código 0.
No es un fallo del script.

## Resultados Linux: runner y última palabra — 23 de octubre de 2026

### Fuente, entorno e identidad

- Fecha de comunicación de los resultados: 23 de octubre de 2026.
- Fuente: salidas de terminal proporcionadas por el mantenedor.
- Sistema comunicado: Linux local.
- Distribución, versión y arquitectura exactas: no registradas
  en estas salidas.
- Intérprete: Python 3.10.12.
- Entorno virtual: .venv-verificacion, creado en la copia local.
- pip: 22.0.2.
- Dependencias directas: mnemonic 0.21, bip-utils 2.9.3
  y cryptography 44.0.3.

SHA-256 del script adjunto revisado para este ensayo:

```text
a0239df849b808f32ee097af7dc1052d3c899e1ceb8f27357b9c323795411538
```

El tamaño del archivo adjunto, 90.540 bytes, coincide con el mostrado
en la preparación del ensayo. El hash se calculó durante la revisión
del adjunto; las salidas de ejecución no incluyen una consulta local
de SHA-256.

La versión se identifica por sus bytes, sin atribuir un commit
de publicación al momento del ensayo.

### Preparación e incidencia inicial

La primera ejecución falló porque no estaba disponible el intérprete
en .venv-verificacion/bin/python. Python no llegó a ejecutar el script
ni las pruebas en esas invocaciones.

Se creó el entorno con python3 -m venv .venv-verificacion.
La instalación desde requirements.txt terminó correctamente y pip check
mostró No broken requirements found.

La incidencia inicial pertenece a la preparación del entorno,
no a un fallo funcional del parche.

### Resultados automáticos

| Comprobación | Resultado observado |
|---|---|
| Sintaxis del script | Correcta; código 0 |
| Sintaxis de la suite nueva | Correcta; código 0 |
| Vectores BIP39 distribuidos | 24 casos correctos; código 0 |
| Regresión del runner y última palabra | Ocho métodos correctos, sin omisiones; 0,381 s; código 0 |
| Cifrado | 12 comprobaciones correctas; código 0 |
| Entrada segura | GetPassWarning y normalización Unicode correctos; código 0 |
| Contenedor | 18 métodos correctos, sin omisiones; 2,557 s; código 0 |
| Escritura | 15 métodos correctos, sin omisiones; 6,843 s; código 0 |

Los conteos representan unidades distintas: vectores, comprobaciones
y métodos con subcasos. No se suman como una única cantidad de pruebas
independientes.

Las advertencias del formato histórico aparecieron en los casos
de compatibilidad y no impidieron que las comprobaciones terminaran
correctamente.

### Rechazo de suite vacía desde la CLI

Se ejecutó --run-tests con una ruta explícita a un archivo que contenía
una lista JSON vacía.

Resultado observado:

```text
Error en los vectores BIP39: La suite debe ser una lista no vacía de vectores.
```

El código de salida fue 1, esperado para este caso negativo.
No se anunció éxito con cero casos.

### Alcance y limitaciones

El parche modifica el runner, su manejo de errores desde main()
y el mensaje de checksum de find_last_word().

La comparación con la base publicada no mostró otros cambios
en el script. No se modificaron generación, derivaciones, cifrado,
contenedor ni escritura.

Las pruebas incluyen mocks y casos reales con las dependencias instaladas.
No verifican el cuarto campo BIP32 de los vectores ni todas
las derivaciones.

No se registró en este ensayo una nueva batería manual de exports
ni una ejecución Windows del script con este hash. Los resultados
Windows anteriores conservan su identidad y sus limitaciones.

Los resultados respaldan las comprobaciones ejecutadas en este entorno;
no constituyen una auditoría ni soporte universal de Linux.

---

## Resultados históricos Windows 10 Home x64

Se conserva como evidencia de una versión anterior. La revisión de la
versión actual en Windows queda diferida y fuera del alcance activo.
Las omisiones no se convierten en aprobaciones ni bloquean el cierre Linux.

### Fuente, entorno e identidad

- Fecha de comunicación y revisión de la evidencia: 22 de octubre de 2026.
- Fuente: archivo `resultado-pruebas.txt` proporcionado por el mantenedor.
- Sistema: Microsoft Windows 10 Home, versión 10.0.19045.
- Compilación registrada: 19045; revisión acumulativa UBR no registrada.
- Arquitectura del sistema: x64 (64 bits).
- Intérprete: Python 3.10.11, entorno local `.venv-verificacion`.
- Terminal: Windows PowerShell; número exacto de versión no registrado.
- pip observado en el registro: 23.0.1.
- Dependencias directas: mnemonic 0.21, bip-utils 2.9.3 y cryptography 44.0.3.
- SHA-256 del script: `df80621c8a2f2adef15c370783319c88ba4593f31ed92c03c08a0d5248cc9d3f`.
- Sistema de archivos del volumen de salida: pendiente de registrar;
  una ruta C: no prueba por sí sola que sea NTFS.

El entorno se preparó para un laboratorio Windows en VM, según el contexto
comunicado. El log no certifica por sí solo la versión del hipervisor,
la arquitectura efectiva del intérprete ni todos los recursos de la VM.
La fecha de revisión no debe presentarse como fecha exacta de ejecución
de cada comando: el log no proporciona marcas temporales completas.

### Instalación y preparación

La instalación de requirements.txt terminó correctamente y `pip check`
mostró `No broken requirements found.`. La sintaxis del script y de los
archivos compilados se comprobó sin errores en las invocaciones py_compile.

Las dependencias transitivas observadas fueron:

```text
cbor2==5.9.0
cffi==2.1.1
coincurve==21.0.0
crcmod==1.7
ecdsa==0.19.2
ed25519-blake2b==1.4.1
py-sr25519-bindings==0.2.4
pycparser==3.11
pycryptodome==3.24.1
pynacl==1.6.2
six==1.17.0
```

Es un registro del entorno observado, no un lockfile ni un inventario
exhaustivo de componentes nativos. ed25519-blake2b y crcmod se instalaron
mediante setup.py install con avisos de obsolescencia y resultado done.
El log no permite determinar qué herramientas de compilación estaban
instaladas previamente. No se debe afirmar que cualquier instalación
limpia de Windows carecerá de requisitos adicionales.

### Suites automáticas

| Comprobación | Resultado observado |
|---|---|
| Ayuda CLI | Mostrada correctamente |
| Vectores con ruta predeterminada | 24 casos correctos |
| Vectores con --vectors-file | 24 casos correctos |
| Cifrado | 12 comprobaciones correctas |
| Entrada segura | GetPassWarning y normalización Unicode correctos |
| Contenedor | 18 métodos correctos; sin omisiones mostradas |
| Escritura | 15 métodos contabilizados: 10 aprobados y 5 omitidos; código 0 |

Las dos ejecuciones de vectores ejercitan la misma suite mediante rutas
resueltas de forma distinta; no representan 48 vectores independientes.

Métodos de escritura omitidos:

| Método | Motivo registrado |
|---|---|
| test_07_mode_0600 | Permisos POSIX |
| test_08_permission_failure_does_not_publish | fchmod POSIX |
| test_09_existing_symlink_not_followed | Creación de symlink no disponible |
| test_10_broken_symlink_occupied | Creación de symlink no disponible |
| test_12_process_exports_unique | Ensayo Linux con fork |

No hay fallos mostrados en esa suite. Las omisiones no son aprobaciones:
no demuestran ACL de Windows, comportamiento de enlaces simbólicos ni
concurrencia entre procesos Windows. Sí pasó la prueba concurrente con
hilos, junto con preservación de archivos, colisión forzada, límites de
intentos, fallos simulados y publicación de un temporal completo.

### Ejecución y verificación manual

Se observaron 17 exportaciones completadas y 14 verificaciones posteriores
satisfactorias. Se comprobaron los archivos de los siguientes casos:

- Generación de 12, 15, 18, 21 y 24 palabras.
- Importación de entropy hexadecimal y binaria.
- Mnemonic completa y mnemonic incompleta de 11 palabras.
- Generación interactiva con passphrase y auditoría descriptiva.
- Mainnet y testnet.
- Contenido interno JSON y texto.
- Dos exports sucesivos al mismo destino solicitado.

El caso repetido produjo repetido.json y repetido_001.json. Los hashes
antes y después del primero coincidieron y ambos exports se autenticaron
y verificaron con el auxiliar manual.

No hay verificación posterior visible de words21_001.json,
interactivo_001.json ni show_all.json. Su exportación sí consta.
El segundo interactivo mostró 24 palabras y passphrase presente.
--show-all ejercitó la revelación solicitada, no una prueba independiente
de su archivo cifrado. No dar estos tres archivos por autenticados
mediante el auxiliar sin evidencia adicional.

En JSON, el auxiliar verifica autenticación, BIP39, seed y estructura de
familias, cantidades, índices y rutas; no calcula independientemente la
validez criptográfica de cada dirección. En texto verifica autenticación,
cabecera y red, con alcance menor. La prueba sucesiva de nombres no
sustituye a una prueba multiproceso Windows, que permanece pendiente.

### Rechazos, cancelaciones e incidencias

Se observaron rechazos de número de palabras, red y formato inválidos,
mnemonic por CLI sin autorización y opciones sensibles con --run-tests.
La importación hexadecimal de longitud inválida terminó sin export;
Test-Path devolvió False para su destino.

Se registraron cancelación en la entrada de contraseña, discrepancia
de contraseñas, rechazo de contraseña corta y timeout de 360 segundos
en la decisión correspondiente. El log no demuestra cobertura de todos
los posibles puntos de cancelación ni un timeout global. Un Ctrl+C
introducido ya en el prompt de PowerShell tras terminar una exportación
no cuenta como cancelación del script.

Dos SyntaxError corresponden exclusivamente al comando Python -c para
consultar versiones: las comillas internas no llegaron como se esperaba.
No pertenecen al script ni a las suites. Para evitar esa incidencia,
utilizar en PowerShell:

```powershell
& $PY -m pip show mnemonic bip-utils cryptography
& $PY -m pip list --format=freeze
```

### Conclusión específica de Windows

No se detectó un fallo funcional pendiente del script en los casos
comprobados. La evidencia respalda esta combinación concreta de Windows,
Python, dependencias y hash; no todas las ediciones Windows ni versiones
futuras. Las cinco omisiones, los tres exports adicionales y los datos
faltantes del entorno deben conservarse en el registro.

---

## Preparación del entorno

Ejecutar desde la raíz de una copia local de confianza.

La instalación de dependencias debe prepararse antes de las pruebas
offline. Desde el 12 de diciembre de 2026 requirements.txt fija con hashes las dependencias directas y transitivas
(CPython 3.10, Linux x86_64); los ensayos anteriores usaron solo las versiones directas. Hay evidencia de instalaciones Linux y Windows concretas,
no de cualquier combinación de sistema o herramientas.

### Linux: ejemplo con entorno virtual

```bash
python3 -m venv .venv-verificacion
PY="$PWD/.venv-verificacion/bin/python"

"$PY" -m pip install -r requirements.txt
"$PY" -m pip check
"$PY" --version
"$PY" -c 'import sys; print(sys.executable)'
```

La creación del entorno solo es necesaria si todavía no existe.
En cada terminal nueva, definir PY desde la raíz del proyecto:

```bash
PY="$PWD/.venv-verificacion/bin/python"
```

No es necesario activar el entorno si se utiliza directamente "$PY".

Estos comandos son una propuesta de preparación, no evidencia de que
todas las plataformas o versiones funcionen.

### Windows PowerShell: entorno del ensayo

Desde la raíz del proyecto, con el launcher y el intérprete instalados:

```powershell
py -3.10 -m venv .venv-verificacion
$PY = Join-Path $PWD.Path ".venv-verificacion\Scripts\python.exe"
& $PY --version
& $PY -m pip install -r requirements.txt
& $PY -m pip check
& $PY -m pip show mnemonic bip-utils cryptography
```

El ensayo utilizó Python 3.10.11. Si se elige otro intérprete, registrar
la combinación como un entorno distinto. No copiar el venv de Linux.
No es necesario activar Activate.ps1, modificar ExecutionPolicy ni
utilizar una terminal elevada para estas instrucciones.

---

## Generador del sistema y operaciones de archivo

### os.urandom()

La primitiva conservada y `current` solicitan bytes mediante `os.urandom()`.
La implementación concreta depende de Python y del sistema operativo.
El flujo CLI predeterminado incorpora ahora la política redundante
experimental y sus runtimes, según el registro local del 10 de noviembre.

Este documento no atribuye una API interna únicamente a partir del
nombre o versión del sistema. Tampoco certifica la salud del generador,
la ausencia de compromisos ni un comportamiento siempre no bloqueante.

### Archivos temporales y publicación: base histórica y versión ensayada

La base histórica del análisis escribía un temporal y publicaba mediante
os.replace(). Esa descripción no representa el parche de escritura
identificado por el hash df80621c... del ensayo Windows.

En la versión ensayada, export_seed_report() serializa y cifra una vez y
_write_report_payload() crea un temporal con tempfile.mkstemp() en la
carpeta del destino. Completa la escritura, flush y fsync del archivo
antes de publicar mediante os.link(). Si el nombre está ocupado, el
exportador intenta otro nombre secuencial sin repetir el cifrado.

write_secure_file() utiliza el destino exacto y falla si existe. La función
generate_sequential_path() se conserva como propuesta de nombre, no como
reserva exclusiva; el exportador no depende de ella para publicar.

Se requieren enlaces duros y una carpeta de confianza. Si esa publicación
no está disponible, el código no recurre a os.replace() como alternativa.
No garantiza durabilidad del directorio ante pérdida de alimentación ni
protección frente a modificaciones hostiles de la ruta padre. Una
interrupción abrupta puede dejar temporales que necesitan revisión.

### Permisos

La base histórica ignoraba algunos errores de chmod. En el parche de
escritura, los sistemas POSIX ejecutan fchmod(0o600) sobre el descriptor
antes de publicar y propagan su fallo. Ese comportamiento pasó las
pruebas Linux comunicadas; los dos métodos POSIX se omiten en Windows.

La versión Windows no certifica ACL ni acceso exclusivo del propietario.
Esas propiedades requieren inspección y pruebas propias. Los permisos
no protegen frente a malware, privilegios elevados, backups o sincronización.

### Rutas

Las rutas con espacios deben escribirse entre comillas. No confundir la
raíz del proyecto con la carpeta output. El resolvedor nuevo resuelve
el padre y no sigue el enlace del nombre final, pero no protege frente
a un padre manipulado por un atacante.

La suite Linux comprueba enlaces simbólicos; los dos métodos se omitieron
en Windows porque no pudo crearlos. No generalizar el resultado de Linux
a esa condición Windows no ejecutada.

---

## Requisitos de ejecución de la versión analizada

- Python y dependencias en una combinación probada.
- hashlib.scrypt disponible y capaz de ejecutar el perfil configurado.
- Memoria suficiente para la KDF.
- Carpeta de destino accesible para crear temporales y el archivo final.
- Terminal compatible cuando se solicitan secretos.
- Para generación redundante: configuración y auxiliares de proveedores,
  además de los runtimes y la clase Java en las rutas requeridas.
- Para el modo `current`: distinguir sus requisitos de los del modo redundante;
  Java y Node no se intentan para esa generación.

Estos requisitos adicionales de adquisición no deben trasladarse sin distinción
a la inspección de un reporte ya cifrado. La configuración completa puede
fallar antes de adquirir aportaciones si falta la clase Java; no se promete
respaldo automático para cualquier error de preparación.

No se declara todavía un mínimo universal de Python. py_compile,
importación y suites deben ejecutarse con el intérprete objetivo.

### Perfil scrypt

La versión analizada utiliza:

- N = 2**18.
- r = 8.
- p = 1.
- dklen = 32.
- Salt de 16 bytes.
- maxmem = 512 MiB.

maxmem es el límite configurado para la implementación; no indica que
se reserve automáticamente toda esa memoria. La disponibilidad real
debe comprobarse mediante los tests en el equipo objetivo.

Si scrypt falla, no debe sustituirse automáticamente por SHA-256 directo
ni reducirse silenciosamente el perfil.

---

## Terminal y entrada sensible

read_hidden_secret() comprueba que stdin y stdout sean TTY.
Después utiliza getpass y rechaza GetPassWarning.

El flujo que solicita secretos no debe ejecutarse con entrada o salida
redirigida. Por ejemplo, -i con stdin desde /dev/null se rechaza.

Esto es una política del programa, no una certificación de que cualquier
TTY esté libre de capturas, malware o registros.

--run-tests y los tests automáticos que no leen secretos no requieren
esa interacción y pueden registrar su salida.

### Cancelación

La contraseña de exportación se solicita dentro del manejo de
EOF y Ctrl+C. También se manejan cancelaciones durante la construcción
del contexto y la exportación.

La cobertura debe comprobarse en cada terminal objetivo.

### Timeout

La decisión sobre contraseña corta usa la capa temporizada, con
360 segundos predeterminados.

No existe un timeout global para todo el flujo ni para todas las
lecturas de secretos. La decisión puede reiniciar su espera al recibir
una opción inválida.

La implementación de decisiones temporizadas utiliza mecanismos
distintos en Unix y Windows; ambos necesitan pruebas reales por entorno.

---

## Protocolo de comprobación

### Linux

Antes de ejecutar la batería del modo redundante en una copia nueva,
comprobar los módulos de configuración, los ejecutables seleccionados y
compilar las fuentes Java en el classpath de esa copia. Instalar solo
`requirements.txt` no completa esa preparación. No sobrescribir clases
ni entornos históricos para seguir este protocolo. Consultar la
[guía Linux](docs/INSTALACION_LINUX.md) y el
[inventario de runtimes](docs/RUNTIMES_ENTROPY_LINUX_2026-11-10.md).

Desde la raíz, con el intérprete del entorno preparado:

```bash
"$PY" -m py_compile bip39_seed_report.py
"$PY" bip39_seed_report.py --help
"$PY" bip39_seed_report.py --run-tests --vectors-file test/vectors.json
PYTHONPATH="$PWD" "$PY" test/test_cifrado_report.py
PYTHONPATH="$PWD" "$PY" test/test_entrada_segura.py
PYTHONPATH="$PWD" "$PY" test/test_contenedor_report.py
PYTHONPATH="$PWD" "$PY" test/test_escritura_report.py
PYTHONPATH="$PWD" "$PY" test/test_regresion_vectores_ultima_palabra.py
PYTHONPATH="$PWD" "$PY" test/test_ux_terminal_report.py
PYTHONPATH="$PWD" "$PY" test/test_revision_integral_report.py
PYTHONPATH="$PWD" "$PY" test/test_inspeccionar_reporte_cifrado.py
PYTHONPATH="$PWD" "$PY" test/test_ejecutar_bateria_local.py
```

```bash
"$PY" test/ejecutar_bateria_local.py
```

La variable PY debe apuntar al ejecutable del entorno preparado.
Definirla antes de ejecutar este protocolo y conservar el mismo
intérprete durante las comprobaciones.

La invocación con PYTHONPATH está comprobada en el entorno Linux
comunicado. No debe generalizarse como prueba realizada en macOS.

### Windows PowerShell: protocolo histórico y revisión actual diferida

El protocolo siguiente conserva las comprobaciones históricas del núcleo;
no acredita la integración redundante actual en Windows. Las rutas Java/Node
de la configuración Linux no se consideran portables por defecto. Las
suites históricas y las omisiones no se convierten en resultados del núcleo nuevo.

Desde la raíz, con $PY definido como arriba, ejecutar por separado:

```powershell
& $PY -m py_compile .\bip39_seed_report.py
& $PY -m py_compile .\test\test_contenedor_report.py .\test\test_escritura_report.py .\test\verificar_export_laboratorio.py
& $PY .\bip39_seed_report.py --help
& $PY .\bip39_seed_report.py --run-tests
& $PY .\bip39_seed_report.py --run-tests --vectors-file .\test\vectors.json
```

Para las suites que importan el módulo de la raíz:

```powershell
$anterior = $env:PYTHONPATH
try {
    $env:PYTHONPATH = $PWD.Path
    & $PY .\test\test_cifrado_report.py
    & $PY .\test\test_entrada_segura.py
    & $PY .\test\test_contenedor_report.py
    & $PY .\test\test_escritura_report.py
}
finally {
    $env:PYTHONPATH = $anterior
}
```

El bloque no detiene automáticamente todos los comandos ante un código
nativo distinto de cero. Revisar cada resultado y capturar inmediatamente
$LASTEXITCODE si se desea registrar el estado de esa invocación.

Mantener la verificación manual de cada export. Ejemplo exclusivamente
con datos ficticios, ajustando ruta, número de palabras y passphrase real
del ensayo:

```powershell
& $PY .\test\verificar_export_laboratorio.py .\output\laboratorio\reporte.json --words 12 --network testnet --input-mode words
```

No imprimir plaintext ni publicar exports. Las opciones del auxiliar deben
corresponder al archivo final realmente creado, incluidos sufijos de nombre.

### Flujos manuales

Con material ficticio, comprobar:

- Contraseña vacía y confirmación diferente.
- Ctrl+C en primera contraseña y confirmación.
- Decisiones y/n/Enter/inválida/timeout.
- Rechazo sin TTY.
- Lectores de mnemonic, entropy binaria y hexadecimal.
- Passphrase vacía, discrepancia y reingreso.
- Mainnet/testnet y precedencia de -n.
- Exportación y descifrado del archivo realmente escrito.
- Permisos efectivos y fallos de escritura.

Las pruebas automáticas y manuales son complementarias.

---

## Datos que deben acompañar a cada resultado

Registrar:

- Fecha y commit o hash del script.
- Distribución y versión del sistema.
- Arquitectura.
- Python e implementación.
- Versiones de mnemonic, bip-utils, cryptography y pip.
- Para generación redundante: versiones consultadas de Java/Node, comandos
  de proveedor, auxiliares, classpath y compilación Java cuando corresponda.
- Modo de entropy solicitado y ejecutado, proveedores usados y estados;
  no registrar los bytes de entropy ni otros secretos.
- Distinguir runtimes reutilizados, paquetes reinstalados y clases recompiladas.
- Terminal utilizada.
- Suites y flujos ejecutados.
- Fallos y limitaciones observadas.

Ejemplo Bash para registrar Python y paquetes, con `PY` definido previamente
como la ruta del intérprete probado:

```bash
"$PY" -c 'import sys, platform; from importlib.metadata import version; print("Python:", sys.version); print("Implementación:", platform.python_implementation()); print("Arquitectura:", platform.machine()); print("Sistema:", platform.system(), platform.release()); print("Paquetes:", {n: version(n) for n in ("mnemonic", "bip-utils", "cryptography", "pip")})'
```

La versión del kernel no sustituye la distribución. En Linux, registrar
también los campos pertinentes de /etc/os-release.

No incluir secretos, exports privados o información innecesaria del
equipo en los logs publicados.

---

## Conclusión

Existen resultados satisfactorios en las combinaciones Linux comunicadas
y en Windows 10 Home x64, 10.0.19045, con Python 3.10.11 y las dependencias
descritas. No hay una matriz universal de soporte.

El cierre local más reciente corresponde a otra copia Linux con núcleo
b29675e5…, venv nuevo, dependencias instaladas de nuevo y Java recompilado:
25 etapas, 362 métodos, inventario 73/73 y 49 entradas conservadas.
Los tres casos manuales nuevos y la confirmación visual de la ventana
se registran aparte. Se reutilizaron los runtimes base del mismo equipo;
no se declara instalación completa desde cero ni recuperación offline.

El registro UX de dos baterías con núcleo 1f92a16c… y 70/70 permanece
como evidencia histórica de otra revisión. Windows/macOS no se aprueban
para el núcleo actual. Ningún inventario elimina límites de cobertura
o de seguridad del host.

El ensayo Linux comunicado el 23 de octubre de 2026 incorpora
la regresión del runner y última palabra: ocho métodos correctos,
24 vectores distribuidos y rechazo CLI de suite vacía. Corresponde
al hash a0239df8… y no actualiza retrospectivamente el ensayo Windows.

En Windows, las suites de BIP39, cifrado, entrada y contenedor terminaron
correctamente. Escritura aprobó diez métodos y omitió cinco. La batería
manual incluye catorce verificaciones satisfactorias y preservación del
primer export en un caso sucesivo de nombres repetidos.

Quedan por comprobar en Windows las ACL, los casos omitidos de enlaces
simbólicos y la concurrencia entre procesos. Faltan versión exacta de
PowerShell, sistema de archivos y otros detalles del entorno. macOS,
BSD y otras combinaciones no se dan por probados.

La publicación sin reemplazo depende del sistema de archivos y de una
carpeta de confianza. No garantiza durabilidad del directorio ni protege
un host comprometido. Los resultados no son una auditoría independiente
ni una recomendación para custodiar fondos.

---

## Referencias

- Python os.urandom(): https://docs.python.org/3/library/os.html
- Cryptography library: https://cryptography.io/
- bip-utils PyPI: https://pypi.org/project/bip-utils/
