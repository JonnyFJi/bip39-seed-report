# Resultados en Windows Server 2025 — 28 de diciembre de 2026

Registro de la ejecución de la batería de Windows con la revisión `62c55218ac78193878c36aadc55cf278905a0b6b` (etapa 7C,
conservada en el pre-release `baseline-62c5521-2026-12-28`). Es el resultado de una sola máquina virtual y una sola
revisión. No es una certificación del programa en Windows, ni una auditoría independiente, ni cambia el alcance activo,
que sigue siendo Linux. No se modificó ninguna prueba ni ningún archivo del proyecto (54 archivos `.py` antes y después,
sin cambios). Una omisión no es una aprobación.

## Identidad y entorno

| Campo | Valor observado |
|---|---|
| Revisión | `62c55218ac78193878c36aadc55cf278905a0b6b` |
| Núcleo SHA-256 | `67af96742bbe0d0f23796411a068aa0c3f834326e6ae4df48f5154fa92a5d278` (calculado, archivo `.sha256` y valor esperado coinciden) |
| Sistema | Microsoft Windows Server 2025 Standard Evaluation 10.0.26100 (compilación 26100), x64, máquina virtual; Python informa `Windows-10-10.0.26100-SP0` |
| Memoria y disco | 5,99 GB de memoria; 110,4 GB libres en un volumen NTFS |
| Sesión | Administrador (sesión elevada) |
| PowerShell | 5.1.26100.1 |
| Python | CPython 3.10.11 (python.org); el instalador tenía firma Authenticode válida de la Python Software Foundation y el MD5 obtenido coincidió con el publicado |
| Paquetes | Instalados desde `requirements.txt` con pip 26.3.1: bip-utils 2.14.1, cryptography 51.0.1 y mnemonic 0.21; 21 paquetes en total, los esperados; `pip check` sin problemas |
| Configuración regional | Páginas de códigos 437 (consola) y 1252 (ANSI); `stdout` y codificación preferida `cp1252`; `PYTHONUTF8` desactivado |
| Herramientas | Java, `javac`, Node y Git ausentes; PowerShell y WSL presentes |
| Capacidades | Enlaces duros, enlaces simbólicos y `fsync` disponibles; no existe `fork`; el modo `0o600` no se respeta (se observa `0o666`) |
| Código | ZIP de GitHub de la revisión fija, sin Git; su SHA-256 es solo informativo, no un valor de referencia |
| Inicio y fin | 2026-12-28T15:31:07 a 15:37:03, hora de la máquina virtual |

## Procedimiento

La ejecución usó un kit de PowerShell y Python escrito para esta máquina y fuera del repositorio; depende de la versión
de Windows, así que no se distribuye. Se identifica solo por sus hashes SHA-256 (el ZIP del kit se comprobó contra el
valor indicado antes de usarlo):

| Archivo del kit | SHA-256 |
|---|---|
| ZIP del kit | `3c5d24ed1c838e4fd907a68953fe842b78ba07dbdeedb0c0cbfde2f771237afc` |
| `01_preparar_entorno.ps1` (versión 3-7C) | `f946cc4c4eb6524625b7e6cc9a9a8f3567f4ebca184a393dd1905185cb7d752f` |
| `02_ejecutar_bateria.ps1` (versión 1-7C) | `9e7f5e601101b178d54877c25c31f0726a97d7e2437b220f3eccb91d50171e85` |
| `03_recopilar_resultados.ps1` | `b31e733f47f5a9d93c391b2ca23bdef79f019026e3c7dd3ab442fef03f610577` |
| Ejecutor del kit (`runner_windows_7C.py`) | `69226be3846ca5f871bf9ee6ce7f3e373fe52fd287d96b6fe128477b7e0a0987` |

Las fases (A a G) terminaron todas:

- A: capacidades del sistema de archivos y de la plataforma.
- B: comprobaciones que no son `unittest`.
- C: 36 suites de `test/`, cada una en un proceso aparte con el Python del entorno virtual.
- D: repetición aislada de 295 métodos que no figuraban como correctos en la ejecución de la suite.
- E: 15 métodos omitidos, ejecutados con la omisión desactivada.
- F: 59 métodos con fallo reproducido, repetidos con UTF-8 y dos veces más.
- G: batería integrada del proyecto, solo como registro.

Las salidas completas se conservaron fuera del repositorio: 559 archivos, con sumas SHA-256 y un ZIP de resultados de
SHA-256 `015a17edbea5accfffcf5eeafe309e404408e211a93115204c599089b3bdfd1f`. El script de recopilación falló al copiar a
una unidad extraíble (`The path is not of a legal form`, probablemente por el formato de la unidad indicada) y la copia se hizo a mano.

## Comprobaciones previas (fase B)

Las siete pasaron: checksum del núcleo, sintaxis de los 54 archivos `.py`, ayuda de la CLI, vectores BIP39,
`pip check`, la comprobación de que la edición en la misma terminal solo existe en Linux y el rechazo de la ejecución
interactiva sin un TTY (código 1, el esperado).

## Resultados por suite (fase C)

| Suite | Código | Métodos | Estado por método | Segundos |
|---|---:|---:|---|---:|
| test_cifrado_report.py | 0 | — | no es `unittest` | 6,2 |
| test_coherencia_modos.py | 0 | 10 | 10 correctos | 1,6 |
| test_contenedor_report.py | 0 | 18 | 18 correctos | 2,4 |
| test_edicion_en_terminal.py | 0 | 45 | 42 correctos, 3 omitidos | 1,9 |
| test_ejecutar_bateria_local.py | 1 | 34 | 32 correctos | 4,1 |
| test_entrada_revisable.py | 0 | 34 | 34 correctos | 1,3 |
| test_entrada_segura.py | 0 | — | no es `unittest` | 1,0 |
| test_entropy_cli_integration.py | 0 | 18 | no registrado | 1,0 |
| test_entropy_combiner.py | 0 | 25 | no registrado | 0,2 |
| test_entropy_coordinator.py | 0 | 16 | no registrado | 0,1 |
| test_entropy_generation.py | 0 | 15 | no registrado | 0,2 |
| test_entropy_generation_bip39.py | 0 | 6 | no registrado | 0,7 |
| test_entropy_integration.py | 0 | 14 | no registrado | 0,3 |
| test_entropy_java_inspection.py | 1 | 14 | no registrado | 0,3 |
| test_entropy_java_provider.py | 0 | 11 | no registrado | 0,2 |
| test_entropy_node_inspection.py | 1 | 18 | no registrado | 0,8 |
| test_entropy_node_selection.py | 0 | 14 | no registrado | 1,1 |
| test_entropy_policy.py | 0 | 14 | no registrado | 0,1 |
| test_entropy_process_runner.py | 0 | 18 | no registrado | 0,2 |
| test_entropy_python_helpers.py | 0 | 14 | no registrado | 0,2 |
| test_entropy_python_real.py | 0 | 5 | no registrado | 0,3 |
| test_entropy_webcrypto_provider.py | 0 | 14 | no registrado | 0,3 |
| test_escritura_report.py | 0 | 30 | 23 correctos, 7 omitidos | 6,3 |
| test_huellas_y_scan.py | 0 | 15 | 15 correctos | 1,9 |
| test_inspeccionar_reporte_cifrado.py | 1 | 71 | 69 correctos | 19,5 |
| test_integridad_auxiliares.py | 1 | 37 | no registrado | 1,5 |
| test_lectura_temporizada.py | 0 | 5 | 5 omitidos | 0,2 |
| test_legacy_bip32_report.py | 0 | 41 | 41 correctos | 11,5 |
| test_passphrase_generada.py | 0 | 46 | 46 correctos | 1,3 |
| test_perfil_pagos_silenciosos.py | 0 | 8 | 8 correctos | 1,5 |
| test_pregunta_pagos_silenciosos.py | 0 | 10 | 10 correctos | 1,1 |
| test_preparar_runtimes_entropy.py | 1 | 35 | no registrado | 2,8 |
| test_regresion_vectores_ultima_palabra.py | 0 | 9 | 9 correctos | 1,0 |
| test_revision_integral_report.py | 1 | 43 | 41 correctos, 2 con error | 6,2 |
| test_silent_payments.py | 0 | 14 | 14 correctos | 2,6 |
| test_ux_terminal_report.py | 1 | 22 | 21 correctos, 1 con fallo | 5,0 |

«No registrado» significa que el ejecutor no capturó el estado de cada método en esa suite. Una suite con código 0
no tiene fallos, pero esos datos no distinguen un método ejecutado de uno omitido. Las suites de proveedores reales
(`entropy_generation_bip39`, `entropy_integration`, `entropy_java_provider`, `entropy_process_runner`,
`entropy_python_real` y `entropy_webcrypto_provider`) terminan en 0,2 a 0,7 s, bastante menos que en
Linux, y se omitieron por completo el 15 de diciembre; no aportan evidencia en Windows. `lectura_temporizada` omite
sus 5 métodos.

## Conclusión por método (fases D a F)

El ejecutor clasificó 745 registros, que incluyen dos scripts que no son suites de `unittest`:

| Conclusión | Métodos |
|---|---:|
| Pasa en la suite | 435 |
| Falla de forma estable (suite, aislado, UTF-8 y repeticiones) | 47 |
| Sin estado en la suite y pasa aislado | 248 |
| Omitido y falla al forzarlo | 12 |
| Omitido y pasa al forzarlo | 3 |

Los 248 métodos «sin estado» no son fallos: están, casi todos, en suites que terminaron con código 0 sin registrar el
estado por método. Tampoco prueban que se ejecutaran con un proveedor real.

## Etapa 7C y entrada revisable en Windows

- La comprobación de que la edición en la misma terminal solo se activa en Linux pasa, y `test_20` de
  `test_edicion_en_terminal.py` también. En Windows `V` sigue siendo de solo lectura, como en la 7B.
- `test_edicion_en_terminal.py`: 42 métodos correctos y 3 omitidos (`PosixKeysTests`, sin `pty` ni `termios`); los tres
  pasan si se fuerzan. Ese resultado no ejercita una consola real de Windows, donde la edición no está activada.
- `test_entrada_revisable.py` (34 métodos) y `test_passphrase_generada.py` (46) pasan.
- Pasan también las suites de BIP32 legacy (41), huellas y claves de escaneo (15), pagos silenciosos (14), perfil de
  pagos silenciosos (8), pregunta de pagos silenciosos (10), coherencia de modos (10), contenedor (18) y regresión de
  la última palabra (9).

## Fallos estables (47 métodos)

| Suite y pruebas | Causa observada | Clasificación |
|---|---|---|
| `ejecutor_bateria`, `test_25_unsafe_target_rejected` (1) | `Path('/outside.py')` no es absoluta en Windows y no se lanza `ConfigurationError` | Limitación del código en Windows (igual que el 15 de diciembre) |
| `inspector`, `test_64_external_editor_permissions_and_cleanup` (1) | El modo `0o600` de `os.open` se ignora (`0o666` frente a `0o600`) | Limitación del código en Windows (igual que el 15 de diciembre) |
| `revision_integral`, `test_14_unix_timed_reader_with_real_pipe` (1) | `select.select` solo admite sockets en Windows (`WinError 10038`) | Prueba específica de POSIX |
| `revision_integral`, `test_27_default_vectors_outside_project_directory` (1) | Error al limpiar el directorio temporal (`RecursionError` en la limpieza; el 15 de diciembre fue `WinError 32`) | Construcción de la prueba |
| `ux_terminal_report`, `test_13_main_keeps_processing_order_and_final_path` (1) | La prueba espera `output/final_003.json`; el programa imprime la ruta con `\` | La prueba fija el separador de POSIX |
| `entropy_java_inspection` (2) | `WinError 193` al lanzar un ejecutable ficticio; una llamada a `run` que no debía ocurrir | Ejecutables ficticios de estilo Linux (por el error) |
| `entropy_node_inspection` (7) | Seis con «Ruta de Node.js no absoluta» (datos de prueba como `/usr/bin/node`) y una con `WinError 193` | Datos de prueba y ejecutables ficticios de POSIX |
| `integridad_auxiliares` (16) | Se informa «Java no respondió a la consulta de versión»; el código de la prueba fabrica `java` y `node` como scripts de Python con línea shebang y modo `0o755`, que Windows no puede lanzar | Ejecutables ficticios de estilo Linux (causa probable, sin diagnóstico de confirmación) |
| `preparar_runtimes_entropy` (17) | Códigos de salida 3 o 1 en lugar de 0, `config.java.is_absolute()` falso y mensajes esperados ausentes | Rutas de Linux fijadas en la configuración y simulaciones de POSIX; inferencia, no se analizó su código |

La VM no tiene Java, Node ni `javac`, pero ese dato no explica por sí solo los fallos de `integridad_auxiliares` ni de
`preparar_runtimes_entropy`, cuyas pruebas no usan los runtimes reales.

## Omitidos que fallan al forzarlos (12 métodos)

- `escritura` (7): `test_07`, `test_08`, `test_20`, `test_28`, `test_29` y `test_30` dependen de modos y permisos
  POSIX (`0o600`, `0o700`, `PermissionError` en un directorio no escribible); la sesión era de administrador. `test_12`
  usa `fork`, que no existe en Windows.
- `lectura_temporizada` (5): `pty` no existe en Windows (`NameError`). Es el lector con plazo de Linux; el de Windows
  no se prueba aquí.

## Batería integrada (fase G)

`test/ejecutar_bateria_local.py` terminó con código 1 en 26,4 s y vio 7 etapas; los archivos protegidos no cambiaron.
Es coherente con el 15 de diciembre, cuando la batería se detuvo en la etapa 07 por `test_13`. En esta corrida no se
analizó qué prueba la detuvo.

## Sin evidencia en Windows real

- El lector con plazo de Windows (`_read_line_with_timeout_windows`) y los plazos de 360 segundos de los menús.
- Java, Node, el ejecutor de procesos y la generación redundante (suites omitidas por completo).
- La entrada revisable y la edición en una consola real de Windows: no se hicieron ensayos manuales.
- Una sesión sin privilegios de administrador.

## Alcance y límites

- Una sola máquina virtual, una revisión fija y una ejecución completa de las siete fases.
- Un código 0 solo cubre las suites ejecutadas; «no registrado» y «omitido» no son una aprobación.
- Pendiente, sin fecha: ensayos manuales en Windows y, solo si hiciera falta, un diagnóstico con Java y Node reales o
  con ejecutables ficticios aptos para Windows. Son referenciales: el comportamiento real depende del equipo de quien
  ejecute el programa.
- No se declara soporte nuevo de Windows ni de macOS.
