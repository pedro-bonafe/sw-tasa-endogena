"""
Armoniza series_bcra_wide.csv (22 series) + series_externas_wide.csv (13 series) en
tres paneles de trabajo por frecuencia, listos para las Etapas 1-2 de plan_empirico.md.

Decisiones de diseño (confirmadas con el usuario, ver outputs del plan aprobado):
    - Salida en 3 paneles (diario, mensual, trimestral) en vez de forzar una sola
      frecuencia -- cada hipótesis de plan_empirico.md pide una distinta.
    - BADLAR (badlar_bancos_privados_tna) queda como la serie de r_t "principal" por
      no tener cortes institucionales 1999-2026; pases/TAMAR quedan de control.
    - Se deflacta con TRES índices de precios en paralelo, para poder contrastar
      resultados en el Capítulo 4, todos rebasados a diciembre de 2016 = 100:
        1. ipc_oficial     -- inflacion_mensual encadenada sin corregir
        2. ipc_empalmado   -- igual, pero 2007-2015 usa la variación % de ipc_mendoza
                              en vez de la oficial (retropolación estándar)
        3. cer_rebasado    -- CER del BCRA (id 30), re-escalado a la misma base

Qué NO resuelve este script (ver metodologia_datos_bcra.md / metodologia_datos_externos.md
/ analisis_fuentes_externas.md para el detalle): denominador de z_t (Necesidad de
Financiamiento Total), Fed funds rate / VIX (pendientes de la API key de FRED).

Deuda del Tesoro (deuda_tesoro_bruta_usd, de descargar_deuda_tesoro.py): viene en millones
de USD y trimestral (con un hueco real jun-2010/sep-2012, ver docstring de ese script). Acá
se ffillea como stock, se convierte a ARS con tipo_cambio_mayorista_referencia (decisión del
usuario, 2026-09-22: "mark-to-market" con el tipo de cambio del día, no con el de cada
informe trimestral -- una devaluación sube el costo en pesos de la deuda en dólares aunque
no se haya emitido deuda nueva, que es económicamente correcto para un pasivo en moneda
extranjera) y se deflacta con los mismos 3 índices que el resto de las variables reales.

Salidas (en esta misma carpeta):
    - panel_diario.csv
    - panel_mensual.csv
    - panel_trimestral.csv
    - diccionario_variables_panel.csv
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
BCRA_WIDE = ROOT / "bcra" / "series_bcra_wide.csv"
EXTERNAS_WIDE = ROOT / "externas" / "series_externas_wide.csv"
OUT_DIR = Path(__file__).resolve().parent

BASE_PERIODO = pd.Period("2016-12", freq="M")  # dic-2016 = 100 en los 3 índices de precios

# Los CSV crudos incluyen inflacion_mensual desde 1943, pero casi ninguna otra serie
# relevante para el modelo existe antes de 1996 (recién ahí arrancan base_monetaria,
# reservas, pases -- ver metodologia_datos_bcra.md). Sin este corte, el panel queda con
# ~53 años de filas casi enteramente NaN y la columna de régimen queda mal etiquetada
# (todo 1943-2001 caería en el bucket "convertibilidad", que en realidad empezó en 1991).
FECHA_INICIO_PANEL = pd.Timestamp("1996-01-01")

VARIABLES_A_DEFLACTAR = [
    "adelantos_transitorios_bcra_tesoro",
    "base_monetaria",
    "ell_t_bcra",
    "prestamos_sector_privado",
    "fbkf_trimestral",
    "resultado_primario_spnf",
    "deuda_tesoro_ars",
]

COLUMNAS_STOCK = [
    "adelantos_transitorios_bcra_tesoro", "base_monetaria", "circulacion_monetaria",
    "lebac_nobac_otras_letras_ars", "leliq_notaliq", "pases_posicion_neta",
    "pases_posicion_pasiva", "reservas_internacionales_usd", "prestamos_sector_privado",
    "ell_t_bcra", "poblacion_interpolada", "reservas_internacionales_usd_percapita",
    "deuda_tesoro_bruta_usd", "deuda_tesoro_ars",  # ver COLUMNAS_STOCK_YA_FFILLEADAS
    # Los 3 índices de precios son ESCALONES mensuales (ffill diario del último valor
    # publicado ese mes), no tasas que varíen día a día -- si se agregaran por "mean" en
    # vez de "last", un mes terminaría diluido con ~30 días del valor del mes ANTERIOR
    # (bug real, detectado por validar_datos.py: daba ipc_oficial=98.85 en dic-2016 en vez
    # de 100). Por eso van acá, con el mismo tratamiento ffill+last que los stocks.
    "ipc_oficial", "ipc_empalmado", "cer_rebasado",
]
COLUMNAS_TASA_PROMEDIO = [
    "badlar_bancos_privados_tna", "tamar_bancos_privados_tna", "tasa_pases_activos_1d",
    "tasa_pases_pasivos_1d", "tasa_pases_terceros_1d", "tipo_cambio_mayorista_referencia",
    "tipo_cambio_minorista", "banda_cambiaria_limite_inferior", "banda_cambiaria_limite_superior",
    "riesgo_pais_embi", "dolar_ccl", "dolar_mep", "dolar_informal", "itcrm",
    "ipmp_general", "ipmp_agropecuario", "ipmp_metales", "ipmp_petroleo",
    "fed_funds_rate", "vix",
    # EMAE (índice de actividad, no un stock ni una tasa) -- al llevarlo a una frecuencia
    # más baja tiene más sentido promediar el nivel de actividad del período que quedarse
    # solo con el último mes del trimestre.
    "emae_original", "emae_desestacionalizado",
]
# Ya se ffillearon con límite (370 días) a nivel diario en construir_deuda_tesoro_ars,
# justamente para dejar el hueco 2010-2012 como NaN. Si se les aplicara el ffill()
# SIN límite de agregar_a_periodo (como al resto de COLUMNAS_STOCK), ese hueco real
# quedaría tapado en silencio con el último valor conocido (mar-2010) -- por eso se
# excluyen de ese segundo ffill y solo se resamplean con "last".
COLUMNAS_STOCK_YA_FFILLEADAS = ["deuda_tesoro_bruta_usd", "deuda_tesoro_ars"]

COLUMNAS_REAL_PERCAPITA = [
    f"{var}_real_{suf}" for var in VARIABLES_A_DEFLACTAR
    for suf in ("ipc_oficial", "ipc_empalmado", "cer")
] + ["fbkf_trimestral_real_deflactor_indec"]


# --- Paso 1: merge base ----------------------------------------------------------------

def cargar_crudos():
    df_bcra = pd.read_csv(BCRA_WIDE, parse_dates=["fecha"])
    df_ext = pd.read_csv(EXTERNAS_WIDE, parse_dates=["fecha"])
    return df_bcra, df_ext


def mergear(df_bcra: pd.DataFrame, df_ext: pd.DataFrame) -> pd.DataFrame:
    return pd.merge(df_bcra, df_ext, on="fecha", how="outer").sort_values("fecha").reset_index(drop=True)


# --- Paso 2: ell_t (pasivos remunerados del BCRA) --------------------------------------

def construir_ell_t(df: pd.DataFrame) -> pd.DataFrame:
    """Dos causas de NaN muy distintas hay que tratar distinto:
       (a) fin de semana/feriado -- no se publica ese día, pero el stock sigue siendo
           el del último día hábil -> forward-fill.
       (b) antes de que el instrumento exista (ej. LELIQ pre-2018) -> stock=0, ya
           verificado en validar_datos.py.
    Por eso se hace ffill() primero (dentro del calendario diario ya reindexado) y
    fillna(0) después -- el fillna(0) solo termina afectando el NaN líder que el
    ffill no pudo completar (justamente el caso (b))."""
    for col in ["lebac_nobac_otras_letras_ars", "leliq_notaliq", "pases_posicion_neta"]:
        df[col] = df[col].ffill()
    df["ell_t_bcra"] = (
        df["lebac_nobac_otras_letras_ars"].fillna(0)
        + df["leliq_notaliq"].fillna(0)
        + df["pases_posicion_neta"].fillna(0)
    )
    return df


# --- Paso 2b: deuda del Tesoro, USD -> ARS (mark-to-market con el TC del día) -----------

def construir_deuda_tesoro_ars(df: pd.DataFrame) -> pd.DataFrame:
    """deuda_tesoro_bruta_usd es trimestral (ver descargar_deuda_tesoro.py) -- se ffillea
    como stock (el valor reportado a fin de trimestre se mantiene constante hasta el
    próximo informe) y se convierte a ARS con el tipo de cambio de CADA día, no con el
    de cada informe trimestral: así una devaluación mueve el costo en pesos de la deuda
    en dólares aunque no se haya emitido deuda nueva ese día, que es lo que correspondería
    económicamente para un pasivo mayormente en moneda extranjera.

    OJO: el ffill lleva un límite de 370 días. Sin límite, taparía en silencio el hueco
    real jun-2010/sep-2012 (~2.75 años sin informe) con el último valor conocido
    (mar-2010) en vez de dejarlo como NaN -- exactamente el error que este mismo pipeline
    evita en otros lados (ver nota de ipc_empalmado más abajo). El límite no puede ser más
    corto (ej. un trimestre) porque 1992-2009 son puntos ANUALES (~365 días entre sí) que
    sí queremos sostener durante todo el año como el mejor proxy disponible -- 370 días
    cubre el paso anual real sin llegar a tapar el hueco de ~1000 días de 2010-2012."""
    df["deuda_tesoro_bruta_usd"] = df["deuda_tesoro_bruta_usd"].ffill(limit=370)
    tc_ffill = df["tipo_cambio_mayorista_referencia"].ffill()
    df["deuda_tesoro_ars"] = df["deuda_tesoro_bruta_usd"] * tc_ffill
    return df


# --- Paso 3: tres índices de precios, rebasados a dic-2016=100 -------------------------

def _serie_mensual(df: pd.DataFrame, columna: str) -> pd.Series:
    s = df[["fecha", columna]].dropna().sort_values("fecha").set_index("fecha")[columna]
    s.index = s.index.to_period("M")
    return s[~s.index.duplicated(keep="last")]


def _indice_encadenado(pct_mensual: pd.Series) -> pd.Series:
    factor = 1 + pct_mensual.fillna(0) / 100
    return factor.cumprod() * 100


def construir_indices_de_precios(df_bcra: pd.DataFrame, df_ext: pd.DataFrame) -> pd.DataFrame:
    pct_oficial = _serie_mensual(df_bcra, "inflacion_mensual")
    nivel_mendoza = _serie_mensual(df_ext, "ipc_mendoza")
    pct_mendoza = nivel_mendoza.pct_change() * 100

    meses = pd.period_range(
        start=min(pct_oficial.index.min(), pct_mendoza.index.min()),
        end=max(pct_oficial.index.max(), pct_mendoza.index.max()),
        freq="M",
    )
    pct_oficial = pct_oficial.reindex(meses)
    pct_mendoza = pct_mendoza.reindex(meses)

    idx_oficial = _indice_encadenado(pct_oficial)

    # OJO: ipc_mendoza tiene un hueco real de abr-2012 a dic-2015 (45 meses) dentro de la
    # ventana de reemplazo -- no verificado en el análisis original de fuentes externas,
    # que solo chequeó el inicio (2007) y el final (2026) de la serie. Donde Mendoza no
    # publicó, se usa la tasa oficial como mejor alternativa disponible (fallback explícito
    # y documentado), NO se rellena con 0% -- eso subestimaría la inflación de esos meses.
    ventana = (meses >= pd.Period("2007-01", "M")) & (meses <= pd.Period("2015-12", "M"))
    usa_mendoza = ventana & pct_mendoza.notna()
    print(f"  ipc_empalmado: de los {ventana.sum()} meses de la ventana 2007-2015, "
          f"{usa_mendoza.sum()} usan la tasa de Mendoza y "
          f"{(ventana & ~usa_mendoza).sum()} caen en el hueco de Mendoza y usan la tasa oficial de respaldo")

    pct_empalmado = pct_oficial.copy()
    pct_empalmado[usa_mendoza] = pct_mendoza[usa_mendoza]
    idx_empalmado = _indice_encadenado(pct_empalmado)

    cer_diario = df_bcra[["fecha", "cer"]].dropna().sort_values("fecha").set_index("fecha")["cer"]
    cer_mensual = cer_diario.resample("ME").last()
    cer_mensual.index = cer_mensual.index.to_period("M")
    cer_mensual = cer_mensual.reindex(meses)

    idx_oficial_r = idx_oficial / idx_oficial.loc[BASE_PERIODO] * 100
    idx_empalmado_r = idx_empalmado / idx_empalmado.loc[BASE_PERIODO] * 100
    cer_r = cer_mensual / cer_mensual.loc[BASE_PERIODO] * 100

    print(f"\nVerificación del empalme del IPC (base {BASE_PERIODO} = 100):")
    for p in [pd.Period("2006-12", "M"), pd.Period("2007-01", "M"),
              pd.Period("2015-12", "M"), pd.Period("2016-01", "M")]:
        print(f"  {p}: ipc_oficial={idx_oficial_r.get(p, np.nan):.2f}  "
              f"ipc_empalmado={idx_empalmado_r.get(p, np.nan):.2f}  "
              f"cer_rebasado={cer_r.get(p, np.nan):.2f}")

    out = pd.DataFrame({"ipc_oficial": idx_oficial_r, "ipc_empalmado": idx_empalmado_r, "cer_rebasado": cer_r})
    out.index = out.index.to_timestamp(how="end").normalize()
    return out


# --- Paso 4: población interpolada ------------------------------------------------------

def interpolar_a_calendario(serie: pd.Series, calendario: pd.DatetimeIndex) -> pd.Series:
    unido = serie.reindex(serie.index.union(calendario)).sort_index().interpolate(method="time")
    return unido.reindex(calendario)


# --- Paso 6: régimen cambiario/monetario ------------------------------------------------

def asignar_regimen(fecha: pd.Series) -> pd.Series:
    cortes = [
        (pd.Timestamp("2001-12-06"), "convertibilidad"),
        (pd.Timestamp("2011-11-01"), "post_default"),
        (pd.Timestamp("2015-12-17"), "cepo_i"),
        (pd.Timestamp("2019-09-02"), "flotacion"),
        (pd.Timestamp("2025-04-11"), "cepo_ii"),
    ]
    condiciones = [fecha < corte for corte, _ in cortes]
    etiquetas = [nombre for _, nombre in cortes]
    return pd.Series(np.select(condiciones, etiquetas, default="bandas"), index=fecha.index)


# --- Paso 5: variables reales per cápita -------------------------------------------------

def agregar_reales_percapita(df: pd.DataFrame) -> pd.DataFrame:
    for var in VARIABLES_A_DEFLACTAR:
        df[f"{var}_real_ipc_oficial"] = df[var] / df["poblacion_interpolada"] / (df["ipc_oficial"] / 100)
        df[f"{var}_real_ipc_empalmado"] = df[var] / df["poblacion_interpolada"] / (df["ipc_empalmado"] / 100)
        df[f"{var}_real_cer"] = df[var] / df["poblacion_interpolada"] / (df["cer_rebasado"] / 100)
    df["fbkf_trimestral_real_deflactor_indec"] = (
        df["fbkf_trimestral"] / df["poblacion_interpolada"] / (df["fbkf_deflactor"] / 100)
    )
    df["reservas_internacionales_usd_percapita"] = df["reservas_internacionales_usd"] / df["poblacion_interpolada"]
    return df


# --- Paso 1+2+3+4+5+6 combinados: panel diario -------------------------------------------

def construir_panel_diario(df_bcra: pd.DataFrame, df_ext: pd.DataFrame) -> pd.DataFrame:
    df = mergear(df_bcra, df_ext)

    calendario = pd.date_range(max(df["fecha"].min(), FECHA_INICIO_PANEL), df["fecha"].max(), freq="D")
    df = pd.merge(pd.DataFrame({"fecha": calendario}), df, on="fecha", how="left")
    # ell_t se construye DESPUÉS de reindexar al calendario completo: el ffill() de
    # construir_ell_t necesita un índice diario continuo para propagar correctamente
    # el último valor conocido a través de fines de semana/feriados.
    df = construir_ell_t(df)
    df = construir_deuda_tesoro_ars(df)

    indices_precios = construir_indices_de_precios(df_bcra, df_ext)
    indices_diarios = interpolar_indices_a_diario(indices_precios, calendario)
    df = pd.merge(df, indices_diarios.reset_index().rename(columns={"index": "fecha"}), on="fecha", how="left")

    pob_trimestral = df_ext[["fecha", "poblacion_trimestral"]].dropna().sort_values("fecha").set_index("fecha")["poblacion_trimestral"]
    df["poblacion_interpolada"] = interpolar_a_calendario(pob_trimestral, calendario).values

    df["regimen"] = asignar_regimen(df["fecha"])
    df = agregar_reales_percapita(df)
    return df


def interpolar_indices_a_diario(indices_mensuales: pd.DataFrame, calendario: pd.DatetimeIndex) -> pd.DataFrame:
    """Los índices de precios son mensuales; en el panel diario se llevan por 'ffill'
    (valor constante durante el mes), no por interpolación -- es un escalón, no un dato real."""
    unido = indices_mensuales.reindex(indices_mensuales.index.union(calendario)).sort_index().ffill()
    return unido.reindex(calendario)


# --- Paso 8: agregación a mensual y trimestral -------------------------------------------

def agregar_a_periodo(df_diario: pd.DataFrame, regla: str) -> pd.DataFrame:
    """regla: 'ME' (fin de mes) o 'QE' (fin de trimestre).

    Para las columnas de stock, resample(...).last() toma la ÚLTIMA FILA del período,
    que puede caer en un fin de semana/feriado sin publicación (NaN) aunque el dato
    exista dos días antes. Por eso se aplica ffill() antes de "last": así "last" termina
    devolviendo el último valor efectivamente conocido dentro (o antes) del período, no
    un NaN espurio. Las tasas/precios promediados con "mean" no necesitan este arreglo:
    pandas ya ignora los NaN al promediar."""
    df = df_diario.set_index("fecha")
    columnas_valor = [c for c in df.columns if c != "regimen"]

    columnas_a_ffillear = [c for c in COLUMNAS_STOCK if c not in COLUMNAS_STOCK_YA_FFILLEADAS]
    df_stocks_ffill = df[columnas_a_ffillear].ffill()
    df_stocks_ffill[COLUMNAS_STOCK_YA_FFILLEADAS] = df[COLUMNAS_STOCK_YA_FFILLEADAS]
    df_resto = df.drop(columns=COLUMNAS_STOCK)

    out_stocks = df_stocks_ffill.resample(regla).last()
    agg_resto = {c: ("mean" if c in COLUMNAS_TASA_PROMEDIO else "last") for c in df_resto.columns if c != "regimen"}
    out_resto = df_resto.drop(columns="regimen").resample(regla).agg(agg_resto)

    out = pd.concat([out_stocks, out_resto], axis=1)[columnas_valor]
    out["regimen"] = df["regimen"].resample(regla).last()

    # inflación mensual: al llevar a trimestral se encadena (compuesto), no se promedia
    if regla == "QE" and "inflacion_mensual" in df.columns:
        compuesto = (1 + df["inflacion_mensual"].fillna(0) / 100).resample(regla).prod() - 1
        out["inflacion_mensual"] = compuesto * 100

    # resultado_primario_spnf es un FLUJO mensual (millones de ARS) -- al trimestralizar
    # se suma (resultado acumulado del trimestre), no se promedia ni se toma el último mes.
    if regla == "QE" and "resultado_primario_spnf" in df.columns:
        out["resultado_primario_spnf"] = df["resultado_primario_spnf"].resample(regla).sum(min_count=3)

    # Reales de los STOCKS: se recalculan con el IPC y la población del propio período. "last" sobre la
    # columna real ya calculada por día tomaba el último día hábil publicado, que si no es fin de mes
    # todavía lleva el IPC del mes ANTERIOR (el índice entra el último día calendario): inflaba el valor
    # real en (1 + inflación del mes), p. ej. 25,5% en dic-2023. Donde no había dato sigue sin haberlo
    # (notna), y los flujos no se tocan. Corregido el 22-dic-2026.
    for var in (v for v in VARIABLES_A_DEFLACTAR if v in COLUMNAS_STOCK):
        for suf, precio in (("ipc_oficial", "ipc_oficial"), ("ipc_empalmado", "ipc_empalmado"), ("cer", "cer_rebasado")):
            real = out[var] / out["poblacion_interpolada"] / (out[precio] / 100)
            out[f"{var}_real_{suf}"] = real.where(out[f"{var}_real_{suf}"].notna())

    out["delta_ell_bcra_ars"] = out["ell_t_bcra"].diff()
    out = out.reset_index()
    return out


# --- Paso 9: diccionario de variables derivadas ------------------------------------------

def construir_diccionario() -> pd.DataFrame:
    filas = [
        ("ell_t_bcra", "lebac_nobac_otras_letras_ars + leliq_notaliq + pases_posicion_neta",
         "suma con NaN->0 (instrumento inexistente = stock cero)", "Pasivos remunerados del BCRA (ell_t del Apéndice E)", "H1,H3,H5"),
        ("ipc_oficial", "inflacion_mensual", "encadenado mes a mes, rebasado a dic-2016=100",
         "Índice de precios oficial sin corregir (hereda el cuestionamiento 2007-2015)", "H7,H8"),
        ("ipc_empalmado", "inflacion_mensual + ipc_mendoza", "encadenado, sustituyendo la variación % oficial por la de Mendoza en 2007-2015",
         "Índice de precios alternativo para el tramo cuestionado", "H7,H8"),
        ("cer_rebasado", "cer", "re-escalado a dic-2016=100 (mismo CER, otra base)", "Deflactor alternativo (referencia legal/contractual)", "H7,H8"),
        ("poblacion_interpolada", "poblacion_trimestral", "interpolación lineal (method='time') a la frecuencia del panel",
         "N_t para transformación per cápita", "control"),
        ("regimen", "fecha", "categórica por cortes de fecha (ver §Paso 6 del script)",
         "Sub-muestras de régimen cambiario/monetario", "H4"),
        ("delta_ell_bcra_ars", "ell_t_bcra.diff()", "diferencia período a período (solo en panel_mensual/panel_trimestral)",
         "Numerador de z_t; el denominador (Necesidad de Financiamiento Total) sigue pendiente", "H3"),
        ("reservas_internacionales_usd_percapita", "reservas_internacionales_usd / poblacion_interpolada",
         "per cápita, sin deflactar (ya está en USD)", "control", "H1,H8"),
        ("fbkf_trimestral_real_deflactor_indec", "fbkf_trimestral / poblacion_interpolada / (fbkf_deflactor/100)",
         "real per cápita con el deflactor propio de Cuentas Nacionales", "Inversión real (referencia INDEC)", "H2"),
        ("deuda_tesoro_ars", "deuda_tesoro_bruta_usd (ffill) * tipo_cambio_mayorista_referencia (ffill)",
         "USD a ARS, mark-to-market con el TC de cada día (no el TC del informe trimestral de origen)",
         "Deuda bruta total del Tesoro en pesos nominales, base para b^T_t (Apéndice E)", "H5"),
    ]
    hipotesis_por_variable = {
        "adelantos_transitorios_bcra_tesoro": "H5",
        "base_monetaria": "H1,H7",
        "ell_t_bcra": "H1,H3,H5",
        "prestamos_sector_privado": "H2",
        "fbkf_trimestral": "H2",
        "resultado_primario_spnf": "H1,H2,H8",
        "deuda_tesoro_ars": "H5",
    }
    for var in VARIABLES_A_DEFLACTAR:
        for suf, nombre_defl in [("ipc_oficial", "ipc_oficial"), ("ipc_empalmado", "ipc_empalmado"), ("cer", "cer_rebasado")]:
            filas.append((
                f"{var}_real_{suf}", f"{var} / poblacion_interpolada / ({nombre_defl}/100)",
                "real per cápita", f"{var}, versión real per cápita (deflactor: {nombre_defl})",
                hipotesis_por_variable.get(var, ""),
            ))

    return pd.DataFrame(filas, columns=["variable", "construida_a_partir_de", "transformacion", "descripcion", "hipotesis_asociada"])


def main():
    print("Cargando series crudas...")
    df_bcra, df_ext = cargar_crudos()

    print("Construyendo panel diario...")
    panel_diario = construir_panel_diario(df_bcra, df_ext)

    ventana = panel_diario[(panel_diario["fecha"] >= "2017-12-15") & (panel_diario["fecha"] <= "2018-01-10")]
    print("\nVerificación del empalme de ell_t_bcra (transición Lebac -> LELIQ, dic-2017/ene-2018):")
    print(ventana[["fecha", "lebac_nobac_otras_letras_ars", "leliq_notaliq", "pases_posicion_neta", "ell_t_bcra"]].to_string(index=False))

    print("\nAgregando a mensual y trimestral...")
    panel_mensual = agregar_a_periodo(panel_diario, "ME")
    panel_trimestral = agregar_a_periodo(panel_diario, "QE")

    panel_diario.to_csv(OUT_DIR / "panel_diario.csv", index=False, encoding="utf-8-sig")
    panel_mensual.to_csv(OUT_DIR / "panel_mensual.csv", index=False, encoding="utf-8-sig")
    panel_trimestral.to_csv(OUT_DIR / "panel_trimestral.csv", index=False, encoding="utf-8-sig")
    construir_diccionario().to_csv(OUT_DIR / "diccionario_variables_panel.csv", index=False, encoding="utf-8-sig")

    print(f"\nGuardado: panel_diario.csv      ({len(panel_diario)} filas, {len(panel_diario.columns)} columnas)")
    print(f"Guardado: panel_mensual.csv     ({len(panel_mensual)} filas, {len(panel_mensual.columns)} columnas)")
    print(f"Guardado: panel_trimestral.csv  ({len(panel_trimestral)} filas, {len(panel_trimestral.columns)} columnas)")
    print("Guardado: diccionario_variables_panel.csv")


if __name__ == "__main__":
    main()
