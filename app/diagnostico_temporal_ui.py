"""Diagnóstico, compatibilidad y opciones P5 del panel."""

from importlib.util import find_spec

import streamlit as st

from laboratorio.evaluacion.configuracion import BusquedaTemporal
from laboratorio.evaluacion.optimizacion import ventanas_optuna
from laboratorio.fuentes.diagnostico import diagnosticar_historial
from laboratorio.fuentes.preparacion import frecuencia_inferida
from laboratorio.modelos.deepar import ventanas_de_validacion_deepar
from laboratorio.modelos.registro import ADAPTADORES
from laboratorio.modelos.tabulares import plan_variables


AJUSTABLES_P5 = {"ar_ridge", "ridge_variables", "sarima_escalar", "xgboost_temporal", "mlp_temporal"}


def configurar_busqueda_p5(manifiesto, clave):
    identificador = manifiesto.id_adaptador
    if identificador not in AJUSTABLES_P5 or manifiesto.id == "mlp_epoca_temporal":
        return None
    if not st.toggle("Seleccionar parámetros en pliegues internos", key=f"seleccion-p5-{clave}"):
        return None
    pliegues = st.number_input("Pliegues internos", min_value=2, max_value=5, value=3, key=f"pliegues-p5-{clave}")
    segundos = st.number_input("Presupuesto por estudio (s)", min_value=1, value=180, key=f"limite-p5-{clave}")
    opciones = ("grilla", "tpe") if find_spec("optuna") is not None else ("grilla",)
    estrategia = st.selectbox("Selección", opciones, key=f"muestreo-p5-{clave}")
    alternativas = {
        "ar_ridge": ({"alpha": a} for a in (.0001, .01, .1, 10.)),
        "ridge_variables": ({"alpha": a} for a in (.0001, .01, .1, 10.)),
        "sarima_escalar": ({"p": p} for p in (0, 1, 2)),
        "xgboost_temporal": ({"profundidad": d, "arboles": n} for d, n in ((2, 50), (3, 100), (5, 300))),
        "mlp_temporal": ({"unidades": n} for n in (8, 16, 32)),
    }
    candidatos = tuple(tuple(fila.items()) for fila in alternativas[identificador])
    st.caption(f"{len(candidatos)} alternativas · {pliegues} ventanas internas · hasta {segundos} s por estudio.")
    return BusquedaTemporal(candidatos, pliegues=pliegues, segundos=segundos, estrategia=estrategia)


def mostrar_diagnostico(particion, config, clave):
    with st.expander("Diagnóstico del historial y compatibilidad"):
        historia = particion.entrenamiento[config.columna_objetivo]
        pruebas = st.toggle("Calcular ACF, PACF, ADF, KPSS y STL", key=f"pruebas-p5-{clave}")
        periodo = st.number_input("Período de STL (opcional)", min_value=2, value=None,
                                  key=f"stl-p5-{clave}") if pruebas else None
        datos = diagnosticar_historial(historia, periodo=periodo, pruebas=pruebas)
        st.write({k: datos[k] for k in ("filas", "filas_utiles", "ceros", "negativos", "constante", "frecuencia", "duplicadas")})
        st.write({k: datos[k] for k in ("rango", "cuantiles", "desviacion", "cambio_local", "atipicos") if k in datos})
        for aviso in datos["avisos"]:
            st.caption(aviso)
        if pruebas:
            estadistica = datos["estadistica"]
            if "motivo" in estadistica:
                st.info(estadistica["motivo"])
            else:
                for nombre, resultado in estadistica.items():
                    if nombre in {"acf", "pacf"} and "valores" in resultado:
                        st.line_chart({nombre.upper(): resultado["valores"]})
                    elif nombre == "stl" and "tendencia" in resultado:
                        st.line_chart({k: resultado[k] for k in ("tendencia", "estacional", "residuo")})
                    else:
                        st.write(nombre.upper(), resultado)
        st.dataframe(compatibilidad(config, historia), hide_index=True, width="stretch")


def compatibilidad(config, historia) -> list[dict]:
    n, h = len(historia), config.horizonte
    excluidos = dict(config.exclusiones)
    filas = []
    for m in config.modelos:
        clase = ADAPTADORES.get(m.manifiesto.id_adaptador)
        parametros = dict(m.parametros)
        corto, perdida, minimo, relleno, razon = n, 0, None, None, excluidos.get(m.manifiesto.id)
        if m.busqueda_temporal:
            corto = max(0, n - m.busqueda_temporal.pliegues * h)
        elif m.optuna:
            corto = n - ventanas_optuna(n, h) * h
        elif m.ajuste_automatico and m.manifiesto.id_adaptador == "deepar_gluonts":
            corto = n - ventanas_de_validacion_deepar(n, h) * h
        metodo = getattr(clase, "minimo_historial", None)
        try:
            if metodo:
                alternativas = m.busqueda_temporal.candidatos if m.busqueda_temporal else ((),)
                minimo = min(metodo(m.manifiesto.validar_parametros({**parametros, **dict(c)}), h) for c in alternativas)
            if "grupo" in parametros:
                perdida = plan_variables(parametros).calentamiento + 1
            if m.manifiesto.id_adaptador in {"ar_lineal", "ar_ridge"}:
                perdida = m.optuna.max_rezagos if m.optuna else int(parametros["rezagos"])
                minimo = minimo if minimo is not None else 2 * perdida + 1
            if m.manifiesto.id_adaptador == "deepar_gluonts":
                minimo = max(3, h + 1)
                lag = parametros.get("rezagos_maximos")
                if lag and frecuencia_inferida(historia.index):
                    relleno = max(0, h * int(parametros.get("contexto_h", 1)) + int(lag) - 1 - corto)
            if corto < (minimo or 0):
                razon = razon or f"El prefijo de {corto} observaciones no cubre el mínimo {minimo}."
        except ValueError as error:
            razon = str(error)
        filas.append({"Modelo": m.manifiesto.nombre, "Historial bruto": n, "Prefijo corto": corto,
                      "Pérdida por rezagos y etiqueta": perdida, "Ventanas útiles estimadas": max(0, corto - perdida),
                      "Mínimo conocido": minimo, "Relleno mínimo estimado": relleno, "Motivo": razon})
    return filas
