# Perfil opcional de pagos silenciosos (BIP-352)

Funciones de las etapas 6B y 6C. Proyecto educativo; usar solo material ficticio. Desarrollo asistido por IA (véase la sección
«Uso de inteligencia artificial» del README).

## Uso

```bash
"$PY" bip39_seed_report.py -i --silent-payments
```

Se admite con una mnemonic BIP39 (con su passphrase opcional) y con una seed BIP32 directa; puede combinarse con
`--bitcoin-core-legacy`. Con una clave extendida importada el programa se detiene con un mensaje claro.

En el modo interactivo (`-i`), si no se indicó la bandera, el programa pregunta «¿Añadir el perfil de pagos
silenciosos? [s/N]» después de elegir la red y antes de la passphrase. Solo se pregunta con mnemonic o seed BIP32
directa; con una clave extendida (opción 7) no se pregunta. La respuesta por omisión es no, una respuesta inválida
repite la pregunta y el plazo es de 360 segundos.

## Qué deriva

- Receptor BIP-352 de versión 0, sin etiquetas, cuenta 0, para mainnet (`sp`) o testnet (`tsp`).
- Clave de escaneo: `m/352'/coin'/0'/1'/0`. Clave de gasto: `m/352'/coin'/0'/0'/0`. El último índice no es endurecido.
- La dirección codifica las dos claves públicas compactas en Bech32m, sin el límite de 90 caracteres.

## Qué se muestra y dónde

| Salida | Dirección | Claves de escaneo y gasto |
|---|---|---|
| Vista compacta de terminal | Sí | No |
| `--show-all` (recorrido BIP39) | Sí | Sí |
| Exportación TXT y JSON cifrados | Sí | Sí |

## Inspector

La opción 1 vuelve a derivar el perfil desde la seed guardada y lo compara con el reporte. Un desajuste produce un
mensaje específico: el reporte pudo alterarse o generarse con una versión anterior del programa. No es una
verificación independiente.

## Límites

- Solo receptor: no escanea transacciones, no gasta pagos y no consulta la red.
- La clave privada de escaneo detecta pagos y la de gasto los gasta: el reporte es secreto.
- La derivación se contrasta con una referencia propia en Python puro y con los vectores publicados de BIP-352 (que
  cubren la codificación de la dirección); falta el ensayo con otra implementación.
- Sin etiquetas y solo la cuenta 0.

## Pruebas

`test/test_perfil_pagos_silenciosos.py` (8 métodos), `test/test_pregunta_pagos_silenciosos.py` (10 métodos) y
`test/test_silent_payments.py` (14 métodos, con los vectores `test/vectors_bip352.json`). No son una auditoría
independiente.
