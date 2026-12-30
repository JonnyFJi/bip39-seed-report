# Política de seguridad

## Alcance del proyecto

BIP39 Seed Report es una herramienta educativa y experimental.
No está auditada de forma independiente para custodia o producción.

La decisión de uso corresponde al usuario. Las pruebas y controles
documentados no constituyen una certificación de seguridad para
custodiar fondos.

No consulta la red Bitcoin ni construye, firma o transmite transacciones.

En el uso previsto no abre conexiones de red. El 12 de diciembre de 2026 los 24 vectores BIP39 se ejecutaron sin interfaz de red
(`unshare -rn`) y una búsqueda sin coincidencias no encontró importaciones de módulos de red en los módulos Python (fuera de
`test/`) ni en los auxiliares Node y Java. Es una observación, no una garantía. Tras actualizar `bip-utils` a 2.14.1 (14 de diciembre de 2026) los 24 vectores se
repitieron sin interfaz de red con el bloqueo de 21 paquetes. Ese bloqueo instala además `requests`, `urllib3`, `certifi`,
`charset-normalizer` e `idna`, dependencias de `pytoniq-core-fork` que el proyecto no importa; al importar `bip_utils` se
carga `pytoniq_core`, pero no `requests`, `urllib3` ni `certifi`. La instalación sí requiere red: `pip` descarga las
dependencias, fijadas con hashes en `requirements.txt`, y Java y Node los instala el sistema operativo. La preparación de un equipo
aislado con un directorio local de wheels verificados con SHA-256 se probó en el mismo equipo sin red; la instalación desde el `wheelhouse` se probó el 13 de diciembre de 2026 en otro equipo aislado (solo la parte Python; Java y Node sin red siguen sin probar). Esas pruebas usaron el bloqueo de 15 paquetes; con el de 21,
la instalación desde un directorio local de wheels con `--no-index` y `--require-hashes`, sin interfaz de red
(`unshare -rn`), se probó el 14 de diciembre de 2026 solo en el mismo equipo. Los hashes no certifican la procedencia ni los componentes nativos de los paquetes. Con el bloqueo de 21 paquetes vigente
desde el 14 de diciembre de 2026, todos se instalan desde wheels en CPython 3.10 y, desde el 30 de diciembre de 2026, en CPython 3.13 sobre Linux x86_64:
`pip` no construye
ninguno y en esa plataforma no hay dependencias de compilación sin hashes.

Avisos conocidos de dependencias: el 14 de diciembre de 2026 `pip-audit --no-deps --disable-pip -r requirements.txt`
sobre el bloqueo de 21 paquetes informó «No known vulnerabilities found». El 12 de diciembre de 2026 había marcado un solo
aviso, en `ecdsa` 0.19.2 (PYSEC-2026-1325, alias CVE-2024-23342): un ataque de temporización de tipo Minerva sobre la curva
P-256 sin versión corregida. Ese aviso ya no aplica al entorno fijado: según sus notas de versión, `bip-utils` 2.14.0
sustituyó `ecdsa` por `cryptography` para P-256 y eliminó su implementación de secp256k1, y `ecdsa` ya no figura en
`requirements.txt` (PR #69). La alerta n.º 6 de Dependabot, que correspondía a ese aviso, figura como «fixed». Es una
consulta puntual; la base de avisos cambia con el tiempo y la ausencia de avisos no certifica los paquetes.

La verificación activa de esta etapa se realiza en Linux. Windows y macOS
quedan fuera del alcance activo; requieren revisión por quien los utilice.
Eso no implica compatibilidad aprobada ni retiro de las funciones existentes.

Decisión del 30 de diciembre de 2026: Linux es el único sistema operativo que el mantenedor prueba y mantiene. Windows y macOS no
se prueban, no se declara soporte para ellos y su uso queda bajo la responsabilidad de quien los ejecute. Los resultados históricos
de Windows no son comparables entre sí ni certifican la versión actual; véase
[Alcance por sistema operativo](docs/ALCANCE_SISTEMAS_OPERATIVOS.md).

## Material sensible

El programa procesa entropy, mnemonic, passphrase, seed y claves privadas.
El reporte privado debe tratarse como secreto, incluso cifrado.

No publicar esos datos en issues, pull requests, capturas o logs.
No adjuntar exports privados para comunicar un fallo.

## Generación automática y proveedores experimentales

La CLI utiliza generación redundante experimental por defecto. Selecciona
aportaciones de `python_os`, `java_secure_random`, `javascript_webcrypto`
y `python_secrets` según la política implementada. `current` solicita
expresamente `os.urandom()` sin intentar los otros proveedores.

La redundancia de interfaces no prueba independencia: pueden compartir
fuentes del sistema operativo. El combinador `sha512-framed` no cuenta
con auditoría criptográfica independiente ni acredita un incremento
cuantificado de seguridad. No corrige un sistema comprometido.

El modo ejecutado puede diferir del solicitado. El reporte registra
redundancia, reducción o respaldo según corresponda. El respaldo automático
reutiliza una aportación aceptada de `python_os`; no debe confundirse con
`current` ni anunciarse como una nueva adquisición independiente.
Una preparación inválida o una combinación inadmisible puede detener la operación.
Lo mismo ocurre si falta un módulo del proyecto que esa generación necesita (por ejemplo
`entropy_cli_support.py`): la operación se detiene con un mensaje de error, sin exportar nada.

Si el runtime de Node no coincide con el perfil que exige su auxiliar (versión de Node y de OpenSSL,
plataforma, arquitectura o modo FIPS), o si el algoritmo fuerte de `SecureRandom` de Java no es el
esperado, el proveedor se registra como no disponible y la política continúa con los demás, con
aviso. Los errores de protocolo (argumentos, opciones del runtime o salida que no es una tubería)
siguen deteniendo la operación.
El mensaje de ese error nombra al proveedor afectado (su identificador, nunca la salida del auxiliar)
y sugiere comprobar los runtimes con `preparar_runtimes_entropy.py` o usar `--entropy-mode current` de forma
explícita.

En cuanto a los runtimes, `entropy_integrity.py --verificar` solo comprueba que Java (11 o posterior) y Node
respondan a su consulta de versión. El perfil exacto (versión de Node y de OpenSSL, plataforma,
arquitectura, modo FIPS y algoritmo fuerte de `SecureRandom`) lo evalúan los auxiliares al
generar: tras actualizar un runtime, un desajuste aparece entonces como proveedor no disponible,
con aviso, y la política continúa con los demás. Para consultar el Node o el Java configurados
pueden usarse `inspect_node_entropy.py --configurado` e `inspect_java_entropy.py --configurado`.

Antes de cada generación redundante se comprueba, proveedor por proveedor, que los auxiliares
coincidan con los hashes de `entropy_helpers.sha256` (versionado) y, para Java, con el registro
local de las clases compiladas (`build/entropy_java/classes.sha256`), y que Java (11 o posterior)
y Node respondan a su consulta de versión. Un proveedor que no pasa la comprobación no se ejecuta:
se registra como no disponible y la política continúa con los demás, con aviso. Si falta o no es
válido `entropy_helpers.sha256`, la operación se detiene. El manifiesto y el registro están en la
carpeta del proyecto, junto a lo que protegen: detectan cambios accidentales o posteriores, no
protegen frente a quien pueda escribir en esa carpeta, y la comprobación previa no elimina la
carrera entre verificar y ejecutar. Los binarios de Java y Node no se fijan por hash.
El registro de las clases guarda además el hash de `JavaEntropyProvider.java` con que se compilaron
(`preparar_runtimes_entropy.py --compilar`) o con que se registraron (`entropy_integrity.py --registrar-clases`,
que declara que las clases corresponden a la fuente actual); si no coincide con el manifiesto, el proveedor
Java se omite hasta recompilar y registrar de nuevo. Un registro sin ese dato se rechaza: el proveedor Java se omite hasta volver a registrar las clases.

`entropy_generation` está dentro del contenido privado cifrado. Su
autenticación protege contra alteración no autorizada del reporte bajo
las condiciones del contenedor; no verifica de forma externa el origen,
la salud ni la imprevisibilidad de los bytes declarados.

Los subprocesos y runtimes amplían los componentes que deben protegerse.
El manifiesto de fuentes no certifica los binarios de Python, Java o Node,
sus bibliotecas ni toda la cadena de suministro. Un runtime aislado en
una carpeta de usuario no es un sandbox de seguridad.

El inventario de versiones, rutas y hashes identifica componentes observados;
no certifica su procedencia ni que estén libres de modificaciones maliciosas.
Instalar paquetes en un venv nuevo no reinstala ni verifica por sí solo
el intérprete base, Java, Node o el sistema operativo.

La recompilación Java de la copia ensayada es un registro distinto del
inventario de la clase histórica. No demuestra identidad binaria ni
compilación reproducible. Las clases compiladas no forman parte del
manifiesto de 49 archivos de esas baterías; sus hashes registrados
antes de la batería no se presentan como una comprobación posterior
a todos los ensayos.

El timeout de entropy es por proveedor, no un timeout global. No limita
las lecturas de contraseñas ni el tiempo de revisión en el visor.


## Passphrase generada en el modo interactivo

El modo interactivo ofrece generar una passphrase BIP39 de 6, 8, 10 o 12
palabras de la lista en inglés, con `os.urandom` y muestreo con rechazo.
Se elige entre cinco candidatos por lote, por número o por sorteo, y se
admiten hasta tres lotes. Se muestra una vez y, si la comprobación falla,
hay hasta dos vistas adicionales; debe reescribirse dos veces sin eco. No
se guarda en el reporte: este registra solo metadatos no secretos, incluido
el mínimo de entropía estimado.

Elegir entre candidatos reduce la entropía respecto de palabras uniformes:
unos 3 bits con un lote y hasta 4 con tres lotes en elección manual, y hasta
2 bits con tres lotes en sorteo. Es una cota estimada; no mide la
imprevisibilidad real de quien elige. El tope de lotes tampoco impide
reiniciar el programa para obtener otros candidatos.

La limpieza visual de la terminal no borra el scrollback ni garantiza ocultar
capturas o grabaciones, y la passphrase pasa por la memoria del proceso. Los
menús del modo interactivo (entrada, longitud, red, selección de la última
palabra y passphrase) esperan como máximo 360 segundos por selección y, al
agotarse, cancelan la operación sin exportar. Esos menús exigen una terminal
real. La única lectura con `input()` sin plazo es la de entrada visible de
texto, que el flujo principal no utiliza.

## Entrada revisable de material sensible

Desde la etapa 7B, el modo interactivo (`-i`, con la entrada y la salida estándar en una terminal real) ofrece, tras
escribir una entrada oculta (opciones 2 a 7 del menú y passphrase BIP39 propia), un menú para verla temporalmente,
confirmarla, reingresarla o cancelarla. Sin terminal real se conserva la lectura oculta anterior, sin revisión. Véase
[docs/ENTRADA_REVISABLE.md](docs/ENTRADA_REVISABLE.md).

Ver un valor lo expone en la pantalla de la terminal. La limpieza posterior usa secuencias ANSI sobre las filas que el
programa calcula (ancho de columna, caracteres anchos y saltos de línea); no borra el historial de desplazamiento ya
generado, capturas, grabaciones ni copias externas, y cambiar el tamaño de la ventana con el valor a la vista puede dejar
líneas solapadas. Si la ventana es demasiado baja para ocultar el valor después, la vista no se muestra. Una entrada
inválida puede verse, para corregir un error de tecleo, pero no confirmarse; los mensajes de error no incluyen el valor
(la mnemonic incompleta indica solo la posición de la palabra que no pertenece a la lista).

La contraseña de exportación del reporte no se puede ver. Se lee con `getpass`, sin plazo. Cada espera del menú tiene su
propio plazo de 360 segundos, y tras 20 respuestas inválidas seguidas en un menú la operación se cancela sin exportar.

Desde la etapa 7C, en Linux con una terminal real, `V` abre el valor en una línea editable de la misma terminal. El editor
es propio, usa solo la biblioteca estándar y redibuja el valor completo en cada tecla; por eso una grabación de la
terminal, un registro de tmux o una captura pueden recogerlo varias veces, no solo una. El texto vive en la memoria de
Python sin borrado garantizado. Al terminar se borra el bloque con secuencias ANSI; no se borra el historial de
desplazamiento ya generado ni copias externas. En Windows y macOS la edición no está activada y `V` sigue siendo de solo
lectura. El prompt oculto inicial sigue usando `getpass`, sin plazo. Véase [docs/ENTRADA_REVISABLE.md](docs/ENTRADA_REVISABLE.md).

## Perfil opcional de Bitcoin Core

La bandera `--bitcoin-core-legacy` añade al reporte privado el perfil
`BITCOIN_CORE_LEGACY` (`m/0'/0'/k'` y `m/0'/1'/k'`), con claves privadas WIF
y, si la seed tiene 32 bytes, el WIF que `sethdseed` de Bitcoin Core
necesita. Ese WIF equivale a la seed completa: se guarda solo en el reporte
cifrado y la terminal compacta no lo muestra. El perfil no cambia las cinco
secciones ni el contenedor; el inspector vuelve a derivar el perfil desde la seed guardada y lo
compara (opción 1, desde la etapa 6-0b) y el verificador de laboratorio no lo comprueba. Con una seed BIP39 de 64 bytes el árbol no coincide con el de una
billetera creada por Core.

## Perfil opcional de pagos silenciosos

La bandera `--silent-payments` añade al reporte el perfil `SILENT_PAYMENTS` (BIP-352, receptor sin etiquetas, cuenta 0)
con las claves privadas de escaneo y de gasto. La clave privada de escaneo permite detectar los pagos recibidos y la de
gasto permite gastarlos: el reporte cifrado debe tratarse como secreto. La vista compacta de terminal muestra las rutas
y la dirección, nunca las claves; la exportación TXT y `--show-all` en el recorrido BIP39 sí las muestran. Con seed BIP32
directa la vista sigue compacta. No se admite con una clave extendida importada. En el modo interactivo la
pregunta por este perfil aparece tras elegir la red y, por omisión, la respuesta es no.

La clave de escaneo exportable (`spscan`/`tspscan`) contiene la clave privada de escaneo: es secreta y solo aparece en el
reporte cifrado, la exportación TXT y `--show-all`; la vista compacta no la muestra.

La dirección de pagos silenciosos es pública y reutilizable y no revela las claves privadas; según BIP-352, un
observador de la cadena no puede vincular las transacciones con ella. Quien obtenga la clave privada de escaneo, en
cambio, puede ver todos los pagos recibidos. El programa no escanea transacciones, no gasta pagos y no consulta la
red. La
derivación se contrasta con una referencia propia en Python puro y los vectores publicados de BIP-352 cubren la
codificación de la dirección. El 26 de diciembre de 2026 la dirección, la clave de escaneo y la clave pública de
gasto de una mnemonic pública coincidieron con las de Sparrow 2.5.7 en testnet (véase
[test/RESULTADOS_SPARROW_2026-12-26.md](test/RESULTADOS_SPARROW_2026-12-26.md)); no se han contrastado con otras
carteras, mnemonics ni cuentas.

## Huellas (fingerprints) en el reporte

El reporte incluye la huella maestra y las huellas de cuenta: los primeros 32 bits del HASH160 de la clave pública
comprimida, según BIP32. No son secretos ni una medida de seguridad: son identificadores cortos que pueden colisionar y
que permiten correlacionar el reporte con descriptores, PSBT y otras herramientas. Tratarlos como datos no anónimos. La
vista compacta muestra solo la huella maestra; con una clave extendida solo se calculan si la clave es privada de
profundidad 0. El inspector las vuelve a derivar desde la seed (opción 1); no es una verificación independiente.

## Vectores de derivación y reutilización de direcciones

Desde el 11 de diciembre de 2026 las pruebas fijan direcciones, claves de
cuenta, WIF y claves públicas publicados en BIP49, BIP84 y BIP86, y valores de
una referencia independiente para BIP44. Una semilla ficticia de 32 bytes se
cruzó además con Bitcoin Core v25.0.0 y v32.1 mediante descriptores. Esto
reduce el riesgo de una regresión silenciosa de las dependencias, incluido
Taproot; no cubre todas las semillas, rutas o versiones y no sustituye una
auditoría.

El programa no firma transacciones. Conviene recordar que no se certifica la
salud del generador del sistema, que reutilizar direcciones, sobre todo
Taproot, aumenta la exposición si el dispositivo que firma tiene un fallo en la
generación de claves o de nonces, y que una clave pública extendida de cuenta
junto con una sola clave privada hija filtrada permite recuperar las claves de
toda esa cadena en las rutas no endurecidas. El perfil de Bitcoin Core legacy es
totalmente endurecido y no tiene esa propiedad.

El WIF de una dirección Taproot corresponde a la clave interna sin ajustar;
otras carteras pueden esperar la clave ya ajustada (BIP341). Antes de importar
un WIF Taproot, confirmar cuál de las dos espera la cartera de destino.

## Claves extendidas importadas

La opción 7 del menú interactivo lee la clave sin eco y con comprobación de TTY.
El plazo de 360 segundos cubre la elección de la opción del menú, no la escritura
de la clave. No existe opción de CLI para estas claves, de modo que no quedan en
el historial del shell ni en los argumentos del proceso.

La clave importada se guarda en el reporte cifrado. Si es privada, equivale a
controlar los fondos de sus descendientes: el reporte debe tratarse como secreto.
La vista de terminal no muestra la clave, los WIF ni las claves públicas por
dirección, y los mensajes de error nunca incluyen la clave.

Cuando el prefijo no declara el tipo de dirección (`xpub`, `tpub` y sus privadas),
el programa muestra cuatro formatos para la misma clave y solo uno corresponde a
la billetera original; no hay forma de determinarlo sin su origen. Las variantes
de multifirma se rechazan. El inspector comprueba que el reporte sea coherente con
la clave guardada, pero no certifica su origen. Una clave pública extendida junto
con una sola clave privada hija filtrada compromete la cadena no endurecida
correspondiente.

## Controles del contenedor

El formato versión 1 comprueba estructura, tipos, claves JSON duplicadas,
algoritmos admitidos, perfil scrypt, base64 y longitudes antes de ejecutar
la KDF cuando la entrada no cumple esas condiciones.

Estos controles no sustituyen la autenticación AES-GCM ni certifican
seguridad del entorno.

## Controles del contenido JSON interno

Después del descifrado, el inspector rechaza claves duplicadas y
constantes JSON no estándar.

La opción de verificación comprueba tipos y estructura de los campos
utilizados: bits, índices, familias, listas de direcciones, rutas y
direcciones como texto no vacío. Se conservan extensiones legítimas.

Estos controles son distintos de la autenticación del contenedor exterior.
No certifican el origen de entropy ni verifican independientemente
todas las direcciones, claves o derivaciones.

## Controles de escritura

El flujo normal cifra el reporte antes de escribirlo en un temporal
situado en la carpeta de destino.

Después de completar la escritura, flush y fsync del archivo, publica
mediante os.link() sin reemplazar destinos existentes. Las colisiones
provocan reintentos de nombre sin repetir el cifrado.

Si el sistema de archivos no permite esa publicación, el programa falla
sin recurrir a os.replace() como alternativa.

En POSIX se aplica 0o600 sobre el descriptor antes de publicar y se
propagan los errores de esa operación. En Windows no se certifican ACL.

Estos controles requieren una carpeta de salida de confianza. No
garantizan durabilidad del directorio ni protección frente a cambios
hostiles de la ruta padre.

En POSIX, si la carpeta de salida no existe, el programa crea solo la carpeta final con permisos
0o700 (sujetos a la máscara de creación de archivos). Las carpetas intermedias que falten se crean con los
permisos por defecto y las carpetas existentes no se modifican.

## Exposición y presentación de reportes

La terminal compacta reduce información visible, pero no proporciona
anonimato: direcciones y claves públicas extendidas permanecen visibles.
--show-all revela material privado y solo debe utilizarse con datos ficticios.
Solo afecta a la vista de terminal del recorrido BIP39: con seed BIP32 directa o
clave extendida la vista sigue compacta y el material privado queda únicamente
en el reporte cifrado.
Reducir mensajes no desactiva validaciones, errores ni decisiones.

report_notices conserva advertencias dentro del contenido privado cifrado.
No certifica la imprevisibilidad de una entrada o la seguridad del equipo.

El comando del pie no se ejecuta automáticamente. Abre un inspector
distribuido que solicita la contraseña de exportación al elegir
una operación, sin incorporarla a argv.

La opción 1 no imprime el contenido privado. Su verificación JSON
no contrasta la seed cuando se utilizó una passphrase BIP39 no vacía.
No verifica independientemente todas las derivaciones.

Las opciones 2 y 3 muestran contenido privado. La segunda utiliza
una ventana dedicada; la tercera exige confirmación y utiliza la
terminal actual. Un fallo de ventana no activa una revelación alternativa.
La confirmación de la opción 3 tiene el mismo plazo de 360 segundos y, al
agotarse, cancela sin descifrar. Entre las confirmaciones y selecciones por
línea, la pausa final de la opción 5, que espera el cierre del editor externo,
es la única sin plazo; la lectura de la contraseña y el cuadro de confirmación
del visor gráfico tampoco lo tienen.

Cada selección del menú tiene un plazo de 360 segundos. No es un
timeout de contraseñas ni un límite de lectura del visor.

Después de completar las opciones 2 o 3, el inspector termina.
Ese cierre no garantiza eliminación de scrollback, memoria, swap,
capturas o registros externos.

El inspector no crea expresamente una copia descifrada en disco.
La ventana dedicada reduce la exposición directa en la terminal
lanzadora, sin garantizar privacidad total ni borrado seguro.

Una copia descifrada para un editor es un nuevo archivo sin protección
criptográfica. Reservarla a laboratorio ficticio, fuera del repositorio
y de sincronización, con carpeta 0700 y archivo 0600 en Linux.
El editor puede dejar backups, autosaves, archivos recientes o copias
recuperables. Cerrar o eliminar no garantiza borrado seguro.

Un sistema operativo comprometido puede afectar la confidencialidad
antes o después del cifrado aunque las suites terminen con OK. Un kernel
registrado en un ensayo no equivale a un kernel certificado seguro.

## Límites conocidos

- El entorno, Python, dependencias y hardware no quedan certificados.
- El cifrado no compensa una contraseña predecible.
- La lectura oculta no protege un host comprometido.
- Limpiar pantalla o borrar archivos no garantiza eliminación segura.
- El inspector y el verificador de laboratorio limitan la lectura desde
  disco y rechazan el exceso antes de solicitar contraseña. Esto no
  garantiza el comportamiento de consumidores externos que carguen
  el archivo por su cuenta antes de llamar a la API de descifrado.
- La publicación sin reemplazo requiere enlaces duros y una carpeta
  de salida de confianza.
- No se garantiza durabilidad del directorio ante pérdida de alimentación
  ni protección frente a modificaciones hostiles de la ruta padre.
- Una interrupción abrupta puede dejar temporales.
- La revisión de ACL, procesos y casos omitidos Windows queda diferida
  fuera del alcance activo; no se dan por certificados.
- El lector temporizado de Windows (`msvcrt`) no aplica a la respuesta el límite de 4096 bytes que sí aplica el de Unix; solo atiende decisiones de menú visibles, no secretos. Windows queda fuera del alcance activo y este comportamiento no se modificará.
- La separación de perfiles de reporte sigue pendiente.
- Las suites no cubren todas las derivaciones, plataformas o condiciones
  de ejecución.

## Alcance de la evidencia automática

La batería valida registros del worker y resultados unittest, además
de códigos de proceso, inventario y conservación de archivos protegidos.
Entre ellos figura `entropy_helpers.sha256`, el manifiesto de integridad de los
auxiliares de entropía: un cambio del manifiesto durante la corrida se detecta
como archivo protegido modificado.

Un código 0 no certifica el equipo ni todas las rutas de ejecución.
El inventario de funciones no es cobertura completa de ramas.

La batería corregida de la integración original,
output/bateria_local_8jy797o3, registró 25 etapas, 362 métodos unittest,
inventario 73/73 y 49 archivos conservados, con código 0.
La comprobación posterior de otra copia,
proyecto/output/bateria_local_zelv2gy3, registró los mismos conteos
y código 0. Son resultados de dos ejecuciones locales, no garantías
para otros equipos ni 724 métodos distintos.

Los 33 métodos de la suite individual del ejecutor ya están incluidos
en el acumulado de 362 de la batería; no se suman otra vez.

La copia posterior utilizó un venv nuevo, paquetes Python instalados
de nuevo y fuentes Java recompiladas sobre runtimes base existentes
del mismo equipo. No acredita instalación completa desde cero,
recuperación offline de un reporte antiguo trasladado a otro equipo
ni soporte nuevo Windows/macOS.

El ejecutor conserva un timeout por etapa (900 s), no global. Desde el
30 de diciembre de 2026 vuelca la salida de cada etapa a su registro en
disco y la corta al superar 16 MiB, terminando todo el grupo de procesos
de la etapa; el tope se comprueba por sondeo y es aproximado, y la
comprobación de dependencias y `pip check` siguen capturando su salida
sin tope (es corta).

El manifiesto selecciona fuentes y archivos obligatorios, no todo el árbol.
La comparación antes/después no demuestra ausencia de cambios transitorios
ni valida por sí sola la procedencia de los bytes.

La comprobación de archivos del origen del laboratorio se realizó antes
de los casos manuales. No se presenta como una verificación posterior
a esos casos ni de todos los archivos del sistema.

La evidencia manual se registra por separado. Los tres casos posteriores
de la copia no sustituyen los seis manuales originales ni las pruebas
históricas del inspector. La confirmación visual de apertura, presentación
y cierre de una ventana no demuestra borrado seguro ni verificación
independiente de todas las derivaciones.

No se cambia el estado manual de un resumen automático para aparentar
una aprobación integrada.

Detalle de resultados y límites:

- [Integración entropy CLI](test/RESULTADOS_ENTROPY_CLI_2026-11-10.md).
- [Preparación de otra copia](test/RESULTADOS_COPIA_ENTROPY_2026-11-10.md).
- [Inventario de runtimes Linux](docs/RUNTIMES_ENTROPY_LINUX_2026-11-10.md).

## Comunicación de problemas

### Reporte privado de posibles vulnerabilidades

Para comunicar una posible vulnerabilidad de seguridad, escribe a:

jonnyfji.jt7rg@aleeas.com

Utiliza como asunto: [Seguridad] BIP39 Seed Report — descripción breve.

Incluye, cuando sea posible:

- Una descripción del problema y su posible impacto.
- La versión o el commit afectado.
- El sistema operativo, la versión de Python y las dependencias relevantes.
- Pasos para reproducirlo utilizando exclusivamente datos ficticios.
- El resultado esperado y el observado.

No envíes mnemonics, passphrases BIP39, contraseñas de exportación,
seeds, claves privadas, WIF ni reportes privados, aunque estén cifrados.

Revisa también las capturas, logs y archivos adjuntos para evitar
incluir información sensible.

Si necesitas compartir material adicional que no pueda publicarse,
descríbelo primero sin adjuntarlo y solicita un procedimiento adecuado
para su intercambio.

Mientras se evalúa una posible vulnerabilidad, utiliza este canal
privado en lugar de publicar sus detalles en un issue o pull request.

### Errores no sensibles y consultas generales

Los errores funcionales que no expongan una vulnerabilidad o información
privada pueden comunicarse mediante un issue en el repositorio.

Incluye pasos de reproducción y datos ficticios. No publiques secretos
ni exports privados.

### Disponibilidad y alcance

El proyecto es educativo y experimental y no cuenta con una auditoría
independiente para custodia o producción.

Los reportes se revisarán según la disponibilidad del mantenedor.
No se garantiza un plazo de respuesta o corrección ni soporte de
versiones antiguas.

## BIP-85: claves hijas (etapas 8A y 8B)

- Un hijo BIP-85 (mnemonic, seed HD en WIF o xprv) es material privado, tan secreto como cualquier mnemonic o clave privada. Comprometer al padre compromete a todos sus hijos, y repetir aplicación e índice regenera el mismo secreto.
- El reporte guarda la huella maestra del padre, que es información pública pero permite reconocer el padre. No guarda la mnemonic, la passphrase ni la seed del padre.
- La mnemonic padre se escribe con las mismas protecciones y límites que cualquier entrada sensible (entrada oculta, revisión y edición, scrollback y grabaciones fuera de alcance). El modo `--mnemonic` con `--allow-insecure-cli-secrets` deja el padre en el historial del shell y en la lista de procesos; es solo para pruebas con datos ficticios.
- La re-derivación del hijo desde el padre en el inspector reutiliza el código del programa: no es una verificación independiente.
- No hay contraste con otra implementación de BIP-85 ni auditoría independiente. Véase [docs/BIP85.md](docs/BIP85.md).
