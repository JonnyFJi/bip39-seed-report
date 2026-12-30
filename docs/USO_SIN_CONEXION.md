# Uso sin conexión: preparar con red, desconectar y ejecutar

En el uso previsto el programa no abre conexiones de red. La **instalación** sí las necesita: pip descarga los paquetes Python, y Java y Node los instala el sistema operativo o el propio usuario. Por eso el procedimiento general es: preparar el entorno con red, comprobarlo, desconectar el equipo y solo entonces ejecutar la herramienta.

El 12 de diciembre de 2026 los 24 vectores BIP39 se ejecutaron sin interfaz de red (`unshare -rn`) y una búsqueda en los módulos Python fuera de `test` y en los auxiliares Node y Java no encontró importaciones de módulos de red. Es una observación, no una garantía. El 14 de diciembre de 2026 los 24 vectores se repitieron sin interfaz de red con el
bloqueo de 21 paquetes. Estar sin red no certifica el equipo, el intérprete ni la cadena de suministro.

## Qué necesita cada operación

| Operación | Python y dependencias | JDK (`javac`) y Java | Node | Clase Java compilada |
|---|---|---|---|---|
| Inspector (verificar y descifrar) | Sí | No | No | No |
| Importar entropía, mnemonic, seed o clave extendida | Sí | No | No | No |
| Generar con `--entropy-mode current` | Sí | No | No | No |
| Generar en modo redundante (predeterminado) | Sí | Sí | Sí | Sí |

Instalar `requirements.txt` no instala Java ni Node ni compila las fuentes Java. Para compilar se necesita un JDK con `javac`; con solo el ejecutable `java` no basta. Algunas vías de lectura del inspector tienen requisitos propios (sesión gráfica, GNOME Terminal, `python3-tk`); consulta la sección de inspección.

## Elegir un perfil

| Perfil | Cuándo usarlo | Qué se prepara |
|---|---|---|
| A. Preparar y desconectar el mismo equipo | Caso normal | Todo, con red, en el equipo que se usará; después se desconecta |
| B. Equipo que nunca tendrá red | Aislamiento total | Todo, en otro equipo con red, de la misma arquitectura y sistema, y se traslada |
| C. Solo modo `current` | Se acepta no usar la generación redundante | Solo las dependencias Python |

El perfil A no necesita un directorio `wheelhouse`: la arquitectura es la del propio equipo. El directorio `wheelhouse/` se excluye del repositorio (`.gitignore`) y no se publica: contiene binarios que dependen de la plataforma.

## Comprobación inicial de la plataforma

```bash
uname -m
python3 --version
ldd --version | head -1
```

Las dependencias fijadas en `requirements.txt` se generaron para CPython 3.10 en Linux x86_64 y se comprobaron con CPython 3.13 el 30 de diciembre de 2026 (instalación con hashes y `pip check`). Los wheels de `cryptography` 51.0.1 y PyNaCl 1.6.2 son `manylinux_2_34`, así que se requiere glibc 2.34 o superior. Para otra arquitectura, otro sistema u otra versión de Python hay que regenerar el bloqueo y repetir las pruebas; este procedimiento no lo cubre. Las pruebas sin red de los perfiles A y B (más abajo) se hicieron con CPython 3.10.12; no se repitieron con CPython 3.13.

## Perfil A: preparar y desconectar el mismo equipo

Con el equipo conectado:

1. Instala `python3-venv`. Con el bloqueo de 21 paquetes (14 de diciembre de 2026) los paquetes Python se instalan como wheels: `pip` ya no construye `crcmod` ni `ed25519-blake2b` y, en CPython 3.10 sobre Linux x86_64, no hacen falta compilador ni cabeceras de Python para estas dependencias.

```bash
sudo apt install python3-venv
```

2. Crea el entorno virtual e instala las dependencias. Basta con actualizar `pip`; ya no hace falta instalar `wheel`.

```bash
python3 -m venv .venv-verificacion
PY="$PWD/.venv-verificacion/bin/python"
"$PY" -m pip install --upgrade pip
"$PY" -m pip install -r requirements.txt
"$PY" -m pip check
```

`pip install -r requirements.txt` activa por sí mismo la verificación de hashes.

3. Comprueba Java. Debe haber JDK, no solo runtime:

```bash
java -version
javac -version
```

Si falta `javac`, instala un JDK 11 con el gestor de paquetes del sistema (por ejemplo, `openjdk-11-jdk-headless` en Linux Mint 21 y Ubuntu 22.04).

4. Prepara Node según `docs/INSTALACION_LINUX.md`. El runtime debe estar en la ruta que usa la configuración del proyecto; un `node` distinto en el `PATH` no la sustituye. Revisa la procedencia, el hash y la arquitectura de lo que descargues.

5. Comprueba toda la preparación sin modificar nada:

```bash
"$PY" preparar_runtimes_entropy.py
```

Debe terminar con `LISTO` (código 0). Con `PREPARACIÓN INCOMPLETA` (código 3) indica qué falta. Si solo faltan las clases Java y `javac` funciona, el asistente opcional las compila sin sobrescribir compilados existentes:

```bash
"$PY" preparar_runtimes_entropy.py --compilar
```

El asistente no instala Java, `javac` ni Node. La carpeta `build/` no se publica en el repositorio.

6. Ejecuta las pruebas:

```bash
"$PY" bip39_seed_report.py --run-tests --vectors-file test/vectors.json
"$PY" test/ejecutar_bateria_local.py
```

7. **Desconecta el equipo** (cable y Wi-Fi) y comprueba que no hay salida a la red:

```bash
ip route
ping -c1 -W2 1.1.1.1
```

`ip route` no debe mostrar ruta por defecto y el `ping` debe fallar.

8. Repite sin red la comprobación y, con material ficticio, una generación de prueba:

```bash
"$PY" preparar_runtimes_entropy.py
"$PY" bip39_seed_report.py -w 12 -n testnet --entropy-mode redundant
```

El reporte debe indicar el modo ejecutado y los estados de los proveedores. No uses material real en estas pruebas.

## Perfil B: equipo que nunca tendrá red

Este perfil exige preparar todo en **otro** equipo con red, con la misma arquitectura, el mismo sistema operativo, el mismo Python y una glibc igual o superior. No copies el entorno virtual (`.venv-*`): no es portable. Se traslada el código, el `wheelhouse` y los runtimes.

**En el equipo con red:**

1. Clona el repositorio y verifica el núcleo:

```bash
git clone https://github.com/JonnyFJi/bip39-seed-report.git
cd bip39-seed-report
git rev-parse --short HEAD
sha256sum -c bip39_seed_report.py.sha256
```

2. Construye el `wheelhouse`. Con el bloqueo de 21 paquetes todo son wheels de PyPI: `pip wheel` solo descarga y comprueba los hashes de `requirements.txt`, sin compilar nada:

```bash
sudo apt install python3-venv
python3 -m venv /tmp/venv-build
PY=/tmp/venv-build/bin/python
"$PY" -m pip install --upgrade pip
"$PY" -m pip wheel --require-hashes -r requirements.txt -w wheelhouse
ls wheelhouse/*.whl | wc -l
(cd wheelhouse && sha256sum -- *.whl > SHA256SUMS)
```

El recuento debe dar 21. `SHA256SUMS` comprueba la integridad del traslado; como los wheels son los mismos de `requirements.txt`, la instalación sin red puede usar ese archivo con `--require-hashes`.

Para conservar y recuperar un reporte cifrado ya existente consulta [Conservación y recuperación de reportes](RECUPERACION_REPORTES.md), que usa otro procedimiento (instantánea del entorno con `pip freeze`).

3. Empaqueta el código y el `wheelhouse` y calcula sumas:

```bash
git archive --prefix=bip39-seed-report/ -o ../bip39-seed-report-src.tar HEAD
tar -cf ../wheelhouse.tar wheelhouse
cd .. && sha256sum bip39-seed-report-src.tar wheelhouse.tar > USB-SHA256SUMS
sha256sum USB-SHA256SUMS
```

Anota por otro medio el último hash para compararlo en el equipo aislado.

4. Obtén también el JDK 11 y el runtime Node con sus dependencias, verificando su procedencia y su hash. **Este paso no está probado en el proyecto y depende de la arquitectura y del sistema operativo**: un resultado correcto en un equipo no se extrapola a otros; usa el mecanismo de tu distribución para llevar paquetes a un equipo sin red.

**En el equipo aislado**, ya desconectado:

```bash
sha256sum USB-SHA256SUMS
sha256sum -c USB-SHA256SUMS
tar -xf bip39-seed-report-src.tar
tar -xf wheelhouse.tar -C bip39-seed-report
cd bip39-seed-report
sha256sum -c bip39_seed_report.py.sha256
(cd wheelhouse && sha256sum -c SHA256SUMS)
python3 -m venv .venv-verificacion
PY="$PWD/.venv-verificacion/bin/python"
"$PY" -m pip install --no-cache-dir --no-index --find-links wheelhouse --require-hashes -r requirements.txt
"$PY" -m pip check
```

Después instala JDK y Node y ejecuta `"$PY" preparar_runtimes_entropy.py` y, si falta la clase Java, `--compilar` (la compilación no necesita red). Por último ejecuta los vectores y las suites como en el perfil A.

## Perfil C: solo el modo `current`

`--entropy-mode current` solicita expresamente la primitiva `generate_entropy()`, basada en `os.urandom()`. No usa Java ni Node y requiere solo las dependencias Python (perfil A o B, sin los pasos de Java y Node):

```bash
"$PY" bip39_seed_report.py -w 12 -n testnet --entropy-mode current
```

El reporte registra el modo `actual_explicito`. No es lo mismo que el respaldo automático del modo redundante (`actual_respaldo`). La generación redundante es una integración experimental y no se certifica la independencia de sus fuentes ni una mejora cuantificada de seguridad; elegir `current` no es una degradación demostrada, sino una decisión del usuario.

## Estado de las pruebas de este procedimiento

- Perfil A: preparado y comprobado el 13 de diciembre de 2026 en Linux Mint 21 (x86_64, CPython 3.10.12, glibc 2.35, OpenJDK 11.0.33.1, Node v24.22.2): `pip check` sin errores y `preparar_runtimes_entropy.py` con `LISTO` y cuatro proveedores con ejecutables presentes. No se repitió esa comprobación con el equipo desconectado.
- Perfil B, parte Python: probada el 13 de diciembre de 2026 en otro equipo Linux Mint x86_64 sin red, con CPython 3.10.12 y glibc 2.35: instalación desde el `wheelhouse`, `pip check`, 24 vectores BIP39 y tres suites de pruebas.
- Bloqueo de 21 paquetes (14 de diciembre de 2026, con `bip-utils` 2.14.1): en el equipo de trabajo (Linux Mint 21, CPython 3.10.12) se construyeron 21 wheels con `pip wheel --require-hashes -r requirements.txt` y se instalaron en un entorno nuevo con `unshare -rn`, `--no-index` y `--require-hashes -r requirements.txt`; `pip check` sin errores. Las pruebas anteriores de los perfiles A y B usaron el bloqueo de 15 paquetes y la prueba del 13 de diciembre en otro equipo aislado no se repitió con el nuevo.
- Perfil B, Java y Node: no probados sin red. Su instalación depende de la arquitectura y del sistema operativo, así que una prueba correcta en un equipo no cubre otros.
- Perfil C: la generación `current` se ejercitó en la revisión del 10 de noviembre de 2026; no se repitió con este procedimiento.
- Otras arquitecturas, otros sistemas y Windows o macOS quedan fuera de lo comprobado. Estos resultados no son una auditoría independiente ni una certificación para custodiar fondos.
