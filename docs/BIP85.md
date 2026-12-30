# BIP-85: claves hijas de una mnemonic

Esta guía describe la función de claves hijas BIP-85 del proyecto (etapas 8A y 8B). Es una herramienta educativa y experimental: no es una release formal ni una auditoría independiente. Usa solo material ficticio en pruebas.

## Qué es y qué no es

BIP-85 deriva entropía determinista a partir de una clave privada de una raíz BIP32 (el **padre**) mediante una ruta totalmente endurecida `m/83696968'/aplicación'/parámetros'/índice'` y un HMAC-SHA512 con la clave ASCII `bip-entropy-from-k`. Cada aplicación toma de esos 512 bits los que necesita. El proyecto implementa tres aplicaciones, solo en inglés:

| Aplicación | Opción | Ruta | Resultado |
|---|---|---|---|
| Mnemonic BIP39 | `--bip85 bip39` | `m/83696968'/39'/0'/{12, 18 o 24}'/{índice}'` | Mnemonic de 12, 18 o 24 palabras (16, 24 o 32 bytes de entropía) |
| Seed HD en WIF | `--bip85 hd-seed-wif` | `m/83696968'/2'/{índice}'` | Seed BIP32 de 32 bytes y su WIF (el que espera `sethdseed` de Bitcoin Core) |
| Clave extendida privada | `--bip85 xprv` | `m/83696968'/32'/{índice}'` | `xprv` (`tprv` en testnet): código de cadena en los primeros 32 bytes y clave privada en los siguientes; profundidad, huella del padre y número de hijo en cero |

No es un respaldo. Para regenerar un hijo hacen falta el padre (mnemonic y passphrase, si se usó), la aplicación, sus parámetros y el índice. Repetir aplicación e índice regenera el mismo secreto, e índices distintos dan hijos independientes. El BIP busca que un hijo no permita recuperar al padre ni a sus hermanos, pero comprometer al padre compromete a todos sus hijos. Un hijo es tan secreto como cualquier mnemonic o clave privada.

Quedan fuera: RSA, DICE, Nostr, las aplicaciones HEX y de contraseñas (Base64 y Base85), mnemonics de 15 y 21 palabras (el BIP las define, pero no hay vectores oficiales para ellas), padres que no sean una mnemonic BIP39 y derivar a partir de un hijo.

## Cómo se usa

El padre es siempre una mnemonic BIP39 existente, con una passphrase opcional que escribe el usuario. El programa nunca genera el padre ni su passphrase, y no los guarda.

### Menú interactivo

Con `-i`, la opción `[8] Derivar una clave hija BIP-85 de una mnemonic existente` pide, en este orden: la aplicación, las palabras (solo para la mnemonic), el índice (Enter equivale a 0), la mnemonic padre (oculta, con la revisión V/C/R/Q y la edición descritas en [ENTRADA_REVISABLE.md](ENTRADA_REVISABLE.md)), la red, la pregunta de pagos silenciosos (solo con mnemonic o seed HD) y la passphrase del padre. La mnemonic hija se genera sin passphrase propia.

### Línea de comandos

| Opción | Efecto |
|---|---|
| `--bip85 {bip39,hd-seed-wif,xprv}` | Activa la derivación y elige la aplicación. |
| `--bip85-words {12,18,24}` | Palabras de la mnemonic hija (12 por omisión). Solo con `--bip85 bip39`. |
| `--bip85-index INDICE` | Índice de 0 a 2147483647 (0 por omisión). Requiere `--bip85`. |

`--bip85` no se combina con `-w`, `--entropy-hex`, `--entropy-bin`, `--mnemonic-incomplete` ni `--audit-passphrase`. Con `-i`, el padre se pide sin eco. Solo para pruebas con datos ficticios, el padre puede pasarse con `--mnemonic` y `-p` junto con `--allow-insecure-cli-secrets`, que deja los valores en el historial del shell y en la lista de procesos.

```bash
# Prueba con datos ficticios (no usar con material real)
"$PY" bip39_seed_report.py --bip85 bip39 --bip85-words 12 --bip85-index 0 \
  --mnemonic "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about" \
  --allow-insecure-cli-secrets -n testnet
```

## El reporte

El hijo se trata como una entrada ordinaria y conserva su modo de entrada: una mnemonic hija es un reporte `mnemonic`, la seed HD es un reporte `bip32_seed_hex` y la xprv hija es un reporte `extended_key` de clave maestra. El reporte gana una clave de primer nivel `bip85`, justo después de `fingerprints`, con estos campos:

| Campo | Contenido |
|---|---|
| `version` | `1` |
| `application` | `bip39`, `hd-seed-wif` o `xprv` |
| `index` y `path` | Índice y ruta completa del hijo |
| `network` | Red del reporte |
| `parameters` | `{"language": "english", "words": N}`, `{"entropy_bytes": 32}` o `{}` |
| `parent` | `fingerprint` (huella maestra del padre), `input` (`mnemonic`) y `passphrase_used` |
| `output` | Solo en `hd-seed-wif`: `hd_seed_wif` |

El reporte **no** guarda la mnemonic, la passphrase ni la seed del padre. La vista compacta de la terminal muestra la aplicación, la ruta, el índice y la huella del padre, y oculta el valor hijo; el reporte cifrado y la exportación TXT lo contienen. Los avisos del reporte incluyen tres notas sobre BIP-85. Con una xprv hija no se admite el perfil de pagos silenciosos, igual que con cualquier clave extendida.

## El inspector

La opción 1 del inspector comprueba la coherencia del bloque `bip85` con el hijo: claves exactas del bloque, versión, índice, red, ruta, parámetros, modo del hijo y los detalles de cada aplicación (palabras de la mnemonic, WIF frente a la seed, versión y profundidad de la xprv). Esa comprobación no necesita al padre y no demuestra de qué padre procede el hijo.

Además, si el reporte tiene el bloque, el menú ofrece **re-derivar el hijo desde el padre**: pregunta `[s/N]` y, si se acepta, pide la mnemonic y la passphrase del padre sin eco. Comprueba la huella del padre, si usó passphrase y que el hijo coincida. Los mensajes de error no repiten lo escrito. No es una verificación independiente: usa el mismo código del programa.

## Pruebas y vectores

Los vectores publicados de BIP-85 (casos 1 y 2 de entropía, mnemonics de 12, 18 y 24 palabras, WIF y xprv) están en `test/test_bip85.py` junto con una referencia independiente en Python puro (solo `hashlib` y `hmac`) validada con esos vectores. Véase [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md) para el origen y la licencia. Las suites son `test/test_bip85.py` (12 métodos), `test/test_bip85_interfaz.py` (22) y `test/test_bip85_inspector.py` (10).

## Límites

- `--silent-payments` no se admite con la aplicación `xprv`: se rechaza al validar los argumentos o, si la aplicación se elige en el menú, justo después de elegirla y antes de pedir el padre.
- Una clave hija inválida (cero o mayor o igual que el orden de la curva) es un error que pide otro índice; es prácticamente imposible.
- No se contrastó con otra implementación de BIP-85: solo con los vectores publicados y con una referencia propia. Los ensayos manuales de la opción 8 (27 casos, un equipo Linux y un emulador de terminal) se registran en [RESULTADOS_MANUALES_2026-12-29_8B.md](../test/RESULTADOS_MANUALES_2026-12-29_8B.md).
- El verificador de laboratorio (`test/verificar_export_laboratorio.py`) no reconoce el bloque `bip85`.
- Windows y macOS no se han probado para esta función.
- Escribir la mnemonic padre en una terminal tiene los mismos límites que cualquier entrada sensible del proyecto: scrollback, grabaciones y memoria. Véase [ENTRADA_REVISABLE.md](ENTRADA_REVISABLE.md) y [SECURITY.md](../SECURITY.md).
