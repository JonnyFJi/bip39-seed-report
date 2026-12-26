# Importación de claves extendidas

Funciones de las etapas 5B-1 (validación y derivación, sin interfaz) y 5B-2
(menú, reporte e inspector). Proyecto educativo; usar solo material ficticio.

## Uso

```bash
"$PY" bip39_seed_report.py -i
```

En el menú ENTRADA, elegir **[7] Importar clave extendida** e introducir la clave
sin eco. El programa no ofrece una opción de línea de comandos para estas claves:
no quedan en el historial del shell ni en los argumentos del proceso. La lectura
exige una TTY; el plazo de 360 segundos cubre la elección del menú, no la
escritura de la clave.

## Claves admitidas

| Red | Pública | Privada | Tipo de dirección que declara |
|---|---|---|---|
| mainnet | `xpub` | `xprv` | ninguno |
| mainnet | `ypub` | `yprv` | P2WPKH-P2SH |
| mainnet | `zpub` | `zprv` | P2WPKH |
| testnet | `tpub` | `tprv` | ninguno |
| testnet | `upub` | `uprv` | P2WPKH-P2SH |
| testnet | `vpub` | `vprv` | P2WPKH |

Las versiones siguen SLIP-0132. Las variantes de multifirma (`Ypub`, `Zpub`,
`Upub`, `Vpub` y sus equivalentes privadas) se rechazan con un mensaje que lo
indica: el programa solo deriva direcciones de clave única.

## Reglas de derivación

- **Red:** se toma de la clave. Si se indica `-n` y no coincide, el programa se
  detiene con un error.
- **Clave privada de profundidad 0:** genera las cinco secciones del reporte
  (BIP44, BIP49, BIP84, BIP86 y BIP32 legacy), iguales a las que se derivan de
  la seed. Con `--bitcoin-core-legacy` añade el perfil de Bitcoin Core, sin
  `hdseed_wif`: no hay seed.
- **Cualquier otra clave** (cuenta u otra profundidad): deriva las cadenas `0/i`
  y `1/i` relativas a la clave importada, como si fuera una clave de cuenta. Las
  rutas del reporte son relativas; el programa no adivina el origen.
- **Prefijo que declara tipo** (`y`, `z`, `u`, `v`): se muestra solo ese tipo.
- **`xpub`/`tpub`/`xprv`/`tprv` sin tipo declarado:** se muestran cuatro formatos
  (P2PKH, P2WPKH-P2SH, P2WPKH y P2TR) etiquetados como tipo «indeterminado»: solo
  uno corresponde a la billetera original.
- **Clave pública:** no genera claves privadas ni WIF y no deriva hijos endurecidos.
- El perfil opcional exige una clave privada maestra; con otra clave el programa
  se detiene.

## Validaciones

Base58Check, longitud de 78 bytes, versión conocida, red, rango de la clave
privada (mayor que cero y menor que el orden de secp256k1), clave pública
comprimida (prefijo 02 o 03), coherencia de la profundidad 0 (huella del padre e
índice a cero) y que la clave pública sea un punto de la curva. Los mensajes de
error nunca incluyen la clave.

## Reporte e inspector

El reporte usa el modo `extended_key` y guarda la clave importada
(`extended_key_input`), sus metadatos, la clave pública extendida, las notas y las
derivaciones. Si la clave es privada, el reporte la conserva: tratarlo como
secreto. La vista de terminal no muestra la clave privada, los WIF ni las claves
públicas de cada dirección, ni siquiera con `--show-all`: en este modo la clave
solo está en el reporte cifrado.

La opción 1 del inspector vuelve a derivar desde la clave guardada y comprueba que
el reporte coincide con el resultado (modo, metadatos, claves públicas,
derivaciones, notas y perfiles). No verifica el origen de la clave ni todas las
direcciones de forma independiente. `--words` no aplica a este modo.

Con `--bitcoin-core-legacy`, el inspector también vuelve a derivar el perfil desde la clave importada y lo compara; en
los demás modos lo hace desde la seed guardada. Un reporte con este perfil generado antes de la etapa 6-0b lleva la
nota anterior y ya no verifica en ningún modo: se revisa con una versión anterior del programa.

El perfil `SILENT_PAYMENTS` (`--silent-payments`) no se admite con una clave extendida importada: el programa se
detiene con un mensaje claro antes de derivar y sin incluir la clave.
En el modo interactivo, la opción 7 no pregunta por ese perfil.

## Pruebas y evidencia

Las pruebas usan las claves de cuenta de SLIP-0132 para la mnemonic pública
`abandon … about`, las claves de BIP49 y BIP86 y una seed ficticia de 32 bytes
cruzada con Bitcoin Core v25.0.0 y v32.1 (véase
[el perfil de Bitcoin Core](PERFIL_BITCOIN_CORE_LEGACY.md)). Cubren las claves
malformadas, la multifirma, la equivalencia entre la clave maestra y la derivación
desde la seed, las exportaciones JSON y TXT y la verificación del inspector.
No son una auditoría independiente.
