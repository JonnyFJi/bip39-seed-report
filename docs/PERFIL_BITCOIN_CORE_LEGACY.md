# Perfil opcional de Bitcoin Core (billetera HD no descriptor)

Perfil añadido en la etapa 5A. Se activa con `--bitcoin-core-legacy`; sin la
bandera el reporte no cambia. Proyecto educativo; usar solo material ficticio.

## Rutas de Bitcoin Core y cobertura

| Tipo de billetera de Core | Ruta | Cobertura |
|---|---|---|
| Descriptores (`pkh`, `sh(wpkh)`, `wpkh`, `tr`) | `m/44'`, `49'`, `84'`, `86'` `/coin'/0'/{0,1}/i` | Secciones BIP44, BIP49, BIP84 y BIP86 |
| HD no descriptor (legacy) | `m/0'/0'/k'` recepción y `m/0'/1'/k'` cambio, todo endurecido | Perfil `BITCOIN_CORE_LEGACY` |
| `BIP32_LEGACY` del reporte | `m/0'/c/i` | Es otro esquema: no coincide con Core |

## Uso

```bash
"$PY" -B bip39_seed_report.py -i -n testnet --bitcoin-core-legacy -f txt -o output/core5a.txt
```

El perfil se guarda en `optional_profiles` del reporte privado. La terminal
compacta solo muestra su primera dirección.

## Límites

- Core deriva el árbol de una semilla de 32 bytes (clave `hdseed`). El reporte
  incluye `hdseed_wif` solo si la seed tiene 32 bytes (entrada BIP32 directa,
  opción 6). Con una seed BIP39 de 64 bytes el árbol no coincide con el de una
  billetera creada por Core.
- `hdseed_wif` equivale a la seed completa: tratarlo como secreto.
- Las tres codificaciones (P2PKH, P2SH-P2WPKH, P2WPKH) usan la misma clave;
  Core muestra una u otra según su opción de tipo de dirección.
- El inspector (opción 1) vuelve a derivar este perfil desde la seed guardada, o desde la clave importada, y lo
  compara con el reporte, desde la etapa 6-0b; no es una verificación independiente. El verificador de
  laboratorio no lo comprueba.
- Con una clave maestra importada (opción 7 del menú) el perfil se genera sin
  `hdseed_wif`, porque no hay seed.
- Regtest usa los mismos prefijos que testnet salvo el HRP Bech32 (`bcrt`
  frente a `tb`): comparar P2PKH o la clave pública, no la dirección Bech32.

## Prueba cruzada con Bitcoin Core v25 en regtest

1. Con una seed ficticia de 32 bytes en la opción 6 y la bandera, exportar un
   TXT y leer con el inspector (opción 3) el valor `Core sethdseed WIF`.
2. En Core v25 (regtest), crear una billetera legacy vacía e importar la seed:

```bash
bitcoin-cli -regtest -named createwallet wallet_name=legacy blank=true descriptors=false
bitcoin-cli -regtest -rpcwallet=legacy sethdseed true "<WIF del reporte>"
bitcoin-cli -regtest -rpcwallet=legacy getnewaddress "" legacy
bitcoin-cli -regtest -rpcwallet=legacy getaddressinfo "<dirección>"
```

3. `hdkeypath` debe ser `m/0'/0'/0'` y `pubkey` e `address` deben coincidir con
   el índice 0 de recepción del reporte. Repetir con `getrawchangeaddress "legacy"`
   (`m/0'/1'/0'`).
4. Opcional, con Core v32: `deriveaddresses` sobre un descriptor `wpkh(tpub.../0/*)`
   con la clave extendida de la sección BIP84 del reporte debe devolver las
   mismas direcciones de recepción.

## Resultado registrado

El 10 de diciembre de 2026 se ejecutó el procedimiento anterior con Bitcoin Core
v25.0.0 en regtest, con la seed ficticia de 32 bytes `000102…1f`. Coincidieron
`hdkeypath`, `pubkey` y direcciones de las posiciones 0 a 2 de recepción, la
dirección de cambio 0 y el WIF de la clave 0. En Bech32 solo difiere el prefijo
(`bcrt` frente a `tb`). Core v25.0.0 avisó de que las billeteras legacy están en
desuso y que se dejará de poder crearlas, por lo que este perfil sirve sobre todo
para recuperar billeteras antiguas. El resultado no sustituye una auditoría independiente.

## Comprobación con descriptores en Core v25.0.0 y v32.1.0

El 11 de diciembre de 2026 se ejecutó la comprobación opcional del procedimiento
con nodos en regtest, sin red (`-listen=0 -connect=0 -dnsseed=0`), con la seed
ficticia de 32 bytes `000102…1f` en testnet (huella maestra `5a3469b6`) y las
claves de cuenta que muestra el reporte, convertidas a `tpub` cuando el reporte
usa `upub` o `vpub`.

- Core v25.0.0, BIP84: `getdescriptorinfo` devolvió el checksum `m3vgx4e3` para
  `wpkh([5a3469b6/84h/1h/0h]tpub…/0/*)` y `a9qjhsmm` para la cadena de cambio sin
  origen. `deriveaddresses` con rango `[0,2]` devolvió tres direcciones
  `bcrt1q…` que coinciden con las del reporte salvo el prefijo, y un checksum
  alterado fue rechazado.
- Core v32.1.0 (el paquete se comprobó contra el `SHA256SUMS` publicado), cuatro
  familias:

| Familia | Descriptor | Checksum recepción | Checksum cambio |
|---|---|---|---|
| BIP44 | `pkh` | `9lk2lgrl` | `5tntzan8` |
| BIP49 | `sh(wpkh)` | `9zln3t6f` | `sr39f50k` |
| BIP84 | `wpkh` | `m3vgx4e3` | `29ffmqff` |
| BIP86 | `tr` | `q2r9fcur` | `37xy5dvm` |

Las tres direcciones de recepción y la de cambio 0 de cada familia coincidieron
con una referencia independiente en Python puro y con la primera dirección del
reporte (en BIP84 y BIP86 solo difiere el prefijo `bcrt` frente a `tb`).

`getdescriptorinfo` devuelve en `checksum` el de la forma recibida y en
`descriptor` la forma normalizada con `'`, con su propio checksum (para BIP84,
`gqnhu0wj`). Ambos son válidos.

Límites: Core recibe la clave de cuenta ya derivada y no deriva la parte
endurecida desde la seed; esa parte se contrasta con la referencia y con los
vectores publicados de las pruebas. La comprobación no cubre el perfil
`BITCOIN_CORE_LEGACY` con v32 (Core v32 ya no crea billeteras legacy) ni
sustituye una auditoría independiente.
