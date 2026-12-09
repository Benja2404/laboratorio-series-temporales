# AGENTS.md — Laboratorio virtual de series temporales

## Propósito y referencias

El proyecto de título de Benjamín Contreras y Felipe Muñoz, con Michael Miranda como profesor guía, desarrolla y valida un entorno local reproducible para evaluar modelos de predicción. La evidencia de la tesis debe demostrar corrección, comparabilidad, trazabilidad y capacidad de reconstrucción. Las conclusiones predictivas se limitan a los escenarios evaluados.

- `Anteproyecto_BC_FM.pdf`, §§ 5–10, es la base académica. OE1 cubre literatura y plataformas, OE2 requisitos y protocolo, OE3 arquitectura y contratos, OE4 prototipo, OE5 validación y OE6 resultados y costo.
- `Guia_Implementacion_Laboratorio_IA.pdf` (09/12/2026), pp. 1–24, orienta el desarrollo incremental. La p. 3 reúne las decisiones D01–D09, la p. 4 incluye el diagnóstico, las pp. 6–21 detallan las tareas T01–T16 y las pp. 22–24 contienen pruebas y pautas de cierre.
- Los acuerdos explícitos del equipo fijan el alcance técnico. El árbol actual, Git y las pruebas ejecutadas acreditan el estado de implementación. Trata los esquemas, rutas y parámetros de la guía como propuestas.
- El MVP propuesto comprende archivos locales CSV, TXT delimitado y XLSX, selección de columnas, horizonte, catálogo dinámico, dos modelos de referencia, comparación, visualización, exportación, registro y repetición. MATLAB/START es referencia funcional y visual. TimesFM y Kronos quedan condicionados a factibilidad. Agentes, bases de datos, MLflow, búsqueda automática, redes adicionales e infraestructura de producción requieren un acuerdo de alcance.

## Alineación entre el anteproyecto, el informe y el código

- Al proponer opciones, contrasta primero el anteproyecto con el borrador vigente del informe. Identifica la sección, el objetivo o el hito que respalda cada opción, y explica cómo se traduce al proyecto. Distingue los acuerdos explícitos de los antecedentes teóricos y de los ejemplos de la guía técnica.
- Si los documentos académicos dejan una decisión abierta, recomienda la alternativa convencional más sencilla que cumpla el objetivo. Apóyala en una referencia académica u oficial pertinente, indica qué parte es una propuesta para este proyecto y señala en qué sección del informe conviene documentarla.
- Si una opción cambia lo comprometido en el informe o introduce un método, alcance o criterio de evaluación que allí no está contemplado, identifica la discrepancia y consulta al equipo. Antes de implementar ese cambio, acuerda cómo quedará justificado en el informe y registra el acuerdo en [REGISTRO_DE_CAMBIOS.md](REGISTRO_DE_CAMBIOS.md).

## Cómo trabajar en cada incremento

1. Lee las instrucciones vigentes, el README y los archivos pertinentes. Comprueba la raíz Git, el estado local, el entorno, el punto de entrada real y las pruebas disponibles. Identifica la tarea, su objetivo, dependencias y criterio de aceptación. Conserva los cambios de ambos integrantes.
2. Presenta un plan breve con los archivos afectados, el comportamiento esperado y cómo se comprobará. **Consulta siempre antes de cambiar la arquitectura y ante cualquier duda general sobre alcance, requisitos, diseño u operación.** Agrupa preguntas por decisión, ofrece alternativas con impacto y recomienda una con fundamento. Espera respuesta antes de ejecutar el trabajo afectado. Continúa solo con pasos independientes ya autorizados. Aplica las convenciones del repositorio para detalles internos reversibles y declara los supuestos relevantes.
3. Trabaja en incrementos pequeños, reutiliza módulos existentes y mantén portabilidad entre Windows y macOS. Reutiliza el entorno existente. Consulta antes de recrearlo o cambiar de gestor, versión de Python, punto de entrada, estructura, contratos públicos, almacenamiento o dependencias de alto impacto. Las instalaciones globales, las descargas de pesos y el uso de GPU requieren autorización.
4. Ejecuta las pruebas pertinentes en el entorno real. Usa pytest y Ruff si están disponibles y configurados. Emplea fixtures pequeños y deterministas, separados de la evidencia académica. Registra el comando, la versión, la evidencia y el estado observado (`PASS`, `FAIL`, `SKIP` o `NOT RUN`).
5. Informa el estado de la tarea, archivos y motivo, comportamiento, comandos, pruebas, evidencias, limitaciones, decisiones y siguiente dependencia. Solicita revisión humana. Reserva commits, pushes, cambios de rama, merges, rebases, resets, borrados y releases para acciones autorizadas por el equipo, que utiliza SourceGit.
6. **Actualiza [REGISTRO_DE_CAMBIOS.md](REGISTRO_DE_CAMBIOS.md) en cada incremento que agregue o modifique algo en el proyecto.** Registra la fecha, tarea, archivos o comportamiento afectados, motivo del cambio, vínculo con los objetivos o secciones del anteproyecto y del informe, verificaciones realizadas y pendientes. Distingue lo implementado de las propuestas y de las decisiones aprobadas.
7. **Retira una tarea de la lista de pendientes solo cuando se cumpla su criterio de aceptación, se ejecuten las verificaciones relevantes, quede evidencia y el equipo confirme la revisión.** Conserva las tareas parciales o bloqueadas con su motivo. Retira únicamente la entrada correspondiente de la lista. Conserva estas instrucciones, la evidencia y las decisiones.

## Decisiones que se consultan

| ID | Confirmar con el equipo |
| --- | --- |
| D01 | Alcance, modelos obligatorios, criterio de éxito y evaluación histórica o pronóstico futuro sin observaciones reales. |
| D02 | Dataset, licencia, frecuencia, zona horaria, unidades, fecha, objetivo, entradas y política de duplicados, faltantes e irregularidades. |
| D03 | Origen, horizonte, tamaño mínimo, partición o backtesting, validación temporal, ajuste, semilla y tolerancia. |
| D04 | Mapa de módulos, entrypoint, entorno, dependencias, contratos, errores, serialización y formato o recarga de manifiestos. |
| D05 | Modelos base, parámetros y límites, exógenas, modelos preentrenados y criterios de factibilidad. |
| D06 | Registro local o MLflow, retención, privacidad, tamaño, ubicación y exportación de datos y resultados. |
| D07 | Diseño, navegación, controles, visualizaciones, métricas adicionales y alcance de conexión a bases de datos. |
| D08 | Hardware, presupuesto, licencias, permisos de descarga, medición de tiempos y tolerancias de reproducción. |
| D09 | Cambios de plazo o alcance, discrepancias, exclusiones, interpretación académica y aprobación de la entrega. |

Registra cada decisión con ID, fecha, pregunta, alternativas, respuesta del equipo, motivo y módulos afectados en el lugar que el equipo acuerde. Cuando corresponda, solicita validación académica con el profesor guía.

## Acuerdos de T01 — 09/12/2026

**D01 y D05, aprobación parcial.** Benjamín aprobó **Naive y autorregresión lineal AR(p)** como referencias iniciales. Naive repite la última observación disponible al origen del pronóstico. AR(p) ajusta una regresión lineal con los últimos `p` valores de la variable objetivo y usa sus propias predicciones al avanzar por el horizonte. El par permite comprobar tanto la ejecución de una regla de persistencia como la de un modelo que requiere ajuste.

La sección 2.3 del borrador del informe ya describe Naive y la familia autorregresiva en el marco teórico. La sección 4.4 es el lugar propuesto para documentar la selección de Naive y AR(p). Un referente no lineal, como los que presenta el borrador, queda como alternativa para una etapa posterior. TimesFM y Kronos quedan sujetos a factibilidad. Este acuerdo orienta la preparación temporal, los adaptadores y la evaluación.

**D02, perfil de búsqueda aprobado.** El primer escenario usará velas financieras diarias de un solo activo, de una fuente pública identificable, con el precio de cierre (`close`) como objetivo. El archivo deberá incluir fecha, apertura, máximo, mínimo y cierre. Se priorizarán fuentes que publiquen también volumen y monto negociado para disponer del esquema OHLCVA. Al comparar candidatos se revisarán las condiciones de uso, el calendario de negociación, las fechas duplicadas y los cierres ausentes. El activo, proveedor, archivo, período y tratamiento concreto de las incidencias quedan pendientes.

**D03, protocolo base aprobado.** La primera validación usa un origen fijo por ejecución. Naive y AR(p) reciben el historial hasta el corte y pronostican las siguientes `H` observaciones consecutivas de la misma variable objetivo. Si se comparan valores de `p`, la selección usa validación temporal dentro del entrenamiento. Se mantienen MAE y RMSE en la escala original y se registran por separado los tiempos de ajuste o preparación e inferencia, según corresponda. La evaluación con múltiples orígenes puede incorporarse más adelante. Quedan por confirmar el corte exacto, `H`, el valor o rango de `p`, el método de medición de memoria y las tolerancias numéricas de reproducción.

La [ficha de T01 y sus evidencias](REGISTRO_DE_CAMBIOS.md#ficha-de-selección-de-datos-para-la-sección-43) recoge los criterios de datos, los candidatos BTCUSDT y ETHUSDT, sus muestras verificadas y el ejemplo sintético de partición y métricas. La ficha deja separados los acuerdos vigentes de las configuraciones propuestas para revisión.

## Arquitectura y protocolo a preservar

- Mantén Streamlit en la capa de interfaz. Los lectores, la preparación temporal, los modelos, las métricas y el registro deben poder usarse desde Python. Usa formularios y acciones explícitas para ejecutar, e invalida resultados si cambia el dataset o la configuración.
- El catálogo debe resolver manifiestos versionados contra un registro de adaptadores confiables, actualizarse al recargar y aislar manifiestos inválidos o dependencias ausentes. Los archivos subidos se tratan como datos. Genera controles según parámetros tipados y capacidades, y valida también en el servicio.
- Conserva los bytes originales y documenta las políticas de fechas, duplicados, huecos, faltantes e irregularidad. Ajusta transformaciones y rezagos exclusivamente con el historial autorizado y mantén el objetivo de prueba fuera del adaptador. Usa validación cronológica dentro de entrenamiento si hay ajuste. Permite exógenas futuras únicamente cuando estén disponibles en el origen y el contrato las admita.
- Compara modelos con el mismo dataset, objetivo, corte, horizonte y fechas. Exige índices exactos y valores finitos. Calcula MAE y RMSE en la escala original y deja visibles los fallos. Mide tiempos de preparación, ajuste e inferencia por separado según corresponda.
- Guarda configuración efectiva, SHA-256 y referencia recuperable de los datos, semillas, corte, horizonte, versiones, identidad y estado del código, hardware, predicciones, métricas, tiempos y estados. Protege secretos y datos restringidos. El replay usa el mismo motor y un ID nuevo, enlazado al original, con tolerancias aprobadas de antemano.
- Antes de integrar un modelo fundacional, documenta versión, checkpoint, licencia, dependencias, datos compatibles, ventana, horizonte y condiciones de ejecución. Informa exclusiones y sus motivos. Mantén separadas las métricas de escenarios incompatibles y el costo de cada ejecución.

## Diagnóstico de partida — 09/12/2026

- `README.md`, `pyproject.toml`, `.python-version`, `uv.lock` y `.gitignore` son la base actual. El entorno `.venv` usa Python 3.12.10. Streamlit 1.68.0 y pandas 3.1.2 figuran instalados. `uv pip check` verificó 35 paquetes compatibles. Ruff no estaba instalado en el entorno y el árbol carecía de pruebas.
- `app/inicio.py` es el punto de entrada aprobado. La aplicación local tiene las pantallas Inicio y Entorno. `src/laboratorio/` tiene esqueletos para `fuentes/`, `modelos/` y `evaluacion/`. `configuraciones/modelos/` reserva el catálogo y `data/` reserva datos locales.
- Para T02, el usuario aprobó conservar `uv` y la estructura vigente. El README anticipa TOML y la guía propone JSON. El formato de manifiestos y los nombres de tipos y rutas sugeridos en el PDF requieren acuerdo antes de convertirse en contratos.
- El usuario priorizó la base local Python + Streamlit antes de desarrollar agentes o ejecutar experimentos. La fuente pública y los dos modelos iniciales están registrados en los acuerdos de T01.
- **Verificación de T02.** El archivo `uv.lock` está vigente y `uv pip check` confirmó la compatibilidad del entorno. AppTest validó el contenido de ambas pantallas. El servidor local respondió HTTP 200 y Chrome comprobó la navegación Inicio → Entorno → Inicio. Queda la revisión del equipo antes de retirar T02. T01 puede retomarse por separado.

## Tareas pendientes

Las fechas son metas del plan de diciembre de 2026. La guía prevé 60 h-persona planificadas y 20 de reserva, con la integración proyectada para el 13/12, validación del 14 al 17/12 y entrega el 18/12. Consultar cambios de calendario y la capacidad que requiere el informe.

- [ ] **T01 · 09/12 · OE2/OE3 — Alcance y protocolo. Parcial.** Protocolo base acordado, ficha de selección documentada, dos muestras verificadas y ejemplo de partición y métricas comprobado. Cerrar dataset y período, fecha de corte, horizonte, rezagos, medición de memoria y tolerancias de reproducción.
- [ ] **T02 · 09/12 · OE4 — Entorno y app mínima. Verificada técnicamente, pendiente de revisión del equipo.** Python 3.12, `uv`, `app/inicio.py`, comando en el README y navegación local comprobada.
- [ ] **T03 · 09/12 · OE4 — Ingesta y calidad.** Tras T01, leer CSV/TXT/XLSX con metadatos, SHA-256 y diagnósticos. Probar equivalencia de formatos, datos inválidos y políticas de fechas.
- [ ] **T04 · 10/12 · OE3/OE4 — Contrato y catálogo.** Tras T01 y D04/D05, acordar esquemas y capacidades. Probar altas, bajas, duplicados, manifiestos inválidos y validación de parámetros.
- [ ] **T05 · 10/12 · OE4 — Preparación temporal.** Tras T03, implementar partición, rezagos y transformaciones causales. Alterar solo el objetivo de prueba y comprobar que predicciones y ajustes se mantienen.
- [ ] **T06 · 11/12 · OE4 — Modelos de referencia.** Tras T04 y T05, integrar los dos adaptadores acordados. Probar casos manuales, fechas, longitud, valores finitos y parámetros inválidos.
- [ ] **T07 · 11/12 · OE4 — Interfaz de datos y parámetros.** Tras T02–T05 y D07, integrar selección y controles dinámicos. Verificar ejecuciones explícitas, invalidación y compatibilidad de entradas.
- [ ] **T08 · 12/12 · OE4/OE5 — Motor y métricas.** Tras T06 y el contrato de T07, orquestar comparaciones, verificar los índices y probar MAE/RMSE a mano, aislamiento de fallos y tiempos.
- [ ] **T09 · 12/12 · OE4/OE5 — Registro y replay.** Tras T06, el contrato de T08 y D06, persistir sin sobrescribir. Probar carga, ejecución parcial, datos alterados y reconstrucción con un nuevo ID.
- [ ] **T10 · 13/12 · OE4 — Resultados, historial y exportación.** Tras T07–T09, consumir los resultados del motor. Comprobar gráfico, tabla, descarga, historial en una sesión nueva y repetición explícita.
- [ ] **T11 · 13/12 · OE5 — Validación funcional e integración.** Tras T08–T10, cubrir lectores, catálogo, fuga, métricas, persistencia y flujo completo. Resolver fallos críticos antes de T12.
- [ ] **T12 · 14/12 · OE5/OE6 — Experimentos controlados.** Tras T10 y T11, aprobar matriz, dataset, presupuesto y versión. Conservar ejecuciones reales, tiempos, fallos y exclusiones.
- [ ] **T13 · 15/12 · OE5 — Reproducibilidad.** Tras T12, repetir desde archivos en un proceso nuevo, validar hash/entorno y contrastar con tolerancias predefinidas. Reportar diferencias.
- [ ] **T14 · 16/12 · OE5 — Estabilización y manuales.** Tras T13, corregir defectos por severidad, volver a probar y documentar instalación, uso, extensión y reproducción.
- [ ] **T15 · 16/12 · OE6 — Evidencia e informe.** Tras T12, incorporar T13 y T14. Vincular resultados reales, costos, pruebas y limitaciones con objetivos e hitos.
- [ ] **T16 · 17/12 · OE6 — Entrega y demo.** Tras T14 y T15, verificar instalación limpia y demo reproducible, preparar respaldo y solicitar revisión y autorización del equipo para el cierre.
