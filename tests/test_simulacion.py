import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from parqueadero.simulacion import Simulador, generar_llegadas  # noqa: E402


def test_generacion_determinista():
    a = generar_llegadas(20261130, horizonte=120.0)
    b = generar_llegadas(20261130, horizonte=120.0)
    assert [(c.llegada, c.servicio, c.tipo.codigo) for c in a] == [
        (c.llegada, c.servicio, c.tipo.codigo) for c in b
    ]


def test_tres_colas_independientes():
    llegadas = generar_llegadas(20261131, horizonte=240.0)
    simulador = Simulador(llegadas, num_cajas=3, calentamiento=0.0)
    resultado = simulador.ejecutar()

    assert len(simulador.cajas) == 3
    assert resultado["escenario"] == 3
    assert resultado["espera_cola_media"] >= 0
    assert resultado["utilizacion_max"] <= 1.0
    assert sum(c.atendidos for c in simulador.cajas) == sum(
        1 for c in llegadas if c.inicio_servicio is not None
    )


def test_serie_para_calentamiento():
    llegadas = generar_llegadas(20261132, horizonte=120.0)
    simulador = Simulador(llegadas, num_cajas=3, calentamiento=0.0, registrar_serie=True)
    simulador.ejecutar()
    assert simulador.serie
    assert all(minuto >= 10 for minuto, _valor in simulador.serie)
