"""
Descarga SOLO las series de FRED (DFF, VIXCLS) y las mezcla en los CSV ya
generados por descargar_fuentes_externas.py, sin volver a pegarle a
ambito.com / datos.gob.ar / BCRA.

Reutiliza fetch_fred() y FRED_SERIES del script principal (import no ejecuta
main() porque está bajo `if __name__ == "__main__"`).
"""

import pandas as pd

from descargar_fuentes_externas import FRED_API_KEY, FRED_SERIES, fetch_fred

if not FRED_API_KEY:
    raise SystemExit(
        "FRED_API_KEY no está definida en esta sesión. "
        "Seteala con: $env:FRED_API_KEY = \"tu_key_aca\""
    )

LONG_PATH = "series_externas_long.csv"
WIDE_PATH = "series_externas_wide.csv"
DICT_PATH = "diccionario_variables_externas.csv"

df_long = pd.read_csv(LONG_PATH, parse_dates=["fecha"])
df_dict = pd.read_csv(DICT_PATH, parse_dates=["primera_fecha_obtenida", "ultima_fecha_obtenida"])

nombres_fred = list(FRED_SERIES.keys())
df_long = df_long[~df_long["variable"].isin(nombres_fred)]
df_dict = df_dict[~df_dict["variable"].isin(nombres_fred)]

print("=== FRED: tasa Fed y VIX ===")
nuevas_filas_long = []
nuevas_filas_dict = []
for nombre, (series_id, descripcion, rol, hipotesis) in FRED_SERIES.items():
    print(f"Descargando {nombre} (FRED id={series_id})...")
    df = fetch_fred(series_id)
    n = len(df)
    print(f"  {nombre}: {n} observaciones" + (f" ({df['fecha'].min().date()} a {df['fecha'].max().date()})" if n else " (sin datos)"))
    for _, row in df.iterrows():
        nuevas_filas_long.append({
            "fecha": row["fecha"], "variable": nombre, "rol": rol,
            "hipotesis": hipotesis, "fuente": "FRED", "valor": row["valor"],
        })
    nuevas_filas_dict.append({
        "variable": nombre, "descripcion": descripcion, "fuente": "FRED",
        "rol_en_modelo": rol, "hipotesis_asociada": hipotesis,
        "n_observaciones": n,
        "primera_fecha_obtenida": df["fecha"].min() if n else None,
        "ultima_fecha_obtenida": df["fecha"].max() if n else None,
    })

df_long = pd.concat([df_long, pd.DataFrame(nuevas_filas_long)], ignore_index=True)
df_long.to_csv(LONG_PATH, index=False, encoding="utf-8-sig")

df_wide = df_long.pivot_table(index="fecha", columns="variable", values="valor", aggfunc="first")
df_wide = df_wide.sort_index()
df_wide.to_csv(WIDE_PATH, encoding="utf-8-sig")

df_dict = pd.concat([df_dict, pd.DataFrame(nuevas_filas_dict)], ignore_index=True)
df_dict.to_csv(DICT_PATH, index=False, encoding="utf-8-sig")

print("\nActualizado:", LONG_PATH, WIDE_PATH, DICT_PATH)
