# Comparación con Sparrow 2.5.7 — 26 de diciembre de 2026

Comparación de los valores de pagos silenciosos (BIP-352) y de la huella maestra del reporte con los que muestra Sparrow
2.5.7. Solo material público de pruebas. No es una auditoría independiente.

## Condiciones

- Mnemonic pública `abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about`, sin
  passphrase BIP39, red testnet, cuenta 0.
- Sparrow 2.5.7: cartera creada con esa mnemonic y generación de una clave de pagos silenciosos.
- Valores del reporte: núcleo `1a199191c5fbfa844ea4697c02a810e7b270059f3e84615177903fbef2f29db9` (commit `ceb9ae8`) para la dirección y las claves; núcleo `71370c02ace09621cf843e808f1d71b372764ecf314404221e8037f51f015a42`
  (etapa 7A) para el `tspscan` y la huella.

## Resultado

| Dato | Sparrow | Reporte | Coincide |
|---|---|---|---|
| Dirección `tsp1qqdpels3…` | Dirección completa | Dirección completa | Sí, carácter por carácter |
| Clave privada de escaneo | Incluida en el `tspscan` | `38658693…f9c0` | Sí |
| Clave pública de gasto | Incluida en el `tspscan` | `02833085…f702` | Sí |
| Clave pública de escaneo | Incluida en la dirección | `03439fc2…eb21` | Sí |
| Huella maestra | `73c5da0a` | `73c5da0a` | Sí |
| Cuenta | `m/352'/1'/0'` | `m/352'/1'/0'/{1,0}'/0` | Coherente |

La carga del `tspscan` y la dirección se decodificaron con un decodificador Bech32m ajeno al proyecto (versión 0; la
carga útil del `tspscan` son 32 bytes de clave privada de escaneo y 33 de clave pública de gasto). Las claves privadas
del reporte generan las claves públicas que muestra Sparrow. La huella maestra se recalculó desde la clave maestra del
reporte con una implementación propia de HASH160.

## Límites

- Solo testnet, una mnemonic, cuenta 0, sin passphrase ni etiquetas.
- El `tspscan` no incluye la clave privada de gasto: se comparó su clave pública, no la privada.
- Con Sparrow solo se contrastó la huella maestra; las huellas de cuenta se contrastaron con una derivación BIP32 propia en
  Python puro, no con otra implementación.
- Desde la etapa 7A la suite `test/test_huellas_y_scan.py` conserva estos valores como vectores.
