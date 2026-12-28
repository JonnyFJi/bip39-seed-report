# Entrada revisable de material sensible

Desde la etapa 7B (27 de diciembre de 2026), el modo interactivo (`-i`) permite comprobar lo que se escribe o se pega en
las entradas ocultas, sin guardarlo en un archivo. Es una ayuda para detectar errores de tecleo; no protege un equipo
comprometido ni evita capturas de pantalla, grabaciones o el historial de la terminal.

## Qué entradas lo ofrecen

- Opción 2: entropía hexadecimal. Opción 3: entropía binaria.
- Opción 4: mnemonic. Opción 5: mnemonic incompleta (11 o 23 palabras).
- Opción 6: seed BIP32 hexadecimal. Opción 7: clave extendida.
- Passphrase BIP39 propia (se escribe dos veces sin eco; después se ofrece la revisión).

La contraseña de exportación del reporte no se puede ver y no tiene este menú. Las entradas por argumentos de la CLI
(`--allow-insecure-cli-secrets`) no cambian.

## El menú

Tras escribir un valor válido aparece:

```text
[V] Ver temporalmente  [C] Confirmar y continuar  [R] Reingresar  [Q] Cancelar
```

- `V`: muestra el valor tras un aviso, espera Enter (o 360 segundos) y borra las filas mostradas. No vuelve a pedir el valor.
- `C`: continúa con el valor validado.
- `R`: descarta el valor y lo pide de nuevo.
- `Q`: cancela la operación (código de salida 1, sin exportar nada).

Con un valor inválido se muestra el motivo, sin repetir el secreto, y el menú pierde `C`. La passphrase se muestra entre
marcadores `«…»` con su longitud tras la normalización NFKD, para distinguir espacios finales.

Después de 20 respuestas inválidas seguidas en un menú, la operación se cancela. Cada espera tiene su propio plazo de
360 segundos.

## Ver y editar (etapa 7C, solo Linux)

Desde la etapa 7C (28 de diciembre de 2026), en Linux y con una terminal real, la opción `V` se muestra como «Ver y
editar». Abre, tras un aviso, una línea con el valor que se puede corregir sin volver a escribirlo todo:

- Flechas izquierda y derecha, Inicio y Fin, Retroceso y Supr; Ctrl+A y Ctrl+E (inicio y fin), Ctrl+K (borra hasta el
  final), Ctrl+U (borra hasta el inicio) y Ctrl+W (borra una palabra).
- Pegar texto: los saltos de línea se convierten en un espacio.
- Enter acepta el valor editado; Esc o Ctrl+C cancelan y dejan el valor anterior. Al terminar se borra todo lo mostrado, y
  el plazo es de 360 segundos.
- El valor aceptado se valida de nuevo sin volver a pedirlo. Si sigue siendo inválido, el menú no ofrece `C`. En la
  passphrase se normaliza (NFKD), se indica su longitud y, si queda vacía, no se usa ninguna.

Antes del prompt oculto de las opciones 2 a 7 se imprime una ayuda breve. Si pulsas solo Enter sin escribir nada, aparece el
menú con un aviso neutro y `V` permite escribir el valor viendo el texto, con las flechas para corregir.

Si la ventana es demasiado baja, `V` vuelve a ser una vista de solo lectura, con su aviso. En Windows y macOS la edición
no está activada: `V` sigue siendo de solo lectura hasta que alguien pruebe el lector de teclas en esos sistemas.

Límites propios de la edición: cada pulsación redibuja el valor completo, de modo que una grabación de la terminal o un
registro de tmux lo recogen repetidamente; el valor existe en la memoria de Python sin borrado garantizado; redimensionar
la ventana durante la edición puede desordenar el dibujo; Ctrl con una flecha se trata como una flecha simple y las teclas con Alt se ignoran. El prompt oculto
inicial sigue usando `getpass` y la contraseña de exportación no se puede ver ni editar.

## Cuándo se activa

Solo con `-i` y con la entrada y la salida estándar en una terminal real. Sin eso, el programa conserva la lectura oculta
anterior. Si la ventana es demasiado baja para poder ocultar el valor después, la vista no se muestra y se pide agrandar
la ventana.

## Límites

- El borrado usa secuencias ANSI sobre las filas calculadas. No elimina el historial de desplazamiento ya generado,
  capturas, grabaciones ni copias externas. Cambiar el tamaño de la ventana con el valor a la vista puede dejar líneas
  solapadas.
- Ver un valor lo expone en pantalla; hazlo solo en una sesión local de confianza y con material ficticio en las pruebas.
- La contraseña de exportación se lee con `getpass` y no tiene plazo.
- La sesión completa en una ventana temporal con entrada visible se descartó en la etapa 7C; la edición se hace en la
  misma terminal y solo en Linux.

Ensayos: [test/RESULTADOS_MANUALES_2026-12-27_7B.md](../test/RESULTADOS_MANUALES_2026-12-27_7B.md) y
[test/RESULTADOS_MANUALES_2026-12-28_7C.md](../test/RESULTADOS_MANUALES_2026-12-28_7C.md).
