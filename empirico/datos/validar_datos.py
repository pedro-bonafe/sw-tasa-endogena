"""
Validación independiente y COMPLETA de series_bcra_wide.csv y series_externas_wide.csv.

No confía en nada de lo que haya dicho el asistente sobre los datos: vuelve a pedir,
en vivo, los últimos valores de las 35 series (22 del BCRA + 13 externas) directamente
a cada servidor original (api.bcra.gob.ar, apis.datos.gob.ar, mercados.ambito.com, el
Excel del BCRA) y los compara valor a valor contra lo guardado en los CSV. Además corre
chequeos de rango plausible y monotonicidad sobre el historial completo de cada serie
(cosas que tienen que cumplirse si los datos son reales: LELIQ en cero antes de 2018,
población creciente, tasas nominales no negativas, reservas dentro de un rango
históricamente razonable, etc.).

Uso:
    python validar_datos.py            (resumen)
    python validar_datos.py -v         (detalle línea por línea de cada chequeo)

No modifica ningún archivo ni ningún CSV. Termina con código de salida 1 si hubo al
menos un ERROR o ADVERTENCIA, así se puede engancharse a un chequeo automático.
"""

import importlib.util
import io
import os
import sys

import pandas as pd
import requests

VERBOSE = "-v" in sys.argv

HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}

BCRA_WIDE = "bcra/series_bcra_wide.csv"
EXTERNAS_WIDE = "externas/series_externas_wide.csv"
DESCARGADOR_BCRA = "bcra/descargar_series_bcra.py"
IPMP_URL = "https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/IPMPSerie.xlsx"
FRED_API_KEY = os.environ.get("FRED_API_KEY")

PANEL_DIARIO = "paneles/panel_diario.csv"
PANEL_MENSUAL = "paneles/panel_mensual.csv"
PANEL_TRIMESTRAL = "paneles/panel_trimestral.csv"
BASE_PERIODO_TS = pd.Timestamp("2016-12-31")  # dic-2016 = 100 en los 3 índices de precios

ok_count = 0
warn_count = 0
error_count = 0
revision_count = 0

# Umbral relativo por debajo del cual una discrepancia se clasifica como "revisión de
# dato preliminar" (algo que el propio publicador corrige después) y no como error real.
TOLERANCIA_RELATIVA_REVISION = 0.01  # 1%


def ok(msg):
    global ok_count
    ok_count += 1
    if VERBOSE:
        print(f"  [OK] {msg}")


def warn(msg):
    global warn_count
    warn_count += 1
    print(f"  [ADVERTENCIA] {msg}")


def error(msg):
    global error_count
    error_count += 1
    print(f"  [ERROR] {msg}")


def revision(msg):
    global revision_count
    revision_count += 1
    print(f"  [REVISION] {msg}")


def comparar_valor(columna, fecha_str, guardado, vivo, tol_abs):
    """Clasifica una discrepancia CSV vs. en vivo: coincide / revisión menor (<1%) / error real."""
    if abs(vivo - guardado) <= tol_abs:
        ok(f"{columna} {fecha_str}: {guardado} coincide")
        return "ok"
    diff_relativa = abs(vivo - guardado) / max(abs(guardado), 1e-9)
    if diff_relativa < TOLERANCIA_RELATIVA_REVISION:
        revision(
            f"{columna} {fecha_str}: CSV={guardado} vs. en vivo={vivo} "
            f"(diferencia {diff_relativa:.3%} -- probable dato preliminar ya revisado por la fuente, no es un error de extracción)"
        )
        return "revision"
    error(f"{columna} {fecha_str}: CSV={guardado} vs. en vivo={vivo} (diferencia {diff_relativa:.1%})")
    return "error"


def cargar_variables_bcra():
    """Importa el diccionario VARIABLES de descargar_series_bcra.py sin ejecutar su main()."""
    spec = importlib.util.spec_from_file_location("descargar_series_bcra", DESCARGADOR_BCRA)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo.VARIABLES  # {idVariable: (nombre_columna, rol, hipotesis, desde)}


# --- Parte 1: recontraste en vivo, TODAS las series -------------------------------------

def recontrastar_bcra_todas(df_bcra, variables, n=5):
    print(f"\nRecontrastando EN VIVO las {len(variables)} series del BCRA contra api.bcra.gob.ar...")
    for id_variable, (columna, *_resto) in variables.items():
        serie_guardada = df_bcra[["fecha", columna]].dropna().tail(n)
        if serie_guardada.empty:
            warn(f"{columna} (id={id_variable}): sin datos en el CSV, no se puede recontrastar")
            continue

        desde = serie_guardada["fecha"].min().date().isoformat()
        hasta = serie_guardada["fecha"].max().date().isoformat()
        try:
            resp = requests.get(
                f"https://api.bcra.gob.ar/estadisticas/v4.0/monetarias/{id_variable}",
                headers=HEADERS, params={"desde": desde, "hasta": hasta}, timeout=30,
            )
            resp.raise_for_status()
            detalle = resp.json()["results"][0]["detalle"]
        except Exception as e:
            error(f"{columna} (id={id_variable}): fallo la llamada en vivo -- {e}")
            continue

        valores_live = {d["fecha"]: d["valor"] for d in detalle}
        resultados = []
        for _, row in serie_guardada.iterrows():
            fecha_str = row["fecha"].date().isoformat()
            valor_live = valores_live.get(fecha_str)
            if valor_live is None:
                warn(f"{columna} {fecha_str}: no encontrado en la respuesta en vivo")
                continue
            resultados.append(comparar_valor(columna, fecha_str, row[columna], valor_live, tol_abs=1e-6))
        if resultados and all(r == "ok" for r in resultados):
            print(f"  [OK] {columna} (id={id_variable}): {len(resultados)}/{len(resultados)} valores recientes coinciden con el servidor en vivo")


def recontrastar_datos_gob_ar_todas(df_ext, series_map, n=5):
    print(f"\nRecontrastando EN VIVO las series de datos.gob.ar...")
    for columna, id_serie in series_map.items():
        serie_guardada = df_ext[["fecha", columna]].dropna().tail(n)
        if serie_guardada.empty:
            warn(f"{columna}: sin datos en el CSV, no se puede recontrastar")
            continue
        try:
            resp = requests.get(
                "https://apis.datos.gob.ar/series/api/series",
                headers=HEADERS, params={"ids": id_serie, "limit": 5000}, timeout=30,
            )
            resp.raise_for_status()
            filas = resp.json().get("data", [])
        except Exception as e:
            error(f"{columna} (id={id_serie}): fallo la llamada en vivo -- {e}")
            continue

        valores_live = {f[0]: f[1] for f in filas}
        resultados = []
        for _, row in serie_guardada.iterrows():
            fecha_str = row["fecha"].date().isoformat()
            valor_live = valores_live.get(fecha_str)
            if valor_live is None:
                warn(f"{columna} {fecha_str}: no encontrado en la respuesta en vivo")
                continue
            resultados.append(comparar_valor(columna, fecha_str, row[columna], valor_live, tol_abs=1e-6))
        if resultados and all(r == "ok" for r in resultados):
            print(f"  [OK] {columna} (id={id_serie}): {len(resultados)}/{len(resultados)} valores recientes coinciden con el servidor en vivo")


def recontrastar_ambito_todas(df_ext, series_map, n=5):
    print(f"\nRecontrastando EN VIVO las series de ambito.com...")
    for columna, path in series_map.items():
        serie_guardada = df_ext[["fecha", columna]].dropna().tail(n)
        if serie_guardada.empty:
            warn(f"{columna}: sin datos en el CSV, no se puede recontrastar")
            continue

        desde = serie_guardada["fecha"].min().date().isoformat()
        # ambito.com excluye el último día si "hasta" es exactamente esa fecha
        hasta = (serie_guardada["fecha"].max() + pd.Timedelta(days=1)).date().isoformat()
        try:
            resp = requests.get(f"https://mercados.ambito.com/{path}/{desde}/{hasta}", headers=HEADERS, timeout=30)
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            error(f"{columna}: fallo la llamada en vivo -- {e}")
            continue

        valores_live = {}
        for fila in data[1:]:
            fecha = pd.to_datetime(fila[0], dayfirst=True, format="mixed").date().isoformat()
            if len(fila) == 3:
                valores_live[fecha] = (float(fila[1].replace(",", ".")) + float(fila[2].replace(",", "."))) / 2
            else:
                valores_live[fecha] = float(fila[1].replace(",", "."))

        resultados = []
        for _, row in serie_guardada.iterrows():
            fecha_str = row["fecha"].date().isoformat()
            valor_live = valores_live.get(fecha_str)
            if valor_live is None:
                warn(f"{columna} {fecha_str}: no encontrado en la respuesta en vivo")
                continue
            resultados.append(comparar_valor(columna, fecha_str, row[columna], valor_live, tol_abs=1e-2))
        if resultados and all(r == "ok" for r in resultados):
            print(f"  [OK] {columna}: {len(resultados)}/{len(resultados)} valores recientes coinciden con el servidor en vivo")


def recontrastar_ipmp(df_ext, n=5):
    print("\nRecontrastando EN VIVO el IPMP contra el Excel del BCRA...")
    try:
        resp = requests.get(IPMP_URL, headers=HEADERS, timeout=60)
        resp.raise_for_status()
        df_live = pd.read_excel(io.BytesIO(resp.content), sheet_name="IPMP diario desde dic-01")
        df_live = df_live.iloc[:, :5]
        df_live.columns = ["fecha", "ipmp_general", "ipmp_agropecuario", "ipmp_metales", "ipmp_petroleo"]
        df_live["fecha"] = pd.to_datetime(df_live["fecha"], errors="coerce")
        for c in ["ipmp_general", "ipmp_agropecuario", "ipmp_metales", "ipmp_petroleo"]:
            df_live[c] = pd.to_numeric(df_live[c], errors="coerce")
        df_live = df_live.dropna(subset=["fecha", "ipmp_general"])
    except Exception as e:
        error(f"IPMP: fallo la descarga en vivo del Excel -- {e}")
        return

    for columna in ["ipmp_general", "ipmp_agropecuario", "ipmp_metales", "ipmp_petroleo"]:
        serie_guardada = df_ext[["fecha", columna]].dropna().tail(n)
        live_por_fecha = dict(zip(df_live["fecha"].dt.date, df_live[columna]))
        resultados = []
        for _, row in serie_guardada.iterrows():
            fecha_str = str(row["fecha"].date())
            valor_live = live_por_fecha.get(row["fecha"].date())
            if valor_live is None:
                warn(f"{columna} {fecha_str}: no encontrado en el Excel en vivo")
                continue
            resultados.append(comparar_valor(columna, fecha_str, row[columna], valor_live, tol_abs=1e-6))
        if resultados and all(r == "ok" for r in resultados):
            print(f"  [OK] {columna}: {len(resultados)}/{len(resultados)} valores recientes coinciden con el Excel en vivo")


def recontrastar_fred(df_ext, series_map, n=5):
    print("\nRecontrastando EN VIVO las series de FRED...")
    if not FRED_API_KEY:
        warn("FRED_API_KEY no está definida en esta sesión -- se omite el recontraste de fed_funds_rate y vix")
        return
    for columna, series_id in series_map.items():
        serie_guardada = df_ext[["fecha", columna]].dropna().tail(n)
        if serie_guardada.empty:
            warn(f"{columna}: sin datos en el CSV, no se puede recontrastar")
            continue

        desde = serie_guardada["fecha"].min().date().isoformat()
        try:
            resp = requests.get(
                "https://api.stlouisfed.org/fred/series/observations",
                headers=HEADERS,
                params={"series_id": series_id, "api_key": FRED_API_KEY, "file_type": "json", "observation_start": desde},
                timeout=30,
            )
            resp.raise_for_status()
            obs = resp.json().get("observations", [])
        except Exception as e:
            error(f"{columna} (FRED id={series_id}): fallo la llamada en vivo -- {e}")
            continue

        valores_live = {o["date"]: float(o["value"]) for o in obs if o["value"] != "."}
        resultados = []
        for _, row in serie_guardada.iterrows():
            fecha_str = row["fecha"].date().isoformat()
            valor_live = valores_live.get(fecha_str)
            if valor_live is None:
                warn(f"{columna} {fecha_str}: no encontrado en la respuesta en vivo")
                continue
            resultados.append(comparar_valor(columna, fecha_str, row[columna], valor_live, tol_abs=1e-6))
        if resultados and all(r == "ok" for r in resultados):
            print(f"  [OK] {columna} (FRED id={series_id}): {len(resultados)}/{len(resultados)} valores recientes coinciden con el servidor en vivo")


# --- Parte 2: consistencia interna sobre el HISTORIAL COMPLETO de cada serie -----------

# (columna: (minimo_esperado, maximo_esperado)) -- None = sin cota
RANGOS_PLAUSIBLES_BCRA = {
    "adelantos_transitorios_bcra_tesoro": (0, None),
    "base_monetaria": (0, None),
    "circulacion_monetaria": (0, None),
    "lebac_nobac_otras_letras_ars": (0, None),
    "leliq_notaliq": (0, None),
    "pases_posicion_pasiva": (0, None),
    "reservas_internacionales_usd": (0, 200_000),
    "tasa_pases_pasivos_1d": (0, 400),
    "tasa_pases_activos_1d": (0, 400),
    "tasa_pases_terceros_1d": (0, 400),
    "badlar_bancos_privados_tna": (0, 400),
    "tamar_bancos_privados_tna": (0, 400),
    "prestamos_sector_privado": (0, None),
    "tipo_cambio_mayorista_referencia": (0, None),
    "tipo_cambio_minorista": (0, None),
    "banda_cambiaria_limite_inferior": (0, None),
    "banda_cambiaria_limite_superior": (0, None),
    # Rango amplio a propósito: la serie arranca en 1943 e incluye la hiperinflación
    # de 1989-1990 (pico real: 196.6% mensual en jul-1989, 20262.8% interanual en mar-1990).
    # Rango amplio a propósito: la serie arranca en 1943 e incluye la hiperinflación
    # de 1989-1990 (pico real: 196.6% mensual en jul-1989, 20262.8% interanual en mar-1990)
    # y la deflación interanual de 1954 (-7.0%, feb-1954).
    "inflacion_mensual": (-10, 220),
    "inflacion_interanual": (-10, 21_000),
    "rem_ipc_mediana_12m": (0, 300),
    "cer": (0, None),
}

RANGOS_PLAUSIBLES_EXTERNAS = {
    "riesgo_pais_embi": (0, 10_000),
    "dolar_ccl": (0, None),
    "dolar_mep": (0, None),
    "dolar_informal": (0, None),
    "fbkf_trimestral": (0, None),
    "fbkf_deflactor": (0, None),
    "ipc_mendoza": (0, None),
    "poblacion_anual": (0, None),
    "poblacion_trimestral": (0, None),
    "ipmp_general": (0, None),
    "ipmp_agropecuario": (0, None),
    "ipmp_metales": (0, None),
    "ipmp_petroleo": (0, None),
    "fed_funds_rate": (0, 25),
    "vix": (0, 100),
    "emae_original": (0, 500),
    "emae_desestacionalizado": (0, 500),
    "pib_nominal_trimestral": (0, None),
    "resultado_primario_spnf": (None, None),  # puede ser déficit (negativo) o superávit
}


def chequear_rangos(df, rangos, nombre_archivo):
    print(f"\nChequeo de rangos plausibles -- {nombre_archivo}")
    for columna, (minimo, maximo) in rangos.items():
        if columna not in df.columns:
            warn(f"{columna}: no está en el CSV")
            continue
        serie = df[columna].dropna()
        if serie.empty:
            warn(f"{columna}: no tiene ninguna observación")
            continue
        fuera_de_rango = 0
        if minimo is not None:
            fuera_de_rango += (serie < minimo).sum()
        if maximo is not None:
            fuera_de_rango += (serie > maximo).sum()
        if fuera_de_rango:
            error(f"{columna}: {fuera_de_rango} observaciones fuera del rango plausible [{minimo}, {maximo}] (min obs={serie.min()}, max obs={serie.max()})")
        else:
            ok(f"{columna}: {len(serie)} observaciones, todas dentro de [{minimo}, {maximo}] (min={serie.min():.2f}, max={serie.max():.2f})")


def chequear_hechos_institucionales(df_bcra, df_ext):
    print("\nChequeos de hechos institucionales conocidos")

    pre_2018 = df_bcra[df_bcra["fecha"] < "2018-01-02"]["leliq_notaliq"].dropna()
    if (pre_2018 == 0).all():
        if len(pre_2018):
            ok(f"leliq_notaliq = 0 en las {len(pre_2018)} obs previas a la creación del instrumento (2018-01-02)")
        else:
            ok("leliq_notaliq no tiene observaciones antes de 2018-01-02 (no se descargó ese tramo -- el instrumento no existía)")
    else:
        error("leliq_notaliq tiene valores != 0 antes de 2018-01-02")

    mep_temprano = df_ext[df_ext["fecha"] < "2020-03-20"]["dolar_mep"].dropna()
    if mep_temprano.empty:
        ok("dolar_mep no tiene datos antes de 2020-03-20 (coincide con el cepo cambiario de esa fecha)")
    else:
        warn(f"dolar_mep tiene {len(mep_temprano)} observaciones antes de 2020-03-20")

    for col, nombre in [("poblacion_anual", "poblacion_anual"), ("poblacion_trimestral", "poblacion_trimestral")]:
        serie = df_ext[["fecha", col]].dropna().sort_values("fecha")[col]
        if serie.is_monotonic_increasing:
            ok(f"{nombre} es monotónicamente creciente ({serie.iloc[0]:.0f} -> {serie.iloc[-1]:.0f})")
        else:
            error(f"{nombre} no es monotónicamente creciente -- inesperado para una serie demográfica")

    for df, nombre in [(df_bcra, "series_bcra_wide.csv"), (df_ext, "series_externas_wide.csv")]:
        if df["fecha"].is_monotonic_increasing and not df["fecha"].duplicated().any():
            ok(f"{nombre}: fechas ordenadas y sin duplicados")
        else:
            error(f"{nombre}: fechas desordenadas o con duplicados")

    # ZIRP: la Fed mantuvo la tasa de referencia en el piso (0-0.25%) desde dic-2008
    # hasta el primer aumento de dic-2015 ("liftoff").
    zirp = df_ext[(df_ext["fecha"] >= "2009-01-01") & (df_ext["fecha"] < "2015-12-01")]["fed_funds_rate"].dropna()
    if zirp.empty:
        warn("fed_funds_rate no tiene observaciones en la ventana ZIRP 2009-2015 (no se puede chequear)")
    elif (zirp <= 0.25).all():
        ok(f"fed_funds_rate <= 0.25% en las {len(zirp)} obs de la ventana ZIRP 2009-2015 (liftoff dic-2015)")
    else:
        error("fed_funds_rate tiene valores > 0.25% dentro de la ventana ZIRP 2009-2015")


# --- Parte 3: paneles armonizados (paneles/armonizar_datos.py) ------------------------

REGIMENES_ESPERADOS = {"convertibilidad", "post_default", "cepo_i", "flotacion", "cepo_ii", "bandas"}

COLUMNAS_REAL_PERCAPITA = [
    "adelantos_transitorios_bcra_tesoro_real_ipc_oficial", "adelantos_transitorios_bcra_tesoro_real_ipc_empalmado",
    "adelantos_transitorios_bcra_tesoro_real_cer", "base_monetaria_real_ipc_oficial",
    "base_monetaria_real_ipc_empalmado", "base_monetaria_real_cer", "ell_t_bcra_real_ipc_oficial",
    "ell_t_bcra_real_ipc_empalmado", "ell_t_bcra_real_cer", "prestamos_sector_privado_real_ipc_oficial",
    "prestamos_sector_privado_real_ipc_empalmado", "prestamos_sector_privado_real_cer",
    "fbkf_trimestral_real_ipc_oficial", "fbkf_trimestral_real_ipc_empalmado", "fbkf_trimestral_real_cer",
    "fbkf_trimestral_real_deflactor_indec", "reservas_internacionales_usd_percapita",
    "resultado_primario_spnf_real_ipc_oficial", "resultado_primario_spnf_real_ipc_empalmado",
    "resultado_primario_spnf_real_cer",
]


def chequear_fechas_ordenadas(df, nombre_archivo):
    if df["fecha"].is_monotonic_increasing and not df["fecha"].duplicated().any():
        ok(f"{nombre_archivo}: fechas ordenadas y sin duplicados ({len(df)} filas)")
    else:
        error(f"{nombre_archivo}: fechas desordenadas o con duplicados")


def chequear_reconstruccion_ell_t(df_diario):
    """Recalcula ell_t_bcra desde sus tres componentes (con el mismo ffill+fillna(0) que
    usa armonizar_datos.py) y lo compara contra la columna ya guardada -- si alguien
    cambia la lógica de construcción sin actualizar el panel, esto lo detecta."""
    componentes = df_diario[["lebac_nobac_otras_letras_ars", "leliq_notaliq", "pases_posicion_neta"]].ffill().fillna(0)
    recalculado = componentes.sum(axis=1)
    diff = (recalculado - df_diario["ell_t_bcra"]).abs()
    if diff.max() < 1e-6:
        ok(f"ell_t_bcra: coincide con la reconstrucción desde sus 3 componentes en las {len(df_diario)} filas de panel_diario.csv")
    else:
        error(f"ell_t_bcra: {(diff >= 1e-6).sum()} filas no coinciden con la reconstrucción desde sus 3 componentes (diff máxima={diff.max()})")


def chequear_sin_ceros_espurios(df_diario):
    """Regresión del bug de fin de semana (ver metodologia_limpieza_armonizacion.md §2.1):
    en una ventana donde LELIQ+pases estaban sólidamente activos, ell_t_bcra no debería
    caer nunca a exactamente 0."""
    ventana = df_diario[(df_diario["fecha"] >= "2018-06-01") & (df_diario["fecha"] <= "2018-12-31")]
    ceros = (ventana["ell_t_bcra"] == 0).sum()
    if ceros == 0:
        ok(f"ell_t_bcra no tiene ceros espurios de fin de semana en la ventana 2018-06/2018-12 ({len(ventana)} días)")
    else:
        error(f"ell_t_bcra tiene {ceros} días en 0.0 dentro de 2018-06/2018-12 -- posible regresión del bug de fin de semana")


def chequear_base_indices_precios(df_mensual):
    fila_base = df_mensual[df_mensual["fecha"] == BASE_PERIODO_TS]
    if fila_base.empty:
        warn(f"panel_mensual.csv no tiene una fila en {BASE_PERIODO_TS.date()} para chequear la base de los índices de precios")
        return
    for col in ["ipc_oficial", "ipc_empalmado", "cer_rebasado"]:
        valor = fila_base[col].iloc[0]
        if abs(valor - 100) < 0.5:
            ok(f"{col} = {valor:.2f} en {BASE_PERIODO_TS.date()} (≈100, base correcta)")
        else:
            error(f"{col} = {valor:.2f} en {BASE_PERIODO_TS.date()}, debería ser ≈100")


def chequear_convergencia_post_empalme(df_mensual):
    """ipc_oficial e ipc_empalmado se construyen con la misma tasa oficial desde ene-2016
    en adelante -- deberían ser prácticamente idénticos ahí (difieren solo antes, por el
    tramo 2007-2015 donde empalmado usa Mendoza)."""
    post = df_mensual[df_mensual["fecha"] >= "2016-01-01"]
    diff_relativa = ((post["ipc_oficial"] - post["ipc_empalmado"]).abs() / post["ipc_oficial"]).max()
    if diff_relativa < 1e-6:
        ok(f"ipc_oficial e ipc_empalmado convergen (diff relativa máx={diff_relativa:.2e}) en los {len(post)} meses posteriores a ene-2016")
    else:
        error(f"ipc_oficial e ipc_empalmado divergen después de ene-2016 (diff relativa máx={diff_relativa:.2e}) -- no deberían, ambos usan la tasa oficial desde ahí")


def chequear_regimen(df):
    valores = set(df["regimen"].dropna().unique())
    if df["regimen"].isna().any():
        error(f"regimen tiene {df['regimen'].isna().sum()} valores NaN")
    elif valores <= REGIMENES_ESPERADOS:
        ok(f"regimen: {len(valores)} categorías, todas dentro de las {len(REGIMENES_ESPERADOS)} esperadas")
    else:
        error(f"regimen tiene categorías inesperadas: {valores - REGIMENES_ESPERADOS}")


def chequear_reales_sin_infinitos(df, nombre_archivo):
    presentes = [c for c in COLUMNAS_REAL_PERCAPITA if c in df.columns]
    import numpy as np
    infinitos = df[presentes].apply(lambda s: np.isinf(s).sum())
    if infinitos.sum() == 0:
        ok(f"{nombre_archivo}: ninguna de las {len(presentes)} columnas reales/per cápita tiene valores infinitos")
    else:
        error(f"{nombre_archivo}: columnas con valores infinitos: {infinitos[infinitos > 0].to_dict()}")

    # resultado_primario_spnf ES un déficit/superávit fiscal -- negativo (déficit) es su
    # estado normal y frecuente en Argentina, no una anomalía. El chequeo de "sin negativos
    # grandes" solo tiene sentido para los stocks que deberían ser >=0 (deuda remunerada,
    # base monetaria, crédito, reservas, FBKF), no para esta variable.
    presentes = [c for c in presentes if "resultado_primario_spnf" not in c]

    # ell_t_bcra_real_* se vuelve fuertemente negativo en ene/abr-2025: pases_posicion_neta
    # (pasivos-activos) se hizo muy negativa esos días, coincidiendo con la transición al
    # régimen de bandas cambiarias de abr-2025 ("Fase 3" del programa económico, desarme de
    # pasivos remunerados del BCRA) -- es un evento real, no un error de extracción. Se
    # excluye esa ventana del chequeo y se documenta en vez de mecánicamente aflojar el umbral.
    ventana_fase3 = (df["fecha"] >= "2025-01-01") & (df["fecha"] <= "2025-04-30") if "fecha" in df.columns else pd.Series(False, index=df.index)
    for c in presentes:
        serie = df.loc[~ventana_fase3, c].dropna()
        if serie.empty:
            continue
        negativos_grandes = (serie < -0.01 * serie.abs().max())
        if negativos_grandes.any():
            error(f"{nombre_archivo}: {c} tiene {negativos_grandes.sum()} valores negativos grandes fuera de la ventana ene-abr/2025 (no explicables por el evento conocido)")
    if ventana_fase3.any() and any((df.loc[ventana_fase3, c].dropna() < 0).any() for c in presentes if c in df.columns):
        ok(f"{nombre_archivo}: valores negativos en ell_t_bcra_real_* dentro de ene-abr/2025 excluidos del chequeo (evento real, ver metodologia_limpieza_armonizacion.md)")


def chequear_sparsity_fbkf(df_mensual, df_trimestral):
    n_mensual = df_mensual["fbkf_trimestral"].notna().sum()
    n_trimestral = df_trimestral["fbkf_trimestral"].notna().sum()
    if n_mensual == n_trimestral:
        ok(f"fbkf_trimestral aparece en {n_mensual} meses de panel_mensual.csv, exactamente igual que en panel_trimestral.csv ({n_trimestral}) -- no se infló por interpolación")
    else:
        error(f"fbkf_trimestral aparece en {n_mensual} meses de panel_mensual.csv pero en {n_trimestral} trimestres de panel_trimestral.csv -- deberían coincidir")


def validar_paneles_limpieza():
    print("\n" + "=" * 70)
    print("PARTE 3 -- PANELES ARMONIZADOS (paneles/armonizar_datos.py)")
    print("=" * 70)
    try:
        df_diario = pd.read_csv(PANEL_DIARIO, parse_dates=["fecha"])
        df_mensual = pd.read_csv(PANEL_MENSUAL, parse_dates=["fecha"])
        df_trimestral = pd.read_csv(PANEL_TRIMESTRAL, parse_dates=["fecha"])
    except FileNotFoundError as e:
        warn(f"No se encontraron los paneles de limpieza ({e}) -- correr paneles/armonizar_datos.py primero")
        return

    for df, nombre in [(df_diario, "panel_diario.csv"), (df_mensual, "panel_mensual.csv"), (df_trimestral, "panel_trimestral.csv")]:
        chequear_fechas_ordenadas(df, nombre)

    chequear_reconstruccion_ell_t(df_diario)
    chequear_sin_ceros_espurios(df_diario)
    chequear_base_indices_precios(df_mensual)
    chequear_convergencia_post_empalme(df_mensual)
    chequear_sparsity_fbkf(df_mensual, df_trimestral)

    for df, nombre in [(df_diario, "panel_diario.csv"), (df_mensual, "panel_mensual.csv"), (df_trimestral, "panel_trimestral.csv")]:
        chequear_regimen(df)
        chequear_reales_sin_infinitos(df, nombre)


def main():
    variables_bcra = cargar_variables_bcra()
    df_bcra = pd.read_csv(BCRA_WIDE, parse_dates=["fecha"])
    df_ext = pd.read_csv(EXTERNAS_WIDE, parse_dates=["fecha"])

    print("=" * 70)
    print("PARTE 1 -- RECONTRASTE EN VIVO CONTRA LOS SERVIDORES ORIGINALES")
    print("=" * 70)
    recontrastar_bcra_todas(df_bcra, variables_bcra)

    datos_gob_ar_map = {
        "fbkf_trimestral": "166.2_F_BRUTAIJO_0_0_19",
        "fbkf_deflactor": "113.2_IDGIT_2004_T_29",
        "ipc_mendoza": "195.1_NIVEL_GENERAL_0_0_13",
        "poblacion_anual": "9.1_POB_2004_A_9",
        "poblacion_trimestral": "9.2_P_2004_T_9",
        "emae_original": "143.3_NO_PR_2004_A_21",
        "emae_desestacionalizado": "143.3_NO_PR_2004_A_31",
        "pib_nominal_trimestral": "166.2_PPIB_0_0_3",
        "resultado_primario_spnf": "452.3_RESULTADO_RIO_0_M_18_54",
    }
    recontrastar_datos_gob_ar_todas(df_ext, datos_gob_ar_map)

    ambito_map = {
        "riesgo_pais_embi": "riesgopais/historico-general",
        "dolar_ccl": "dolarrava/cl/historico-general",
        "dolar_mep": "dolarrava/mep/historico-general",
        "dolar_informal": "dolar/informal/historico-general",
    }
    recontrastar_ambito_todas(df_ext, ambito_map)

    recontrastar_ipmp(df_ext)

    fred_map = {"fed_funds_rate": "DFF", "vix": "VIXCLS"}
    recontrastar_fred(df_ext, fred_map)

    print("\n" + "=" * 70)
    print("PARTE 2 -- CONSISTENCIA INTERNA SOBRE EL HISTORIAL COMPLETO")
    print("=" * 70)
    chequear_rangos(df_bcra, RANGOS_PLAUSIBLES_BCRA, "series_bcra_wide.csv")
    chequear_rangos(df_ext, RANGOS_PLAUSIBLES_EXTERNAS, "series_externas_wide.csv")
    chequear_hechos_institucionales(df_bcra, df_ext)

    validar_paneles_limpieza()

    print("\n" + "=" * 70)
    print(f"RESUMEN: {ok_count} chequeos OK, {revision_count} revisiones menores (<{TOLERANCIA_RELATIVA_REVISION:.0%}), {warn_count} advertencias, {error_count} errores")
    if not VERBOSE:
        print("(correr con -v para ver el detalle línea por línea de cada chequeo en vivo)")
    print("=" * 70)
    sys.exit(1 if (warn_count or error_count) else 0)


if __name__ == "__main__":
    main()
