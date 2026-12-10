"""Panel de trabajo para preparar un experimento en Streamlit."""

from collections import Counter
from collections.abc import Iterable
from hashlib import sha256
from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit.delta_generator import DeltaGenerator

from laboratorio.evaluacion.configuracion import ConfiguracionExperimento, FuenteExperimento, ModeloConfigurado
from laboratorio.fuentes.binance import RUTA_BTCUSDT_T01, calendario_btcusdt_t01, leer_btcusdt_t01
from laboratorio.fuentes.lectura import ErrorLectura, LecturaTabla, OpcionesLectura, leer_tabla, listar_hojas_excel
from laboratorio.fuentes.preparacion import ParticionTemporal, particionar_serie
from laboratorio.fuentes.validacion import UnidadFecha, ValidacionSerie, validar_serie
from laboratorio.modelos.catalogo import ModeloCatalogado, cargar_catalogo
from laboratorio.modelos.contrato import ValorParametro
from laboratorio.modelos.manifiesto import ParametroModelo
from laboratorio.modelos.referencia import AutorregresionLineal, validar_historial_autorregresivo

RAIZ = Path(__file__).resolve().parents[1]
RUTA_CATALOGO = RAIZ / "configuraciones" / "modelos"
CLAVE_CONFIRMACION = "configuracion_experimento"
ETIQUETA_ARCHIVO = "Archivo local"
ETIQUETA_BTCUSDT = "BTCUSDT · T01"
FORMATOS_FECHA = {
    "ISO 8601": "ISO8601", "DD/MM/AAAA": "%d/%m/%Y", "AAAA/MM/DD": "%Y/%m/%d", "Unix / Epoch": "ISO8601",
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
        hojas = listar_hojas_excel(contenido)
        if not hojas:
            raise ErrorLectura("El libro XLSX debe contener al menos una hoja de cálculo.")
        hoja = st.selectbox("Hoja", hojas, key=f"hoja-{clave}")
    else:
        separadores = {"Coma": ",", "Punto y coma": ";", "Tabulador": "\t", "Barra vertical": "|"}
        opcion = st.selectbox("Separador", list(separadores), index=2 if formato == "txt" else 0, key=f"separador-{clave}")
        separador = separadores[opcion]
        codificacion = st.selectbox("Codificación", ("utf-8-sig", "cp1252", "latin-1"), key=f"codificacion-{clave}")
    decimal = st.selectbox("Separador decimal", (".", ","), key=f"decimal-{clave}")
    columnas = None
    if not st.checkbox("La primera fila contiene los nombres", value=True, key=f"encabezado-{clave}"):
        nombres = st.text_input("Nombres de columnas separados por coma", key=f"nombres-{clave}")
        columnas = tuple(nombre.strip() for nombre in nombres.split(","))
    return OpcionesLectura(separador, codificacion, decimal, hoja, columnas)


def columna_por_defecto(columnas: list[str], nombres: tuple[str, ...]) -> int:
    indices = {columna.strip().casefold(): indice for indice, columna in enumerate(columnas)}
    return next((indices[nombre] for nombre in nombres if nombre in indices), 0)


def etiquetas_columnas(columnas: Iterable[str]) -> dict[str, str]:
    etiquetas = {columna: columna[:1].upper() + columna[1:] for columna in columnas}
    repeticiones = Counter(etiquetas.values())
    return {columna: etiqueta if repeticiones[etiqueta] == 1 else columna for columna, etiqueta in etiquetas.items()}


def ajustar_parametro(parametro: ParametroModelo, clave: str) -> ValorParametro:
    nombre = parametro.nombre
    valor = parametro.predeterminado
    if parametro.tipo == "bool":
        return st.checkbox(nombre, value=valor, key=clave)
    if parametro.tipo == "enum":
        return st.selectbox(nombre, parametro.opciones, index=parametro.opciones.index(valor), key=clave)
    if parametro.tipo == "str":
        return st.text_input(nombre, value=valor, key=clave)

    # Los controles numéricos del navegador representan enteros exactos hasta 2**53 - 1.
    if parametro.tipo == "int" and any(
        numero is not None and abs(numero) >= 2**53
        for numero in (valor, parametro.minimo, parametro.maximo)
    ):
        texto = st.text_input(nombre, value=str(valor), key=clave)
        try:
            return int(texto)
        except ValueError as error:
            raise ValueError(f"Introduce un número entero en '{nombre}'.") from error
    paso = 1 if parametro.tipo == "int" else 0.01
    return st.number_input(nombre, min_value=parametro.minimo, max_value=parametro.maximo,
                           value=valor, step=paso, key=clave)


def seleccionar_modelos() -> list[ModeloCatalogado]:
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


def parametrizar_modelos(modelos: list[ModeloCatalogado], filas_entrenamiento: int) -> tuple[ModeloConfigurado, ...]:
    configurados = []
    for modelo in modelos:
        manifiesto = modelo.manifiesto
        st.markdown(f"**{manifiesto.nombre}**")
        if not manifiesto.parametros:
            st.caption("Sin parámetros ajustables.")
        clave = clave_de(manifiesto)
        try:
            valores = {
                parametro.nombre: ajustar_parametro(parametro, f"parametro-{clave}-{parametro.nombre}")
                for parametro in manifiesto.parametros
            }
            valores = manifiesto.validar_parametros(valores)
            if modelo.adaptador is AutorregresionLineal:
                validar_historial_autorregresivo(filas_entrenamiento, valores)
        except ValueError as error:
            st.warning(str(error))
        else:
            configurados.append(ModeloConfigurado(manifiesto, tuple(valores.items())))
    return tuple(configurados)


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


def confirmar_configuracion(configuracion: ConfiguracionExperimento | None) -> None:
    anterior = st.session_state.get(CLAVE_CONFIRMACION)
    cambio = anterior is not None and anterior != configuracion
    if cambio:
        st.session_state.pop(CLAVE_CONFIRMACION)
    with st.form("confirmacion_experimento", border=False):
        confirmar = st.form_submit_button(
            "Preparar experimento", type="primary", disabled=configuracion is None, key="preparar",
        )
    if confirmar and configuracion is not None:
        st.session_state[CLAVE_CONFIRMACION] = configuracion
    if CLAVE_CONFIRMACION in st.session_state:
        st.success("Experimento preparado para esta sesión.")
        st.caption("La evaluación y las métricas se habilitarán en T08.")
    elif cambio:
        st.info("La configuración cambió. Confirma la selección para preparar el experimento de nuevo.")


def configurar_serie(fuente: FuenteExperimento, lectura: LecturaTabla, resultados: DeltaGenerator) -> None:
    columnas = list(lectura.tabla.columns)
    etiquetas = etiquetas_columnas(columnas)
    clave = clave_de(fuente, lectura.nombre, lectura.sha256, lectura.opciones)
    btcusdt = fuente == "btcusdt_t01"
    if len(columnas) < 2:
        st.warning("Selecciona un formato o archivo con al menos dos columnas para indicar la fecha y el objetivo.")
        with resultados:
            mostrar_calidad(lectura, None)
        confirmar_configuracion(None)
        return

    with st.container(border=True):
        st.subheader("Variables")
        fecha = st.selectbox("Columna de fecha", columnas, key=f"fecha-{clave}", format_func=etiquetas.__getitem__,
                             index=columna_por_defecto(columnas, ("fecha", "date", "datetime", "timestamp", "time")))
        objetivos = [columna for columna in columnas if columna != fecha]
        objetivo = st.selectbox("Variable objetivo", objetivos, key=f"objetivo-{clave}-{fecha}", format_func=etiquetas.__getitem__,
                                index=columna_por_defecto(objetivos, ("close", "objetivo", "valor", "value", "y")))
        unidad: UnidadFecha | None = "us" if btcusdt and fecha in {"fecha", "fecha_cierre"} else None
        formato_fecha = "ISO8601"
        if not btcusdt or unidad is None:
            etiqueta = st.selectbox("Formato de fecha", list(FORMATOS_FECHA), key=f"formato-fecha-{clave}-{fecha}")
            formato_fecha = FORMATOS_FECHA[etiqueta]
            if etiqueta == "Unix / Epoch":
                unidad = UNIDADES_FECHA[st.selectbox("Unidad del timestamp", list(UNIDADES_FECHA), key=f"unidad-{clave}-{fecha}")]
        st.caption("Las fechas del panel se muestran en UTC.")

    calendario = calendario_btcusdt_t01() if btcusdt else None
    validacion = validar_serie(lectura.tabla, columna_fecha=fecha, columna_objetivo=objetivo,
                             formato_fecha=formato_fecha, unidad_fecha=unidad, calendario=calendario)
    tabla = validacion.tabla
    particion = None
    configuracion = None
    if tabla is None:
        st.warning("Corrige las incidencias de calidad antes de continuar.")
    elif len(tabla) < 2:
        st.warning("Se necesitan al menos dos observaciones para separar entrenamiento y prueba.")
    else:
        particion, configuracion = configurar_experimento(fuente, lectura, tabla, fecha, objetivo, formato_fecha, unidad, clave)

    confirmar_configuracion(configuracion)
    with resultados:
        if tabla is not None:
            mostrar_serie(tabla, fecha, objetivo, particion)
        mostrar_calidad(lectura, validacion)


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
    clave = clave_de(clave, fecha, objetivo, formato_fecha, unidad)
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
        modelos = seleccionar_modelos()
        contexto = ()
        if any(modelo.capacidades and modelo.capacidades.exogenous for modelo in modelos):
            contexto = tuple(st.multiselect("Variables de entrada históricas", tabla.columns.drop([fecha, objetivo]),
                                             key=f"contexto-{clave}"))
        elif modelos:
            st.caption("Los modelos seleccionados usan el historial de la variable objetivo.")

        try:
            particion = particionar_serie(tabla, columna_fecha=fecha, columna_objetivo=objetivo,
                                          horizonte=horizonte, corte=corte, columnas_contexto=contexto)
        except ValueError as error:
            st.warning(str(error))
            return None, None
        configurados = parametrizar_modelos(modelos, len(particion.entrenamiento))
        if not modelos:
            st.info("Selecciona al menos un modelo para preparar el experimento.")
        if not modelos or len(configurados) != len(modelos):
            return particion, None

    return particion, ConfiguracionExperimento(
        fuente=fuente, nombre=lectura.nombre, sha256=lectura.sha256, formato=lectura.formato,
        opciones_lectura=lectura.opciones, columna_fecha=fecha, formato_fecha=formato_fecha, unidad_fecha=unidad,
        columna_objetivo=objetivo, columnas_contexto=contexto, corte_utc=particion.corte, horizonte=horizonte,
        modelos=configurados,
    )


def mostrar_panel() -> None:
    st.title("Preparar experimento")
    controles, resultados = st.columns([1, 2], gap="large")
    with controles:
        with st.container(border=True):
            st.subheader("Serie temporal")
            datos = leer_fuente()
        if datos is None:
            st.session_state.pop(CLAVE_CONFIRMACION, None)
        else:
            configurar_serie(*datos, resultados)
    if datos is None:
        with resultados, st.container(border=True):
            st.subheader("Vista previa y corte")
            st.info("Selecciona una fuente y las columnas de fecha y objetivo para ver la serie.")


mostrar_panel()
