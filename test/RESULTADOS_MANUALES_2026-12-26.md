# Ensayo manual de la etapa 6C — 26 de diciembre de 2026

Registro del recorrido real en una terminal de la pregunta interactiva por el perfil `SILENT_PAYMENTS` (BIP-352) y de
su verificación con el inspector. Solo material ficticio. No es una auditoría independiente ni sustituye la batería.

## Condiciones

- Commit: `9c600c8` (`main` tras fusionar el PR #96). Núcleo con SHA-256 `1a199191c5fbfa844ea4697c02a810e7b270059f3e84615177903fbef2f29db9`.
- Linux; Python 3.10.12; mnemonic 0.21, bip-utils 2.14.1,
  cryptography 51.0.1.
- Modo interactivo (`-i`) en una terminal real, con contraseña de exportación ficticia, red testnet y sin passphrase BIP39.
- Entradas: la mnemonic pública de pruebas `abandon abandon abandon abandon abandon abandon abandon abandon abandon
  abandon abandon about` y la seed BIP32 ficticia formada por los bytes 0 a 63.

## Resultados

| Caso | Entrada y respuesta | Observado | Resultado |
|---|---|---|---|
| 1 | Mnemonic; respuesta inválida `x` y luego `s` | La pregunta aparece tras la red y antes del menú de passphrase; la respuesta inválida repite la pregunta; el resumen muestra escaneo `m/352'/1'/0'/1'/0`, gasto `m/352'/1'/0'/0'/0` y la dirección `tsp1qqdpels3…`, sin ninguna clave | Correcto |
| 1 | Inspector, opción 1 | «Perfiles opcionales re-derivados y comparados» | Correcto |
| 1 | Inspector, opción 3 | El reporte incluye `SILENT_PAYMENTS` con la misma dirección, las claves privadas y públicas de escaneo y gasto y las cinco notas | Correcto |
| 2 | Mnemonic; Enter (respuesta por omisión) | El resumen no incluye el perfil; la verificación del inspector no menciona perfiles | Correcto |
| 3 | Mnemonic con `--silent-payments` | No se hace la pregunta; el resumen incluye el perfil con la misma dirección del caso 1; el inspector lo re-deriva y lo compara | Correcto |
| 4 | Seed BIP32 directa; respuesta `s` | La pregunta aparece tras la red y no se ofrece el menú de passphrase; el resumen incluye el perfil con la dirección `tsp1qqthdkpt…`; el inspector (opción 1) re-deriva y compara los perfiles | Correcto |

En los cuatro casos la vista compacta mostró la dirección y las rutas, y ninguna clave de escaneo ni de gasto. Las
claves solo se vieron al revelar el reporte descifrado con el inspector (caso 1).

## Observaciones y límites

- Con seed BIP32 directa no hay línea en blanco entre la respuesta a la pregunta y el encabezado «RESUMEN»; es solo
  estético y no se corrige en esta etapa.
- No se probaron manualmente la entrada de una clave extendida (la suite automática comprueba que no pregunta), el plazo
  de 360 segundos ni las opciones 2, 4 y 5 del inspector.
- La derivación no se contrastó con otra implementación de BIP-352; los vectores oficiales y la referencia propia de la
  suite automática siguen siendo la única comprobación de la dirección y de las claves.
- Los reportes generados en la prueba se borraron al terminar; no se conservan.
