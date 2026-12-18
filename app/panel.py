"""Panel de trabajo para preparar un experimento en Streamlit."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import replace
from datetime import UTC
from hashlib import sha256
from importlib.util import find_spec
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pandas as pd
import streamlit as st
from streamlit.delta_generator import DeltaGenerator
from diagnostico_temporal_ui import configurar_busqueda_p5, mostrar_diagnostico

from evaluacion_temporal_ui import mostrar_historial_temporal
from laboratorio.evaluacion.configuracion import (
    ConfiguracionExperimento, ConfiguracionOptuna, FuenteExperimento, ModeloConfigurado,
)
from laboratorio.evaluacion.exportacion import exportar_metricas_csv, exportar_pronosticos_csv, unidad_objetivo
from laboratorio.evaluacion.metricas import POLITICA_ACIERTO, calcular_aciertos
from laboratorio.evaluacion.motor import ResultadoExperimento, ResultadoModelo, ejecutar_experimento
from laboratorio.evaluacion.optimizacion import limite_rezagos_optuna, ventanas_optuna
from laboratorio.evaluacion.registro import (
    EjecucionRegistrada, ErrorRegistro, ResumenEjecucion, RUTA_EJECUCIONES, cargar_ejecucion,
    cargar_resultado_acierto, guardar_ejecucion, guardar_resultado_acierto, listar_ejecuciones, repetir_ejecucion,
)
from laboratorio.evaluacion.registro_temporal import RUTA_BACKTESTS
from laboratorio.evaluacion.seguimiento_mlflow import ErrorSeguimiento, RUTA_MLFLOW, enlace_publicacion, publicar_ejecucion
from laboratorio.fuentes.binance import RUTA_BTCUSDT_T01, calendario_btcusdt_t01, leer_btcusdt_t01
from laboratorio.fuentes.inferencia import (
    FORMATOS_FECHA, NOMBRES_FECHA, NOMBRES_OBJETIVO, columna_numerica, contiene_serie_temporal,
    formatos_fecha_probables, primera_hoja_de_serie, simbolos_decimales, tiene_encabezado, unidad_epoch_probable,
)
from laboratorio.fuentes.lectura import (
    ErrorLectura, LecturaTabla, OpcionesLectura, detectar_codificacion, detectar_separador, leer_tabla,
    muestrear_delimitado, muestrear_hojas_excel,
)
from laboratorio.fuentes.preparacion import ParticionTemporal, frecuencia_inferida, particionar_serie
from laboratorio.fuentes.validacion import UnidadFecha, ValidacionSerie, validar_serie
from laboratorio.modelos.catalogo import ModeloCatalogado, cargar_catalogo
from laboratorio.modelos.contrato import ValorParametro
from laboratorio.modelos.darts import describir_modelo_darts, listar_modelos_darts
from laboratorio.modelos.deepar import DeepAR, validar_historial_deepar
from laboratorio.modelos.importacion import (
    FORMATOS_IMPORTACION, describir_modelo_tabular, guardar_variante, importar_modelo, preparar_configuracion,
)
from laboratorio.modelos.kronos import CAMPOS_PRECIO, KronosMini, validar_asignacion_kronos
from laboratorio.modelos.manifiesto import ManifiestoModelo, ParametroModelo, leer_json_manifiesto
from laboratorio.modelos.paquetes import describir_paquete, instalar_paquete
from laboratorio.modelos.referencia import AutorregresionLineal, validar_historial_autorregresivo

RAIZ = Path(__file__).resolve().parents[1]
RUTA_CATALOGO = RAIZ / "configuraciones" / "modelos"
CLAVE_CONFIRMACION = "configuracion_experimento"
CLAVE_RESULTADO = "resultado_experimento"
CLAVE_EJECUCION = "ejecucion_registrada"
CLAVE_HISTORIAL = "ejecucion_historial"
CLAVE_RESULTADOS = "ejecucion_resultados"
CLAVE_VISTA_LABORATORIO = "vista_laboratorio"
CLAVE_REPETICION = "repeticion_reciente"
ETIQUETA_ARCHIVO = "Archivo local"
ETIQUETA_BTCUSDT = "BTCUSDT · T01"
SEPARADORES = {"Coma": ",", "Punto y coma": ";", "Tabulador": "\t", "Barra vertical": "|"}
ETIQUETAS_KRONOS = {
    "open": "Apertura", "high": "Máximo", "low": "Mínimo", "close": "Cierre", "volume": "Volumen", "amount": "Monto",
}
UNIDADES_FECHA: dict[str, UnidadFecha] = {
    "Segundos": "s", "Milisegundos": "ms", "Microsegundos": "us", "Nanosegundos": "ns",
}


def clave_de(*componentes: object) -> str:
    return sha256(repr(componentes).encode("utf-8")).hexdigest()[:20]


def leer_fuente() -> tuple[FuenteExperimento, LecturaTabla] | None:
    directorio = RAIZ / RUTA_BTCUSDT_T01
    fuentes = [ETIQUETA_ARCHIVO]
    if (directorio / "SHA256SUMS").is_file():
        fuentes.append(ETIQUETA_BTCUSDT)
    fuente = st.radio("Fuente", fuentes, horizontal=True, key=f"fuente-{len(fuentes)}")
    try:
        if fuente == ETIQUETA_BTCUSDT:
            return "btcusdt_t01", leer_btcusdt_t01(directorio)

        archivo = st.file_uploader("Cargar archivo", type=["csv", "txt", "xlsx"], key="archivo_serie")
        if archivo is None:
            return None
        contenido = archivo.getvalue()
        formato = Path(archivo.name).suffix[1:].lower()
        clave = clave_de(archivo.name, sha256(contenido).hexdigest())
        with st.expander("Formato del archivo"):
            opciones = seleccionar_formato(contenido, formato, clave)
        return "archivo", leer_tabla(contenido, formato, opciones, nombre=archivo.name)
    except ErrorLectura as error:
        st.error(str(error))
        return None


def seleccionar_formato(contenido: bytes, formato: str, clave: str) -> OpcionesLectura:
    hoja = 0
    separador = ","
    codificacion = "utf-8-sig"
    if formato == "xlsx":
        hojas = muestrear_hojas_excel(contenido)
        if not hojas:
            raise ErrorLectura("El libro XLSX debe contener al menos una hoja de cálculo.")
        sugerida = primera_hoja_de_serie(hojas)
        hoja = st.selectbox("Hoja", list(hojas), index=list(hojas).index(sugerida), key=f"hoja-{clave}")
        muestra = hojas[hoja]
    else:
        opcion = st.selectbox(
            "Separador", ("Automático", *SEPARADORES), key=f"separador-{clave}",
            help="Carácter que divide las columnas del archivo. Usa el modo manual si necesitas indicar un separador específico.",
        )
        opcion_codificacion = st.selectbox(
            "Codificación", ("Automática", "utf-8-sig", "utf-16", "cp1252", "latin-1"), key=f"codificacion-{clave}",
        )
        codificacion = detectar_codificacion(contenido) if opcion_codificacion == "Automática" else opcion_codificacion
    decimal = st.selectbox("Separador decimal", ("Automático", ".", ","), key=f"decimal-{clave}")
    encabezado = st.selectbox("Encabezado", ("Automático", "Con encabezado", "Sin encabezado"), key=f"encabezado-{clave}")
    if formato != "xlsx":
        if opcion == "Automático":
            separador = detectar_separador(
                contenido, SEPARADORES.values(), codificacion=codificacion, criterio_empate=contiene_serie_temporal,
            )
            etiqueta = next(nombre for nombre, valor in SEPARADORES.items() if valor == separador)
            st.caption(f"Separador detectado: {etiqueta}.")
        else:
            separador = SEPARADORES[opcion]
        muestra = muestrear_delimitado(contenido, separador, codificacion)

    con_encabezado = tiene_encabezado(muestra) if encabezado == "Automático" else encabezado == "Con encabezado"
    columnas = None
    if not con_encabezado:
        predeterminados = ", ".join(f"Columna {indice + 1}" for indice in range(len(muestra.columns)))
        nombres = st.text_input("Nombres de columnas separados por coma", value=predeterminados,
                                key=f"nombres-{clave}-{hoja}-{separador}")
        columnas = tuple(nombre.strip() for nombre in nombres.split(","))

    if decimal == "Automático":
        datos = muestra.iloc[1:] if con_encabezado else muestra
        simbolos = simbolos_decimales(datos)
        if len(simbolos) > 1:
            raise ErrorLectura("La muestra contiene números con punto decimal y otros con coma decimal. Elige el símbolo que usa el objetivo.")
        decimal = next(iter(simbolos), ".")
    if formato == "xlsx":
        st.caption(f"Hoja: {hoja} · Decimal: {decimal}")
    else:
        st.caption(f"Codificación: {codificacion} · Decimal: {decimal}")
    return OpcionesLectura(separador, codificacion, decimal, hoja, columnas)


def columna_conocida(columnas: list[str], nombres: tuple[str, ...]) -> str | None:
    por_nombre = {columna.strip().casefold(): columna for columna in columnas}
    return next((por_nombre[nombre] for nombre in nombres if nombre in por_nombre), None)


def etiquetas_columnas(columnas: Iterable[str]) -> dict[str, str]:
    etiquetas = {columna: columna[:1].upper() + columna[1:] for columna in columnas}
    repeticiones = Counter(etiquetas.values())
    return {columna: etiqueta if repeticiones[etiqueta] == 1 else columna for columna, etiqueta in etiquetas.items()}


def seleccionar_variables(
    tabla: pd.DataFrame, clave: str, btcusdt: bool,
) -> tuple[str, str, str, UnidadFecha | None] | None:
    columnas = list(tabla.columns)
    etiquetas = etiquetas_columnas(columnas)
    muestra = tabla.head(30)
    formatos = {columna: formatos_fecha_probables(muestra[columna]) for columna in columnas}
    fechas = [columna for columna in columnas if formatos[columna]]
    fecha_sugerida = columna_conocida(columnas, NOMBRES_FECHA)
    if fecha_sugerida is None and len(fechas) == 1:
        fecha_sugerida = fechas[0]
    fecha = st.selectbox("Columna de fecha", columnas, key=f"fecha-{clave}", format_func=etiquetas.__getitem__,
                         index=columnas.index(fecha_sugerida) if fecha_sugerida else None,
                         placeholder="Elige la columna con las fechas")
    if fecha is None:
        return None

    objetivos = [columna for columna in columnas if columna != fecha]
    numericas = [columna for columna in objetivos if columna_numerica(muestra[columna]) and not formatos[columna]]
    objetivo_sugerido = columna_conocida(objetivos, NOMBRES_OBJETIVO)
    if objetivo_sugerido is None and len(numericas) == 1:
        objetivo_sugerido = numericas[0]
    objetivo = st.selectbox("Variable objetivo", objetivos, key=f"objetivo-{clave}-{fecha}",
                            format_func=etiquetas.__getitem__, placeholder="Elige la variable que quieres evaluar",
                            index=objetivos.index(objetivo_sugerido) if objetivo_sugerido else None)
    if objetivo is None:
        return None

    if btcusdt and fecha in {"fecha", "fecha_cierre"}:
        st.caption("Formato de fecha: timestamp Unix en microsegundos.")
        return fecha, objetivo, "ISO8601", "us"

    unidad = unidad_epoch_probable(muestra[fecha]) if columna_conocida([fecha], NOMBRES_FECHA) else None
    opciones = {**FORMATOS_FECHA, "Unix / Epoch": "ISO8601"}
    if formatos[fecha]:
        candidatos = formatos[fecha]
        indice = list(FORMATOS_FECHA.values()).index(candidatos[0]) if len(candidatos) == 1 else None
    else:
        indice = list(opciones).index("Unix / Epoch") if unidad else 0
    opcion = st.selectbox("Formato de fecha", list(opciones), index=indice, key=f"formato-fecha-{clave}-{fecha}",
                          placeholder="Confirma el orden de día y mes")
    if opcion is None:
        st.info("Las fechas admiten más de una interpretación. Confirma el orden de día y mes.")
        return None
    if opcion == "Unix / Epoch":
        indice_unidad = list(UNIDADES_FECHA.values()).index(unidad) if unidad else 0
        unidad = UNIDADES_FECHA[st.selectbox("Unidad del timestamp", list(UNIDADES_FECHA), index=indice_unidad,
                                           key=f"unidad-{clave}-{fecha}")]
    else:
        unidad = None
    st.caption("Las fechas del panel se muestran en UTC.")
    return fecha, objetivo, opciones[opcion], unidad


def ajustar_parametro(parametro: ParametroModelo, clave: str) -> ValorParametro:
    etiquetas = {
        "rezagos": "Rezagos", "tendencia": "Tendencia", "neuronas": "Neuronas", "epocas": "Épocas", "semilla": "Semilla",
        "ventana_contexto": "Ventana máxima de contexto",
        "theta": "Theta", "lags": "Rezagos", "seasonality_period": "Período estacional", "season_mode": "Modo estacional",
        "n_estimators": "Número de árboles", "max_depth": "Profundidad máxima", "random_state": "Semilla",
        "min_train_length": "Longitud mínima de entrenamiento", "output_chunk_length": "Longitud del bloque de salida",
        "multi_models": "Modelo por paso",
    }
    etiqueta = etiquetas.get(parametro.nombre, parametro.nombre.replace("_", " ").capitalize()
                             if parametro.admite_nulo or parametro.requerido else parametro.nombre)
    valor = parametro.predeterminado
    ayuda = "Campo obligatorio." if parametro.requerido else None
    if parametro.tipo == "bool":
        if parametro.requerido or parametro.admite_nulo:
            return st.selectbox(etiqueta, (True, False), index=None if valor is None else int(not valor),
                                format_func=lambda opcion: "Sí" if opcion else "No", key=clave, help=ayuda)
        return st.checkbox(etiqueta, value=valor, key=clave)
    if parametro.tipo == "enum":
        indice = None if valor is None else parametro.opciones.index(valor)
        return st.selectbox(etiqueta, parametro.opciones, index=indice, key=clave, help=ayuda)
    if parametro.tipo == "str":
        return st.text_input(etiqueta, value=valor, key=clave, help=ayuda)

    # Los controles numéricos del navegador representan enteros exactos hasta 2**53 - 1.
    if parametro.tipo == "int" and any(
        numero is not None and abs(numero) >= 2**53
        for numero in (valor, parametro.minimo, parametro.maximo)
    ):
        texto = st.text_input(etiqueta, value=None if valor is None else str(valor), key=clave, help=ayuda)
        if (parametro.requerido or parametro.admite_nulo) and not texto:
            return None
        try:
            return int(texto)
        except ValueError as error:
            raise ValueError(f"Introduce un número entero en '{etiqueta}'.") from error
    paso = 1 if parametro.tipo == "int" else 0.01
    return st.number_input(etiqueta, min_value=parametro.minimo, max_value=parametro.maximo,
                           value=valor, step=paso, key=clave, help=ayuda)


def seleccionar_modelos(motivo_kronos: str | None) -> list[ModeloCatalogado]:
    st.button("Actualizar catálogo", key="actualizar_catalogo")
    try:
        catalogo = cargar_catalogo(RUTA_CATALOGO)
    except OSError:
        st.warning("No se pudo leer la carpeta configuraciones/modelos.")
        return []

    for incidencia in catalogo.incidencias:
        st.warning(f"{incidencia.archivo} · {incidencia.mensaje}")
    disponibles = {}
    for modelo in catalogo.modelos:
        if modelo.adaptador is None:
            st.caption(f"{modelo.manifiesto.nombre} · {modelo.motivo}")
        elif modelo.adaptador is KronosMini and motivo_kronos is not None:
            st.caption(f"{modelo.manifiesto.nombre} · {motivo_kronos}")
        else:
            disponibles[modelo.manifiesto.id] = modelo
    if not disponibles:
        st.warning("El catálogo no contiene modelos disponibles.")
        return []

    clave = "modelos_elegidos"
    predeterminados = [modelo for modelo in ("naive", "ar_lineal") if modelo in disponibles]
    elegidos = st.session_state.get(clave, predeterminados)
    compatibles = [modelo for modelo in elegidos if modelo in disponibles]
    if clave not in st.session_state or compatibles != elegidos:
        st.session_state[clave] = compatibles
    seleccion = st.multiselect(
        "Modelos a comparar", list(disponibles), key=clave,
        format_func=lambda id_modelo: disponibles[id_modelo].manifiesto.nombre,
    )
    return [disponibles[modelo] for modelo in seleccion]


def seleccionar_columnas_kronos(columnas: list[str], objetivo: str, clave: str) -> tuple[tuple[str, str], ...]:
    sugeridas = {}
    for campo, etiqueta in ETIQUETAS_KRONOS.items():
        nombres = (campo, etiqueta.casefold())
        coincidencias = [columna for columna in columnas if columna.strip().casefold() in nombres]
        sugeridas[campo] = coincidencias[0] if len(coincidencias) == 1 else None

    precios_sugeridos = [sugeridas[campo] for campo in CAMPOS_PRECIO]
    debe_configurar = None in precios_sugeridos or objetivo not in precios_sugeridos
    asignacion = {}
    with st.expander("Columnas de Kronos-mini", expanded=debe_configurar):
        st.caption("Asigna las columnas de las velas. La variable objetivo debe corresponder a uno de los cuatro precios.")
        for campo, etiqueta in ETIQUETAS_KRONOS.items():
            opcional = campo not in CAMPOS_PRECIO
            opciones = [None, *columnas] if opcional else columnas
            sugerida = sugeridas[campo]
            columna = st.selectbox(
                f"{etiqueta} (opcional)" if opcional else etiqueta, opciones,
                index=opciones.index(sugerida) if sugerida in opciones else None,
                format_func=lambda valor: "Sin asignar" if valor is None else valor,
                key=f"kronos-{campo}-{clave}", placeholder="Elige una columna",
            )
            if columna is not None:
                asignacion[campo] = columna
    try:
        validar_asignacion_kronos(asignacion, columnas, objetivo)
    except ValueError as error:
        st.info(str(error))
        return ()
    return tuple(asignacion.items())


def mostrar_alta_modelo() -> None:
    with st.expander("Agregar modelo"):
        modo = st.radio("Método de ingreso", ("Importar archivo", "Ingresar manualmente"), horizontal=True)
        if modo == "Ingresar manualmente":
            mostrar_formulario_modelo()
        else:
            mostrar_importacion_modelo()


def mostrar_importacion_modelo() -> None:
    archivo = st.file_uploader(
        "Archivo del modelo", type=[*FORMATOS_IMPORTACION, "json", "zip"], key="archivo_modelo",
        help="TXT, CSV, XLSX y JSON para configuraciones. ZIP con modelo.json y adaptador.py para un modelo propio.",
    )
    if archivo is None:
        st.button("Importar al catálogo", key="importar_modelo", disabled=True)
        return

    formato = Path(archivo.name).suffix.lower()
    contenido = archivo.getvalue()
    try:
        if formato == ".zip":
            base, trae_pesos = describir_paquete(contenido)
        else:
            base = leer_json_manifiesto(contenido) if formato == ".json" else describir_modelo_tabular(contenido, formato)
            base = preparar_configuracion(base, RUTA_CATALOGO)
    except (OSError, ValueError) as error:
        st.error(str(error))
        return
    if formato == ".json":
        mostrar_formulario_configuracion(base, importar=True)
        return

    huella = sha256(contenido).hexdigest()
    st.markdown(f"**{base.nombre}**")
    valores, errores = controles_de_modelo(base, f"archivo-{huella}")
    cambios = {
        parametro.nombre: valores[parametro.nombre] for parametro in base.parametros
        if parametro.nombre in valores and valores[parametro.nombre] != parametro.predeterminado
    }
    for error in errores:
        st.warning(error)
    autorizado = True
    if formato == ".zip":
        if trae_pesos:
            st.caption("El paquete declara un archivo de pesos preentrenados.")
        autorizado = st.checkbox(
            "Confío en el código Python del paquete y autorizo su ejecución",
            key=f"autorizar_paquete-{huella}",
        )
    if not st.button("Importar al catálogo", key="importar_modelo", disabled=not autorizado or bool(errores)):
        return
    opciones = {"valores": cambios} if cambios else {}
    try:
        if formato == ".zip":
            manifiesto, ruta = instalar_paquete(contenido, RUTA_CATALOGO, **opciones)
            catalogo = cargar_catalogo(RUTA_CATALOGO)
            modelo = next((entrada for entrada in catalogo.modelos if entrada.manifiesto.id == manifiesto.id), None)
            if modelo is None or modelo.adaptador is None:
                detalle = modelo.motivo if modelo is not None else "Revisa los avisos del catálogo."
                st.warning(f"Paquete guardado. El modelo aún no está disponible. {detalle}")
                return
        else:
            _, ruta = importar_modelo(contenido, formato, RUTA_CATALOGO, **opciones)
    except ValueError as error:
        st.error(str(error))
    except OSError:
        st.error("No se pudo guardar el modelo en la carpeta del catálogo.")
    else:
        st.success("Modelo importado al catálogo.")
        st.caption(f"Archivo generado · {ruta.name}")


def mostrar_formulario_modelo() -> None:
    fuentes = ("Biblioteca Darts", "Catálogo local")
    fuente = st.selectbox("Origen del modelo", fuentes, index=0 if find_spec("darts") else 1, key="origen_modelo_manual")
    if fuente == "Biblioteca Darts":
        try:
            nombres = listar_modelos_darts()
            nombre = st.selectbox(
                "Modelo de Darts", nombres, index=None, placeholder="Busca por nombre", key="modelo_darts_nuevo",
            )
            if nombre is None:
                return
            with st.spinner("Consultando los parámetros del modelo…"):
                ficha = describir_modelo_darts(nombre)
        except ValueError as error:
            st.info(str(error))
            return
        if ficha.opciones_avanzadas:
            st.caption("Las opciones avanzadas sin controles conservan la configuración de Darts.")
        mostrar_formulario_configuracion(ficha.manifiesto)
        return

    try:
        catalogo = cargar_catalogo(RUTA_CATALOGO)
    except OSError:
        st.error("No se pudo leer la carpeta del catálogo.")
        return

    bases = {}
    for modelo in catalogo.modelos:
        if modelo.adaptador is None or modelo.manifiesto.origen is not None:
            continue
        propio = modelo.manifiesto.id_adaptador
        if propio not in bases or modelo.es_base:
            bases[propio] = modelo
    if not bases:
        st.info("Instala un adaptador disponible para crear una configuración.")
        return

    clave_tipo = "tipo_modelo_manual"
    actual = st.session_state.get(clave_tipo)
    if actual is not None and actual not in bases:
        st.session_state[clave_tipo] = None
    elegido = st.selectbox(
        "Tipo de modelo", options=list(bases), index=None, placeholder="Selecciona un modelo",
        format_func=lambda clave: bases[clave].manifiesto.nombre, key=clave_tipo,
    )
    if elegido is None:
        return
    modelo = bases[elegido]
    pesos = None
    if modelo.capacidades is not None and modelo.capacidades.usa_pesos_preentrenados:
        pesos = modelo.ruta_pesos.name if modelo.ruta_pesos else "Checkpoint definido por el adaptador"
    mostrar_formulario_configuracion(modelo.manifiesto, pesos=pesos)


def controles_de_modelo(base: ManifiestoModelo, clave: str) -> tuple[dict[str, ValorParametro], list[str]]:
    if not base.parametros:
        st.caption("Este modelo no tiene parámetros ajustables.")
    valores = {}
    errores = []
    for parametro in base.parametros:
        try:
            valores[parametro.nombre] = ajustar_parametro(parametro, f"alta-parametro-{clave}-{parametro.nombre}")
        except ValueError as error:
            errores.append(str(error))
    return valores, errores


def mostrar_formulario_configuracion(
    base: ManifiestoModelo, *, pesos: str | None = None, importar: bool = False,
) -> None:
    clave = clave_de(base)
    with st.form(f"alta_modelo-{clave}"):
        nombre = st.text_input("Nombre del modelo", value=base.nombre if importar or base.origen else "")
        identificador = st.text_input(
            "Identificador", value=base.id if importar else "",
            help="Usa un identificador diferente al de los modelos del catálogo.",
        )
        valores, errores = controles_de_modelo(base, clave)
        if pesos:
            st.caption(f"Pesos preentrenados · {pesos}")
        guardar = st.form_submit_button("Guardar en el catálogo")
    for error in errores:
        st.warning(error)
    if not guardar or errores:
        return
    try:
        opciones = {"prefijo": "importado"} if importar else {}
        _, ruta = guardar_variante(base, identificador, nombre, valores, RUTA_CATALOGO, **opciones)
    except ValueError as error:
        st.error(str(error))
    except OSError:
        st.error("No se pudo guardar el modelo en la carpeta del catálogo.")
    else:
        st.success("Modelo guardado en el catálogo.")
        st.caption(f"Archivo generado · {ruta.name}")


def configurar_optuna(filas: int, horizonte: int, clave: str) -> ConfiguracionOptuna | None:
    if find_spec("optuna") is None:
        st.caption("Optuna está disponible al iniciar el perfil de CPU con el extra optuna.")
        return None
    if not st.toggle("Ajustar rezagos con Optuna", key=f"usar-optuna-{clave}"):
        return None

    limite = limite_rezagos_optuna(filas, horizonte)
    if not limite:
        raise ValueError(f"Optuna requiere al menos {horizonte + 3} observaciones de entrenamiento.")
    estrategia = st.radio("Estrategia de búsqueda", ["grilla", "tpe"], horizontal=True, key=f"estrategia-optuna-{clave}",
                           format_func={"grilla": "Grilla", "tpe": "TPE"}.get)
    maximo = st.number_input(
        "Máximo de rezagos", min_value=1, max_value=limite, value=min(7, limite), key=f"rezagos-optuna-{clave}-{limite}",
    )
    ensayos = (
        st.number_input("Número de ensayos", min_value=1, value=12, key=f"ensayos-optuna-{clave}")
        if estrategia == "tpe" else None
    )
    limite_segundos = st.number_input("Límite de Optuna en segundos (opcional)", min_value=1, value=None,
                                     key=f"tiempo-optuna-{clave}")
    st.caption(f"{maximo if ensayos is None else ensayos} ensayos · MAE en "
               f"{ventanas_optuna(filas, horizonte)} ventanas anteriores al corte.")
    return ConfiguracionOptuna(estrategia, maximo, ensayos, timeout_segundos=limite_segundos)


def parametrizar_modelos(
    modelos: list[ModeloCatalogado], filas_entrenamiento: int, horizonte: int,
    columnas_vela: tuple[tuple[str, str], ...],
) -> tuple[tuple[ModeloConfigurado, ...], tuple[tuple[str, str], ...]]:
    configurados = []
    exclusiones = []
    for modelo in modelos:
        manifiesto = modelo.manifiesto
        st.markdown(f"**{manifiesto.nombre}**")
        if not manifiesto.parametros:
            st.caption("Sin parámetros ajustables.")
        clave = clave_de(manifiesto)
        automatico = modelo.adaptador is DeepAR and st.toggle("Ajuste automático", value=True, key=f"auto-{clave}")
        try:
            optuna = configurar_optuna(filas_entrenamiento, horizonte, clave) if modelo.adaptador is AutorregresionLineal else None
            if automatico:
                st.caption("Elige épocas y rezagos por MAE en ventanas anteriores al corte.")
                valores = {}
            elif optuna is not None:
                valores = {"rezagos": 1}
            else:
                valores = {
                    parametro.nombre: ajustar_parametro(parametro, f"parametro-{clave}-{parametro.nombre}")
                    for parametro in manifiesto.parametros
                }
            valores = manifiesto.validar_parametros(valores)
        except ValueError as error:
            st.warning(str(error))
            continue
        try:
            if modelo.adaptador is DeepAR:
                validar_historial_deepar(filas_entrenamiento, horizonte, automatico=automatico)
            if modelo.adaptador is AutorregresionLineal:
                validar_historial_autorregresivo(filas_entrenamiento, valores)
        except ValueError as error:
            st.warning(str(error))
            exclusiones.append((manifiesto.id, str(error)))
        configurados.append(ModeloConfigurado(
            manifiesto, tuple(valores.items()), ajuste_automatico=automatico, optuna=optuna,
            columnas_asignadas=columnas_vela if modelo.adaptador is KronosMini else (),
            busqueda_temporal=configurar_busqueda_p5(manifiesto, clave),
        ))
    return tuple(configurados), tuple(exclusiones)


def fecha_visible(fecha: pd.Timestamp) -> str:
    return fecha.strftime("%d/%m/%Y") if fecha == fecha.normalize() else fecha.isoformat(sep=" ")


def mostrar_grafico(tabla: pd.DataFrame, fecha: str, objetivo: str, particion: ParticionTemporal | None) -> None:
    etiqueta = etiquetas_columnas(tabla.columns)[objetivo]
    datos = pd.DataFrame({"fecha": tabla[fecha], "valor": tabla[objetivo]})
    x = {"field": "fecha", "type": "temporal", "scale": {"type": "utc"}}
    y = {"field": "valor", "type": "quantitative", "title": etiqueta, "scale": {"zero": False}}
    capas = []
    if particion is not None:
        corte = particion.corte.isoformat()
        fin_prueba = particion.fechas_futuras[-1].isoformat()
        capas.append({
            "data": {"values": [{"inicio": corte, "fin": fin_prueba}]},
            "mark": {"type": "rect", "color": "#D6EEEB", "opacity": 0.75},
            "encoding": {"x": {**x, "field": "inicio"}, "x2": {"field": "fin"}},
        })
    capas.append({
        "mark": {"type": "line", "color": "#08756D", "point": len(tabla) == 1},
        "encoding": {
            "x": {**x, "title": "Fecha (UTC)"}, "y": y,
            "tooltip": [{**x, "title": "Fecha (UTC)"}, y],
        },
    })
    if particion is not None:
        capas.append({
            "data": {"values": [{"fecha": corte}]},
            "mark": {"type": "rule", "color": "#446168", "strokeDash": [5, 4]},
            "encoding": {"x": x},
        })
    st.vega_lite_chart(datos, {"layer": capas, "height": 330}, width="stretch",
                       alt=f"Serie temporal de {etiqueta} en UTC")


def mostrar_calidad(lectura: LecturaTabla, validacion: ValidacionSerie | None) -> None:
    with st.container(border=True):
        st.subheader("Calidad de los datos")
        st.write(f"{len(lectura.tabla)} observaciones · {len(lectura.tabla.columns)} columnas")
        if validacion is not None:
            if validacion.incidencias:
                for incidencia in validacion.incidencias:
                    detalle = f" Ejemplos: {', '.join(incidencia.ejemplos)}." if incidencia.ejemplos else ""
                    st.error(f"{incidencia.mensaje} Casos: {incidencia.cantidad}.{detalle}")
            else:
                st.success("Fechas válidas y únicas. Objetivo numérico y finito.")
                if validacion.reordenada:
                    st.info("Las observaciones se ordenaron cronológicamente.")
                if validacion.filas_omitidas:
                    st.info(f"Se usan {len(validacion.tabla)} observaciones consecutivas del tramo más reciente. "
                            f"Quedan fuera {validacion.filas_omitidas} filas del archivo original.")

            if validacion.calendario_verificado and not validacion.incidencias:
                st.caption("Calendario diario UTC de T01 verificado.")
            if not validacion.calendario_verificado:
                st.caption("Sin calendario de referencia para comprobar fechas faltantes.")

        with st.expander("Vista previa del archivo", expanded=validacion is None or validacion.tabla is None):
            st.dataframe(lectura.tabla.head(12), hide_index=True, width="stretch")
            st.caption(f"Primeras {min(len(lectura.tabla), 12)} filas · {lectura.nombre}")


def mostrar_serie(tabla: pd.DataFrame, fecha: str, objetivo: str, particion: ParticionTemporal | None) -> None:
    with st.container(border=True):
        st.subheader("Vista previa y corte")
        fechas = pd.DatetimeIndex(tabla[fecha], freq="infer")
        frecuencia = fechas.freqstr
        etiquetas = {"D": "Diaria", "h": "Horaria", "min": "Cada minuto", "s": "Cada segundo"}
        st.caption(f"{fecha_visible(fechas[0])} al {fecha_visible(fechas[-1])} · UTC")
        st.caption(f"Frecuencia observada: {etiquetas.get(frecuencia, frecuencia) or 'sin frecuencia regular identificada'}")
        if particion is not None:
            entrenamiento, prueba = st.columns(2)
            entrenamiento.metric("Entrenamiento", len(particion.entrenamiento))
            prueba.metric("Prueba", len(particion.observado))
        mostrar_grafico(tabla, fecha, objetivo, particion)
        if particion is not None:
            inicio, fin = particion.fechas_futuras[[0, -1]]
            periodo = fecha_visible(inicio) if inicio == fin else f"{fecha_visible(inicio)} al {fecha_visible(fin)}"
            st.caption(f"Corte: {fecha_visible(particion.corte)} UTC · Prueba sombreada: {periodo} UTC")


def invalidar_experimento() -> None:
    st.session_state.pop(CLAVE_CONFIRMACION, None)
    st.session_state.pop(CLAVE_RESULTADO, None)
    st.session_state.pop(CLAVE_EJECUCION, None)


def preparar_experimento(configuracion: ConfiguracionExperimento | None, lectura: LecturaTabla) -> None:
    if st.session_state.get(CLAVE_CONFIRMACION) != configuracion:
        invalidar_experimento()
    confirmar = st.button("Preparar experimento", type="primary", disabled=configuracion is None, key="preparar")
    if confirmar and configuracion is not None:
        ejecutar_comparacion(configuracion, lectura)
    if CLAVE_RESULTADO in st.session_state:
        st.button(
            "Ver resultados de la comparación", key="resultados-experimento",
            on_click=abrir_ejecucion_en, args=("Resultados", CLAVE_RESULTADOS, st.session_state.get(CLAVE_EJECUCION)),
        )


def ejecutar_comparacion(configuracion: ConfiguracionExperimento, lectura: LecturaTabla) -> None:
    invalidar_experimento()
    try:
        with st.spinner("Ejecutando la comparación…"):
            catalogo = cargar_catalogo(RUTA_CATALOGO)
            resultado = ejecutar_experimento(configuracion, lectura, catalogo)
    except OSError:
        st.error("No se pudo leer el catálogo de modelos. Actualiza el catálogo e inténtalo de nuevo.")
        return
    except ValueError as error:
        st.error(str(error))
        return

    st.session_state[CLAVE_CONFIRMACION] = configuracion
    st.session_state[CLAVE_RESULTADO] = resultado
    try:
        ejecucion = guardar_ejecucion(resultado, RAIZ / RUTA_EJECUCIONES, raiz_proyecto=RAIZ)
    except ErrorRegistro as error:
        st.warning(str(error))
    else:
        st.session_state[CLAVE_EJECUCION] = ejecucion.run_id


def mostrar_comparacion(
    resultado: ResultadoExperimento, *, run_id: str | None = None, graficos: bool = False,
    tolerancia_pct: float | None = None,
) -> None:
    estados = {"success": "Evaluado", "failed": "Fallido", "skipped": "No compatible o no disponible"}
    config = resultado.configuracion
    unidad = unidad_objetivo(config) or "unidad original sin declarar"
    frecuencia = config.frecuencia
    if frecuencia is None and len(resultado.observado) >= 3:
        frecuencia = frecuencia_inferida(resultado.observado.index)
    nombres = Counter(modelo.modelo.manifiesto.nombre for modelo in resultado.modelos)
    filas = []
    with st.container(border=True):
        st.subheader("Comparación de modelos")
        for modelo in resultado.modelos:
            manifiesto = modelo.modelo.manifiesto
            nombre = manifiesto.nombre
            if graficos and nombres[nombre] > 1:
                nombre = f"{nombre} ({manifiesto.id})"
            metricas = modelo.metricas
            fila = {
                "Modelo": nombre,
                "Estado": estados[modelo.estado],
                "MAE": metricas.mae if metricas else None,
                "RMSE": metricas.rmse if metricas else None,
            }
            if tolerancia_pct is not None:
                conteo = None
                if modelo.pronostico is not None:
                    aciertos = calcular_aciertos(resultado.observado, modelo.pronostico, tolerancia_pct)
                    porcentaje = f"{aciertos.porcentaje:.1f}".replace(".", ",")
                    conteo = f"{aciertos.aciertos} de {aciertos.total} ({porcentaje} %)"
                fila[f"Dentro del margen relativo del {tolerancia_pct:g} %"] = conteo
            fila["Ajuste (s)"] = modelo.tiempos.ajuste_segundos
            fila["Inferencia (s)"] = modelo.tiempos.inferencia_segundos
            if any(m.tiempos.carga_pesos_segundos is not None for m in resultado.modelos):
                fila["Carga incluida (s)"] = modelo.tiempos.carga_pesos_segundos
            filas.append(fila)
            if modelo.motivo:
                st.warning(f"{nombre} · {modelo.motivo}")
            for aviso in modelo.diagnostico.get("avisos", ()):
                st.warning(f"{nombre} · {aviso}")
        st.dataframe(filas, hide_index=True, width="stretch")
        if tolerancia_pct is not None:
            st.caption("El margen común se calcula sobre la magnitud de cada observado. "
                       "Si el observado es cero, solo cuenta un pronóstico igual a cero.")
            if resultado.politica_acierto != POLITICA_ACIERTO:
                st.caption("Conteos comunes recalculados con la política decimal. "
                           "El detalle conserva los conteos históricos que se hayan guardado.")
        st.caption(f"{config.columna_objetivo} · MAE y RMSE en {unidad} · {frecuencia or 'frecuencia indeterminada'} · "
                   f"Corte {fecha_visible(config.corte_utc)} UTC · H = {config.horizonte}")
        for modelo in resultado.modelos:
            mostrar_ajuste_validado(modelo)
        st.caption(f"{len(resultado.observado)} observaciones de prueba · {resultado.dispositivo} · "
                   f"Preparación de datos: {resultado.preparacion_datos_segundos:.4f} s")
        if run_id:
            st.caption(f"Ejecución guardada · {run_id}")
        if graficos:
            mostrar_graficos_comparacion(pd.DataFrame(filas))


def mostrar_ajuste_validado(modelo: ResultadoModelo) -> None:
    seleccion = modelo.diagnostico.get("seleccion_temporal")
    if seleccion:
        with st.expander(f"Selección temporal · {modelo.modelo.manifiesto.nombre}"):
            st.caption(f"{len(seleccion['ensayos'])} de {seleccion['previstos']} ensayos · "
                       f"{seleccion['pliegues']} pliegues · {seleccion['segundos']:.2f} s.")
            if seleccion["interrumpido"]:
                st.warning("El estudio terminó antes de completar el presupuesto de ensayos.")
            st.dataframe(seleccion["ensayos"], hide_index=True, width="stretch")
            if modelo.ajuste_validado:
                st.write(dict(modelo.ajuste_validado.parametros))
        return
    ajuste = modelo.ajuste_validado
    if ajuste is None:
        if modelo.ensayos_fallidos:
            mostrar_ensayos_optuna(modelo, modelo.ensayos_fallidos, [])
        return
    parametros = dict(ajuste.parametros)
    nombre = modelo.modelo.manifiesto.nombre
    if modelo.modelo.optuna is not None:
        estrategia = "Grilla" if modelo.modelo.optuna.estrategia == "grilla" else "TPE"
        st.caption(f"{nombre} · Optuna ({estrategia}) · Rezagos elegidos: {parametros['rezagos']} · "
                   f"MAE de validación {ajuste.mae_validacion:,.2f}")
        columnas = [
            f"{fecha_visible(pd.Timestamp(inicio))} a {fecha_visible(pd.Timestamp(fin))}"
            for inicio, fin in ajuste.ventanas_utc
        ]
        mostrar_ensayos_optuna(modelo, ajuste.ensayos_optuna, columnas)
        return
    maximo = parametros["rezagos_maximos"]
    rezagos = f"Rezagos 1–{maximo}" if maximo is not None else "Rezagos de GluonTS"
    st.caption(
        f"{nombre} · Ajuste automático · {parametros['epocas']} épocas · {rezagos} · "
        f"MAE de validación {ajuste.mae_validacion:,.2f} en {len(ajuste.ventanas_utc)} ventanas"
    )


def mostrar_ensayos_optuna(modelo: ResultadoModelo, ensayos, columnas: list[str]) -> None:
    configuracion = modelo.modelo.optuna
    distintos = len({ensayo.rezagos for ensayo in ensayos})
    previstos = configuracion.ensayos or configuracion.max_rezagos
    with st.expander(f"Ensayos de Optuna · {modelo.modelo.manifiesto.nombre}"):
        st.caption(f"{len(ensayos)} de {previstos} ensayos · {distintos} únicos · {len(ensayos) - distintos} repetidos")
        if configuracion.timeout_segundos is not None:
            st.caption(f"Presupuesto de {configuracion.timeout_segundos} s, comprobado entre ensayos.")
        st.dataframe([
            {"Ensayo": ensayo.numero, "Estado": "Completo" if ensayo.estado == "complete" else "Fallido",
             "Rezagos": ensayo.rezagos, "MAE medio": ensayo.mae, "Motivo": ensayo.motivo,
             **dict(zip(columnas, ensayo.mae_por_ventana))}
            for ensayo in ensayos
        ], hide_index=True, width="stretch")


def mostrar_graficos_comparacion(tabla: pd.DataFrame) -> None:
    izquierda, derecha = st.columns(2)
    for panel, titulo, columnas, escala in (
        (izquierda, "Errores por modelo", ["MAE", "RMSE"], "Error"),
        (derecha, "Tiempos por modelo", ["Ajuste (s)", "Inferencia (s)"], "Segundos"),
    ):
        datos = tabla.melt(
            id_vars="Modelo", value_vars=columnas, var_name="Indicador", value_name="Valor",
        ).dropna(subset=["Valor"])
        if not datos.empty:
            indicador = {"field": "Indicador", "type": "nominal", "sort": columnas}
            modelo = {"field": "Modelo", "type": "nominal", "sort": tabla["Modelo"].tolist()}
            valor = {"field": "Valor", "type": "quantitative", "title": escala}
            spec = {
                "height": {"step": 44},
                "mark": "bar",
                "encoding": {
                    "x": valor,
                    "y": {**modelo, "title": None},
                    "yOffset": indicador,
                    "color": {**indicador, "title": None},
                    "tooltip": [
                        {"field": "Modelo", "type": "nominal"},
                        {"field": "Indicador", "type": "nominal"},
                        valor,
                    ],
                },
            }
            with panel:
                st.markdown(f"**{titulo}**")
                st.vega_lite_chart(datos, spec, width="stretch", alt=titulo)


def configurar_serie(fuente: FuenteExperimento, lectura: LecturaTabla, resultados: DeltaGenerator) -> None:
    columnas = list(lectura.tabla.columns)
    clave = clave_de(fuente, lectura.nombre, lectura.sha256, lectura.opciones)
    btcusdt = fuente == "btcusdt_t01"
    if len(columnas) < 2:
        if lectura.formato in {"csv", "txt"}:
            st.warning("Se leyó una sola columna. En Formato del archivo, vuelve a Automático o elige el separador del archivo.")
        else:
            st.warning("Elige una hoja con una columna de fecha y otra de objetivo.")
        with resultados:
            mostrar_calidad(lectura, None)
        preparar_experimento(None, lectura)
        return

    with st.container(border=True):
        st.subheader("Variables")
        seleccion = seleccionar_variables(lectura.tabla, clave, btcusdt)
        unidad_obj = "" if btcusdt else st.text_input(
            "Unidad del objetivo (opcional)", key=f"unidad-objetivo-{clave}", placeholder="puntos porcentuales, USD…",
        ).strip()
    if seleccion is None:
        preparar_experimento(None, lectura)
        with resultados:
            mostrar_calidad(lectura, None)
        return

    fecha, objetivo, formato_fecha, unidad = seleccion
    calendario = calendario_btcusdt_t01() if btcusdt else None
    opciones = dict(columna_fecha=fecha, columna_objetivo=objetivo, formato_fecha=formato_fecha,
                    unidad_fecha=unidad, calendario=calendario)
    validacion = validar_serie(lectura.tabla, **opciones)
    usar_tramo_regular = False
    if calendario is None and tuple(i.codigo for i in validacion.incidencias) == ("objetivo_invalido",):
        usar_tramo_regular = st.toggle(
            "Usar tramo regular más reciente", key=f"tramo-regular-{clave_de(clave, seleccion)}",
            help="Usa las últimas observaciones consecutivas con un objetivo numérico. Cada valor de prueba "
                 "proviene del archivo original.",
        )
        if usar_tramo_regular:
            validacion = validar_serie(lectura.tabla, **opciones, usar_tramo_regular=True)
    tabla = validacion.tabla
    particion = None
    configuracion = None
    if tabla is None:
        st.warning("Corrige las incidencias de calidad antes de continuar.")
    elif len(tabla) < 2:
        st.warning("Se necesitan al menos dos observaciones para separar entrenamiento y prueba.")
    else:
        particion, configuracion = configurar_experimento(fuente, lectura, tabla, fecha, objetivo, formato_fecha, unidad, clave)
        if configuracion is not None:
            frecuencia = frecuencia_inferida(pd.DatetimeIndex(tabla[fecha]))
            configuracion = replace(configuracion, unidad_objetivo=unidad_obj, frecuencia=frecuencia,
                                    usar_tramo_regular=usar_tramo_regular)

    preparar_experimento(configuracion, lectura)
    with resultados:
        if tabla is not None:
            mostrar_serie(tabla, fecha, objetivo, particion)
        if resultado := st.session_state.get(CLAVE_RESULTADO):
            mostrar_comparacion(resultado, run_id=st.session_state.get(CLAVE_EJECUCION),
                                tolerancia_pct=resultado.tolerancia_inicial_pct)
        mostrar_calidad(lectura, validacion)
        if particion is not None and configuracion is not None:
            mostrar_diagnostico(particion, configuracion, clave)


def configurar_experimento(
    fuente: FuenteExperimento,
    lectura: LecturaTabla,
    tabla: pd.DataFrame,
    fecha: str,
    objetivo: str,
    formato_fecha: str,
    unidad: UnidadFecha | None,
    clave: str,
) -> tuple[ParticionTemporal | None, ConfiguracionExperimento | None]:
    clave_columnas = clave_de(clave, fecha, formato_fecha, unidad)
    clave = clave_de(clave_columnas, objetivo)
    with st.container(border=True):
        st.subheader("Ventana de evaluación")
        maximo = len(tabla) - 1
        horizonte = st.number_input("Horizonte (observaciones)", min_value=1, max_value=maximo,
                                    value=min(7, maximo), key=f"horizonte-{clave}")
        cortes_disponibles = list(tabla[fecha].iloc[:-horizonte])
        corte = st.selectbox("Corte de entrenamiento (UTC)", cortes_disponibles, index=len(cortes_disponibles) - 1,
                             format_func=fecha_visible, key=f"corte-{clave}-{horizonte}")

    with st.container(border=True):
        st.subheader("Modelos")
        muestra_historial = tabla.loc[tabla[fecha] <= corte].head(30)
        columnas_numericas = [
            columna for columna in tabla.columns.drop(fecha) if columna_numerica(muestra_historial[columna])
        ]
        motivo_kronos = None
        if len(columnas_numericas) < len(CAMPOS_PRECIO):
            motivo_kronos = "Requiere cuatro columnas numéricas de una vela (apertura, máximo, mínimo y cierre)."
        modelos = seleccionar_modelos(motivo_kronos)
        columnas_vela = ()
        usa_kronos = any(modelo.adaptador is KronosMini for modelo in modelos)
        if usa_kronos:
            columnas_vela = seleccionar_columnas_kronos(
                columnas_numericas, objetivo, clave_de(clave_columnas, columnas_numericas),
            )
        contexto = tuple(columna for _, columna in columnas_vela if columna != objetivo)
        if any(modelo.adaptador is not KronosMini and modelo.capacidades and modelo.capacidades.exogenous for modelo in modelos):
            extras = st.multiselect("Variables de entrada históricas", tabla.columns.drop([fecha, objetivo]),
                                    key=f"contexto-{clave}")
            contexto = tuple(dict.fromkeys((*contexto, *extras)))
        elif modelos and not usa_kronos:
            st.caption("Los modelos seleccionados usan el historial de la variable objetivo.")

        try:
            particion = particionar_serie(tabla, columna_fecha=fecha, columna_objetivo=objetivo,
                                          horizonte=horizonte, corte=corte, columnas_contexto=contexto)
        except ValueError as error:
            st.warning(str(error))
            return None, None
        if usa_kronos and not columnas_vela:
            return particion, None
        configurados, exclusiones = parametrizar_modelos(modelos, len(particion.entrenamiento), horizonte, columnas_vela)
        if not modelos:
            st.info("Selecciona al menos un modelo para preparar el experimento.")
        if not modelos or len(configurados) != len(modelos):
            return particion, None

    return particion, ConfiguracionExperimento(
        fuente=fuente, nombre=lectura.nombre, sha256=lectura.sha256, formato=lectura.formato,
        opciones_lectura=lectura.opciones, columna_fecha=fecha, formato_fecha=formato_fecha, unidad_fecha=unidad,
        columna_objetivo=objetivo, columnas_contexto=contexto, corte_utc=particion.corte, horizonte=horizonte,
        modelos=configurados, exclusiones=exclusiones,
    )


def mostrar_experimento() -> None:
    st.title("Preparar experimento")
    controles, resultados = st.columns([1, 2], gap="large")
    with controles:
        with st.container(border=True):
            st.subheader("Serie temporal")
            datos = leer_fuente()
        mostrar_alta_modelo()
        if datos is None:
            invalidar_experimento()
        else:
            configurar_serie(*datos, resultados)
    if datos is None:
        with resultados, st.container(border=True):
            st.subheader("Vista previa y corte")
            st.info("Selecciona una fuente y las columnas de fecha y objetivo para ver la serie.")


def abrir_ejecucion_en(vista: str, clave: str, run_id: str | None) -> None:
    st.session_state[CLAVE_VISTA_LABORATORIO] = vista
    st.session_state[clave] = run_id


def etiqueta_ejecucion(resumen: ResumenEjecucion, *, id_completo: bool = False) -> str:
    estados = {"complete": "Completa", "incomplete": "Incompleta", "unavailable": "No disponible"}
    identificador = resumen.run_id if id_completo else resumen.run_id[:8]
    if resumen.creada_utc is None:
        return f"{estados[resumen.estado]} · {identificador}"
    try:
        zona = ZoneInfo(st.context.timezone or "UTC")
    except ZoneInfoNotFoundError:
        zona = UTC
    fecha = resumen.creada_utc.astimezone(zona).strftime("%d/%m/%Y %H:%M %Z")
    return f"{fecha} · {estados[resumen.estado]} · {identificador}"


def mostrar_pronosticos(resultado: ResultadoExperimento) -> None:
    modelos = [modelo for modelo in resultado.modelos if modelo.pronostico is not None]
    nombres = Counter(["Observado", *(modelo.modelo.manifiesto.nombre for modelo in modelos)])
    series = {"Observado": resultado.observado}
    for modelo in modelos:
        manifiesto = modelo.modelo.manifiesto
        nombre = manifiesto.nombre
        if nombres[nombre] > 1:
            nombre = f"{nombre} ({manifiesto.id})"
        series[nombre] = modelo.pronostico

    tabla = pd.DataFrame(series)
    st.subheader("Observados y pronósticos")
    mostrar_grafico_pronosticos(tabla, resultado.configuracion)
    with st.expander("Valores por fecha"):
        st.dataframe(tabla.rename_axis("Fecha (UTC)"), width="stretch")


def mostrar_grafico_pronosticos(tabla: pd.DataFrame, configuracion: ConfiguracionExperimento) -> None:
    datos = tabla.rename_axis("fecha").reset_index().melt("fecha", var_name="serie", value_name="valor")
    datos["fecha_utc"] = datos["fecha"].map(pd.Timestamp.isoformat)
    objetivo = etiquetas_columnas([configuracion.columna_objetivo])[configuracion.columna_objetivo]
    if configuracion.fuente == "btcusdt_t01" and configuracion.columna_objetivo == "close":
        objetivo = f"{objetivo} (USDT)"
    x = {"field": "fecha", "type": "temporal", "scale": {"type": "utc"}, "title": "Fecha (UTC)"}
    y = {"field": "valor", "type": "quantitative", "scale": {"zero": False}, "title": objetivo}
    spec = {
        "height": 300,
        "layer": [
            {
                "data": {"values": [{"fecha": configuracion.corte_utc.isoformat()}]},
                "mark": {"type": "rule", "color": "#446168", "strokeDash": [5, 4]},
                "encoding": {"x": x},
            },
            {
                "mark": {"type": "line", "point": True},
                "encoding": {
                    "x": x, "y": y,
                    "color": {"field": "serie", "type": "nominal", "title": None, "sort": list(tabla.columns)},
                    "tooltip": [
                        {"field": "fecha_utc", "type": "nominal", "title": "Fecha (UTC)"},
                        {"field": "serie", "type": "nominal", "title": "Serie"},
                        {"field": "valor", "type": "quantitative", "title": objetivo},
                    ],
                },
            },
        ],
    }
    st.vega_lite_chart(datos, spec, width="stretch", alt=f"Observaciones y pronósticos de {objetivo} por fecha UTC")


def mostrar_configuracion_guardada(configuracion: ConfiguracionExperimento) -> None:
    if configuracion.usar_tramo_regular:
        st.caption("Datos utilizados · tramo regular más reciente del archivo original")
    filas = [
        {"Modelo": modelo.manifiesto.nombre, "Parámetro": "Rezagos" if nombre == "rezagos" else nombre, "Valor": str(valor)}
        for modelo in configuracion.modelos for nombre, valor in modelo.parametros
        if modelo.optuna is None and not (modelo.ajuste_automatico and nombre == "epocas")
    ]
    for modelo in configuracion.modelos:
        filas.extend(
            {"Modelo": modelo.manifiesto.nombre, "Parámetro": ETIQUETAS_KRONOS.get(campo, campo), "Valor": columna}
            for campo, columna in modelo.columnas_asignadas
        )
        if modelo.optuna is not None:
            configurado = modelo.optuna
            parametros = {"Estrategia Optuna": configurado.estrategia, "Máximo de rezagos": configurado.max_rezagos,
                          "Ensayos Optuna": configurado.ensayos or configurado.max_rezagos, "Semilla Optuna": configurado.semilla}
            filas.extend(
                {"Modelo": modelo.manifiesto.nombre, "Parámetro": nombre, "Valor": str(valor)}
                for nombre, valor in parametros.items()
            )
    if filas:
        with st.expander("Parámetros utilizados"):
            st.dataframe(filas, hide_index=True, width="stretch")


def mostrar_resultados_guardados(ejecucion: EjecucionRegistrada) -> None:
    vista = st.segmented_control(
        "Vista de la ejecución", ["Gráficos", "Pronósticos CSV", "Métricas CSV"],
        default="Gráficos", required=True, key=f"vista-ejecucion-{ejecucion.run_id}",
    )
    if vista == "Gráficos":
        mostrar_pronosticos(ejecucion.resultado)
        mostrar_comparacion(ejecucion.resultado, run_id=ejecucion.run_id, graficos=True)
        return

    sufijo = ejecucion.run_id[:8]
    if vista == "Pronósticos CSV":
        archivo, contenido = f"pronosticos-{sufijo}.csv", exportar_pronosticos_csv(ejecucion)
    else:
        archivo, contenido = f"metricas-{sufijo}.csv", exportar_metricas_csv(ejecucion)
    tabla = pd.read_csv(BytesIO(contenido), encoding="utf-8-sig", dtype=str, keep_default_na=False)
    st.caption(archivo)
    st.dataframe(tabla, hide_index=True, width="stretch", alt=f"Contenido de {archivo}")


def mostrar_resultados() -> None:
    st.title("Resultados de la comparación")
    directorio = RAIZ / RUTA_EJECUCIONES
    resultado_sesion = st.session_state.get(CLAVE_RESULTADO)
    try:
        ejecuciones = {item.run_id: item for item in listar_ejecuciones(directorio) if item.estado == "complete"}
    except ErrorRegistro as error:
        st.warning(str(error))
        ejecuciones = {}
    etiquetas: dict[str | None, str] = {
        run_id: etiqueta_ejecucion(resumen, id_completo=True) for run_id, resumen in ejecuciones.items()
    }
    if resultado_sesion is not None and st.session_state.get(CLAVE_EJECUCION) not in ejecuciones:
        etiquetas[None] = "Comparación de esta sesión"
    if not etiquetas:
        st.info("Ejecuta un experimento para consultar sus resultados aquí.")
        return

    if st.session_state.get(CLAVE_RESULTADOS) not in etiquetas:
        st.session_state.pop(CLAVE_RESULTADOS, None)
    run_id = st.selectbox(
        "Comparación", tuple(etiquetas), key=CLAVE_RESULTADOS, format_func=etiquetas.__getitem__,
    )
    ejecucion = None
    resultado = resultado_sesion
    if run_id is not None:
        try:
            ejecucion = cargar_ejecucion(run_id, directorio)
        except ErrorRegistro as error:
            st.warning(str(error))
            return
        resultado = ejecucion.resultado
    if resultado is None:
        return

    configuracion = resultado.configuracion
    st.caption(f"{configuracion.nombre or 'Serie temporal'} · {configuracion.columna_objetivo} · "
               f"Corte {fecha_visible(configuracion.corte_utc)} UTC")
    mostrar_comparacion(resultado, run_id=run_id, graficos=True, tolerancia_pct=resultado.tolerancia_inicial_pct)
    mostrar_pronosticos(resultado)
    if ejecucion is not None:
        st.button(
            "Ver ejecución en Historial", key=f"historial-desde-resultados-{run_id}",
            on_click=abrir_ejecucion_en, args=("Historial", CLAVE_HISTORIAL, run_id),
        )
        with st.expander("Detalle de un modelo"):
            modelos = {item.modelo.manifiesto.id: item for item in resultado.modelos}
            identificador = st.selectbox(
                "Modelo", tuple(modelos), key=f"modelo-resultado-{run_id}",
                format_func=lambda clave: f"{modelos[clave].modelo.manifiesto.nombre} · {clave}",
            )
            mostrar_aciertos_modelo(ejecucion, modelos[identificador], directorio)


def mostrar_aciertos_modelo(
    ejecucion: EjecucionRegistrada, modelo: ResultadoModelo, directorio: Path,
) -> None:
    manifiesto = modelo.modelo.manifiesto
    if modelo.estado != "success" or modelo.pronostico is None or modelo.metricas is None:
        st.warning(modelo.motivo or "Este modelo no produjo un pronóstico evaluado en la ejecución seleccionada.")
        return

    mostrar_ajuste_validado(modelo)
    clave = clave_de(ejecucion.run_id, manifiesto.id)
    try:
        guardado = cargar_resultado_acierto(ejecucion.run_id, manifiesto.id, directorio)
    except ErrorRegistro as error:
        st.warning(str(error))
        guardado = None
    tolerancia_inicial = guardado.tolerancia_pct if guardado else ejecucion.resultado.tolerancia_inicial_pct
    izquierda, derecha = st.columns([2, 1], vertical_alignment="bottom")
    with izquierda:
        tolerancia = st.number_input(
            "Margen relativo personalizado (%)", min_value=0.0, value=float(tolerancia_inicial), step=0.1,
            key=f"tolerancia-acierto-{clave}",
            help="Un pronóstico cuenta como acierto si su error absoluto está dentro de este porcentaje "
                 "del valor observado. Si el observado es cero, solo acierta un pronóstico igual a cero.",
        )
    with derecha:
        guardar = st.button("Guardar resultado", key=f"guardar-acierto-{clave}")

    observado = ejecucion.resultado.observado
    try:
        aciertos = calcular_aciertos(observado, modelo.pronostico, tolerancia)
        if guardar:
            guardado = guardar_resultado_acierto(ejecucion, manifiesto.id, tolerancia, directorio)
            st.success("Resultado guardado para este modelo y ejecución.")
    except ValueError as error:
        st.error(str(error))
        return
    if guardado:
        etiqueta = "Resultado histórico guardado" if guardado.politica != POLITICA_ACIERTO else "Resultado guardado"
        st.caption(f"{etiqueta} · {guardado.aciertos} de {guardado.total} · "
                   f"margen del {guardado.tolerancia_pct:g} % · {guardado.politica}")
        if guardado.politica != POLITICA_ACIERTO:
            st.caption("El conteo y la tabla siguientes se recalculan con la política decimal.")

    acierto, mae, rmse = st.columns(3)
    acierto.metric("Dentro del margen relativo", f"{aciertos.porcentaje:.1f} %".replace(".", ","))
    acierto.caption(f"{aciertos.aciertos} de {aciertos.total} fechas dentro de la tolerancia")
    unidad = unidad_objetivo(ejecucion.resultado.configuracion)
    mae.metric("MAE", f"{modelo.metricas.mae:,.4f} {unidad}".strip())
    rmse.metric("RMSE", f"{modelo.metricas.rmse:,.4f} {unidad}".strip())

    tabla = pd.DataFrame({"Observado": observado, "Pronosticado": modelo.pronostico})
    mostrar_grafico_pronosticos(tabla, ejecucion.resultado.configuracion)
    tabla["Error absoluto"] = aciertos.error_absoluto
    tabla["Error (%)"] = aciertos.error_porcentual.replace(float("inf"), float("nan"))
    tabla["Acierto"] = aciertos.dentro_de_tolerancia.map({True: "Sí", False: "No"})
    st.dataframe(tabla.rename_axis("Fecha (UTC)"), width="stretch")


def solicitar_repeticion(ejecucion: EjecucionRegistrada, directorio: Path) -> None:
    configuracion = ejecucion.resultado.configuracion
    with st.expander("Repetir ejecución"), st.form(f"repetir-{ejecucion.run_id}", border=False):
        archivo = None
        if configuracion.fuente == "archivo":
            archivo = st.file_uploader(
                "Adjunta el archivo original", type=[configuracion.formato], key=f"original-{ejecucion.run_id}",
            )
        else:
            st.caption("Se verificarán los archivos originales de BTCUSDT · T01.")
        confirmar = st.form_submit_button("Confirmar repetición", key="confirmar_repeticion")
    if not confirmar:
        return

    try:
        with st.spinner("Repitiendo la ejecución…"):
            repetida = repetir_ejecucion(
                ejecucion.run_id, directorio, raiz_proyecto=RAIZ,
                archivo_original=archivo.getvalue() if archivo is not None else None,
            )
    except ErrorRegistro as error:
        st.warning(str(error))
        return
    st.session_state[CLAVE_REPETICION] = repetida.run_id
    st.rerun()


def mostrar_seguimiento_mlflow(ejecucion: EjecucionRegistrada) -> None:
    directorio = RAIZ / RUTA_MLFLOW
    run_id = ejecucion.run_id
    try:
        enlace = enlace_publicacion(run_id, directorio)
        if enlace is None and st.button("Publicar en MLflow", key=f"mlflow-{run_id}"):
            with st.spinner("Publicando en MLflow…"):
                mlflow_id = publicar_ejecucion(ejecucion, directorio)
                enlace = enlace_publicacion(run_id, directorio)
            st.success(f"Ejecución disponible en MLflow · {mlflow_id}")
    except ErrorSeguimiento as error:
        st.warning(str(error))
        return

    if enlace:
        st.link_button("Abrir en MLflow", enlace, icon=":material/open_in_new:")


def mostrar_historial() -> None:
    directorio = RAIZ / RUTA_EJECUCIONES
    try:
        ejecuciones = listar_ejecuciones(directorio)
    except ErrorRegistro as error:
        st.error(str(error))
        return
    if not ejecuciones:
        st.info("Las comparaciones guardadas aparecerán aquí después de ejecutar un experimento.")
        return

    etiquetas = {ejecucion.run_id: etiqueta_ejecucion(ejecucion) for ejecucion in ejecuciones}
    repetida = st.session_state.pop(CLAVE_REPETICION, None)
    if repetida in etiquetas:
        st.session_state[CLAVE_HISTORIAL] = repetida
    run_id = st.selectbox("Ejecución guardada", list(etiquetas), index=None, key=CLAVE_HISTORIAL,
                          format_func=etiquetas.__getitem__, placeholder="Selecciona una ejecución")
    if run_id is None:
        return
    try:
        ejecucion = cargar_ejecucion(run_id, directorio)
    except ErrorRegistro as error:
        st.warning(str(error))
        return

    resultado = ejecucion.resultado
    configuracion = resultado.configuracion
    corte = fecha_visible(configuracion.corte_utc).removesuffix("+00:00")
    st.subheader(configuracion.nombre or "Serie temporal")
    st.caption(f"Objetivo: {configuracion.columna_objetivo} · Corte: {corte} UTC · "
               f"{resultado.filas_entrenamiento} observaciones de entrenamiento · Horizonte: {configuracion.horizonte}")
    st.button(
        "Ver resultados de la comparación", key=f"resultados-historial-{run_id}",
        on_click=abrir_ejecucion_en, args=("Resultados", CLAVE_RESULTADOS, run_id),
    )
    if run_id == repetida:
        st.success("Repetición guardada como una ejecución nueva.")
    if ejecucion.parent_run_id:
        st.caption(f"Ejecución de origen · {ejecucion.parent_run_id}")
    if ejecucion.cambios_entorno:
        etiquetas_entorno = {
            "python": "versión de Python", "dependencias": "dependencias", "sistema_operativo": "sistema operativo",
            "arquitectura": "arquitectura", "procesador": "procesador", "dispositivo": "dispositivo de cómputo",
            "git_commit": "commit de Git", "git_modificado": "estado de Git", "sha256_codigo": "huella del código",
        }
        cambios = [etiquetas_entorno.get(campo, campo) for campo in ejecucion.cambios_entorno]
        st.info(f"Cambios de entorno respecto de la ejecución original: {', '.join(cambios)}.")
    mostrar_seguimiento_mlflow(ejecucion)
    mostrar_resultados_guardados(ejecucion)
    mostrar_configuracion_guardada(configuracion)
    solicitar_repeticion(ejecucion, directorio)


def mostrar_panel() -> None:
    experimento, historial, resultados = st.tabs(
        ["Experimento", "Historial", "Resultados"], key=CLAVE_VISTA_LABORATORIO, on_change="rerun",
    )
    with experimento:
        mostrar_experimento()
    with historial:
        mostrar_historial()
        if historial.open:
            mostrar_historial_temporal(RAIZ / RUTA_BACKTESTS)
    if resultados.open:
        with resultados:
            mostrar_resultados()


mostrar_panel()
