# Registro de cambios y trazabilidad académica

**Proyecto.** Diseño e implementación de un entorno experimental reproducible para la evaluación comparativa de modelos de predicción de series temporales.

**Fecha de corte.** 9 de diciembre de 2026.

**Alcance del registro.** Desde la creación del repositorio hasta la aplicación mínima de Streamlit y los primeros acuerdos del protocolo experimental.

## Estado del proyecto al cierre

El laboratorio puede iniciarse localmente y navegar entre **Inicio** y **Entorno**. T02, que cubre la base del software, está verificada técnicamente y permanece en la lista hasta completar la revisión del equipo. T01, que define el protocolo experimental, registra el acuerdo sobre los modelos de referencia y la procedencia pública de los datos. La implementación de lectores, modelos, ejecución, métricas, registro y agentes corresponde a incrementos posteriores. El estado operativo se mantiene en [AGENTS.md](AGENTS.md).

## 1. Repositorio y estructura inicial

| Cambio | Por qué se hizo | Alineación académica |
| --- | --- | --- |
| Se creó el proyecto `laboratorio-series-temporales`, con Git en la rama `main`. El primer commit es `be002ac`. Se publicó un repositorio privado en GitHub y se configuró `origin/main` como seguimiento de la rama local. | Centralizar la colaboración y conservar la versión exacta del código que luego podrá asociarse a cada prueba o ejecución. La visibilidad privada se eligió para el repositorio de trabajo del equipo. | Anteproyecto §§ 7 y 8.3, que plantean desarrollo incremental y Git/GitHub. Informe § 2.8, que vincula el código versionado con la reconstrucción del entorno. |
| Se reservó [`app/`](app/) para Streamlit y se creó el paquete Python en [`src/laboratorio/`](src/laboratorio/), con `fuentes`, `modelos` y `evaluacion`. Los archivos `__init__.py` definen los límites iniciales del paquete. | Separar la interfaz de los lectores, adaptadores y componentes de evaluación para que el código científico pueda probarse y ejecutarse desde Python. En este corte esas tres carpetas contienen los esqueletos iniciales. | Anteproyecto OE3 y §§ 6.1 y 7. Informe §§ 5.2–5.6, donde se prevé documentar la arquitectura, la ingesta, los adaptadores, la ejecución y la evaluación. |
| Se reservaron [`configuraciones/modelos/`](configuraciones/modelos/) y [`data/`](data/) con archivos `.gitkeep`. | Dar a los manifiestos un lugar estable y conservar en Git la estructura de datos locales sin incorporar sus archivos. El catálogo dinámico se implementará en T04. | Anteproyecto OE2, OE3 y § 6.1, sobre parametrización y arquitectura modular. Informe §§ 4.3, 5.4 y 5.5, sobre selección de datos, adaptadores y configuración. |
| Se creó [`.gitignore`](.gitignore) para excluir el entorno local, cachés, artefactos de compilación, datos de trabajo y ubicaciones habituales de secretos (`.env` y `.streamlit/secrets.toml`). | Mantener el repositorio centrado en el código, la configuración versionable y las evidencias autorizadas. Cada integrante prepara su entorno local desde los archivos de dependencias. | Anteproyecto §§ 6.2, 7 y 8. Informe §§ 1.6 y 2.8, sobre el carácter local del prototipo y la reconstrucción documentada del entorno. |

La conexión de GitHub del equipo Windows se habilitó con Git Credential Manager mediante código de dispositivo. Para resolver la diferencia de propietario de la carpeta creada durante la preparación, se añadió una entrada `safe.directory` limitada al repositorio. Ambos ajustes pertenecen a la estación de trabajo. El primer commit lleva la identidad puntual `Codex <codex@localhost>` porque Git carecía de una identidad de autor configurada en ese momento.

## 2. Entorno reproducible y documentación

| Archivo o decisión | Cambio y motivo | Alineación académica |
| --- | --- | --- |
| [`.python-version`](.python-version) | Se seleccionó Python 3.12 y se verificó con **3.12.10**. Declarar la versión evita depender del intérprete predeterminado de cada PC. | Python 3.12 cumple la base Python 3.10+ del anteproyecto § 8.3. Las secciones 2.8 y 6.1 del informe vinculan el entorno de software con la reproducibilidad y su justificación técnica. |
| [`pyproject.toml`](pyproject.toml) | Se declaró el paquete `laboratorio-series-temporales` en versión `0.1.0`, con soporte para Python 3.12, empaquetado de `src/laboratorio/` y Streamlit como dependencia directa. | Apoya el prototipo modular del OE4 y deja explícitos los componentes necesarios para reconstruir el software. |
| [`uv.lock`](uv.lock) y `.venv` | Se resolvieron las dependencias con **uv 0.13.13**. El lock fija **Streamlit 1.68.0** y el conjunto de versiones resueltas. La instalación se hizo en un entorno virtual local. | El anteproyecto § 8.3 menciona Conda. Para T02 se aprobó conservar `uv` y `.venv` porque ya eran la base del repositorio y permiten reconstruir la instalación desde el lock. Este ajuste debe quedar explicado en el informe § 6.1. |
| [`README.md`](README.md) | Se documentaron la instalación, las comprobaciones de versiones, la organización del proyecto y los comandos de arranque. Se incluyó la opción de usar directamente el Python de `.venv` en Windows. | Sustenta la reconstrucción del entorno del OE5 y las instrucciones técnicas previstas para la entrega del repositorio en el anteproyecto §§ 7 y 10. Se relaciona con el informe §§ 2.8 y 6.1. |

## 3. Aplicación inicial de Streamlit — T02

Se acordó usar [`app/inicio.py`](app/inicio.py) como punto de entrada y conservar `uv` y el mapa actual de carpetas. La aplicación usa la navegación nativa de Streamlit. **Inicio** muestra la finalidad y el estado del laboratorio. **Entorno**, en la ruta `/entorno`, presenta las versiones de Python y Streamlit de la sesión real. El comando documentado vincula el servidor a `127.0.0.1`, de acuerdo con la ejecución local del prototipo.

La decisión permite verificar temprano el arranque, la navegación y las dependencias, antes de desarrollar la ingesta o tomar decisiones de datos. Sigue el modelo de incrementos del anteproyecto § 7 y aporta a OE3 y OE4. En el informe se vincula con §§ 5.2 y 6.1. MATLAB/START sigue siendo referencia para el diseño de los flujos y comprobaciones posteriores. La configuración de datos y modelos se trabajará en T07, y la visualización de resultados, en T10.

### Evidencia técnica registrada

| Comprobación | Resultado observado |
| --- | --- |
| Verificación `uv lock --check` | El lock coincide con las dependencias declaradas. |
| Verificación del entorno `uv pip check` | 35 paquetes comprobados y compatibles. |
| Importaciones y versiones | Python 3.12.10, Streamlit 1.68.0 y paquete local `laboratorio` importado. |
| AppTest de Streamlit | Contenido de Inicio y Entorno verificado, incluidas las versiones que muestra la sesión. |
| Servidor y navegador local | El endpoint de salud devolvió HTTP 200. Chrome comprobó el recorrido Inicio → Entorno → Inicio. |

Estas comprobaciones se realizaron en Windows y corresponden a T02. La validación de los lectores, la ausencia de fuga temporal, el cálculo de métricas y la reconstrucción de experimentos tienen sus propios criterios de prueba en T03, T05 y T08–T13.

## 4. Acuerdos del protocolo experimental — T01

| Acuerdo o propuesta | Justificación | Correspondencia con el informe |
| --- | --- | --- |
| **Naive aprobado como primer referente.** Repite la última observación disponible durante todo el horizonte. | Proporciona una medida de referencia para saber si un método ajustado mejora sobre la persistencia. Es pertinente para el escenario financiero de precio de cierre discutido con el equipo. | El informe § 2.3 ya explica Naive y su aplicación al cierre en series OHLCVA. La selección concreta puede documentarse en § 4.4. |
| **Autorregresión lineal AR(p) aprobada como segundo referente.** Estima una regresión con `p` valores pasados y usa sus propios pronósticos en los pasos siguientes. | Incorpora un modelo que necesita ajuste y permite contrastar el valor predictivo de los rezagos. Es una referencia estadística en la línea de los modelos autorregresivos descritos en el marco teórico. La selección de `p` queda pendiente. | El informe §§ 2.2 y 2.3 desarrolla el orden temporal y la dependencia de observaciones pasadas. En § 2.3 se puede añadir AR(p) explícitamente y en § 4.4 justificarlo como segundo referente. |
| **Perfil de búsqueda aprobado el 09/12/2026.** Velas financieras diarias de un solo activo de una fuente pública identificable, con `close` como objetivo. El archivo requiere fecha y precios OHLC. Se prioriza que incluya volumen y monto negociado. | Permite comparar las líneas base sobre el cierre y conservar las variables financieras del escenario previsto para una posible integración de Kronos. Un solo activo delimita el primer experimento y permite validar las fechas según un único calendario de negociación. La fuente, el activo y el período concretos se elegirán al revisar disponibilidad, condiciones de uso y calidad. | Anteproyecto § 6.1, p. 5. Informe §§ 1.6 y 2.3, pp. 6–7 y 10. El escenario se documentará en § 4.2 y los criterios de selección y preparación, en § 4.3. |
| **Corte cronológico único aprobado para la primera validación el 09/12/2026.** Naive y AR(p) usan el mismo objetivo, historial y corte, y pronostican las siguientes `H` observaciones. Se calculan MAE y RMSE en la escala original y se separan los tiempos de ajuste o preparación e inferencia cuando correspondan. | Un escenario compartido permite comprobar la alineación de pronósticos y observaciones y evita que las diferencias de fechas de prueba distorsionen la comparación. Los rezagos se eligen dentro del entrenamiento mediante validación temporal si se comparan varias configuraciones. | Anteproyecto § 5.2, OE2 y OE5, p. 4, y § 7. Informe § 2.2, p. 9, y § 2.7, pp. 15–16. Documentar el protocolo en § 4.5 y los resultados en § 6.4. |
| **TimesFM y Kronos condicionados a factibilidad.** Los dos referentes iniciales son la base para validar primero el flujo del laboratorio. | La incorporación de fundacionales depende de datos compatibles, licencia, hardware y dependencias. Kronos requiere verificar las características de los datos financieros. | Anteproyecto OE4 y § 6. Informe §§ 1.4, 1.6 y 6.3. La redacción de la pregunta en § 1.3 y de las conclusiones previstas en § 7.2 debe reflejar el alcance que realmente se valide. |

### Redacción para la sección 4.2 del informe

> El primer escenario experimental se centrará en el pronóstico histórico del precio de cierre diario de un solo activo financiero. Se seleccionará una fuente pública que proporcione fecha y precios de apertura, máximo, mínimo y cierre para cada sesión. Se dará preferencia a conjuntos de datos que incluyan volumen y monto negociado para conservar el esquema OHLCVA y facilitar la evaluación de futuros adaptadores compatibles. El activo, la fuente y el período se elegirán aplicando los criterios de disponibilidad, condiciones de uso y calidad definidos en la sección 4.3.

### Redacción para la sección 4.5 del informe

> En la primera validación del entorno se utilizará un único origen de pronóstico por serie y variable objetivo. El entrenamiento utilizará las observaciones disponibles hasta el corte cronológico, y la prueba comprenderá las `H` observaciones consecutivas posteriores. Naive y AR(p) producirán sus pronósticos desde el mismo origen y se evaluarán sobre las mismas fechas mediante MAE y RMSE en la escala original. La selección de hiperparámetros, si se realiza, se restringirá al período de entrenamiento. Los tiempos de ajuste o preparación e inferencia se registrarán por separado cuando correspondan.

Como comprobación manual del diseño, con ocho observaciones ordenadas y `H = 2`, las observaciones 1 a 6 forman el historial, el origen queda en la sexta y las observaciones 7 y 8 se reservan para la evaluación. Este ejemplo ilustra la partición. La fecha de corte y el horizonte definitivos se fijarán cuando se seleccione la serie pública. La evaluación con orígenes rodantes queda para un incremento posterior.

### Ficha de selección de datos para la sección 4.3

Los criterios se desprenden del anteproyecto § 6.1, sobre disponibilidad y calidad verificables, y del informe §§ 1.6, 2.2 y 2.8, sobre compatibilidad del escenario, cronología y trazabilidad. La selección se revisará con el equipo antes de fijar la ventana experimental.

1. **Identidad y procedencia.** Registrar proveedor, mercado, par o activo, resolución, zona horaria, período, enlace al archivo original y condiciones de uso. Conservar el archivo original para la repetición y anotar su SHA-256.
2. **Esquema.** Exigir fecha, apertura, máximo, mínimo y cierre. Documentar las unidades del precio, del volumen y del monto negociado cuando estén disponibles. Mantener el cierre en la unidad original para evaluación. En los ejemplos de Binance Spot, el precio y el monto negociado se expresan en la moneda cotizada del par y el volumen, en unidades del activo base. [Esquema oficial de Binance Vision](https://github.com/binance/binance-public-data#klines)
3. **Calendario y calidad.** Verificar una fila por intervalo esperado, fechas únicas, orden cronológico y valores finitos. Para velas diarias de Binance Spot, las muestras revisadas usan días UTC. Si falta una observación esperada, hay duplicados o un cierre es inválido, la propuesta inicial es dejar el archivo en revisión y resolver el caso antes de incorporarlo. El procedimiento específico depende del calendario y de las reglas del proveedor.
4. **Cobertura.** Revisar el período completo antes de aprobarlo. El tramo de prueba debe cubrir `H` observaciones y el de entrenamiento debe permitir formar los rezagos y ajustar el modelo elegido. Si se integra un fundacional, documentar el checkpoint y revisar el posible solapamiento del período evaluado con su preentrenamiento.

### Candidatos revisados el 9 de diciembre de 2026

| Candidato | Evidencia disponible | Evaluación para T01 |
| --- | --- | --- |
| Binance Vision Spot, **BTCUSDT**, velas `1d` | Se leyó en memoria el [archivo de octubre de 2026](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-2026-10.zip). Contiene 31 filas, una por cada día UTC del mes, y 12 columnas. Se verificaron la coherencia de OHLC, la presencia de cierre, volumen y monto negociado finitos, y la coincidencia con el [SHA-256 publicado](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-2026-10.zip.CHECKSUM). | Primera candidata para revisar un tramo completo. Permite estudiar el esquema acordado sin combinar archivos de mercados distintos para una misma serie. |
| Binance Vision Spot, **ETHUSDT**, velas `1d` | Se leyó en memoria el [archivo de octubre de 2026](https://data.binance.vision/data/spot/monthly/klines/ETHUSDT/1d/ETHUSDT-1d-2026-10.zip). Contiene 31 filas y 12 columnas. Pasó las mismas comprobaciones y coincide con su [SHA-256 publicado](https://data.binance.vision/data/spot/monthly/klines/ETHUSDT/1d/ETHUSDT-1d-2026-10.zip.CHECKSUM). | Alternativa si el equipo prefiere estudiar otro activo con el mismo esquema y proceso de descarga. Cada par se evalúa como serie independiente. |
| Kraken, velas de `1440` minutos | La documentación describe archivos históricos con fecha, OHLC, volumen y número de operaciones. Indica que los intervalos sin operaciones quedan omitidos. Esta alternativa se revisó a nivel documental. [Formato y descarga oficial de Kraken](https://support.kraken.com/articles/360047124832-downloadable-historical-ohlcvt-open-high-low-close-volume-trades-data) | Alternativa de proveedor. El número de operaciones es un campo distinto del monto negociado. Requeriría confirmar condiciones de uso, disponibilidad del par y cobertura del período antes de elegirla. |

Los [términos de Binance Vision, §§ 3 y 4](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md#3-non-commercial-license-grant) contemplan investigación académica no comercial y establecen condiciones de atribución y redistribución. Las muestras se inspeccionaron en memoria. El registro conserva las referencias y las comprobaciones, y el repositorio queda libre de copias de los archivos de mercado.

SHA-256 observados para repetir la inspección de los ZIP de octubre de 2026:

- `BTCUSDT`: `be8a089a8c5902915ed13abdf7a5ce78f7cc4c4b8e0ed0c0b489f7bcf6eb08e8`
- `ETHUSDT`: `93d89721f5f0d5ab9dae2fac65dd15ed93e95784eea33530e512a82f0086ad46`

### Verificación del protocolo y condiciones de cierre de T01

- En un **ejemplo sintético didáctico**, se comprobó con Python 3.12 el historial `[2, 4, 6, 8, 10, 12]` y dos observaciones de prueba `[14, 16]`. Naive predijo `[12, 12]` y obtuvo MAE `3` y RMSE `√10`. AR(1), ajustado únicamente con el historial, predijo `[14, 16]` y obtuvo MAE y RMSE `0`. Este ejemplo verifica el cálculo esperado y servirá como caso de referencia para T05, T06 y T08.
- La propuesta más acotada para validar el flujo es **AR(1)** como primera configuración, con un horizonte de **`H = 7`** si se elige un mercado con velas diarias de cada día calendario. Siete velas representan una semana para ese calendario. El orden inicial de AR permite probar la predicción recursiva con un solo rezago. Son valores para revisión, sujetos a la serie elegida y al protocolo de las secciones 4.4 y 4.5. [Hyndman y Athanasopoulos, modelos autorregresivos](https://otexts.com/fpp3/arima.html#autoregressive-models)
- Para la repetición del experimento se conservarán el archivo y su SHA-256, el código y entorno usados, el corte, las fechas evaluadas, los parámetros, las predicciones, las métricas y los tiempos. Se exigirá coincidencia de fechas y se acordará la tolerancia numérica antes de la evaluación formal. Queda por acordar el método de medición de memoria previsto en el informe § 2.7.
- La inspección del entorno confirmó la presencia de Streamlit, pandas y NumPy, y la ausencia de scikit-learn y openpyxl en `.venv`. Las dependencias que requieran T03 y T06 se evaluarán cuando se definan sus implementaciones.

**Estado.** El protocolo base, los criterios de selección y la evidencia preliminar quedan documentados. T01 continúa parcial hasta que el equipo apruebe el archivo y período definitivos, el corte exacto, `H`, los rezagos, la medición de memoria y las tolerancias de reproducción.

## 5. Registro operativo y orden de trabajo

El archivo [AGENTS.md](AGENTS.md) se incorporó en `aa91643` y se actualizó localmente a partir del contexto técnico, la guía de implementación y los acuerdos posteriores. Identifica las tareas T01–T16, sus dependencias y criterios, y las consultas D01–D09. Los cambios de arquitectura, alcance o metodología requieren consulta al equipo. La lista conserva las tareas parciales y retira las verificadas después de su revisión. Este mecanismo permite vincular los cambios del repositorio, las pruebas y las decisiones con el desarrollo iterativo del anteproyecto § 7 y con la validación y trazabilidad descritas en el informe § 2.8.

El 9 de diciembre de 2026 se acordó actualizar este registro con cada cambio o funcionalidad. Cada entrada indicará fecha, tarea, alcance, motivo, alineación con el anteproyecto y el informe, verificaciones y pendientes. La regla quedó incorporada en `AGENTS.md` para aplicarla al cerrar cada incremento.

También se acordó vincular cada opción propuesta con una sección, objetivo o hito de los documentos académicos antes de decidir qué integrar. Si la documentación deja un punto abierto, se propone la opción convencional más sencilla con una referencia académica u oficial y se indica dónde documentarla en el informe. Si cambia un compromiso del proyecto, primero se consulta al equipo y se acuerda cómo justificarlo en el informe. Esta regla mantiene la coherencia entre los objetivos y el desarrollo incremental del anteproyecto §§ 5 y 7, y la documentación explícita del método prevista en el informe § 2.8.

| Pendiente | Decisión o evidencia necesaria |
| --- | --- |
| T01 y selección de datos | Revisar el período completo de una candidata de la ficha, escoger el conjunto público definitivo y confirmar fecha de corte, horizonte `H` y rezagos `p`. Acordar el método de medición de memoria y las tolerancias de reproducción. |
| T02 y revisión de la base | Completar la revisión del equipo. La aplicación local ya cuenta con comprobación técnica y con confirmación de funcionamiento por parte de Benjamín. |
| T03 y T04 | Implementar ingesta y validación tras el acuerdo de T01. Confirmar contrato y formato de manifiestos antes de implementar el catálogo. El README anticipa TOML y la guía propone JSON. |
| Experimentos y entrega | Completar implementación, pruebas y evidencia. El hito H5 del anteproyecto menciona CLI o scripts. La base actual se ejecuta con Streamlit desde terminal y el alcance de una interfaz adicional de comandos queda por acordar. La integración de agentes es posterior. |

## 6. Referencias y estado en Git

- `Anteproyecto_BC_FM.pdf`, §§ 5–8 y 10. Fuente de objetivos, alcance, metodología, recursos e hitos.
- `INFORME FINAL (Creando).pdf`, §§ 1.3–1.6, 2.2–2.3, 2.7–2.8 y capítulos 4–7. Borrador académico. Las secciones de metodología, arquitectura y resultados citadas en este registro incluyen apartados previstos en el índice, que se completarán con la evidencia del proyecto.
- `Contexto_Tecnico_IA_Tesis.pdf` y `Guia_Implementacion_Laboratorio_IA.pdf`. Fuentes de planificación y criterios de aceptación T01–T16.
- `be002ac` inicializó el proyecto y `aa91643` agregó `AGENTS.md`. El commit `db225f3` incorporó `app/inicio.py` el 9 de diciembre. La rama local `main` y su referencia de seguimiento `origin/main` apuntaban a `db225f3` al momento de la revisión. Las actualizaciones de `AGENTS.md` y `README.md` y este registro estaban en el árbol de trabajo local.
