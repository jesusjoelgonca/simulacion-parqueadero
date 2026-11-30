# Simulación de las filas de pago del parqueadero Supercentro

Trabajo de la actividad didáctica 2 del módulo 4 de Simulación. El caso son tres cajeros por salida con filas independientes y cuatro tipos de usuario: rápido, normal, lento y muy lento. El enunciado dejaba sin repartir un 55 % de la probabilidad y lo dividí en partes iguales entre los dos tipos lentos.

Corrí 112 réplicas de una jornada de 1440 minutos. La media de la espera en cola se estabilizó en la réplica 112 y el arranque se cortó en el minuto 200. Antes de comparar fijé tres umbrales: espera media de hasta 2 minutos, percentil 95 de hasta 6 minutos y utilización máxima de hasta 85 %. Con tres cajeros el percentil 95 queda en 9,02 minutos; con cuatro baja a 6,88 y todavía se pasa. Con cinco cajeros queda en 5,21 y la caja más ocupada llega al 19,4 %. La recomendación es instalar dos puestos más en cada salida.

## Cómo ejecutarlo

Necesita Python 3.11 o superior. Desde esta carpeta:

```bash
python -m pip install -e ".[pruebas]"
python -m pytest -q
python scripts/experimentos.py
python scripts/figuras.py
python scripts/tablas_xlsx.py
```

`scripts/experimentos.py` usa las semillas fijas de `src/parqueadero/parametros.py` y deja los resultados en `resultados/`. Las figuras y el libro de Excel se generan después con los otros dos scripts. Si solo quiere ver el resumen, está en `resultados/resumen.json`.

## Qué hay en el repositorio

- `src/parqueadero/`: parámetros, generación de llegadas, simulador de eventos discretos, detección del estado estable y cálculo de estadísticas.
- `scripts/`: ejecución de los experimentos, dibujo de las figuras y armado del libro de Excel.
- `tests/`: 9 pruebas de parámetros, simulación y métricas.
- `resultados/`: CSV de las 112 réplicas, resumen por escenario, cinco figuras y `tablas_parqueadero.xlsx`.
- `docs/Gonzalez_Jesus_problemaParqueadero.pdf`: informe final en formato APA.

El material de construcción del documento y de la presentación quedó fuera del repositorio porque es trabajo local.

## Evidencias

- Informe: `docs/Gonzalez_Jesus_problemaParqueadero.pdf`
- Video de sustentación: https://drive.google.com/file/d/1cnUybJg0mE_uzomn9dODBfBNXVebPTQO/view?usp=sharing
- Repositorio: https://github.com/jesusjoelgonca/simulacion-parqueadero
