# Resultados de la etapa 4A: passphrase generada — 1 de diciembre de 2026

Ensayo local en Linux sobre el clon de trabajo, rama
`etapa-4a-passphrase-generada`, con el entorno virtual existente (mnemonic 0.21,
bip-utils 2.9.3, cryptography 44.0.3). Datos ficticios: las passphrases y los
reportes de prueba no se conservan en el repositorio. No constituye una
release ni una auditoría independiente.

## Automático

- Suite nueva `test/test_passphrase_generada.py`: 34 métodos.
- Batería: 29 etapas, 475 métodos unittest, inventario del núcleo 91/91,
  54 archivos protegidos conservados y código `0`.
- La suite integral adapta `test_09_interactive_menu_and_network` al nuevo
  menú de passphrase.

## Manual en terminal

| Caso | Comprobación | Resultado |
| ---- | ------------ | --------- |
| M1 | 8 palabras, candidato 3, anotar, [C], reescribir dos veces | Candidatos y passphrase ocultados; comprobación correcta |
| M2 | Sorteo con [A]; una discrepancia y [R] | Se indicó el candidato sorteado; comprobación correcta |
| M3 | Discrepancias con [R], [V] y [V]; tercer fallo | Dos vistas adicionales; el tercer menú no ofrece [V]; [Q] cancela sin reporte |
| M4 | [N] repetido y [Q] | Lotes distintos; cancelación sin reporte |
| M5 | Opciones «propia» vacía y «ninguna» | «No utilizada»; el inspector verifica seed con passphrase vacía |
| M6 | 12 palabras en terminal de 80x43 | Candidatos y passphrase ocultados; no se probó un ancho menor |
| M7 | Menú inactivo 360 s | Tiempo agotado; no se exportó nada |

## Verificación independiente

`test/verificar_export_laboratorio.py --test-passphrase` contrasta la seed
con la librería `mnemonic`, distinta de la que usa el programa.

- M1, M2 y M6 con su passphrase: aceptados, código `0`.
- M1 con una palabra cambiada: rechazado, código `1`.
- M1 sin indicar passphrase: rechazado, código `1`.
- M5 (sin passphrase) sin indicar passphrase: aceptado, código `0`.

## Límites

La limpieza visual no borra el scrollback ni garantiza ocultar capturas o
grabaciones. La passphrase pasa por la memoria del proceso. No se probó
Windows ni macOS.
