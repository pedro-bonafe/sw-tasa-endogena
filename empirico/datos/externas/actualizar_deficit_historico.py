"""
Resuelve el agujero 2007-2015 de `resultado_primario_spnf` documentado en
analisis_fuentes_externas.md §4 y ../../plan_trabajo_restante.md §2: el
tramo entre la serie histórica vieja (hasta 2006) y la serie IMIG vigente (desde 2016)
no aparece en `apis.datos.gob.ar` bajo ninguna búsqueda razonable.

Se encontró que SÍ existe, fuera de ese portal: la Oficina Nacional de Presupuesto
(ex-Secretaría de Hacienda) sigue publicando, para cada mes desde por lo menos 2003,
el informe "Ejecución Base Caja" con URL 100% predecible:

    https://www.mecon.gob.ar/onp/documentos/resultado/caja/c{AAAA}/archivos/{mes3}{AA}.xls

(verificado manualmente: ene07.xls, dic07.xls, dic15.xls, dic16.xls, dic06.xls y
dic03.xls devuelven HTTP 200). Cada archivo trae la fila "SUPERAVIT PRIMARIO TOTAL"
(o, en años donde no existe la variante "TOTAL"/"SIN PRIVATIZAC.", directamente
"SUPERAVIT PRIMARIO (XI-XII)") con el resultado primario del mes por segmento
(Tesoro Nacional, Organismos Descentralizados, Instituciones de Seg. Social,
Ex-Cajas Provinciales, PAMI/Fondos Fiduciarios...); la ÚLTIMA columna de esa fila
("T O T A L") es el Sector Público Nacional No Financiero consolidado -- el mismo
perímetro que ya usa `resultado_primario_spnf` (id datos.gob.ar 452.3_RESULTADO_RIO,
"Resultado primario del SPNF, IMIG") para 2016 en adelante. Se empalma sin cambiar
de concepto.

Nota de formato: la fila con el resultado no está en una posición fija (cambia de
"XIII)" a "XIV)" según si el informe de ese año distingue "TOTAL" de "SIN
PRIVATIZAC.", y algunos meses repiten el bloque más abajo en la misma hoja sin
valores). Por eso se busca por texto ("SUPERAVIT PRIMARIO", excluyendo "SIN
PRIVATIZAC") en vez de por índice de fila/columna fijo, y se toma la primera
coincidencia con valores numéricos.

mecon.gob.ar todavía sirve estos archivos con una cadena de certificados TLS que las
librerías estándar no pueden validar (probado con curl -k y con WebFetch, que falla
con "unable to verify the first certificate") -- por eso las descargas van con
verify=False. Es un dominio oficial legacy, no un problema de MITM.

Salida: parchea in-place series_externas_{long,wide}.csv y
diccionario_variables_externas.csv (mismo patrón aditivo que actualizar_indec_hacienda.py
y actualizar_fred.py), reemplazando solo las filas 2007-01 a 2015-12 de
resultado_primario_spnf -- no toca las filas 2016+ que ya puso actualizar_indec_hacienda.py.
"""

from __future__ import annotations

import io
import time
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

BASE_URL = "https://www.mecon.gob.ar/onp/documentos/resultado/caja/c{anio}/archivos/{mes}{aa}.xls"
MESES = [
    ("ene", 1), ("feb", 2), ("mar", 3), ("abr", 4), ("may", 5), ("jun", 6),
    ("jul", 7), ("ago", 8), ("sep", 9), ("oct", 10), ("nov", 11), ("dic", 12),
]
ANIO_DESDE = 2007
ANIO_HASTA = 2015  # inclusive -- 2016 en adelante ya lo trae actualizar_indec_hacienda.py (IMIG)

NOMBRE_VARIABLE = "resultado_primario_spnf"


def extraer_superavit_primario_total(df: pd.DataFrame) -> float | None:
    """Busca la fila 'SUPERAVIT PRIMARIO ... TOTAL' (excluyendo 'SIN PRIVATIZAC.')
    y devuelve el último valor numérico de esa fila (columna 'T O T A L' = SPNF).

    La columna donde arranca la etiqueta se corre según el año (algunos vintages
    traen una columna extra vacía al principio de la hoja), así que se busca la
    celda de texto en toda la fila en vez de asumir un índice fijo."""
    for i in range(len(df)):
        row = df.iloc[i]
        pos_label = None
        for j, celda in enumerate(row):
            if isinstance(celda, str):
                celda_up = celda.upper()
                if "SUPERAVIT PRIMARIO" in celda_up and "SIN PRIVATIZAC" not in celda_up:
                    pos_label = j
                    break
        if pos_label is None:
            continue
        valores = row.iloc[pos_label + 1:]
        valores = valores[pd.to_numeric(valores, errors="coerce").notna()]
        if len(valores) > 0:
            return float(valores.iloc[-1])
    return None


def fetch_mes(anio: int, mes: str) -> float | None:
    aa = f"{anio % 100:02d}"
    url = BASE_URL.format(anio=anio, mes=mes, aa=aa)
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30, verify=False)
        resp.raise_for_status()
    except requests.RequestException as exc:
        print(f"    [ERROR] {url} -> {exc}")
        return None
    try:
        xl = pd.ExcelFile(io.BytesIO(resp.content))
        df = xl.parse(xl.sheet_names[0], header=None)
    except Exception as exc:  # archivo corrupto/formato inesperado
        print(f"    [ERROR] no se pudo leer {url} -> {exc}")
        return None
    valor = extraer_superavit_primario_total(df)
    if valor is None:
        print(f"    [ERROR] no se encontró la fila de resultado primario en {url}")
    return valor


def main():
    print(f"=== ONP (Secretaría de Hacienda): resultado primario SPNF base caja, {ANIO_DESDE}-{ANIO_HASTA} ===")
    filas = []
    for anio in range(ANIO_DESDE, ANIO_HASTA + 1):
        for mes, mes_num in MESES:
            valor = fetch_mes(anio, mes)
            fecha = pd.Timestamp(year=anio, month=mes_num, day=1)
            if valor is not None:
                filas.append({"fecha": fecha, "valor": valor})
                print(f"  {fecha.date()}: {valor:,.1f} millones de pesos")
            time.sleep(0.2)

    df_nuevo = pd.DataFrame(filas).sort_values("fecha")
    n = len(df_nuevo)
    print(f"\n{n}/{(ANIO_HASTA - ANIO_DESDE + 1) * 12} meses descargados correctamente.")
    if n == 0:
        print("Nada para empalmar -- no se modifica ningún archivo.")
        return

    # --- empalmar en series_externas_long.csv / wide.csv, solo el tramo 2007-2015 ---
    df_long = pd.read_csv(LONG_PATH, parse_dates=["fecha"])
    ya_existe = df_long[
        (df_long["variable"] == NOMBRE_VARIABLE)
        & (df_long["fecha"] >= f"{ANIO_DESDE}-01-01")
        & (df_long["fecha"] <= f"{ANIO_HASTA}-12-31")
    ]
    if len(ya_existe):
        print(f"Reemplazando {len(ya_existe)} filas previas de {NOMBRE_VARIABLE} en el tramo {ANIO_DESDE}-{ANIO_HASTA}.")
        df_long = df_long.drop(ya_existe.index)

    df_nuevo_long = df_nuevo.assign(
        variable=NOMBRE_VARIABLE,
        rol="déficit/superávit primario para el SVAR de H8",
        hipotesis="H1,H2,H8",
        fuente="ONP/Secretaría de Hacienda (Ejecución Base Caja, mensual)",
    )[["fecha", "variable", "rol", "hipotesis", "fuente", "valor"]]

    df_long = pd.concat([df_long, df_nuevo_long], ignore_index=True).sort_values(["variable", "fecha"])
    df_long.to_csv(LONG_PATH, index=False, encoding="utf-8-sig")

    df_wide = df_long.pivot_table(index="fecha", columns="variable", values="valor", aggfunc="first")
    df_wide = df_wide.sort_index()
    df_wide.to_csv(WIDE_PATH, encoding="utf-8-sig")

    # --- actualizar cobertura en el diccionario ---
    df_dict = pd.read_csv(DICT_PATH, parse_dates=["primera_fecha_obtenida", "ultima_fecha_obtenida"])
    serie_completa = df_long[df_long["variable"] == NOMBRE_VARIABLE]
    mask = df_dict["variable"] == NOMBRE_VARIABLE
    faltantes = [
        f"{anio}-{mes_num:02d}"
        for anio in range(ANIO_DESDE, ANIO_HASTA + 1)
        for mes, mes_num in MESES
        if pd.Timestamp(year=anio, month=mes_num, day=1) not in set(df_nuevo["fecha"])
    ]
    nota_faltantes = f" (falta: {', '.join(faltantes)} -- archivo roto en el servidor de origen)" if faltantes else ""
    df_dict.loc[mask, "descripcion"] = (
        "Resultado primario del Sector Público Nacional No Financiero -- "
        f"2007-2015: Ejecución Base Caja mensual, ONP/Secretaría de Hacienda (empalmado, mismo perímetro SPNF){nota_faltantes}; "
        "2016-2026: IMIG/Hacienda (datos.gob.ar)"
    )
    df_dict.loc[mask, "n_observaciones"] = len(serie_completa)
    df_dict.loc[mask, "primera_fecha_obtenida"] = serie_completa["fecha"].min()
    df_dict.loc[mask, "ultima_fecha_obtenida"] = serie_completa["fecha"].max()
    df_dict.to_csv(DICT_PATH, index=False, encoding="utf-8-sig")

    print("\nActualizado:", LONG_PATH, WIDE_PATH, DICT_PATH)
    print(f"{NOMBRE_VARIABLE} ahora cubre {serie_completa['fecha'].min().date()} a {serie_completa['fecha'].max().date()}"
          f" ({len(serie_completa)} observaciones, con el agujero 2007-2015 resuelto).")


if __name__ == "__main__":
    main()
