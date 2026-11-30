"""Genera las figuras del informe a partir de los CSV de resultados."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from scipy import stats

RAIZ = Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / "resultados"
FIGURAS = RESULTADOS / "figuras"
FIGURAS.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(RAIZ / "src"))

from parqueadero.metricas import resumen_columna  # noqa: E402
from parqueadero.parametros import SEMILLA_BASE  # noqa: E402
from parqueadero.simulacion import Simulador, generar_llegadas  # noqa: E402

AZUL = "#2F5597"
NARANJA = "#C55A11"
GRIS = "#7F7F7F"
VERDE = "#548235"
ROJO = "#C00000"


def _guardar(fig, nombre: str) -> None:
    fig.tight_layout()
    fig.savefig(FIGURAS / nombre, dpi=300)
    plt.close(fig)


def estado_estable() -> None:
    datos = pd.read_csv(RESULTADOS / "estado_estable.csv")
    config = json.loads((RESULTADOS / "resumen.json").read_text(encoding="utf-8"))
    seleccionadas = config["replicas_para_estado_estable"]
    referencia = float(datos["espera_acumulada"].iloc[-1])

    fig, ax = plt.subplots(figsize=(10, 5.4))
    ax.plot(datos["replica"], datos["espera_acumulada"], color=AZUL, linewidth=1.8)
    ax.axhline(referencia, color=GRIS, linestyle="--", linewidth=1.2, label="Promedio final")
    ax.axvline(seleccionadas, color=ROJO, linestyle=":", linewidth=1.6, label=f"{seleccionadas} réplicas")
    ax.axhspan(referencia * 0.99, referencia * 1.01, color=GRIS, alpha=0.15, label="Banda ±1 %")
    ax.set_xlabel("Número de réplicas acumuladas")
    ax.set_ylabel("Espera media acumulada en cola (min)")
    ax.set_title("Estado estable por el promedio acumulado")
    ax.legend(frameon=False, loc="lower right")
    ax.grid(alpha=0.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    _guardar(fig, "fig1_estado_estable.png")


def transitorio() -> None:
    datos = pd.read_csv(RESULTADOS / "serie_transitorio.csv")
    config = json.loads((RESULTADOS / "resumen.json").read_text(encoding="utf-8"))
    calentamiento = config["calentamiento_minutos"]

    minuto = datos["minuto"].to_numpy()
    valores = datos["usuarios_en_sistema"].to_numpy()
    mascara = minuto >= calentamiento
    acumulados = []
    for i in range(len(valores)):
        acumulados.append(float(valores[: i + 1].mean()))

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    ax1.plot(minuto, valores, color=AZUL, linewidth=1.4)
    ax1.axvline(calentamiento, color=ROJO, linestyle="--", linewidth=1.4, label=f"Corte en {calentamiento:.0f} min")
    ax1.set_ylabel("Usuarios en el sistema")
    ax1.set_title("Promedio móvil del número de usuarios en el sistema")
    ax1.legend(frameon=False)
    ax1.grid(alpha=0.2)

    ax2.plot(minuto, acumulados, color=VERDE, linewidth=1.6)
    ax2.axvline(calentamiento, color=ROJO, linestyle="--", linewidth=1.4)
    ax2.axhline(float(valores[mascara].mean()), color=GRIS, linestyle=":", linewidth=1.2)
    ax2.set_xlabel("Minuto de la corrida piloto")
    ax2.set_ylabel("Promedio acumulado")
    ax2.grid(alpha=0.2)

    for ax in (ax1, ax2):
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    _guardar(fig, "fig2_transitorio.png")


def antes_despues() -> None:
    config = json.loads((RESULTADOS / "resumen.json").read_text(encoding="utf-8"))
    replicas = config["replicas_para_estado_estable"]
    calentamiento = config["calentamiento_minutos"]
    resumen = pd.read_csv(RESULTADOS / "resumen_escenarios.csv")
    fila = resumen.loc[resumen["escenario"] == 3].iloc[0]

    antes = {"espera": [], "sistema": [], "usuarios": []}
    for replica in range(1, replicas + 1):
        simulador = Simulador(
            generar_llegadas(SEMILLA_BASE + replica), num_cajas=3, calentamiento=0.0
        )
        resultado = simulador.ejecutar()
        antes["espera"].append(resultado["espera_cola_media"])
        antes["sistema"].append(resultado["tiempo_sistema_media"])
        antes["usuarios"].append(resultado["usuarios_promedio_sistema"])

    antes_medias = [sum(antes[clave]) / len(antes[clave]) for clave in ("espera", "sistema", "usuarios")]
    despues_medias = [
        fila["espera_cola_media_media"],
        fila["tiempo_sistema_media_media"],
        fila["usuarios_promedio_sistema_media"],
    ]
    etiquetas = ["Espera en cola", "Tiempo en sistema", "Usuarios en sistema"]
    posiciones = range(len(etiquetas))
    ancho = 0.36

    fig, ax = plt.subplots(figsize=(10, 5.4))
    ax.bar([p - ancho / 2 for p in posiciones], antes_medias, ancho, label="Antes", color=GRIS)
    ax.bar([p + ancho / 2 for p in posiciones], despues_medias, ancho, label="Después", color=AZUL)
    for i, valor in enumerate(antes_medias):
        ax.text(i - ancho / 2, valor, f"{valor:.2f}", ha="center", va="bottom", fontsize=9)
    for i, valor in enumerate(despues_medias):
        ax.text(i + ancho / 2, valor, f"{valor:.2f}", ha="center", va="bottom", fontsize=9)
    ax.set_xticks(list(posiciones))
    ax.set_xticklabels(etiquetas)
    ax.set_ylabel("Valor promedio")
    ax.set_title("Antes y después de eliminar el estado transitorio")
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    _guardar(fig, "fig3_antes_despues.png")


def verificacion() -> None:
    config = json.loads((RESULTADOS / "resumen.json").read_text(encoding="utf-8"))
    resumen = pd.read_csv(RESULTADOS / "resumen_escenarios.csv")
    por_replica = pd.read_csv(RESULTADOS / "resumen_por_replica.csv")
    replicas = config["replicas_para_estado_estable"]
    carga = config["carga_ofrecida_erlang"]

    valores = por_replica.loc[por_replica["escenario"] == 3, "espera_cola_media"].to_numpy()
    precisiones = []
    for n in range(10, replicas + 1):
        res = resumen_columna(pd.Series(valores[:n]))
        precisiones.append(res["error"] / res["media"] if res["media"] else 0.0)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 5.2))
    escenarios = resumen["escenario"].to_numpy()
    simulada = resumen["utilizacion_media_media"].to_numpy() * 100
    teorica = [carga / escenario * 100 for escenario in escenarios]
    li = resumen["utilizacion_media_li"].to_numpy() * 100
    ls = resumen["utilizacion_media_ls"].to_numpy() * 100
    ax1.errorbar(
        escenarios, simulada, yerr=[simulada - li, ls - simulada],
        fmt="o", color=AZUL, capsize=5, label="Simulada con IC 95 %",
    )
    ax1.plot(escenarios, teorica, "s--", color=NARANJA, label="Teórica λE[S]/c")
    ax1.set_xlabel("Cajeros")
    ax1.set_ylabel("Utilización (%)")
    ax1.set_title("Verificación contra la carga teórica")
    ax1.legend(frameon=False, fontsize=9)
    ax1.grid(alpha=0.2)

    ax2.plot(range(10, replicas + 1), precisiones, color=VERDE, linewidth=1.5)
    ax2.axhline(0.05, color=ROJO, linestyle="--", linewidth=1.2, label="5 %")
    ax2.axvline(replicas, color=GRIS, linestyle=":", linewidth=1.2, label=f"{replicas} réplicas")
    ax2.set_xlabel("Réplicas acumuladas")
    ax2.set_ylabel("Semiancho IC / media")
    ax2.set_title("Calibración de la espera media")
    ax2.legend(frameon=False, fontsize=9)
    ax2.grid(alpha=0.2)

    for ax in (ax1, ax2):
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    _guardar(fig, "fig4_verificacion_calibracion.png")


def estrategia() -> None:
    resumen = pd.read_csv(RESULTADOS / "resumen_escenarios.csv")
    escenarios = resumen["escenario"].to_numpy()
    media = resumen["espera_cola_media_media"].to_numpy()
    p95 = resumen["espera_cola_p95_media"].to_numpy()
    maxima = resumen["utilizacion_max_media"].to_numpy() * 100
    ancho = 0.36

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 5.2))
    ax1.bar(escenarios - ancho / 2, media, ancho, color=AZUL, label="Media")
    ax1.bar(escenarios + ancho / 2, p95, ancho, color=NARANJA, label="p95")
    ax1.axhline(2.0, color=ROJO, linestyle="--", linewidth=1.1, label="Umbral media 2 min")
    ax1.axhline(6.0, color=GRIS, linestyle=":", linewidth=1.1, label="Umbral p95 6 min")
    ax1.set_xlabel("Cajeros por salida")
    ax1.set_ylabel("Espera en cola (min)")
    ax1.set_title("Espera por número de cajeros")
    ax1.set_xticks(escenarios)
    ax1.legend(frameon=False, fontsize=9)
    ax1.grid(axis="y", alpha=0.2)

    ax2.plot(escenarios, maxima, "o-", color=AZUL, linewidth=1.8)
    ax2.axhline(85, color=ROJO, linestyle="--", linewidth=1.1, label="Umbral 85 %")
    ax2.set_xlabel("Cajeros por salida")
    ax2.set_ylabel("Utilización máxima (%)")
    ax2.set_title("Ocupación de la caja más cargada")
    ax2.set_xticks(escenarios)
    ax2.legend(frameon=False, fontsize=9)
    ax2.grid(alpha=0.2)

    for ax in (ax1, ax2):
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    _guardar(fig, "fig5_estrategia.png")


def main() -> None:
    estado_estable()
    transitorio()
    antes_despues()
    verificacion()
    estrategia()
    print(f"Figuras escritas en {FIGURAS}")


if __name__ == "__main__":
    main()
