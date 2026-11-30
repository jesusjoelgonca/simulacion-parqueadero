"""Reúne las tablas de resultados en un libro de Excel diligenciado."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill

RAIZ = Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / "resultados"
DESTINO = RESULTADOS / "tablas_parqueadero.xlsx"

HOJAS = {
    "Resumen escenarios": "resumen_escenarios.csv",
    "Por replica": "resumen_por_replica.csv",
    "Usuarios por tipo": "usuarios_por_tipo_replica.csv",
    "Cajeros": "cajeros_por_replica.csv",
    "Estado estable": "estado_estable.csv",
    "Transitorio": "serie_transitorio.csv",
}


def main() -> None:
    with pd.ExcelWriter(DESTINO, engine="openpyxl") as escritor:
        for nombre, archivo in HOJAS.items():
            trama = pd.read_csv(RESULTADOS / archivo)
            trama.to_excel(escritor, sheet_name=nombre, index=False)
            hoja = escritor.sheets[nombre]
            hoja.freeze_panes = "A2"
            for celda in hoja[1]:
                celda.font = Font(bold=True, color="FFFFFF")
                celda.fill = PatternFill("solid", fgColor="2F5597")
                celda.alignment = Alignment(horizontal="center", vertical="center")
            for columna in hoja.columns:
                ancho = max(len(str(celda.value or "")) for celda in columna)
                hoja.column_dimensions[columna[0].column_letter].width = min(max(ancho + 2, 12), 34)

    print(f"Libro escrito: {DESTINO}")


if __name__ == "__main__":
    main()
