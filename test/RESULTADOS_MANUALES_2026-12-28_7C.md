# Ensayos manuales de la etapa 7C — 28 de diciembre de 2026

Recorridos ejecutados por el mantenedor en Linux Mint (Python 3.10.12, `TERM=xterm-256color`), rama
`feat/edicion-en-terminal`, con el núcleo `67af96742bbe0d0f23796411a068aa0c3f834326e6ae4df48f5154fa92a5d278`, material público de pruebas y contraseña de exportación de prueba.
Este registro no es una auditoría. La transcripción completa de la terminal no se publica.

Resultado comunicado por el mantenedor: los ensayos funcionaron como se esperaba y no quedó ningún resto del texto, ni
visible ni en la búsqueda de la terminal.

| Caso | Qué se comprobó | Resultado |
|---|---|---|
| E01 | Enter sin escribir: aviso neutro y menú sin `C`; `V` abre el editor vacío; un valor inválido muestra su motivo sin repetirlo; tras corregirlo se valida sin pedirlo de nuevo y `C` continúa | OK |
| E02 | Pegar 24 palabras en el prompt oculto; abrir «Ver y editar» tres veces; `C` continúa | OK |
| E03 | Editar a mitad de 24 palabras en una ventana de unas 40 columnas; buscar el texto con la búsqueda de la terminal | OK, sin restos |
| E04 | Cancelar la edición con Esc y con Ctrl+C: vuelve al menú con el valor anterior | OK |
| E05 | Passphrase: discrepancia entre las dos escrituras, edición con aviso de longitud tras NFKD, espacio final añadido y quitado, y passphrase vaciada | OK |
| E06 | Ventana de unas 10 filas: `V` queda de solo lectura con su aviso | OK |
| E07 | Reporte generado tras editar y verificado con el inspector (opción 1) | OK |

Ensayos previos con scripts desechables, en GNOME Terminal: seis casos del editor (12 y 24 palabras, 40 columnas, caracteres
anchos, pegado largo, Esc y plazo de 10 s) con resultado satisfactorio en Linux.

## Límites

- Un solo equipo, un solo emulador de terminal y una sola sesión gráfica.
- No se probó Windows ni macOS: la edición no está activada allí.
- Material público y ficticio; sin comparar con otra implementación (la derivación no cambia).
- La comprobación de que no queda texto se hizo con la búsqueda de la terminal; no prueba que no exista en memoria, capturas
  o grabaciones.
