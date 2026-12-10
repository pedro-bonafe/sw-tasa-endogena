"""
Tasas activas mensuales del BCRA (API Estadísticas Monetarias v4.0) para H2 §10: ¿el canal de
precio se mantiene si la tasa real se construye con una tasa activa en vez de la BADLAR?

No toca los paneles versionados: escribe un archivo aparte que lee H2/analisis_tasa_real.ipynb.

    idVariable 1216  Tasa de interés de documentos a sola firma a tasa fija (TNA %, mensual, desde 1993)
    idVariable 1199  Tasa de interés de adelantos en cuenta corriente a tasa fija (TNA %, mensual, desde 1990)

Uso (desde esta carpeta):  python descargar_tasas_activas.py
Salida: bcra/tasas_activas_mensual.csv (fecha fin de mes, tasa_documentos_tna, tasa_adelantos_tna).
"""

from pathlib import Path

import pandas as pd
import requests
import urllib3

urllib3.disable_warnings()  # el certificado de api.bcra.gob.ar no valida con la cadena de Python

API = "https://api.bcra.gob.ar/estadisticas/v4.0/monetarias"
SERIES = {1216: "tasa_documentos_tna", 1199: "tasa_adelantos_tna"}
SALIDA = Path(__file__).resolve().parent / "tasas_activas_mensual.csv"


def serie(id_var: int) -> pd.Series:
    filas, offset = [], 0
    while True:
        r = requests.get(f"{API}/{id_var}", params={"desde": "1990-01-01", "limit": 3000, "offset": offset},
                         verify=False, timeout=60)
        r.raise_for_status()
        res = r.json()["results"]
        detalle = res[0]["detalle"] if res and "detalle" in res[0] else res
        filas += detalle
        if len(detalle) < 3000:
            break
        offset += 3000
    s = pd.DataFrame(filas).assign(fecha=lambda d: pd.to_datetime(d["fecha"])).set_index("fecha")["valor"]
    s = s.where(s > 0)  # la API informa 0 en los meses sin dato (adelantos 1990-1993)
    return s.groupby(s.index.to_period("M")).last().rename(SERIES[id_var])


def main() -> None:
    df = pd.concat([serie(i) for i in SERIES], axis=1).sort_index()
    df.index = df.index.to_timestamp("M")
    df.index.name = "fecha"
    df.to_csv(SALIDA)
    print(df.dropna(how="all").agg(["count", "min", "max"]).round(1).to_string())
    print("Escrito:", SALIDA, f"({df.index.min():%Y-%m} a {df.index.max():%Y-%m})")


if __name__ == "__main__":
    main()
