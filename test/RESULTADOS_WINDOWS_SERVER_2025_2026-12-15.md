# Resultados en Windows Server 2025 — 15 de diciembre de 2026

Registro de la primera ejecución de la batería del proyecto en Windows con la revisión
`7bb5a259f26525e88dae239df48b00ee6edc2c92`. Es el resultado de una sola máquina virtual y una sola
revisión. No es una certificación del programa en Windows, ni una auditoría independiente, ni cambia
el alcance activo, que sigue siendo Linux. No se modificó ninguna prueba ni ningún archivo del proyecto.

## Identidad y entorno

| Campo | Valor observado |
|---|---|
| Revisión | `7bb5a259f26525e88dae239df48b00ee6edc2c92` |
| Núcleo SHA-256 | `3fb1c607934870f41b76051f132232a2d0d43cbfe7d29a56533eed8f15f7ab75` |
| Sistema | Microsoft Windows Server 2025 Standard Evaluation 10.0.26100 (compilación 26100), x64, máquina virtual QEMU |
| Procesador y memoria | Intel Core i5-6600, 2 procesadores lógicos asignados, 3,99 GB |
| Python | CPython 3.10.11 (MSC v.1929, AMD64) |
| Configuración regional | en-US; páginas de códigos 437 (consola) y 1252 (ANSI); `PYTHONUTF8` desactivado |
| Control de aplicaciones | `systeminfo` informa «App Control for Business policy: Enforced» y la directiva de modo usuario desactivada |
| Inicio de la batería (UTC) | 2026-12-15T19:51:48Z |
| Batería de referencia | `bateria_20261215_195146` |

## Procedimiento

La ejecución usó scripts de PowerShell escritos para esta máquina y fuera del repositorio. Dependen de la versión
de Windows y de su política de control de aplicaciones, por lo que no se distribuyen. Como en el ensayo de Windows
10 Home, el registro identifica el sistema, el intérprete y la revisión, y los comandos reproducibles son los de
[docs/INSTALACION_WINDOWS.md](../docs/INSTALACION_WINDOWS.md). Los scripts se identifican solo por su hash:

| Script | SHA-256 |
|---|---|
| `01_preparar_entorno.ps1` | `5b31a8d575097a188ef845865ccdc8450f470fa87cb5e7bf3d6bda86b6da2910` |
| `02_ejecutar_bateria.ps1` (versión 3) | `d851d454627b099433a9aacf271d13e862bb26b4cb49f08e03c6dd1c91cce2e7` |
| `03_recopilar_resultados.ps1` (versión 1) | `8a9626d81c34a431b635c8323a12275e5021025e4256ef9756a6abb2fdbc636f` |

Cada suite se ejecutó en un proceso aparte con el Python del entorno virtual del proyecto. Las suites individuales
pueden reproducirse con los comandos de la sección 4 de la guía. Grupos de la ejecución:

- R (referencia), E (ampliada) y X (exploratoria): cuentan para el código final; plazo de 900 s por suite.
- T (solo registro): el resto de las suites de `test/` y la batería integrada; plazo de 300 s por suite. Sus
  resultados no cambian el código de salida.

El script compara el inventario de archivos `.py` antes y después: 45 archivos en ambos casos, sin cambios.
Las salidas completas de cada suite se conservaron fuera del repositorio, con sumas SHA-256 comprobadas tras
copiarlas (146 archivos). Las dos corridas anteriores de la misma sesión, con los grupos R y E, se
conservaron aparte como evidencia de repetición; este documento no las compara línea a línea.

## Resultados por suite

| Suite | Grupo | Estado | Métodos | Omitidos | Segundos |
|---|---|---|---:|---:|---:|
| vectores_bip39 | R | PASA | 0 | 0 | 1,4 |
| py_compile | R | PASA | 0 | 0 | 0,3 |
| cifrado | R | PASA | 0 | 0 | 7,3 |
| contenedor | R | PASA | 18 | 0 | 4,7 |
| entrada_segura | R | PASA | 0 | 0 | 2,0 |
| escritura | R | PASA_CON_OMISIONES | 15 | 5 | 4,0 |
| legacy_bip32 | E | PASA | 41 | 0 | 16,5 |
| regresion_ultima_palabra | E | PASA | 9 | 0 | 2,7 |
| inspector_simulado | E | FALLA | 68 | 0 | 26,4 |
| ejecutor_bateria | E | FALLA | 33 | 1 | 6,3 |
| passphrase_generada | X | PASA | 46 | 0 | 5,7 |
| revision_integral | X | FALLA | 39 | 0 | 11,5 |
| entropy_policy | X | PASA | 14 | 0 | 1,1 |
| entropy_combiner | X | PASA | 25 | 0 | 2,1 |
| entropy_coordinator | X | PASA | 13 | 0 | 1,1 |
| entropy_generation | X | PASA | 15 | 0 | 1,3 |
| entropy_cli_integration | T | PASA | 17 | 0 | 2,7 |
| entropy_generation_bip39 | T | PASA_CON_OMISIONES | 6 | 6 | 1,6 |
| entropy_integration | T | PASA_CON_OMISIONES | 14 | 14 | 1,2 |
| entropy_java_inspection | T | PASA | 8 | 0 | 1,1 |
| entropy_java_provider | T | PASA_CON_OMISIONES | 10 | 10 | 1,2 |
| entropy_node_inspection | T | FALLA | 13 | 0 | 2,3 |
| entropy_node_selection | T | PASA_CON_OMISIONES | 14 | 1 | 1,4 |
| entropy_process_runner | T | PASA_CON_OMISIONES | 18 | 18 | 1,4 |
| entropy_python_helpers | T | PASA | 14 | 0 | 1,2 |
| entropy_python_real | T | PASA_CON_OMISIONES | 5 | 5 | 0,7 |
| entropy_webcrypto_provider | T | PASA_CON_OMISIONES | 13 | 13 | 1,2 |
| lectura_temporizada | T | PASA_CON_OMISIONES | 5 | 5 | 1,2 |
| preparar_runtimes_entropy | T | FALLA | 22 | 0 | 5,4 |
| ux_terminal_report | T | FALLA | 22 | 0 | 7,4 |
| bateria_integrada | T | FALLA | 0 | 0 | 27,2 |

- Grupos R, E y X: 12 suites pasan, 1 pasa con omisiones y 3 fallan. Código final 1.
- Grupo T: 3 pasan sin omisiones, 8 pasan con omisiones y 4 fallan.
- Siete suites del grupo T se omitieron por completo (todos sus métodos): `entropy_generation_bip39`,
  `entropy_integration`, `entropy_java_provider`, `entropy_process_runner`, `entropy_python_real`,
  `entropy_webcrypto_provider` y `lectura_temporizada`. No aportan evidencia en Windows.
- `escritura` omite 5 de 15 métodos, el mismo reparto (10 aprobados y 5 omitidos) que registra el ensayo
  histórico en Windows 10 Home.
- «Métodos 0» significa que la suite no usa `unittest` o no es una suite.

## Fallos y causas

Las causas se identificaron con los tracebacks de cada suite; la de `preparar_runtimes_entropy` es una
inferencia y no se analizó su código.

| Suite y prueba | Causa observada | Clasificación |
|---|---|---|
| `ejecutor_bateria`, `test_25_unsafe_target_rejected` | `Path('/outside.py').is_absolute()` es falso en Windows y la ruta se resuelve como `C:\outside.py` | Limitación del código en Windows |
| `inspector_simulado`, `test_64_external_editor_permissions_and_cleanup` | El modo `0o600` pasado a `os.open` se ignora; `os.stat` informa `0o666` | Limitación del código en Windows |
| `revision_integral`, `test_14_unix_timed_reader_with_real_pipe` | `select.select` solo admite sockets en Windows (`WinError 10038`) en `_read_line_with_timeout_unix` | Prueba específica de POSIX |
| `revision_integral`, `test_27_default_vectors_outside_project_directory` | El cuerpo de la prueba se ejecutó; el error aparece al borrar el directorio temporal que es el directorio actual (`WinError 32`) | Construcción de la prueba |
| `ux_terminal_report`, `test_13_main_keeps_processing_order_and_final_path` | La prueba espera `output/final_003.json`; el programa imprime `output\final_003.json` | La prueba fija el separador de POSIX |
| `entropy_node_inspection` (6 pruebas) | Datos de prueba como `/usr/bin/node` no son rutas absolutas en Windows; el código las rechaza | Datos de prueba de POSIX |
| `preparar_runtimes_entropy` (8 pruebas) | Las pruebas simulan compilación y ejecutables al estilo Linux | Dependencia de POSIX probable |

## Limitaciones del código en Windows

1. **Validación de rutas de la batería.** En Windows, `Path('C:/x') / Path('/outside.py')` da `C:\outside.py`, por
   lo que `validate_configuration` en `test/ejecutar_bateria_local.py` no rechaza una ruta que en POSIX sí
   rechaza. El impacto es bajo porque las etapas de la batería son constantes.
2. **Permisos de la copia temporal del editor externo.** El modo `0o600` no tiene efecto en Windows, así que la
   protección de ese temporal solo existe en POSIX. El inspector está limitado a Linux y su CLI rechaza Windows.

## Batería integrada

`test/ejecutar_bateria_local.py` se ejecutó como suite del grupo T. Las etapas 04 a 06 terminaron con éxito
(la 05 con omisiones) y la etapa 07 (`ux`) falló por `test_13`, arriba descrita. La batería se detiene en el
primer fallo, por lo que las etapas posteriores no se ejecutaron. Alcanzó 54 de 111 funciones del núcleo y
conservó sin cambios los archivos protegidos. Código final 1. Salida conservada en `bateria_local_y41fwos9`.

## Sin evidencia en Windows real

- `lectura_temporizada` se omite por completo. El lector con plazo de Windows
  (`_read_line_with_timeout_windows`) solo se ha ejercitado con una simulación de `msvcrt` en Linux; los plazos
  de 360 segundos de los menús no se han probado en una consola real de Windows.
- Las suites del grupo T omitidas no comprueban Java, Node ni el ejecutor de procesos en Windows.

## Alcance y límites

- Una sola máquina virtual, una revisión fija y una ejecución completa con los cuatro grupos.
- Un código 0 solo cubre las suites ejecutadas; una omisión no es una aprobación.
- Los fallos del grupo T no se analizaron todos a fondo y no cambian el código final.
- No se ensayó la generación, el modo redundante, Java ni Node en Windows.
- No se declara soporte nuevo de Windows ni de macOS.
- Esta es la única ejecución registrada en Windows Server 2025; las comprobaciones adicionales quedan diferidas a quien use el programa en su versión de Windows.
