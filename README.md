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

## Organización

| Carpeta | Propósito |
| --- | --- |
| `app/` | Interfaz de Streamlit. |
| `src/laboratorio/fuentes/` | Adaptadores para TXT, CSV, Excel y bases de datos. |
| `src/laboratorio/modelos/` | Implementaciones de los modelos de predicción. |
| `src/laboratorio/evaluacion/` | Métricas, gráficos y comprobaciones de pronóstico. |
| `configuraciones/modelos/` | Un archivo TOML por modelo para declarar sus opciones. |
| `data/` | Datos de trabajo locales, excluidos de Git. |

Esta primera etapa prepara el entorno y las carpetas. La interfaz, la carga de datos y los modelos se implementarán en etapas posteriores.
