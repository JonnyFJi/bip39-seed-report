# Comprobación manual del corte de salida de una etapa — 30 de diciembre de 2026

Registro de una comprobación manual de la etapa de robustez (salida de las etapas acotada a 16 MiB). Complementa las
pruebas automáticas de `BatteryStageRunnerTests`; no las sustituye ni es una auditoría independiente.

## Qué se comprobó

Que el ejecutor de la batería corta una etapa que imprime sin parar al superar `MAX_STAGE_LOG_BYTES` (16 MiB), sin
acumular la salida en memoria y sin dejar procesos vivos. La etapa ficticia (`while True: print('x' * 1000)`) se lanzó
con el worker real de la batería (`test/ejecutar_bateria_local.py --worker`) a través de `run_stage`.

## Cómo se hizo

Un script de comprobación guardado fuera del repositorio (`../comprobar_corte_stdout.py`, SHA-256 `d47c42ae5e6f2e34648ac5722ca82eee605bf6622387edc93d27b9f0d0f66d27`),
ejecutado desde la raíz del repositorio con `python3`. Capas de seguridad del propio ensayo: `RLIMIT_FSIZE` de 64 MiB
(si el corte fallara, el sistema detiene al proceso que escribe), `RLIMIT_AS` de 1 GiB y `RLIMIT_CPU` de 120 s (si algo
acumulara memoria, falla en lugar de agotar la RAM), plazo de 60 s para la etapa ficticia y terminación de todo el grupo
de procesos al final.

## Entorno

- Python del sistema (`python3`): 3.10.12.
- Sistema: Linux-5.15.0-217-generic-x86_64-with-glibc2.35.
- Núcleo con SHA-256 `daf1a69c66b9431416364beb7afae5d242daec33961e7a931f11602c63d763c8` (sin cambios en esta etapa).

## Resultado

| Medida | Valor |
|---|---|
| Tiempo hasta el corte | 0,31 s |
| Tamaño final del log | 16 777 277 bytes (tope 16 777 216 más 61 del aviso) |
| Código de la etapa y motivo | 125, `output_limit` |
| Pico de memoria del ejecutor | 36,0 MiB |
| Pico del mayor proceso hijo (referencia) | 21,1 MiB |
| Procesos de la etapa vivos después | ninguno |
| Comprobaciones del script | 7 de 7 correctas |

## Notas

- La primera corrida de la batería con el cambio (`output/bateria_local_c_fi6fhw`: 40 etapas, 797 métodos, 184/184,
  código 0) registró 71 archivos protegidos porque había tres scripts auxiliares sin versionar en la raíz. Se retiraron
  y la corrida citada en el CHANGELOG (`output/bateria_local_gcivkye3`) registró 69.
- Tras el ajuste de `run_stage` descrito en el CHANGELOG (recorte del log cuando la etapa termina sola con
  exceso de salida), la comprobación se repitió con el mismo script y dio CORRECTO; los valores de la tabla son
  los de la primera ejecución.
- El pico de memoria se lee de `VmHWM` del propio proceso: `ru_maxrss` puede heredar el pico del proceso que lo lanzó.
- El asistente de IA probó el script antes de entregarlo, con una reconstrucción del ejecutor en otro entorno, y
  comprobó que puede fallar: con un tope de 1 GiB marcó fallos y la capa de 64 MiB detuvo la etapa.

## Límites

- Una sola ejecución, en un equipo Linux y con un intérprete; no se repitió.
- La etapa ficticia imprime a un archivo, no a una terminal; no mide el comportamiento con una salida lenta o con
  procesos que cambian de grupo.
- Windows y macOS no se probaron; la rama de Windows de `_kill_group` (`proc.kill()`) no se ejercitó.
- El tope es aproximado: se comprueba cada 0,1 s y el log se recorta al tope, de modo que el proceso puede escribir un
  poco más antes de ser detenido.
