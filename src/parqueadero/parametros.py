"""Parámetros del caso del parqueadero Supercentro.

Los tiempos están en minutos. Cada salida tiene tres cajeros independientes,
cada uno con su propia fila y sin cambio de fila ni deserción.
"""

from __future__ import annotations

from dataclasses import dataclass

HORIZONTE = 1440.0
BLOQUE_SERIE = 10.0
MAX_REPLICAS = 120
VENTANA_ESTADO = 20
SEMILLA_BASE = 20261129
ESCENARIOS = (3, 4, 5)


@dataclass(frozen=True)
class TipoUsuario:
    """Un tipo de usuario del parqueadero."""

    codigo: str
    etiqueta: str
    media_llegada: float
    media_servicio: float
    probabilidad: float


TIPOS: tuple[TipoUsuario, ...] = (
    TipoUsuario("R", "Rápido", 3.0, 1.0, 0.25),
    TipoUsuario("N", "Normal", 3.0, 3.0, 0.20),
    TipoUsuario("L", "Lento", 5.0, 4.0, 0.275),
    TipoUsuario("ML", "Muy lento", 7.0, 6.0, 0.275),
)


def tasa_llegada_global() -> float:
    """Tasa de llegadas por minuto según la mezcla acordada de tipos."""
    return sum(tipo.probabilidad / tipo.media_llegada for tipo in TIPOS)


def servicio_medio_global() -> float:
    """Tiempo medio de servicio esperado en la mezcla de tipos."""
    return sum(tipo.probabilidad * tipo.media_servicio for tipo in TIPOS)


def carga_ofrecida() -> float:
    """Carga ofrecida total en Erlang."""
    return tasa_llegada_global() * servicio_medio_global()
