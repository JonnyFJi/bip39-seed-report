# Ensayos manuales de las etapas 8A y 8B (opción 8, BIP-85) — 2026-12-29

Recorridos ejecutados por el mantenedor en Linux Mint 21.3 Cinnamon (Python 3.10.12, GNOME Terminal 3.44.0 con VTE 0.68.0,
`TERM=xterm-256color`), rama `feat/bip85-fase-a` en el commit `37c64de`, con el núcleo
`39702a6b626f057c8229df070ca59a4d217dc9558eaa55d16cdc18e857f0baf4` (`sha256sum -c bip39_seed_report.py.sha256`: La suma
coincide), material público de pruebas y contraseña de exportación de prueba. Este registro no es una auditoría. La
transcripción completa de la terminal no se publica.

Resultado comunicado por el mantenedor: los 27 casos terminaron como se esperaba, sin fallos, incluidas algunas pruebas
adicionales, como la inspección del reporte en la ventana temporal del inspector y la búsqueda de coincidencias en el
scrollback de la terminal.

Contraste posterior con la transcripción: las huellas maestras de los hijos que muestra el resumen de cada ejecución (mnemonic
de 12, 18 y 24 palabras, seed HD y xprv, con y sin passphrase del padre, y los índices 1, 7 y 2147483647) coinciden con las
calculadas por separado con una referencia en Python puro validada con los vectores publicados de BIP-85. Los valores hijo que
se mostraron en la terminal coinciden con los esperados; los que se consultaron en la ventana temporal del inspector no quedan en
la transcripción y se contrastan por su huella.

| Caso | Qué se comprobó | Resultado |
|---|---|---|
| B01 | Menú con `[8]` y prompt `Opción [1-8]`; `9`, Esc y otras teclas se rechazan; Ctrl+C cancela | OK |
| B02 | Mnemonic hija de 12 palabras, índice 0, padre sin passphrase: ruta, huella del padre `73c5da0a`, valor oculto en el resumen y re-derivación correcta en el inspector | OK |
| B03 | Mnemonic hija de 18 y de 24 palabras | OK |
| B04 | Seed HD en WIF (testnet): pregunta de pagos silenciosos, ruta y WIF esperado | OK |
| B05 | xprv hija (tprv en testnet): sin pregunta de pagos silenciosos, ruta y valor esperado | OK |
| B06 | WIF y xprv en mainnet | OK |
| B07 | Índice: `x`, `-1` y `2147483648` rechazados; Enter = 0; índices 1 y 2147483647 | OK |
| B08 | Passphrase del padre `TREZOR`: huella `b4e3f5ed` y los cuatro hijos esperados | OK |
| B09 | Confirmación de la passphrase del padre: discrepancia («Los valores no coinciden») y vacía | OK |
| B10 | Padre con checksum inválido: menú sin `C`, `V`, `R` y continuación; no se pulsó `C` en el menú sin esa opción | OK |
| B11 | Padre con palabra inexistente: mensaje genérico de mnemonic inválida (no indica la palabra ni su posición) y corrección con «Ver y editar» | OK |
| B12 | Padre de 24 palabras: huella `5436d724` e hijo esperado | OK |
| B13 | Cancelación con `Q` y con Ctrl+C: código 1, sin reporte y sin traceback | OK |
| B14 | Ventana baja: con una ventana muy pequeña (unas 3 filas) `V` muestra «La ventana es demasiado baja…» y no muestra el valor; con 10 filas x 100 columnas el bloque cabe y se muestra | OK |
| B15 | El padre no queda en el scrollback (búsqueda de `abandon`) en los casos B01, B02, B08 y B14 | OK, según el mantenedor (la búsqueda no queda en la transcripción) |
| B16 | `--bip85` con `--mnemonic` sin `--allow-insecure-cli-secrets`: bloqueado con «Opciones sensibles por CLI bloqueadas» | OK |
| B17 | `--allow-insecure-cli-secrets` con y sin `--show-all`: con `--show-all` se imprime la mnemonic hija esperada y no el padre; sin él, el valor no se imprime | OK |
| B18 | Siete combinaciones incompatibles rechazadas con código 2 y sin reporte | OK |
| B19 | `--bip85 xprv` con `--silent-payments`: error controlado y «No se exportó ningún resultado» (se produce después de pedir el padre y la passphrase) | OK |
| B20 | `-i` con `--bip85 xprv --bip85-index 9`: salta el menú y pide solo el padre; ruta `m/83696968'/32'/9'` | OK |
| B21 | Inspector, opción 1: bloque BIP-85 comprobado por coherencia y «El padre no se comprobó» (reportes de B02, B04 y B05) | OK |
| B22 | Re-derivación correcta desde el padre en seis reportes (con y sin passphrase `TREZOR`) | OK |
| B23 | Re-derivación fallida: padre distinto, passphrase equivocada y passphrase omitida dan «no coincide»; una mnemonic inválida da su propio mensaje | OK |
| B24 | Reporte TXT revelado (hijo con padre con passphrase): sección «CLAVE HIJA BIP-85», «Parent passphrase: used» y sin el padre ni la passphrase | OK |
| B25 | Perfiles opcionales (`--bitcoin-core-legacy` y pagos silenciosos) con la mnemonic hija y con la seed HD: los perfiles aparecen en el resumen; el inspector comprobó los reportes TXT | OK (el inspector solo comprueba la autenticación, la cabecera y la red de un TXT) |
| B26 | Regresión: opciones 1 y 4 del menú; el inspector no menciona BIP-85 en reportes sin el bloque | OK |
| B27 | Determinismo: mismo índice, mismo hijo; otro índice, otro hijo | OK |

## Observaciones

- B19: el error de `--silent-payments` con `--bip85 xprv` llega después de pedir la mnemonic padre y su passphrase, y su texto habla de
  «clave extendida importada». Es un comportamiento aceptable y controlado; adelantar la comprobación queda como mejora posible.
- B14: el aviso depende de las filas que necesita el bloque, no solo de la altura nominal de la ventana.
- En el menú del padre, el texto «El padre no se guarda en el reporte;» termina con un punto y coma y la frase siguiente empieza con
  mayúscula. Es solo de redacción.
- Las observaciones de B19 y del texto del menú se corrigieron después, en el núcleo `daf1a69c66b9431416364beb7afae5d242daec33961e7a931f11602c63d763c8`; este registro
  describe el comportamiento del núcleo `39702a6b626f057c8229df070ca59a4d217dc9558eaa55d16cdc18e857f0baf4`.

## Incidencias

Ninguna.

## Límites

- Un solo equipo, un solo emulador de terminal y una sola sesión gráfica.
- No se probó Windows ni macOS.
- Material público y ficticio; los valores esperados se calcularon con una referencia en Python puro y se contrastaron con los vectores
  publicados de BIP-85, no con otra implementación independiente de BIP-85.
- La comprobación de que el padre no queda a la vista se hizo con la búsqueda de la terminal; no prueba que no exista en memoria,
  capturas o grabaciones.
- El inspector solo comprueba el bloque BIP-85 en reportes JSON; en un TXT se limita a la autenticación, la cabecera y la red.
- No se repitieron los plazos de 360 segundos, ya cubiertos en las etapas 7B y 7C.
