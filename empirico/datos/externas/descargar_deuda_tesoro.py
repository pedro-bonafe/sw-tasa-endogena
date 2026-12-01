"""
Resuelve (parcialmente) el gap de stock de deuda del Tesoro documentado en
analisis_fuentes_externas.md §1: no hay una serie única con API, pero
la Secretaría de Finanzas sigue publicando, para cada trimestre desde 2007,
un informe Excel con una hoja "serie por trimestre" que trae los últimos ~5
trimestres. Descargando un archivo por año (el de diciembre, cuando existe)
alcanza para reconstruir la serie trimestral completa por superposición, sin
tener que bajar los ~76 archivos trimestrales individuales.

Concepto usado (decisión del usuario, 2026-09-22): "deuda bruta total, sin
ajustar" -- se toma la fila que cada informe llama su total de deuda bruta,
tal cual la define ese informe, sin intentar forzar un perímetro idéntico
entre vintages (ver la nota de la fila III más abajo). Está en USD (así
publican todos los informes); se deja en USD acá y se convierte a ARS +
se deflacta en ../paneles/armonizar_datos.py con el tipo de cambio y los 3
deflactores ya usados para el resto de las variables reales del panel
(mismo patrón que adelantos_transitorios_bcra_tesoro).

Tres vintages de formato, verificados manualmente en este orden:

  1. 1992-2009 (hoja 'A.11.2' del informe de deuda a diciembre 2009): serie
     ANUAL completa 1992-2009 en un solo archivo -- fila 'I- TOTAL DEUDA
     PUBLICA'. No hay error de perímetro acá, es la fila única del informe.

  2. Marzo-2010 (hoja 'A.11.1' del informe de deuda a marzo 2010): ventana
     de 4 trimestres (jun-2009 a mar-2010) -- se usa solo para sumar el dato
     de marzo-2010, ya que dic-2009 coincide con el anexo anual (validación
     cruzada: 147.119,43 millones de USD en ambas fuentes).

  3. 2013-2026 (hoja 'A.2.1', un archivo de diciembre por año): ventana de
     ~5 trimestres cada uno, con superposición entre años consecutivos.
     Acá el nombre de la fila cambia de "I- DEUDA BRUTA + VALORES
     NEGOCIABLES VINCULADOS AL PBI" (que suma los warrants atados al PBI
     por arriba de la deuda bruta) a "II- DEUDA BRUTA" / "II- TOTAL DEUDA
     PÚBLICA BRUTA" (el total sin esos warrants, dos filas más abajo) --
     se busca explícitamente la fila "II-" cuando existe, que es la más
     comparable entre 2013 y 2026.

GAP QUE QUEDA SIN RESOLVER Y ESTE SCRIPT NO INTENTA CERRAR (decisión de
alcance, no de scraping -- avisar si hace falta cerrarlo):

    jun-2010 a sep-2012 (10 trimestres). En ese tramo la Secretaría de
    Finanzas solo publicó la base de datos completa bono-por-bono en
    formato Access (.mdb, ~60 MB, sin tabla de totales) o el informe en
    PDF (sin tabla extraíble directo) -- ninguno de los dos es un archivo
    Excel con un total ya calculado. Cerrar este tramo requeriría sumar el
    .mdb con un driver de Access o extraer tablas de PDF, que es un orden
    de magnitud más de trabajo que el resto de este script y no se hizo
    sin confirmarlo antes con el usuario.

Salida: agrega (no reemplaza) la variable `deuda_tesoro_bruta_usd` a
series_externas_{long,wide}.csv y diccionario_variables_externas.csv, en
millones de USD, a frecuencia trimestral con el hueco 2010-2012 documentado
arriba y en la propia descripción del diccionario.
"""

from __future__ import annotations

import datetime as dt
import io
import warnings

import pandas as pd
import requests
import urllib3

warnings.filterwarnings("ignore", category=urllib3.exceptions.InsecureRequestWarning)

LONG_PATH = "series_externas_long.csv"
WIDE_PATH = "series_externas_wide.csv"
DICT_PATH = "diccionario_variables_externas.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
}

NOMBRE_VARIABLE = "deuda_tesoro_bruta_usd"

# Un archivo por año (el de diciembre cuando existe) -- suficiente porque cada
# uno trae ~5 trimestres hacia atrás. URLs verificadas manualmente (HTTP 200).
BASE = "https://www.argentina.gob.ar/sites/default/files/"
ARCHIVOS_TRIMESTRALES = {
    2013: BASE + "deuda_publica_31-12-2013.xlsx",
    2014: BASE + "deuda_publica_31-12-2014.xlsx",
    2015: BASE + "deuda_publica_31-12-2015.xlsx",
    2016: BASE + "deuda_publica_31-12-2016.xlsx",
    2017: BASE + "deuda_publica_31-12-2017_1.xlsx",
    2018: BASE + "deuda_publica_31-12-2018_0.xlsx",
    2019: BASE + "deuda_publica_31-12-2019.xlsx",
    2020: BASE + "deuda_publica_31-12-2020.xlsx",
    2021: BASE + "deuda_publica_31-12-2021.xlsx",
    2022: BASE + "deuda_publica_31-12-2022.xlsx",
    2023: BASE + "deuda_publica_31-12-2023.xlsx",
    2024: BASE + "deuda_publica_31-12-2024.xlsx",
    2025: BASE + "deuda_publica_31-12-2025.xlsx",
    2026: BASE + "deuda_publica_31-03-2026.xlsx",  # último disponible al momento de escribir esto
}
ARCHIVO_ANUAL_1992_2009 = BASE + "deuda_publica_31-12-2009.xls"
ARCHIVO_MAR_2010 = BASE + "deuda_publica_31-03-2010.xls"


def _descargar(url: str) -> pd.ExcelFile:
    resp = requests.get(url, headers=HEADERS, timeout=60, verify=False)
    resp.raise_for_status()
    return pd.ExcelFile(io.BytesIO(resp.content))


def _es_fila_valores(row: pd.Series, desde_col: int) -> pd.Series:
    valores = row.iloc[desde_col:]
    return valores[pd.to_numeric(valores, errors="coerce").notna()]


def parse_anual_1992_2009(xl: pd.ExcelFile) -> pd.DataFrame:
    """Hoja A.11.2: fechas de fin de año en una fila, 'I- TOTAL DEUDA PUBLICA' en otra."""
    df = xl.parse("A.11.2", header=None)
    fila_fechas = fila_total = None
    for i in range(len(df)):
        row = df.iloc[i]
        primera_celda = row.iloc[2] if len(row) > 2 else None
        if isinstance(primera_celda, str) and "31/12/92" in primera_celda:
            fila_fechas = i
        for j, celda in enumerate(row):
            if isinstance(celda, str) and "TOTAL DEUDA PUBLICA" in celda.upper():
                fila_total = (i, j)
                break
    if fila_fechas is None or fila_total is None:
        raise ValueError("No se encontraron las filas de fecha/total en A.11.2")

    fila_i, col_label = fila_total
    fechas_raw = df.iloc[fila_fechas, col_label:].tolist()
    valores_raw = df.iloc[fila_i, col_label:].tolist()
    fechas, valores = [], []
    for f, v in zip(fechas_raw, valores_raw):
        if isinstance(f, str) and "31/12/92" in f:
            fechas.append(pd.Timestamp("1992-12-31"))
        elif isinstance(f, (pd.Timestamp, dt.datetime)):
            fechas.append(pd.Timestamp(f))
        else:
            continue
        valores.append(v)
    out = pd.DataFrame({"fecha": fechas, "valor_millones_usd": pd.to_numeric(pd.Series(valores), errors="coerce")})
    return out.dropna()


def _buscar_fila_deuda_bruta(df: pd.DataFrame) -> tuple[int, int] | None:
    """Prioriza una fila 'II- ... DEUDA ... BRUTA' (deuda bruta sin agregar
    valores negociables vinculados al PBI); si no existe, cae a la fila
    'I- TOTAL DEUDA ...' del informe (vintages viejos sin la palabra 'bruta')."""
    candidatos_ii = []
    candidatos_i = []
    for i in range(len(df)):
        row = df.iloc[i]
        for j, celda in enumerate(row):
            if not isinstance(celda, str):
                continue
            celda_up = celda.upper()
            if "DEUDA" in celda_up and "BRUTA" in celda_up:
                if celda_up.strip().startswith("II"):
                    candidatos_ii.append((i, j))
                elif celda_up.strip().startswith("I"):
                    candidatos_i.append((i, j))
                break
            if "TOTAL DEUDA" in celda_up and celda_up.strip().startswith("I"):
                candidatos_i.append((i, j))
                break
    if candidatos_ii:
        return candidatos_ii[0]
    if candidatos_i:
        return candidatos_i[0]
    return None


def parse_ventana_trimestral(df: pd.DataFrame) -> pd.DataFrame:
    """Hojas A.2.1 (2013-2026) y A.11.1 (2010): fila de encabezado 'Saldo al
    DD/MM/YYYY' emparejada con la fila de deuda bruta total encontrada arriba."""
    pos = _buscar_fila_deuda_bruta(df)
    if pos is None:
        raise ValueError("No se encontró una fila de deuda bruta total en esta hoja")
    fila_total, col_label = pos

    fila_fechas = None
    for i in range(max(0, fila_total - 6), fila_total):
        row = df.iloc[i]
        n_saldo = sum(1 for c in row if isinstance(c, str) and c.strip().upper().startswith("SALDO AL"))
        if n_saldo >= 2:
            fila_fechas = i
            break
    if fila_fechas is None:
        raise ValueError("No se encontró la fila de encabezado 'Saldo al ...' cerca de la fila de total")

    fechas_raw = df.iloc[fila_fechas, col_label:].tolist()
    valores_raw = df.iloc[fila_total, col_label:].tolist()
    fechas, valores = [], []
    for f, v in zip(fechas_raw, valores_raw):
        if not (isinstance(f, str) and f.strip().upper().startswith("SALDO AL")):
            continue
        fecha_str = f.strip().upper().replace("SALDO AL", "").strip()
        fecha = pd.to_datetime(fecha_str, dayfirst=True, errors="coerce")
        if pd.isna(fecha):
            continue
        fechas.append(fecha)
        valores.append(v)
    out = pd.DataFrame({"fecha": fechas, "valor_miles_usd": pd.to_numeric(pd.Series(valores), errors="coerce")})
    out["valor_millones_usd"] = out["valor_miles_usd"] / 1000
    return out.dropna(subset=["valor_millones_usd"])[["fecha", "valor_millones_usd"]]


def main():
    print("=== Secretaría de Finanzas: stock de deuda del Tesoro (bruta total, USD) ===")
    partes = []

    print(f"Descargando anexo anual 1992-2009 ({ARCHIVO_ANUAL_1992_2009})...")
    xl = _descargar(ARCHIVO_ANUAL_1992_2009)
    df_anual = parse_anual_1992_2009(xl)
    print(f"  {len(df_anual)} observaciones anuales, {df_anual['fecha'].min().date()} a {df_anual['fecha'].max().date()}")
    partes.append(df_anual)

    print(f"Descargando marzo-2010 ({ARCHIVO_MAR_2010})...")
    try:
        xl = _descargar(ARCHIVO_MAR_2010)
        df_mar10 = xl.parse("A.11.1", header=None)
        df_mar10 = parse_ventana_trimestral(df_mar10)
        print(f"  {len(df_mar10)} observaciones, {df_mar10['fecha'].min().date()} a {df_mar10['fecha'].max().date()}")
        partes.append(df_mar10)
    except Exception as exc:
        print(f"  [ERROR] {exc}")

    for anio, url in ARCHIVOS_TRIMESTRALES.items():
        print(f"Descargando {anio} ({url})...")
        try:
            xl = _descargar(url)
            hoja = "A.2.1"
            df_year = xl.parse(hoja, header=None)
            df_year = parse_ventana_trimestral(df_year)
            print(f"  {len(df_year)} observaciones, {df_year['fecha'].min().date()} a {df_year['fecha'].max().date()}")
            partes.append(df_year)
        except Exception as exc:
            print(f"  [ERROR] {url} -> {exc}")

    df_todo = pd.concat(partes, ignore_index=True)
    df_todo = df_todo.drop_duplicates(subset="fecha").sort_values("fecha").reset_index(drop=True)
    print(f"\n{len(df_todo)} observaciones totales tras sacar duplicados por superposición entre años.")
    print(df_todo.to_string(index=False))

    # --- empalmar en series_externas_long.csv / wide.csv ---
    df_long = pd.read_csv(LONG_PATH, parse_dates=["fecha"])
    df_long = df_long[df_long["variable"] != NOMBRE_VARIABLE]

    df_nuevo_long = df_todo.rename(columns={"valor_millones_usd": "valor"}).assign(
        variable=NOMBRE_VARIABLE,
        rol="stock de deuda del Tesoro (b^T_t del Apéndice E, término cruzado)",
        hipotesis="H5",
        fuente="Secretaría de Finanzas (informes trimestrales de deuda pública)",
    )[["fecha", "variable", "rol", "hipotesis", "fuente", "valor"]]

    df_long = pd.concat([df_long, df_nuevo_long], ignore_index=True).sort_values(["variable", "fecha"])
    df_long.to_csv(LONG_PATH, index=False, encoding="utf-8-sig")

    df_wide = df_long.pivot_table(index="fecha", columns="variable", values="valor", aggfunc="first")
    df_wide = df_wide.sort_index()
    df_wide.to_csv(WIDE_PATH, encoding="utf-8-sig")

    df_dict = pd.read_csv(DICT_PATH, parse_dates=["primera_fecha_obtenida", "ultima_fecha_obtenida"])
    df_dict = df_dict[df_dict["variable"] != NOMBRE_VARIABLE]
    df_dict = pd.concat([df_dict, pd.DataFrame([{
        "variable": NOMBRE_VARIABLE,
        "descripcion": (
            "Deuda bruta total del Tesoro/Sector Público Nacional, en millones de USD -- "
            "1992-2009 anual (informe dic-2009, anexo A.11.2); 2010 solo mar-2010 (informe "
            "mar-2010, A.11.1); HUECO jun-2010 a sep-2012 (solo disponible en base Access "
            ".mdb bono-por-bono o PDF, no en Excel con total, ver docstring del script); "
            "2013-2026 trimestral (un informe de diciembre por año, ventana de 5 trimestres "
            "c/u, hoja A.2.1). Concepto 'deuda bruta total sin ajustar', tal como lo define "
            "cada informe -- el perímetro exacto no es 100% idéntico entre vintages "
            "(pre-2016: Sector Público Nacional; 2016+: Administración Central)."
        ),
        "fuente": "Secretaría de Finanzas (informes trimestrales de deuda pública, USD)",
        "rol_en_modelo": "stock de deuda del Tesoro (b^T_t del Apéndice E, término cruzado)",
        "hipotesis_asociada": "H5",
        "n_observaciones": len(df_todo),
        "primera_fecha_obtenida": df_todo["fecha"].min(),
        "ultima_fecha_obtenida": df_todo["fecha"].max(),
    }])], ignore_index=True)
    df_dict.to_csv(DICT_PATH, index=False, encoding="utf-8-sig")

    print("\nActualizado:", LONG_PATH, WIDE_PATH, DICT_PATH)
    print(f"{NOMBRE_VARIABLE}: {df_todo['fecha'].min().date()} a {df_todo['fecha'].max().date()}, "
          f"{len(df_todo)} observaciones. Hueco documentado: jun-2010 a sep-2012.")


if __name__ == "__main__":
    main()
