"""Simulador de eventos discretos para las filas de pago del parqueadero.

Cada cajero es un M/M/1 con su propia cola. El usuario elige una fila al llegar
y no puede cambiar después. Para comparar escenarios con distinto número de
cajeros se guarda un número aleatorio por usuario, de modo que todos los
escenarios reciban exactamente las mismas llegadas.
"""

from __future__ import annotations

import heapq
import itertools
import random
from dataclasses import dataclass

from .parametros import BLOQUE_SERIE, HORIZONTE, TIPOS, TipoUsuario


@dataclass
class Cliente:
    """Un usuario que llega a pagar."""

    id: int
    llegada: float
    tipo: TipoUsuario
    servicio: float
    u_caja: float
    inicio_servicio: float | None = None
    fin_servicio: float | None = None
    caja_id: int | None = None


@dataclass
class Caja:
    """Estado de un cajero durante una réplica."""

    id: int
    ocupada: bool = False
    cliente: Cliente | None = None
    area_ocupada: float = 0.0
    area_ocupada_obs: float = 0.0
    tiempo_servicio: float = 0.0
    tiempo_servicio_obs: float = 0.0
    atendidos: int = 0
    atendidos_obs: int = 0


def generar_llegadas(semilla: int, horizonte: float = HORIZONTE) -> list[Cliente]:
    """Genera llegadas, servicios y la elección de fila de cada usuario."""
    rng = random.Random(semilla)
    clientes: list[Cliente] = []
    instantes = 0.0
    contador = 0

    while instantes < horizonte:
        valor = rng.random()
        acumulado = 0.0
        tipo = TIPOS[-1]
        for candidato in TIPOS:
            acumulado += candidato.probabilidad
            if valor <= acumulado:
                tipo = candidato
                break

        servicio = rng.expovariate(1.0 / tipo.media_servicio)
        u_caja = rng.random()
        clientes.append(Cliente(contador, instantes, tipo, servicio, u_caja))
        contador += 1
        instantes += rng.expovariate(1.0 / tipo.media_llegada)

    return clientes


def _media(valores: list[float]) -> float:
    return sum(valores) / len(valores) if valores else 0.0


def _percentil(valores: list[float], fraccion: float) -> float:
    if not valores:
        return 0.0
    ordenados = sorted(valores)
    indice = min(len(ordenados) - 1, int(fraccion * (len(ordenados) - 1)))
    return ordenados[indice]


class Simulador:
    """Ejecuta una réplica con un número dado de cajeros."""

    def __init__(
        self,
        clientes: list[Cliente],
        num_cajas: int = 3,
        horizonte: float = HORIZONTE,
        calentamiento: float = 0.0,
        registrar_serie: bool = False,
    ) -> None:
        self.clientes = clientes
        self.num_cajas = num_cajas
        self.horizonte = horizonte
        self.calentamiento = calentamiento
        self.registrar_serie = registrar_serie

        self.cajas = [Caja(indice + 1) for indice in range(num_cajas)]
        self.colas: list[list[Cliente]] = [[] for _ in range(num_cajas)]
        self.eventos: list[tuple[float, int, int, str, object]] = []
        self.secuencia = itertools.count()

        self.ultimo_tiempo = 0.0
        self.en_sistema = 0
        self.area_sistema = 0.0
        self.area_sistema_obs = 0.0
        self.serie: list[tuple[float, int]] = []
        self.serie_tiempo = 0.0

        for cliente in clientes:
            heapq.heappush(
                self.eventos,
                (cliente.llegada, 1, next(self.secuencia), "llegada", cliente),
            )

    def _avanzar(self, instante: float) -> None:
        instante_efectivo = min(instante, self.horizonte)
        if instante_efectivo > self.ultimo_tiempo:
            delta = instante_efectivo - self.ultimo_tiempo
            self.area_sistema += delta * self.en_sistema

            inicio_obs = max(self.ultimo_tiempo, self.calentamiento)
            if instante_efectivo > inicio_obs:
                self.area_sistema_obs += (instante_efectivo - inicio_obs) * self.en_sistema

            for caja in self.cajas:
                caja.area_ocupada += delta * (1.0 if caja.ocupada else 0.0)
                if instante_efectivo > inicio_obs:
                    caja.area_ocupada_obs += (instante_efectivo - inicio_obs) * (
                        1.0 if caja.ocupada else 0.0
                    )

            self.ultimo_tiempo = instante_efectivo

        if self.registrar_serie:
            while self.serie_tiempo + BLOQUE_SERIE <= instante_efectivo:
                self.serie_tiempo += BLOQUE_SERIE
                self.serie.append((self.serie_tiempo, self.en_sistema))

    def _iniciar_servicio(self, caja: Caja, cliente: Cliente, instante: float) -> None:
        caja.ocupada = True
        caja.cliente = cliente
        caja.tiempo_servicio += cliente.servicio
        caja.atendidos += 1
        if instante >= self.calentamiento:
            caja.tiempo_servicio_obs += cliente.servicio
            caja.atendidos_obs += 1
        cliente.inicio_servicio = instante
        cliente.fin_servicio = instante + cliente.servicio
        cliente.caja_id = caja.id
        heapq.heappush(
            self.eventos,
            (cliente.fin_servicio, 0, next(self.secuencia), "salida", caja),
        )

    def _procesar_llegada(self, cliente: Cliente, instante: float) -> None:
        self.en_sistema += 1
        indice = min(self.num_cajas - 1, int(cliente.u_caja * self.num_cajas))
        caja = self.cajas[indice]
        if not caja.ocupada:
            self._iniciar_servicio(caja, cliente, instante)
        else:
            self.colas[indice].append(cliente)

    def _procesar_salida(self, caja: Caja, instante: float) -> None:
        caja.ocupada = False
        caja.cliente = None
        self.en_sistema -= 1
        indice = caja.id - 1
        if self.colas[indice]:
            self._iniciar_servicio(caja, self.colas[indice].pop(0), instante)

    def ejecutar(self) -> dict[str, float | str | int]:
        """Corre la réplica y devuelve las métricas del periodo observado."""
        while self.eventos:
            instante, _prioridad, _orden, tipo_evento, payload = heapq.heappop(self.eventos)
            self._avanzar(instante)
            if tipo_evento == "llegada":
                self._procesar_llegada(payload, instante)
            else:
                self._procesar_salida(payload, instante)

        self._avanzar(self.horizonte)
        observacion = self.horizonte - self.calentamiento

        observados = [
            cliente
            for cliente in self.clientes
            if cliente.llegada >= self.calentamiento
        ]
        con_inicio = [c for c in observados if c.inicio_servicio is not None]
        esperas = [c.inicio_servicio - c.llegada for c in con_inicio]
        tiempos_sistema = [
            c.fin_servicio - c.llegada
            for c in observados
            if c.fin_servicio is not None and c.fin_servicio <= self.horizonte
        ]
        atendidos = [
            c for c in observados if c.fin_servicio is not None and c.fin_servicio <= self.horizonte
        ]
        pendientes = [c for c in observados if c not in atendidos]

        servicios_por_caja = [
            caja.tiempo_servicio_obs / caja.atendidos_obs
            for caja in self.cajas
            if caja.atendidos_obs
        ]
        utilizaciones = [caja.area_ocupada_obs / observacion for caja in self.cajas]
        menor = min(self.cajas, key=lambda c: c.tiempo_servicio_obs / c.atendidos_obs)
        mayor = max(self.cajas, key=lambda c: c.tiempo_servicio_obs / c.atendidos_obs)

        return {
            "escenario": self.num_cajas,
            "llegadas": len(observados),
            "atendidas": len(atendidos),
            "pendientes": len(pendientes),
            "espera_cola_media": _media(esperas),
            "espera_cola_p95": _percentil(esperas, 0.95),
            "tiempo_sistema_media": _media(tiempos_sistema),
            "usuarios_promedio_sistema": self.area_sistema_obs / observacion,
            "utilizacion_media": _media(utilizaciones),
            "utilizacion_max": max(utilizaciones),
            "servicio_caja_min": servicios_por_caja[0] if servicios_por_caja else 0.0,
            "servicio_caja_max": servicios_por_caja[-1] if servicios_por_caja else 0.0,
            "caja_min": menor.id,
            "caja_max": mayor.id,
            "servicio_medio_caja": _media(servicios_por_caja),
        }
