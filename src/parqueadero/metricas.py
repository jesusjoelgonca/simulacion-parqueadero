"""Estadísticas y reglas para estado estable, transitorio y calibración."""

from __future__ import annotations

from statistics import mean

import pandas as pd
from scipy import stats

from .parametros import BLOQUE_SERIE


def resumen_columna(valores: pd.Series) -> dict[str, float]:
    """Media, desviación e intervalo de confianza 95 % de una columna."""
    serie = pd.Series(valores).dropna().astype(float)
    media_valor = float(serie.mean())
    desviacion = float(serie.std(ddof=1)) if len(serie) > 1 else 0.0
    error = desviacion / (len(serie) ** 0.5) if len(serie) else 0.0
    critico = float(stats.t.ppf(0.975, len(serie) - 1)) if len(serie) > 1 else 0.0
    return {
        "media": media_valor,
        "desviacion": desviacion,
        "limite_inferior": media_valor - critico * error,
        "limite_superior": media_valor + critico * error,
        "error": critico * error,
    }


def resumen_escenarios(trama: pd.DataFrame, columnas: tuple[str, ...]) -> pd.DataFrame:
    """Tabla con media e IC 95 % por escenario."""
    filas = []
    for clave, grupo in trama.groupby("escenario", sort=True):
        fila: dict[str, object] = {"escenario": int(clave), "replicas": len(grupo)}
        for columna in columnas:
            resumen = resumen_columna(grupo[columna])
            fila[f"{columna}_media"] = resumen["media"]
            fila[f"{columna}_li"] = resumen["limite_inferior"]
            fila[f"{columna}_ls"] = resumen["limite_superior"]
        filas.append(fila)
    return pd.DataFrame(filas)


def precision_relativa(valores: pd.Series) -> float:
    """Semiancho del IC 95 % dividido entre la media."""
    resumen = resumen_columna(valores)
    if resumen["media"] == 0:
        return 0.0
    return resumen["error"] / resumen["media"]


def determinar_calentamiento(
    serie: list[tuple[float, int]], fraccion: float = 0.95, margen_bloques: int = 10
) -> float:
    """Corte del transitorio con la media acumulada del número de usuarios.

    Se toma el primer bloque donde la media acumulada alcanza el 95 % de su
    valor final y se añade una ventana de diez bloques como margen.
    """
    valores = [valor for _instante, valor in serie]
    if not valores:
        return 0.0

    acumulados = [mean(valores[: indice + 1]) for indice in range(len(valores))]
    objetivo = fraccion * acumulados[-1]
    for indice, valor in enumerate(acumulados):
        if valor >= objetivo:
            return (indice + margen_bloques) * BLOQUE_SERIE
    return 0.0


def determinar_replicas(
    valores: list[float],
    tolerancia: float = 0.01,
    ventana: int = 20,
    minimo: int = 30,
) -> int:
    """Número de réplicas donde el promedio acumulado deja de moverse."""
    total = len(valores)
    if total <= minimo:
        return total

    referencia = mean(valores)
    if referencia == 0:
        return total

    for cantidad in range(max(minimo, ventana), total + 1):
        recientes = [mean(valores[:n]) for n in range(cantidad - ventana + 1, cantidad + 1)]
        if all(abs(promedio - referencia) <= tolerancia * referencia for promedio in recientes):
            return cantidad

    return total
