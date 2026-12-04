# Resultados de la etapa 4A-b: lotes de la passphrase generada — 4 de diciembre de 2026

Ensayo local en Linux con `bip39_seed_report.py -i -n testnet -f json
--audit-passphrase`. Núcleo con SHA-256
`c370d13ed9f3c503980e105e999d8f3fda9907243ae1109a415071f965fb0bb1`.
Datos ficticios: las passphrases, mnemonics, claves y reportes de prueba no se
conservan en el repositorio. No constituye una release ni una auditoría
independiente.

## Automático

- Suite `test/test_passphrase_generada.py`: 40 métodos, todos correctos.
- Batería `output/bateria_local_e2po2nq0`: 29 etapas, 481 métodos unittest,
  inventario del núcleo 92/92, 54 archivos protegidos conservados y código `0`.

## Manual en terminal

| Caso | Comprobación | Resultado |
| ---- | ------------ | --------- |
| M1 | 12 palabras de mnemonic, passphrase de 8 palabras, candidato 3, [C] y reescritura dos veces | Candidatos y passphrase ocultados; comprobación correcta; inspector opción 1 con código `0` |
| M2 | [Ctrl-C] en la pantalla de la passphrase; repetición con sorteo [A] | La cancelación sale con código `1`; el sorteo indica el candidato elegido; comprobación correcta; inspector con código `0` |
| M3 | Dos discrepancias con [R] y [V], tercer intento correcto | «2 restantes» y «1 restantes»; las vistas adicionales muestran la passphrase; comprobación correcta |
| M4 | [N] hasta el tercer lote y [Q] | En el lote 3 aparece «Q Cancelar (límite de lotes alcanzado)»; cancelación con código `1` y sin reporte |
| M5 | Passphrase propia dejada vacía | «No utilizada»; el inspector verifica la seed con passphrase vacía |
| M6 | 12 palabras en una terminal de 60x40 | Los candidatos con ajuste de línea se leen completos y sin superposición |
| M7 | Menú inactivo 360 s | «Tiempo agotado»; no se exportó nada; código `1` |
| M8 | 6 palabras, [N] dos veces, [N] otra vez, candidato 1 | «Lote 3 de 3» sin [N] y con prompt `[1-5/A/Q]`; [N] da «Opción inválida»; comprobación correcta |
| M9 | 8 palabras, [N] una vez y sorteo [A] | Comprobación correcta |

Contenido del reporte revelado desde el inspector (opción 3):

- M8: `passphrase_generation` versión 2, 66 bits, mínimo 62, selección manual,
  `batches_shown` 3 y `candidates_shown` 15. La nota de auditoría indica un
  mínimo de 62 según la selección manual y 3 lotes.
- M9: versión 2, 88 bits, mínimo 87, selección sorteo, `batches_shown` 2 y
  `candidates_shown` 10. La nota indica un mínimo de 87 según la selección
  sorteo y 2 lotes.
- Ambos avisos del reporte incluyen el texto nuevo sobre candidatos y lotes.

## Límites

- M6 no eligió un candidato en la terminal estrecha; por eso no queda
  demostrado el ocultado de las líneas ajustadas a ese ancho.
- M3 no repitió la ausencia de [V] tras la segunda vista adicional; la cubren
  la prueba automática `test_18` y el caso M3 de la etapa 4A.
- M5 no repitió la opción «no usar passphrase»; la cubren `test_28` y M5 de la
  etapa 4A.
- No se repitió la verificación independiente de la seed con passphrase
  contra la librería `mnemonic`; la etapa 4A no cambia la derivación y su
  registro está en `RESULTADOS_PASSPHRASE_2026-12-01.md`.
- La opción 1 del inspector no contrasta la seed cuando la passphrase no está
  vacía.
- La limpieza visual no borra el scrollback ni garantiza ocultar capturas o
  grabaciones. La passphrase pasa por la memoria del proceso. No se probó
  Windows ni macOS.
