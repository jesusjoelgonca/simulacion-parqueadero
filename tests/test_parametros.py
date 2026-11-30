import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from parqueadero.parametros import (  # noqa: E402
    TIPOS,
    carga_ofrecida,
    servicio_medio_global,
    tasa_llegada_global,
)


def test_probabilidades_suman_uno():
    assert abs(sum(tipo.probabilidad for tipo in TIPOS) - 1.0) < 1e-9


def test_medias_del_caso():
    assert [tipo.media_llegada for tipo in TIPOS] == [3.0, 3.0, 5.0, 7.0]
    assert [tipo.media_servicio for tipo in TIPOS] == [1.0, 3.0, 4.0, 6.0]


def test_tasa_y_servicio_global():
    assert abs(tasa_llegada_global() - 0.24428571428571428) < 1e-9
    assert abs(servicio_medio_global() - 3.6) < 1e-9
    assert abs(carga_ofrecida() - tasa_llegada_global() * 3.6) < 1e-9
