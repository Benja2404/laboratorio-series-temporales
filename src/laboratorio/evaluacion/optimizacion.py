"""Búsqueda opcional de rezagos de autorregresión con validación temporal."""

from math import isfinite
from statistics import mean

import pandas as pd

from laboratorio.evaluacion.configuracion import ConfiguracionOptuna
from laboratorio.evaluacion.metricas import calcular_metricas
from laboratorio.modelos.contrato import AjusteValidado, EnsayoOptuna
from laboratorio.modelos.referencia import AutorregresionLineal, validar_historial_autorregresivo


class ErrorAjusteOptuna(ValueError):
    def __init__(self, mensaje: str, ensayos: tuple[EnsayoOptuna, ...]) -> None:
        super().__init__(mensaje)
        self.ensayos = ensayos


def elegir_ensayo(ensayos: tuple[EnsayoOptuna, ...], ventanas: int) -> EnsayoOptuna:
    completos = [e for e in ensayos if e.estado == "complete" and e.mae is not None
                 and isfinite(e.mae) and len(e.mae_por_ventana) == ventanas and all(map(isfinite, e.mae_por_ventana))]
    if not completos:
        raise ErrorAjusteOptuna("Optuna agotó el presupuesto sin ensayos completos y finitos.", ensayos)
    return min(completos, key=lambda ensayo: (ensayo.mae, ensayo.rezagos))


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
        try:
            for entrenamiento, observado in ventanas:
                prueba = AutorregresionLineal()
                prueba.fit(entrenamiento, objetivo=objetivo, parametros=parametros)
                pronostico = prueba.predict(
                    entrenamiento, objetivo=objetivo, fechas_futuras=observado.index, parametros=parametros,
                )
                error = calcular_metricas(observado, pronostico).mae
                if not isfinite(error):
                    raise ValueError("El MAE de una ventana no es finito.")
                errores.append(error)
        except (ValueError, ArithmeticError) as error:
            ensayo.set_user_attr("motivo", str(error))
            raise
        finally:
            ensayo.set_user_attr("mae_por_ventana", errores)
        return mean(errores)

    estudio = optuna.create_study(direction="minimize", sampler=muestreador, pruner=optuna.pruners.NopPruner())
    estudio.optimize(evaluar, n_trials=cantidad_ensayos, n_jobs=1,
                     timeout=configuracion.timeout_segundos, catch=(ValueError, ArithmeticError))
    ensayos = tuple(
        EnsayoOptuna(ensayo.number + 1, ensayo.params["rezagos"], ensayo.value,
                     tuple(ensayo.user_attrs.get("mae_por_ventana", ())),
                     "complete" if ensayo.state == optuna.trial.TrialState.COMPLETE else "failed",
                     ensayo.user_attrs.get("motivo"))
        for ensayo in estudio.trials
    )
    mejor = elegir_ensayo(ensayos, cantidad)
    parametros = {"rezagos": mejor.rezagos}
    try:
        modelo.fit(historial, objetivo=objetivo, parametros=parametros)
    except (ValueError, ArithmeticError) as error:
        raise ErrorAjusteOptuna(f"No se pudo reajustar el ensayo ganador. {error}", ensayos) from error
    return AjusteValidado(
        tuple(parametros.items()), mejor.mae,
        tuple((prueba.index[0].isoformat(), prueba.index[-1].isoformat()) for _, prueba in ventanas),
        ensayos,
    )
