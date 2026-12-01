"""
Descargador de las fuentes externas al BCRA identificadas en
analisis_fuentes_externas.md como "resueltas" (semáforo verde):

    1. Riesgo país / EMBI Argentina         -> ambito.com (endpoint no oficial)
    2. Brecha cambiaria (CCL, MEP, blue)     -> ambito.com (endpoint no oficial)
    3. Formación Bruta de Capital Fijo (FBKF) + deflactor -> datos.gob.ar (INDEC)
    4. IPC Provincia de Mendoza (proxy 2007-2015)         -> datos.gob.ar
    5. Población (anual y trimestral)                     -> datos.gob.ar (INDEC/Mecon)
    6. Índice de Precios de Materias Primas (IPMP, proxy de términos de intercambio) -> BCRA (Excel estático)
    7. Tasa Fed (DFF) y VIX (VIXCLS)                       -> FRED (requiere API key gratuita)
    8. Índice de Tipo de Cambio Real Multilateral (ITCRM, control real de H2)          -> BCRA (Excel estático)

No se incluyen acá (ver analisis_fuentes_externas.md §1 y §4): deuda del Tesoro
(sin API, archivos sueltos por trimestre) ni déficit primario 2007-2015 (agujero real en
el portal de series) -- ambos exigen una decisión de alcance, no más scraping.

Fuentes no oficiales (ambito.com): son endpoints JSON que alimentan el propio sitio de
ambito.com, sin documentación pública ni SLA. Se probó empíricamente que rangos largos
(~años) devuelven HTTP 400 en los endpoints de dólar, así que este script pagina siempre
por año calendario (mismo criterio defensivo que descargar_series_bcra.py en ../bcra/).

FRED: para activar Fed funds rate y VIX hay que:
    1. Registrarse gratis en https://fred.stlouisfed.org/docs/api/api_key.html
    2. Definir la variable de entorno FRED_API_KEY con esa key antes de correr el script
       (Windows PowerShell:  $env:FRED_API_KEY = "a223f3b66275af1d1f1ca27eeabc287c")
Si la variable no está definida, el script sigue igual con el resto de las fuentes y
avisa por consola que Fed/VIX quedaron sin descargar.

Salidas (en esta misma carpeta):
    - series_externas_long.csv   : formato largo (fecha, variable, rol, hipotesis, fuente, valor)
    - series_externas_wide.csv   : una columna por variable, indexada por fecha
    - diccionario_variables_externas.csv : qué es cada serie, de dónde sale y cobertura obtenida
"""

from __future__ import annotations

import datetime as dt
import io
import os

import pandas as pd
import requests

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "application/json",
}

HOY = dt.date.today()
FRED_API_KEY = os.environ.get("FRED_API_KEY")

# --- 1-2. ambito.com (no oficial): riesgo país + brecha cambiaria ---------------------

AMBITO_SERIES = {
    # nombre_columna: (path del endpoint, año desde el que se pide, rol, hipotesis)
    "riesgo_pais_embi": ("riesgopais/historico-general", 2000, "spread soberano (control/instrumento externo)", "H1"),
    "dolar_ccl": ("dolarrava/cl/historico-general", 2017, "brecha cambiaria, pata CCL", "H2,H4"),
    "dolar_mep": ("dolarrava/mep/historico-general", 2017, "brecha cambiaria, pata MEP", "H2,H4"),
    "dolar_informal": ("dolar/informal/historico-general", 2002, "brecha cambiaria, pata blue (control adicional)", "H2,H4"),
}


def fetch_ambito(path: str, start_year: int) -> pd.DataFrame:
    """Pagina por año calendario: los endpoints de ambito.com devuelven HTTP 400
    en rangos largos (verificado empíricamente, ver analisis_fuentes_externas.md §6)."""
    rows = []
    for year in range(start_year, HOY.year + 1):
        url = f"https://mercados.ambito.com/{path}/{year}-01-01/{year}-12-31"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=30)
            resp.raise_for_status()
            data = resp.json()
        except (requests.RequestException, ValueError):
            continue
        if len(data) > 1:
            rows.extend(data[1:])

    if not rows:
        return pd.DataFrame(columns=["fecha", "valor"])

    ncols = len(rows[0])
    if ncols == 3:
        # dólar informal: Fecha, Compra, Venta -> se usa el promedio
        df = pd.DataFrame(rows, columns=["fecha_str", "compra", "venta"])
        for col in ("compra", "venta"):
            df[col] = df[col].str.replace(",", ".", regex=False).astype(float)
        df["valor"] = (df["compra"] + df["venta"]) / 2
    else:
        df = pd.DataFrame(rows, columns=["fecha_str", "valor_str"])
        df["valor"] = df["valor_str"].str.replace(",", ".", regex=False).astype(float)

    df["fecha"] = pd.to_datetime(df["fecha_str"], dayfirst=True, format="mixed")
    return df[["fecha", "valor"]].drop_duplicates(subset="fecha").sort_values("fecha")


# --- 3-5. datos.gob.ar (API de Series de Tiempo del Estado nacional) ------------------

DATOS_GOB_AR_SERIES = {
    "fbkf_trimestral": ("166.2_F_BRUTAIJO_0_0_19", "Formación bruta de capital fijo (INDEC)", "inversión, variable dependiente", "H2"),
    "fbkf_deflactor": ("113.2_IDGIT_2004_T_29", "Índice de precios implícitos de la FBKF (INDEC)", "deflactor de la inversión", "H2"),
    "ipc_mendoza": ("195.1_NIVEL_GENERAL_0_0_13", "IPC Provincia de Mendoza, base 2010=100 (DEIE)", "IPC alternativo para el tramo 2007-2015", "H7,H8"),
    "poblacion_anual": ("9.1_POB_2004_A_9", "Población de Argentina, anual (INDEC/Mecon)", "N_t, para transformación per cápita", "control"),
    "poblacion_trimestral": ("9.2_P_2004_T_9", "Población de Argentina, trimestral interpolada (INDEC/Mecon)", "N_t, para transformación per cápita", "control"),
}


def fetch_datos_gob_ar(id_serie: str) -> pd.DataFrame:
    resp = requests.get(
        "https://apis.datos.gob.ar/series/api/series",
        headers=HEADERS,
        params={"ids": id_serie, "limit": 5000},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    rows = data.get("data", [])
    df = pd.DataFrame(rows, columns=["fecha", "valor"])
    df["fecha"] = pd.to_datetime(df["fecha"])
    return df


# --- 6. IPMP del BCRA (Excel estático, proxy de términos de intercambio) --------------

IPMP_URL = "https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/IPMPSerie.xlsx"
IPMP_COLUMNS = {
    "ipmp_general": "IPMP general (índice dic-01=100)",
    "ipmp_agropecuario": "IPMP agropecuario",
    "ipmp_metales": "IPMP metales",
    "ipmp_petroleo": "IPMP petróleo",
}


def fetch_ipmp() -> pd.DataFrame:
    resp = requests.get(IPMP_URL, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    df = pd.read_excel(io.BytesIO(resp.content), sheet_name="IPMP diario desde dic-01")
    df = df.iloc[:, :5]
    df.columns = ["fecha", *IPMP_COLUMNS.keys()]
    df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce")
    for col in IPMP_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    # descarta filas de encabezado repetido y notas al pie (ej. "Nota: Datos provisorios...")
    return df.dropna(subset=["fecha", "ipmp_general"])


# --- 7b. ITCRM del BCRA (Excel estático, tipo de cambio real multilateral, control H2) -

ITCRM_URL = "https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/ITCRMSerie.xlsx"


def fetch_itcrm() -> pd.DataFrame:
    """Hoja diaria 'ITCRM y bilaterales', base 17-12-2015=100. Solo se usa la columna
    ITCRM (col. B); las bilaterales por país no hacen falta para el control de H2."""
    resp = requests.get(ITCRM_URL, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    df = pd.read_excel(io.BytesIO(resp.content), sheet_name="ITCRM y bilaterales", header=None, skiprows=2)
    df = df.iloc[:, :2]
    df.columns = ["fecha", "itcrm"]
    df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce")
    df["itcrm"] = pd.to_numeric(df["itcrm"], errors="coerce")
    # descarta filas de nota al pie ("Nota: Datos provisorios...", "Fuente: INDEC...")
    return df.dropna(subset=["fecha", "itcrm"])


# --- 7. FRED: tasa Fed y VIX (requieren API key gratuita) -----------------------------

FRED_SERIES = {
    "fed_funds_rate": ("DFF", "Effective Federal Funds Rate (diaria)", "factor global exógeno (control/instrumento H1)", "H1"),
    "vix": ("VIXCLS", "CBOE Volatility Index (diaria)", "factor global exógeno (control/instrumento H1)", "H1"),
}


def fetch_fred(series_id: str, desde: str = "1996-01-01") -> pd.DataFrame:
    resp = requests.get(
        "https://api.stlouisfed.org/fred/series/observations",
        params={
            "series_id": series_id,
            "api_key": FRED_API_KEY,
            "file_type": "json",
            "observation_start": desde,
        },
        timeout=30,
    )
    resp.raise_for_status()
    obs = resp.json().get("observations", [])
    df = pd.DataFrame(obs)
    if df.empty:
        return pd.DataFrame(columns=["fecha", "valor"])
    df = df[df["value"] != "."]
    df["fecha"] = pd.to_datetime(df["date"])
    df["valor"] = df["value"].astype(float)
    return df[["fecha", "valor"]]


def main():
    long_rows = []
    dict_rows = []

    def registrar(nombre: str, df: pd.DataFrame, descripcion: str, rol: str, hipotesis: str, fuente: str):
        n = len(df)
        print(f"  {nombre}: {n} observaciones" + (f" ({df['fecha'].min().date()} a {df['fecha'].max().date()})" if n else " (sin datos)"))
        for _, row in df.iterrows():
            long_rows.append({
                "fecha": row["fecha"], "variable": nombre, "rol": rol,
                "hipotesis": hipotesis, "fuente": fuente, "valor": row["valor"],
            })
        dict_rows.append({
            "variable": nombre, "descripcion": descripcion, "fuente": fuente,
            "rol_en_modelo": rol, "hipotesis_asociada": hipotesis,
            "n_observaciones": n,
            "primera_fecha_obtenida": df["fecha"].min() if n else None,
            "ultima_fecha_obtenida": df["fecha"].max() if n else None,
        })

    print("=== ambito.com: riesgo país y brecha cambiaria ===")
    for nombre, (path, start_year, rol, hipotesis) in AMBITO_SERIES.items():
        print(f"Descargando {nombre}...")
        df = fetch_ambito(path, start_year)
        registrar(nombre, df, f"ambito.com: {path}", rol, hipotesis, "ambito.com (no oficial)")

    print("\n=== datos.gob.ar: FBKF, IPC Mendoza, población ===")
    for nombre, (id_serie, descripcion, rol, hipotesis) in DATOS_GOB_AR_SERIES.items():
        print(f"Descargando {nombre} (id={id_serie})...")
        df = fetch_datos_gob_ar(id_serie)
        registrar(nombre, df, descripcion, rol, hipotesis, "datos.gob.ar")

    print("\n=== BCRA: IPMP (proxy de términos de intercambio) ===")
    print("Descargando IPMPSerie.xlsx...")
    df_ipmp = fetch_ipmp()
    for col, descripcion in IPMP_COLUMNS.items():
        registrar(col, df_ipmp[["fecha", col]].rename(columns={col: "valor"}).dropna(),
                   descripcion, "términos de intercambio (control global)", "H1", "BCRA (Excel)")

    print("\n=== BCRA: ITCRM (tipo de cambio real multilateral, control H2) ===")
    print("Descargando ITCRMSerie.xlsx...")
    df_itcrm = fetch_itcrm()
    registrar("itcrm", df_itcrm.rename(columns={"itcrm": "valor"}),
              "Índice de Tipo de Cambio Real Multilateral (base 17-12-15=100)",
              "tipo de cambio real (control H2, crowding-out)", "H2", "BCRA (Excel)")

    print("\n=== FRED: tasa Fed y VIX ===")
    if not FRED_API_KEY:
        print("  FRED_API_KEY no está definida -- se omiten fed_funds_rate y vix.")
        print("  Registrate gratis en https://fred.stlouisfed.org/docs/api/api_key.html")
        print("  y definí la variable de entorno FRED_API_KEY antes de re-correr este script.")
    else:
        for nombre, (series_id, descripcion, rol, hipotesis) in FRED_SERIES.items():
            print(f"Descargando {nombre} (FRED id={series_id})...")
            df = fetch_fred(series_id)
            registrar(nombre, df, descripcion, rol, hipotesis, "FRED")

    df_long = pd.DataFrame(long_rows)
    df_long.to_csv("series_externas_long.csv", index=False, encoding="utf-8-sig")

    df_wide = df_long.pivot_table(index="fecha", columns="variable", values="valor", aggfunc="first")
    df_wide = df_wide.sort_index()
    df_wide.to_csv("series_externas_wide.csv", encoding="utf-8-sig")

    df_dict = pd.DataFrame(dict_rows)
    df_dict.to_csv("diccionario_variables_externas.csv", index=False, encoding="utf-8-sig")

    print("\nGuardado: series_externas_long.csv")
    print("Guardado: series_externas_wide.csv")
    print("Guardado: diccionario_variables_externas.csv")


if __name__ == "__main__":
    main()
