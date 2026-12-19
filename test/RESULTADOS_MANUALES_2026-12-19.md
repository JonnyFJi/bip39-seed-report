# Ensayos manuales — revisión `a9e1a4f`, 19 de diciembre de 2026

Registro de siete ensayos manuales ejecutados por el mantenedor sobre `main` en el commit `a9e1a4f` (PR #90). El
núcleo
tiene SHA-256 `db649d9e0b3563ea061aa9b6bfa469e0b9328476b60d4380e9455682a2953d8d` y `sha256sum -c
bip39_seed_report.py.sha256` informó «La suma coincide» antes de empezar.
Entorno: Linux, Python 3.10.12, `.venv-verificacion`, testnet y material generado en una carpeta temporal.

La batería automática de la misma revisión (`output/bateria_local_im3n9tt8`) terminó con 30 etapas, 607 métodos,
inventario
112/112, 57 archivos protegidos conservados y código 0. Este documento es un registro aparte: `manual_terminal_tests`
permanece pendiente en su `resumen.json`, por diseño, y no se modifica para incorporar estos resultados.

## Resultados

| Ensayo | Resultado observado | Código |
|---|---|---|
| 1. Carpeta de salida nueva (`umask 022`) | `nueva` 755 (intermedia), `salida` 700 (final), `reporte.json` 600 | 0 |
| 1b. Carpeta existente (755) | La carpeta conserva 755; el reporte queda en 600 | 0 |
| 2. `entropy_cli_support.py` ausente, modos `redundant` y `current` | Mensaje «Faltan modulos de la generacion de entropy; operacion detenida.» y «No se exportó ningún resultado.»; sin traceback; no se creó la carpeta de salida | 1 |
| 3. Generación `redundant` + verificador de laboratorio | Modo ejecutado redundante, método SHA-512 con codificación de campos, cuatro proveedores aceptados y utilizados; verificador: «OK: export autenticado; BIP39, seed y estructura de derivaciones verificados sin imprimir secretos» | 0 |
| 4. Generación `current` + verificador | Modo «actual solicitado directamente», `os.urandom`, solo `python_os` utilizado y los otros tres no intentados; verificador con el mismo OK | 0 |
| 5. Auxiliar alterado en una copia desechable | Base: cuatro proveedores `[OK]`. Con `webcrypto_provider.cjs` modificado: `javascript_webcrypto` aparece como `[OMITIDO]` por no coincidir con `entropy_helpers.sha256`; los otros tres siguen `[OK]` | 0 y 3 |
| 6. Inspector, opciones 1, 3 y 4 | Opción 1: «OK: reporte autenticado», sin imprimir contenido privado. Opción 3: pide confirmación antes de la contraseña, revela y termina. Opción 4: confirmación gráfica, visor de solo lectura y terminación al cerrarlo | — |
| 7. Passphrase generada en modo interactivo | Ver abajo | — |

### Ensayo 5: generación con el proveedor omitido

En la copia con el auxiliar alterado, la generación `redundant` mostró «AVISO: javascript_webcrypto omitido antes de
ejecutarse: entropy_helpers/webcrypto_provider.cjs no coincide con entropy_helpers.sha256.» y continuó con tres
proveedores (`python_os`, `java_secure_random`, `python_secrets`). El resumen indicó «Modo ejecutado: redundante»,
`javascript_webcrypto: no disponible; omitido` y «AVISO: se continuo sin los proveedores fallidos indicados.». El
reporte registra el proveedor como omitido y fallido, con estado `unavailable`, y la política
`redundant-with-os-backup-and-java-pair-v1`. Las opciones 1, 3 y 4 del ensayo 6 se ejecutaron sobre ese reporte, con
el
inspector de la copia.

### Ensayo 7: passphrase generada

- El menú ofrece passphrase propia, generada de 6, 8, 10 o 12 palabras, o ninguna. Se eligió la de 6 palabras (66
  bits).
- Una opción inválida en el submenú produce «Opción inválida. Opciones válidas: 1, 2, 3, 4, Q» y vuelve a preguntar.
- La comprobación pide reescribir la passphrase completa dos veces sin eco; con coincidencia aparece «Comprobación
  correcta».
- Con una equivocación deliberada, el programa informa «Lo escrito no coincide» y ofrece Reescribir, Ver otra vez («2
  restantes», luego «1 restantes») o Cancelar. Tras agotar las vistas solo quedan Reescribir y Cancelar.
- El resumen indica «Passphrase BIP39: utilizada (generada por el script; no se guarda en el reporte)».
- Los reportes sucesivos con el mismo destino se publicaron como `reporte.json`, `reporte001.json` y
  `reporte002.json`.

## Límites

- Ensayos de una sola máquina y una revisión; no certifican otros equipos, versiones ni plataformas.
- No se repitieron la opción 2 (ventana temporal) ni la opción 5 (editor externo) del inspector, ni los plazos de 360
  segundos.
- Del ensayo 7 no se ejecutó una verificación posterior de los reportes con passphrase generada.
- El ensayo 5 altera un auxiliar; no equivale a la ausencia de Java o Node, que sigue pendiente.
- La instalación de runtimes desde cero, la recuperación en otro equipo, Windows y macOS siguen pendientes.
- Las mnemonics, claves y reportes de laboratorio no se reproducen aquí y se eliminaron o deben eliminarse.
- Este registro no es una auditoría independiente ni una certificación de seguridad.
