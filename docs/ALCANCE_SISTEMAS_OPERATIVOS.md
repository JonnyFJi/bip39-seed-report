# Alcance por sistema operativo

Revisión: 30 de diciembre de 2026. Proyecto educativo y experimental, sin auditoría independiente para custodia o producción.
Este documento fija qué sistemas prueba el mantenedor, qué evidencia existe fuera de Linux y qué copias del código se conservan.

## Decisión

- Linux es el único sistema operativo que el mantenedor prueba y mantiene. La referencia vigente es una batería local en Linux con
  CPython 3.13.18 (40 etapas, 799 métodos, inventario del núcleo 184/184, código final 0; 30 de diciembre de 2026).
- Windows y macOS no se prueban y no se declara soporte para ellos. Cualquier uso o prueba fuera de Linux queda en manos de quien
  ejecute el programa, bajo su responsabilidad.
- El mantenedor no prevé repetir ensayos en Windows ni en macOS.

## Motivos

- Windows: los ensayos se hicieron en máquinas virtuales. A medida que el script crece, ejecutar la batería y resolver fallos en una
  VM resulta más complejo y menos concluyente; un diagnóstico preciso del funcionamiento en Windows exigiría una máquina con una
  instalación final de Windows, no una VM.
- macOS: el mantenedor no dispone de un macOS ni de una máquina virtual que pueda ejecutarlo, así que no puede probarlo.
- Expectativa sin comprobar: por su parentesco con Linux (ambos son sistemas tipo Unix), el mantenedor considera probable que gran
  parte del programa funcione en macOS. Es una hipótesis, no un resultado: no hay ninguna ejecución registrada, el inspector y la
  edición en la misma terminal están limitados a Linux, y la configuración del modo redundante fija rutas de Linux para Java y Node.

## Evidencia histórica en Windows

Son resultados de una sola máquina y una sola revisión cada uno. No certifican el programa actual ni amplían el alcance.

| Comunicado | Entorno | Versión ensayada | Resultado |
|---|---|---|---|
| 22 de octubre de 2026 | Windows 10 Home x64 (10.0.19045), Python 3.10.11; el entorno se preparó para un laboratorio en máquina virtual, según el contexto comunicado | Script con SHA-256 `df80621c8a2f2adef15c370783319c88ba4593f31ed92c03c08a0d5248cc9d3f` (escritura con enlaces duros) | Pasaron los 24 vectores BIP39, las 12 comprobaciones de cifrado, la entrada segura y los 18 métodos del contenedor. La suite de escritura aprobó 10 de 15 métodos y omitió 5 (permisos POSIX, enlaces simbólicos y `fork`), sin fallos. En la verificación manual hubo 17 exportaciones y 14 verificaciones posteriores satisfactorias; tres exportaciones no tienen verificación posterior visible. |
| 15 de diciembre de 2026 | Windows Server 2025 Standard Evaluation 10.0.26100, x64, máquina virtual, Python 3.10.11 | Revisión `7bb5a259`, núcleo `3fb1c607…` | Con fallos y causas documentadas: dos limitaciones del código en Windows y suposiciones de POSIX en las pruebas. La batería integrada se detuvo en la etapa 07. |
| 28 de diciembre de 2026 | Windows Server 2025 Standard Evaluation 10.0.26100, x64, máquina virtual, Python 3.10.11 | Revisión `62c55218ac78193878c36aadc55cf278905a0b6b`, núcleo `67af9674…` | 435 métodos pasan, 47 fallan de forma estable, 12 omitidos fallan al forzarlos y 3 pasan. La batería integrada se detuvo tras 7 etapas. Detalle en `test/RESULTADOS_WINDOWS_SERVER_2025_2026-12-28.md`. |

Los tres resultados son de versiones distintas y no son comparables entre sí (véase la sección siguiente). No hay ninguna ejecución
registrada en macOS.

## Por qué los resultados de Windows 10 y de Windows Server no son comparables

Las ejecuciones en Windows Server 2025 (15 y 28 de diciembre) probaron versiones del script con funciones que no existían en la versión
ensayada en Windows 10 el 22 de octubre: la integración de entropy con proveedores Java y Node y su comprobación de integridad, el
inspector, el ejecutor de baterías, las claves extendidas importadas, la passphrase generada, el perfil de Bitcoin Core, los pagos
silenciosos (BIP-352), las huellas, la entrada revisable y, solo en la ejecución del 28 de diciembre, la edición en la misma terminal.
Eso limita lo que se puede concluir:

- **No se puede separar la causa.** Un fallo en Windows Server puede venir del sistema (Windows Server 2025 frente a Windows 10 Home),
  del código añadido desde octubre o de pruebas escritas con supuestos de Linux. No hay ninguna ejecución de la versión de octubre en
  Windows Server ni de una versión reciente en Windows 10, así que ningún par de resultados aísla una sola variable.
- **Las pruebas no son las mismas.** En octubre se ejecutaron los 24 vectores BIP39, el cifrado, la entrada segura, el contenedor y la
  escritura (15 métodos), más la verificación manual de exports. El 28 de diciembre se ejecutaron 36 suites (31 el 15 de diciembre) y la
  de escritura pasó de 15 a 30 métodos. La mayoría de los fallos de diciembre están en suites que no existían el 22 de octubre o que
  entonces no se ejecutaron (Java, Node, `integridad_auxiliares`, `preparar_runtimes_entropy`, el ejecutor, el inspector y la interfaz
  de terminal), por lo que su resultado no dice nada sobre si la versión de octubre habría pasado en Windows Server.
- **Dónde sí se solapan, no hay fallos.** Las suites del contenedor (18 métodos) y de cifrado, entrada segura y escritura (con sus
  omisiones) terminaron sin fallos tanto en octubre como en diciembre. Es una coincidencia parcial: la suite de escritura es distinta y
  el código de las dos versiones también.
- **Las dependencias cambiaron.** En octubre se usaron `bip-utils` 2.9.3 y `cryptography` 44.0.3; el 28 de diciembre, `bip-utils` 2.14.1
  y `cryptography` 51.0.1, instaladas desde `requirements.txt` (la lista del 15 de diciembre quedó en un `pip freeze` local fuera del
  repositorio). Lo que pasó con las versiones anteriores no cubre las nuevas.
- **El método de ejecución cambió.** En octubre se lanzaron comandos a mano en PowerShell, sin registrar la versión de PowerShell ni el
  sistema de archivos, y el entorno de laboratorio no certifica el hipervisor. El 28 de diciembre se usó un kit que ejecuta cada suite por
  separado, repite aislados los métodos que no pasan y fuerza los omitidos. En varias suites de esa ejecución el kit no registró el
  estado por método (248 métodos sin estado), y un código 0 allí no distingue un método ejecutado de uno omitido.
- **Una omisión no es una aprobación.** Los métodos omitidos de octubre (permisos POSIX, enlaces simbólicos y `fork`) y los de
  diciembre no aportan evidencia; el 28 de diciembre, 12 de los omitidos fallaron al forzarlos.

En conjunto: el resultado de octubre dice que una versión temprana pasó las suites que se le aplicaron en una máquina. Los de diciembre
dicen que una versión reciente tiene fallos documentados. Los registros los clasifican sobre todo como limitaciones del código en
Windows y suposiciones de Linux en las pruebas, pero esa clasificación no se confirmó con nuevas ejecuciones. Ninguno de los resultados
permite afirmar que el programa actual funcione o falle en Windows, ni que los fallos sean regresiones del código.

## Causa probable de los fallos de diciembre

Es una lectura del código de las pruebas, no un diagnóstico confirmado con una nueva ejecución:

- Las pruebas de `integridad_auxiliares` y `preparar_runtimes_entropy` crean `java`, `node` y `javac` falsos como scripts con línea
  shebang y `chmod 0o755`. Windows no puede lanzarlos (`WinError 193`) y el código informa que Java no respondió a la consulta de
  versión. En `integridad_auxiliares`, 16 de las 37 pruebas llaman a `Project.check()`, que ejecuta esos falsos; el registro de
  Windows cuenta 16 fallos en esa suite.
- La configuración real del modo redundante fija rutas de Linux para Java y Node, de modo que `config.java.is_absolute()` es falso
  en Windows.
- Otras causas ya registradas: `select.select` solo admite sockets en Windows, separadores de ruta fijados con `/`, el modo
  `0o600` que Windows no respeta y `fork` y `pty`, que no existen allí.

## Copias conservadas como pre-release

Cada pre-release incluye un ZIP de fuentes, `SHA256SUMS`, su firma y `VALIDACION_RELEASE.md`, con el procedimiento de verificación.

| Etiqueta | Commit | Contenido |
|---|---|---|
| `baseline-5-2026-11-14` | `329a9af4108aa6a1e3ff442481536aa15e5b3e0f` | Versión de cinco direcciones por familia |
| `baseline-68d3a92-2026-11-26` | `68d3a92204c12e806fdfd6fffdd6608ba9cff0ca` | Base previa a T01 y T02 |
| `baseline-62c5521-2026-12-28` | `62c55218ac78193878c36aadc55cf278905a0b6b` | Base previa a BIP-85; es la revisión ensayada en Windows Server 2025 el 28 de diciembre |

La versión ensayada en Windows 10 en octubre se identifica por su SHA-256, no por una etiqueta; no se afirma que coincida con ninguna de
estas copias. Las copias conservan el código, no garantizan que los runtimes y las dependencias sigan disponibles.

## Si se usa fuera de Linux

1. Descargar una copia conservada y verificar la firma y las sumas como indica su pre-release, o usar la revisión que se quiera
   probar y anotar su hash.
2. Preparar un entorno nuevo con `requirements.txt` y ejecutar `pip check` y las suites que interesen.
3. Registrar el sistema y su versión, la arquitectura, Python, las versiones de `mnemonic`, `bip-utils`, `cryptography` y `pip`,
   la terminal, las suites ejecutadas y los fallos. No registrar seeds, mnemonics, claves ni reportes cifrados.
4. Tratar una omisión como falta de evidencia, no como aprobación.

Esos resultados son del usuario y no se incorporan como soporte del proyecto.

## Límites

- Las pruebas de Linux no sustituyen a las de otro sistema, ni al revés.
- La edición del valor en la misma terminal (etapa 7C) existe solo en Linux; en Windows y macOS la opción `V` es de solo lectura.
- La rama de Windows del ejecutor de baterías (`proc.kill()`) y el lector con plazo de Windows no se probaron.
- Ninguno de estos registros es una auditoría independiente ni una recomendación para custodiar fondos.

Este texto se redactó con la asistencia de un asistente de IA; el mantenedor lo revisa.
