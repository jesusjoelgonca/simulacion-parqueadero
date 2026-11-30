"""Corre los experimentos y deja toda la evidencia en resultados/.

Uso:
    python scripts/experimentos.py
"""

from __future__ import annotations

import json
import platform
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy import stats

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from parqueadero.metricas import (  # noqa: E402
    determinar_calentamiento,
    determinar_replicas,
    precision_relativa,
    resumen_escenarios,
)
from parqueadero.parametros import (  # noqa: E402
    ESCENARIOS,
    HORIZONTE,
    MAX_REPLICAS,
    SEMILLA_BASE,
    TIPOS,
    carga_ofrecida,
    servicio_medio_global,
    tasa_llegada_global,
)
from parqueadero.simulacion import Simulador, generar_llegadas  # noqa: E402

RESULTADOS = RAIZ / "resultados"
RESULTADOS.mkdir(parents=True, exist_ok=True)

COLUMNAS = (
    "espera_cola_media",
    "espera_cola_p95",
    "tiempo_sistema_media",
    "usuarios_promedio_sistema",
    "utilizacion_media",
    "utilizacion_max",
    "servicio_medio_caja",
    "atendidas",
    "pendientes",
)


def _criterio(resumen: pd.DataFrame) -> int:
    """Escenario más pequeno que cumple los umbrales fijados antes de correr."""
    for fila in resumen.itertuples(index=False):
        if (
            getattr(fila, "espera_cola_media_media") <= 2.0
            and getattr(fila, "espera_cola_p95_media") <= 6.0
            and getattr(fila, "utilizacion_max_media") <= 0.85
        ):
            return int(fila.escenario)
    return max(ESCENARIOS)


def main() -> None:
    llegadas_piloto = {
        replica: generar_llegadas(SEMILLA_BASE + replica) for replica in range(1, MAX_REPLICAS + 1)
    }

    esperas: list[float] = []
    for replica in range(1, MAX_REPLICAS + 1):
        simulador = Simulador(llegadas_piloto[replica], num_cajas=3, calentamiento=0.0)
        esperas.append(float(simulador.ejecutar()["espera_cola_media"]))

    replicas_estado = determinar_replicas(esperas)
    acumuladas = [
        sum(esperas[:n]) / n for n in range(1, len(esperas) + 1)
    ]
    pd.DataFrame(
        {"replica": range(1, len(esperas) + 1), "espera_acumulada": acumuladas}
    ).to_csv(RESULTADOS / "estado_estable.csv", index=False, float_format="%.6f")

    piloto_serie = Simulador(
        llegadas_piloto[1], num_cajas=3, calentamiento=0.0, registrar_serie=True
    )
    piloto_serie.ejecutar()
    pd.DataFrame(piloto_serie.serie, columns=["minuto", "usuarios_en_sistema"]).to_csv(
        RESULTADOS / "serie_transitorio.csv", index=False
    )
    calentamiento = determinar_calentamiento(piloto_serie.serie)
    calentamiento = min(calentamiento, HORIZONTE * 0.5)

    filas_replica: list[dict[str, object]] = []
    filas_tipo: list[dict[str, object]] = []
    filas_caja: list[dict[str, object]] = []

    for replica in range(1, replicas_estado + 1):
        llegadas = llegadas_piloto[replica]
        for escenario in ESCENARIOS:
            simulador = Simulador(
                llegadas,
                num_cajas=escenario,
                calentamiento=calentamiento,
            )
            metricas = simulador.ejecutar()
            fila: dict[str, object] = {"replica": replica, "semilla": SEMILLA_BASE + replica}
            fila.update(metricas)
            filas_replica.append(fila)

            for tipo in TIPOS:
                del_tipo = [c for c in simulador.clientes if c.tipo.codigo == tipo.codigo]
                observados = [c for c in del_tipo if c.llegada >= calentamiento]
                atendidos = [
                    c
                    for c in observados
                    if c.fin_servicio is not None and c.fin_servicio <= HORIZONTE
                ]
                filas_tipo.append(
                    {
                        "escenario": escenario,
                        "replica": replica,
                        "tipo": tipo.codigo,
                        "etiqueta": tipo.etiqueta,
                        "llegadas": len(observados),
                        "atendidas": len(atendidos),
                        "pendientes": len(observados) - len(atendidos),
                    }
                )

            for caja in simulador.cajas:
                filas_caja.append(
                    {
                        "escenario": escenario,
                        "replica": replica,
                        "caja": caja.id,
                        "atendidas": caja.atendidos_obs,
                        "tiempo_servicio_medio": (
                            caja.tiempo_servicio_obs / caja.atendidos_obs
                            if caja.atendidos_obs
                            else 0.0
                        ),
                        "utilizacion": caja.area_ocupada_obs / (HORIZONTE - calentamiento),
                    }
                )

    por_replica = pd.DataFrame(filas_replica)
    por_tipo = pd.DataFrame(filas_tipo)
    por_caja = pd.DataFrame(filas_caja)

    por_replica.to_csv(RESULTADOS / "resumen_por_replica.csv", index=False, float_format="%.6f")
    por_tipo.to_csv(RESULTADOS / "usuarios_por_tipo_replica.csv", index=False, float_format="%.6f")
    por_caja.to_csv(RESULTADOS / "cajeros_por_replica.csv", index=False, float_format="%.6f")

    resumen = resumen_escenarios(por_replica, COLUMNAS)
    resumen.to_csv(RESULTADOS / "resumen_escenarios.csv", index=False, float_format="%.6f")
    resumen.to_csv(RESULTADOS / "resumen_configuraciones.csv", index=False, float_format="%.6f")

    tasa = tasa_llegada_global()
    servicio = servicio_medio_global()
    carga = carga_ofrecida()
    recomendado = _criterio(resumen)

    resumen_json = {
        "replicas_para_estado_estable": replicas_estado,
        "max_replicas_evaluadas": MAX_REPLICAS,
        "calentamiento_minutos": calentamiento,
        "horizonte_minutos": HORIZONTE,
        "tasa_llegada_global_por_minuto": tasa,
        "servicio_medio_global_minutos": servicio,
        "carga_ofrecida_erlang": carga,
        "utilizacion_teorica_por_caja_3": carga / 3,
        "precision_relativa_espera_3_cajeros": precision_relativa(
            por_replica.loc[por_replica["escenario"] == 3, "espera_cola_media"]
        ),
        "verificacion_little": {
            "lambda_por_minuto": tasa,
            "espera_media_minutos": float(
                resumen.loc[resumen["escenario"] == 3, "espera_cola_media_media"].iloc[0]
            ),
            "tiempo_sistema_minutos": float(
                resumen.loc[resumen["escenario"] == 3, "tiempo_sistema_media_media"].iloc[0]
            ),
        },
        "escenario_recomendado": recomendado,
        "criterio_aceptacion": (
            "Espera media en cola menor o igual a 2 minutos, p95 menor o igual a 6 minutos "
            "y utilización máxima menor o igual al 85 %."
        ),
    }
    (RESULTADOS / "resumen.json").write_text(
        json.dumps(resumen_json, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    entorno = "\n".join(
        [
            f"python={platform.python_version()}",
            f"numpy={np.__version__}",
            f"pandas={pd.__version__}",
            f"scipy={scipy.__version__}",
            f"t_critico_95_df{replicas_estado - 1}={stats.t.ppf(0.975, replicas_estado - 1):.6f}",
            f"replicas={replicas_estado}",
            f"calentamiento={calentamiento}",
            f"semilla_base={SEMILLA_BASE}",
        ]
    )
    (RESULTADOS / "entorno.txt").write_text(entorno + "\n", encoding="utf-8")

    print(resumen.to_string(index=False))
    print(f"\nRéplicas por estado estable: {replicas_estado}")
    print(f"Calentamiento: {calentamiento:.0f} min")
    print(f"Escenario recomendado: {recomendado} cajeros")
    print(f"Evidencia escrita en {RESULTADOS}")


if __name__ == "__main__":
    main()
