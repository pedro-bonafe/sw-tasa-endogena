"""Figura 2 (alternativa a la Tabla 2): el desarme banco por banco, coeficientes por tramo con IC 95 %.

Uso, desde cualquier carpeta:
    python proyecto_final_macro3/codigo/fig2_did_bancos.py [csv_did] [out_dir]
Por defecto lee empirico/H9/resultados/h9_bancos_did_tramos.csv (lo escribe
empirico/H9/estudio_eventos_bancos.ipynb) y escribe figuras/fig2_did_bancos.{pdf,png}.
Usa la especificación ponderada por activo, la misma que la Tabla 2.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

RAIZ = Path(__file__).resolve().parents[2]
CSV = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "empirico" / "H9" / "resultados" / "h9_bancos_did_tramos.csv"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else RAIZ / "proyecto_final_macro3" / "figuras"

INK, MUTED, GRID = "#1B2233", "#5A6B8C", "#D9DEE7"
# tramos ordenados en el tiempo: una sola familia de azul, de claro a oscuro, y además forma de marcador distinta
TRAMOS = [("dic-23..jun-24", "dic-23 a jun-24 (fin de LELIQ)", "#8FA8D6", "o"),
          ("jul-24..jun-25", "jul-24 a jun-25 (pases → LEFI)", "#2F5FA7", "s"),
          ("jul-25..fin", "jul-25 a ago-26 (después de LEFI)", INK, "D")]
PANELES = [
    ("(a) En puntos del activo (nov-23)", [
        ("deuda BCRA (pp del activo nov-23)", "Deuda del BCRA"),
        ("títulos del Tesoro (pp del activo nov-23)", "Títulos del Tesoro"),
        ("deuda pública total (pp del activo nov-23)", "Deuda pública total"),
        ("crédito privado (pp del activo nov-23)", "Crédito al sector privado"),
        ("depósitos (pp del activo nov-23)", "Depósitos")]),
    ("(b) Crédito privado real, en logaritmos", [
        ("log crédito privado real", "Crédito total"),
        ("log crédito a empresas", "a empresas"),
        ("log crédito a familias", "a familias")]),
]

plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.edgecolor": MUTED,
                     "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": INK})

d = pd.read_csv(CSV)
d = d[d["ponderación"] == "activo"].set_index("dependiente")

fig, axes = plt.subplots(1, 2, figsize=(6.5, 3.2), gridspec_kw={"width_ratios": [5, 3.4]})
for ax, (titulo, filas) in zip(axes, PANELES):
    for i, (dep, nombre) in enumerate(filas):
        for j, (t, _, color, marker) in enumerate(TRAMOS):
            c, ee, p = d.loc[dep, f"_coef {t}"], d.loc[dep, f"_ee {t}"], d.loc[dep, f"_p {t}"]
            y = i + (j - 1) * 0.24
            ax.plot([c - 1.96 * ee, c + 1.96 * ee], [y, y], color=color, lw=1.6, solid_capstyle="round")
            # relleno si p < 0,05; hueco si no: la significatividad no depende solo del color
            ax.plot(c, y, marker=marker, ms=5.5, color=color, ls="none",
                    mfc=color if p < 0.05 else "white", mec=color, mew=1.3)
    ax.axvline(0, color=MUTED, lw=0.8)
    ax.set_yticks(range(len(filas)))
    ax.set_yticklabels([n for _, n in filas])
    ax.invert_yaxis()
    ax.set_title(titulo, loc="left", fontsize=8.5, color=INK)
    ax.grid(axis="x", color=GRID, lw=0.5)
    ax.tick_params(axis="y", length=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
axes[0].set_xlabel("pp del activo, por 1 desvío de exposición")
axes[1].set_xlabel("100 × log, por 1 desvío de exposición")

handles = [Line2D([], [], color=c, marker=m, lw=1.6, ms=5.5, label=lab) for _, lab, c, m in TRAMOS]
handles.append(Line2D([], [], color=MUTED, marker="o", mfc="white", mec=MUTED, ls="none", ms=5.5,
                      label="hueco: p ≥ 0,05"))
fig.legend(handles=handles, loc="upper center", ncol=2, frameon=False, fontsize=7.5,
           bbox_to_anchor=(0.5, 1.10))
fig.tight_layout()
OUT.mkdir(parents=True, exist_ok=True)
for ext in ("pdf", "png"):
    fig.savefig(OUT / f"fig2_did_bancos.{ext}", dpi=300, bbox_inches="tight")
print("escrita", OUT / "fig2_did_bancos.{pdf,png}")
