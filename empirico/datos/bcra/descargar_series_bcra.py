"""
Descargador de series históricas de la API oficial de Estadísticas del BCRA
para la validación empírica del modelo S&W ampliado (ver ../../plan_empirico.md).

API: "APIs Públicas - Estadísticas Monetarias v4.0" (api.bcra.gob.ar/estadisticas/v4.0).
No requiere autenticación. Documentación: manual "principales-variables-v4.pdf"
descargable desde https://www.bcra.gob.ar/apis-banco-central/.

    GET /monetarias                          -> catálogo de variables (idVariable, descripción, etc.)
    GET /monetarias/{idVariable}?desde&hasta -> serie histórica de una variable (máx. 3000 filas/página)

De las 46 fuentes relevadas en catalogo_bcra.csv, la única que realmente sirve para
descargar series históricas limpias es "Principales variables monetarias y financieras"
([46194], enlace_principal -> /apis-banco-central/): las demás fuentes del catálogo son
publicaciones (PDF/XLS) sin API o cubren temas fuera del alcance del modelo (medios de
pago, inclusión financiera, normativa, etc.). Esta API expone además la categoría
"Activos y pasivos del BCRA", que mapea casi 1 a 1 con la notación del capítulo teórico:

    AT_t (adelantos transitorios al Tesoro) -> id 1268
    M_t  (base monetaria)                   -> id 1248
    ℓ_t  (pasivos remunerados del BCRA)     -> ids 1258 (Lebac/Nobac) + 1260 (Leliq/Notaliq,
                                                desde 2018) + 1261 (posición neta de pases)

Fuera de alcance de esta API (no son datos del BCRA, hay que buscarlos aparte, ver
../../plan_empirico.md sección 3): deuda del Tesoro (Mecon), spread EMBI Argentina/Global
(JP Morgan), FBKF (INDEC), déficit primario (Secretaría de Hacienda), IPC oficial fuera de
lo que el propio BCRA republica (INDEC), brecha cambiaria vía CCL/MEP (mercado, no BCRA),
tasa Fed/VIX/términos de intercambio globales (FRED).

Salidas (en esta misma carpeta):
    - series_bcra_long.csv   : formato largo (fecha, id_variable, variable, rol, valor)
    - series_bcra_wide.csv   : una columna por variable, indexada por fecha
    - diccionario_variables_bcra.csv : qué es cada serie, su id, rol en el modelo e hipótesis asociada
"""

from __future__ import annotations

import datetime as dt

import pandas as pd
import requests

API_BASE = "https://api.bcra.gob.ar/estadisticas/v4.0/monetarias"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "application/json",
}

# id -> (nombre corto, rol en el modelo / plan empírico, hipótesis asociada, fecha de inicio a pedir)
VARIABLES = {
    # --- Balance del BCRA (Apéndice E: AT_t, M_t, ell_t) ---
    1268: ("adelantos_transitorios_bcra_tesoro", "AT_t (adelantos transitorios al Tesoro)", "H5", "2003-01-01"),
    1248: ("base_monetaria", "M_t (base monetaria)", "H1,H7", "1996-01-01"),
    1249: ("circulacion_monetaria", "componente de M_t", "H7", "1996-01-01"),
    1258: ("lebac_nobac_otras_letras_ars", "ell_t: Lebac/Nobac en pesos (predecesor pre-2018)", "H1,H3,H5", "2002-01-01"),
    1260: ("leliq_notaliq", "ell_t: LELIQ/NOTALIQ (2018-2023)", "H1,H3,H5", "2018-01-01"),
    1261: ("pases_posicion_neta", "ell_t: posición neta de pases (pasivos-activos)", "H1,H3,H5", "1996-01-01"),
    1262: ("pases_posicion_pasiva", "ell_t: posición de pases pasivos", "H1,H3,H5", "1996-01-01"),
    1244: ("reservas_internacionales_usd", "reservas internacionales (control H1/H8)", "H1,H8", "1996-01-01"),

    # --- Tasas de interés: proxies de r_t y de la tasa de política ---
    162: ("tasa_pases_pasivos_1d", "r_t: tasa de política vía pases pasivos a 1 día (hasta jul-2024)", "H1,H2", "2004-01-01"),
    164: ("tasa_pases_activos_1d", "r_t: tasa de pases activos a 1 día (hasta jul-2025)", "H1,H2", "2007-01-01"),
    150: ("tasa_pases_terceros_1d", "r_t: tasa de pases entre terceros a 1 día (serie continua 2008-hoy)", "H1,H2", "2008-01-01"),
    7: ("badlar_bancos_privados_tna", "r_t proxy: BADLAR bancos privados (TNA)", "H1,H2,H4", "1999-01-01"),
    44: ("tamar_bancos_privados_tna", "r_t proxy: TAMAR bancos privados (TNA, benchmark desde oct-2024)", "H1,H2,H4", "2024-10-01"),

    # --- Sector real / crowding-out (H2) ---
    26: ("prestamos_sector_privado", "crédito privado (proxy de crowding-out, H2)", "H2", "1996-01-01"),

    # --- Tipo de cambio (control + régimen cambiario) ---
    5: ("tipo_cambio_mayorista_referencia", "tipo de cambio oficial (control; brecha cambiaria pata oficial)", "H2,H4", "2002-01-01"),
    4: ("tipo_cambio_minorista", "tipo de cambio minorista", "control", "2010-01-01"),
    1187: ("banda_cambiaria_limite_inferior", "régimen de bandas cambiarias, límite inferior (2025+)", "H4", "2024-01-01"),
    1188: ("banda_cambiaria_limite_superior", "régimen de bandas cambiarias, límite superior (2025+)", "H4", "2024-01-01"),

    # --- Precios / inflación (H7, calibración) ---
    27: ("inflacion_mensual", "inflación mensual (IPC, republicado por BCRA)", "H7,H8", "1943-01-01"),
    28: ("inflacion_interanual", "inflación interanual (IPC)", "H7,H8", "1944-01-01"),
    29: ("rem_ipc_mediana_12m", "expectativas de inflación a 12 meses (REM)", "H7", "2004-01-01"),
    30: ("cer", "Coeficiente de Estabilización de Referencia (deflactor real)", "control", "2002-01-01"),
}

HOY = dt.date.today().isoformat()


def fetch_series(id_variable: str, desde: str, hasta: str = HOY) -> pd.DataFrame:
    """Trae una serie completa pidiendo de a un año calendario (<=366 filas, bajo el límite de 3000)."""
    desde_dt = dt.date.fromisoformat(desde)
    hasta_dt = dt.date.fromisoformat(hasta)

    frames = []
    year = desde_dt.year
    while year <= hasta_dt.year:
        chunk_desde = max(desde_dt, dt.date(year, 1, 1))
        chunk_hasta = min(hasta_dt, dt.date(year, 12, 31))

        resp = requests.get(
            f"{API_BASE}/{id_variable}",
            headers=HEADERS,
            params={
                "desde": chunk_desde.isoformat(),
                "hasta": chunk_hasta.isoformat(),
                "limit": 3000,
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()

        results = data.get("results", [])
        detalle = results[0]["detalle"] if results else []
        if detalle:
            frames.append(pd.DataFrame(detalle))

        year += 1

    if not frames:
        return pd.DataFrame(columns=["fecha", "valor"])

    df = pd.concat(frames, ignore_index=True)
    df["fecha"] = pd.to_datetime(df["fecha"])
    return df.drop_duplicates(subset="fecha").sort_values("fecha")


def main():
    long_rows = []
    dict_rows = []

    for id_variable, (nombre, rol, hipotesis, desde) in VARIABLES.items():
        print(f"Descargando id={id_variable} ({nombre}) desde {desde}...")
        df = fetch_series(id_variable, desde)
        print(f"  {len(df)} observaciones ({df['fecha'].min()} a {df['fecha'].max()})" if len(df) else "  sin datos")

        for _, row in df.iterrows():
            long_rows.append({
                "fecha": row["fecha"],
                "id_variable": id_variable,
                "variable": nombre,
                "rol": rol,
                "hipotesis": hipotesis,
                "valor": row["valor"],
            })

        dict_rows.append({
            "id_variable": id_variable,
            "variable": nombre,
            "rol_en_modelo": rol,
            "hipotesis_asociada": hipotesis,
            "primera_fecha_pedida": desde,
            "n_observaciones": len(df),
            "primera_fecha_obtenida": df["fecha"].min() if len(df) else None,
            "ultima_fecha_obtenida": df["fecha"].max() if len(df) else None,
        })

    df_long = pd.DataFrame(long_rows)
    df_long.to_csv("series_bcra_long.csv", index=False, encoding="utf-8-sig")

    df_wide = df_long.pivot_table(index="fecha", columns="variable", values="valor", aggfunc="first")
    df_wide = df_wide.sort_index()
    df_wide.to_csv("series_bcra_wide.csv", encoding="utf-8-sig")

    df_dict = pd.DataFrame(dict_rows)
    df_dict.to_csv("diccionario_variables_bcra.csv", index=False, encoding="utf-8-sig")

    print("\nGuardado: series_bcra_long.csv")
    print("Guardado: series_bcra_wide.csv")
    print("Guardado: diccionario_variables_bcra.csv")


if __name__ == "__main__":
    main()
