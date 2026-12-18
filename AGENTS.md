# AGENTS.md — Laboratorio virtual de series temporales

## Propósito y referencias

El proyecto de título desarrolla y valida un entorno local reproducible para evaluar modelos de predicción. La evidencia de la tesis debe demostrar corrección, comparabilidad, trazabilidad y capacidad de reconstrucción. Las conclusiones predictivas se limitan a los escenarios evaluados.

- `Anteproyecto_BC_FM.pdf`, §§ 5–10, es la base académica. OE1 cubre literatura y plataformas, OE2 requisitos y protocolo, OE3 arquitectura y contratos, OE4 prototipo, OE5 validación y OE6 resultados y costo.
- `Guia_Implementacion_Laboratorio_IA.pdf` (09/12/2026), pp. 1–24, orienta el desarrollo incremental. La p. 3 reúne las decisiones D01–D09, la p. 4 incluye el diagnóstico, las pp. 6–21 detallan las tareas T01–T16 y las pp. 22–24 contienen pruebas y pautas de cierre.
- Los acuerdos registrados fijan el alcance técnico. La revisión de los incrementos corresponde al rol responsable del desarrollo y la actualización del informe, al rol de documentación. El árbol actual, Git y las pruebas ejecutadas acreditan el estado de implementación. Trata los esquemas, rutas y parámetros de la guía como propuestas.
- El MVP propuesto comprende archivos locales CSV, TXT delimitado y XLSX, selección de columnas, horizonte, catálogo dinámico, dos modelos de referencia, comparación, visualización, exportación, registro y repetición. MATLAB/START es referencia funcional y visual. TimesFM y Kronos quedan condicionados a factibilidad. Agentes, bases de datos, MLflow, búsqueda automática, redes adicionales e infraestructura de producción requieren un acuerdo de alcance.

## Alineación entre el anteproyecto, el informe y el código

- Al proponer opciones, contrasta primero el anteproyecto con el borrador vigente del informe. Identifica la sección, el objetivo o el hito que respalda cada opción, y explica cómo se traduce al proyecto. Distingue los acuerdos explícitos de los antecedentes teóricos y de los ejemplos de la guía técnica.
- Si los documentos académicos dejan una decisión abierta, recomienda la alternativa convencional más sencilla que cumpla el objetivo. Apóyala en una referencia académica u oficial pertinente, indica qué parte es una propuesta para este proyecto y señala en qué sección del informe conviene documentarla.
- Si una opción cambia lo comprometido en el informe o introduce un método, alcance o criterio de evaluación nuevo, identifica la discrepancia y presenta la justificación para revisión antes de implementarla. Registra la decisión y su relación con el informe en [REGISTRO_DE_CAMBIOS.md](REGISTRO_DE_CAMBIOS.md).

## Cómo trabajar en cada incremento

1. Lee las instrucciones vigentes, el README y los archivos pertinentes. Comprueba la raíz Git, el estado local, el entorno, el punto de entrada real y las pruebas disponibles. Identifica la tarea, su objetivo, dependencias y criterio de aceptación. Conserva los cambios de ambos integrantes.
2. Presenta un plan breve con los archivos afectados, el comportamiento esperado y cómo se comprobará. **Resuelve las decisiones rutinarias y reversibles según las convenciones y acuerdos del proyecto.** Declara los supuestos relevantes. Reserva la revisión previa para cambios de arquitectura, contratos públicos, alcance o metodología y para decisiones que afecten resultados o compromisos académicos. Presenta alternativas con su impacto y continúa con el trabajo independiente que ya esté autorizado.
3. Trabaja en incrementos pequeños, reutiliza módulos y conserva la portabilidad entre Windows y macOS. Reutiliza el entorno existente y somete a revisión los cambios de gestor, versión de Python o dependencias que afecten la compatibilidad o la reproducibilidad. Las instalaciones globales, las descargas de pesos y el uso de GPU requieren autorización.
4. Ejecuta las pruebas pertinentes en el entorno real. Usa pytest y Ruff si están disponibles y configurados. Emplea fixtures pequeños y deterministas, separados de la evidencia académica. Registra el comando, la versión, la evidencia y el estado observado (`PASS`, `FAIL`, `SKIP` o `NOT RUN`).
5. Informa el estado de la tarea, archivos y motivo, comportamiento, comandos, pruebas, evidencias, limitaciones, decisiones y siguiente dependencia. Deja la información necesaria para la revisión técnica. El proyecto usa SourceGit. Ejecuta commits, pushes, cambios de rama, merges, rebases, resets, borrados y releases cuando formen parte del trabajo autorizado.
6. **Actualiza [REGISTRO_DE_CAMBIOS.md](REGISTRO_DE_CAMBIOS.md) en cada incremento que agregue o modifique algo en el proyecto.** Registra la fecha, tarea, archivos o comportamiento afectados, motivo del cambio, vínculo con los objetivos o secciones del anteproyecto y del informe, verificaciones realizadas y pendientes. Distingue lo implementado de las propuestas y de las decisiones aprobadas.
7. **Retira una tarea de desarrollo de la lista de pendientes cuando cumpla su criterio de aceptación, tenga las verificaciones ejecutadas y la evidencia registrada, y se haya aprobado el cierre.** Si la aprobación está condicionada a una comprobación, registra el resultado antes de cerrar. Conserva las tareas parciales o bloqueadas con su motivo. Conserva las instrucciones, la evidencia y las decisiones de las tareas cerradas.

## Decisiones de proyecto

| ID  | Alcance de la decisión                                                                                                                  |
| --- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| D01 | Alcance, modelos obligatorios, criterio de éxito y evaluación histórica o pronóstico futuro sin observaciones reales.                |
| D02 | Dataset, licencia, frecuencia, zona horaria, unidades, fecha, objetivo, entradas y política de duplicados, faltantes e irregularidades. |
| D03 | Origen, horizonte, tamaño mínimo, partición o backtesting, validación temporal, ajuste, semilla y tolerancia.                        |
| D04 | Mapa de módulos, entrypoint, entorno, dependencias, contratos, errores, serialización y formato o recarga de manifiestos.              |
| D05 | Modelos base, parámetros y límites, exógenas, modelos preentrenados y criterios de factibilidad.                                      |
| D06 | Registro local o MLflow, retención, privacidad, tamaño, ubicación y exportación de datos y resultados.                               |
| D07 | Diseño, navegación, controles, visualizaciones, métricas adicionales y alcance de conexión a bases de datos.                         |
| D08 | Hardware, presupuesto, licencias, permisos de descarga, medición de tiempos y tolerancias de reproducción.                             |
| D09 | Cambios de plazo o alcance, discrepancias, exclusiones, interpretación académica y aprobación de la entrega.                          |

Registra cada decisión relevante con ID, fecha, alternativas, acuerdo, motivo y módulos afectados. Deja disponibles los acuerdos que incidan en el informe para el rol de documentación. Cuando corresponda, recurre a la validación académica del profesor guía.

## Acuerdos de T01 — 09/12/2026

**D01 y D05, aprobación parcial.** Se aprobaron **Naive y autorregresión lineal AR(p)** como referencias iniciales. Naive repite la última observación disponible al origen del pronóstico. AR(p) ajusta una regresión lineal con los últimos `p` valores de la variable objetivo y usa sus propias predicciones al avanzar por el horizonte. El par permite comprobar tanto la ejecución de una regla de persistencia como la de un modelo que requiere ajuste.

La sección 2.3 del borrador del informe ya describe Naive y la familia autorregresiva en el marco teórico. La sección 4.4 es el lugar propuesto para documentar la selección de Naive y AR(p). Un referente no lineal, como los que presenta el borrador, queda como alternativa para una etapa posterior. TimesFM y Kronos quedan sujetos a factibilidad. Este acuerdo orienta la preparación temporal, los adaptadores y la evaluación.

**D02, dataset aprobado y verificado.** El primer escenario usa los 12 ZIP de Binance Vision Spot para BTCUSDT, con 365 velas diarias UTC del 01/11/2025 al 31/10/2026. El objetivo es `close` en USDT y los archivos conservan OHLC, volumen en BTC y monto negociado en USDT. Se verificaron la cobertura, la unicidad de fechas, la coherencia de precios y los SHA-256 del proveedor. Los originales están en `data/binance-vision/btcusdt-1d-2025-11_2026-10/`, excluidos de Git.

**D03 y D08, protocolo aprobado.** Naive y AR(1) usarán un origen fijo tras el cierre del 24/10/2026 UTC y 358 observaciones de historial. Pronosticarán los siete cierres del 25 al 31/10/2026 (`H = 7`, `p = 1` para AR). Se calcularán MAE y RMSE en USDT y se registrarán por separado los tiempos de ajuste o preparación e inferencia y el pico de RAM del proceso aislado. Para repetir en el mismo entorno se exigirá igualdad de fechas y tolerancia absoluta de `0,000001 USDT` en los pronósticos, MAE y RMSE. Si se evalúan otros valores de `p` en el futuro, la selección usará validación temporal dentro del entrenamiento.

La [ficha de T01 y sus evidencias](REGISTRO_DE_CAMBIOS.md#ficha-de-selección-de-datos-para-la-sección-43) recoge los candidatos, los hashes de los ZIP elegidos, la partición real verificada y el ejemplo sintético de métricas. T01 quedó cerrada tras la verificación del dataset acordado.

## Acuerdo de formato para T04 — 09/12/2026

**D04 y D05, diseño aprobado.** Se eligió JSON con un esquema reducido para los manifiestos de `configuraciones/modelos/`. La versión 1 declara `schema_version`, `id`, `name`, `adapter_id` y `parameters` cuando corresponda. El adaptador registrado declara sus capacidades. El contrato usa `fit` cuando se requiere ajuste y `predict` para devolver un pronóstico fechado por paso. T04 quedó cerrada al pasar a T05. Naive y autorregresión lineal quedaron registrados en T06.

**D04, importación tabular.** Streamlit admite configuraciones de modelos en TXT delimitado, CSV y XLSX. El importador las valida y genera un manifiesto JSON para un adaptador registrado. Véase el [registro de importación](REGISTRO_DE_CAMBIOS.md#19-importación-de-configuraciones-de-modelos).

**D04, extensión aprobada el 11/12/2026.** El menú **Agregar modelo** acepta paquetes ZIP de confianza con un manifiesto JSON y una clase de adaptador propia. La activación explícita incorpora el adaptador al catálogo local. El ingreso manual usa el manifiesto de cada tipo de modelo para crear configuraciones compatibles. Véase el [registro de la extensión](REGISTRO_DE_CAMBIOS.md#20-alta-manual-y-adaptadores-propios).

**D04, descubrimiento de modelos de biblioteca aprobado el 11/12/2026.** El ingreso manual también descubre clases publicadas por Darts antes de crear un manifiesto. Un adaptador compartido y el esquema 2 registran la clase, la versión y los parámetros efectivos. Las configuraciones y los paquetes propios presentan sus parámetros antes del alta. Véase el [registro del descubrimiento](REGISTRO_DE_CAMBIOS.md#21-descubrimiento-de-modelos-de-darts).

**D04 y D09, prioridad acordada el 11/12/2026 y actualizada el 15/12/2026.** El plan vigente prioriza la revisión funcional y la mejora de pronósticos. El descubrimiento de más clases de GluonTS, la carga directa desde Hugging Face y los ajustes adicionales de alta quedan para una ampliación posterior.

**D06, registro local aprobado el 10/12/2026.** Las ejecuciones se conservan en JSON y CSV bajo `data/ejecuciones/`, fuera de Git. El registro conserva la referencia y el SHA-256 de los datos originales. La repetición de BTCUSDT usa los archivos verificados de T01. Para otros archivos se vuelve a adjuntar el original. El diseño y su evidencia figuran en el [registro de T09](REGISTRO_DE_CAMBIOS.md#13-registro-local-y-repetición--t09).

**D04, D05 y D06, ampliación aprobada el 10/12/2026.** MLflow se usa para publicar corridas desde el historial. Darts y GluonTS se incorporan como pilotos mediante el catálogo. Un adaptador puede declarar que necesita el horizonte durante el ajuste y DeepAR usa un perfil de dependencias separado. La inclusión de los pilotos en la matriz de experimentos sigue sujeta a revisión. Véase el [registro de integración](REGISTRO_DE_CAMBIOS.md#15-seguimiento-con-mlflow-y-pilotos-de-modelación).

**D05 y D08, TimesFM comprobado en CPU.** TimesFM 2.5 está disponible en el perfil de CPU existente. Se verificaron el checkpoint oficial y la evaluación con BTCUSDT en la [integración inicial](REGISTRO_DE_CAMBIOS.md#18-incorporación-de-timesfm-25) y en la [comparación formal de T12](REGISTRO_DE_CAMBIOS.md#25-ampliación-de-t12-con-timesfm-25).

**D05 y D08, integración de Kronos-mini aprobada y verificada el 15/12/2026.** El modelo preentrenado se habilita con un extra del perfil de CPU. Pronostica `close` con seis campos históricos de velas y conserva su semilla y configuración en Historial. La prueba con el protocolo de T12 se documenta como evidencia de K01. [Integración y repetición](REGISTRO_DE_CAMBIOS.md#38-kronos-mini-en-el-catálogo)

**D03, D05 y D08, Optuna aprobado como piloto de autorregresión lineal.** El extra del perfil de CPU habilita una grilla o TPE en Experimento. La búsqueda puntúa por MAE cronológico dentro del historial, ajusta el ganador antes de la prueba y registra los ensayos por ejecución. El alcance y la evidencia figuran en el [registro de Optuna](REGISTRO_DE_CAMBIOS.md#34-ajuste-de-autorregresión-lineal-con-optuna).

**D07, panel de trabajo aprobado el 10/12/2026.** Se conservó la página Laboratorio con controles de fuente, variables, ventana y modelos a la izquierda y gráfico, corte y comprobaciones a la derecha. T07 quedó cerrada al ratificar el diseño y continuar con T08. Las comprobaciones manuales complementarias se documentan en PM01. El alcance y las decisiones figuran en el [registro de T07](REGISTRO_DE_CAMBIOS.md#11-panel-de-trabajo-en-streamlit--t07).

## Arquitectura y protocolo a preservar

- Mantén Streamlit en la capa de interfaz. Los lectores, la preparación temporal, los modelos, las métricas y el registro deben poder usarse desde Python. Usa formularios y acciones explícitas para ejecutar, e invalida resultados si cambia el dataset o la configuración.
- El catálogo debe resolver manifiestos versionados contra los adaptadores incorporados y los paquetes locales cuya ejecución se autorizó explícitamente. Actualiza el catálogo al recargar y aísla manifiestos inválidos o dependencias ausentes. Las series y las configuraciones tabulares se tratan como datos. Genera controles según parámetros tipados y capacidades, y valida también en el servicio.
- Conserva los bytes originales y documenta las políticas de fechas, duplicados, huecos, faltantes e irregularidad. Ajusta transformaciones y rezagos exclusivamente con el historial autorizado y mantén el objetivo de prueba fuera del adaptador. Usa validación cronológica dentro de entrenamiento si hay ajuste. Permite exógenas futuras únicamente cuando estén disponibles en el origen y el contrato las admita.
- Compara modelos con el mismo dataset, objetivo, corte, horizonte y fechas. Exige índices exactos y valores finitos. Calcula MAE y RMSE en la escala original y deja visibles los fallos. Mide tiempos de preparación, ajuste e inferencia por separado según corresponda.
- Guarda configuración efectiva, SHA-256 y referencia recuperable de los datos, semillas, corte, horizonte, versiones, identidad y estado del código, hardware, predicciones, métricas, tiempos y estados. Protege secretos y datos restringidos. El replay usa el mismo motor y un ID nuevo, enlazado al original, con tolerancias aprobadas de antemano.
- Antes de integrar un modelo fundacional, documenta versión, checkpoint, licencia, dependencias, datos compatibles, ventana, horizonte y condiciones de ejecución. Informa exclusiones y sus motivos. Mantén separadas las métricas de escenarios incompatibles y el costo de cada ejecución.

## Diagnóstico de partida — 09/12/2026

- `README.md`, `pyproject.toml`, `.python-version`, `uv.lock` y `.gitignore` son la base actual. El entorno `.venv` usa Python 3.12.10. Streamlit 1.68.0 y pandas 3.1.2 figuran instalados. `uv pip check` verificó 35 paquetes compatibles. Ruff no estaba instalado en el entorno y el árbol carecía de pruebas.
- `app/inicio.py` es el punto de entrada aprobado. La aplicación local tiene las pantallas Inicio y Entorno. `src/laboratorio/fuentes/` contiene la lectura y validación de T03 y la preparación temporal de T05. `src/laboratorio/modelos/` contiene el contrato y el catálogo de T04 y los adaptadores de referencia de T06. `configuraciones/modelos/` contiene los dos manifiestos. `evaluacion/` conserva su esqueleto y `data/` reserva datos locales.
- Para T02 se acordó conservar `uv` y la estructura vigente. Para T04, el README documenta el formato JSON y la recarga desde Python.
- Se priorizó la base local Python + Streamlit antes de desarrollar agentes o ejecutar experimentos. La fuente pública y los dos modelos iniciales están registrados en los acuerdos de T01.
- **Cierre de T02.** Se verificaron `uv.lock` y la compatibilidad del entorno. AppTest validó ambas pantallas, el servidor local respondió HTTP 200 y Chrome comprobó la navegación Inicio → Entorno → Inicio. Se confirmó el arranque local al probar la aplicación. La evidencia está en el [registro de cambios](REGISTRO_DE_CAMBIOS.md#3-aplicación-inicial-de-streamlit--t02).
- **Cierre de T03.** Se aprobó el incremento de ingesta y validación verificado con 13 pruebas y los 12 CSV de BTCUSDT. La implementación y la evidencia están en el [registro de cambios](REGISTRO_DE_CAMBIOS.md#5-ingesta-y-calidad-de-datos--t03).
- **Cierre de T05.** Al pasar a T06 quedó aprobada la preparación temporal. Las 358 velas de entrenamiento, siete de prueba y 357 pares AR(1) se verificaron sobre BTCUSDT. La evidencia está en el [registro de cambios](REGISTRO_DE_CAMBIOS.md#7-partición-temporal-y-rezagos--t05).
- **Cierre de T06.** Naive y AR(1) quedaron disponibles en el catálogo. Pasaron las 40 pruebas del repositorio, incluidas nueve de los adaptadores. La comprobación con BTCUSDT produjo siete pronósticos finitos por modelo en las fechas acordadas. La evidencia está en el [registro de cambios](REGISTRO_DE_CAMBIOS.md#8-modelos-de-referencia--t06).
- **Cierre de T08.** El botón de ejecución llama al motor de corte único, que valida los datos, separa entrenamiento y prueba y calcula MAE y RMSE para los modelos que se evaluaron correctamente. Pasaron 65 pruebas y el rol de desarrollo comprobó los valores en el panel con BTCUSDT. El [registro de T08](REGISTRO_DE_CAMBIOS.md#12-motor-de-experimentos-y-métricas--t08) conserva los resultados.
- **Cierre de T09.** Streamlit guardó la comparación de BTCUSDT y el historial recuperó sus artefactos en una sesión nueva. Pasaron 72 pruebas del registro y se comprobó la repetición desde Python antes de avanzar con T10.

## Tareas completadas recientemente

- [X] ~~**T10 · 13/12 · OE4 — Resultados, historial y exportación.**~~ Se verificaron los gráficos, las vistas CSV, la consulta desde una sesión nueva y la repetición. [Evidencia de T10](REGISTRO_DE_CAMBIOS.md#14-historial-repetición-y-exportación--t10)
- [X] ~~**T11 · 13/12 · OE5 — Validación funcional e integración.**~~ Se verificó el recorrido integrado de BTCUSDT en ambos perfiles de Windows. [Evidencia de T11](REGISTRO_DE_CAMBIOS.md#22-validación-funcional-e-integración--t11)
- [X] ~~**PM01 — Prueba manual de Streamlit.**~~ Cierre aprobado el 11/12/2026 con las comprobaciones manuales registradas y la cobertura de integración de T11. [Evidencia de PM01](REGISTRO_DE_CAMBIOS.md#pm01--prueba-manual-de-streamlit)
- [X] ~~**T12 · 14/12 · OE5/OE6 — Experimentos controlados.**~~ Cierre aprobado el 12/12/2026 para BTCUSDT con Naive, AR(1) y TimesFM 2.5. Se conservan la matriz, los pronósticos, los tiempos y la medición de RAM. [Evidencia de T12](REGISTRO_DE_CAMBIOS.md#25-ampliación-de-t12-con-timesfm-25)
- [X] ~~**T13 · 15/12 · OE5 — Reproducibilidad.**~~ Cierre aprobado el 12/12/2026 para la misma matriz. Se verificaron las huellas, las fechas y una diferencia de 0 USDT en pronósticos, MAE y RMSE. [Verificación y aprobación de cierre](REGISTRO_DE_CAMBIOS.md#36-cierre-de-t12-y-t13-y-estabilización)
- [X] ~~**T14 · 16/12 · OE5 — Estabilización y manuales.**~~ Cierre aprobado el 12/12/2026 tras verificar una instalación base limpia, ambos perfiles de Windows y la demo sintética con su repetición. [Evidencia de T14](REGISTRO_DE_CAMBIOS.md#36-cierre-de-t12-y-t13-y-estabilización)
- [X] ~~**K01 · OE4/OE5 — Factibilidad e integración de Kronos.**~~ Cierre aprobado el 15/12/2026. Kronos-mini quedó disponible en el catálogo de CPU. Se verificó la corrida con BTCUSDT, su consulta en Resultados y su repetición en Historial. [Integración y repetición](REGISTRO_DE_CAMBIOS.md#38-kronos-mini-en-el-catálogo)
- [X] ~~**T15 · 16/12 · OE6 — Evidencia e informe.**~~ El 15/12/2026 se adoptó el Registro de Cambios como referencia principal de la evidencia del informe. [Fuentes para el informe](REGISTRO_DE_CAMBIOS.md#37-evidencia-para-el-informe-y-prueba-de-kronos)

## Tareas pendientes

El 15/12/2026 se retiró **T16 · 17/12 · OE6 — Entrega y demo** del plan activo para dar prioridad a la revisión funcional y la mejora de pronósticos. [Cambio de prioridad](REGISTRO_DE_CAMBIOS.md#39-revisión-de-la-app-y-mejora-de-pronósticos)

- [X] **Revisión funcional de la app · OE4/OE5.** Recorrer ingesta, calidad de datos, configuración del experimento, resultados individuales y repetición desde Historial. Registrar para cada hallazgo los pasos, el resultado esperado y el observado. Verificar en el panel las correcciones que se aprueben.
- [X] **Mejora del rendimiento predictivo · OE5/OE6.** Tomar como meta inicial en BTCUSDT cuatro de siete cierres dentro del 1 % de error absoluto relativo. Definir y revisar los cortes cronológicos de validación y de prueba antes de ajustar. Comparar cada configuración candidata con la vigente y con Naive, y registrar aciertos, MAE y RMSE. [Diagnóstico inicial](REGISTRO_DE_CAMBIOS.md#39-revisión-de-la-app-y-mejora-de-pronósticos)

### Ampliaciones posteriores

- [ ] **Pronóstico futuro desde la última observación.** Generar fechas a partir del calendario de la serie, pronosticar el horizonte elegido y guardar el resultado con su origen. Calcular errores cuando estén disponibles los valores observados del horizonte. Revisar el alcance técnico antes de implementar.
