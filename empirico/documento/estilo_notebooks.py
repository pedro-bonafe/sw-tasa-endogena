"""Celda que armar_documento.py inyecta al principio de cada notebook antes de ejecutarlo.

No se ejecuta sola: su texto se copia como primera celda de una copia del notebook (los
originales no se tocan) y después se quita de la salida. Hace dos cosas:

1. Estética común de gráficos: misma tipografía, ejes y paleta en todos los notebooks. La paleta
   categórica está validada con el validador de dataviz (lightness, chroma, separación CVD y
   contraste, todo PASS en modo claro). Los colores "tab:*" de matplotlib que usan los notebooks
   viejos (sombreado de regímenes en H1 y H2 v1) se redirigen a esa paleta, así el código que se
   muestra sigue siendo el original.
2. Toda tabla de pandas (DataFrame o Styler) se muestra también como LaTeX (entorno array, que
   MathJax dibuja en el HTML), con la convención argentina: punto de miles y coma decimal.
"""

import re as _re

import matplotlib as _mpl
import matplotlib.colors as _mcolors
import numpy as _np
import pandas as _pd
from IPython import get_ipython as _gi

INK, MUTED, GRID = "#1B2233", "#5A6B8C", "#D9DEE7"
PALETA = ["#2F5FA7", "#B3261E", "#1B8A64", "#6250D6", "#B07800", "#C2477A"]

_mpl.rcParams.update({
    "font.family": "serif", "font.size": 9, "axes.titlesize": 9.5, "axes.titlelocation": "left",
    "axes.titlecolor": INK, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
    "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
    "grid.color": GRID, "grid.linewidth": 0.5, "lines.linewidth": 1.6,
    "axes.prop_cycle": _mpl.cycler(color=PALETA), "legend.frameon": False, "figure.dpi": 110,
    "savefig.dpi": 300, "figure.facecolor": "white", "axes.facecolor": "white",
})
for _nombre, _color in zip(["tab:blue", "tab:orange", "tab:green", "tab:red", "tab:purple", "tab:brown",
                            "tab:pink", "tab:gray", "tab:olive", "tab:cyan"],
                           PALETA + ["#C2477A", MUTED, "#B07800", "#1B8A64"]):
    _mcolors._colors_full_map[_nombre] = _color
    _mcolors.TABLEAU_COLORS[_nombre] = _color


def _num_ar(x):
    """Número con punto de miles y coma decimal, con decimales según la magnitud."""
    if isinstance(x, (bool, _np.bool_)):
        return str(x)
    if x is None or (isinstance(x, float) and _np.isnan(x)):
        return ""
    if isinstance(x, (int, _np.integer)):
        return f"{x:,}".replace(",", ".")
    a = abs(x)
    if a == 0:
        s = "0"
    elif a < 1e-3:
        m, e = f"{x:.2e}".split("e")
        return f"{m.replace('.', ',')}e{int(e)}"
    elif float(x).is_integer() and a >= 1:
        s = f"{x:,.0f}"
    elif a >= 100:
        s = f"{x:,.1f}"
    elif a >= 1:
        s = f"{x:,.3f}"
    else:
        s = f"{x:.4f}"
    return s.replace(",", "@").replace(".", ",").replace("@", ".")


_NUM = _re.compile(r"^[+\-−]?\d{1,3}(?:,\d{3})*(?:\.\d+)?$|^[+\-−]?\d+(?:\.\d+)?$")


def _str_ar(s):
    s = str(s)
    if _NUM.match(s.strip()):
        return s.replace(",", "@").replace(".", ",").replace("@", ".")
    return s


def _tex(s):
    s = str(s)
    for a, b in [("\\", r"\backslash "), ("{", r"\{"), ("}", r"\}"), ("_", r"\_"), ("%", r"\%"),
                 ("&", r"\&"), ("#", r"\#"), ("$", r"\$"), ("^", r"\hat{}"), ("~", r"\sim ")]:
        s = s.replace(a, b)
    return r"\text{" + s + "}"


def _array(cabeceras, filas, n_idx):
    alin = "l" * n_idx + "|" + "r" * (len(cabeceras) - n_idx) if n_idx else "r" * len(cabeceras)
    cab = " & ".join(r"\textbf{" + _tex(c)[6:-1] + "}" for c in cabeceras)
    cuerpo = " \\\\\n".join(" & ".join(_tex(v) for v in f) for f in filas)
    return (r"$\displaystyle \begin{array}{" + alin + r"} \hline " + cab + r" \\ \hline" + "\n"
            + cuerpo + r" \\ \hline \end{array}$")


def _df_latex(df, max_filas=80):
    df = df.head(max_filas)
    idx_names = [n if n is not None else "" for n in df.index.names]
    mostrar_idx = not (isinstance(df.index, _pd.RangeIndex))
    cab = [" / ".join(map(str, c)) if isinstance(c, tuple) else str(c) for c in df.columns]
    filas = []
    for i, fila in df.iterrows():
        vals = [_num_ar(v) if isinstance(v, (int, float, _np.integer, _np.floating)) else
                (v.strftime("%Y-%m-%d") if isinstance(v, _pd.Timestamp) else str(v)) for v in fila]
        if mostrar_idx:
            i = i if isinstance(i, tuple) else (i,)
            i = tuple(x.strftime("%Y-%m-%d") if isinstance(x, _pd.Timestamp) else
                      (_num_ar(x) if isinstance(x, (float, _np.floating)) else str(x)) for x in i)
            vals = list(i) + vals
        filas.append(vals)
    if mostrar_idx:
        cab = [str(n) for n in idx_names] + cab
    return _array(cab, filas, len(idx_names) if mostrar_idx else 0)


def _styler_latex(sty):
    try:
        t = sty._translate(True, True)
        cab = []
        for fila in t["head"][-1:]:
            cab = [c.get("display_value", c.get("value", "")) for c in fila if c.get("is_visible", True)]
        filas = []
        n_idx = 0
        for fila in t["body"]:
            vis = [c for c in fila if c.get("is_visible", True)]
            n_idx = sum(1 for c in vis if c.get("type") == "th")
            filas.append([_str_ar(c.get("display_value", c.get("value", ""))) for c in vis])
        cab = [str(c) for c in cab]
        if len(cab) < len(filas[0]):
            cab = [""] * (len(filas[0]) - len(cab)) + cab
        return _array(cab, filas, n_idx)
    except Exception:  # noqa: BLE001 — si cambia la API interna de pandas, se usa la tabla sin formato
        return _df_latex(sty.data)


_fmt = _gi().display_formatter.formatters["text/latex"]
_fmt.for_type(_pd.DataFrame, _df_latex)
from pandas.io.formats.style import Styler as _Styler
_fmt.for_type(_Styler, _styler_latex)
_fmt.for_type(_pd.Series, lambda s: _df_latex(s.to_frame()))
