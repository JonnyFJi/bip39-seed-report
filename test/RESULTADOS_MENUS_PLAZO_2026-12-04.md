# Resultados de la etapa 4A-c: menús con plazo — 4 de diciembre de 2026

Ensayo local en Linux sobre el clon de trabajo, rama `etapa-4a-c-menus`, con
el entorno virtual existente. Núcleo con SHA-256
`56f3ad3ce9f571861fc4bf1ad362b7770cfb8081930a464a751c93d569c1d97b`.
Datos ficticios: las passphrases, mnemonics y reportes de prueba no se
conservan en el repositorio. No constituye una release ni una auditoría
independiente.

## Resultado automático

La batería `output/bateria_local_ynrnrv3m` completó:

- 29 etapas planificadas y completadas.
- 487 métodos unittest acumulados.
- 92/92 funciones o métodos del núcleo alcanzados.
- 54 archivos protegidos, con hashes y conjunto conservados.
- Código final `0`.

Una primera corrida (`output/bateria_local_ej6edhxe`) se detuvo en la etapa
29 porque una prueba nueva (`test_46`) usaba `ast` y `pathlib` sin
importarlos. Era un error de la prueba, no del núcleo; se corrigió antes de
la corrida válida y la primera no cuenta como evidencia.

## Pruebas manuales de terminal

Todas con terminal real, `-i -f json --audit-passphrase`.

| Prueba | Acción | Resultado |
|---|---|---|
| M10-1 | Sin responder 360 s en el menú de lotes de passphrase | «Tiempo agotado», sin exportar, código 1 |
| M10-2 | Sin responder 360 s en el menú ENTRADA | «Tiempo agotado», sin exportar, código 1 |
| M11-1 | Opción 5 con la mnemonic pública de 11 palabras; candidato 1 | Continúa, exporta y sale con código 0 |
| M11-2 | Opción 5 con la misma mnemonic; respuesta `q` | «Operación cancelada por el usuario», código 0 |
| M12-a | Generar passphrase; primera vista | Encabezado «UNA SOLA VEZ (SALVO ERROR)» y línea sobre las dos vistas adicionales |
| M12-b | Fallar la comprobación y pulsar `V` | Encabezado «VISTA ADICIONAL 1 DE 2» y «[V] Ver otra vez (2 restantes)» |
| M12-c | Una sola ejecución: fallo, `V`, comprobación correcta | Exporta con código 0 |
| M13 | Ctrl+C en el prompt `[C] Ya la anoté…` | Salida sin traza de error |

## Alcance y límites

- M12-a y M12-b se capturaron en dos ejecuciones distintas. M12-c se ejecutó
  completa en una sola, pero la limpieza de pantalla elimina de la captura
  los bloques con la passphrase, de modo que no queda captura única de la
  línea de origen en ambas vistas. El código calcula esa línea una sola vez
  por ejecución.
- El plazo de 360 s se probó a mano en el menú ENTRADA y en el de lotes. Los
  de Longitud, Red y última palabra, y la vista temporal, están cubiertos solo
  por pruebas automáticas.
- No se probó en Windows ni en otra distribución.
