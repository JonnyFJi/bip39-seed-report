# Avisos de terceros

Fecha de revisión inicial: 12 de octubre de 2026.
Actualización documental: 11 de noviembre de 2026.
Actualización posterior: 11 de diciembre de 2026 (vectores de derivación BIP44, BIP49, BIP84 y BIP86).
Actualización posterior: 12 de diciembre de 2026 (licencia de SLIP-0132 y referencias upstream).
Actualización posterior: 12 de diciembre de 2026 (cryptography 51.0.1, dependencias fijadas con hashes e inventario del entorno de trabajo).
Actualización posterior: 14 de diciembre de 2026 (bip-utils 2.14.1, bloqueo de 21 paquetes e inventario del entorno actualizado).
Actualización posterior: 26 de diciembre de 2026 (vectores de BIP-352 y codificador Bech32m).
Repositorio revisado: JonnyFJi/bip39-seed-report.
Commit base de la revisión inicial:
`c2300751fb56f8a9873612798347c15a47a6ac9a`.

## Alcance y estado

El código original del proyecto usa MIT según LICENSE. Ese archivo no sustituye las licencias o avisos de material de terceros.

Este documento identifica datos incluidos y dependencias externas. Es un inventario inicial, no una certificación legal completa, SBOM exhaustiva ni auditoría de vulnerabilidades. Algunos orígenes históricos y textos del artefacto exacto siguen pendientes. No interpretar las referencias al upstream actual como prueba del commit desde el que se copió originalmente un archivo.

La actualización del 11 de noviembre distingue el material incorporado
al repositorio de las dependencias y runtimes utilizados externamente
en los ensayos de entropy. No completa la revisión de licencias de
todos los artefactos ni establece la procedencia histórica de los
fragmentos de código.

La publicación preparada no contempla redistribuir venvs, paquetes
instalados, node_modules, JDK/JRE, ejecutables de Node ni clases Java
compiladas. Esa separación debe comprobarse en la selección final
de archivos; no se deduce únicamente de las reglas de .gitignore.

## 1. Datos incluidos en el repositorio

### Wordlist BIP39 inglesa

- Ubicación: BIP39_OFFICIAL_WORDLIST dentro de bip39_seed_report.py.
- Contenido: 2048 palabras inglesas de referencia BIP39.
- Proyecto upstream de referencia: https://github.com/trezor/python-mnemonic
- Especificación de referencia: https://github.com/bitcoin/bips/blob/master/bip-0039.mediawiki
- Licencia upstream consultada: MIT.
- Aviso upstream consultado: Copyright (c) 2013-2016 Pavol Rusnak.
- LICENSE upstream, identificador Git consultado: b1357446497a09f87bc5e956d5c45b77e28f8545.
- SHA-256 utilizado para la representación local (palabras unidas por LF, sin LF adicional al final): 187db04a869dd9bc7be80d21a86497d692c0db6abd3aa8cb6be5d618ff757fae.
- Comprobado el 12 de diciembre de 2026: la lista local, con LF final, coincide byte a byte con
  src/mnemonic/wordlist/english.txt del upstream actual (identificador Git del blob
  942040ed50f7205cafc465496229128ba4f78e75).
- Pendiente: documentar el commit/artefacto histórico exacto del que se incorporó la lista. No atribuir otros fragmentos de código automáticamente a este origen.

### Vectores BIP39

- Ubicación: test/vectors.json.
- Proyecto upstream declarado/de referencia: trezor/python-mnemonic, archivo vectors.json.
- Licencia del proyecto upstream consultado: MIT; conservar el texto del apartado 2.
- SHA-256 de los bytes locales registrados: fa3b937b7cff9c9b8ecd3aa011faeb8d6dd67993174b72326e83f4de8fdb30f8.
- Identificador Git del contenido publicado: d362a5d4eb1ba800a52aec30116915cd4576e1fd.
- No son secretos de usuario. No deben utilizarse para fondos reales.
- Comprobado el 12 de diciembre de 2026: el identificador Git del contenido local coincide con el de
  vectors.json en el upstream actual (d362a5d4eb1ba800a52aec30116915cd4576e1fd, 152400 bytes); el último
  commit upstream que modificó el archivo es b57a5ad77a981e743f4167ab2f7927a55c1e82a8.
- Pendiente: comprobar si el artefacto exacto de la versión fijada de python-mnemonic contiene otros avisos aplicables.

### Vectores de derivación BIP44, BIP49, BIP84 y BIP86

- Ubicación: test/test_legacy_bip32_report.py.
- Origen: valores publicados en los propios BIP (https://github.com/bitcoin/bips):
  BIP49 (licencia indicada en el BIP: dominio público), BIP84 (CC0-1.0) y
  BIP86 (BSD-2-Clause). Solo se incluyen direcciones, claves de cuenta y claves
  de prueba de la mnemonic pública abandon ... about; no se copia texto de las
  especificaciones. Conservar el aviso de copyright de BIP86 si se redistribuyen
  sus textos.
- BIP44 no publica vectores propios: sus direcciones proceden de una referencia
  independiente en Python puro, validada contra los vectores anteriores.
- Los valores de la semilla ficticia de 32 bytes se cruzaron con Bitcoin Core
  v25.0.0 y v32.1 sin incorporar código de Core.
- Referencia fijada el 12 de diciembre de 2026: último commit de bitcoin/bips que modificó
  bip-0049, bip-0084 y bip-0086 (.mediawiki): 24e96e870fffaa257b465ce1f0370c14aac588e8 (su mensaje
  indica un cambio de cabecera de proceso, «Created» a «Assigned»).
- Pendiente: registrar el identificador Git de cada archivo BIP y confirmar que los vectores usados
  coinciden con los de esa referencia.
- Claves de cuenta de SLIP-0132 (https://github.com/satoshilabs/slips/blob/master/slip-0132.md)
  para la mnemonic pública abandon ... about: solo claves de prueba, reproducidas con una
  referencia independiente en Python puro. Licencia confirmada el 12 de diciembre de 2026: el documento
  no declara licencia en su texto, pero el repositorio satoshilabs/slips la declara para todo su
  contenido: Creative Commons Attribution-ShareAlike 4.0 International (archivo LICENSE, identificador
  Git fd662a7e6c628e351ccd072bf4a30710d36f4556; nota final del README, 3631ec0109fbb3daab74908787bb52f8cd9a3809).
  Autor del SLIP: Clark Moody. Documento consultado: slip-0132.md, identificador Git
  8ce148414e70ee31abd7a28a7c248ca4132ec71a; último commit que lo modificó:
  cfec03b1b1b109e55f827ddd774fa0c032bd1198.
- Uso de SLIP-0132 en el proyecto: los números de versión de las filas de Bitcoin y Bitcoin Testnet,
  en la tabla `_EXTENDED_KEY_VERSIONS` de bip39_seed_report.py, y las claves de cuenta de prueba citadas.
  No se copia texto ni código del documento. Esos números y claves son datos factuales, pero se atribuye
  la fuente por prudencia. Si el proyecto reprodujera texto o tablas del SLIP, esa parte sería material
  adaptado: debería atribuirse al autor, indicar los cambios y distribuirse bajo CC BY-SA 4.0 o una
  licencia compatible. Esto no es asesoramiento legal.

### Vectores de BIP-352 (pagos silenciosos) y codificador Bech32m

- Ubicación: `test/vectors_bip352.json` (suma en `test/vectors_bip352.json.sha256`).
- Origen: `bip-0352/send_and_receive_test_vectors.json` del repositorio https://github.com/bitcoin/bips, descargado el
  26 de diciembre de 2026 cuando `HEAD` de `bitcoin/bips` era `79c931ea252c154f3afee2e2ca2c174f329e97cc` (no es necesariamente el último commit que modificó el
  archivo).
- SHA-256 de los bytes locales: `a5ffb35c55829c0bf03a767148781d3e8dbac0a97857b413e9eba036474365a3` (434923 B).
- Licencia: el propio BIP-352 indica que está licenciado bajo la licencia BSD de 2 cláusulas; conservar su aviso de
  copyright si se redistribuye el archivo. Autores listados en el índice de BIPs: josibake, Ruben Somsen y Sebastian
  Falbesoner. No se usa el código de referencia en Python del BIP.
- Uso: la suite comprueba direcciones y claves de los vectores; no se copia texto de la especificación.
- Codificador Bech32m: reimplementación propia a partir de BIP-173 y BIP-350, sin código copiado. La suite incluye
  cadenas de prueba publicadas en esos BIP y los valores publicados del vector 1 de BIP-32 (semilla
  `000102030405060708090a0b0c0d0e0f`).
- Pendiente: contrastar la licencia indicada en cada uno de BIP-32, BIP-173 y BIP-350 y registrar el identificador Git
  del archivo de vectores y del último commit que lo modificó.

## 2. Texto de licencia upstream de python-mnemonic

El aviso siguiente reproduce el LICENSE consultado del proyecto upstream de referencia. Complementa, no reemplaza, el LICENSE del código original de este repositorio.

```text
The MIT License (MIT)

Copyright (c) 2013-2016 Pavol Rusnak

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 3. Dependencias directas externas

Se importan desde el entorno; no se observó una copia vendorizada de sus paquetes en la estructura revisada. Sus avisos originales deben mantenerse si se redistribuyen paquetes, wheels, binarios, entornos o una aplicación empaquetada.

| Paquete fijado | Proyecto | Licencia de referencia | Estado |
|---|---|---|---|
| mnemonic==0.21 | https://github.com/trezor/python-mnemonic | MIT | Etiqueta v0.21 comprobada el 12 de diciembre de 2026: LICENSE idéntico al registrado en la sección 2 (b1357446…). Paquete instalado: mnemonic-0.21.dist-info/LICENSE, 1084 B, SHA-256 d5e3c7c62a84e80073201e2f6e5130e9e6804fa05f8ac4f8b26a13c7d3969697, idéntico byte a byte al texto de la etiqueta |
| bip-utils==2.14.1 | https://github.com/ebellocchia/bip_utils | MIT | Fijada el 14 de diciembre de 2026 (PR #69; antes 2.9.3, cuyas etiqueta y paquete se comprobaron el 12 de diciembre de 2026). Paquete instalado: bip_utils-2.14.1.dist-info/LICENSE, 1076 B, SHA-256 abreviado c777215f76ba8ace; los metadatos declaran MIT. No se cotejó la etiqueta v2.14.1 del repositorio fuente |
| cryptography==51.0.1 | https://github.com/pyca/cryptography | Apache-2.0 OR BSD-3-Clause | Versión fijada el 12 de diciembre de 2026 con pip-compile y hashes (antes 50.0.0, fijada por Dependabot el 5 de diciembre de 2026 en el PR #49 desde 44.0.3). No se cotejó la etiqueta 51.0.1; en 44.0.3 y 50.0.0 los archivos de licencia de la etiqueta tenían los mismos identificadores Git (LICENSE b11f379e…, LICENSE.APACHE 62589edd…, LICENSE.BSD ec1a29d3…). Wheel instalado 51.0.1 (cp39-abi3, manylinux_2_34, x86_64): LICENSE (197 B, SHA-256 3e0c7c091a948b82533ba98fd7cbb40432d6f1a9acbf85f5922d2f99a93ae6bb), LICENSE.APACHE (11360 B, SHA-256 aac73b3148f6d1d7111dbca32099f68d26c644c6813ae1e4f05f6579aa2663fe) y LICENSE.BSD (1532 B, SHA-256 602c4c7482de6479dd2e9793cda275e5e63d773dacd1eca689232ab7008fb4fb), con los mismos tamaños y hashes que en el wheel 50.0.0. El wheel puede incluir componentes nativos con avisos propios que no se han inspeccionado; conservar los archivos originales al redistribuir |

No copiar como aviso histórico de bip-utils 2.9.3 el copyright del branch upstream actual sin cotejar el artefacto de esa versión. No interpretar OR como obligación de relicenciar esas dependencias bajo MIT.

La comprobación de etiquetas del 12 de diciembre de 2026 confirma el texto del repositorio fuente. La del paquete instalado confirma los archivos de licencia tal como quedaron en el entorno de trabajo, no los de otros artefactos (sdist o wheels de otras plataformas).

## 4. Dependencias transitivas observadas

El log del entorno del usuario registró cbor2, crcmod, ecdsa, pycryptodome, PyNaCl, ed25519-blake2b, coincurve, py-sr25519-bindings, cffi, six, pycparser y asn1crypto.

Este listado no es un bloqueo ni un inventario completo. Los wheels o componentes nativos pueden incluir otros materiales (por ejemplo bibliotecas criptográficas) con avisos propios. Licencias y copyright exactos de cada artefacto: pendientes de inventariar antes de redistribuir el entorno o binarios.

En el registro inicial, la salida 'Requirement already satisfied'
refleja paquetes existentes, incluidos paquetes de usuario y del sistema;
ese registro no acredita una instalación limpia.

El listado anterior corresponde al entorno existente comunicado
inicialmente, no al entorno virtual de verificación.

Posteriormente se comunicó una instalación en .venv-verificacion
con versiones transitivas diferentes y suites satisfactorias.
asn1crypto no aparece en ese segundo log.

Los registros describen entornos observados; no constituyen un
bloqueo de dependencias ni un inventario exhaustivo de licencias.

La comprobación posterior de otra copia del 10 de noviembre utilizó
un venv nuevo e instaló de nuevo los paquetes Python. Se comunicaron
instalaciones de crcmod y ed25519-blake2b mediante setup.py install,
con resultado satisfactorio; no se describe como una instalación
exclusivamente desde wheels.

Ese ensayo no inspeccionó de forma exhaustiva los LICENSE/NOTICE
de cada distribución o componente nativo. Tampoco convierte los
listados históricos en un único inventario común a todos los entornos.

Detalle:
[Resultados de preparación de otra copia](test/RESULTADOS_COPIA_ENTROPY_2026-11-10.md).

Desde el 12 de diciembre de 2026 `requirements.txt` fijó con hashes SHA-256 las tres dependencias directas y sus 12
dependencias transitivas (15 paquetes). Desde el 14 de diciembre de 2026 (PR #69, `bip-utils` 2.14.1) fija las tres directas
y 18 transitivas (21 paquetes), generado con `pip-compile --generate-hashes` desde `requirements.in` para CPython 3.10 y comprobado con CPython 3.13
el 30 de diciembre de 2026, en
Linux x86_64. Los hashes fijan los artefactos descargados; no certifican su procedencia, sus licencias ni sus componentes
nativos. En esa plataforma los 21 paquetes se instalan desde wheels, sin construcción local.

Salieron del bloqueo `crcmod`, `ecdsa`, `ed25519-blake2b` y `six`. Entraron `bitarray`, `certifi`, `charset-normalizer`,
`ed25519-blake2b-fork`, `idna`, `pycryptodomex`, `pytoniq-core-fork`, `requests`, `urllib3` y `x25519`. `bip-utils` requiere
`ed25519-blake2b-fork` y `pytoniq-core-fork`; este arrastra `bitarray`, `pycryptodomex`, `requests` y `x25519`, y `requests`
arrastra `urllib3`, `certifi`, `charset-normalizer` e `idna`. El proyecto no importa ninguno de ellos. Los metadatos de
`ed25519-blake2b-fork` y `pytoniq-core-fork` incluyen entre sus autores a Emanuele Bellocchia, autor de `bip-utils`
(repositorios `ebellocchia/python-ed25519-blake2b` y `ebellocchia/pytoniq-core`).

Consulta de avisos (14 de diciembre de 2026): `pip-audit --no-deps --disable-pip -r requirements.txt` sobre el bloqueo de
21 paquetes informó «No known vulnerabilities found». La consulta del 12 de diciembre de 2026 había marcado solo `ecdsa`
0.19.2 (PYSEC-2026-1325, alias CVE-2024-23342 y GHSA-wj6h-64fc-37mp), un ataque de temporización de tipo Minerva sobre P-256
sin versión corregida; ese paquete ya no está en el bloqueo y la alerta n.º 6 de Dependabot figura como «fixed». Es una
consulta puntual, no una auditoría.

### Inventario histórico del entorno de trabajo (12 de diciembre de 2026, 15 paquetes)

Generado con importlib.metadata en el entorno virtual usado por la batería. Los SHA-256 están abreviados a
sus 16 primeros caracteres; pueden reproducirse completos leyendo cada archivo con importlib.metadata y
calculando su SHA-256. Describe paquetes instalados en un entorno creado con `pip install --require-hashes -r requirements.txt` y con pip y setuptools actualizados; no es una certificación de licencias.

| Paquete | Licencia declarada en los metadatos | Archivos de licencia o aviso (tamaño, SHA-256 abreviado) |
|---|---|---|
| bip-utils 2.9.3 | MIT; clasificadores: MIT License | LICENSE (1085 B, ecf2d233de0b0f55) |
| cbor2 5.9.0 | MIT | LICENSE.txt (1081 B, a6afd126d8f545a1) |
| cffi 2.1.1 | MIT-0 | LICENSE (1123 B, 5ba24ddc57067f92) |
| coincurve 21.0.0 | MIT OR Apache-2.0; clasificadores: Apache Software License, MIT License | LICENSE-APACHE (9748 B, cebfb5eab4eff50d); LICENSE-MIT (1065 B, d502748a33db7ade); LICENSE-cffi (1294 B, 04b80f5b077bbed6); NOTICE (455 B, 837aeffd05b5fa46) |
| crcmod 1.7 | MIT; clasificadores: MIT License | LICENSE (1249 B, 89480768826f408d) |
| cryptography 51.0.1 | Apache-2.0 OR BSD-3-Clause | LICENSE (197 B, 3e0c7c091a948b82); LICENSE.APACHE (11360 B, aac73b3148f6d1d7); LICENSE.BSD (1532 B, 602c4c7482de6479) |
| ecdsa 0.19.2 | MIT | LICENSE (1147 B, 3eca9845773d2e5b) |
| ed25519-blake2b 1.4.1 | MIT; clasificadores: MIT License | LICENSE (1152 B, 13afcd5c69b47ca8) |
| mnemonic 0.21 | MIT; clasificadores: MIT License | LICENSE (1084 B, d5e3c7c62a84e800) |
| py-sr25519-bindings 0.2.4 | sin campo de licencia; clasificadores: Apache Software License | LICENSE (11357 B, c71d239df91726fc) |
| pycparser 3.11 | BSD-3-Clause | LICENSE (1543 B, 0a9e78156ae8b96c) |
| pycryptodome 3.24.1 | BSD, Public Domain; clasificadores: BSD License, Public Domain | AUTHORS.rst (764 B, 1cb670b6cc5bc3a1); LICENSE.rst (2926 B, 4e04660d77c1c64e) |
| PyNaCl 1.6.2 | Apache-2.0; clasificadores: Apache Software License | LICENSE (9694 B, d3174ad63e721d4c); LICENSE.libsodium.txt (823 B, 508a76d186356c0d) |
| six 1.17.0 | MIT; clasificadores: MIT License | LICENSE (1066 B, 4375ba20e2b9c6c4) |
| typing_extensions 4.16.0 | PSF-2.0 | LICENSE (13936 B, 3b2f81fe21d181c4) |

Herramientas de instalación presentes en el entorno (no son dependencias del proyecto):

| Paquete | Licencia declarada en los metadatos | Archivos de licencia o aviso (tamaño, SHA-256 abreviado) |
|---|---|---|
| pip 26.3.1 | MIT | incluye avisos de componentes vendorizados, no inventariados |
| setuptools 84.2.1 | MIT | incluye avisos de componentes vendorizados, no inventariados |
| wheel 0.48.0 | MIT | LICENSE.txt (1107 B, 30c23618679108f3) |
| packaging 26.4 | Apache-2.0 OR BSD-2-Clause | LICENSE (197 B, cad1ef5bd340d73e); LICENSE.APACHE (10174 B, 0d542e0c8804e39a); LICENSE.BSD (1344 B, b70e7e9b742f1cc6) |

Observaciones: coincurve incluye LICENSE-cffi y NOTICE; PyNaCl incluye la licencia de libsodium;
pycryptodome declara «BSD, Public Domain»; py-sr25519-bindings solo declara el clasificador Apache.
Los wheels pueden contener otros componentes nativos cuyos avisos no se han inspeccionado.

### Inventario del entorno de trabajo (14 de diciembre de 2026, 21 paquetes)

Generado con importlib.metadata en un entorno virtual nuevo creado con `pip install --require-hashes -r requirements.txt`
sobre un clon limpio de `main` (`fcae63f`). Los SHA-256 están abreviados a sus 16 primeros caracteres. Se omiten pip,
setuptools, wheel y packaging. No es una certificación de licencias.

| Paquete | Licencia declarada en los metadatos | Archivos de licencia o aviso (tamaño, SHA-256 abreviado) |
|---|---|---|
| bip_utils 2.14.1 | MIT; clasificadores: ninguno | LICENSE (1076 B, c777215f76ba8ace) |
| bitarray 3.12.5 | PSF-2.0; clasificadores: ninguno | LICENSE (2412 B, e19b1180b6ee7330) |
| cbor2 5.9.0 | MIT; clasificadores: ninguno | LICENSE.txt (1081 B, a6afd126d8f545a1) |
| certifi 2026.11.20 | MPL-2.0; clasificadores: Mozilla Public License 2.0 (MPL 2.0) | LICENSE (989 B, e93716da6b9c0d5a) |
| cffi 2.1.1 | MIT-0; clasificadores: ninguno | LICENSE (1123 B, 5ba24ddc57067f92) |
| charset-normalizer 3.5.3 | MIT; clasificadores: ninguno | LICENSE (1071 B, 6d0d41bfe170ac6c) |
| coincurve 21.0.0 | MIT OR Apache-2.0; clasificadores: Apache Software License, MIT License | LICENSE-APACHE (9748 B, cebfb5eab4eff50d); LICENSE-MIT (1065 B, d502748a33db7ade); LICENSE-cffi (1294 B, 04b80f5b077bbed6); NOTICE (455 B, 837aeffd05b5fa46) |
| cryptography 51.0.1 | Apache-2.0 OR BSD-3-Clause; clasificadores: ninguno | LICENSE (197 B, 3e0c7c091a948b82); LICENSE.APACHE (11360 B, aac73b3148f6d1d7); LICENSE.BSD (1532 B, 602c4c7482de6479) |
| ed25519-blake2b-fork 1.4.2 | sin campo; clasificadores: MIT License | LICENSE (1152 B, 13afcd5c69b47ca8) |
| idna 3.22 | BSD-3-Clause; clasificadores: ninguno | LICENSE.md (1541 B, 1a9a4f0e3d479a27) |
| mnemonic 0.21 | MIT; clasificadores: MIT License | LICENSE (1084 B, d5e3c7c62a84e800) |
| py-sr25519-bindings 0.2.4 | sin campo; clasificadores: Apache Software License | LICENSE (11357 B, c71d239df91726fc) |
| pycparser 3.11 | BSD-3-Clause; clasificadores: ninguno | LICENSE (1543 B, 0a9e78156ae8b96c) |
| pycryptodome 3.24.1 | BSD, Public Domain; clasificadores: BSD License, Public Domain | AUTHORS.rst (764 B, 1cb670b6cc5bc3a1); LICENSE.rst (2926 B, 4e04660d77c1c64e) |
| pycryptodomex 3.24.2 | BSD, Public Domain; clasificadores: BSD License, Public Domain | AUTHORS.rst (764 B, 1cb670b6cc5bc3a1); LICENSE.rst (2926 B, 4e04660d77c1c64e) |
| PyNaCl 1.6.2 | Apache-2.0; clasificadores: Apache Software License | LICENSE (9694 B, d3174ad63e721d4c); LICENSE.libsodium.txt (823 B, 508a76d186356c0d) |
| pytoniq-core-fork 0.1.48 | sin campo; clasificadores: ninguno | LICENSE (1072 B, 3a133436a33ce934) |
| requests 2.34.2 | Apache-2.0; clasificadores: Apache Software License | LICENSE (10142 B, 09e8a9bcec806710); NOTICE (38 B, f5110972dedad2b4) |
| typing_extensions 4.16.0 | PSF-2.0; clasificadores: ninguno | LICENSE (13936 B, 3b2f81fe21d181c4) |
| urllib3 2.8.0 | MIT; clasificadores: ninguno | LICENSE.txt (1093 B, 130e3a64d5fdd5d0) |
| x25519 0.0.2 | UNKNOWN; clasificadores: Public Domain | ninguno |

Observaciones: `x25519` no incluye archivo de licencia; el `setup.cfg` de su repositorio declara `License :: Public Domain`
(autor 1ocalhost). `certifi` declara MPL-2.0: es una licencia de copyleft por archivo, relevante si se redistribuye el
paquete. `ed25519-blake2b-fork` incluye un LICENSE del mismo tamaño y SHA-256 que el de `ed25519-blake2b` 1.4.1.
`pycryptodomex` incluye los mismos archivos de licencia que `pycryptodome`. `pytoniq-core-fork` incluye una licencia MIT.
Los wheels pueden contener componentes nativos con avisos que no se han inspeccionado.

## 5. Runtimes y auxiliares de la integración entropy

### Runtimes externos observados

La integración utiliza comandos configurados para Python, Java y Node.
Los registros locales identifican los siguientes runtimes; no son
artefactos incorporados automáticamente al repositorio por utilizarlos:

| Componente observado | Versión comunicada | Alcance del registro |
|---|---|---|
| CPython | 3.13.18 | Intérprete de referencia desde el 30 de diciembre de 2026 (compilación independiente instalada con `uv`) |
| CPython | 3.10.12 | Intérprete de los entornos Linux registrados antes de esa fecha |
| uv | 0.14.0 | Herramienta usada para instalar CPython 3.13 y comprobar el bloqueo; no se distribuye con el proyecto |
| OpenJDK y javac | 11.0.33 | Consultas posteriores y compilación Java de la copia |
| Node.js | v24.22.2 | Ejecutable externo seleccionado en la configuración local |

Las versiones no identifican por sí solas el distribuidor, el paquete
de instalación ni todos sus componentes. No se asigna aquí una licencia
única a Python, Java o Node ni se extiende MIT del proyecto a esos runtimes.

La comprobación de otra copia reutilizó los runtimes base existentes
del mismo equipo. Un venv nuevo o una recompilación Java no constituye
una nueva instalación de todos esos componentes.

El inventario de rutas, versiones y hashes no sustituye los archivos
de licencia del artefacto exacto. Si se cambia el formato de distribución
para incluir runtimes, bibliotecas, entornos o binarios, deberá revisarse
el inventario y conservarse la documentación de terceros aplicable
antes de preparar ese paquete.

Detalle:
[Inventario de runtimes Linux](docs/RUNTIMES_ENTROPY_LINUX_2026-11-10.md).

### Fuentes y auxiliares distribuidos por el proyecto

La actualización contempla módulos Python, fuentes Java y auxiliares
JavaScript/CommonJS, además de sus pruebas. Utilizar una API de Python,
Java o Node no identifica por sí solo la procedencia de esas fuentes
ni demuestra que se haya incorporado código de sus implementaciones.

La autoría y procedencia de los fragmentos distribuidos deben revisarse
por archivo. Si contienen material adaptado o copiado de terceros,
se deben identificar el origen y los avisos correspondientes; no se
presume que todo el contenido quede cubierto únicamente por el LICENSE
del código original del proyecto.

Las clases Java generadas localmente son resultados de compilación.
Sus hashes y diferencias respecto de una clase histórica no determinan
la licencia ni demuestran una compilación reproducible.
No se incluyen como sustituto de las fuentes o de sus avisos.

## 6. Verificación pendiente y mantenimiento

- Fijar origen exacto de wordlist y vectores, conservando avisos aplicables.
- Inspeccionar los LICENSE/NOTICE de las versiones directas exactas: etiquetas y paquete instalado comprobados el
  12 de diciembre de 2026; faltan los componentes nativos de los wheels y los artefactos de otras plataformas.
- Inventariar dependencias transitivas y componentes nativos si se redistribuyen: el inventario del entorno de trabajo
  se registró el 12 de diciembre de 2026; los componentes nativos de los wheels siguen pendientes.
- Revisar código incorporado de otras fuentes y añadir avisos adicionales cuando correspondan.
- Registrar versión, hash de artefacto y origen sin incluir rutas privadas innecesarias.
- Revisar este documento al cambiar datos, dependencias o formato de distribución.
- Comprobar la procedencia y los avisos de los módulos y auxiliares
  incorporados en la integración entropy, sin atribuirlos automáticamente
  a los proveedores de las APIs utilizadas.
- Identificar distribuidor, artefacto exacto y documentación de licencia
  de los runtimes si se propone redistribuirlos.
- Comprobar que la selección final de publicación excluye entornos,
  dependencias instaladas y binarios locales no previstos para distribución.
- `x25519` 0.0.2: sin archivo de licencia; solo el clasificador de dominio público de su `setup.cfg`.
- Si se redistribuyen paquetes o entornos: conservar los avisos de `certifi` (MPL-2.0) y de `requests` (NOTICE), y cotejar
  la etiqueta v2.14.1 de `bip-utils` y los repositorios de los dos paquetes «fork».

No atribuir a JonnyFJi la autoría del material de terceros ni eliminar sus avisos. Las referencias a estándares no implican patrocinio, aprobación ni auditoría por sus autores.

## BIP-85 (etapas 8A y 8B)

- Origen: BIP-85, «Deterministic Entropy From BIP32 Keychains», versión 2.1.0 (changelog del 2 de agosto de 2026), repositorio `bitcoin/bips`, archivo `bip-0085.mediawiki`. Licencia indicada en el documento: BSD-2-Clause OR OPUBL-1.0.
- Uso: `test/test_bip85.py` incluye como constantes los vectores publicados (casos 1 y 2 de entropía, mnemonics de 12, 18 y 24 palabras, WIF y xprv) y la xprv maestra de prueba del BIP. No se copia el texto de la especificación.
- Referencia independiente: implementación propia en Python puro (`hashlib` y `hmac`), validada con esos vectores.
