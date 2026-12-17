# Laboratorio virtual de series temporales

El proyecto desarrolla y valida un laboratorio reproducible para evaluar y comparar modelos de pronóstico de series temporales bajo condiciones experimentales comunes. La aplicación funciona localmente y acepta archivos con fechas y valores históricos, como los precios de cierre diario de un activo.

El laboratorio usa las observaciones hasta una fecha de corte para generar los pronósticos y los compara con los valores reales del período siguiente. Todos los modelos de una comparación se evalúan sobre las mismas fechas. La interfaz muestra los errores y tiempos de cada modelo y guarda la configuración y los resultados para consultar o repetir el experimento.

## Inicio rápido

### Preparar el entorno por primera vez

Si todavía no tienes `uv`, ejecuta el instalador de tu sistema. `uv` se puede instalar en un equipo sin Python. [Guía oficial de instalación de uv](https://docs.astral.sh/uv/getting-started/installation/)

**Windows (PowerShell)**

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**macOS o Linux**

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Abre una terminal nueva y comprueba la instalación con `uv --version`. Si te falta Python 3.12, instálalo desde esa terminal. [Guía de instalación de Python con uv](https://docs.astral.sh/uv/guides/install-python/#installing-a-specific-version)

```sh
uv python install 3.12
```

### Abrir el laboratorio

En la carpeta del repositorio que contiene `pyproject.toml`, ejecuta el siguiente comando. `uv` prepara el entorno e instala las dependencias fijadas en `uv.lock` si hace falta.

```sh
uv run --locked streamlit run app/inicio.py --server.address 127.0.0.1
```

Abre [el laboratorio](http://127.0.0.1:8501) y selecciona **Abrir laboratorio**. El entorno base incluye Naive y Autorregresión lineal.

## Ejecutar un experimento

1. En **Laboratorio → Experimento**, carga un CSV, TXT delimitado o XLSX. Revisa la vista previa y confirma las columnas de fecha y objetivo.
2. Elige el horizonte, el corte de entrenamiento y los modelos que quieras comparar. Para incorporar otro modelo desde el panel, usa **Agregar modelo**.
3. Pulsa **Preparar experimento** y luego **Ejecutar comparación**. La tabla muestra MAE, RMSE y los tiempos de cada modelo.

En **Resultados** puedes revisar el pronóstico y los errores por fecha de un modelo. En **Historial** puedes consultar los gráficos y las vistas CSV de una ejecución, o volver a correrla con **Repetir ejecución**. Si cargaste tus propios datos, adjunta de nuevo el archivo original y pulsa **Confirmar repetición**. Las ejecuciones se guardan localmente en `data/ejecuciones/`.

### Probar con la serie de ejemplo

Sigue los pasos anteriores con la [serie de ejemplo](ejemplos/serie-demo.csv). Usa `fecha` y `close`, un horizonte de **7 observaciones** y el corte del **21/01/2026 UTC**. Con **Naive** y **Autorregresión lineal** de **1 rezago**, el MAE esperado es **8** y **aproximadamente 0**, respectivamente.

Si cuentas con los [archivos originales de BTCUSDT del proyecto](REGISTRO_DE_CAMBIOS.md#dataset-aprobado-y-verificado-para-la-sección-43), el panel ofrece **BTCUSDT · T01** como fuente.
