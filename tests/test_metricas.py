import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from parqueadero.metricas import (  # noqa: E402
    determinar_calentamiento,
    determinar_replicas,
    precision_relativa,
    resumen_columna,
)


def test_determinar_replicas_devuelve_valor_valido():
    valores = [1.0 + 0.01 * ((i % 5) - 2) for i in range(60)]
    assert 30 <= determinar_replicas(valores, tolerancia=0.02) <= 60


def test_determinar_calentamiento():
    serie = [(10 * i, 5 if i < 2 else 10) for i in range(1, 41)]
    assert determinar_calentamiento(serie) == 180.0


def test_resumen_y_precision():
    import pandas as pd

    serie = pd.Series([1.0, 1.1, 0.9, 1.0, 1.2])
    resumen = resumen_columna(serie)
    assert abs(resumen["media"] - 1.04) < 1e-9
    assert 0 <= precision_relativa(serie) < 1
