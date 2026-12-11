# Análisis de generación de entropy y verificaciones BIP39

## Actualización local — 10 de noviembre de 2026

Esta sección actualiza el flujo CLI. Las referencias de commits y los
resultados anteriores se conservan como historia, no como identidad del
núcleo actual. No se atribuye un commit remoto a la integración local.

SHA-256 del núcleo ensayado: `b29675e5d91f52fd6c109a777b820945c01c12ef88e6f9926f61cc6e204e20d6`.

La primitiva `generate_entropy(words)` permanece basada en `os.urandom()`;
no describe por sí sola el flujo CLI nuevo. La generación automática pasa
por `generate_automatic_entropy()` y `entropy_cli_support.generate_for_report()`.
El modo CLI predeterminado es `redundant`, experimental, y el modo
`current` utiliza expresamente la primitiva conservada.

### Modos y metadatos

| Modo ejecutado | Significado registrado | Método |
|---|---|---|
| `redundante` | Aportaciones seleccionadas por la política redundante | `sha512-framed` |
| `redundante_reducido` | Continuidad con la pareja Java + JavaScript | `sha512-framed` |
| `actual_respaldo` | Reutilización de aportación aceptada de `python_os` | `python-os-prefix` |
| `actual_explicito` | Solicitud directa de `current`, solo `python_os` | `os.urandom` |

Esta tabla describe resultados; no sustituye las condiciones exactas de
`entropy_policy.py` ni garantiza que cualquier fallo permita continuar.
El proveedor Python secrets, Java o JavaScript no se considera independiente
solo por usar otra interfaz. El combinador no está auditado de forma independiente.

`--entropy-timeout` es positivo y finito, 10 segundos por proveedor por
defecto. Los metadatos registran modos, método, versiones aplicables,
bits y proveedores utilizados, omitidos, fallidos y sus estados.
Se guardan dentro del reporte privado y se describen en TXT. No son una
prueba externa del origen o la incertidumbre de una muestra.

Las importaciones y la enumeración de última palabra no adquieren aportaciones
nuevas por estas opciones. No se añaden filtros por repeticiones ni una
estimación de incertidumbre efectiva a partir de indicadores de patrón.

### Evidencia y límites

La batería corregida de la integración original,
`output/bateria_local_8jy797o3`, registró 25 etapas, 362 métodos unittest,
inventario 73/73 y 49 archivos conservados; código 0, sin fallos ni omisiones.
La suite del ejecutor contiene 33 métodos, ya incluidos en ese acumulado.
Los seis ensayos manuales originales se conservan por separado.

No se sustituye la verificación independiente de BIP32/derivaciones ni
se prueba la imprevisibilidad del material. Detalle:
[Resultados de integración entropy CLI](test/RESULTADOS_ENTROPY_CLI_2026-11-10.md).

### Comprobación posterior en otra copia — 10 de noviembre de 2026

Se preparó otra copia en el mismo equipo Linux, con 64 archivos
seleccionados copiados y verificados, un venv nuevo y dependencias Python
instaladas de nuevo. Se recompilaron las dos fuentes Java para esa copia.
Los runtimes base existentes se reutilizaron; no se declara una instalación
completa desde cero en otro equipo.

El entorno original registró pip 26.3 y la copia nueva pip 22.0.2.
Ambos registraron CPython 3.10.12, mnemonic 0.21, bip-utils 2.9.3
y cryptography 44.0.3. No se igualan retrospectivamente los entornos.

La batería de la copia, `proyecto/output/bateria_local_zelv2gy3`,
terminó con 25 etapas, 362 métodos unittest, inventario 73/73,
49 entradas del manifiesto conservadas y código 0.
Son dos ejecuciones de la batería, no 724 métodos distintos.
La suite individual del ejecutor, de 33 métodos, tampoco se añade
otra vez al acumulado.

Antes de los casos manuales se comprobaron 71 archivos del origen
sin cambios y sin ausencias. Ese registro no se presenta como una
comprobación posterior a los manuales ni de todo el sistema.
Los 64 archivos copiados, las 49 entradas del manifiesto y los
71 archivos del origen corresponden a conjuntos diferentes.

Se añadieron tres casos manuales, separados de los seis anteriores:

| Caso | Resultado registrado | Límite |
|---|---|---|
| Redundante, 12 palabras, testnet | Cuatro proveedores aceptados y utilizados; generación y verificador con código 0 | No demuestra independencia de fuentes ni imprevisibilidad |
| Current explícito, 12 palabras, testnet | Solo python_os; los otros tres no intentados; reporte creado y verificador con mensaje OK | No se capturaron códigos separados de generación y verificación |
| Interactivo, 24 palabras, testnet, passphrase BIP39 vacía | Cuatro proveedores utilizados; verificación del inspector satisfactoria e inspector con código 0 | No verifica independientemente todas las direcciones |

En el tercer caso, el mantenedor confirmó que la ventana temporal
se abrió, mostró el reporte y se cerró al pulsar Enter.
No se declara borrado seguro ni repetición de todos los casos
de timeout, cancelación o error.

La verificación de autenticación, BIP39, seed y estructura de estos
reportes no acredita el origen histórico ni la incertidumbre de sus
aportaciones. Los manuales se conservan aparte y no reescriben el
estado `manual_terminal_tests` del resumen automático.

La recompilación Java no demuestra identidad binaria con la clase
histórica ni compilación reproducible byte a byte. Las clases no
forman parte del manifiesto de 49 archivos de la batería.

Detalle:
[Resultados de preparación de otra copia](test/RESULTADOS_COPIA_ENTROPY_2026-11-10.md).

### Preparación y alcance por plataforma

Instalar solo `requirements.txt` no prepara todos los proveedores
del modo redundante. Deben revisarse los comandos configurados,
los auxiliares, los ejecutables seleccionados y el classpath Java
de la copia que se ejecuta. No basta con consultar PATH o JAVA_HOME.

El diagnóstico de runtimes y la recompilación posterior son registros
distintos. Su detalle se conserva en el
[inventario de runtimes Linux](docs/RUNTIMES_ENTROPY_LINUX_2026-11-10.md)
y en el
[análisis de compatibilidad](ANALISIS_COMPATIBILIDAD_SO.md).

La política de continuidad no garantiza que cualquier error de
configuración o preparación permita generar un reporte.
Las rutas Linux no se consideran portables por defecto.
No se comunica una ejecución nueva Windows/macOS ni recuperación
offline de un reporte antiguo trasladado a otro equipo.

## Referencia del análisis

- Creación del documento: 10 de agosto de 2026.
- Base histórica actualizada a 5 de noviembre de 2026; flujo CLI y
  comprobación posterior de otra copia documentados en las secciones
  locales del 10 de noviembre de 2026.
- Archivo analizado: bip39_seed_report.py.
- Repositorio de referencia: JonnyFJi/bip39-seed-report.
- Commit de referencia:
  `bbcff63daf5ca10b5a0f94218a660fc007e93b72`.
- El SHA-256 siguiente identifica el script analizado, no este documento.
- SHA-256 del script de referencia:
  `365fafdfa71f9c0a91c088c4428335a5b96fbbce99434bff112d7152736bf55e`.

Los números de línea y las conclusiones deben revisarse cuando cambie el código de referencia. El hash identifica los bytes del archivo; no certifica su procedencia ni la seguridad del entorno.

### Actualización posterior de referencia

Este análisis conserva como base la versión y el hash indicados arriba.

El commit 103c19637ed5b8c50c3117bf937a9c5332196059 incorpora posteriormente
el endurecimiento del contenedor cifrado y su suite de regresión.

La versión del parche de contenedor incorporada en ese commit tiene SHA-256:

7e108699d9625054fbe2ba3750afa2b932f4b1903bda058a278c255bb23fc21a

Los pendientes históricos deben interpretarse respecto de la base
analizada. El estado actual del contenedor y sus pruebas se documenta
en CHANGELOG.md y test/README.md.

### Actualización posterior de escritura y pruebas Windows

El commit 5df71bc4573d9fbbc57f2c7be466409a30fb67eb identifica la publicación
del parche de escritura sin reemplazo y sus pruebas.

SHA-256 de esa versión del script:

```text
df80621c8a2f2adef15c370783319c88ba4593f31ed92c03c08a0d5248cc9d3f
```

Este parche modifica escritura y exportación, no el procedimiento de
generación de entropy, las conversiones BIP39 ni la derivación de seed.

La suite Linux de escritura pasó 15 métodos sin omisiones. Los resultados
Windows comunicados el 22 de octubre de 2026 aprobaron 10 métodos y
omitieron 5; no demuestran los casos omitidos.

El detalle de entornos, batería manual y limitaciones se conserva en
ANALISIS_COMPATIBILIDAD_SO.md.

Los controles de escritura y sus resultados no certifican la
imprevisibilidad de la entropy ni la seguridad del equipo.

### Actualización posterior del runner y última palabra

El 23 de octubre de 2026 se comunicó un ensayo local Linux del parche
de validación del runner BIP39 y aclaración del mensaje de última palabra.

SHA-256 del script ensayado:

```text
a0239df849b808f32ee097af7dc1052d3c899e1ceb8f27357b9c323795411538
```

El parche rechaza suites vacías, exige english cuando la raíz es
un objeto y valida estructura y campos antes de ejecutar conversiones.
Los errores previstos se notifican desde la CLI con código de salida 1.

También aclara que los valores posibles del checksum no representan
la cantidad de palabras candidatas. No modifica el algoritmo de búsqueda,
la generación de entropy, las conversiones BIP39 ni la derivación de seed.

Pasaron los 24 vectores distribuidos y los ocho métodos nuevos.
La comprobación CLI de suite vacía terminó con el rechazo previsto.

El detalle del entorno y de las demás suites ejecutadas se registra
en ANALISIS_COMPATIBILIDAD_SO.md.

El cuarto campo BIP32 sigue sin verificarse y permanecen pendientes
los vectores independientes de clave maestra y derivaciones.

### Actualización posterior de UX y batería Linux

El parche UX y su batería se identifican por SHA-256 del script:

```text
1f92a16c69c1566b9e228a9d7ca1d9cc3b066cad01ce0bc76be05b0fee88816f
```

Se reduce la presentación por defecto y se añaden avisos al contexto privado,
sin alterar generación, conversiones, NFKD, seed, derivaciones, perfil KDF
o publicación. Los reportes conservan los datos y GAP limit.

Las baterías Linux del 31 de octubre y 2 de noviembre de 2026 completaron
sus ocho etapas, 70/70 entradas del inventario y control de 11 archivos
protegidos, sin fallos u omisiones. El detalle de entorno y tiempos
se conserva en ANALISIS_COMPATIBILIDAD_SO.md.

La suite complementaria comprueba primitivas y estructura de derivaciones,
pero no resuelve todos los casos excepcionales ni sustituye vectores
independientes completos. El cuarto campo BIP32 sigue sin verificarse.
Los resultados no certifican la imprevisibilidad de entradas ni el host.

Windows/macOS quedan diferidos fuera del alcance activo; los registros
históricos no se atribuyen al hash nuevo.

### Actualización posterior del inspector y del ejecutor — 5 de noviembre de 2026

La publicación revisada se identifica por el commit:

```text
107e527b8507e8f257ee0a093ff1a90ce02744ad
```

SHA-256 del núcleo conservado:

```text
b09fcc4f292283b8d5e6f4470dc3858a079b209b1c3ccb579be27cdec51b5174
```

El endurecimiento afecta a la validación del reporte interno y al
protocolo de resultados de la batería. No modifica la generación
mediante os.urandom, las conversiones BIP39, NFKD, seed o derivaciones.

La suite del inspector alcanza 42 métodos y la suite del ejecutor
contiene 20. Se comunicaron dos baterías satisfactorias de diez etapas,
con inventario del núcleo 70/70 y archivos protegidos sin cambios.

Estos controles no estiman la incertidumbre real de una muestra
de entropy ni certifican su imprevisibilidad.

No se incorpora una decisión adicional de Continuar/Abortar basada
en una valoración no concluyente de la muestra. Tampoco se introducen
puntuaciones de seguridad, filtros de patrones o regeneraciones
silenciosas.

Los resultados automáticos y la verificación manual del export
se conservan por separado en
[test/RESULTADOS_ENDURECIMIENTO_2026-11-05.md](test/RESULTADOS_ENDURECIMIENTO_2026-11-05.md).

Las referencias anteriores permanecen como historial de otras revisiones.

## Objetivo y alcance

Documentar cómo el script obtiene entropy, la transforma en una mnemonic y deriva una seed, y distinguir las comprobaciones implementadas de las propiedades que el programa no puede certificar.

Este documento no es una auditoría independiente, no certifica la imprevisibilidad de una entrada y no recomienda uso con fondos reales.

## Generación de entropy: primitiva conservada y flujo CLI

### Primitiva conservada; no es todo el flujo CLI predeterminado

```python
def generate_entropy(words):
    if words not in VALID_WORD_COUNTS:
        raise ValueError("BIP39 solo admite 12, 15, 18, 21 o 24 palabras.")
    return os.urandom({12: 16, 15: 20, 18: 24, 21: 28, 24: 32}[words])
```

### Generación sin filtro por repeticiones

La versión actual genera entropy y acepta la mnemonic resultante sin regenerarla para evitar palabras repetidas.

Las repeticiones, palabras cercanas en la wordlist o secuencias simples no invalidan por sí solas una mnemonic generada desde una fuente adecuada.

El programa puede describir esos patrones, pero no los utiliza para asignar un score de seguridad ni para certificar imprevisibilidad.

### Fuente y tamaños de entrada

`generate_entropy()` solicita bytes a `os.urandom()`. Es la primitiva
utilizada por `current`; el modo CLI predeterminado es ahora redundante,
según la actualización local inicial de este documento.

El programa depende del funcionamiento del sistema, Python y sus dependencias. No comprueba retrospectivamente la imprevisibilidad de los bytes recibidos ni la ausencia de compromisos del entorno.

No se afirma que la llamada sea siempre no bloqueante: su comportamiento depende de la plataforma, la versión de Python y la inicialización del generador del sistema.

| Palabras | Bytes de entrada | Bits de entrada |
|---:|---:|---:|
| 12 | 16 | 128 |
| 15 | 20 | 160 |
| 18 | 24 | 192 |
| 21 | 28 | 224 |
| 24 | 32 | 256 |

Estos tamaños corresponden al formato BIP39. Tener esa longitud no demuestra que una entrada manual sea aleatoria o imprevisible.

La función rechaza números de palabras fuera de los tamaños admitidos.
Las entradas hexadecimal y binaria se validan por formato y longitud.
La importación de mnemonic se valida por número de palabras, wordlist y checksum.

## Transformación BIP39 y material maestro BIP32

### Código analizado

```python
def entropy_to_mnemonic(entropy):
    return Mnemonic("english").to_mnemonic(entropy)

def mnemonic_seed(mnemonic, passphrase=""):
    return Bip39SeedGenerator(normalize_text(mnemonic)).Generate(
        normalize_text(passphrase)
    )
```

### Flujo de transformación

#### 1. Entropy a mnemonic

El script utiliza Mnemonic("english").to_mnemonic(entropy).

BIP39 combina los bits de entrada con los primeros ENT/32 bits de SHA-256 de la entrada. La secuencia resultante se divide en grupos de 11 bits que corresponden a índices de la wordlist.

La versión actual comprueba localmente la lista inglesa embebida y su igualdad de contenido y orden con la lista efectiva de mnemonic.
La comprobación no certifica toda la implementación de las dependencias.

#### 2. Mnemonic a seed

mnemonic_seed() utiliza Bip39SeedGenerator y normaliza la mnemonic y la passphrase mediante Unicode NFKD.

La derivación BIP39 utiliza PBKDF2-HMAC-SHA512 con 2048 iteraciones y produce una seed de 64 bytes.

La passphrase es opcional. En modo interactivo se solicita dos veces y se compara en su forma normalizada. Dos entradas vacías representan la passphrase vacía.

Este documento no atribuye un máximo de 256 bytes a la passphrase: el script no define expresamente ese límite.

#### 3. Seed a material maestro BIP32

bip32_master_key() calcula HMAC-SHA512 con la clave "Bitcoin seed".

Las dos mitades de 32 bytes se presentan como clave privada maestra y chain code. El campo bip32_root_key concatena esas mitades en hexadecimal; no es una clave extendida serializada xprv/tprv.

La validación explícita del caso excepcional de escalar maestro inválido y los vectores independientes BIP32 siguen pendientes en esta revisión.
Las derivaciones de direcciones utilizan bip-utils.

## Vectores de referencia y alcance de las pruebas

El repositorio distribuye test/vectors.json. En la base histórica
analizada, el script utiliza el bloque english cuando está presente.
El endurecimiento posterior se identifica en «Actualización posterior
del runner y última palabra»; no debe confundirse con aquella base.

Ejemplo Linux desde la raíz del proyecto, con el entorno ya preparado:

```bash
PY="$PWD/.venv-regresion-entropy-cli/bin/python"
"$PY" bip39_seed_report.py --run-tests --vectors-file test/vectors.json
```

Resultado registrado con la suite distribuida:

```text
Test vectors BIP39: OK (24 casos)
```

El runner comprueba, para cada caso ejecutado:

- Conversión de entropy a mnemonic esperada.
- Seed esperada con la passphrase pública TREZOR.
- Conversión inversa de mnemonic a entropy.

El runner admite vectores de tres o cuatro elementos, pero no verifica el cuarto campo de clave extendida. Por tanto, estos resultados no certifican todas las operaciones BIP32 ni las derivaciones BIP44, BIP49, BIP84 y BIP86.

En la base histórica analizada estaban pendientes:

- Rechazar suites vacías.
- Exigir de forma explícita el bloque de idioma esperado.
- Manejar errores de archivo, permisos, JSON y formato con mensajes claros.

Estos controles se incorporaron posteriormente en la versión identificada
en «Actualización posterior del runner y última palabra», con pruebas
de regresión y una comprobación negativa desde la CLI.

Continúa pendiente añadir vectores independientes de clave maestra
y derivaciones. El cuarto campo de los vectores no se verifica como
clave extendida BIP32.

Actualización del 11 de diciembre de 2026: el repositorio fija ahora
direcciones de BIP44, BIP49, BIP84 y BIP86 (incluidas tres direcciones Taproot
oficiales) y claves de cuenta publicadas, cruzadas con Bitcoin Core v25.0.0 y
v32.1. Siguen pendientes los vectores independientes de clave maestra y de
casos excepcionales, y el cuarto campo de los vectores BIP39 sigue sin
verificarse como clave extendida.

El modo --run-tests no solicita secretos ni genera un export.
Las opciones sensibles por CLI no pueden combinarse con ese modo.

## Tamaño del espacio y límites de interpretación

Una entrada de 128 bits tiene 2^128 valores posibles; una de 256 bits tiene 2^256 valores posibles.

Esas cifras describen el espacio de entradas. Interpretarlas como incertidumbre efectiva requiere que el proceso de selección sea adecuado y no predecible para un adversario.

El checksum agrega estructura de validación, no nuevos bits independientes de imprevisibilidad.

Una entrada formada por ceros puede tener longitud válida y convertirse en una mnemonic válida, pero es completamente predecible.

La seed derivada tiene 512 bits de longitud, pero esa longitud no convierte una entrada débil en una fuente de 512 bits de incertidumbre.

El módulo random no debe confundirse con una fuente criptográfica.
`current` utiliza `os.urandom()`; la generación CLI predeterminada utiliza
la política redundante experimental descrita al principio.

La recolección mediante dados, monedas u otros procedimientos físicos no se evalúa en este documento y no está implementada como ceremonia en la versión analizada.

## Controles y limitaciones

### Controles actuales

- Generación automática redundante experimental por defecto; `current`
  explícito mediante `os.urandom()`, con modos y metadatos diferenciados.
- Aceptación sin filtros por palabras repetidas.
- Validación BIP39 de formato y checksum.
- Comprobación de wordlist embebida y efectiva.
- Indicadores de patrón sin score criptográfico.
- Entrada interactiva sin eco, con comprobación de TTY.
- Confirmación de passphrase normalizada.
- Bloqueo predeterminado de secretos por argumentos CLI.

### Límites de generación e importación

El script no puede certificar:

- La salud del generador del sistema.
- La ausencia de malware o modificaciones en las dependencias.
- La imprevisibilidad de una entrada manual.
- El origen histórico de una mnemonic importada.
- La ausencia de errores de copia o respaldo.

No se implementa mezcla de entropy física. No debe recomendarse combinar fuentes sin un procedimiento diseñado, revisado y probado.

### Cifrado del reporte: control distinto de la entropy

La exportación nueva utiliza scrypt con salt aleatorio y AES-256-GCM en un contenedor versionado.

SHA-256 directo permanece exclusivamente en el descifrado histórico para compatibilidad. Los exports nuevos no utilizan ese método.

Los ensayos registrados de cifrado y compatibilidad pasaron, pero no certifican la imprevisibilidad del material BIP39 ni la fuerza de cualquier contraseña elegida por el usuario.

En la base histórica analizada estaban pendientes la validación estricta
del contenedor y los límites de tamaño. Ambos controles se incorporaron
posteriormente con su suite de regresión.

La escritura sin reemplazo se incorporó posteriormente y cuenta con
pruebas según el alcance de cada plataforma. Requiere enlaces duros y
una carpeta de salida de confianza.

Continúan abiertos la durabilidad del directorio y la separación de perfiles
de reporte. La revisión de ACL y casos omitidos Windows queda diferida,
fuera del alcance activo Linux y sin bloquear este hito.

### Uso de prueba

Utilizar exclusivamente material ficticio, preferentemente offline y en un entorno controlado. La ejecución offline no garantiza seguridad.
No publicar mnemonic, passphrase, seed, WIF o exports privados.

## Conclusión

La primitiva histórica y conservada obtiene bytes mediante `os.urandom()`.
La CLI local actual añade generación redundante experimental y conserva
`current` explícito; ambos usan tamaños BIP39 válidos y no filtran repeticiones.
La validación de formato, wordlist y checksum no certifica imprevisibilidad.

Los 24 vectores de referencia ejecutados respaldan las conversiones y la derivación de seed comprobadas, no una certificación completa del programa ni de todas las derivaciones.

La comprobación posterior en otra copia añadió instalación de paquetes
en un venv nuevo, recompilación Java, otra batería satisfactoria de
25 etapas y tres casos manuales separados. Estos resultados respaldan
los flujos ejecutados en ese entorno, no una estimación de incertidumbre,
independencia entre proveedores, identidad binaria reproducible ni
recuperación offline en otro equipo.

El export nuevo utiliza scrypt y AES-256-GCM. El método histórico se conserva únicamente para descifrado compatible.

El programa no certifica la imprevisibilidad de una entrada ni la seguridad del entorno.

El proyecto permanece educativo y no ha sido auditado de forma independiente para custodia o producción.
La decisión de uso corresponde al usuario. El proyecto no presenta sus resultados ni sus pruebas como una certificación de seguridad para custodiar fondos.

## Referencias

- BIP39 Specification: https://github.com/bitcoin/bips/blob/master/bip-0039.mediawiki
- Trezor python-mnemonic: https://github.com/trezor/python-mnemonic
- Python os.urandom(): https://docs.python.org/3/library/os.html#os.urandom
