"""Figura 1 del proyecto final: deuda remunerada del BCRA (% del crédito privado)
y crédito privado real per cápita, 2004-2026, con los regímenes cambiarios sombreados.

Uso:  python fig1_motivacion.py [ruta_panel_mensual.csv] [carpeta_salida]
Por defecto lee ../../empirico/datos/paneles/panel_mensual.csv y escribe en ../figuras/.
"""
import sys
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

aqui = Path(__file__).resolve().parent
panel = Path(sys.argv[1]) if len(sys.argv) > 1 else aqui / "../../empirico/datos/paneles/panel_mensual.csv"
salida = Path(sys.argv[2]) if len(sys.argv) > 2 else aqui / "../figuras"
salida.mkdir(parents=True, exist_ok=True)

d = pd.read_csv(panel, index_col=0, parse_dates=True)
# Deuda remunerada del BCRA (LEBAC/NOBAC + LELIQ + pases netos) como % del stock de préstamos al sector privado
d["ratio"] = (d["ell_t_bcra"] / d["prestamos_sector_privado"] * 100).clip(lower=0)
cred = d["prestamos_sector_privado_real_ipc_empalmado"]
q = pd.DataFrame({"ratio": d["ratio"], "cred": cred}).loc["2004":"2026-06"].resample("QE").mean()
q["cred"] = q["cred"] / q["cred"].iloc[0] * 100  # índice 2004-T1 = 100

regimenes = [("Post-default", "2004-01-01", "2011-11-01"), ("Cepo I", "2011-11-01", "2015-12-17"),
             ("Liberación", "2015-12-17", "2019-09-02"), ("Cepo II", "2019-09-02", "2025-04-11"),
             ("Bandas", "2025-04-11", "2026-06-30")]

INK, MUTED, GRID = "#1B2233", "#5A6B8C", "#D9DEE7"
plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.edgecolor": MUTED,
                     "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED})
fig, axes = plt.subplots(2, 1, figsize=(6.5, 4.6), sharex=True)
paneles = [("ratio", "#B3261E", "(a) Deuda remunerada del BCRA, % del crédito al sector privado", "%"),
           ("cred", "#22304F", "(b) Crédito al sector privado real per cápita (2004-T1 = 100)", "índice")]
for ax, (col, color, titulo, ylab) in zip(axes, paneles):
    for i, (nombre, a, b) in enumerate(regimenes):
        if i % 2 == 1:
            ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color="#EEF1F6", zorder=0, lw=0)
    ax.plot(q.index, q[col], color=color, lw=1.8, zorder=3)
    ax.set_title(titulo, loc="left", fontsize=9.5, color=INK)
    ax.set_ylabel(ylab)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", color=GRID, lw=0.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
for nombre, a, b in regimenes:
    mid = pd.Timestamp(a) + (pd.Timestamp(b) - pd.Timestamp(a)) / 2
    axes[0].text(mid, axes[0].get_ylim()[1] * 0.97, nombre, ha="center", va="top", fontsize=7.5, color=MUTED)
axes[1].xaxis.set_major_locator(mdates.YearLocator(2))
axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
fig.tight_layout()
for ext in ("pdf", "png"):
    fig.savefig(salida / f"fig1_motivacion.{ext}", dpi=200, bbox_inches="tight")
print("Pico del ratio:", q["ratio"].idxmax().date(), round(q["ratio"].max(), 1))
