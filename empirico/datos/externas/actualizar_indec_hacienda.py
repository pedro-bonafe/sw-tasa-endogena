"""
Descarga las fuentes que quedaron pendientes en ../../plan_trabajo_restante.md §1 y §3-4
(actividad económica para H2, resultado primario para el SVAR de H8) y las mezcla en los
CSV ya generados por descargar_fuentes_externas.py, sin volver a pegarle a
ambito.com / BCRA (mismo patrón que actualizar_fred.py).

Series agregadas (todas datos.gob.ar, sin autenticación):

    - emae_original            id 143.3_NO_PR_2004_A_21   mensual, 2004-2026, vivo
    - emae_desestacionalizado  id 143.3_NO_PR_2004_A_31   mensual, 2004-2026, vivo
    - pib_nominal_trimestral   id 166.2_PPIB_0_0_3        trimestral, 2006-2024, CONGELADO
    - resultado_primario_spnf  id 452.3_RESULTADO_RIO_0_M_18_54  mensual, 2016-2026, vivo

Nota importante sobre el PIB "clásico" (el que plan_empirico.md pide para el ratio
crédito privado/PIB, dataset 166 "Ingreso nacional... Base 2004"): dejó de actualizarse
después de 2024-Q4 (`is_updated: false` en el propio catálogo) -- mismo dataset del que
sale fbkf_trimestral, que por eso también está congelado ahí. Se descarga igual porque
sigue siendo el único PIB en pesos corrientes disponible (necesario para un ratio en
unidades monetarias, no un índice), pero el ratio crédito/PIB solo va a poder calcularse
hasta 2024-Q4 con esta serie. El EMAE (proxy mensual de actividad, el que usa toda la
literatura argentina cuando el PIB trimestral no está al día) SÍ sigue vivo y es la mejor
opción como control de actividad económica en el panel mensual.
"""

import pandas as pd

from descargar_fuentes_externas import fetch_datos_gob_ar

LONG_PATH = "series_externas_long.csv"
WIDE_PATH = "series_externas_wide.csv"
DICT_PATH = "diccionario_variables_externas.csv"

NUEVAS_SERIES = {
    "emae_original": ("143.3_NO_PR_2004_A_21", "EMAE, índice original base 2004=100 (INDEC)", "actividad económica (proxy mensual de PIB)", "H2"),
    "emae_desestacionalizado": ("143.3_NO_PR_2004_A_31", "EMAE desestacionalizado, base 2004=100 (INDEC)", "actividad económica (proxy mensual de PIB, sin estacionalidad)", "H2"),
    "pib_nominal_trimestral": ("166.2_PPIB_0_0_3", "PIB a precios corrientes, base 2004 (INDEC) -- CONGELADO desde 2024-Q4", "denominador del ratio crédito privado/PIB", "H2"),
    "resultado_primario_spnf": ("452.3_RESULTADO_RIO_0_M_18_54", "Resultado primario del Sector Público Nacional No Financiero, IMIG (Hacienda)", "déficit/superávit primario para el SVAR de H8", "H1,H2,H8"),
}


def main():
    df_long = pd.read_csv(LONG_PATH, parse_dates=["fecha"])
    df_dict = pd.read_csv(DICT_PATH, parse_dates=["primera_fecha_obtenida", "ultima_fecha_obtenida"])

    nombres_nuevos = list(NUEVAS_SERIES.keys())
    df_long = df_long[~df_long["variable"].isin(nombres_nuevos)]
    df_dict = df_dict[~df_dict["variable"].isin(nombres_nuevos)]

    print("=== datos.gob.ar: EMAE, PIB nominal, resultado primario ===")
    nuevas_filas_long = []
    nuevas_filas_dict = []
    for nombre, (id_serie, descripcion, rol, hipotesis) in NUEVAS_SERIES.items():
        print(f"Descargando {nombre} (id={id_serie})...")
        df = fetch_datos_gob_ar(id_serie)
        n = len(df)
        print(f"  {nombre}: {n} observaciones" + (f" ({df['fecha'].min().date()} a {df['fecha'].max().date()})" if n else " (sin datos)"))
        for _, row in df.iterrows():
            nuevas_filas_long.append({
                "fecha": row["fecha"], "variable": nombre, "rol": rol,
                "hipotesis": hipotesis, "fuente": "datos.gob.ar", "valor": row["valor"],
            })
        nuevas_filas_dict.append({
            "variable": nombre, "descripcion": descripcion, "fuente": "datos.gob.ar",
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


if __name__ == "__main__":
    main()
