# Laboratorio virtual de series temporales

Proyecto de tesis para configurar y evaluar modelos de predicción de series temporales mediante una interfaz de Streamlit.

## Entorno de desarrollo

El entorno se verificó con Python 3.12.10 y uv 0.13.13. Con Python 3.12 y uv instalados, ejecuta estos comandos desde la raíz del repositorio.

```powershell
uv sync --locked
uv run --locked python --version
uv lock --check
```

La versión de Python se declara en `.python-version`. Las dependencias se declaran en `pyproject.toml` y sus versiones resueltas se guardan en `uv.lock`. Usa `uv add nombre-del-paquete` para agregar dependencias y registra los cambios de ambos archivos en Git.

## Abrir el laboratorio

Ejecuta este comando desde la raíz del repositorio.

```powershell
uv run --locked python -m streamlit run app/inicio.py --server.address 127.0.0.1
```

En Windows, si ya tienes `.venv` preparado, puedes iniciarla con este comando.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/inicio.py --server.address 127.0.0.1
```

Abre `http://127.0.0.1:8501` y entra a **Laboratorio** desde el menú superior o el enlace de **Inicio**. **Entorno** indica las versiones de Python y Streamlit que usa el servidor. Presiona `Ctrl+C` en la terminal para detenerlo.

Si al actualizar el código aparece un `ImportError` de una función nueva, detén Streamlit y vuelve a ejecutar el comando de inicio desde la raíz del repositorio. El servidor que ya estaba abierto puede conservar una versión anterior del módulo.

## Preparar un experimento en el panel

1. Sube un CSV, TXT delimitado o XLSX. El panel propone el separador, la codificación, el decimal y la presencia de encabezado a partir de los datos. En XLSX propone la primera hoja con una serie reconocible. Puedes corregir los valores en **Formato del archivo** y editar los nombres de columnas cuando el archivo contiene datos desde la primera fila.
2. Revisa las sugerencias de columna de fecha y variable objetivo, el gráfico, la vista previa y las incidencias de calidad. Si hay varias variables numéricas sin un objetivo reconocible, o si el día y el mes admiten dos interpretaciones, el panel pide que confirmes la elección. Las fechas y el corte se muestran en UTC.
3. Define el horizonte en observaciones y el último instante de entrenamiento. El gráfico marca el corte y sombrea el tramo de prueba. El panel muestra cuántas observaciones tiene cada tramo.
4. Selecciona los modelos y configura los parámetros declarados en sus JSON. El panel relee `configuraciones/modelos/` en cada interacción. Usa **Actualizar catálogo** para que aparezca un cambio de archivos durante la sesión.
5. Pulsa **Preparar experimento** para confirmar la configuración de la sesión. Si cambias el archivo, las variables, el corte, el horizonte o los parámetros, vuelve a confirmarla.
6. Pulsa **Ejecutar comparación** para pronosticar el tramo de prueba. La tabla muestra el estado de cada modelo, MAE y RMSE en la unidad original, y los tiempos de ajuste e inferencia en segundos. Si un modelo falla, la tabla conserva los resultados de los demás y muestra el motivo. El ID que aparece bajo la tabla identifica el registro en `data/ejecuciones/`.

Si los originales de T01 están en `data/binance-vision/btcusdt-1d-2025-11_2026-10/`, el panel ofrece **BTCUSDT · T01**. Al elegirlo se verifican los SHA-256 de los ZIP y el calendario diario acordado. Con los valores iniciales se muestran 358 observaciones de entrenamiento hasta el 24/10/2026 UTC y 7 de prueba del 25 al 31/10/2026.

## Lectura y validación de datos desde Python

El módulo `laboratorio.fuentes` lee CSV, TXT delimitado y XLSX. La lectura devuelve una tabla, las opciones usadas y el SHA-256 del contenido. La validación convierte la fecha y el objetivo, y devuelve una copia ordenada con un diagnóstico de calidad.

Este ejemplo lee un CSV con encabezados `fecha` y `close`, separador `;`, decimal `,` y fechas en formato ISO.

```python
from pathlib import Path

from laboratorio.fuentes.lectura import OpcionesLectura, leer_tabla
from laboratorio.fuentes.validacion import validar_serie

archivo = Path("data/serie.csv")
lectura = leer_tabla(
    archivo.read_bytes(), "csv", OpcionesLectura(separador=";", decimal=","), nombre=archivo.name,
)
resultado = validar_serie(lectura.tabla, columna_fecha="fecha", columna_objetivo="close")
```

Para un XLSX elige la hoja con `OpcionesLectura(hoja="Velas")`. Para detectar huecos, pasa al validador un `DatetimeIndex` con las fechas esperadas y su zona horaria. El diagnóstico indica si comprobó el calendario y muestra hasta cinco ejemplos por incidencia. Las fechas de salida se expresan en UTC.

Para ejecutar las pruebas desde un entorno sincronizado, usa `uv run --locked python -m unittest discover -s tests -v`.

## Preparación temporal del experimento

`particionar_serie` toma una tabla validada. Con un corte explícito, el entrenamiento llega hasta esa fecha inclusive y la prueba toma las siguientes `horizonte` observaciones. Si se omite el corte, la prueba corresponde a las últimas `horizonte` observaciones. El resultado separa el historial, las fechas futuras y los cierres reales de prueba.

Este ejemplo usa la tabla de BTCUSDT después de validarla y convertir sus fechas a UTC.

```python
import pandas as pd

from laboratorio.fuentes.preparacion import construir_rezagos, particionar_serie

particion = particionar_serie(
    tabla_btcusdt, columna_fecha="fecha", columna_objetivo="close",
    horizonte=7, corte=pd.Timestamp("2026-10-24", tz="UTC"),
)
entradas, objetivos = construir_rezagos(particion.entrenamiento["close"], rezagos=1)
```

Para el corte aprobado se obtienen 358 velas de entrenamiento, siete fechas futuras y 357 pares supervisados para AR(1). Cada rezago toma un valor anterior a su objetivo. El adaptador recibirá `particion.entrenamiento` y `particion.fechas_futuras`. `particion.observado` se reserva para evaluar los pronósticos.

## Catálogo de modelos

Cada JSON en `configuraciones/modelos/` declara `schema_version`, `id`, `name`, `adapter_id` y, si corresponde, `parameters`. Los parámetros admiten enteros, decimales, booleanos, texto y opciones enumeradas. El catálogo valida tipos y límites antes de entregar los valores al adaptador. Las capacidades, como el ajuste y la admisión de variables exógenas, se consultan en la clase de Python registrada.

Este ejemplo inspecciona los manifiestos desde la raíz del repositorio.

```python
from pathlib import Path

from laboratorio.modelos.catalogo import cargar_catalogo

catalogo = cargar_catalogo(Path("configuraciones/modelos"))
for modelo in catalogo.modelos:
    print(modelo.manifiesto.nombre, modelo.manifiesto.validar_parametros(), modelo.motivo or "Disponible")
for incidencia in catalogo.incidencias:
    print(incidencia.archivo, incidencia.mensaje)
```

Cada llamada relee la carpeta. El registro incluido enlaza los manifiestos con **Naive** y **autorregresión lineal**, cuyo parámetro inicial es `rezagos = 1`.

Con el `catalogo` anterior y la `particion` del ejemplo de BTCUSDT, puedes obtener los pronósticos con una instancia nueva por modelo.

```python
for entrada in catalogo.modelos:
    if entrada.adaptador is None:
        continue
    modelo = entrada.adaptador()
    parametros = entrada.manifiesto.validar_parametros()
    if entrada.capacidades.fit_required:
        modelo.fit(particion.entrenamiento, objetivo="close", parametros=parametros)
    pronostico = modelo.predict(
        particion.entrenamiento, objetivo="close",
        fechas_futuras=particion.fechas_futuras, parametros=parametros,
    )
    print(entrada.manifiesto.nombre, pronostico.tolist())
```

Naive toma el último cierre histórico. La autorregresión estima una relación lineal con intercepto a partir de los rezagos de entrenamiento y reutiliza sus propias predicciones al avanzar por el horizonte. Los valores reales de `particion.observado` se reservan para calcular las métricas.

Para evaluar una configuración completa desde Python, llama a `ejecutar_experimento(configuracion, lectura, catalogo)` de `laboratorio.evaluacion.motor`. La función recibe una `ConfiguracionExperimento`, la `LecturaTabla` correspondiente y el catálogo vigente. Devuelve la serie observada, los pronósticos por modelo, las métricas, los estados y los tiempos.

## Cargar y repetir una ejecución guardada

Cada carpeta `data/ejecuciones/<run_id>/` contiene `config.json`, `environment.json`, `predictions.csv`, `results.json` y `manifest.json`. El manifiesto identifica la versión del esquema y los hashes de los artefactos. El CSV contiene las fechas, los valores de prueba y el pronóstico de cada modelo que terminó correctamente. Las ejecuciones se conservan localmente fuera de Git.

En Streamlit, abre **Laboratorio → Historial** y elige una ejecución por su fecha o identificador. Puedes consultar el gráfico, los valores por fecha, las métricas y los estados guardados, incluso en una sesión nueva. La consulta usa los resultados registrados y funciona desde la carpeta local de ejecuciones.

Desde la raíz del repositorio, este ejemplo consulta y repite una corrida de BTCUSDT. Usa el ID que muestra el panel y conserva los originales de T01 en su carpeta habitual.

```python
from pathlib import Path
from laboratorio.evaluacion.registro import RUTA_EJECUCIONES, cargar_ejecucion, repetir_ejecucion

raiz = Path.cwd()
directorio = raiz / RUTA_EJECUCIONES
run_id = "identificador mostrado en el panel"
original = cargar_ejecucion(run_id, directorio)
repetida = repetir_ejecucion(run_id, directorio, raiz_proyecto=raiz)
print(repetida.run_id, repetida.parent_run_id, repetida.cambios_entorno)
```

Para un archivo adjunto, pasa también `archivo_original=Path("archivo.csv").read_bytes()` con los bytes del archivo utilizado para la primera ejecución. El registro conserva su nombre y su SHA-256. Cada repetición verifica ese hash y escribe una carpeta nueva enlazada a la anterior.

## Organización

| Carpeta | Propósito |
| --- | --- |
| `app/` | Interfaz de Streamlit. El punto de entrada es `app/inicio.py`. |
| `src/laboratorio/fuentes/` | Lectura de CSV, TXT y XLSX, validación y preparación temporal. |
| `src/laboratorio/modelos/` | Contrato, catálogo y adaptadores Naive y autorregresión lineal. |
| `src/laboratorio/evaluacion/` | Configuración, comparación, métricas, registro y repetición de ejecuciones. |
| `configuraciones/modelos/` | Manifiestos JSON versionados con la identificación y los parámetros de cada modelo. |
| `data/` | Datos de trabajo locales, excluidos de Git. |

El panel de Streamlit integra la carga, la configuración, la comparación, el registro local y el historial de consulta. La repetición está disponible desde Python. La acción de repetir en Streamlit, la exportación y los agentes corresponden a incrementos posteriores.
