"""
Descarga SOLO el ITCRM (BCRA, Excel estático) y lo mezcla en los CSV ya
generados por descargar_fuentes_externas.py, sin volver a pegarle al resto
de las fuentes (ambito.com / datos.gob.ar / IPMP / FRED).

Reutiliza fetch_itcrm() del script principal (import no ejecuta main()
porque está bajo `if __name__ == "__main__"`).
"""

import pandas as pd

from descargar_fuentes_externas import fetch_itcrm

LONG_PATH = "series_externas_long.csv"
WIDE_PATH = "series_externas_wide.csv"
DICT_PATH = "diccionario_variables_externas.csv"

df_long = pd.read_csv(LONG_PATH, parse_dates=["fecha"])
df_dict = pd.read_csv(DICT_PATH, parse_dates=["primera_fecha_obtenida", "ultima_fecha_obtenida"])

df_long = df_long[df_long["variable"] != "itcrm"]
df_dict = df_dict[df_dict["variable"] != "itcrm"]

print("=== BCRA: ITCRM (tipo de cambio real multilateral, control H2) ===")
print("Descargando ITCRMSerie.xlsx...")
df = fetch_itcrm()
n = len(df)
print(f"  itcrm: {n} observaciones" + (f" ({df['fecha'].min().date()} a {df['fecha'].max().date()})" if n else " (sin datos)"))

nuevas_filas_long = [
    {"fecha": row["fecha"], "variable": "itcrm",
     "rol": "tipo de cambio real (control H2, crowding-out)", "hipotesis": "H2",
     "fuente": "BCRA (Excel)", "valor": row["itcrm"]}
    for _, row in df.iterrows()
]
nuevas_filas_dict = [{
    "variable": "itcrm", "descripcion": "Índice de Tipo de Cambio Real Multilateral (base 17-12-15=100)",
    "fuente": "BCRA (Excel)", "rol_en_modelo": "tipo de cambio real (control H2, crowding-out)",
    "hipotesis_asociada": "H2", "n_observaciones": n,
    "primera_fecha_obtenida": df["fecha"].min() if n else None,
    "ultima_fecha_obtenida": df["fecha"].max() if n else None,
}]

df_long = pd.concat([df_long, pd.DataFrame(nuevas_filas_long)], ignore_index=True)
df_long.to_csv(LONG_PATH, index=False, encoding="utf-8-sig")

df_wide = df_long.pivot_table(index="fecha", columns="variable", values="valor", aggfunc="first")
df_wide = df_wide.sort_index()
df_wide.to_csv(WIDE_PATH, encoding="utf-8-sig")

df_dict = pd.concat([df_dict, pd.DataFrame(nuevas_filas_dict)], ignore_index=True)
df_dict.to_csv(DICT_PATH, index=False, encoding="utf-8-sig")

print("\nActualizado:", LONG_PATH, WIDE_PATH, DICT_PATH)
