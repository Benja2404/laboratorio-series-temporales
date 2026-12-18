# Registro de cambios y trazabilidad académica

**Proyecto.** Diseño e implementación de un entorno experimental reproducible para la evaluación comparativa de modelos de predicción de series temporales.

**Fecha de corte.** 9 de diciembre de 2026.

**Alcance del registro.** Desde la creación del repositorio hasta la ejecución, el registro y la repetición de comparaciones.

## Estado del proyecto al cierre

El laboratorio se inicia localmente con las páginas **Inicio**, **Laboratorio** y **Entorno**. T01–T11 quedaron cerradas con el escenario, la base de Streamlit, la ingesta, el catálogo, la preparación temporal, los modelos de referencia, la evaluación, el registro local, el historial y la validación funcional. El estado operativo se mantiene en [AGENTS.md](AGENTS.md).

## 1. Repositorio y estructura inicial

| Cambio | Por qué se hizo | Alineación académica |
| --- | --- | --- |
| Se creó el proyecto `laboratorio-series-temporales`, con Git en la rama `main`. El primer commit es `be002ac`. Se publicó un repositorio privado en GitHub y se configuró `origin/main` como seguimiento de la rama local. | Centralizar la colaboración y conservar la versión exacta del código que luego podrá asociarse a cada prueba o ejecución. La visibilidad privada se eligió para el repositorio de trabajo del equipo. | Anteproyecto §§ 7 y 8.3, que plantean desarrollo incremental y Git/GitHub. Informe § 2.8, que vincula el código versionado con la reconstrucción del entorno. |
| Se reservó [`app/`](app/) para Streamlit y se creó el paquete Python en [`src/laboratorio/`](src/laboratorio/), con `fuentes`, `modelos` y `evaluacion`. Los archivos `__init__.py` definieron los límites iniciales del paquete. | Separar la interfaz de los lectores, adaptadores y componentes de evaluación para que el código científico pueda probarse y ejecutarse desde Python. T03 añadió los lectores y el validador en `fuentes/`. | Anteproyecto OE3 y §§ 6.1 y 7. Informe §§ 5.2–5.6, donde se prevé documentar la arquitectura, la ingesta, los adaptadores, la ejecución y la evaluación. |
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

**Cierre de T02.** El arranque local también se probó y se confirmó durante la revisión inicial. Se actualizó la lista para reflejar esa confirmación y se conservó la evidencia de las comprobaciones originales. T07 añadirá el flujo de datos y configuración en Streamlit, y T11 verificará el recorrido integrado.

## 4. Acuerdos del protocolo experimental — T01

| Acuerdo o propuesta | Justificación | Correspondencia con el informe |
| --- | --- | --- |
| **Naive aprobado como primer referente.** Repite la última observación disponible durante todo el horizonte. | Proporciona una medida de referencia para saber si un método ajustado mejora sobre la persistencia. Es pertinente para el escenario financiero de precio de cierre discutido con el equipo. | El informe § 2.3 ya explica Naive y su aplicación al cierre en series OHLCVA. La selección concreta puede documentarse en § 4.4. |
| **Autorregresión lineal AR(p) aprobada como segundo referente.** Estima una regresión con `p` valores pasados y usa sus propios pronósticos en los pasos siguientes. Se aprobó `p = 1` para la primera validación. | Incorpora un modelo que necesita ajuste y permite contrastar el valor predictivo de un rezago. Es una referencia estadística en la línea de los modelos autorregresivos descritos en el marco teórico. | El informe §§ 2.2 y 2.3 desarrolla el orden temporal y la dependencia de observaciones pasadas. En § 2.3 se puede añadir AR(p) explícitamente y en § 4.4 justificarlo como segundo referente. |
| **Perfil de búsqueda aprobado el 09/12/2026.** Velas financieras diarias de un solo activo de una fuente pública identificable, con `close` como objetivo. Se verificó que BTCUSDT de Binance Vision Spot cumple el perfil para el período elegido. | Permite comparar las líneas base sobre el cierre y conservar las variables financieras del escenario previsto para una posible integración de Kronos. Un solo activo delimita el primer experimento y permite validar las fechas según un único calendario de negociación. | Anteproyecto § 6.1, p. 5. Informe §§ 1.6 y 2.3, pp. 6–7 y 10. El escenario se documentará en § 4.2 y los criterios de selección y preparación, en § 4.3. |
| **Corte cronológico único aprobado para la primera validación el 09/12/2026.** Naive y AR(p) usan el mismo objetivo, historial y corte, y pronostican las siguientes `H` observaciones. Se calculan MAE y RMSE en la escala original y se separan los tiempos de ajuste o preparación e inferencia cuando correspondan. | Un escenario compartido permite comprobar la alineación de pronósticos y observaciones y evita que las diferencias de fechas de prueba distorsionen la comparación. Los rezagos se eligen dentro del entrenamiento mediante validación temporal si se comparan varias configuraciones. | Anteproyecto § 5.2, OE2 y OE5, p. 4, y § 7. Informe § 2.2, p. 9, y § 2.7, pp. 15–16. Documentar el protocolo en § 4.5 y los resultados en § 6.4. |
| **TimesFM y Kronos condicionados a factibilidad.** Los dos referentes iniciales son la base para validar primero el flujo del laboratorio. | La incorporación de fundacionales depende de datos compatibles, licencia, hardware y dependencias. Kronos requiere verificar las características de los datos financieros. | Anteproyecto OE4 y § 6. Informe §§ 1.4, 1.6 y 6.3. La redacción de la pregunta en § 1.3 y de las conclusiones previstas en § 7.2 debe reflejar el alcance que realmente se valide. |

### Redacción para la sección 4.2 del informe

> El primer escenario experimental se centrará en el pronóstico histórico del precio de cierre diario del par BTCUSDT en el mercado al contado de Binance. Se utilizarán 365 velas obtenidas de los archivos públicos de Binance Vision, desde el 1 de noviembre de 2025 hasta el 31 de octubre de 2026 en UTC. Además del cierre, se conservarán los precios de apertura, máximo y mínimo, el volumen y el monto negociado como parte del esquema OHLCVA. Los criterios de procedencia, integridad y calidad del conjunto se documentan en la sección 4.3.

### Redacción para la sección 4.5 del informe

> La primera validación del entorno utilizará un único origen de pronóstico tras el cierre de la vela del 24 de octubre de 2026 en UTC. El entrenamiento comprenderá 358 observaciones, desde el 1 de noviembre de 2025 hasta el 24 de octubre de 2026, inclusive. Naive y un modelo autorregresivo de orden uno, AR(1), pronosticarán los siete cierres consecutivos del 25 al 31 de octubre. Ambos se evaluarán con MAE y RMSE en USDT sobre las mismas fechas. Los tiempos de ajuste o preparación e inferencia se reportarán por separado cuando corresponda, junto con el pico de memoria residente en RAM del proceso aislado de evaluación.

Como ejemplo didáctico, con ocho observaciones y `H = 2`, las observaciones 1 a 6 forman el historial, el origen queda en la sexta y la evaluación usa las observaciones 7 y 8. La evaluación con orígenes rodantes queda para un incremento posterior.

### Ficha de selección de datos para la sección 4.3

Los criterios se desprenden del anteproyecto § 6.1, sobre disponibilidad y calidad verificables, y del informe §§ 1.6, 2.2 y 2.8, sobre compatibilidad del escenario, cronología y trazabilidad. Se aplicaron para verificar BTCUSDT antes de fijar la ventana experimental.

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

Las muestras iniciales se inspeccionaron en memoria. Los términos de Binance Vision contemplan investigación académica no comercial y establecen condiciones de atribución y redistribución. [Términos de Binance Vision, §§ 3 y 4](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md#3-non-commercial-license-grant)

SHA-256 observados para repetir la inspección de los ZIP de octubre de 2026:

- `BTCUSDT`: `be8a089a8c5902915ed13abdf7a5ce78f7cc4c4b8e0ed0c0b489f7bcf6eb08e8`
- `ETHUSDT`: `93d89721f5f0d5ab9dae2fac65dd15ed93e95784eea33530e512a82f0086ad46`

### Dataset aprobado y verificado para la sección 4.3

Benjamín aprobó usar **BTCUSDT de Binance Vision Spot**, condicionado a verificar el período completo. El **9 de diciembre de 2026**, una inspección en Python 3.12 comprobó los 12 archivos mensuales del **01/11/2025 al 31/10/2026**, ambos inclusive. Los archivos contienen **365 velas de un día UTC**, con cero fechas duplicadas y cero días faltantes. Los precios OHLC son coherentes y los cierres, volúmenes y montos negociados son finitos. Se verificó el SHA-256 publicado para cada ZIP y se volvió a comprobar su integridad después de guardarlos.

El CSV de cada ZIP tiene 12 campos. Para el escenario se conservarán la fecha de apertura de la vela en UTC, los precios OHLC y el monto negociado en USDT y el volumen en BTC. La validación incluye las velas completas y conserva la cadencia observada de un día calendario. [Esquema oficial de Binance Vision](https://github.com/binance/binance-public-data#klines)

Los ZIP originales y el manifiesto `SHA256SUMS` están en `data/binance-vision/btcusdt-1d-2025-11_2026-10/`, una carpeta de datos local excluida de Git. La tabla permite reconstruir la copia y detectar revisiones del proveedor. Identidad SHA-256 del manifiesto local: `f0e8756324deeaa63bfe86a7b3dd170a12027b50d15302c72c110608fef91508`.

| ZIP original | Velas | SHA-256 verificado |
| --- | ---: | --- |
| [BTCUSDT-1d-2025-11.zip](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-2025-11.zip) | 30 | `9eded1225f9e3f3d4f127fad46111eb403553c1125cf6d11995e69d91d037290` |
| [BTCUSDT-1d-2025-12.zip](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-2025-12.zip) | 31 | `b12a106198f3be3ba5916195f75c1c6d34d8e5302ab77b8fd7c4b1b58b6144f4` |
| [BTCUSDT-1d-2026-01.zip](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-2026-01.zip) | 31 | `b7775ddec3ddd3edafc6ad5abcc94d6ab8b8f063a0911d8a3f3daae6a8bbad2e` |
| [BTCUSDT-1d-2026-02.zip](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-2026-02.zip) | 28 | `f8806308002477a1a28d6cc55ec9ea7bd91bfd4b44c04500d9fc4aec50fd9464` |
| [BTCUSDT-1d-2026-03.zip](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-2026-03.zip) | 31 | `b81fb1942f9653564f355e3bd62dc06e0552d1c64bc966f7dce5a9c1f8780c47` |
| [BTCUSDT-1d-2026-04.zip](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-2026-04.zip) | 30 | `1f7da05da9f9a8f30945bde41872ca649c61d6e6e324e916f4c3cbafa0a9276a` |
| [BTCUSDT-1d-2026-05.zip](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-2026-05.zip) | 31 | `978936e8f1f80b570248f8d4478d6fe08d94b98bc1c7d372feb27573ff466cde` |
| [BTCUSDT-1d-2026-06.zip](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-2026-06.zip) | 30 | `7020d4d850a875b93f0b0fa6df4a4c36ab615273e2ab03f9e896852330dad77e` |
| [BTCUSDT-1d-2026-07.zip](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-2026-07.zip) | 31 | `74ddc3e39aae9445b9f9dae00d53fe2ce6ff503ee469417e207a8f5970bad11a` |
| [BTCUSDT-1d-2026-08.zip](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-2026-08.zip) | 31 | `fd8374a811ac7d3f4144d9c857c4f10796402c178316a25ed0c2f0ca6e16a8c1` |
| [BTCUSDT-1d-2026-09.zip](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-2026-09.zip) | 30 | `4944279ced64d3b1822c7c535043f2bbf41bc97d9000b8d857753352c1949769` |
| [BTCUSDT-1d-2026-10.zip](https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-2026-10.zip) | 31 | `be8a089a8c5902915ed13abdf7a5ce78f7cc4c4b8e0ed0c0b489f7bcf6eb08e8` |

### Verificación del protocolo y condiciones de cierre de T01

- En un **ejemplo sintético didáctico**, se comprobó con Python 3.12 el historial `[2, 4, 6, 8, 10, 12]` y dos observaciones de prueba `[14, 16]`. Naive predijo `[12, 12]` y obtuvo MAE `3` y RMSE `√10`. AR(1), ajustado únicamente con el historial, predijo `[14, 16]` y obtuvo MAE y RMSE `0`. Este ejemplo verifica el cálculo esperado y servirá como caso de referencia para T05, T06 y T08.
- **Partición verificada.** El historial de entrenamiento contiene 358 observaciones hasta el 24/10/2026 inclusive. La prueba contiene siete observaciones del 25 al 31/10/2026. Con `p = 1`, el entrenamiento permite construir 357 pares de rezago y objetivo. Se comprobó variación en el rezago. La inspección de T01 verificó datos y partición. El ajuste y la evaluación sobre datos reales corresponden a etapas posteriores.
- **Costo aprobado.** Registrar tiempos de ajuste o preparación e inferencia por separado, cuando corresponda, y el pico de memoria residente en RAM del proceso aislado. La herramienta, el sistema operativo y las unidades de medición se documentarán al implementar y ejecutar el experimento, en T08 y T12. El criterio corresponde al informe §§ 2.7 y 6.5.
- **Repetición aprobada.** Conservar los ZIP y sus SHA-256, el código y entorno usados, el corte, las fechas, los parámetros, las predicciones, las métricas y los tiempos. Para repetir en el mismo entorno se exige coincidencia exacta de fechas y una diferencia absoluta de hasta `0,000001 USDT` en cada pronóstico, MAE y RMSE. El criterio corresponde al informe §§ 2.8 y 4.6 y se comprobará en T13.
- La inspección del entorno confirmó la presencia de Streamlit, pandas y NumPy, y la ausencia de scikit-learn y openpyxl en `.venv`. Las dependencias que requieran T03 y T06 se evaluarán cuando se definan sus implementaciones.

**Cierre de T01.** Benjamín aprobó el protocolo sujeto a verificar el año completo de BTCUSDT. Los 12 archivos cumplieron los criterios acordados, por lo que se cerró T01 y se retiró de la lista de pendientes. Se conservan los acuerdos, los SHA-256 y la redacción para que Felipe pueda incorporarlos al informe.

## 5. Ingesta y calidad de datos — T03

El 9 de diciembre de 2026 se añadieron la lectura tabular y la validación temporal como funciones Python independientes de Streamlit. El uso de lectores convencionales permite tratar formatos distintos como tablas y mostrar diagnósticos consistentes. La decisión corresponde a OE4 y a la etapa 3 del anteproyecto § 7. En el informe, § 4.3 documenta los criterios de datos, § 5.3 el módulo de ingesta, y §§ 2.2 y 2.8 la cronología y la trazabilidad.

| Cambio | Motivo y comportamiento verificado |
| --- | --- |
| [`fuentes/lectura.py`](src/laboratorio/fuentes/lectura.py) | Lee CSV y TXT con `pandas.read_csv`, y XLSX con `pandas.read_excel` y el motor `openpyxl`. Recibe opciones explícitas de separador, decimal, codificación, hoja y columnas para archivos sin encabezado. Conserva los bytes de entrada y registra su SHA-256. Rechaza estructuras ilegibles y encabezados ambiguos. [Lectura CSV](https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html) · [Lectura Excel](https://pandas.pydata.org/docs/reference/api/pandas.read_excel.html) |
| [`fuentes/validacion.py`](src/laboratorio/fuentes/validacion.py) | Usa las conversiones de fechas y números de pandas. Devuelve una copia cronológica en UTC si la fecha y el objetivo son válidos. El diagnóstico indica fechas o valores inválidos, duplicados, huecos y fechas ajenas al calendario cuando se proporciona uno. Los ejemplos se limitan a cinco por incidencia. Los datos originales siguen disponibles para auditar las incidencias. [Conversión temporal](https://pandas.pydata.org/docs/reference/api/pandas.to_datetime.html) |
| [`pyproject.toml`](pyproject.toml) y [`uv.lock`](uv.lock) | Se declaró `pandas` como dependencia directa y se incorporó `openpyxl` 3.1.5 para XLSX. `uv` verificó las 37 dependencias instaladas y la vigencia del lock. |
| [`tests/test_fuentes.py`](tests/test_fuentes.py) y [`README.md`](README.md) | Se añadieron 13 pruebas con `unittest` sobre formatos equivalentes, fechas nativas de Excel, archivos inválidos, encabezados ambiguos, hashes, calendario y zonas horarias. El README incluye un ejemplo de uso y el comando para repetir las pruebas. |

**Evidencia.** En Python 3.12 pasaron las 13 pruebas con `python -W error -m unittest discover -s tests -v`. Con datos reales se comprobó la identidad de los 12 ZIP contra el manifiesto de T01 y que el lector registrara el SHA-256 de cada CSV. La conversión de microsegundos a UTC recuperó las 365 fechas diarias esperadas, con cero incidencias. Las comprobaciones en este corte se hicieron en Windows.

**Cierre de T03.** Benjamín aprobó el incremento después de revisar el resultado de las 13 pruebas y la comprobación con BTCUSDT. Se retiró T03 de la lista de pendientes y se conservó la evidencia para el informe. La partición y las transformaciones de entrenamiento corresponden a T05. La carga de archivos y el reporte de calidad en Streamlit corresponden a T07.

## 6. Contrato y catálogo de modelos — T04

El 9 de diciembre de 2026, Benjamín eligió **JSON** para los manifiestos de `configuraciones/modelos/` porque ya conoce ese formato y puede mantener los archivos directamente. Se evaluó TOML, que figuraba en el README inicial. JSON coincide con el ejemplo versionado y tipado de la guía de implementación, T04, p. 9, y puede leerse con la biblioteca estándar de Python. Se actualizaron [README.md](README.md) y [AGENTS.md](AGENTS.md) para reflejar la decisión. [Módulo `json` de Python](https://docs.python.org/3.12/library/json.html)

El anteproyecto § 5.2, OE3, exige contratos para integrar modelos y configuraciones. El informe § 2.8 exige configuraciones explícitas para la trazabilidad, y §§ 5.4 y 5.5 prevén documentar adaptadores e hiperparámetros. Estos apartados dejan abierto el formato. La decisión técnica se puede documentar en § 5.5 con esta redacción:

> El laboratorio usará manifiestos JSON versionados para identificar y parametrizar cada modelo. El catálogo validará el contenido del archivo y lo asociará con un adaptador registrado en Python. Los requisitos de ajuste y la compatibilidad con variables exógenas se consultarán en el adaptador. De este modo, la configuración editable y las capacidades implementadas se mantienen coherentes.

Benjamín aprobó el esquema reducido y el contrato común. El catálogo obtiene las capacidades del adaptador para que exista una sola declaración de lo que cada implementación admite. Esta adaptación a la propuesta de la guía conserva la separación entre configuración y lógica de pronóstico y respalda los contratos de integración del OE3 y del informe § 5.4.

| Cambio | Motivo y comportamiento |
| --- | --- |
| [`contrato.py`](src/laboratorio/modelos/contrato.py) | Define las interfaces `predict` y `fit` para los modelos que lo requieren. El contexto y, cuando corresponda, las exógenas deben estar disponibles al corte. El pronóstico devuelve una serie indexada por las fechas del horizonte. [Protocolos de Python](https://docs.python.org/3.12/library/typing.html#typing.Protocol) |
| [`manifiesto.py`](src/laboratorio/modelos/manifiesto.py) | Lee el esquema JSON 1 y valida campos, tipos, límites, opciones y valores iniciales. La misma validación puede usarse desde la interfaz y el motor. |
| [`catalogo.py`](src/laboratorio/modelos/catalogo.py) y [manifiestos iniciales](configuraciones/modelos/) | Relee la carpeta al solicitar el catálogo y vincula cada `adapter_id` con una clase de un registro explícito. Devuelve diagnósticos por archivo y señala adaptadores sin registrar o con dependencias ausentes. Naive declara su identificación y AR incluye `rezagos = 1` como valor inicial acordado en T01. |
| [`tests/test_modelos.py`](tests/test_modelos.py) y [`README.md`](README.md) | Las pruebas cubren altas y bajas, orden, aislamiento de JSON inválidos y duplicados, tipos y límites, dependencias ausentes y pronósticos fechados con un adaptador de prueba. El README muestra cómo consultar el catálogo desde Python. |

**Evidencia.** En Python 3.12 pasaron los 10 casos de T04 y las 13 pruebas previas con `python -W error -m unittest discover -s tests -v`. La carga de la carpeta real reconoció los dos manifiestos y validó sus valores iniciales. Al verificar T04, los dos modelos figuraban pendientes de registro. T06 incorporó ambos adaptadores y T07 conectará el catálogo con los controles de Streamlit.

**Cierre de T04.** Tras presentar las pruebas del catálogo y del contrato, Benjamín indicó avanzar con T05. Se registró el cierre de T04 y se conservó la evidencia del incremento. Se mantuvieron las dependencias del proyecto.

## 7. Partición temporal y rezagos — T05

El 9 de diciembre de 2026 se implementó el protocolo de corte único aprobado en T01. El anteproyecto § 7, etapa 3, establece la preparación sin fuga de información. El informe § 2.2 explica la separación cronológica y el tratamiento de los valores futuros, el § 2.3 describe los rezagos y el § 4.5 fija el escenario experimental. La preparación se incorporó a `fuentes/` para que pueda usarse desde el motor y desde pruebas independientes de Streamlit. [Evaluación temporal de pronósticos, Hyndman y Athanasopoulos](https://otexts.com/fpp3/toolbox.html)

| Cambio | Motivo y comportamiento verificado |
| --- | --- |
| [`particionar_serie`](src/laboratorio/fuentes/preparacion.py) | Divide una tabla validada en historial y observaciones de prueba. El corte explícito incluye la observación de esa fecha en el historial y toma las siguientes `H` para prueba. Sin corte explícito, usa las últimas `H` observaciones. Rechaza horizontes insuficientes, cortes ausentes, fechas duplicadas o desordenadas y objetivos inválidos. |
| [`ParticionTemporal`](src/laboratorio/fuentes/preparacion.py) | Expone por separado el historial, las fechas del horizonte y los valores reales reservados para evaluación. Las columnas de contexto elegidas se limitan a la partición histórica. La primera comparación usa únicamente `close`. |
| [`construir_rezagos`](src/laboratorio/fuentes/preparacion.py) | Usa `Series.shift` sobre el entrenamiento. Para cada objetivo en el instante `t` crea entradas de los instantes anteriores. Conserva la alineación de fechas y aparta las primeras `p` posiciones, donde aún no existe un historial completo para los rezagos. [Documentación de pandas](https://pandas.pydata.org/docs/reference/api/pandas.Series.shift.html) |
| [`tests/test_preparacion.py`](tests/test_preparacion.py) y [`README.md`](README.md) | Las pruebas verifican la partición, el orden de las fechas, el rechazo de entradas inválidas, la correspondencia de los rezagos con sus objetivos y la ausencia de cambios en el ajuste al reemplazar datos de prueba. El README muestra el uso con el corte acordado. |

**Evidencia.** Pasaron las 31 pruebas del repositorio con `python -W error -m unittest discover -s tests -v`, incluidas ocho de T05. En BTCUSDT, los 12 ZIP verificados produjeron 358 velas de entrenamiento hasta el 24/10/2026 UTC, siete velas de prueba del 25 al 31/10/2026 y 357 pares de ajuste para AR(1). Al alterar los cierres de prueba, la partición de entrenamiento y sus pares permanecieron idénticos. En el ejemplo sintético, una regresión auxiliar mantuvo los mismos coeficientes y el pronóstico `[14, 16]` al cambiar la prueba. Estas comprobaciones verifican la preparación de datos y el aislamiento del historial. Se mantuvieron las dependencias instaladas.

**Cierre de T05.** Se registró la aprobación del corte y los rezagos verificados al pasar a T06. Se retiró T05 de la lista de pendientes y se conservó la evidencia de la partición y del aislamiento de los datos de prueba.

## 8. Modelos de referencia — T06

Se implementaron los dos modelos acordados en T01 y se incluyeron en el registro explícito del catálogo. El incremento corresponde al OE4 y a la etapa 3 del anteproyecto § 7. En el informe se relaciona con la justificación de las líneas base (§ 2.3), la selección de modelos (§ 4.4) y el módulo de adaptadores (§ 5.4).

| Cambio | Motivo y comportamiento |
| --- | --- |
| [`referencia.py`](src/laboratorio/modelos/referencia.py) | Naive repite el último cierre del contexto histórico. La autorregresión ajusta por mínimos cuadrados con intercepto usando los pares de entrenamiento. La ventana de inferencia se inicia con los últimos `p` cierres y se actualiza con cada predicción. Con `p` rezagos se exigen al menos `2p + 1` observaciones de entrenamiento para formar `p + 1` pares. [Métodos de referencia](https://otexts.com/fpp3/toolbox.html#some-simple-forecasting-methods) · [Modelos autorregresivos](https://otexts.com/fpp3/arima.html#autoregressive-models) |
| [`registro.py`](src/laboratorio/modelos/registro.py) y [`catalogo.py`](src/laboratorio/modelos/catalogo.py) | El catálogo usa por defecto el registro del proyecto, que vincula los IDs de los manifiestos con las clases Naive y autorregresión lineal. Una instancia nueva recibe el contexto histórico y las fechas del horizonte. La capacidad `fit_required` distingue la repetición del último valor del ajuste lineal. |
| [`pyproject.toml`](pyproject.toml) y [`uv.lock`](uv.lock) | La guía de T06 ejemplifica el ajuste con `LinearRegression`. El adaptador usa `numpy.linalg.lstsq` para resolver el mismo problema de mínimos cuadrados con NumPy, que ya estaba fijada en la versión 2.5.5. Se declaró como dependencia directa y el lock conservó los 37 paquetes resueltos. [Mínimos cuadrados en NumPy](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html) |
| [`tests/test_referencias.py`](tests/test_referencias.py) y [`README.md`](README.md) | Las pruebas cubren ejemplos manuales, múltiples rezagos, series constantes, parámetros inválidos, horizonte y pronósticos finitos. El README muestra cómo instanciar y ejecutar los adaptadores desde Python. |

**Evidencia.** Pasaron las 40 pruebas con `python -W error -m unittest discover -s tests -v`, incluidas nueve de T06. En un ejemplo manual, Naive devolvió `[6, 6]` a partir de `[2, 4, 6]`. AR(1) continuó la serie `[2, 4, 6, 8, 10, 12]` con `[14, 16]`. Con BTCUSDT, el catálogo permitió ejecutar ambos modelos sobre las 358 velas históricas y obtener siete valores finitos en las fechas exactas del 25 al 31/10/2026 UTC. Al alterar solo los cierres de prueba, los dos pronósticos permanecieron idénticos. Esta comprobación se limita a la integración y al aislamiento temporal de los adaptadores. Las métricas comparativas corresponden a T08 y la experimentación formal a T12.

**Cierre de T06.** Se actualizó el estado tras confirmar la implementación de los adaptadores y repetir las 40 pruebas del repositorio. T06 se retiró de la lista de pendientes. La validación manual de la interfaz queda en PM01, tras integrar el flujo de datos y configuración de T07.

## 9. Registro operativo y orden de trabajo

El archivo [AGENTS.md](AGENTS.md) se incorporó en `aa91643` y se actualizó localmente a partir del contexto técnico, la guía de implementación y los acuerdos posteriores. Identifica las tareas T01–T16, sus dependencias y criterios, y las decisiones D01–D09. La lista conserva las tareas parciales y retira las verificadas después de su aprobación. Este mecanismo vincula los cambios, las pruebas y las decisiones con el desarrollo iterativo del anteproyecto § 7 y la trazabilidad descrita en el informe § 2.8.

El 9 de diciembre de 2026 se acordó actualizar este registro con cada cambio o funcionalidad. Cada entrada indicará fecha, tarea, alcance, motivo, alineación con el anteproyecto y el informe, verificaciones y pendientes. La regla quedó incorporada en `AGENTS.md` para aplicarla al cerrar cada incremento.

También se acordó vincular cada opción propuesta con una sección, objetivo o hito de los documentos académicos antes de decidir qué integrar. Si la documentación deja un punto abierto, se propone la opción convencional más sencilla con una referencia académica u oficial y se indica dónde documentarla en el informe. Los cambios de compromisos del proyecto se justifican y revisan antes de su implementación. Esta regla mantiene la coherencia con el anteproyecto §§ 5 y 7 y con la documentación explícita del método prevista en el informe § 2.8.

Se actualizó `AGENTS.md` para expresar las responsabilidades de desarrollo y documentación por rol. Las decisiones rutinarias y reversibles se resuelven con las convenciones del repositorio. La revisión previa se reserva para cambios de arquitectura, contratos públicos, alcance o metodología y para decisiones que afecten resultados o compromisos académicos. Esta redacción permite avanzar en incrementos pequeños y mantener la evidencia y la trazabilidad de las decisiones relevantes.

| Pendiente | Decisión o evidencia necesaria |
| --- | --- |
| Experimentos y entrega | Completar implementación, pruebas y evidencia. El hito H5 del anteproyecto menciona CLI o scripts. La base actual se ejecuta con Streamlit desde terminal y el alcance de una interfaz adicional de comandos queda por acordar. La integración de agentes es posterior. |

### PM01 — Prueba manual de Streamlit

Se añadió una tarea complementaria para probar la página una vez que T07 habilite el flujo de datos y configuración. La persona a cargo del desarrollo manejará la aplicación y el asistente indicará qué resultado comprobar en cada paso. El propósito es detectar errores de interacción cuando todavía puedan corregirse en un incremento pequeño. La evidencia apoya el OE5 del anteproyecto y la validación funcional prevista en el informe § 6.6. Las fechas y tareas del plan original se mantienen.

| Acción en la página | Resultado esperado |
| --- | --- |
| Abrir el laboratorio y navegar por las pantallas disponibles. | Cada sección carga y muestra sus controles sin errores visibles. |
| Cargar un archivo válido y seleccionar la fecha y el objetivo. | La página muestra la vista previa, reconoce las columnas seleccionadas y presenta el rango temporal correcto. |
| Cargar un archivo con una fecha duplicada o un objetivo inválido. | La página explica la incidencia y bloquea el uso del archivo en la configuración experimental. |
| Seleccionar Naive y luego AR(1). Intentar guardar un valor de rezagos fuera del rango válido. | Naive aparece sin parámetros ajustables. AR muestra `rezagos = 1` como valor inicial y el control o la validación impide guardar un valor inválido. |
| Cambiar el archivo, el objetivo o el horizonte después de configurar un modelo. | La página invalida las selecciones incompatibles o desactualizadas. El ajuste de un modelo requiere una acción explícita. |

Para cada caso se registrarán el archivo de prueba, los pasos, lo esperado y lo observado. Si aparece un fallo, se conservará el mensaje visible o una captura que ayude a reproducirlo, y se volverá a probar el caso tras corregirlo. T11 conserva la comprobación de punta a punta con ejecución, resultados, historial y repetición.

**Prueba manual del 10/12/2026 — PASS para el CSV válido.** Se cargó `serie-prueba.csv` con los campos `fecha` y `close` y un horizonte de siete observaciones. La captura mostró diez observaciones diarias en UTC, tres de entrenamiento, corte el 03/01/2026 y siete de prueba del 04/01 al 10/01, con su tramo sombreado. El rol de desarrollo confirmó el funcionamiento del flujo.

**Prueba del 10/12/2026 — PASS para la fecha duplicada.** La captura de `serie-prueba-fecha-duplicada.csv` muestra un caso el 02/01/2026 UTC, las dos filas en la vista previa y el aviso de corregir las incidencias antes de continuar. El botón queda fuera del encuadre. AppTest verificó que **Preparar experimento** se deshabilita y que se invalida una configuración anterior al sustituir el CSV válido por este archivo.

**Prueba manual del 10/12/2026 — PASS para el mínimo de entrenamiento de AR.** Con `serie-prueba.csv` y tres observaciones de entrenamiento, el rol de desarrollo confirmó que **Preparar experimento** se deshabilita al elegir dos rezagos y se habilita al volver a uno.

**Cierre de PM01, 11/12/2026.** Se aprobó cerrar la tarea con las comprobaciones manuales registradas arriba y las comprobaciones automatizadas de integración de T11.

## 10. Referencias y estado en Git

- `Anteproyecto_BC_FM.pdf`, §§ 5–8 y 10. Fuente de objetivos, alcance, metodología, recursos e hitos.
- `INFORME FINAL (Creando).pdf`, §§ 1.3–1.6, 2.2–2.3, 2.7–2.8 y capítulos 4–7. Borrador académico. Las secciones de metodología, arquitectura y resultados citadas en este registro incluyen apartados previstos en el índice, que se completarán con la evidencia del proyecto.
- `Contexto_Tecnico_IA_Tesis.pdf` y `Guia_Implementacion_Laboratorio_IA.pdf`. Fuentes de planificación y criterios de aceptación T01–T16.
- `be002ac` inicializó el proyecto, `aa91643` agregó `AGENTS.md` y `db225f3` incorporó `app/inicio.py`. Al iniciar esta verificación de T01, la rama local `main` y su referencia de seguimiento `origin/main` apuntaban a `8122180`, y el registro ya estaba versionado desde `f296427`. Las actualizaciones de T01 de esta revisión están en el árbol de trabajo local.

## 11. Panel de trabajo en Streamlit — T07

El 10 de diciembre de 2026 se eligió **Panel de trabajo** para D07, entre las propuestas revisadas antes de implementar. La página **Laboratorio** reúne a la izquierda los controles de configuración y muestra a la derecha la serie, la zona de prueba y el diagnóstico del archivo. Esta distribución toma como referencia la organización de variables y modelos de Econometric Modeler. En el proyecto permite contrastar el efecto de cada selección en la partición y en las comprobaciones. Se implementó con la navegación, los controles y el tema de Streamlit. [MathWorks, organización de Econometric Modeler](https://www.mathworks.com/help/econ/operate-on-variables-in-econometric-modeler.html)

| Cambio | Motivo y relación con los documentos |
| --- | --- |
| [`app/inicio.py`](app/inicio.py), [`app/panel.py`](app/panel.py) y [tema de Streamlit](.streamlit/config.toml). Carga de CSV, TXT y XLSX, formato, vista previa y selección de fecha y objetivo. | Presenta los pasos de ingesta y preparación en una sola página. Apoya los OE3 y OE4 del anteproyecto § 5.2 y la integración incremental del § 7. Se documenta en los apartados previstos de ingesta e interfaz del informe §§ 5.3 y 5.5 y responde a la guía de implementación, p. 12. |
| [`fuentes/lectura.py`](src/laboratorio/fuentes/lectura.py), [`fuentes/validacion.py`](src/laboratorio/fuentes/validacion.py) y [`fuentes/binance.py`](src/laboratorio/fuentes/binance.py). Selección de hoja, diagnóstico de fecha y objetivo y fuente local de BTCUSDT. | Reutiliza el procesamiento de T03. El acceso directo a los 12 ZIP permite reproducir la configuración acordada sin pasos de conversión manual. Se comprueba el manifiesto de SHA-256 y cada ZIP antes de concatenar los CSV en memoria. El identificador de la tabla de trabajo es el SHA-256 de los bytes concatenados. Esta distinción permite trazar tanto los originales como el contenido leído. Respalda el anteproyecto § 6.1 y el informe §§ 4.2, 4.3 y 5.3. Para un archivo genérico se informa la frecuencia observada y que se carece de un calendario de referencia. |
| Ventana UTC, corte inclusivo y tramo de prueba al visualizar `particionar_serie`. | Hace visible qué observaciones quedan en cada parte según el protocolo temporal de T01 y T05. Se aplica el anteproyecto § 7 y el informe §§ 2.2 y 4.5. El horizonte inicial es siete si hay datos suficientes y el corte inicial es el último compatible con ese horizonte. |
| Controles tipados desde el catálogo JSON y validación compartida del historial mínimo de AR(p) en [`modelos/referencia.py`](src/laboratorio/modelos/referencia.py). | Reutiliza el contrato de T04 y las restricciones de T06. Un catálogo nuevo se lee al interactuar con la página o pulsar **Actualizar catálogo**. Las entradas históricas adicionales se ofrecen cuando la selección incluye un modelo compatible. Naive y AR(p) trabajan con el historial del objetivo. Esto corresponde al OE3 del anteproyecto y al informe §§ 4.4 y 5.4. |
| [`evaluacion/configuracion.py`](src/laboratorio/evaluacion/configuracion.py) y confirmación explícita con **Preparar experimento**. | Deja registrada en la sesión la identidad de los datos, las opciones de lectura, la ventana y los modelos con sus parámetros efectivos. Un cambio en esa selección invalida la confirmación. El formulario prepara la solicitud para el motor de T08. Esto aporta a la trazabilidad prevista en el informe §§ 2.8 y 5.6. |

**Verificación automatizada — PASS.** `python -m unittest discover -s tests -q` ejecutó 48 pruebas en Windows con Python 3.12.10 y Streamlit 1.68.0. Los ocho casos de [`test_panel.py`](tests/test_panel.py) prueban CSV, TXT, XLSX, incidencias, navegación al panel, cambios de datos o configuración, catálogo, historial mínimo de AR y confirmación sin invocar ajuste ni predicción. Con la fuente original, se verificaron 365 observaciones diarias, 358 para entrenamiento, 7 para prueba y corte al 24/10/2026 UTC con AR(1).

**Verificación en navegador — PASS.** El servidor local respondió HTTP 200. En Chrome se recorrieron **Inicio**, **Laboratorio** y **Entorno**, y se volvió a **Inicio**. Con BTCUSDT se verificó que se renderizaran la serie, la línea de corte y el sombreado de prueba. También se confirmó el experimento desde el formulario.

**Ajuste de interfaz del 10/12/2026.** Los selectores de fecha y objetivo de [`app/panel.py`](app/panel.py) muestran etiquetas con mayúscula inicial, como **Fecha** y **Close**. El gráfico usa la misma etiqueta del objetivo. La configuración guarda los encabezados originales y los selectores los conservan cuando dos columnas producirían la misma etiqueta. El ajuste apoya la interfaz prevista en el OE4 del anteproyecto y el informe § 5.5. Pasaron 49 pruebas con `python -m unittest discover -s tests -q`, incluida la comprobación de que `close` y `Close` se pueden elegir por separado.

**Etiqueta de Autorregresión lineal del 10/12/2026.** El control muestra **Rezagos** para seguir el formato de los demás controles. El manifiesto y la configuración conservan la clave `rezagos`. El ajuste corresponde a la presentación de parámetros del OE4 y del informe § 5.5. AppTest verificó la etiqueta y que el valor inicial sigue siendo uno. Pasaron las 49 pruebas con `python -m unittest discover -s tests -q`.

**Detección de separadores del 10/12/2026.** Durante PM01 se observó que cambiar a un separador que el archivo no utilizaba dejaba una sola columna y que el panel elegía el valor inicial por la extensión. Ahora **Automático** es el valor inicial para CSV y TXT. [`fuentes/lectura.py`](src/laboratorio/fuentes/lectura.py) comprueba hasta 30 registros con el lector estándar `csv` y elige coma, punto y coma, tabulador o barra vertical cuando uno solo produce varias columnas consistentes. Ante una ambigüedad, el panel solicita la selección manual. La configuración registra el separador efectivo junto con la codificación y el decimal. El ajuste apoya la ingesta del OE4 y los apartados §§ 4.3, 5.3 y 5.5 del informe.

**Verificación de separadores — PASS.** `python -m unittest discover -s tests -q` ejecutó 53 pruebas. Se verificaron los cuatro delimitadores en el panel, el texto entre comillas con saltos de línea, la ambigüedad de la muestra y la recuperación desde una selección manual incorrecta.

**Detección al adjuntar archivos del 10/12/2026.** Para reducir la configuración inicial, el panel usa [`fuentes/inferencia.py`](src/laboratorio/fuentes/inferencia.py) junto con los lectores existentes. Propone una codificación, separador, decimal y encabezado para archivos delimitados, y la primera hoja con datos temporales en XLSX. Cuando una primera fila contiene una fecha y una medición, se conserva como dato y se proponen nombres editables para las columnas. El panel reconoce formatos de fecha habituales y propone un objetivo por su nombre o cuando hay una sola columna numérica candidata. Si las fechas admiten más de un orden o hay varias variables candidatas, la persona elige. Los valores efectivos siguen disponibles en la configuración confirmada. Esto apoya la ingesta y la usabilidad previstas en OE4 y en el informe §§ 4.3, 5.3 y 5.5.

**Verificación de la carga — PASS.** `python -m unittest discover -s tests -q` ejecutó 56 pruebas. Se verificaron un CSV de Windows con coma decimal y encabezados sin nombres convencionales, un TXT UTF-16 sin encabezado, la elección de la hoja con datos y la confirmación manual del objetivo ante varias columnas numéricas. El `ImportError` reportado en PM01 ocurrió en un servidor iniciado antes de que se añadiera `detectar_separador`. Una instancia nueva importó el lector y ejecutó la página **Laboratorio** sin excepciones. El README incluye el procedimiento de reinicio.

**Cierre de T07.** El 10/12/2026 el rol de desarrollo ratificó mantener el Panel de trabajo actual y avanzar al motor de evaluación. Se retiró T07 de la lista de pendientes con su diseño, criterios y pruebas registrados. La tarea complementaria [PM01](#pm01--prueba-manual-de-streamlit) conserva sus casos y evidencias.

## 12. Motor de experimentos y métricas — T08

El 10 de diciembre de 2026 se conectó la configuración confirmada en T07 con la evaluación de Naive y autorregresión lineal. La guía de implementación, p. 13, especifica un servicio de corte único, salidas fechadas, estados por modelo y tiempos separados. El anteproyecto § 7 prevé incorporar la evaluación después de la partición y los adaptadores. El informe §§ 2.2 y 2.7 fundamenta la separación temporal y las métricas en la escala original. El protocolo y el motor se documentan en §§ 4.5, 5.6 y 6.4. [Hyndman y Athanasopoulos, evaluación de pronósticos puntuales](https://otexts.com/fpp3/toolbox.html#evaluating-point-forecast-accuracy)

| Cambio | Motivo |
| --- | --- |
| [`evaluacion/motor.py`](src/laboratorio/evaluacion/motor.py) verifica el SHA-256, las opciones de lectura y los manifiestos, y construye una sola partición por ejecución. | Los modelos reciben copias del historial autorizado y el mismo horizonte fechado. Las observaciones de prueba se usan al calcular las métricas. La configuración efectiva conserva los parámetros validados. |
| [`evaluacion/metricas.py`](src/laboratorio/evaluacion/metricas.py) calcula MAE y RMSE sobre series finitas con fechas idénticas. | Evita comparar horizontes distintos y mantiene las métricas en la unidad original. Se rechazan índices desordenados, pronósticos incompletos y valores inválidos. |
| El motor devuelve `success`, `failed` o `skipped`, con métricas para las ejecuciones válidas y un motivo para las restantes. | Mantiene disponibles las comparaciones válidas cuando otro adaptador falla. `perf_counter` mide la preparación de los datos y los tiempos de preparación, ajuste e inferencia por modelo. El resultado identifica el sistema, la arquitectura, el procesador y la ejecución en CPU. |
| [`app/panel.py`](app/panel.py) habilita **Ejecutar comparación** después de **Preparar experimento** y muestra una tabla con los estados y las métricas. | La acción separada evita entrenamientos involuntarios. Al cambiar los datos o la configuración, se retira la comparación anterior de la sesión. T09 incorporará el registro persistente y T10 la vista de resultados, el historial y la exportación. |

**Verificación automatizada — PASS.** `python -m unittest discover -s tests -q` ejecutó 65 pruebas con Python 3.12.10. El fixture de la guía, reales `[3, 5]` y pronósticos `[2, 7]`, produjo MAE `1,5` y RMSE `1,58113883`. Con la serie sintética de T01, Naive produjo MAE `3` y RMSE `√10`, y AR(1) pronosticó los valores esperados con una diferencia dentro de la precisión numérica. Cambiar solo las observaciones de prueba alteró las métricas y conservó los pronósticos. Se comprobó el aislamiento de fallos y la invalidación al cambiar el horizonte en Streamlit.

**Comprobación funcional con BTCUSDT — PASS.** Desde el panel se evaluaron 358 observaciones de entrenamiento y siete de prueba, con corte el 24/10/2026 UTC. Los dos modelos produjeron valores finitos en las fechas exactas del 25 al 31/10/2026. En el servidor local también se verificó el recorrido desde **Preparar experimento** hasta la aparición de **Comparación de modelos**. Las siguientes cifras verifican el funcionamiento del motor en el escenario de T01. La ejecución formal y la medición del pico de RAM del proceso aislado corresponden a T12.

| Modelo | MAE (USDT) | RMSE (USDT) |
| --- | ---: | ---: |
| Naive | 1667,20285714 | 2171,10115633 |
| AR(1) | 1340,87535114 | 1578,34399048 |

**Cierre de T08.** El 10/12/2026 el rol de desarrollo compartió el resultado obtenido en Streamlit con BTCUSDT. El corte, el horizonte, los estados y las cuatro métricas coincidieron con la corrida funcional documentada. Se confirmó que los errores corresponden a diferencias respecto de los cierres observados y se autorizó continuar con T09. Se retiró T08 de las tareas pendientes.

## 13. Registro local y repetición — T09

**D06, acuerdo del 10/12/2026.** Se eligió el registro local en JSON y CSV con referencia a los originales, frente a la copia local de archivos adjuntos y la evaluación de MLflow. Cada ejecución queda en `data/ejecuciones/<run_id>/`, fuera de Git. BTCUSDT se reconstruye desde los doce ZIP verificados de T01. Para otros archivos, el registro conserva el nombre y el SHA-256, y la persona vuelve a adjuntar el original para repetir la corrida. Los artefactos de resultado sí conservan los valores observados del tramo de prueba. Las carpetas se conservan para la revisión y su gestión es local.

La guía de implementación, p. 14, exige conservar configuración, datos recuperables, entorno, resultados y un vínculo entre la corrida original y su repetición. El anteproyecto § 7, fases de **Evaluación y Registro** y **Pruebas de Reproducibilidad**, respalda la recuperación desde los artefactos guardados. El informe § 2.8, pp. 16–17 de la numeración impresa, distingue la repetición con el mismo entorno de la reconstrucción independiente y requiere documentar el código, los datos y las dependencias.

| Implementación | Motivo |
| --- | --- |
| [`registro.py`](src/laboratorio/evaluacion/registro.py) crea un directorio con UUID y publica `manifest.json` primero como `incomplete` y después como `complete`. | El estado y los hashes SHA-256 permiten detectar una escritura parcial o un artefacto alterado. La reserva exclusiva de carpetas preserva las corridas previas, incluso si se repite un identificador. |
| [`serializacion.py`](src/laboratorio/evaluacion/serializacion.py) guarda `config.json`, `predictions.csv` y los datos que consume `results.json`. | Conserva corte, horizonte, lector y parámetros efectivos, con valores observados y pronosticados fechados. Las métricas, los tiempos y los motivos de fallo se recuperan junto con el resultado. Se documentan el protocolo de corte único, la escala original y la ausencia de semilla en las referencias deterministas. |
| [`trazabilidad.py`](src/laboratorio/evaluacion/trazabilidad.py) registra Python, dependencias instaladas, hardware, commit, estado de Git y huella de los archivos de código en `environment.json`. | Permite informar diferencias entre entornos. Un commit con cambios locales identifica la base del código. Para la evidencia formal se requiere versionar el estado efectivo utilizado. |
| `repetir_ejecucion` comprueba los artefactos, recupera el original, valida su hash y llama al motor de T08. | La repetición guarda un `run_id` nuevo y registra `parent_run_id` y los cambios de entorno. Los registros anteriores permanecen disponibles para comparar las corridas. |
| Streamlit guarda el resultado al ejecutar la comparación y muestra el identificador bajo la tabla. | La captura queda ligada a la acción explícita de ejecución. El historial y la acción de repetir desde la interfaz corresponden a T10. |

**Verificación — PASS.** `python -m unittest discover -s tests -q` ejecutó 72 pruebas. Los casos nuevos ejercitan recuperación íntegra, colisión de ID, escritura interrumpida, artefactos alterados o ausentes, esquema incompatible, estado parcial por modelo, relectura del archivo original y cambios de entorno. La integración de Streamlit verificó que la acción de ejecutar crea el manifiesto y que cambiar el horizonte quita el ID de la vista sin eliminar su carpeta.

**Comprobación con BTCUSDT — PASS.** En una carpeta temporal se registró y repitió el caso de corte del 24/10/2026 UTC. El hijo recuperó los originales de T01, volvió a generar siete predicciones por modelo con las mismas fechas, valores y métricas y conservó el manifiesto del padre íntegro. El registro formal del experimento sigue previsto en T12 y la comprobación formal de reproducibilidad, en T13.

**Cierre de T09.** La ejecución de BTCUSDT obtenida en el panel quedó guardada fuera de Git y se recuperó desde una sesión nueva. El rol de desarrollo revisó la consulta de la corrida y continuó con T10. Se retiró T09 de las tareas pendientes.

## 14. Historial, repetición y exportación — T10

El 10/12/2026 se añadió la pestaña **Historial** a la página **Laboratorio** para consultar las corridas guardadas. El [registro local](src/laboratorio/evaluacion/registro.py) enumera las ejecuciones por fecha y estado. El [panel](app/panel.py) recupera la ejecución seleccionada y muestra la configuración temporal, los valores observados y pronosticados, las métricas, los tiempos y los estados por modelo. El gráfico usa únicamente las series fechadas que se guardaron durante la comparación. La pestaña **Experimento** conserva el flujo aprobado en D07.

La consulta visual responde a T10 de la guía, p. 15, al prototipo de evaluación del OE4 y a la trazabilidad del informe § 2.8. Se verificó que la consulta desde una sesión nueva muestra la corrida BTCUSDT ya guardada con siete fechas y ambos modelos, usando los artefactos registrados.

En el historial se incorporó **Repetir ejecución** con confirmación explícita. Se usa el motor de T08 y la verificación de originales de T09. La nueva corrida se abre al terminar y muestra su identificador de origen y las diferencias de entorno detectadas. Las descargas de [`exportacion.py`](src/laboratorio/evaluacion/exportacion.py) entregan dos CSV con el ID de ejecución. Uno conserva los valores observados y pronosticados por fecha y el otro, las métricas, los tiempos y el estado de cada modelo. Las unidades se incluyen cuando se conocen para la fuente. El texto interpretable como fórmula se protege al generar la descarga y los valores numéricos se conservan. Los botones usan la descarga directa de Streamlit sin volver a ejecutar el experimento. [Streamlit, botón de descarga](https://docs.streamlit.io/develop/api-reference/widgets/st.download_button) · [OWASP, tratamiento de campos CSV](https://community.owasp.org/attacks/CSV_Injection)

**Verificación — PASS.** `python -m unittest discover -s tests -q` ejecutó 75 pruebas locales. Se verificaron el historial, la exportación de valores y estados, la protección de campos de texto, el rechazo de un archivo con hash distinto y la repetición con el original correcto. En una carpeta temporal, la repetición de BTCUSDT desde el panel produjo los mismos pronósticos y métricas, con el manifiesto original íntegro. Las descargas de la instancia activa entregaron 14 filas de pronósticos y dos de métricas para la corrida guardada y conservaron sus artefactos originales.

**Cierre de T10, 11/12/2026.** Se marcó como completada tras la verificación del recorrido integrado en T11. La presentación vigente de los CSV dentro del historial se documenta en la sección 16.

## 15. Seguimiento con MLflow y pilotos de modelación

**Acuerdos D04, D05 y D06 del 10/12/2026.** Se aprobó publicar ejecuciones guardadas en MLflow y probar suavizamiento exponencial con Darts y DeepAR con GluonTS. Se aprobó un perfil separado para DeepAR y que el motor entregue el horizonte al ajustar los adaptadores que lo declaren. Naive y AR(1) siguen siendo las referencias acordadas para T01 y la matriz formal se decide en T12.

**Alineación académica.** El anteproyecto § 8.3, p. 9 del PDF, incluye MLflow como recurso de trazabilidad. El esquema del capítulo 3, p. 10 del PDF, presenta Darts y GluonTS en § 3.1 y MLflow en § 3.2. El borrador del informe presenta las tres herramientas en el planteamiento del problema como antecedentes del flujo integrado. La guía, pp. 3 y 14, deja la elección de registro en D06 y permite JSON/CSV para el prototipo inicial. Ese acuerdo explica el recorrido implementado en T09–T10. La ampliación agrega evidencia para el OE4 y el OE5 del anteproyecto. En el informe corresponde documentar las bibliotecas en §§ 3.1–3.2, los adaptadores en § 5.4 y los dos perfiles de dependencias en § 6.1.

| Cambio | Motivo |
| --- | --- |
| [Seguimiento con MLflow](src/laboratorio/evaluacion/seguimiento_mlflow.py) y acción en el [historial](app/panel.py) | La publicación explícita envía parámetros, métricas y tiempos a una base SQLite local bajo `data/mlflow/`. El identificador permite relacionarla con la corrida del laboratorio y reutilizar una publicación completada. El registro JSON/CSV conserva los pronósticos y la información necesaria para repetir el experimento. |
| [Suavizamiento exponencial](src/laboratorio/modelos/darts.py) y [manifiesto Darts](configuraciones/modelos/suavizamiento_darts.json) | Permite ensayar una biblioteca estadística usando el mismo catálogo, corte, horizonte y fechas de evaluación. El parámetro Tendencia habilita la variante de Holt. |
| [DeepAR](src/laboratorio/modelos/deepar.py), [manifiesto GluonTS](configuraciones/modelos/deepar_gluonts.json) y ampliación del [contrato](src/laboratorio/modelos/contrato.py) | El ajuste de DeepAR necesita conocer el horizonte. El motor lo entrega solo a los adaptadores que lo solicitan. GluonTS usa el historial disponible al corte, permite ajustar neuronas, épocas y semilla, y entrega su mediana para calcular MAE y RMSE. |
| [Dependencias opcionales](pyproject.toml), [perfil DeepAR](entornos/deepar/pyproject.toml) y [trazabilidad](src/laboratorio/evaluacion/trazabilidad.py) | Darts y MLflow se pueden habilitar en el entorno habitual. GluonTS 0.17.0 requiere pandas anterior a 3. El perfil separado fija pandas 2.3.3 y PyTorch 2.15.0, mientras el entorno habitual mantiene pandas 3.1.2. La huella de código incluye los archivos de dependencias de ambos entornos. |

**Verificación funcional en Windows — PASS.** Las 75 pruebas locales pasaron en el entorno habitual y en el perfil DeepAR. Los dos archivos de versiones pasaron `uv lock --check --offline`. En Streamlit AppTest se compararon los cuatro modelos con las 358 observaciones de entrenamiento y las siete fechas de prueba de BTCUSDT T01. Con DeepAR se usó una época, 16 neuronas y semilla 42 para comprobar la ejecución en CPU. El historial guardó y repitió la corrida con las mismas fechas, pronósticos y métricas. Dos publicaciones de la misma corrida dejaron un solo registro completado en MLflow con las métricas de los cuatro modelos.

**Entorno y alcance de la comprobación.** La primera carga de PyTorch en este PC falló por una DLL de Visual C++. Se instaló el redistribuible x64 de Microsoft con autorización y se repitió la prueba. GluonTS y Lightning emitieron avisos de dependencias durante el ajuste. La comprobación usa un único escenario y una configuración de prueba. La matriz experimental formal sigue pendiente de T12.

## 16. Gráficos y CSV en el historial

**T10 y D07, ajuste del 10/12/2026.** El [panel del laboratorio](app/panel.py) reúne el gráfico de observaciones y pronósticos, las barras de MAE y RMSE y los tiempos por modelo en la vista **Gráficos**. En **Pronósticos CSV** y **Métricas CSV** se consulta en tabla el contenido que generaban los botones de descarga. Las tres vistas están disponibles en el historial de la ejecución seleccionada. Se retiraron los dos botones de descarga y se conservaron las funciones que generan esos CSV desde Python.

La consulta directa facilita revisar una corrida guardada en el prototipo del OE4 y en el flujo T10 de la guía, p. 15. Los gráficos y las tablas usan los valores del registro local y la consulta se puede abrir en otra sesión, como requiere la trazabilidad descrita en el informe § 2.8.

**Verificación — PASS.** Pasaron 75 pruebas con `python -m unittest discover -s tests -q` en el entorno habitual y 15 del panel con el perfil DeepAR. AppTest comprobó que las tres vistas consultan la corrida guardada sin volver a ejecutar el motor y que los dos botones de descarga desaparecieron. En la corrida local `dda59154` abrió los tres gráficos, 14 filas de pronósticos y dos filas de métricas. Streamlit respondió a la comprobación de salud local.

## 17. Enlace a MLflow y gráficos con escala fija

**T10 y D07, ajuste del 10/12/2026.** El [historial](app/panel.py) muestra **Abrir en MLflow** junto a la ejecución publicada. El [seguimiento](src/laboratorio/evaluacion/seguimiento_mlflow.py) usa la etiqueta del identificador local para recuperar la corrida en MLflow y enlazar a su detalle, incluso al volver a abrir el historial. Esto facilita revisar la trazabilidad registrada en D06 y el seguimiento de experimentos previsto en el anteproyecto § 8.3.

El gráfico de observaciones y pronósticos usa ejes con escala fija. Las barras de errores y tiempos usan especificaciones de Vega-Lite sin asociaciones interactivas a las escalas. Así, la rueda del ratón permite recorrer el historial y los gráficos mantienen su encuadre.

**Verificación — PASS.** Pasaron las 75 pruebas locales. AppTest comprobó el enlace de la corrida `dda59154`, la aparición del enlace al publicar una corrida de prueba y su consulta al abrir otra sesión. Se comprobó que los tres gráficos carecen de parámetros de zoom y que el visor local recupera el ID correcto de MLflow.

**Documentación del 10/12/2026.** La documentación incorporada ese día describió la llamada desde Streamlit a la API de Python de MLflow, la base SQLite compartida con el visor y la etiqueta que vincula los dos identificadores de corrida. Se contrastó la explicación con el módulo de seguimiento y con el comando de arranque del visor. La descripción documenta el acuerdo D06 y el recurso de trazabilidad previsto en el anteproyecto § 8.3.

## 18. Incorporación de TimesFM 2.5

**Factibilidad D05 y D08, 10/12/2026.** El anteproyecto § 6 condiciona la integración de TimesFM a hardware, licencia, dependencias y datos compatibles. El borrador del informe §§ 1.6 y 2.5 describe TimesFM y su procesamiento por parches. La guía, p. 11, pide registrar las condiciones antes de descargar los pesos. Se eligió TimesFM 2.5 de Google Research con 200 millones de parámetros y el paquete `timesfm[torch]==2.0.2`. El checkpoint `google/timesfm-2.5-200m-pytorch`, revisión `1d952420fba87f3c6dee4f240de0f1a0fbc790e3`, tiene licencia Apache 2.0 y pesa 925 181 104 bytes. [Checkpoint oficial](https://huggingface.co/google/timesfm-2.5-200m-pytorch/tree/1d952420fba87f3c6dee4f240de0f1a0fbc790e3) · [Paquete oficial](https://pypi.org/project/timesfm/2.0.2/)

La prueba prevista utiliza el perfil existente de Python 3.12 y PyTorch 2.15 en CPU, con 12 procesadores lógicos, 15,8 GiB de RAM física y espacio libre suficiente para el checkpoint. La entrada será la serie objetivo numérica de frecuencia regular hasta el corte. La ventana máxima inicial es de 512 observaciones y el horizonte lo fija el experimento. Para BTCUSDT T01 se usarán las 358 observaciones disponibles y se pronosticarán siete cierres. El SDK admite hasta 16 384 pasos de contexto y horizonte combinados, incluyendo el relleno a múltiplos de 32 y 128. El presupuesto inicial comprende una descarga del checkpoint y una verificación funcional en CPU. [Contrato del modelo](https://github.com/google-research/timesfm/blob/v2.0.2/src/timesfm/timesfm_2p5/timesfm_2p5_torch.py)

**Implementación.** Se añadió el [manifiesto JSON](configuraciones/modelos/timesfm_2_5.json), un [adaptador de inferencia](src/laboratorio/modelos/timesfm.py) y la dependencia fija en el [perfil de CPU existente](entornos/deepar/pyproject.toml). Los pesos autorizados se guardaron bajo `data/modelos/timesfm-2.5/`, fuera de Git. El adaptador comprueba su SHA-256 y ejecuta el pronóstico puntual en CPU. El tiempo de inferencia incluye verificación, carga y pronóstico. El catálogo, el corte, las métricas, el registro y la repetición usan el recorrido habitual.

**Verificación funcional — PASS.** Se confirmó el SHA-256 oficial, se resolvió el archivo de versiones del perfil y pasaron las 75 pruebas locales. En Streamlit AppTest, TimesFM 2.5, Naive y AR(1) usaron el corte del 24/10/2026 UTC, con 358 observaciones de historial y siete fechas de prueba. TimesFM produjo siete valores finitos y el historial reprodujo exactamente los pronósticos y métricas de los tres modelos. En esa prueba, TimesFM obtuvo MAE de 1617,35 USDT y RMSE de 2078,37 USDT. La inferencia, incluida la carga, tomó 3,00 segundos en este equipo. La matriz formal y la comprobación del posible solapamiento con el preentrenamiento se revisarán en T12.

## 19. Importación de configuraciones de modelos

**Extensión de T04 y D04, 10/12/2026.** El [importador](src/laboratorio/modelos/importacion.py) convierte configuraciones en TXT delimitado, CSV y XLSX al esquema JSON de modelos. Cada archivo identifica un modelo y un adaptador registrado. Los tipos se validan con el contrato de T04 y se completan los parámetros omitidos cuando existe el manifiesto base del adaptador. La importación rechaza identificadores duplicados y publica el JSON completo en la carpeta del catálogo. En el [panel](app/panel.py) se añadió **Importar modelo** antes de la configuración del experimento para que la carga esté disponible desde el inicio.

La entrada tabular facilita la parametrización prevista en el anteproyecto, OE2 y §§ 6.1 y 7. Se preserva el manifiesto JSON versionado definido en el acuerdo D04 y en la guía, T04, p. 9. La conversión y los parámetros se pueden describir en el informe, §§ 5.4–5.5. [Importación desde el panel](README.md#ejecutar-un-experimento)

**Verificación — PASS.** Pasaron 79 pruebas locales en cada entorno con `python -m unittest discover -s tests -q`. Se comprobó la conversión de los tres formatos, la conservación de los tipos, el rechazo de identificadores duplicados y de adaptadores desconocidos, y la lectura de los JSON generados. AppTest importó un CSV antes de cargar la serie y luego ejecutó la variante de autorregresión con los dos rezagos declarados en el archivo.

## 20. Alta manual y adaptadores propios

**Extensión de T04 y D04, 11/12/2026.** El menú **Agregar modelo** ofrece **Importar archivo** e **Ingresar manualmente**. En el formulario se selecciona un tipo de modelo y aparecen únicamente los parámetros de su manifiesto, con controles según tipo, valores iniciales y límites. El nombre y el identificador distinguen la nueva configuración en el catálogo. Al guardar se valida el manifiesto y se genera el JSON correspondiente. El mismo mecanismo sirve para modelos incorporados y adaptadores locales. [Panel del laboratorio](app/panel.py) · [Guardado de configuraciones](src/laboratorio/modelos/importacion.py)

La importación tabular reutiliza un adaptador disponible. Los ZIP permiten incorporar un algoritmo propio mediante un manifiesto JSON y una clase Python que cumple el contrato de pronóstico. El laboratorio solicita autorización explícita antes de activar el código en el entorno de Streamlit. Conserva cada paquete localmente y registra la identidad de su código, manifiesto y checkpoint, cuando corresponda, como parte de la trazabilidad de las corridas. Los modelos con pesos preentrenados muestran el checkpoint asociado en el formulario. Los paquetes pueden incluir su checkpoint en el ZIP. [Instalación de paquetes](src/laboratorio/modelos/paquetes.py) · [Catálogo](src/laboratorio/modelos/catalogo.py) · [Instrucciones de uso](README.md#ejecutar-un-experimento)

El formulario aporta a la parametrización prevista por el anteproyecto, OE2 y §§ 6.1 y 7. La incorporación de lógica propia aplica los contratos de OE3 y la extensibilidad del prototipo de OE4. El diseño se puede describir en el informe, §§ 5.4–5.6, al tratar la interfaz unificada, la configuración y la trazabilidad. El contrato de evaluación mantiene el corte temporal y el mismo formato de pronóstico para los modelos incorporados de ambas maneras.

**Verificación — PASS.** Pasaron 80 pruebas en el entorno base y en el perfil DeepAR. AppTest comprobó que el ZIP requiere autorización, que el formulario cambia entre Autorregresión lineal, Naive y un adaptador propio, y que la variante creada manualmente se ejecuta con el parámetro guardado. Una comprobación adicional verificó que el catálogo detecta modificaciones en los pesos empaquetados mediante SHA-256.

## 21. Descubrimiento de modelos de Darts

**Extensión aprobada de D04, 11/12/2026.** El ingreso manual incorpora **Biblioteca Darts** como origen. El panel busca clases publicadas por la biblioteca instalada y genera el formulario al seleccionar una. Lee los argumentos del constructor para distinguir los valores iniciales, campos obligatorios, tipos y opciones que se pueden representar. Un adaptador compartido convierte el historial regular al formato de Darts, ajusta el modelo y valida que las fechas pronosticadas coincidan con las del experimento. El alta por TXT, CSV, XLSX, JSON o ZIP presenta los parámetros antes de publicar el modelo. En paquetes ZIP, la vista previa lee el manifiesto y la activación del código requiere autorización. [Descubrimiento y ejecución](src/laboratorio/modelos/darts.py) · [Panel](app/panel.py)

Los JSON de esquema 2 identifican la clase y la versión de la biblioteca y conservan los parámetros efectivos en el catálogo y en el historial. Los manifiestos de esquema 1 siguen siendo compatibles. El alcance inicial comprende modelos de Darts entrenables con una serie objetivo regular y adaptadores propios. La integración de otros proveedores de modelos requiere su propio mecanismo de descubrimiento y ejecución. [Manifiestos](src/laboratorio/modelos/manifiesto.py) · [Instrucciones de uso](README.md#ejecutar-un-experimento)

La integración aplica el contrato extensible de OE3 del anteproyecto y la parametrización de OE2. En el informe corresponde a §§ 5.4–5.6, sobre adaptadores, configuración y trazabilidad. Theta y Random Forest se usan para verificar la extensibilidad del laboratorio. Su incorporación a la matriz experimental se revisa en T12.

**Verificación — PASS.** En el perfil DeepAR pasaron las 81 pruebas. En el entorno base pasaron 80 y se omitió la prueba que requiere Darts. AppTest agregó Theta y Random Forest con el catálogo de prueba vacío, validó que cada formulario muestra sus propios parámetros, exigió los rezagos de Random Forest, completó una referencia JSON al mismo modelo y ejecutó ambos algoritmos sobre las mismas fechas. El historial devolvió la configuración efectiva. También se verificó el ajuste de parámetros antes de importar un CSV y antes de autorizar un ZIP propio.

**Prioridad acordada, D04 y D09, 11/12/2026.** El descubrimiento de más modelos de GluonTS, la carga directa desde Hugging Face y los ajustes adicionales de alta pasan a una ampliación posterior a la entrega T16. La ruta principal continúa con la validación, los experimentos controlados y la reproducibilidad.

## 22. Validación funcional e integración — T11

**11/12/2026 · Verificación técnica aprobada por las pruebas.** Se ejecutó `python -X utf8 -m unittest discover -s tests -q` en Windows con Python 3.12. En el perfil DeepAR pasaron las 81 pruebas. En el entorno base pasaron 80 y se omitió la comprobación que requiere Darts. La suite cubre la lectura de CSV, TXT y XLSX, el catálogo, el aislamiento temporal, MAE y RMSE, la persistencia y la reacción del panel a cambios de datos y configuración.

Se amplió la [prueba del panel con BTCUSDT](tests/test_panel.py) para recorrer el escenario aprobado de T01 desde **Laboratorio**. Se usaron los originales verificados, 358 observaciones de entrenamiento y siete fechas de prueba después del cierre del 24/10/2026 UTC. Naive y AR(1) se evaluaron correctamente. Una sesión nueva recuperó tres gráficos, 14 filas de pronósticos y las métricas de ambos modelos. **Repetir ejecución** creó una corrida enlazada a la original, con igualdad exacta de pronósticos, fechas y métricas. El manifiesto de la ejecución original conservó los mismos bytes. Las corridas se guardaron en una carpeta temporal y la prueba aisló el seguimiento de MLflow de la base habitual.

La comprobación aporta al OE5 y a la validación funcional prevista en el informe § 6.6. Confirma la integración de T10 con el motor y el registro local. El 11/12/2026 se marcaron T10, T11 y PM01 como completadas. La evidencia manual de PM01 se conserva en su sección.

### Preparación de T12

La matriz inicial reutiliza lo aprobado en T01. Incluye Naive y AR(1) con el objetivo `close` de BTCUSDT, un corte único y siete pasos. Se reportan MAE y RMSE en USDT, los tiempos por etapa y el pico de RAM del proceso aislado.

**Decisión D01 y D09, 11/12/2026.** Se incorpora una tarea posterior a T16 para pronosticar desde la última observación disponible. El flujo actual continúa según T01 para medir los errores con observaciones históricas comparables.

## 23. Experimento controlado — T12

**11/12/2026.** Se ejecutó una comparación de Naive y AR(1) en el entorno base de Python 3.12.10 sobre Windows AMD64 y CPU. Se verificaron los 12 ZIP originales de BTCUSDT contra sus SHA-256, se usó el objetivo `close` y se respetó el corte del 24/10/2026 UTC. El historial de entrenamiento tuvo 358 observaciones y la prueba incluyó los siete cierres del 25 al 31/10/2026. El presupuesto de esta ejecución comprendió una comparación en un proceso dedicado con las dependencias locales. Los demás modelos se mantuvieron fuera de esta primera matriz de referencia.

| Modelo | MAE (USDT) | RMSE (USDT) | Preparación del modelo (ms) | Ajuste (ms) | Inferencia (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Naive | 1667,2029 | 2171,1012 | 0,537 | — | 0,595 |
| AR(1) | 1340,8754 | 1578,3440 | 0,582 | 0,800 | 0,449 |

La preparación común del motor tomó 4,479 ms. La lectura y la ejecución sumaron 51,538 ms en esta corrida. El pico de memoria residente fue de 95 318 016 bytes (90,90 MiB) para **todo el proceso**, incluidos el intérprete y las bibliotecas cargadas. Se consultó `PeakWorkingSetSize` al terminar la evaluación y antes de persistir sus resultados. [Microsoft Learn, PROCESS_MEMORY_COUNTERS](https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-process_memory_counters)

**Evidencia — PASS.** La ejecución `adbd9e99e44546d5ae5cbd813c160101` se guardó en `data/ejecuciones/` y se volvió a leer para comprobar su configuración, fechas, predicciones y métricas. Ambos modelos finalizaron correctamente. La evidencia de tiempo y RAM y el parche de los cambios de código se guardaron en `data/t12/adbd9e99e44546d5ae5cbd813c160101/`. La corrida usó el commit base `66eb40219af82e54e661128e9acf26b738076e9f` con los cambios locales identificados por el SHA-256 de código `7bfb491916118a43cbb56b81d72cbf8c4fbc00b564beb79b69ed39f55dc28dd1`.

La evidencia corresponde a OE5 y OE6 y puede utilizarse en el informe, §§ 6.4–6.5. AR(1) obtuvo errores menores que Naive para el corte evaluado. La comparación comprende una serie, un origen y siete observaciones de prueba.

## 24. Reproducibilidad — T13

**11/12/2026 · PASS.** Se inició un proceso nuevo con Python 3.12.10 y se recuperó la corrida original `adbd9e99e44546d5ae5cbd813c160101` desde sus artefactos guardados. El registro verificó los hashes de los artefactos, la huella del código y los originales de BTCUSDT. La repetición se guardó con el ID `e1c84e9ee74e4ac188e69aec350a1397` y referencia explícita a su ejecución de origen.

Los dos modelos conservaron las mismas fechas de pronóstico. La diferencia absoluta máxima fue **0 USDT** para los pronósticos, MAE y RMSE de cada modelo, dentro de la tolerancia de **0,000001 USDT** acordada en T01. La configuración coincidió, el registro no detectó cambios de entorno y el manifiesto original conservó los mismos bytes. Se verificó también el SHA-256 del parche guardado junto con la evidencia de T12.

La comprobación y los valores por modelo están en `data/t13/e1c84e9ee74e4ac188e69aec350a1397/verificacion.json`. La corrida original y su repetición se pueden consultar en **Laboratorio → Historial**. Esta evidencia corresponde a OE5 y a los criterios de trazabilidad y reproducción del informe §§ 2.8 y 4.6.

## 25. Ampliación de T12 con TimesFM 2.5

**11/12/2026 · D05 y D08.** Se incorporó **TimesFM 2.5 200M** como tercer modelo en una comparación de BTCUSDT. Se ejecutaron TimesFM, Naive y AR(1) en el mismo proceso de Windows en CPU, con el perfil `entornos/deepar`, Python 3.12.10, `timesfm` 2.0.2, PyTorch 2.15.0 y pandas 2.3.3. La ejecución heredó la configuración de referencia de T12 y utilizó los mismos originales, el corte del 24/10/2026 UTC, 358 cierres históricos y los siete cierres del 25 al 31/10/2026. TimesFM usó la ventana configurada de 512 observaciones como máximo, por lo que recibió los 358 cierres disponibles. Su checkpoint local se verificó por SHA-256. [Checkpoint oficial](https://huggingface.co/google/timesfm-2.5-200m-pytorch/blob/1d952420fba87f3c6dee4f240de0f1a0fbc790e3/model.safetensors)

| Modelo | MAE (USDT) | RMSE (USDT) | Ajuste (ms) | Inferencia (ms) |
| --- | ---: | ---: | ---: | ---: |
| Naive | 1667,2029 | 2171,1012 | — | 0,570 |
| AR(1) | 1340,8754 | 1578,3440 | 0,663 | 0,345 |
| TimesFM 2.5 | 1617,3542 | 2078,3655 | — | 3959,697 |

Los tres modelos terminaron correctamente. TimesFM obtuvo errores menores que Naive y mayores que AR(1) en este corte. Su tiempo de inferencia incluye la verificación y carga del checkpoint. La lectura y ejecución sumaron 4,023 s y el pico de RAM fue de 2027,27 MiB para el proceso completo. La corrida conserva el objetivo de OE5 y OE6 y aporta a los resultados y costos de las secciones 6.4 y 6.5 del informe.

**Control temporal del preentrenamiento.** El historial público del archivo exacto de pesos sitúa su última actualización en octubre de 2025. Las velas de T01 empiezan el 01/11/2025. Por lo tanto, el checkpoint publicado precede a todas las observaciones del escenario, incluidas las fechas de evaluación. [Historial del archivo de pesos](https://huggingface.co/google/timesfm-2.5-200m-pytorch/commits/1d952420fba87f3c6dee4f240de0f1a0fbc790e3/model.safetensors)

**Evidencia — PASS.** La corrida formal `f0104a10429041bc94eb0287cb86e14f` está disponible en **Laboratorio → Historial**. Los datos, tiempos, versiones, hashes y pico de RAM se guardaron en `data/t12/f0104a10429041bc94eb0287cb86e14f/`. Al leer el registro se comprobaron las fechas UTC y los valores numéricos. Una corrida preliminar, `a764eebb2513441e913298c175d1151a`, permanece en el historial. Su comprobación de lectura se detuvo al exigir la misma precisión interna de fechas de pandas en memoria y al recuperar el CSV. La verificación de la corrida formal comparó las fechas completas en UTC y los valores registrados.

**Repetición de T13 — PASS.** Un proceso nuevo recuperó la corrida formal, volvió a verificar los originales y el checkpoint y creó `fa16ce182b0b4685ab75795f3219c47f`. Para los tres modelos, las fechas coincidieron y la diferencia máxima de pronósticos, MAE y RMSE fue de 0 USDT con una tolerancia acordada de 0,000001 USDT. No se detectaron cambios de entorno y el manifiesto de la corrida original quedó íntegro. La verificación se conserva en `data/t13/fa16ce182b0b4685ab75795f3219c47f/verificacion.json`.

## 26. Factibilidad de Kronos — K01

**11/12/2026 · D05 y D08.** El anteproyecto § 6 y el informe §§ 1.4, 1.6 y 6.3 ubican Kronos entre los modelos condicionados a factibilidad. Se añadió K01 al plan para que la comprobación y la posible integración tengan un criterio de cierre verificable, conforme al OE4 y OE5.

La variante inicial propuesta es **Kronos-mini** con **Kronos-Tokenizer-2k**. Ambos publican pesos en Safetensors bajo MIT y suman aproximadamente 32 MB. El predictor admite CPU y requiere apertura, máximo, mínimo y cierre como entradas históricas. Volumen y monto son opcionales. Se confirmó que las 358 velas de entrenamiento de BTCUSDT contienen los seis campos con valores finitos y precios coherentes. El artículo de Kronos sitúa el fin del preentrenamiento en junio de 2024, antes del período de T01. [Predictor de Kronos](https://github.com/shiyu-coder/Kronos#getting-started-making-forecasts) · [Kronos-mini](https://huggingface.co/NeoQuasar/Kronos-mini/tree/main) · [Tokenizador](https://huggingface.co/NeoQuasar/Kronos-Tokenizer-2k/tree/main) · [Artículo de Kronos, apéndice D](https://arxiv.org/html/2508.02739v1)

La prueba puede usar las revisiones `7fdcc628d87f325ccdbcae0a372622ca7e6813aa` de Kronos-mini y `b22fb9cb30a2de2f77e8b617169cd756ba964a08` del tokenizador. Ambas contienen su configuración y sus pesos y se publicaron en julio de 2025. [Revisión del modelo](https://huggingface.co/NeoQuasar/Kronos-mini/commit/7fdcc628d87f325ccdbcae0a372622ca7e6813aa) · [Revisión del tokenizador](https://huggingface.co/NeoQuasar/Kronos-Tokenizer-2k/commit/b22fb9cb30a2de2f77e8b617169cd756ba964a08)

La prueba queda condicionada a la autorización de descarga y de un entorno aislado. El entorno actual carece de `einops` y varias versiones difieren de las declaradas por el repositorio de Kronos. K01 deberá fijar las revisiones y huellas del modelo y el tokenizador, probar la inferencia y su repetición en CPU, y registrar la semilla y los parámetros de muestreo. Si se amplía T12, Kronos se evaluará sobre las mismas fechas de `close` y se explicitará que recibe más variables históricas que los modelos univariados. [Dependencias del repositorio de Kronos](https://raw.githubusercontent.com/shiyu-coder/Kronos/master/requirements.txt)

## 27. Resultados individuales y porcentaje de acierto

**11/12/2026 · D06 y D07.** Se incorporó la pestaña **Resultados** al laboratorio. Abre una corrida guardada por ID y muestra un solo modelo por selección. El gráfico presenta su pronóstico y los valores observados. La tabla muestra los errores y aciertos por fecha. Los botones de navegación llevan a la misma ejecución desde **Experimento** y en ambos sentidos con **Historial**. [Panel de trabajo](app/panel.py) · [Navegación de pestañas de Streamlit](https://docs.streamlit.io/develop/api-reference/layout/st.tabs)

El acierto es la proporción de fechas cuyo error absoluto cabe en la tolerancia relativa seleccionada. El margen se calcula sobre la magnitud de la observación. Cuando la observación es cero se exige coincidencia exacta. La tolerancia inicial de 1 % se eligió para la prueba en vivo y se puede editar. El guardado conserva la tolerancia y el conteo por modelo y por ID en un archivo independiente dentro de la ejecución. Los pronósticos y MAE y RMSE se recuperan del registro original. [Cálculo](src/laboratorio/evaluacion/metricas.py) · [Registro local](src/laboratorio/evaluacion/registro.py)

El desglose por fecha permite inspeccionar el comportamiento de un modelo y documentar la tolerancia aplicada. Se vincula con los OE4 y OE5 del anteproyecto y con el apartado 5.6 del informe, sobre evaluación, trazabilidad y visualización. El porcentaje de acierto es un indicador de exploración en el laboratorio. En T12 se conserva el criterio aprobado de MAE y RMSE.

**Verificación — PASS.** En el perfil DeepAR pasaron las 83 pruebas. En el entorno base pasaron 82 y se omitió la prueba que requiere Darts. AppTest comprobó el enlace por ID, el cambio de modelo, la tolerancia editable, su recuperación en una sesión nueva y la integridad del manifiesto original. Se dejaron guardadas las fichas iniciales al 1 % de las dos corridas formales de T12. En la corrida `f0104a10429041bc94eb0287cb86e14f`, la ficha de TimesFM mostró cuatro aciertos de siete fechas (57,1 %).

## 28. Diagnóstico del entrenamiento de DeepAR

**11/12/2026 · D03 y D05.** El motor pasó al adaptador únicamente el historial hasta cada corte. Se verificó que DeepAR ajusta un modelo nuevo en CPU, con 10 lotes por época, y usa la mediana de las trayectorias como pronóstico puntual. GluonTS seleccionó el checkpoint por pérdida de entrenamiento en las pruebas. Los resultados se evaluaron por separado en ventanas cronológicas. En la configuración diaria instalada, los rezagos automáticos de GluonTS llegan a 1.093 días, por encima del historial disponible. [Adaptador de DeepAR](src/laboratorio/modelos/deepar.py) · [Estimador DeepAR de GluonTS](https://ts.gluon.ai/stable/api/gluonts/gluonts.torch.model.deepar.estimator.html)

Se usaron cortes del 10 y 17/10/2026 UTC, con horizontes de siete días. Las ventanas de validación abarcaron del 11 al 24/10/2026 y anteceden a las fechas de prueba formal de T01. Se mantuvieron 16 neuronas, semilla 42 y un hilo de PyTorch en CPU. La primera prueba cambió únicamente el número de épocas. La segunda fijó 30 épocas y usó rezagos de uno a siete días mediante una sustitución temporal del estimador en el diagnóstico.

| Configuración | MAE medio (USDT) | RMSE medio de las ventanas (USDT) | Aciertos al 1 % |
| --- | ---: | ---: | ---: |
| DeepAR, 3 épocas, rezagos automáticos | 22.792,64 | 24.418,57 | 0 de 14 |
| DeepAR, 15 épocas, rezagos automáticos | 1.890,78 | 2.125,44 | 3 de 14 |
| DeepAR, 30 épocas, rezagos automáticos | 1.589,44 | 1.783,79 | 2 de 14 |
| DeepAR, 30 épocas, rezagos de 1 a 7 | 1.527,35 | 1.696,14 | 4 de 14 |
| Naive | 943,85 | 1.148,53 | 8 de 14 |

**Diagnóstico — PASS.** Aumentar las épocas redujo considerablemente el MAE en las dos ventanas. La configuración con rezagos cortos tuvo el menor MAE medio entre las variantes de DeepAR y Naive obtuvo el menor MAE en ambas ventanas. Para una evaluación posterior se propone fijar la configuración candidata antes de usar el corte formal. El manifiesto, el adaptador y las corridas formales se conservaron.

La evidencia incluye fechas, parámetros, métricas y huellas del código y datos en `data/diagnosticos/deepar-20261211T221250963005Z/diagnostico.json` y `data/diagnosticos/deepar-rezagos-20261211T221332966816Z/diagnostico.json`. El procedimiento corresponde a la validación temporal del OE2 y OE5 y se puede documentar en el informe, §§ 4.5 y 6.4.

## 29. Ajuste automático de DeepAR desde Streamlit

**11/12/2026 · D03 y D05.** DeepAR activa el ajuste automático al seleccionarlo en **Experimento**. Evalúa las cuatro configuraciones del diagnóstico, con 3, 15 y 30 épocas y los rezagos de GluonTS, además de 30 épocas con rezagos de 1 a 7 observaciones. Usa hasta dos ventanas consecutivas del tamaño del horizonte, dentro del historial y antes de la prueba final. Selecciona por MAE medio y vuelve a entrenar con todo el historial disponible al corte. Mantiene las neuronas y la semilla del manifiesto. El control permite volver al ingreso manual. [Panel de Streamlit](app/panel.py) · [Adaptador de DeepAR](src/laboratorio/modelos/deepar.py)

La configuración de la ejecución registra el modo de ajuste. El resultado registra las épocas, los rezagos, el MAE de validación y las fechas de las ventanas usadas. El tiempo de ajuste incluye la búsqueda y el entrenamiento final. Historial y Resultados muestran los parámetros seleccionados. Las ejecuciones anteriores se leen con el modo manual original. En los experimentos de la tesis conservan sus métricas almacenadas. El criterio cronológico del anteproyecto, OE2 y OE5, y del informe §§ 4.5 y 5.5 se aplica a la selección de parámetros. [Motor](src/laboratorio/evaluacion/motor.py) · [Registro](src/laboratorio/evaluacion/registro.py)

**Verificación — PASS.** Pasaron 84 pruebas en el perfil DeepAR. En el entorno base pasaron 83 y se omitió la prueba que requiere Darts. La prueba del ajuste verificó que cada entrenamiento interno termina antes de su ventana de validación y que el ajuste final recupera el historial completo. En AppTest, la corrida `71642a95f01d4235afd7bda79f0e3e3e` de BTCUSDT eligió 30 épocas y rezagos de 1 a 7 mediante las dos ventanas anteriores al corte del 24/10/2026. El MAE de validación fue de 1528,38 USDT. En la semana de prueba, obtuvo un MAE de 2245,08 USDT y dos aciertos de siete con tolerancia del 1 %. El ajuste tomó 42,46 s en CPU. Se comprobó el resultado guardado y la lectura de una corrida previa con tres épocas.

## 30. Investigación sobre forecasting y entrenamiento

**12/12/2026 · Revisión documental para OE1, OE2, OE3 y OE5.** Se documentó el recorrido real desde el panel hasta el ajuste, la inferencia y la evaluación de cada modelo. La revisión relaciona preprocesamiento, validación temporal, búsqueda de hiperparámetros, reproducibilidad y prevención de fuga con el protocolo vigente. Aporta a la metodología, la arquitectura y la interpretación de resultados del informe, §§ 4.5, 5.3–5.6 y 6.4–6.5. El backtesting general y el fine-tuning se presentan como temas de investigación. [Investigación sobre forecasting](INVESTIGACION_FORECASTING.md)

**Verificación — PASS.** Se ejecutó `python -m unittest discover -s tests -q` en los dos perfiles. Pasaron 84 pruebas en el perfil DeepAR y 83 en el base, con una omitida por ausencia de Darts. Se leyeron cinco corridas guardadas y se verificó igualdad exacta de fechas, pronósticos y métricas en los dos pares de T12/T13. Se verificó el ajuste elegido y sus ventanas en el registro de DeepAR. La revisión no ejecutó nuevos experimentos.

## 31. Backtesting exploratorio de entrenamiento sobre BTCUSDT

**12/12/2026 · D03 y D05 · Evidencia complementaria para OE2, OE5 y OE6.** Se aplicó el diseño de validación temporal de la investigación con siete cortes semanales, el horizonte de siete cierres diarios en USDT y los originales verificados de BTCUSDT T01. Los cuatro cortes de desarrollo fueron 22/08, 29/08, 05/09 y 12/09 de 2026. Los tres de confirmación fueron 19/09, 26/09 y 03/10. La fase reservada para esta prueba abarca del 20/09 al 10/10. Es una evaluación retrospectiva dentro del dataset existente. La elección del espacio de DeepAR parte del diagnóstico previo de octubre. Esta evidencia complementa el protocolo de corte único del informe § 4.5 y la interpretación y el costo en §§ 6.4–6.5. [Protocolo fijado](data/backtesting/2026-12-12-btcusdt/protocolo.json) · [Investigación sobre validación temporal](INVESTIGACION_FORECASTING.md#4-validación-temporal-backtesting-y-optimización)

Las referencias del panel incluyen Naive, AR(1), suavizamiento sin tendencia, DeepAR automático y TimesFM con ventana máxima de 512. Se evaluaron cuatro valores de rezagos para AR, dos opciones de tendencia, cuatro combinaciones de épocas y rezagos de DeepAR, y cuatro ventanas de TimesFM. En desarrollo, se eligió por MAE medio de dos ventanas internas previas a cada corte. Para confirmar se fijó la mejor configuración de cada familia por MAE medio en los cinco orígenes internos únicos. El criterio requería reducir el MAE medio frente a la configuración vigente y ganar en al menos dos de las tres semanas reservadas. [Selección congelada](data/backtesting/2026-12-12-btcusdt/resultados/seleccion_congelada.json)

El estudio reutiliza `ejecutar_experimento` en el perfil de CPU de DeepAR, con Python 3.12.10 y un hilo de PyTorch. La búsqueda experimental se guarda bajo `data/backtesting/2026-12-12-btcusdt/`, con el entorno, el parche del código, las huellas del protocolo y del ejecutor y los pronósticos por candidato. El tiempo de ajuste de DeepAR automático incluye la búsqueda que realiza el panel. El costo de ejecutar el candidato fijo corresponde a su ajuste con parámetros ya seleccionados. [Comandos y artefactos](data/backtesting/2026-12-12-btcusdt/README.md)

| Familia | Candidato fijado | MAE medio vigente (USDT) | MAE medio candidato (USDT) | Semanas con MAE menor |
| --- | --- | ---: | ---: | ---: |
| Naive | Referencia de persistencia | 1.811,67 | — | — |
| Autorregresión lineal | 14 rezagos | 2.023,48 | 1.982,83 | 1 de 3 |
| Suavizamiento Darts | Sin tendencia | 1.811,99 | 1.811,99 | 0 de 3 |
| DeepAR | 15 épocas y rezagos de 1 a 7 | 2.950,71 | 3.039,29 | 1 de 3 |
| TimesFM 2.5 | Contexto máximo de 256 | 1.951,63 | 1.956,56 | 1 de 3 |

Las cifras corresponden a los tres cortes de confirmación. Ningún candidato cumplió ambos criterios. AR(14) bajó el MAE medio en 40,65 USDT con una sola semana de mejora. DeepAR fijo bajó el tiempo medio de ajuste de 31,77 a 2,10 segundos y aumentó el MAE medio en un 3,0 %. El modo automático eligió 30 épocas y rezagos de 1 a 7 en los tres cortes reservados. Naive y el suavizamiento sin tendencia obtuvieron los menores MAE medios y quedaron separados por 0,32 USDT. Los resultados se limitan a esta serie y a las ventanas evaluadas. [Resumen](data/backtesting/2026-12-12-btcusdt/resultados/resumen.csv) · [Detalle por corte](data/backtesting/2026-12-12-btcusdt/resultados/detalle_por_corte.csv)

**Verificación — PASS.** Se recuperaron las siete corridas de referencia en el registro normal y se comprobó que los cinco modelos terminaron en cada corte. Se conservaron 86 evaluaciones de configuraciones candidatas, incluidas las 70 combinaciones de candidato y origen interno que determinaron los parámetros fijos. El verificador recalculó MAE y RMSE desde los pronósticos, comprobó fechas y observaciones pareadas, reconstruyó la clasificación de candidatos y verificó que las corridas de confirmación se registraron después de congelar la selección. Pasaron las 18 pruebas de evaluación y preparación temporal con `unittest discover` en el perfil DeepAR. Las tres referencias reservadas se abren en **Laboratorio → Historial** con los ID `e5610e9b9fd74559a955e4bc5533416d`, `ab56e587e901438bb36b1ee385185aeb` y `3983f226032243e38170c42775131533`.

## 32. Pruebas en movilidad, pasajeros aéreos y temperatura

**12/12/2026 · D02 y D03 · Evidencia complementaria para OE5 y OE6.** Se seleccionaron tres series públicas con distintas unidades y frecuencias. Capital Bikeshare aporta 731 conteos diarios de arriendos en 2011–2012. AirPassengers aporta 144 totales mensuales de pasajeros internacionales de 1949–1960. ERA5-Land aporta 1.065 temperaturas máximas diarias en Santiago del 01/01/2024 al 30/11/2026 mediante Open-Meteo. Se conservaron las fuentes y sus huellas y se generaron CSV de dos columnas con el calendario completo. El caso de temperatura usa el día civil de Santiago. El caso de pasajeros representa cada mes por su fecha de fin de mes. El trabajo aporta a la selección de datos del informe § 4.3, al protocolo temporal § 4.5 y a la comparación por escenario §§ 6.4–6.5. [Capital Bikeshare en UCI](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset) · [AirPassengers en R](https://stat.ethz.ch/R-manual/R-devel/library/datasets/html/AirPassengers.html) · [ERA5-Land en Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api)

El motor usa las configuraciones del panel y guarda cada corte en Historial. Se fijaron tres orígenes por serie con ventanas de prueba sin solapamiento. Los horizontes diarios son de siete pasos y el mensual de seis. La comparación mantiene MAE y RMSE en las unidades originales y registra un MAE relativo a Naive en los mismos cortes. Se usa solo el historial de la variable objetivo. Los resultados de TimesFM son exploratorios, con posible coincidencia entre el preentrenamiento y las series históricas de arriendos y pasajeros. Las fechas de evaluación de Santiago son posteriores a la revisión del checkpoint registrado en la sección 25. [Protocolo](data/backtesting/2026-12-12-multiserie/protocolo.json) · [CSV y visualización en Historial](data/backtesting/2026-12-12-multiserie/README.md)

| Modelo | Bicicletas (arriendos) | AirPassengers (miles) | Santiago (°C) |
| --- | ---: | ---: | ---: |
| Naive | 1.085,43 | 67,44 | 3,79 |
| AR(1) | **1.053,92** | 64,72 | 3,37 |
| Suavizamiento exponencial | 1.143,88 | 67,44 | 3,20 |
| DeepAR | 1.389,17 | 35,62 | 4,75 |
| TimesFM 2.5 | 1.312,08 | **23,08** | **2,84** |

Cada celda muestra el MAE medio de tres cortes. AR(1) obtuvo el menor error en dos de las tres semanas de bicicletas, con una reducción media de 2,9 % frente a Naive. En pasajeros, DeepAR y TimesFM redujeron el MAE frente a Naive en los tres cortes mensuales. En Santiago, el suavizamiento obtuvo el menor error en dos semanas. TimesFM ganó la tercera y obtuvo el menor MAE medio del escenario, 24,9 % por debajo de Naive. Los resultados ilustran la variación del rendimiento entre orígenes y series. [Resumen con RMSE y tiempos](data/backtesting/2026-12-12-multiserie/resultados/resumen.csv) · [Detalle por corte](data/backtesting/2026-12-12-multiserie/resultados/detalle_por_corte.csv)

**Verificación — PASS.** Se guardaron nueve corridas en Historial. Se recuperaron las 45 combinaciones de modelo y corte, todas con pronósticos finitos, y se recalcularon MAE y RMSE sobre las fechas y valores registrados. AppTest abrió el gráfico de Historial y la ficha de Resultados de una corrida por serie. Se usó el perfil `entornos/deepar` en CPU, con un hilo de PyTorch y el checkpoint local de TimesFM. [Comandos, archivos e identificadores](data/backtesting/2026-12-12-multiserie/README.md)

## 33. Ajuste exploratorio de hiperparámetros por serie

**12/12/2026 · D03 y D05 · Evidencia complementaria para OE2, OE5 y OE6.** Se planificaron tres búsquedas de bajo costo con el motor y los adaptadores del laboratorio. Para bicicletas, se compararon AR(1), AR(3) y AR(7). Para temperatura en Santiago, se ajustó el suavizamiento exponencial con y sin tendencia aditiva. Para AirPassengers, se probó el contexto máximo de 24, 48, 72 y 512 meses de TimesFM con su checkpoint local. Los costos y la precisión se interpretan dentro de cada caso. El procedimiento aporta a la validación temporal del informe § 4.5, la configuración de modelos § 5.5 y la comparación y costos §§ 6.4–6.5. [Protocolo fijado](data/backtesting/2026-12-12-ajuste-multiserie/protocolo.json)

La búsqueda selecciona por el MAE medio de tres ventanas cronológicas de validación. La configuración seleccionada se congela antes de medirla en tres ventanas posteriores y separadas. Los períodos de prueba de esta búsqueda preceden a los de la sección 32. Son una reserva retrospectiva dentro de los datos ya disponibles. En la reserva se compara con la configuración vigente y se conserva Naive como referencia en los mismos cortes. El criterio exploratorio exige un MAE medio menor y un MAE menor en al menos dos de tres cortes. [Comandos y criterios](data/backtesting/2026-12-12-ajuste-multiserie/README.md)

| Serie | Resultado de validación | MAE en reserva vigente → elegido | MAE de Naive en reserva |
| --- | --- | ---: | ---: |
| Bicicletas | AR(7) obtuvo 1.152,63 arriendos, frente a 1.941,92 con AR(1) | 865,66 → 1.256,41 arriendos | 1.096,24 arriendos |
| Temperatura | Sin tendencia obtuvo 2,536 °C, frente a 2,546 °C con tendencia | 3,73 → 3,73 °C | 4,08 °C |
| Pasajeros | Contexto de 512 obtuvo 10,50 mil pasajeros, frente a 11,20 con 72 meses | 10,71 → 10,71 mil pasajeros | 46,72 mil pasajeros |

AR(7) redujo el MAE medio de validación en aproximadamente 40,6 % y aumentó el MAE medio de reserva en 45,1 %. Perdió frente a AR(1) en los tres cortes reservados. Los otros dos casos eligieron el valor vigente. Para TimesFM, la ventana máxima de 512 permitió usar todo el historial disponible en cada corte reservado, que fue de 96, 102 y 108 meses. La evaluación de AirPassengers conserva la limitación de posible exposición en el preentrenamiento. La reserva permitió detectar que la mejora de AR(7) en validación no se sostuvo. [Clasificación de validación](data/backtesting/2026-12-12-ajuste-multiserie/resultados/seleccion_congelada.json) · [Resumen de reserva](data/backtesting/2026-12-12-ajuste-multiserie/resultados/resumen.csv)

**Verificación — PASS.** Se recalcularon MAE y RMSE a partir de los pronósticos de las 27 evaluaciones de validación y se reconstruyó el orden de candidatos. Se registraron nueve comparaciones de reserva en doce corridas de Historial. Estas se recuperaron, se verificaron fechas y huellas de entrada y se comprobó que fueron posteriores al congelamiento de la selección. La codificación UTF-8 de la consola permite retomar la ejecución conservando los resultados ya guardados. [Detalle e identificadores](data/backtesting/2026-12-12-ajuste-multiserie/resultados/detalle_por_corte.csv)

## 34. Ajuste de autorregresión lineal con Optuna

**12/12/2026 · D03, D05 y D08.** Se aprobó integrar Optuna como extra opcional del perfil de CPU. El piloto añade al panel de Experimento un control para buscar los rezagos de la autorregresión lineal mediante grilla o TPE. Se puede fijar el máximo de rezagos y el presupuesto de TPE. La grilla recorre todos los valores del rango y la semilla predeterminada es 42. La validación usa hasta dos ventanas consecutivas de la longitud del horizonte, dentro del historial. En cada una solo se ajusta con el prefijo anterior. El ganador se vuelve a entrenar con todo el historial antes de medir el horizonte de prueba. La decisión aplica la parametrización del OE2 y la validación del OE5, con correspondencia en las secciones 4.5, 5.5 y 5.6 del informe. [Estrategias de Optuna](https://optuna.readthedocs.io/en/stable/tutorial/10_key_features/003_efficient_optimization_algorithms.html)

El archivo de versiones fija Optuna 5.1.0. El registro conserva estrategia, límites, semilla, fechas, rezagos elegidos y MAE por ensayo y ventana. Historial y Resultados presentan los ensayos, y la publicación en MLflow incorpora la estrategia y el número de ensayos. El historial de DeepAR se reconoce por el ajuste automático original. [Perfil opcional](entornos/deepar/pyproject.toml) · [Motor de búsqueda](src/laboratorio/evaluacion/optimizacion.py) · [Registro de ejecuciones](src/laboratorio/evaluacion/registro.py)

**Verificación — PASS.** En el perfil con Optuna pasaron las 85 pruebas de `unittest discover`. El entorno base pasó 83 y omitió las dos que requieren Darts y Optuna. La prueba de aislamiento alteró las observaciones posteriores al corte y comprobó igualdad de la configuración elegida y del pronóstico. Con bicicletas y corte del 24/12/2012, AppTest ejecutó siete ensayos de grilla y doce de TPE desde Streamlit, y verificó las vistas de Historial y Resultados. Ambos eligieron AR(1), con MAE de 1.129,75 arriendos en validación y 902,25 en los siete días de prueba. Son corridas de verificación funcional. [Serie y origen de los datos](data/backtesting/2026-12-12-multiserie/README.md)

Los ID son `cd4d6a6937ab4df58e46d4aabb7260af` para grilla y `2f75a7eb29dd4f57b379044ebdfa482c` para TPE. La repetición `6537a019406f411784b15f446e56e508` reprodujo la secuencia de ensayos, los pronósticos y las métricas. Se comprobó la lectura de una corrida anterior de DeepAR y la publicación en un MLflow local de prueba para una corrida con Optuna y una corrida anterior.

## 35. Comparación de estrategias de tuning para DeepAR en AirPassengers

**12/12/2026 · D03, D05 y D08 · Evidencia exploratoria para OE2, OE5 y OE6.** Se compararon grilla, búsqueda aleatoria y TPE con seis ensayos por estrategia. El espacio combina 15 y 30 épocas con 8, 16 y 32 neuronas. Se fijaron los rezagos de 1 a 12, la semilla 42, el horizonte de seis meses y un hilo de PyTorch en CPU. TPE tiene tres propuestas iniciales y las estrategias pueden repetir combinaciones. La grilla cubre todo el espacio. La comparación mide el MAE de validación, el tiempo total de búsqueda, las combinaciones distintas y los resultados posteriores de cada configuración elegida. Corresponde al diseño de validación y configuración del informe, §§ 4.5 y 5.5, y aporta evidencia a §§ 6.4–6.5. [Protocolo fijado](data/backtesting/2026-12-12-tuning-deepar-airpassengers/protocolo.json)

La validación abarca julio de 1952 a diciembre de 1953 y la reserva, enero de 1954 a junio de 1955. Cada fase contiene tres ventanas de seis meses sin solapamiento. Las fechas preceden a las evaluadas en las secciones 32 y 33. La selección se fija por MAE medio antes de la reserva. En la reserva se compara con el modo automático de DeepAR del panel, Naive y TimesFM. Se informa MAE, RMSE, aciertos dentro del 1 % y tiempos por fase. Cuando varias estrategias eligen la misma configuración, comparten la ejecución de reserva; los tiempos de búsqueda se miden por separado. [Ejecución y alcance](data/backtesting/2026-12-12-tuning-deepar-airpassengers/README.md)

| Modelo o estrategia | Configuración elegida | Combinaciones distintas | Búsqueda (s) | MAE de validación | MAE medio en reserva | Aciertos al 1 % |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| DeepAR del panel | 30 épocas y 16 neuronas en los tres cortes | — | — | — | 19,46 | 2 de 18 |
| Grilla | 30 épocas, 32 neuronas | 6 | 56,72 | 11,55 | 19,29 | 1 de 18 |
| Aleatoria | 30 épocas, 8 neuronas | 4 | 44,44 | 16,96 | 21,82 | 0 de 18 |
| TPE | 30 épocas, 32 neuronas | 4 | 50,74 | 11,55 | 19,29 | 1 de 18 |
| Naive | Persistencia | — | — | — | 33,17 | 0 de 18 |
| TimesFM | Contexto máximo de 512 | — | — | — | 9,32 | 4 de 18 |

El MAE se expresa en miles de pasajeros. Grilla llegó a la configuración ganadora en el tercer ensayo y TPE en el cuarto. TPE tardó alrededor de 10,5 % menos en completar su presupuesto de seis ensayos en esta ejecución. El ganador común redujo 0,9 % el MAE medio del DeepAR automático y obtuvo un acierto menos con el margen de 1 %. Ganó por MAE en dos de los tres cortes. El ajuste de reserva duró 3,50 s por corte con parámetros fijos. El modo automático del panel tomó 23,64 s en promedio e incluye su propia búsqueda. Estas mediciones describen una serie, una semilla y tres cortes de reserva. [Resumen completo](data/backtesting/2026-12-12-tuning-deepar-airpassengers/resultados/resumen.csv) · [Gráfico de pronósticos](data/backtesting/2026-12-12-tuning-deepar-airpassengers/resultados/pronosticos_deepar.png)

**Verificación — PASS.** Se recalcularon MAE, RMSE y aciertos desde los pronósticos de los 18 ensayos en tres cortes cada uno. Se verificaron los 18 meses de reserva de cada estrategia y referencia, la coincidencia con los valores de AirPassengers y que las corridas de Historial se registraron después de congelar la selección. Se ejecutó el piloto con Optuna 5.1.0 y PyTorch 2.15.0 en CPU. [Verificador y comandos](data/backtesting/2026-12-12-tuning-deepar-airpassengers/README.md)

## 36. Cierre de T12 y T13 y estabilización

**12/12/2026 · Cierre aprobado de T12 y T13.** La matriz aprobada corresponde a BTCUSDT con Naive, AR(1) y TimesFM 2.5, objetivo `close`, 358 observaciones de entrenamiento y siete fechas de prueba del 25 al 31/10/2026 UTC. Se revisaron las huellas del dataset y del checkpoint, el parche del código y la evidencia de tiempos y RAM. Los dos pares históricos conservaron las fechas y reprodujeron los pronósticos, MAE y RMSE con diferencias máximas de 0 USDT, dentro de la tolerancia aprobada de 0,000001 USDT. K01 conserva su criterio y métrica de factibilidad. [T12 con TimesFM](#25-ampliación-de-t12-con-timesfm-25) · [Auditoría de cierre](data/t14/2026-12-12/cierre_t12_t13.json)

**Comprobación de compatibilidad para T14.** Se repitió la corrida `f0104a10429041bc94eb0287cb86e14f` con el código vigente. La hija `c7b264c834434c42814ee8fa536316d8` se abrió desde el registro local. Su configuración, pronósticos y métricas coincidieron en los tres modelos. La comparación numérica se hizo entre los dos registros recuperados para usar la misma representación de fechas. El registro anotó cambios en las dependencias y en la huella del código. La prueba formal de mismo entorno corresponde a la repetición histórica de T13. [Auditoría de cierre](data/t14/2026-12-12/cierre_t12_t13.json)

**Manual y demo de T14.** Se añadió un CSV sintético diario de 28 filas al repositorio y un recorrido guiado en el README para probar carga, corte, evaluación, Historial y repetición. Se corrigió el ejemplo de extensión por Python para que pase el horizonte al ajustar un adaptador que lo requiere, como DeepAR. El CSV deja 21 observaciones de entrenamiento y siete de prueba. Desde una instalación base limpia, AppTest comprobó MAE 8 y RMSE 8,9443 para Naive y error nulo o de redondeo para AR(1). La repetición conservó las fechas, los pronósticos y las métricas. [Demo reproducible](README.md#probar-con-la-serie-de-ejemplo) · [Evidencia de AppTest](data/t14/2026-12-12/demo_verificada.json)

**Verificación de T14 — PASS en Windows.** Con Python 3.12.10 y uv 0.13.13 se reconstruyó el entorno base en una carpeta aislada mediante `uv sync --locked --offline --no-python-downloads`. `uv pip check` comprobó 37 paquetes en el entorno base y 141 en el perfil de CPU con Optuna. La suite `python -m unittest discover -s tests -q` pasó 83 pruebas en el entorno base, con dos omitidas por depender de Darts y Optuna, y 85 en el perfil con Optuna. El perfil de CPU se verificó en su instalación existente. T14 pasa a revisión de cierre. Este trabajo aporta a OE5 y a la validación del informe § 6.6. El contraste de pronósticos de T13 respalda también § 4.6.

**Cierre aprobado de T14.** Se aprobó el 12/12/2026 después de revisar la instalación limpia de Windows y confirmar el resultado del CSV sintético. Se conserva la prueba AppTest de carga, evaluación, Historial y repetición.

## 37. Evidencia para el informe y prueba de Kronos

**14/12/2026 · T15 · OE6.** Se consolidó la matriz formal de BTCUSDT con los valores obtenidos de la corrida original, la figura de los siete pronósticos, los tiempos y el pico de memoria por proceso. El paquete de archivo reúne las pruebas de reproducción de T13, la demo de T14 y las limitaciones de los pilotos adicionales. Contiene copias de los artefactos y un manifiesto SHA-256. [Figura de los pronósticos](data/t15/pronosticos_btcusdt_t12.png) · [Paquete de archivo](data/t15/evidencia-t15.zip)

**15/12/2026 · Cierre de T15.** El Registro de Cambios quedó como referencia principal para el informe. Las secciones 4.3–4.6 del informe se respaldan con la selección de BTCUSDT, la partición temporal y los pares de ejecuciones reproducidas. Las secciones 6.4–6.6 se respaldan con los errores y costos medidos, el protocolo experimental y las comprobaciones de la app. [Protocolo y resultados de T12](#25-ampliación-de-t12-con-timesfm-25) · [Reproducibilidad de T13 y demo de T14](#36-cierre-de-t12-y-t13-y-estabilización)

**14/12/2026 · K01 · D05 y D08.** Con la prueba aislada aprobada, se fijaron y verificaron las revisiones del código oficial, Kronos-mini y Kronos-Tokenizer-2k. Los dos archivos de pesos coincidieron con los SHA-256 publicados. El piloto en CPU produjo los siete pronósticos del 25 al 31/10/2026 UTC. Dos procesos con la misma semilla dieron una diferencia máxima de 0 USDT. El MAE fue de 2.797,53 USDT, el RMSE de 3.258,81 USDT y hubo un acierto de siete con tolerancia del 1 %. La primera inferencia demoró 6,151 s y el proceso alcanzó 537,71 MiB de RAM. [Informe de factibilidad](data/k01/2026-12-12/README.md) · [Comparación por fecha](data/k01/2026-12-12/pronosticos_por_fecha.csv)

La salida de Kronos coincide en fechas y objetivo con la corrida formal. Sus entradas son `open`, `high`, `low`, `close`, `volume` y `amount` del historial y se declara esa diferencia al interpretar la comparación con modelos univariados. El resultado documenta la viabilidad de inferencia en Windows y CPU para el escenario evaluado. Esta prueba sirvió de base para la incorporación al catálogo. [Verificación y huella de entrada](data/k01/2026-12-12/verificacion.json)

## 38. Kronos-mini en el catálogo

**15/12/2026 · K01 · D04, D05, D06 y D08.** Tras confirmar la factibilidad en CPU, se incorporó Kronos-mini al catálogo como modelo preentrenado opcional. El manifiesto JSON y el adaptador se ajustan al contrato existente del laboratorio. En Experimento se selecciona **Close** como objetivo y el panel reconoce los seis campos de las velas. El adaptador usa hasta 512 velas de contexto, comprueba su frecuencia, recibe las fechas de pronóstico y promedia 16 trayectorias con semilla 42 por defecto, temperatura 1, `top_k=0` y `top_p=0,9`. Historial conserva las columnas, el corte, el horizonte y los parámetros efectivos para repetir la corrida.

El perfil de CPU añade el extra `kronos` con `einops==0.8.1`. El paquete interno conserva el código oficial de inferencia bajo licencia MIT, con una importación relativa. El adaptador usa pesos locales en Safetensors y verifica los SHA-256 de los dos archivos de configuración y los dos archivos de pesos. Windows impidió actualizar el entorno original, por lo que se verificó la instalación en `data/entornos/cpu-kronos/` a partir del mismo archivo de versiones. [Revisión del código de inferencia](https://github.com/shiyu-coder/Kronos/commit/67b630e67f6a18c9e9be918d9b4337c960db1e9a)

**Verificación.** `python -m unittest discover -s tests` ejecutó 87 pruebas con resultado `PASS` en el perfil de CPU y 85 `PASS` con 2 `SKIP` de dependencias opcionales en el perfil base. En Streamlit se ejecutaron Naive, AR(1) y Kronos-mini con 358 velas de BTCUSDT hasta el 24/10/2026 UTC y siete fechas de prueba del 25 al 31/10/2026 UTC. Para Kronos-mini, el MAE fue de 2.797,53 USDT y el RMSE de 3.258,81 USDT. Un cierre de siete quedó dentro del 1 % de error absoluto relativo. La inferencia demoró 4,698 s en esa ejecución. Los pronósticos coincidieron con el piloto aislado y con la repetición de Historial, con una diferencia máxima de 0 USDT. La corrida `72de820579a444678f05454cf8a22caa` y su repetición `8303062b3f1a4ed0a147f4acf923342a` quedaron disponibles en Historial y Resultados. [Comprobación integrada](data/k01/catalogo-2026-12-15.json)

**Alineación académica.** El anteproyecto § 6 y los objetivos OE4 y OE5 respaldan la incorporación y validación del adaptador. El informe §§ 1.4, 1.6 y 6.3 condiciona el uso de Kronos a su factibilidad. Esta comprobación de K01 usa las fechas y el objetivo de T12. Las seis variables históricas de Kronos deben quedar explícitas en cualquier análisis frente a los referentes univariados. Los resultados corresponden a un corte de BTCUSDT.

### Recuperación del arranque en Windows

**15/12/2026 · K01 · D04/OE4.** El entorno original `entornos/deepar/.venv` quedó con una instalación incompleta del paquete local después de que Windows interrumpiera la actualización. Se reprodujo el error de importación con el Python de ese entorno. Tras cerrar Streamlit se sincronizó el perfil desde el archivo de versiones con los extras `kronos` y `optuna`. Se verificaron 142 paquetes compatibles con `uv pip check`. AppTest abrió Laboratorio con BTCUSDT y confirmó que Kronos-mini aparece en el selector con ese mismo Python.

**Cierre de K01 aprobado el 15/12/2026.** El responsable de desarrollo confirmó el funcionamiento de la app y aprobó el cierre de la integración de Kronos-mini. Se conservan la prueba en CPU, la corrida de Streamlit y su repetición. [Evidencia de la comprobación integrada](data/k01/catalogo-2026-12-15.json)

## 39. Revisión de la app y mejora de pronósticos

**15/12/2026 · D09, D03 y D07 · OE4–OE6.** Se retira T16 del plan activo y se priorizan el recorrido funcional de la app y la mejora del rendimiento predictivo. Los hallazgos de uso se registrarán con pasos, resultado esperado y resultado observado. Las mediciones se vinculan con las secciones 4.5, 5.5 y 6.4–6.6 del informe para documentar el protocolo, los ajustes y el comportamiento observado.

**Punto de partida en BTCUSDT.** Con la tolerancia del 1 %, un 57,1 % en siete fechas equivale a cuatro cierres pronosticados dentro del margen. Se recalcularon los aciertos con la función del laboratorio a partir de las corridas guardadas. En el corte del 24/10/2026 UTC, Naive y TimesFM obtuvieron 4/7, AR(1) obtuvo 3/7 y Kronos-mini obtuvo 1/7 en K01. En los cortes del 19/09, 26/09 y 03/10, TimesFM obtuvo 1/7, 4/7 y 1/7. AR(1) tuvo el menor MAE en el corte del 24/10. Conviene conservar MAE y RMSE junto al porcentaje de acierto para medir también la magnitud del error. [Aciertos de Resultados](#27-resultados-individuales-y-porcentaje-de-acierto) · [Versión formal de T12](data/ejecuciones/f0104a10429041bc94eb0287cb86e14f/predictions.csv) · [Comparación de K01](data/ejecuciones/72de820579a444678f05454cf8a22caa/predictions.csv) · [Cortes previos](#31-backtesting-exploratorio-de-entrenamiento-sobre-btcusdt)

**Evaluación prevista.** La meta inicial en BTCUSDT es alcanzar al menos cuatro de siete aciertos con tolerancia fija del 1 % y comprobar el rendimiento en varios cortes posteriores. Antes de ejecutar búsquedas se revisarán los cortes, las configuraciones candidatas y el criterio de selección. El ajuste usará ventanas cronológicas de validación y las configuraciones elegidas se comprobarán en cortes de prueba reservados frente a Naive y a la configuración vigente. El backtesting anterior aporta un punto de partida para elegir los candidatos. [Backtesting exploratorio](#31-backtesting-exploratorio-de-entrenamiento-sobre-btcusdt)

## 40. Simplificación de la guía de uso

**17/12/2026 · Documentación · OE4 y OE5.** Se condensó el [README](README.md) en un inicio rápido, un recorrido por el panel, una demo y los requisitos de las opciones adicionales. Se retiraron los ejemplos de Python y las explicaciones de implementación. La arquitectura y los contratos corresponden al anteproyecto § 6 y al informe §§ 5.4–5.6. La demo se vincula con la validación funcional del informe § 6.6. Se actualizaron los enlaces al README en este registro.

**Verificación — PASS.** Con Python 3.12.10 y Streamlit 1.68.0, una comprobación de AppTest ejecutada con `python -B -` cargó `ejemplos/serie-demo.csv`, obtuvo 21 observaciones de entrenamiento y siete de prueba y confirmó MAE 8 para Naive y 0 para AR(1). La repetición con el CSV original conservó los pronósticos y las métricas, y quedó disponible en Resultados. Se comprobaron los enlaces locales y `git diff --check`.

**Entorno.** Windows impidió reemplazar los metadatos del paquete editable durante el primer arranque con uv 0.13.13. Se restauró la instalación editable con los archivos generados por un entorno aislado del mismo candado. `uv sync --locked --offline --dry-run` confirmó que el entorno del repositorio ya no requería cambios y `uv pip check` verificó 37 paquetes compatibles. Los modelos opcionales quedaron `NOT RUN` en esta revisión documental.

**Ajuste de la guía del 17/12/2026.** Se incorporó el acceso a **Agregar modelo** en el recorrido de **Experimento** y se retiraron las instrucciones particulares de modelos, perfiles y MLflow. Se actualizaron los enlaces a las secciones retiradas. El cambio corresponde a la guía de uso del prototipo (OE4) y a la validación funcional del informe § 6.6. AppTest con Python 3.12.10 y Streamlit 1.68.0 confirmó que **Agregar modelo** aparece en **Experimento**. La comprobación de enlaces locales y `git diff --check` también pasaron.

**Descripción y primera instalación del 17/12/2026.** El README explica el propósito del laboratorio, el corte temporal y la comparación sobre fechas comunes. Inicio rápido incluye los instaladores de `uv` para Windows, macOS y Linux y `uv python install 3.12` cuando falta esa versión. El cambio documenta el prototipo (OE4) y la preparación reproducible para su validación (OE5, informe § 6.6). Se contrastaron los comandos con la documentación oficial de Astral. Con uv 0.13.13, `uv sync --locked --offline --dry-run` verificó el entorno de 37 paquetes y `uv run --locked --offline --no-sync python --version` confirmó Python 3.12.10. La ejecución de los instaladores quedó `NOT RUN`.

**Cierre del README del 17/12/2026.** Se aprobó la versión que presenta el proyecto como un laboratorio reproducible para evaluar y comparar modelos de pronóstico bajo condiciones experimentales comunes, en línea con el objetivo general del anteproyecto § 5.1 y del informe § 1.4. Se retiró la sección redundante sobre el informe y la evidencia. Se verificaron la frase aprobada, la eliminación de la sección y `git diff --check`.

## 41. Compatibilidad de archivos con Kronos-mini

**17/12/2026 · Revisión funcional · D05 y D07 · OE4/OE5.** Al cargar el CSV mensual WTI de FRED y seleccionar Kronos-mini, el panel pedía elegir Close. El archivo ofrece una fecha y un único precio promedio por período. Se acordó conservar el requisito de velas reales. [Serie MCOILWTICO](https://fred.stlouisfed.org/series/MCOILWTICO) · [Requisitos de Kronos-mini](https://huggingface.co/NeoQuasar/Kronos-mini#3-prepare-input-data)

**Corrección.** El panel verifica `open`, `high`, `low` y `close` antes de ofrecer Kronos-mini y nombra las columnas que faltan. Si las cuatro están presentes, ofrece Kronos-mini con `close` como objetivo. Volumen y monto quedan opcionales según la interfaz oficial del predictor. El cambio se alinea con la factibilidad condicionada del anteproyecto § 6, el informe §§ 1.6 y 6.3 y la validación funcional § 6.6. La configuración de seis campos usada en K01 sigue siendo reproducible.

**Verificación — PASS.** Con Python 3.12.10, Streamlit 1.68.0, pandas 2.3.3 y PyTorch 2.15.0+cpu, AppTest ejecutado con `python -B -` verificó que un CSV de prueba con el mismo esquema que FRED muestra las columnas faltantes y permite ejecutar Naive y AR(1). Con precios OHLC de BTCUSDT y los pesos locales de Kronos-mini se obtuvieron siete pronósticos sin volumen ni monto. La repetición desde Historial conservó los pronósticos y las métricas, y la corrida se abrió en Resultados. La repetición de K01 con seis campos coincidió dentro de 0,000001 USDT. Una prueba del adaptador verificó los nombres con mayúsculas y la conservación del monto observado cuando falta el volumen. El CSV de FRED quedó a cargo del usuario. `git diff --check` pasó.

## 42. Detección del separador en el CSV de la CMF

**17/12/2026 · Revisión funcional · D02 y D07 · OE4/OE5.** El CSV `CMF_COOP_CONT_ACTIV_VMMR.csv` produjo dos lecturas de cinco columnas con el detector automático. El punto y coma separa campos, mientras la coma aparece tanto en los encabezados como en los decimales. La app detenía la carga antes de ofrecer las variables o los modelos.

**Corrección.** El panel resuelve empates de separador si solo una interpretación contiene una columna de fechas y otra numérica. Cuando el criterio deja más de una lectura válida, permite elegir en **Formato del archivo**. La importación de manifiestos conserva su criterio de delimitación. La corrección corresponde a la ingesta y la validación del prototipo, según el anteproyecto § 6.1 y el informe §§ 5.3 y 6.6.

**Verificación — PASS.** AppTest con `python -B -`, Python 3.12.10, Streamlit 1.68.0 y pandas 3.1.2 cargó los bytes originales. Detectó punto y coma, coma decimal, 13 observaciones y cuatro variables objetivo. Tras elegir **Colocaciones totales, stock** y **DD/MM/AAAA**, Naive y AR(1) se ejecutaron con 10 observaciones de entrenamiento y un horizonte de tres meses. Historial repitió la corrida con pronósticos y métricas idénticos y permitió abrirla en Resultados. El SHA-256 del archivo original fue el mismo antes y después (`eb80a9ecfa271da731a7def68230450311ab0c6451b9d5e2bdaa5c0f67bee494`). También pasaron los casos de CSV con coma, TXT UTF-16 tabulado, empate real y sugerencia de hoja XLSX, además de `git diff --check`.

## 43. Asignación de columnas para Kronos-mini

**17/12/2026 · Revisión funcional · D04, D05 y D07 · OE4/OE5.** El usuario confirmó la carga de un CSV de Banco de Chile y mantuvo abierta la revisión funcional para resolver los requisitos de Kronos-mini. Se identificó que el adaptador anterior exigía encabezados específicos y solo permitía elegir el cierre.

**Corrección.** En **Experimento → Modelos → Columnas de Kronos-mini** se pueden asignar las columnas del archivo a apertura, máximo, mínimo, cierre, volumen y monto. Los nombres habituales en español e inglés se sugieren cuando hay una coincidencia única. La variable objetivo puede corresponder a cualquiera de los cuatro precios que devuelve el predictor. Los cuatro precios deben provenir de velas reales coherentes. Volumen y monto son opcionales. La asignación se guarda con la corrida y se reutiliza al repetir. La corrida formal de K01 conserva el protocolo original de cierre y seis campos. El cambio corresponde a los adaptadores y la trazabilidad del informe §§ 5.4–5.6 y a la validación funcional § 6.6. [Entradas y salidas de Kronos-mini](https://huggingface.co/NeoQuasar/Kronos-mini#3-prepare-input-data)

**Verificación — PASS.** Con Python 3.12.10, Streamlit 1.68.0, pandas 2.3.3 y PyTorch 2.15.0+cpu, AppTest ejecutado con `python -B -` cargó velas de BTCUSDT con encabezados distintos. Comparó el pronóstico del máximo con Naive, conservó la asignación al cambiar el objetivo y reprodujo exactamente la corrida desde Historial. También verificó los alias en español, el rechazo de columnas duplicadas y la selección de modelos para una serie univariada. Una prueba del adaptador comprobó las cuatro salidas de precio y el rechazo de una vela con mínimo y máximo invertidos. La corrida histórica K01 se reprodujo dentro de 0,000001 USDT. La regresión con el CSV original de la CMF y `git diff --check` pasaron. La tarea general de revisión funcional sigue abierta.

## 44. Validación previa del historial para DeepAR

**17/12/2026 · Revisión funcional · D03 y D07 · OE4/OE5.** La corrida `f1e0bc28bce44b21ab29febbc28ee678` usó 13 observaciones mensuales de colocaciones de consumo de la CMF. Con el corte del 01/03/2026 UTC quedaron seis observaciones de entrenamiento y siete de prueba. AR(1) terminó con MAE 0,2711 y RMSE 0,3694. DeepAR manual rechazó el historial durante el ajuste, después de importar GluonTS.

**Corrección.** El panel y el adaptador comparten la validación del tamaño mínimo de entrenamiento. Para un horizonte de siete observaciones, el modo manual exige ocho y el automático quince porque reserva una ventana interna. Si faltan observaciones, el panel indica el mínimo y las disponibles antes de habilitar **Preparar experimento**. El adaptador aplica la misma condición antes de importar GluonTS o iniciar el ajuste. Los criterios de entrenamiento y validación temporal siguen el procedimiento de los OE2 y OE5 y del informe §§ 4.5 y 6.6.

**Verificación — PASS.** AppTest ejecutado con `python -B -` en Python 3.12.10, Streamlit 1.68.0 y PyTorch 2.15.0+cpu reprodujo la configuración de la captura. Verificó ambos avisos y ejecutó AR(1) solo con el horizonte original, con pronósticos y métricas idénticos a los guardados. Con el CSV original, horizonte de tres meses y corte del 01/07/2026 UTC, AR(1) y DeepAR completaron la comparación en ambos modos de ajuste. El MAE fue 0,1451 para AR(1) y 0,2389 para DeepAR en esa ventana. Historial repitió exactamente la comparación manual. Una prueba en el entorno base confirmó que ambos modos de DeepAR rechazan una ventana insuficiente antes de cargar GluonTS. `git diff --check` pasó. La revisión funcional sigue pendiente.

## 45. Ejecución en una acción y resultados de la comparación

**17/12/2026 · Revisión funcional y diagnóstico predictivo · D03 y D07 · OE4–OE6.** **Preparar experimento** ejecuta y guarda la comparación. Al terminar aparece debajo **Ver resultados de la comparación**, que abre la corrida en **Resultados**. La vista reúne la tabla, el gráfico sobre los valores observados, MAE, RMSE, tiempos y el número de pronósticos dentro del mismo margen relativo del 1 %. Historial abre la misma vista. La comparación de la sesión se puede consultar si falla el guardado. El cambio corresponde al flujo de evaluación del informe §§ 5.5–5.6 y a las comprobaciones de §§ 6.4–6.6. El README aprobado todavía documenta el flujo anterior.

**Verificación funcional — PASS.** AppTest con `python -B -`, Python 3.12.10 y Streamlit 1.68.0 comprobó que una pulsación crea una corrida, que el segundo botón aparece después, que al navegar se ven las filas de ambos modelos y que un cambio de ventana elimina el acceso al resultado anterior. También se comprobó la navegación desde Historial con una corrida de la CMF, la presentación de un modelo fallido sin conteo de aciertos y el acceso a una comparación de sesión cuando falla el guardado. `git diff --check` pasó.

**Diagnóstico de 0,0 % en la CMF.** En la corrida `9fd91755d1bf44729ffa62c22888c3e1` se pronosticaron seis observaciones de **Colocaciones totales, stock** con siete observaciones de entrenamiento y corte del 01/04/2026 UTC. AR(1) obtuvo MAE 0,2874 y RMSE 0,3442. DeepAR obtuvo MAE 0,2487 y RMSE 0,3248. Se ejecutó Naive en memoria con el mismo archivo, corte y fechas, y obtuvo MAE 0,2383 y RMSE 0,3102. Los tres registraron 0 de 6 aciertos al 1 %. Los márgenes absolutos por fecha iban de 0,0009 a 0,0064 unidades.

**Propuesta para la revisión predictiva.** Si se conserva el horizonte de seis meses, ampliar el historial mensual de la misma variable antes de explorar varios cortes cronológicos. Seleccionar por MAE en validación y confirmar frente a Naive en una reserva posterior. Usar una grilla pequeña de rezagos para AR y, solo con historial suficiente, contrastar épocas y rezagos de DeepAR. Informar RMSE y aciertos al 1 % junto con MAE. Es una propuesta de diseño para el informe §§ 4.3–4.5 y 6.4, pendiente de fijar datos y ventanas. [Evaluación de pronósticos](https://otexts.com/fpp3/toolbox.html#sec-accuracy) · [Validación temporal](https://otexts.com/fpp3/toolbox.html#sec-tscv)

## 46. Diagnóstico y opciones de ajuste para la serie anual de la CMF

**17/12/2026 · D03, D05 y D08 · OE5/OE6.** Se verificó el SHA-256 de `CMF_COOP_CONT_ACTIV_VANR.csv` contra la corrida `148a3b5938fb4cc0b851c4978ab9aeee`. El archivo trae 61 observaciones mensuales de variación real anual, de octubre de 2021 a octubre de 2026. El escenario anterior de VMMR medía variación real mensual y tiene otra escala. En el escenario nuevo se entrenó con 54 observaciones hasta marzo de 2026. Abril–octubre de 2026 fue la prueba de siete pasos. DeepAR automático obtuvo 1/7 dentro del 1 % y MAE de 0,883 puntos porcentuales. Naive obtuvo 2,053, AR(1) 2,547 y TimesFM con contexto máximo 512 obtuvo 2,949. Los cuatro modelos completaron la corrida. [Serie anual de colocaciones de cooperativas](https://www.cmfchile.cl/portal/prensa/625/articles-91535_doc_pdf.pdf#page=3)

**Piloto de validación — PASS.** Se ejecutaron pruebas en memoria con `python -B -` en el perfil local de CPU. Se fijaron cuatro cortes de entrenamiento expansivo (01/11/2023, 01/06/2024, 01/01/2025 y 01/08/2025), todos con siete meses posteriores y antes del período de prueba de la corrida original. Los candidatos nunca ajustaron con observaciones posteriores a su corte. Se puntuaron por MAE medio, RMSE medio de los cuatro cortes y aciertos al 1 %. El MAE y el RMSE se expresan en puntos porcentuales. Los resultados son retrospectivos y sirven para formular candidatos. Parte de la historia pública puede preceder al checkpoint de TimesFM. [Validación temporal](https://otexts.com/fpp3/toolbox.html#sec-tscv) · [Checkpoint registrado de TimesFM](#25-ampliación-de-t12-con-timesfm-25)

| Variante | MAE medio | RMSE medio | Aciertos al 1 % |
| --- | ---: | ---: | ---: |
| Naive | 1,2921 | 1,3975 | 0/28 |
| TimesFM 2.5, contexto máximo 12 | 1,1161 | 1,2348 | 1/28 |
| TimesFM 2.5, contexto máximo 24 | 2,2598 | 2,4864 | 0/28 |
| TimesFM 2.5, contexto máximo 512 | 1,7655 | 1,9835 | 1/28 |
| AR(1), historial completo | 2,2200 | 2,3997 | 0/28 |
| AR(6), historial completo | 1,4996 | 1,6428 | 3/28 |
| ARIMA(2,1,0) sin deriva, historial completo | 1,2689 | 1,3745 | 0/28 |
| Holt amortiguado, historial completo | 1,6788 | 1,8690 | 1/28 |
| DeepAR fijo, 30 épocas, 16 neuronas y rezagos 1–7 | 2,0323 | 2,1573 | 2/28 |

Se ensayaron además ventanas máximas de 24 y 36 meses para AR, Naive estacional de 12 meses, suavizamiento exponencial en Darts con y sin tendencia, ARIMA(1,1,0), Theta sin estacionalidad y cinco configuraciones fijas de DeepAR. TimesFM con contexto 12 superó a Naive en tres de los cuatro cortes y redujo el MAE medio alrededor de 13,6 %. ARIMA(2,1,0) superó a Naive en dos de cuatro. Se verificó que Darts 0.48.1 permite configurar ese ARIMA con el registro existente de modelos de biblioteca.

**Propuesta de implementación.** Reutilizar el control de contexto de TimesFM y el motor de evaluación para comparar ventanas en orígenes cronológicos. Centralizar la construcción de ventanas de validación que hoy duplican AR y DeepAR, registrar la puntuación por candidato y fecha y conservar el ajuste vigente como referencia. Congelar el contexto antes de evaluar en una reserva independiente. ARIMA queda como candidato de catálogo, con un identificador propio para reproducir su configuración. Para una mejora de mayor alcance se puede pronosticar el stock real y reconstruir la tasa anual con el nivel ya observado del mismo mes del año anterior para horizontes de hasta 12 meses, sujeto a verificar los datos de nivel. El diseño se relaciona con el anteproyecto §§ 5.2 y 7 y con el informe §§ 4.3–4.5 y 6.4–6.5. Las variantes se probaron sin cambiar los modelos de la aplicación ni recalcular resultados sobre la prueba de abril–octubre de 2026. [Validación temporal](https://otexts.com/fpp3/toolbox.html#sec-tscv) · [ARIMA en Darts](https://unit8co.github.io/darts/generated_api/darts.models.forecasting.arima.html)

## 47. Auditoría técnica del laboratorio

**17/12/2026.** Se agregó [INFORME_AUDITORIA_LABORATORIO.md](INFORME_AUDITORIA_LABORATORIO.md) con el inventario de modelos, arquitectura, ejecución, evaluación, Optuna, métricas, pruebas y propuestas por fase. La auditoría aporta evidencia para OE2, OE4, OE5 y OE6 y para las secciones de arquitectura, protocolo y resultados del informe. El alcance de este incremento es documental.

**Verificación.** Se usó Python 3.12.10 con scripts por stdin mediante `python -B -` en los perfiles base y CPU. Se validaron 62 ejecuciones completas y se repitieron T12 con TimesFM y K01 con Kronos-mini con diferencia máxima cero en sus predicciones. Se verificó el refit e invariancia al cambiar solo los observados de prueba de Optuna en VANR y el flujo de comparación de Streamlit con AppTest y registro temporal. Darts ejecutó Seasonal Naïve, ARIMA, suavizamiento estacional, RNN y LSTM. El caso de igualdad decimal con el margen del 1 % falló por redondeo binario. Se constataron 4/7 en BTCUSDT y 1/7 en VANR; la cifra de 13,4 % sigue sin corrida identificada. La auditoría deja abierta la revisión funcional de series externas y la compatibilidad de Kronos en el alcance aprobado.

## 48. Medición y evaluación cronológica por cortes

**17/12/2026 · Entrega A · P0–P2 · OE2, OE3/OE4 y OE5.** Se congeló el árbol inicial en la copia local de implementación y se verificaron 62 ejecuciones completas, 1.179 pares y seis resultados de tolerancia guardados. Se corrigió la frontera inclusiva con aritmética decimal exacta. El ejemplo auditado pasó de 3/5 a 4/5 y los conteos históricos comunes permanecieron iguales. Se incorporaron un plan temporal versionado, diagnóstico de calendario y compatibilidad, Naive estacional y deriva, resumen por corte y paso, MASE y registro padre/hijos. La prueba de perturbación confirmó la independencia del ajuste AR/Optuna ante cambios en las etiquetas de prueba y la equivalencia del refit.

## 49. Ajuste por familia y resultados de desarrollo

**17/12/2026 · Entrega B · P3 · OE5/OE6.** Se registraron estados y límites de Optuna, candidatos y pliegues internos de DeepAR, convergencia estadística disponible, y carga, contexto y muestreo de modelos fundacionales. Se completaron nueve matrices exploratorias sobre CMF VANR, CMF VMMR, FRED WTI y BTCUSDT, con 30 corridas hijas verificadas. TimesFM con contexto 12 redujo el MAE exploratorio de VANR frente a Naive en 13,62 %, con RMSE mayor. Kronos con contexto 128 mejoró frente a K01 y obtuvo MAE superior a Naive en el mismo corte. DeepAR fijo y automático se evaluaron con semillas 42, 43 y 44. La evidencia no confirma mejoras generalizables. Se conservan los presets y queda pendiente una reserva inédita.

## 50. Integración en Streamlit y entrega de evidencia

**17/12/2026 · Entrega B · P4 · OE4/OE5/OE6.** El usuario puede ejecutar el corte único con un clic o previsualizar y ejecutar varios cortes. El panel expone contexto, unidad, margen relativo, cobertura, exclusiones y costo; la consulta no relanza el ajuste. Se comprobó la lectura de registros anteriores, exportación por paso, repetición de un hijo y navegación con AppTest. Pasaron 13 pruebas base, con tres omitidas por requerir Optuna, y 16 en CPU. Se comprobó el arranque HTTP local de Streamlit en ambos perfiles. [Informe de implementación y reproducción](INFORME_IMPLEMENTACION_LABORATORIO.md). La revisión funcional externa, la confirmación real y la investigación de P5 continúan pendientes de evidencia o aprobación de cierre.

## 51. P5.0 — Protección del protocolo y regresión histórica

**17–18/12/2026 · OE2/OE5.** Se verificó el árbol inicial de P4 y un censo de ocho matrices anteriores con cuatro fuentes verificadas. Se repitieron los controles baratos de WTI, VANR y VMMR. Se implementó el registro común de acceso a una reserva y se comprobó la apertura diferida, el registro ante interrupción y el bloqueo de una segunda apertura con otro directorio. La reserva real queda por designar.

## 52. P5.1–P5.2 — Diagnóstico por origen y variables causales

**17–18/12/2026 · OE2/OE3/OE4.** Se agregaron diagnóstico del prefijo, ACF/PACF, ADF/KPSS y STL opcionales, variables F0–F3, objetivos sin acceso futuro e inversión de diferencias. Las pruebas comprobaron las etiquetas, la recursión y la invariancia al alterar el bloque exterior. Se guardaron diagnósticos de cuatro fuentes y se integró la vista al panel.

## 53. P5.3–P5.4 — Adaptadores, búsquedas y control de épocas

**17–18/12/2026 · OE3/OE4/OE5.** Se incorporaron AR Ridge, Ridge tabular, SARIMA, XGBoost aislado, MLP y controles tipados RNN/LSTM. Se habilitaron grillas cronológicas, TPE discreto, detección de candidatos idénticos, presupuesto y reajuste. MLP puede elegir el límite de épocas en un bloque interno y reajustar sobre el prefijo completo. Se aprobaron las pruebas de selección, repetición funcional y modelos disponibles. Los intentos de XGBoost con la carpeta inaccesible quedaron preservados y sus pruebas locales autorizadas posteriores completaron la cobertura.

## 54. P5.5–P5.6 — Evidencia exploratoria y entrega

**17–18/12/2026 · OE5/OE6.** AR Ridge de tres pliegues obtuvo MAE 8,8100 en WTI frente a 9,1682 de AR(1) y 9,4493 de Naive. TimesFM 12 reprodujo MAE 1,1161 en VANR con un RMSE superior al de Naive. En BTCUSDT, Kronos 128 mejoró el preset 512 y el promedio entre semillas quedó por detrás de Naive. DeepAR, MLP y los ensambles se documentaron con alcance y costos. Pasaron 24 pruebas base, con ocho omitidas, y 32 en CPU; la prueba con el complemento XGBoost pasó por separado. Se verificó la repetición exacta de once modelos de un hijo WTI. [Informe P5](INFORME_IMPLEMENTACION_P5.md) · [Guía P5](GUIA_P5.md) · [Protocolo y estado de reserva](P5_PROTOCOLO.json). Los candidatos se conservan como exploratorios. La revisión funcional externa, la confirmación real, CI y el ensamble ponderado con datos reales quedan pendientes.

## 55. Margen relativo del 10 % en evaluaciones nuevas

**18/12/2026 · D03 · OE5.** El margen relativo predeterminado pasa al 10 % en corte único y en evaluación por varios cortes. Cada ejecución guarda su margen inicial. Los registros previos de corte único sin ese campo se leen con el 1 %. La repetición usa el margen de la ejecución original, y los scripts de reproducción de P4 y P5 usan el 1 % del protocolo histórico. El cambio afecta el criterio de conteo de aciertos. MAE, RMSE, MASE y el proceso de ajuste se conservan.

**Verificación.** `python -B -m unittest discover -s tests -q` con Python 3.12.10 pasó las 32 pruebas en el perfil CPU. El entorno base pasó 24 y omitió ocho por dependencias opcionales. AppTest comprobó el 10 % en ambos modos de evaluación y en el valor inicial del detalle. Se abrieron 14 matrices de P5 con 3.248 pasos y 54 corridas hijas, con verificación de integridad y margen histórico del 1 %. Los tres CSV locales de CMF VANR, CMF VMMR y FRED WTI coincidieron con el SHA-256 de las fuentes registradas.

## 56. Evaluación de corte único en Streamlit

**18/12/2026 · D03, D07 · OE5.** Experimento ejecuta la comparación con un solo corte y abre Resultados desde el mismo flujo. Las comparaciones por cortes guardadas siguen disponibles en **Historial → Comparaciones anteriores por cortes**. Se conserva el margen relativo del 10 % para evaluaciones nuevas. El motor de backtesting queda disponible para reproducción desde Python.

**Verificación.** AppTest comprobó el flujo de corte único, la ausencia de controles para ejecutar varios cortes y la consulta y descarga de una comparación histórica con su manifiesto íntegro. `python -B -m unittest discover -s tests -q` en el entorno base pasó 24 pruebas y omitió ocho por dependencias opcionales. Se localizaron series en fuentes públicas para descarga directa por el usuario.

## 57. Tramo reciente de una serie con mediciones faltantes

**18/12/2026 · D02, D03 · OE2/OE4/OE5.** Cuando un archivo local tiene fechas válidas y únicas y falla la validación del objetivo, el panel ofrece **Usar tramo regular más reciente**. La opción conserva un bloque final de mediciones consecutivas según la frecuencia inferida y muestra cuántas filas quedan fuera. El corte y el horizonte se eligen en ese bloque y la prueba utiliza las mediciones originales. Se conserva el tratamiento de las fechas inválidas y duplicadas. La opción queda guardada para repetir el experimento con el CSV original.

**Verificación.** El CSV de humedad de la estación 330020 tiene 8.428 filas. En la fila de datos 2.280, `HR` está vacío a las 01:00 del 06/04/2026. También hay un salto de dos horas sin registros en marzo. AppTest verificó el bloqueo inicial, la selección de 6.148 mediciones consecutivas desde el 06/04/2026 a las 02:00 y la comparación de Naive y autorregresión lineal con 6.141 observaciones de entrenamiento y siete de prueba. Se comprobó el SHA-256 del original antes y después. La prueba automatizada adicional reprodujo el tramo y las métricas desde una ejecución guardada. La suite base pasó 25 pruebas y omitió ocho por dependencias opcionales. Se recuperó además un plan P5 previo y se verificaron su huella y su margen del 1 %.

## 58. Catálogo inicial de cuatro modelos

**18/12/2026 · D04, D05, D07 · OE4/OE5.** El catálogo inicial contiene Naive, Autorregresión lineal, TimesFM 2.5 y Kronos-mini. **Agregar modelo** sigue disponible para demostrar el alta manual y la importación. Las otras doce configuraciones se archivaron en `configuraciones/modelos/historicos/` para que Historial pueda repetir corridas anteriores cuando el modelo ya no esté en el catálogo activo.

**Verificación.** AppTest comparó los cuatro modelos sobre BTCUSDT con un horizonte de siete observaciones y todos finalizaron correctamente en CPU. En una copia temporal, se importó Deriva desde **Agregar modelo**, apareció en el selector y se evaluó junto con Naive. Se leyeron 67 ejecuciones guardadas y se reprodujo una corrida con un modelo archivado, con pronósticos y métricas idénticos.
