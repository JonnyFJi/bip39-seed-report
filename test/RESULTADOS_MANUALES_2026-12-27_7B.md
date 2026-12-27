# Ensayos manuales de la etapa 7B — 27 de diciembre de 2026

Veintidós casos ejecutados por el mantenedor en Linux Mint (Python 3.10.12, GNOME Terminal 3.44.0, `TERM=xterm-256color`),
rama `feat/entrada-revisable`, con el núcleo `bd061aa9b46a274d09c860c2c2c45e3f5bf1008d536bbfba9171ca6254037912`, material público de pruebas y contraseña de exportación de
prueba, en una ventana de 100 x 30 salvo donde se indica. La guía de los casos es `guia_pruebas_manuales_7B.md` (documento
de trabajo local). Este registro no es una auditoría.

Resultado comunicado por el mantenedor: los 22 casos funcionaron como se esperaba. La transcripción completa de la terminal
no se publica.

| Grupo | Casos | Resultado |
|---|---|---|
| Flujo básico | M01 a M04: confirmar, ver y ocultar sin volver a pedir el valor, reingresar, cancelar (código 1 y sin reporte) | OK |
| Entradas inválidas | M05 a M08: checksum, número de palabras, mnemonic incompleta (el aviso indica la posición, no la palabra), entropía, seed y clave extendida (red distinta y checksum), sin repetir el secreto | OK |
| Borrado visual | M09 a M11: 24 y 12 palabras en distintos anchos; ventana de 10 filas (aviso de ventana demasiado baja, valor no mostrado); pantalla llena | OK |
| Redimensionado | M12: al cambiar el tamaño con el valor a la vista y volver, algunas líneas se solapan | Observación; no es criterio de aprobación |
| Plazo | M13: sin pulsar Enter, aparece «Tiempo agotado: se oculta la vista temporal.»; el menú vuelve a esperar sus 360 segundos y, sin respuesta, cancela | OK |
| Passphrase | M14 a M17: revisión con marcadores y longitud, caracteres anchos, reingreso, passphrase vacía sin menú | OK |
| Cierres y control | M18 a M22: la contraseña de exportación no tiene menú; tope de 20 respuestas inválidas; Ctrl+C; inspección; modo no interactivo sin menú | OK |

## Observaciones

- La contraseña de exportación no tiene plazo: una espera prolongada solo se cancela con Ctrl+C. Se lee con `getpass`, que
  no admite límite de tiempo; ya era así antes de esta etapa.
- Tras una vista que agota su plazo, el menú vuelve a esperar sus propios 360 segundos, por lo que el tiempo total puede
  superar los 360 segundos.

## Límites

- Un solo equipo, un solo emulador de terminal y una sola sesión gráfica; no se comparó X11 con Wayland.
- Material público y ficticio; sin passphrase real; sin comparar con otra implementación (la derivación no cambia).
- No se probó la sesión en ventana temporal ni el cierre con la X (etapa 7C).
- La comprobación de que no queda texto se hizo con la búsqueda de la terminal; no prueba que no exista en memoria,
  capturas o grabaciones.
