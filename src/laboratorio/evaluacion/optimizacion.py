"""Búsqueda opcional de rezagos de autorregresión con validación temporal."""

from statistics import mean

import pandas as pd

from laboratorio.evaluacion.configuracion import ConfiguracionOptuna
from laboratorio.evaluacion.metricas import calcular_metricas
from laboratorio.modelos.contrato import AjusteValidado, EnsayoOptuna
from laboratorio.modelos.referencia import AutorregresionLineal, validar_historial_autorregresivo


def ventanas_optuna(filas: int, horizonte: int) -> int:
    """Reserva hasta dos horizontes, conservando historial suficiente para AR(1)."""
    if horizonte < 1:
        raise ValueError("El horizonte debe ser un entero positivo.")
    return max(0, min(2, (filas - 3) // horizonte))


def limite_rezagos_optuna(filas: int, horizonte: int) -> int:
    ventanas = ventanas_optuna(filas, horizonte)
    return (filas - ventanas * horizonte - 1) // 2 if ventanas else 0


def ajustar_ar_con_optuna(
    modelo: AutorregresionLineal,
    historial: pd.DataFrame,
    *,
    objetivo: str,
    horizonte: int,
    configuracion: ConfiguracionOptuna,
) -> AjusteValidado:
    cantidad = ventanas_optuna(len(historial), horizonte)
    if not cantidad:
        raise ValueError(f"Optuna requiere al menos {horizonte + 3} observaciones de entrenamiento.")
    inicio_validacion = len(historial) - cantidad * horizonte
    validar_historial_autorregresivo(inicio_validacion, {"rezagos": configuracion.max_rezagos})
    ventanas = [
        (historial.iloc[:inicio], historial[objetivo].iloc[inicio:inicio + horizonte])
        for inicio in range(inicio_validacion, len(historial), horizonte)
    ]

    try:
        import optuna
    except ImportError as error:
        raise ValueError("Optuna requiere el extra optuna del perfil de CPU. Consulta el README.") from error

    if configuracion.estrategia == "grilla":
        valores = list(range(1, configuracion.max_rezagos + 1))
        muestreador = optuna.samplers.GridSampler({"rezagos": valores}, seed=configuracion.semilla)
        cantidad_ensayos = len(valores)
    else:
        muestreador = optuna.samplers.TPESampler(seed=configuracion.semilla, n_startup_trials=5)
        cantidad_ensayos = configuracion.ensayos

    def evaluar(ensayo: optuna.Trial) -> float:
        rezagos = ensayo.suggest_int("rezagos", 1, configuracion.max_rezagos)
        parametros = {"rezagos": rezagos}
        errores = []
        for entrenamiento, observado in ventanas:
            prueba = AutorregresionLineal()
            prueba.fit(entrenamiento, objetivo=objetivo, parametros=parametros)
            pronostico = prueba.predict(
                entrenamiento, objetivo=objetivo, fechas_futuras=observado.index, parametros=parametros,
            )
            errores.append(calcular_metricas(observado, pronostico).mae)
        ensayo.set_user_attr("mae_por_ventana", errores)
        return mean(errores)

    estudio = optuna.create_study(direction="minimize", sampler=muestreador)
    estudio.optimize(evaluar, n_trials=cantidad_ensayos, n_jobs=1)
    ensayos = tuple(
        EnsayoOptuna(ensayo.number + 1, ensayo.params["rezagos"], ensayo.value,
                     tuple(ensayo.user_attrs["mae_por_ventana"]))
        for ensayo in estudio.trials
    )
    # A igualdad de MAE, prefiere la autorregresión con menos coeficientes.
    mejor = min(ensayos, key=lambda ensayo: (ensayo.mae, ensayo.rezagos))
    parametros = {"rezagos": mejor.rezagos}
    modelo.fit(historial, objetivo=objetivo, parametros=parametros)
    return AjusteValidado(
        tuple(parametros.items()), mejor.mae,
        tuple((prueba.index[0].isoformat(), prueba.index[-1].isoformat()) for _, prueba in ventanas),
        ensayos,
    )
