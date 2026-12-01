"""
Balances mensuales por entidad financiera (BCRA, "Información de Entidades Financieras")
para el diseño banco por banco de H9 (../../H9/plan_trabajo_crowding_in.md, Fase 1 ítem 1).

Fuente
------
El BCRA publica cada mes un archivo de "datos abiertos" (.7z, ~17 MB) con la información de
todas las entidades. La página pública (bcra.gob.ar/informacion-sobre-entidades-financieras/)
arma los enlaces con JavaScript desde una API interna:

    GET /api/endpoints/informacion-entidades.php?action=fechas&lang=es
        -> meses disponibles (desde 2001-07)
    GET /api/endpoints/informacion-entidades.php?action=archivos&desde=AAAAMM&lang=es
        -> URL del .7z: /archivos/Pdfs/PublicacionesEstadisticas/Entidades/AAAAMMd.7z

Dentro del .7z solo se usan dos archivos (el resto es información institucional):

    Entfin/Tec_Cont/baldet/COMPLETO.TXT  balance de saldos por cuenta del plan de cuentas
                                         (6 dígitos), todas las entidades, sin agregados.
                                         Columnas: entidad, nombre, fecha, cuenta, descripción,
                                         saldo debe, saldo haber.
    Entfin/Tec_Cont/balres/COMPLETO.TXT  balance resumido (12 dígitos), entidades + agregados
                                         por grupo (códigos "AA..."), con 5 columnas de saldos:
                                         la ÚLTIMA es el mes del archivo (verificado: coincide
                                         con el ACTIVO de baldet).

Unidades: miles de pesos corrientes del mes (los balances están en moneda homogénea de la
fecha de cierre, NIC 29, que para stocks a fin de mes equivale a pesos corrientes).

Variables construidas (por entidad y mes)
-----------------------------------------
De baldet (cuentas identificadas el 2026-12-01 mirando nov-2023, ago-2024 y ago-2025):

    activo            100000
    leliq             121056 + 121057 + 121058   (Letras de Liquidez del BCRA, 3 criterios de medición)
    notaliq           121060 + 121061 + 121062   (Notas de Liquidez del BCRA)
    pases_bcra        141144  Deudores financieros por pases activos: coincide entidad por
                              entidad con la cuenta de orden 711112/711119 "Instrumentos de
                              regulación monetaria" -> pases pasivos del BCRA vistos desde el banco.
    pases_141143      141143  otra cuenta de pases activos; se guarda aparte (sin clasificar).
    lefi              121091 + 121092 + 121093   (Letras Fiscales de Liquidez, jul-2024 a jul-2025)
    otros_bcra_pesos  resto de cuentas 121xxx cuya descripción menciona al BCRA
    titulos_publicos_pesos  cuentas 121xxx "TÍTULOS PÚBLICOS ..." (Tesoro nacional -LECAP,
                            BONCAP, bonos CER/duales- y provinciales; el plan de cuentas no
                            separa emisor)
    titulos_publicos_me     cuentas 125xxx/126xxx "TÍTULOS PÚBLICOS ..."

Depósitos (pasivo, saldo haber - debe; cuentas imputables 31xxxx que no terminan en "00",
agregadas el 2026-12-01 para separar el canal de fondeo):

    dep_plazo_pesos_priv   3117xx con "PLAZO", "INV." o "UVA" en la descripción (plazo fijo
                           transferible/intransferible, inversiones a plazo, UVA, CER)
    dep_vista_pesos_priv   resto de 3117xx (cuentas corrientes, caja de ahorros, cuenta sueldo,
                           cuentas especiales)
    dep_me_priv            3157xx (sector privado, moneda extranjera)
    dep_plazo_pesos_total  311[1-7]xx a plazo (todos los sectores; denominador de la tasa implícita)
    int_plazo_pesos_acum   521064 + 521065: intereses pagados por plazo fijo y otras imposiciones
                           en pesos, ACUMULADOS en el ejercicio (año calendario)

Chequeo de escala (nov-2023): leliq + notaliq de todas las entidades = 6,71 billones vs.
`leliq_notaliq` del panel (API BCRA) = 6,83 billones.

De balres (excluyendo los agregados "AA..."):

    prestamos_spnf          100010303000  préstamos al sector privado no financiero (+ residentes
                                          en el exterior), pesos + moneda extranjera
      prestamos_adelantos   100010303001
      prestamos_documentos  100010303005
      prestamos_hipotecarios 100010303010
      prestamos_prendarios  100010303015
      prestamos_personales  100010303020
      prestamos_tarjetas    100010303025  (si la entidad la informa)
    depositos               100020100000
    depositos_spnf          100020103000
    patrimonio_neto         100030000000

Salidas
-------
    bcra/balances_entidades_long.csv   entidad, nombre, fecha, variable, valor (miles de $)
    paneles/panel_bancos_mensual.csv   una fila por entidad-mes, una columna por variable

Los .7z se guardan en bcra/entidades_crudos/ (no versionado, ver .gitignore) y no se vuelven
a bajar si ya están. Son ~17 MB por mes: para no sincronizarlos con OneDrive se puede apuntar
la caché a otra carpeta con la variable de entorno BCRA_ENTIDADES_CRUDOS. Requiere 7-Zip (7z.exe) instalado; se busca en el PATH y en
C:/Program Files/7-Zip.

Uso (desde esta carpeta):
    python descargar_balances_entidades.py               # 2021-01 .. último mes publicado
    python descargar_balances_entidades.py 201901        # desde otro mes
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd
import requests

BASE = "https://www.bcra.gob.ar"
API = f"{BASE}/api/endpoints/informacion-entidades.php"
HEADERS = {"User-Agent": "Mozilla/5.0 (investigacion academica)"}
AQUI = Path(__file__).resolve().parent
CRUDOS = Path(os.environ.get("BCRA_ENTIDADES_CRUDOS", AQUI / "entidades_crudos"))
SALIDA_LONG = AQUI / "balances_entidades_long.csv"
SALIDA_PANEL = AQUI.parent / "paneles" / "panel_bancos_mensual.csv"
DESDE_DEFECTO = "202101"

CUENTAS_BALDET = {
    "activo": ["100000"],
    "leliq": ["121056", "121057", "121058"],
    "notaliq": ["121060", "121061", "121062"],
    "pases_bcra": ["141144"],
    "pases_141143": ["141143"],
    "lefi": ["121091", "121092", "121093"],
}
CUENTAS_BALRES = {
    "prestamos_spnf": "100010303000",
    "prestamos_adelantos": "100010303001",
    "prestamos_documentos": "100010303005",
    "prestamos_hipotecarios": "100010303010",
    "prestamos_prendarios": "100010303015",
    "prestamos_personales": "100010303020",
    "prestamos_tarjetas": "100010303025",
    "depositos": "100020100000",
    "depositos_spnf": "100020103000",
    "patrimonio_neto": "100030000000",
}


def siete_zip() -> str:
    for candidato in ("7z", "7za", r"C:/Program Files/7-Zip/7z.exe", r"C:/Program Files (x86)/7-Zip/7z.exe"):
        ruta = shutil.which(candidato) or (candidato if Path(candidato).exists() else None)
        if ruta:
            return ruta
    sys.exit("No se encontró 7-Zip (7z.exe). Instalarlo o agregarlo al PATH.")


def meses_disponibles() -> list[str]:
    r = requests.get(API, params={"action": "fechas", "lang": "es"}, headers=HEADERS, timeout=60)
    r.raise_for_status()
    return sorted(f["value"] for f in r.json()["data"]["fechas"])


def url_datos_abiertos(mes: str) -> str:
    r = requests.get(API, params={"action": "archivos", "desde": mes, "lang": "es"}, headers=HEADERS, timeout=60)
    r.raise_for_status()
    archivos = r.json()["data"]["archivos"]
    url = next(a["url"] for a in archivos if a["tipo"] == "datos-abiertos")
    return url if url.startswith("http") else BASE + url


def bajar(mes: str) -> Path:
    destino = CRUDOS / f"{mes}d.7z"
    if destino.exists() and destino.stat().st_size > 1_000_000:
        return destino
    CRUDOS.mkdir(exist_ok=True)
    with requests.get(url_datos_abiertos(mes), headers=HEADERS, timeout=300, stream=True) as r:
        r.raise_for_status()
        with open(destino.with_suffix(".tmp"), "wb") as f:
            for bloque in r.iter_content(1 << 20):
                f.write(bloque)
    destino.with_suffix(".tmp").replace(destino)
    return destino


def leer_balances(archivo_7z: Path, exe: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for sub in ("baldet", "balres"):
            subprocess.run([exe, "e", "-y", f"-o{tmp / sub}", str(archivo_7z),
                            f"Entfin/Tec_Cont/{sub}/COMPLETO.TXT"], check=True, capture_output=True)
        leer = dict(sep="\t", header=None, encoding="latin1", dtype={0: str, 2: str, 3: str})
        baldet = pd.read_csv(tmp / "baldet" / "COMPLETO.TXT", **leer,
                             names=["entidad", "nombre", "fecha", "cuenta", "descripcion", "debe", "haber"])
        balres = pd.read_csv(tmp / "balres" / "COMPLETO.TXT", **leer)
    return baldet, balres


def variables_mes(baldet: pd.DataFrame, balres: pd.DataFrame) -> pd.DataFrame:
    filas = []
    saldo = baldet["debe"] - baldet["haber"]
    baldet = baldet.assign(saldo=saldo, descripcion=baldet["descripcion"].str.strip().str.upper())
    for var, cuentas in CUENTAS_BALDET.items():
        filas.append(baldet[baldet["cuenta"].isin(cuentas)].groupby("entidad")["saldo"].sum().rename(var))

    ya = {c for cs in CUENTAS_BALDET.values() for c in cs}
    titulos = baldet[baldet["cuenta"].str.match(r"^12[1-6]\d{3}$") & ~baldet["cuenta"].str.endswith("000")
                     & ~baldet["cuenta"].isin(ya)]
    es_bcra = titulos["descripcion"].str.contains("BCRA|B.C.R.A", regex=True)
    es_publico = titulos["descripcion"].str.startswith(("TÍTULOS PÚBLICOS", "TITULOS PUBLICOS"))
    en_pesos = titulos["cuenta"].str.startswith("121")
    filas.append(titulos[es_bcra & en_pesos].groupby("entidad")["saldo"].sum().rename("otros_bcra_pesos"))
    filas.append(titulos[es_publico & en_pesos].groupby("entidad")["saldo"].sum().rename("titulos_publicos_pesos"))
    filas.append(titulos[es_publico & ~en_pesos].groupby("entidad")["saldo"].sum().rename("titulos_publicos_me"))

    # Depósitos (pasivo: saldo haber - debe). Cuentas imputables (las que no terminan en "00").
    dep = baldet[baldet["cuenta"].str.match(r"^31[15]\d{3}$") & ~baldet["cuenta"].str.endswith("00")]
    dep = dep.assign(v=-dep["saldo"])
    a_plazo = dep["descripcion"].str.contains("PLAZO|INV\\.|INVERS|UVA", regex=True)
    priv_pesos = dep["cuenta"].str.startswith("3117")
    filas.append(dep[priv_pesos & a_plazo].groupby("entidad")["v"].sum().rename("dep_plazo_pesos_priv"))
    filas.append(dep[priv_pesos & ~a_plazo].groupby("entidad")["v"].sum().rename("dep_vista_pesos_priv"))
    filas.append(dep[dep["cuenta"].str.startswith("3157")].groupby("entidad")["v"].sum().rename("dep_me_priv"))
    filas.append(dep[dep["cuenta"].str.match(r"^311[1-7]") & a_plazo].groupby("entidad")["v"].sum()
                 .rename("dep_plazo_pesos_total"))
    # Intereses por plazo fijo en pesos (cuenta de resultados: ACUMULADO en el ejercicio, que para
    # los bancos es el año calendario; el flujo mensual es la diferencia contra el mes anterior).
    filas.append(baldet[baldet["cuenta"].isin(["521064", "521065"])].groupby("entidad")["saldo"].sum()
                 .rename("int_plazo_pesos_acum"))

    res = balres[~balres[0].str.startswith("AA")]
    ultima = res.columns[-1]
    for var, cuenta in CUENTAS_BALRES.items():
        filas.append(res[res[3] == cuenta].set_index(0)[ultima].rename(var))

    w = pd.concat(filas, axis=1)
    w.index.name = "entidad"
    nombres = baldet.groupby("entidad")["nombre"].first().str.strip()
    w.insert(0, "nombre", nombres.reindex(w.index))
    # Algunas entidades informan con atraso: el archivo del mes trae su balance del mes anterior.
    # Se conserva el dato y se marca la fecha real del balance para poder filtrarlo.
    w.insert(1, "fecha_balance", baldet.groupby("entidad")["fecha"].max().reindex(w.index))
    return w


def main() -> None:
    desde = sys.argv[1] if len(sys.argv) > 1 else DESDE_DEFECTO
    exe = siete_zip()
    meses = [m for m in meses_disponibles() if m >= desde]
    print(f"{len(meses)} meses a procesar: {meses[0]} .. {meses[-1]}")
    partes = []
    for mes in meses:
        baldet, balres = leer_balances(bajar(mes), exe)
        fechas = baldet["fecha"].unique()
        if list(fechas) != [mes]:
            atrasadas = baldet.loc[baldet["fecha"] != mes, "entidad"].unique()
            print(f"  [AVISO] {mes}: {len(atrasadas)} entidad(es) con balance de otra fecha: {list(atrasadas)}")
        w = variables_mes(baldet, balres)
        w.insert(0, "fecha", pd.Period(mes, "M").to_timestamp("M"))
        partes.append(w.reset_index())
        print(f"  {mes}: {len(w)} entidades, activo total {w['activo'].sum() / 1e9:,.1f} billones")

    panel = pd.concat(partes, ignore_index=True)
    vars_ = [c for c in panel.columns if c not in ("entidad", "nombre", "fecha", "fecha_balance")]
    panel[vars_] = panel[vars_].fillna(0.0)  # cuenta no informada = saldo cero en el plan de cuentas
    panel = panel.sort_values(["entidad", "fecha"])
    panel.to_csv(SALIDA_PANEL, index=False, date_format="%Y-%m-%d")
    panel.melt(id_vars=["entidad", "nombre", "fecha", "fecha_balance"], var_name="variable", value_name="valor").to_csv(
        SALIDA_LONG, index=False, date_format="%Y-%m-%d")
    print(f"\nPanel: {panel.shape[0]} filas entidad-mes, {panel['entidad'].nunique()} entidades -> {SALIDA_PANEL}")


if __name__ == "__main__":
    main()
