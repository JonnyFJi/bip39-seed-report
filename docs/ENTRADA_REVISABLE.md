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
- La sesión completa en una ventana temporal con entrada visible está prevista para una etapa posterior.

Ensayos: [test/RESULTADOS_MANUALES_2026-12-27_7B.md](../test/RESULTADOS_MANUALES_2026-12-27_7B.md).
