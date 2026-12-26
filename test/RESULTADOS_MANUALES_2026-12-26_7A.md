# Ensayos manuales de la etapa 7A — 26 de diciembre de 2026

Seis casos ejecutados por el mantenedor en Linux con el núcleo `71370c02ace09621cf843e808f1d71b372764ecf314404221e8037f51f015a42` (etapa 7A fusionada en `main`, commit
`e0a0837`), con material público de pruebas y contraseña de exportación de prueba. Los valores esperados de las huellas de
cuenta proceden de una derivación BIP32 propia en Python puro; con Sparrow 2.5.7 solo se contrastó la huella maestra de la
mnemonic pública (véase [RESULTADOS_SPARROW_2026-12-26.md](RESULTADOS_SPARROW_2026-12-26.md)). Este registro no es una auditoría.

| Caso | Entrada | Resultado observado |
|---|---|---|
| 1 | Mnemonic pública (`abandon … about`), testnet, `--silent-payments` | Vista compacta con «Huella maestra: 73c5da0a» y la dirección `tsp1qqdpels3…`, sin `tspscan`. Inspector, opción 1: «Perfiles opcionales re-derivados y comparados. Huellas re-derivadas y comparadas.» Opción 3: huellas de cuenta BIP44 `4334c988`, BIP49 `0a55db61`, BIP84 `e99b8628`, BIP86 `37acd76e` y legacy `2e5aec06`; `scan_key_export` igual al `tspscan` de Sparrow |
| 2 | Misma mnemonic, mainnet, formato TXT | «Huella maestra: 73c5da0a». Opción 1 solo comprueba cabecera y red. Opción 3: `Master fingerprint: 73c5da0a` y huellas BIP44 `6cc9f252`, BIP49 `3a161284`, BIP84 `fd13aac9`, BIP86 `a7bea80d` y legacy `2e5aec06` |
| 3 | Seed BIP32 directa `000102…0f`, testnet (menú interactivo; pagos silenciosos: no) | «Huella maestra: 3442193e». Opción 1: «JSON BIP32 directo… Huellas re-derivadas y comparadas.» Huellas BIP44 `03265488`, BIP49 `562549c0`, BIP84 `c948860a`, BIP86 `764bcc61` y legacy `5c1bd648` |
| 4 | Clave extendida maestra del vector 1 de BIP32 (`xprv9s21…`), mainnet | «Huella maestra: 3442193e». Opción 1: «JSON clave extendida… Huellas re-derivadas y comparadas.» Huellas BIP44 `e68edd78`, BIP49 `841ee890`, BIP84 `e889b6af`, BIP86 `dc1bfff3` y legacy `5c1bd648` |
| 5 | Clave extendida de profundidad 1 del mismo vector (`xprv9uHR…`) | Sin «Huella maestra» en la vista compacta; el JSON no contiene `fingerprints` y muestra `parent_fingerprint: 3442193e`; opción 1 verifica sin mencionar huellas |
| 6 | Dos reportes de la mnemonic pública generados con el código anterior (commit `c09c0aa`), inspeccionados con el inspector actual | Sin pagos silenciosos: reporte autenticado y «El reporte no incluye huellas (anterior a la etapa 7A).» Con pagos silenciosos: error de perfil opcional «generado con una versión anterior del programa», con aviso de que el archivo se autenticó |

## Observación

En el JSON de los casos 1, 3 y 4 el bloque `fingerprints` aparecía después de `derivations` y `gap_limit`. Esto motivó el
ajuste de orden de esta misma etapa (véase el CHANGELOG).

## Límites

- Casos con un solo material público por modo; solo testnet y mainnet con cuenta 0; sin passphrase BIP39.
- No se capturaron los códigos de salida de cada comando ni se repitió el ensayo tras el ajuste de orden.
- La opción 1 del inspector vuelve a derivar las huellas con el mismo código; no es una verificación independiente.
