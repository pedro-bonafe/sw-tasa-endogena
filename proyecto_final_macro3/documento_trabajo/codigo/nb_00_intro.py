# Sección 0: presentación, configuración y funciones comunes
md(r"""
# Documento de trabajo — ¿Desplazó la deuda remunerada del BCRA al crédito privado?

**Pedro Bonafé** · Macroeconomía III, Maestría en Economía, UCEMA · diciembre de 2026

Este notebook reúne en un solo lugar **todo el trabajo empírico del proyecto final**, para revisarlo de punta a punta.
Reproduce, desde los paneles de datos, cada número, tabla y figura del paper (`proyecto_final_macro3/paper.tex`), y
agrega los pasos intermedios que en el paper no aparecen: los callejones sin salida, los chequeos y las decisiones.

| Sección | Qué contiene | En el paper |
|---|---|---|
| 0. Configuración | rutas, funciones para tablas LaTeX y estilo de gráficos | — |
| 1. Datos | acceso a los datos, paneles, diccionario de variables, regímenes, variables construidas, Figura 1 | §3, Apéndice A, Fig. 1 |
| 2. El modelo | ecuaciones del modelo S&W con tasa endógena, techo de deuda y trampa de la esterilización | §2, Apéndice D |
| 3. Eslabón 1 ($\phi$) | deuda remunerada → tasa de interés, panel diario | §5.1, apéndice: tabla de $\phi$ |
| 4. Eslabón 2 | tasa real *ex ante* → inversión (FBKF) y crédito, panel trimestral; robustez con tasas activas (4.8) | §5.2, Tabla 1; apéndice: tabla de deflactores y figura de respuestas por horizonte |
| 5. Desarme agregado | series de tiempo interrumpidas y contrafactuales, crédito mensual; remonetización e intermediación (5.4) | §5.3; apéndice: tabla de series interrumpidas, figuras de contrafactuales y de descomposición del crédito |
| 6. Desarme banco por banco | composición del activo, exposición, estudio de eventos, DiD por tramo, fondeo, reasignación; inferencia con pocos bancos (6.9) y depósitos a la vista por tipo (6.10) | §5.3–5.4, Tabla 2; apéndice: tabla de fondeo, figuras de composición del activo, estudio de eventos por banco y reasignación |
| 7. Conciliación y síntesis | los números de este notebook contra los del paper, y las respuestas | §6 |
| 8. Conclusión | qué obtuvimos, por qué es coherente con un *crowding in* y por qué no alcanza para probarlo | §6 |

**Convenciones.**

- **Referencias al paper.** La Figura 1 y las Tablas 1 y 2 se citan por número porque están en el cuerpo. Las figuras y
  tablas del apéndice se citan por su contenido (por ejemplo, "la tabla de deflactores del apéndice"), porque su
  número cambia entre `paper.pdf` y `paper_did_figura.pdf`: en la segunda, el DiD por banco es la Figura 2 y la
  Tabla 2 pasa al apéndice.
- Cada bloque de código va precedido de una explicación de **qué hace y por qué**, y seguido de **cómo leer** su
  salida y del **análisis** de los resultados (los recuadros con borde de color).
- **Tablas en LaTeX.** Todas las tablas de resultados se muestran renderizadas en LaTeX, con **punto de miles y coma
  decimal** (12.345,6), y se guardan como `.tex` (formato `booktabs`) en `documento_trabajo/tablas/`.
- **Estrellas:** $^{***}p<0{,}01$, $^{**}p<0{,}05$, $^{*}p<0{,}1$, siempre con el error estándar robusto que se indica
  (Newey-West en las series de tiempo, agrupado por banco en el panel de bancos).
- Las figuras se guardan en `documento_trabajo/figuras/` y los resultados en CSV en `documento_trabajo/resultados/`. **El
  notebook no sobrescribe** las figuras del paper ni los CSV de `empirico/H*/resultados/`: la sección 7 compara contra
  ellos.
""")

md(r"""
## 0. Configuración

Las rutas se resuelven desde la carpeta del notebook (`proyecto_final_macro3/documento_trabajo/`) hacia la raíz del
repositorio, que es la que contiene `empirico/`. Los paneles de datos están versionados en
`empirico/datos/paneles/`, así que el notebook corre sin descargar nada.
""")

code(r"""
from pathlib import Path
import re
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter
from IPython.display import display, Math, Markdown

warnings.filterwarnings("ignore")
pd.set_option("display.width", 180)
pd.set_option("display.max_columns", 40)

TC = Path.cwd()                                        # proyecto_final_macro3/documento_trabajo
RAIZ = next(p for p in [TC, *TC.parents] if (p / "empirico").is_dir())
PANELES = RAIZ / "empirico" / "datos" / "paneles"
RES_PAPER = {"H2": RAIZ / "empirico" / "H2" / "resultados", "H9": RAIZ / "empirico" / "H9" / "resultados"}
FIG, TAB, RES = TC / "figuras", TC / "tablas", TC / "resultados"
for p in (FIG, TAB, RES):
    p.mkdir(exist_ok=True)
print("Raíz del repositorio:", RAIZ.name)
print("Paneles:", sorted(f.name for f in PANELES.glob("panel_*.csv")))
""")

md(r"""
### Funciones para tablas en LaTeX y números con formato argentino

- `ar(x, d)` escribe un número con punto de miles y coma decimal, y con el signo menos tipográfico (−).
- `est(p)` devuelve las estrellas de significatividad y `cel(coef, p)` arma una celda "coeficiente + estrellas".
- `tabla_latex(df, titulo, archivo, ...)` hace dos cosas con un DataFrame:
  1. **Lo muestra renderizado**: arma un entorno `array` de LaTeX, que Jupyter (y el HTML del documento de trabajo, con
     MathJax) dibuja como una tabla con reglas horizontales.
  2. **Lo guarda** en `tablas/<archivo>.tex` con `booktabs`, listo para `\input{}`.

  Las celdas que llegan como texto (por ejemplo "−4,6***") pasan sin cambios; las numéricas se formatean con `dec`
  decimales (un entero o un diccionario por columna). `negrita` es un DataFrame booleano del mismo tamaño que marca
  las celdas que el análisis señala.
""")

code(r"""
def ar(x, d=1, signo=False):
    # Número con punto de miles, coma decimal y signo menos tipográfico; '–' si falta.
    if x is None or (isinstance(x, (float, np.floating)) and np.isnan(x)):
        return "–"
    s = f"{x:+,.{d}f}" if signo else f"{x:,.{d}f}"
    return s.replace(",", "@").replace(".", ",").replace("@", ".").replace("-", "−")

def est(p):
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return ""
    return "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.1 else ""

def cel(c, p, d=1):
    return ar(c, d) + est(p)

def pv(p):
    return "< 0,001" if p < 0.001 else ar(p, 3)

def _tex(s):
    s = str(s)
    for a, b in [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("#", r"\#"), ("_", r"\_"),
                 ("$", r"\$"), ("<", r"$<$"), (">", r"$>$"), ("Δ", r"$\Delta$"), ("−", r"$-$"), ("±", r"$\pm$"),
                 ("φ", r"$\phi$"), ("→", r"$\to$"), ("≥", r"$\geq$"), ("≤", r"$\leq$"), ("✓", r"$\checkmark$"), ("←", r"$\leftarrow$"), ("·", r"$\cdot$"), ("×", r"$\times$")]:
        s = s.replace(a, b)
    s = re.sub(r"(\*{1,3})", lambda m: r"$^{" + m.group(1) + "}$", s)
    return s

def _mtxt(s, cmd="text"):
    # Texto dentro de un array de MathJax: los caracteres especiales van fuera de \text{}.
    esp = {"%": r"\%", "_": r"\_", "#": r"\#", "&": r"\&", "$": r"\$", "<": r"\lt ", ">": r"\gt "}
    partes = re.split(r"([%_#&$<>])", str(s))
    out = "".join(esp[p] if p in esp else f"\\{cmd}{{{p}}}" for p in partes if p != "")
    return out or "{}"

def sin_repetir(df):
    # Deja la etiqueta de fila solo en la primera fila de cada bloque (para tablas con filas agrupadas).
    lab = pd.Series(df.index.astype(str))
    out = df.copy()
    out.index = pd.Index(np.where(lab.eq(lab.shift()), "", lab), name=df.index.name)
    return out

def _fmt(v, d):
    if isinstance(v, str):
        return v
    if v is None or (isinstance(v, (float, np.floating)) and np.isnan(v)):
        return ""
    return ar(v, d)

def tabla_latex(df, titulo, archivo, dec=1, negrita=None, nota=None, lineas_antes=(), alinear=None):
    decs = {c: (dec.get(c, 1) if isinstance(dec, dict) else dec) for c in df.columns}
    val = pd.DataFrame({c: [_fmt(v, decs[c]) for v in df[c]] for c in df.columns}, index=df.index)
    if negrita is None:
        neg = pd.DataFrame(False, index=range(len(df)), columns=df.columns)
    else:                                   # posicional: admite etiquetas de fila repetidas o vacías
        neg = pd.DataFrame(np.asarray(negrita, dtype=bool), columns=df.columns)
    n = df.shape[1]
    alin = alinear or ("r" * n)
    idx_name = df.index.name or ""
    # versión renderizada (MathJax)
    filas = [" & ".join([_mtxt(idx_name, "textbf")] + [_mtxt(c, "textbf") for c in df.columns]) + r" \\ \hline"]
    for i, (lab, r) in enumerate(val.iterrows()):
        pre = r"\hline " if lab in lineas_antes else ""
        celdas = [_mtxt(v, "textbf" if neg.iloc[i, j] else "text") for j, v in enumerate(r)]
        filas.append(pre + " & ".join([_mtxt(lab)] + celdas) + r" \\")
    arr = r"\begin{array}{l|" + alin + r"} \hline " + "\n".join(filas) + r" \hline \end{array}"
    display(Markdown(f"**{titulo}**"))
    display(Math(arr))
    if nota:
        display(Markdown(f"<small>{nota}</small>"))
    # versión .tex (booktabs)
    t = [r"\begin{table}[htbp]", r"\centering\small", rf"\caption{{{_tex(titulo)}}}", rf"\label{{tab:{archivo}}}",
         r"\begin{tabular}{l" + alin + "}", r"\toprule",
         " & ".join([_tex(idx_name)] + [_tex(c) for c in df.columns]) + r" \\", r"\midrule"]
    for i, (lab, r) in enumerate(val.iterrows()):
        if lab in lineas_antes:
            t.append(r"\midrule")
        celdas = [(rf"\textbf{{{_tex(v)}}}" if neg.iloc[i, j] else _tex(v)) for j, v in enumerate(r)]
        t.append(" & ".join([_tex(lab)] + celdas) + r" \\")
    t += [r"\bottomrule", r"\end{tabular}"]
    if nota:
        t.append(rf"\par\smallskip\footnotesize {_tex(nota)}")
    t.append(r"\end{table}")
    (TAB / f"{archivo}.tex").write_text("\n".join(t), encoding="utf-8")
""")

md(r"""
### Estilo de los gráficos

Una sola paleta para todo el trabajo, la misma del paper: tinta casi negra para el texto, gris azulado para ejes y
grilla, **azul** y **rojo** para las dos series que se comparan (validados para daltonismo y con contraste ≥ 3:1 sobre
blanco) y un sombreado gris claro para alternar regímenes cambiarios. `guardar()` escribe cada figura en PNG en
`figuras/`. `fmt_mes` rotula los ejes mensuales como "nov-23".
""")

code(r"""
INK, MUTED, GRID, SOMBRA = "#1B2233", "#5A6B8C", "#D9DEE7", "#EEF1F6"
AZUL, ROJO, VERDE = "#2F5FA7", "#B3261E", "#1B8A64"
plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "figure.dpi": 110})
MESES = "ene feb mar abr may jun jul ago sep oct nov dic".split()
fmt_mes = FuncFormatter(lambda x, _: (lambda f: f"{MESES[f.month - 1]}-{f.year % 100:02d}")(mdates.num2date(x)))
NOMBRES_REG = {"convertibilidad": "Convertibilidad", "post_default": "Post-default", "cepo_i": "Cepo I",
               "flotacion": "Liberación cambiaria", "cepo_ii": "Cepo II", "bandas": "Bandas"}

def limpiar(ax, ejes=("top", "right")):
    for s in ejes:
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.5)

def guardar(fig, nombre):
    fig.savefig(FIG / f"{nombre}.png", dpi=200, bbox_inches="tight")

# Registro de cifras clave para la conciliación con el paper (sección 7)
CIFRAS = []
def anotar(seccion, cifra, valor, paper=None, fuente_paper=""):
    CIFRAS.append({"seccion": seccion, "cifra": cifra, "notebook": valor, "paper": paper, "fuente_paper": fuente_paper})
""")
