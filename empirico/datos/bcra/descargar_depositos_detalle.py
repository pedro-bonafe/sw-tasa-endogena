"""
Detalle de los depósitos en pesos por entidad y tipo de cuenta, para unos pocos meses
(H9 §12: ¿qué depósitos a la vista perdieron los bancos expuestos a LELIQ y pases?).

Reutiliza la descarga y la lectura de descargar_balances_entidades.py (mismos .7z del BCRA, misma
caché en bcra/entidades_crudos/), pero NO toca paneles/panel_bancos_mensual.csv: escribe un archivo
aparte, así el panel versionado (y con él la Tabla 2 del paper) no cambia.

Cuentas (baldet, pasivo: saldo haber - debe), identificadas el 2026-12-10 mirando nov-2023:

  Sector privado no financiero, pesos (3117xx)
    cc_priv        311706, 311712 cuentas corrientes sin/con interés; 311723, 311724 cuenta
                   corriente especial para personas jurídicas -> sobre todo empresas
    ca_priv        311718 caja de ahorros; 311722 cuenta gratuita universal -> sobre todo familias
    sueldo_priv    311726 cuenta sueldo y previsional
    otras_vista_priv  resto de 3117xx a la vista (judiciales, exportadores, fondo de desempleo, etc.)
    plazo_priv     3117xx con PLAZO / INV. / UVA en la descripción (igual que el panel)
  Sector público no financiero, pesos (3111xx)
    vista_pub      3111xx a la vista
    plazo_pub      3111xx a plazo
  FUCO (311191, utilización de fondos unificados, saldo negativo) se deja en vista_pub.

Uso (desde esta carpeta):
    python descargar_depositos_detalle.py                       # meses por defecto
    python descargar_depositos_detalle.py 202211 202311 202608  # otros meses

Salida: bcra/depositos_detalle_entidades.csv (entidad, fecha, variables en miles de $ corrientes).
"""

import sys
from pathlib import Path

import pandas as pd

from descargar_balances_entidades import bajar, leer_balances, siete_zip

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / "depositos_detalle_entidades.csv"
MESES_DEFECTO = ["202211", "202311", "202406", "202506", "202608"]

CC = {"311706", "311712", "311723", "311724"}
CA = {"311718", "311722"}
SUELDO = {"311726"}


def detalle_mes(baldet: pd.DataFrame) -> pd.DataFrame:
    dep = baldet[baldet["cuenta"].str.match(r"^311[17]\d{2}$") & ~baldet["cuenta"].str.endswith("00")].copy()
    dep["v"] = dep["haber"] - dep["debe"]
    desc = dep["descripcion"].str.strip().str.upper()
    a_plazo = desc.str.contains("PLAZO|INV\\.|INVERS|UVA", regex=True)
    priv = dep["cuenta"].str.startswith("3117")
    pub = dep["cuenta"].str.startswith("3111")
    clases = {
        "cc_priv": priv & dep["cuenta"].isin(CC),
        "ca_priv": priv & dep["cuenta"].isin(CA),
        "sueldo_priv": priv & dep["cuenta"].isin(SUELDO),
        "otras_vista_priv": priv & ~a_plazo & ~dep["cuenta"].isin(CC | CA | SUELDO),
        "plazo_priv": priv & a_plazo,
        "vista_pub": pub & ~a_plazo,
        "plazo_pub": pub & a_plazo,
    }
    w = pd.concat({k: dep[m].groupby("entidad")["v"].sum() for k, m in clases.items()}, axis=1).fillna(0.0)
    w.index.name = "entidad"
    return w


def main() -> None:
    meses = sys.argv[1:] or MESES_DEFECTO
    exe = siete_zip()
    partes = []
    for mes in meses:
        baldet, _ = leer_balances(bajar(mes), exe)
        baldet = baldet[baldet["fecha"] == mes]  # se descartan balances atrasados
        w = detalle_mes(baldet)
        w.insert(0, "fecha", pd.Period(mes, "M").to_timestamp("M"))
        partes.append(w.reset_index())
        print(f"  {mes}: {len(w)} entidades; vista privada en pesos "
              f"{w[['cc_priv', 'ca_priv', 'sueldo_priv', 'otras_vista_priv']].sum().sum() / 1e9:,.2f} billones")
    pd.concat(partes, ignore_index=True).to_csv(SALIDA, index=False)
    print("Escrito:", SALIDA)


if __name__ == "__main__":
    main()
