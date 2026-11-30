# Verificación del 30 de noviembre de 2026

Registro de la verificación de dos cambios (`-proc:none` en la compilación Java
y cancelación limpia ante `ValueError` en el aviso de contraseña corta) y de la
descarga de GitHub por clon y por ZIP. No contiene secretos ni reproduce
reportes. No constituye una release formal ni una auditoría independiente.

## Identidad

- Revisión de partida (`main`): `6b531c9a0805ffa73aaf3a34892f547ecedbf86c`.
- SHA-256 del núcleo antes: `32de984e3a7d88749c2d6f12b3ad7956a4555a5f22b0381e006c78518634d2e2`.
- SHA-256 del núcleo después:

```text
1590598a673144d59f6f9bf1c180d4f9ae31d1d46dc193809281779a1f81a9a8
```

- El cambio de `-proc:none` no modifica el núcleo. El de `ValueError` sí, y
  actualiza el hash en `bip39_seed_report.py.sha256`, en `EXPECTED_SHA256` de la
  batería y en su suite.

## Corridas

Cada corrida usó el procedimiento de primer uso descrito abajo. Las carpetas de
resultados son locales y no se publican.

| Corrida | Resultado |
|---|---|
| Clon nuevo de `main`, comparado con GitHub | 75 de 75 archivos idénticos (SHA-1 de blob de Git y tamaño); HEAD igual al remoto |
| Clon con `-proc:none` (resultados 20261130-131527) | 76 PASS, 1 WARN, 1 SKIP; compilación real con `javac`; batería completa en PASS |
| ZIP de `main` (resultados 20261130-133840) | 75 PASS, 1 WARN, 1 SKIP; 75 de 75 archivos idénticos; batería omitida |
| Clon con `ValueError` y 28 etapas (resultados 20261130-134625) | 75 PASS, 1 WARN, 2 SKIP; UX 22 métodos y ejecutor 33 métodos en OK |
| Cambios integrados (resultados 20261130-141126) | 75 PASS, 1 WARN, 2 SKIP; 8 archivos modificados respecto de `main` |

En las corridas con el núcleo nuevo, el aviso (WARN) correspondía a que ningún
documento registraba aún el hash vigente; las omisiones (SKIP) a la instalación
de dependencias, al usar un entorno virtual existente, y a la compilación Java,
porque las clases ya existían.

Batería completa de los cambios integrados: 28 etapas planificadas y
ejecutadas, 441 métodos unittest, inventario del núcleo 80/80, 53 archivos
protegidos conservados en contenido y conjunto, código final `0`. El aumento
respecto de los 50 archivos de corridas anteriores es coherente con los archivos
`.py` incorporados después (`preparar_runtimes_entropy.py` y dos suites); el
número depende del árbol seleccionado.

## Procedimiento de primer uso

El paquete de verificación es externo al repositorio y no se publica. Comprueba
en una descarga nueva: identidad del núcleo, compilación de los `.py`, ausencia
de módulos de red, preparación de runtimes, suites individuales, batería, la
generación y los errores de la línea de comandos sin red, los menús interactivos
en terminal simulada, el inspector y el lector temporizado. Para un ZIP, que no
tiene `.git`, registra huellas SHA-256 de los archivos al inicio y comprueba al
final que ninguno cambió.

## Límites

- Mismo equipo, mismo usuario y Python 3.10.12; entorno virtual aportado, sin
  instalación desde cero ni otra distribución.
- Sin Windows ni macOS.
- Los plazos de 360 segundos y las ventanas gráficas del inspector no forman
  parte de estas corridas automáticas.
- El inventario 80/80 registra entradas a funciones, no cobertura de ramas.
- Los resultados no prueban independencia de fuentes, imprevisibilidad ni
  verificación independiente de todas las derivaciones.
