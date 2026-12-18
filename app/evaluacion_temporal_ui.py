"""Consulta de evaluaciones por cortes guardadas en el historial."""

from pathlib import Path

import streamlit as st

from laboratorio.evaluacion.backtesting import EvaluacionTemporal, ajustes_registrados, resumir_pasos
from laboratorio.evaluacion.ensambles import combinar_pasos
from laboratorio.evaluacion.exportacion import exportar_pasos_csv, unidad_objetivo
from laboratorio.evaluacion.registro import ErrorRegistro
from laboratorio.evaluacion.registro_temporal import cargar_backtest, listar_backtests


def mostrar_historial_temporal(directorio: Path) -> None:
    disponibles = listar_backtests(directorio)
    if not disponibles:
        return
    with st.expander("Comparaciones anteriores por cortes"):
        run_id = st.selectbox(
            "Comparación guardada", tuple(disponibles), index=None, format_func=disponibles.__getitem__,
            key="run_evaluacion_temporal",
        )
    if run_id is not None:
        try:
            mostrar_backtest(cargar_backtest(run_id, directorio))
        except ErrorRegistro as error:
            st.warning(str(error))


def mostrar_backtest(evaluacion: EvaluacionTemporal) -> None:
    plan, config = evaluacion.plan, evaluacion.plan.configuracion
    unidad = unidad_objetivo(config) or "unidad original sin declarar"
    st.subheader("Comparación por cortes")
    st.caption(f"{config.columna_objetivo} · MAE y RMSE en {unidad} · H = {config.horizonte} · "
               f"{plan.modo} · margen relativo común del {plan.tolerancia_pct:g} %")
    if evaluacion.run_id:
        ajustes = [ajustes_registrados(c) for c in evaluacion.cortes]
        conocidos = sum(n for n in ajustes if n is not None)
        inciertos = ajustes.count(None)
        registro = f"{conocidos} ajustes registrados" + (f" · {inciertos} resultados sin desglose" if inciertos else "")
        st.caption(f"{evaluacion.run_id} · {evaluacion.ajustes_previstos} ajustes previstos · "
                   f"{registro} · {evaluacion.segundos:.2f} s")
    nombres = {m.manifiesto.id: m.manifiesto.nombre for m in config.modelos}
    filas = []
    for resumen in evaluacion.modelos:
        filas.append({
            "Modelo": nombres[resumen["modelo_id"]], "MAE": resumen["mae"], "RMSE": resumen["rmse"],
            "MASE": resumen["mase"], "Dentro del margen": f"{resumen['aciertos']} de {resumen['evaluados']}",
            "Cobertura": f"{resumen['evaluados']} de {resumen['previstos']}",
            "Reducción MAE frente a Naive (%)": resumen["reduccion_mae_pct"],
            "Pares comparables": resumen["pares_naive"], "Ranking": "Completo" if resumen["clasificable"] else "Excluido",
        })
    filas.sort(key=lambda fila: (fila["Ranking"] != "Completo", fila["MAE"] if fila["MAE"] is not None else float("inf")))
    st.dataframe(filas, hide_index=True, width="stretch")
    with st.expander("Resultados por corte y cobertura"):
        st.dataframe([{
            "Origen": c["origen_utc"], "Modelo": c["modelo"], "Estado": c["estado"], "MAE": c["mae"], "RMSE": c["rmse"],
            "MASE": c["mase"], "Ajuste (s)": c["tiempos"]["ajuste_segundos"],
            "Carga (s)": c["tiempos"].get("carga_pesos_segundos"), "Inferencia total (s)": c["tiempos"]["inferencia_segundos"],
            "Motivo o aviso": c["motivo"] or " · ".join(c.get("diagnostico", {}).get("avisos", ())) or c["mase_motivo"],
        } for c in evaluacion.cortes], hide_index=True, width="stretch")
    with st.expander("Error por paso"):
        st.dataframe(evaluacion.horizontes, hide_index=True, width="stretch")
    with st.expander("Ensamble exploratorio"):
        clave = evaluacion.run_id or plan.huella
        integrantes = st.multiselect("Integrantes", list(nombres), format_func=nombres.__getitem__,
                                     key=f"ensamble-integrantes-{clave}")
        metodo = st.radio("Combinación", ("media", "mediana"), horizontal=True, key=f"ensamble-metodo-{clave}")
        if len(integrantes) >= 2:
            pasos = combinar_pasos(evaluacion.pasos, tuple(integrantes), metodo=metodo,
                                   tolerancia_pct=plan.tolerancia_pct)
            resumen, _ = resumir_pasos((*evaluacion.pasos, *pasos))
            st.dataframe([m for m in resumen if m["modelo_id"] in {*integrantes, "naive", pasos[0].modelo_id}],
                         hide_index=True, width="stretch")
            if any(p.estado != "success" for p in pasos):
                st.caption("Las filas sin todos los integrantes se excluyen del ensamble.")
    st.download_button("Descargar resultados por paso", exportar_pasos_csv(evaluacion),
                       file_name=f"evaluacion-temporal-{evaluacion.run_id}.csv", mime="text/csv",
                       key=f"csv-backtest-{evaluacion.run_id}")
