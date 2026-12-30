"""Texto del documento de trabajo empírico (lo importa armar_documento.py).

Todas las tablas de H2 y H9 se construyen desde los CSV de H*/resultados/, así que se actualizan solas
si se re-ejecutan los notebooks. Las de H1 se transcriben de H1/hallazgos.md (el notebook de H1 no
exporta CSV); cada número de esa tabla está en las secciones §4–§9 de analisis_datos_completo.ipynb.
Convención numérica: punto de miles y coma decimal.
"""
from __future__ import annotations

import base64
import html
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from armar_documento import md2html  # noqa: E402

AQUI = Path(__file__).resolve().parent
EMP = AQUI.parent
RAIZ = EMP.parent
FIG_PAPER = RAIZ / "proyecto_final_macro3" / "figuras"
FIG_DOC = AQUI / "figuras"
PANELES = EMP / "datos" / "paneles"
R2 = EMP / "H2" / "resultados"
R9 = EMP / "H9" / "resultados"

INK, MUTED, GRID, SOMBRA = "#1B2233", "#5A6B8C", "#D9DEE7", "#EEF1F6"
AZUL, ROJO = "#2F5FA7", "#B3261E"
NOMBRES_REG = {"convertibilidad": "Convertibilidad", "post_default": "Post-default", "cepo_i": "Cepo I",
               "flotacion": "Liberación cambiaria", "cepo_ii": "Cepo II", "bandas": "Bandas"}

INTRO_NOTEBOOKS = {
    "H1": "El log de trabajo completo de H1, con todos los callejones sin salida a la vista: la escala mal "
          "elegida, la regresión espuria, el resultado agrupado que desaparece al partir por régimen y el "
          "confusor cambiario. Las conclusiones están resumidas en la sección 4 del documento.",
    "H2": "Los dos notebooks de H2: la primera especificación con el stock de deuda (v1, con su búsqueda de "
          "confusores) y la segunda, con la tasa real ex ante como shock, el crédito como dependiente, los "
          "deflactores y las proyecciones locales por horizonte. Resumen en la sección 5 del documento.",
    "H9": "Los dos notebooks de H9: el estudio de eventos agregado (motivación) y el diseño banco por banco con "
          "los balances mensuales de cada entidad. Resumen en la sección 6 del documento.",
}


# =========================================================================================== utilidades
def ar(x, d=1, signo=False) -> str:
    """Número con convención argentina (punto de miles, coma decimal)."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    s = f"{x:+,.{d}f}" if signo else f"{x:,.{d}f}"
    s = s.replace(",", "@").replace(".", ",").replace("@", ".")
    return s.replace("-", "−")


def pval(p) -> str:
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return "–"
    return "<0,001" if p < 0.001 else ar(p, 3)


def estrellas(p) -> str:
    return "" if p is None or np.isnan(p) else ("^{***}" if p < 0.01 else "^{**}" if p < 0.05 else "^{*}" if p < 0.1 else "")


def celda(x) -> str:
    x = str(x)
    if x.startswith("$") and x.endswith("$") and len(x) > 1:
        return x[1:-1]
    negrita = x.startswith("**") and x.endswith("**")
    x = x.strip("*") if negrita else x
    for a, b in [("\\", r"\backslash "), ("{", r"\{"), ("}", r"\}"), ("_", r"\_"), ("%", r"\%"),
                 ("&", r"\&"), ("#", r"\#"), ("^", r"\hat{}")]:
        x = x.replace(a, b)
    return (r"\textbf{" if negrita else r"\text{") + x + "}"


def tabla_tex(cab, filas, alin=None, sep_filas=()) -> str:
    alin = alin or "l" + "r" * (len(cab) - 1)
    head = " & ".join(celda(f"**{c}**") if not str(c).startswith("$") else celda(c) for c in cab)
    lineas = []
    for i, f in enumerate(filas):
        lineas.append(" & ".join(celda(v) for v in f) + r" \\" + (r" \hline" if i in sep_filas else ""))
    return (r"$$\begin{array}{" + alin + r"} \hline " + head + r" \\ \hline" + "\n" + "\n".join(lineas)
            + r" \hline \end{array}$$")


class Doc:
    def __init__(self, pref="d"):
        self.partes, self.toc, self.pref = [], [], pref

    def sec(self, titulo):
        slug = f"{self.pref}{len(self.toc)}"
        self.toc.append(("1", slug, titulo))
        self.partes.append(f'<h2 class="sec" id="{slug}">{html.escape(titulo)}</h2>')

    def sub(self, titulo):
        slug = f"{self.pref}{len(self.toc)}"
        self.toc.append(("2", slug, titulo))
        self.partes.append(f'<h3 class="sub" id="{slug}">{html.escape(titulo)}</h3>')

    def p(self, md):
        self.partes.append(f'<div class="doc">{md2html(md)}</div>')

    def caja(self, tipo, titulo, md):
        self.partes.append(f'<div class="{tipo}"><h4>{html.escape(titulo)}</h4>{md2html(md)}</div>')

    def lectura(self, como, que):
        self.partes.append('<div class="lectura">'
                           + md2html('<span class="lbl">Cómo leer</span> ' + como)
                           + md2html('<span class="lbl">Qué muestra</span> ' + que) + '</div>')

    def tabla(self, titulo, cab, filas, nota="", alin=None, sep_filas=()):
        self.partes.append(f'<p class="tabla-tit">{md2html(titulo)[3:-5]}</p>'
                           f'<div class="tabla">{html.escape(tabla_tex(cab, filas, alin, sep_filas), quote=False)}</div>'
                           + (f'<div class="tabla-nota">{md2html(nota)}</div>' if nota else ""))

    def fig(self, ruta: Path, pie: str):
        b64 = base64.b64encode(ruta.read_bytes()).decode()
        self.partes.append(f'<figure><img src="data:image/png;base64,{b64}" alt="{html.escape(re.sub("<.*?>|[*`]", "", pie))}" '
                           f'loading="lazy"><figcaption>{md2html(pie)[3:-5]}</figcaption></figure>')

    def html(self):
        return "".join(self.partes), self.toc


# =========================================================================================== datos
def tasa_real_trimestral():
    pm = pd.read_csv(PANELES / "panel_mensual.csv", parse_dates=["fecha"], index_col="fecha")
    pt = pd.read_csv(PANELES / "panel_trimestral.csv", parse_dates=["fecha"], index_col="fecha")
    tea = (1 + pm["badlar_bancos_privados_tna"] / 100 * 30 / 365) ** (365 / 30) - 1
    r = ((1 + tea) / (1 + pm["rem_ipc_mediana_12m"] / 100) - 1) * 100
    g = r.resample("QE")
    pt["r"] = g.mean().where(g.count() == 3).reindex(pt.index)
    fb = "fbkf_trimestral_real_ipc_empalmado"
    d = pt.assign(r_l=pt["r"].shift(1), fb_l=pt[fb].shift(1))
    d = d[d["regimen"] != "convertibilidad"].dropna(subset=[fb, "fb_l", "r_l", "emae_desestacionalizado", "itcrm"])
    return d["r_l"].std(), d["r_l"].mean(), len(d)


def figura_h1() -> Path:
    """ℓ_t, BADLAR y EMBI con los regímenes sombreados, en la estética común."""
    pm = pd.read_csv(PANELES / "panel_mensual.csv", parse_dates=["fecha"], index_col="fecha").loc["2003":]
    reg = pm["regimen"]
    bloques = (reg.to_frame("r").assign(g=lambda d: (d["r"] != d["r"].shift()).cumsum()).reset_index()
               .groupby("g").agg(r=("r", "first"), ini=("fecha", "min"), fin=("fecha", "max")))
    series = [("(a) Deuda remunerada del BCRA, real per cápita (índice 2016 = 100)",
               pm["ell_t_bcra_real_ipc_empalmado"] / pm.loc["2016", "ell_t_bcra_real_ipc_empalmado"].mean() * 100, ROJO),
              ("(b) BADLAR bancos privados (TNA, %)", pm["badlar_bancos_privados_tna"], AZUL),
              ("(c) Riesgo país EMBI (puntos básicos)", pm["riesgo_pais_embi"], INK)]
    plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                         "xtick.color": MUTED, "ytick.color": MUTED})
    fig, axes = plt.subplots(3, 1, figsize=(6.5, 6.4), sharex=True)
    for k, (ax, (tit, s, color)) in enumerate(zip(axes, series)):
        for i, b in enumerate(bloques.itertuples()):
            if i % 2 == 1:
                ax.axvspan(b.ini, b.fin, color=SOMBRA, lw=0, zorder=0)
            if k == 0:
                ax.text(b.ini + (b.fin - b.ini) / 2, 1.0, NOMBRES_REG[b.r], transform=ax.get_xaxis_transform(),
                        ha="center", va="top", fontsize=7.5, color=MUTED)
        ax.plot(s.index, s, color=color, lw=1.4)
        ax.set_title(tit, loc="left", fontsize=9, color=INK)
        ax.grid(axis="y", color=GRID, lw=0.5)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    axes[0].set_ylim(0, axes[0].get_ylim()[1] * 1.12)
    axes[-1].xaxis.set_major_locator(mdates.YearLocator(2))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.tight_layout()
    FIG_DOC.mkdir(exist_ok=True)
    ruta = FIG_DOC / "fig_h1_series.png"
    fig.savefig(ruta, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return ruta


# =========================================================================================== documento
def documento():
    D = Doc("d")
    sd_r, media_r, n_r = tasa_real_trimestral()

    # ---------------------------------------------------------------- resumen
    D.sec("Resumen")
    f2 = pd.read_csv(R2 / "h2_fbkf_deflactores.csv")
    base_indec = f2[(f2["deflactor"] == "Deflactor FBKF (INDEC)") & (f2["shock"] == "r_real_exante")].set_index("muestra")
    efecto_ag = base_indec.loc["Agrupada", "efecto_%media"]
    did = pd.read_csv(R9 / "h9_bancos_did_tramos.csv")
    did_w = did[did["ponderación"] == "activo"].set_index("dependiente")
    cred_pp = did_w.loc["crédito privado (pp del activo nov-23)"]
    deuda_pp = did_w.loc["deuda pública total (pp del activo nov-23)"]
    D.p(f"""
El capítulo teórico extiende la "aritmética monetarista desagradable" de Sargent y Wallace (1981) con dos
canales: la tasa de interés sube con el stock de deuda ($r_t=\\bar r+\\phi\\,b_{{t-1}}$) y el déficit sube con la
tasa, porque la tasa deprime la actividad y la recaudación ($d_t=\\bar d+\\gamma\\,r_t$). Con esos dos canales la
deuda sigue una ecuación en diferencias cuadrática y aparece un techo de deuda sostenible $b^*_{{\\max}}$ que se
achica cuanto más se esteriliza la emisión con deuda remunerada: la *trampa de la esterilización*. Este
documento reúne lo que dicen los datos argentinos sobre esos dos eslabones y sobre su versión simétrica, el
desarme de la deuda remunerada del BCRA entre diciembre de 2023 y julio de 2025.

Tres resultados:

1. **H1 (deuda → tasa, el parámetro $\\phi$): sin evidencia robusta.** El efecto positivo del stock de LELIQ y
   pases sobre la BADLAR aparece solo al agrupar regímenes; dentro de cada régimen desaparece, y donde reaparece
   (riesgo país en Cepo II + Bandas) no sobrevive a la definición correcta del shock en las proyecciones locales.
   Lo que se veía como $\\phi>0$ era, sobre todo, la respuesta conjunta de deuda y tasa a la presión cambiaria.
2. **H2 (tasa → inversión, el primer paso de $\\gamma$): confirmado por el canal de precio.** Un desvío estándar más
   de tasa real ex ante ({ar(sd_r, 1)} puntos porcentuales) se asocia a una inversión real (FBKF con su propio
   deflactor) {ar(efecto_ag, 1)} % por debajo de su media. El resultado es robusto a confusores, deflactores,
   *outliers* y, antes de 2019, también a las proyecciones locales con el shock en diferencias. El stock de
   deuda, en cambio, no tiene un efecto propio robusto: su signo "equivocado" en la primera versión venía del
   deflactor.
3. **H9 (desarme → crédito, el canal de cantidad): no aparece banco por banco.** Los bancos más expuestos a LELIQ y
   pases en noviembre de 2023 perdieron {ar(-deuda_pp['_coef jul-25..fin'], 1)} puntos de su activo en deuda
   pública (por un desvío de exposición), pero no prestaron más que el resto
   ({ar(cred_pp['_coef jul-25..fin'], 1, True)} puntos, no significativo). La expansión del crédito de 2024–2026 fue
   común a todos los bancos.

La lectura conjunta para el modelo: el desplazamiento opera por el **precio** (la tasa real), que es justamente el
canal $r\\to y$ de la ecuación de movimiento, y no por la cantidad de balance bancario que ocupa la deuda. La parte
que falta para cerrar el mecanismo es el paso actividad → recaudación, y la que no se pudo identificar es la
pendiente $\\phi$ de la tasa respecto de la deuda.
""")

    # ---------------------------------------------------------------- 1. modelo
    D.sec("1. El modelo y las hipótesis")
    D.p(r"""
La economía es la de generaciones superpuestas de Sargent y Wallace con dos agregados. La tasa de interés
incluye una prima que crece con la deuda per cápita del período anterior, porque el ahorro privado que absorbe
los bonos crece como mucho a la tasa de crecimiento de la población $n$; y el déficit primario depende de la tasa,
porque una tasa más alta encarece el capital, deprime la actividad $y=y(r)$ con $dy/dr<0$ y achica la recaudación:

$$r_t=\bar r+\phi\,b_{t-1},\qquad d_t=\bar d+\gamma\,r_t .$$

Si el déficit se financia íntegramente con deuda, la ley de movimiento de la deuda per cápita es una parábola
convexa:

$$b_t=\underbrace{\frac{\phi}{1+n}}_{A}\,b_{t-1}^2+\Big(\underbrace{\frac{1+\bar r}{1+n}+\gamma\phi}_{B}\Big)\,b_{t-1}+\underbrace{(\bar d+\gamma\bar r)}_{C}.$$

Con $\phi=\gamma=0$ se recupera la ley lineal de S&W. Cuando $(1-B)^2>4AC$ hay dos estados estacionarios: uno
estable, $b^*_{\min}$, y un umbral de no retorno, $b^*_{\max}$. Por encima de $b^*_{\max}$ la espiral
deuda → tasa → recesión → déficit → deuda es explosiva. Si una fracción $z$ del déficit se esteriliza con deuda en
lugar de emisión, el techo pasa a depender de $z$ y la proposición central del capítulo es

$$\frac{\partial\, b^*_{\max}(z)}{\partial z}<0 ,$$

siempre que $b^*_{\max}>0$ y el déficit base $\bar d+\gamma\bar r$ sea positivo. Es la **trampa de la esterilización**: esterilizar más para contener la inflación hoy acerca la crisis de deuda.
""")
    D.caja("teoria", "Qué tiene que aportar la parte empírica", r"""
- **El signo y el tamaño de $\phi$** (H1): sin $\phi>0$ no hay ecuación cuadrática ni techo $b^*_{\max}$.
- **El signo y el tamaño de $\gamma$** (H2): el eslabón tasa → actividad → déficit. Acá se testea su primer paso,
  tasa → inversión y crédito.
- **La estabilidad de los parámetros por régimen** (H4): la condición $\gamma\phi<1$ y los umbrales pueden cambiar
  entre regímenes cambiarios y monetarios.
- **La simetría** (H9): si acumular deuda remunerada desplaza crédito, desarmarla debería devolverlo.
""")
    filas_h = [
        ["H1", "Deuda remunerada → tasa", "$\\phi>0$", "**no robusto**"],
        ["H2", "Tasa → inversión y crédito", "$\\gamma>0$", "**sí, por precio**"],
        ["H3", "Esterilización → espacio fiscal", "$\\partial b^*_{\\max}/\\partial z<0$", "pendiente"],
        ["H4", "Parámetros por régimen", "$\\gamma\\phi\\lessgtr 1$", "pendiente"],
        ["H5", "Deuda del Tesoro contamina la tasa del BCRA", "término cruzado", "pendiente"],
        ["H6", "Convexidad cerca del límite", "no linealidad", "abierta"],
        ["H7", "Esterilización → inflación", "$\\pi^*(z)$", "pendiente"],
        ["H8", "Estanflación (sistema)", "SVAR", "pendiente"],
        ["H9", "Desarme → crédito (simetría)", "reverso de H2", "**no a nivel banco**"],
    ]
    D.tabla("Tabla 1. Hipótesis del plan empírico y estado", ["Hipótesis", "Mecanismo", "Predicción", "Estado"],
            filas_h, alin="llll", nota="El plan completo está en `empirico/plan_empirico.md`. Este documento cubre H1, H2 y H9.")
    D.lectura(r"""Cada fila es una hipótesis del plan empírico. La columna *Predicción* dice qué parámetro o
relación del modelo pone a prueba; *Estado* resume el resultado a la fecha de este documento.""",
              r"""De las nueve hipótesis, tres tienen resultados: H1 (sin evidencia robusta), H2 (confirmada por
el canal de precio) y H9 (sin efecto a nivel banco). El resto depende de esas tres (H4, H8), de datos que todavía
faltan (H3, H7 necesitan el denominador de $z_t$) o de una extensión teórica (H6).""")

    # ---------------------------------------------------------------- 2. datos
    D.sec("2. Datos")
    D.p(r"""
Todo sale de tres paneles armonizados (diario, mensual y trimestral, 1996–2026) que se construyen desde las
fuentes originales con el pipeline de `empirico/datos/`: la API de estadísticas del BCRA (base monetaria, LELIQ,
NOTALIQ, pases, BADLAR, préstamos, depósitos, REM), INDEC (FBKF, EMAE, IPC, población), Hacienda (resultado
primario, deuda del Tesoro), el BCRA en Excel (ITCRM, precios de materias primas), FRED (tasa de la Fed y VIX) y
el riesgo país EMBI. Un script de validación vuelve a consultar cada fuente y compara (255 chequeos).

Para H9 se agregó un **panel banco × mes** (enero de 2021 a agosto de 2026, 81 entidades) con el balance de
saldos de cada entidad financiera que publica el BCRA en sus datos abiertos: LELIQ, NOTALIQ, pases con el BCRA,
LEFI, títulos públicos, préstamos por línea y depósitos por tipo.

**Variables clave.**

- $\ell_t$: deuda remunerada del BCRA (LELIQ + NOTALIQ + pases pasivos), real y per cápita. Es la $b_t$ del modelo
  para el caso del Banco Central.
- $r_t$: la BADLAR de bancos privados (depósitos a plazo de 30 a 35 días). La **tasa real ex ante** es
  $(1+\text{TEA}^{BADLAR})/(1+\pi^{e}_{12m})-1$, con las expectativas a 12 meses del REM.
- Tres deflactores en paralelo (IPC oficial, IPC empalmado con el IPC de Mendoza para 2007–2015, CER), y para la
  inversión el deflactor implícito de la FBKF de Cuentas Nacionales.
- `regimen`: régimen cambiario y monetario de cada fecha, que define las sub-muestras.
""")
    pm = pd.read_csv(PANELES / "panel_mensual.csv", parse_dates=["fecha"], index_col="fecha")
    r = pm["regimen"]
    g = (r != r.shift()).cumsum()
    filas_r = []
    for _, d in pm.groupby(g):
        filas_r.append([NOMBRES_REG[d["regimen"].iloc[0]], f"{d.index.min():%m-%Y}", f"{d.index.max():%m-%Y}"])
    filas_r[-1][2] = "vigente"
    D.tabla("Tabla 2. Regímenes cambiarios y monetarios", ["Régimen", "Desde", "Hasta"], filas_r, alin="lrr",
            nota="Las sub-muestras usadas en todo el documento son **A** = Post-default + Cepo I + Liberación cambiaria "
                 "(2002–2019) y **B** = Cepo II + Bandas (tasa administrada y represión financiera, 2019–2026). "
                 "La convertibilidad se excluye: la deuda remunerada del BCRA casi no existía como instrumento.")
    D.lectura(r"""Cada fila es un tramo continuo de la columna `regimen` del panel mensual, con su primer y
último mes.""",
              r"""Los regímenes no son intercambiables para estimar: en Post-default y en la liberación cambiaria las tasas eran
más de mercado, y en Cepo I, Cepo II y Bandas convivieron controles cambiarios con tasas fijadas por el BCRA. Por eso
cada resultado se reporta agrupado y en las dos sub-muestras A y B: la lección central de H1 es que un resultado
agrupado puede ser solo la diferencia de nivel entre regímenes.""")
    D.fig(FIG_PAPER / "fig1_motivacion.png",
          "**Figura 1.** Deuda remunerada del BCRA como porcentaje del crédito al sector privado, y crédito real per "
          "cápita. La acumulación de 2020–2023 coincide con la caída del crédito y el desarme de 2024 con su "
          "recuperación; la de 2016–2017 convivió con un crédito en alza.")
    D.lectura(r"""El panel (a) mide el stock de LELIQ, NOTALIQ y pases del BCRA como porcentaje del crédito al
sector privado: cuántos pesos le debía el BCRA a los bancos por cada peso que los bancos le prestaban al sector
privado. El panel (b) es el crédito real per cápita con base 100 en 2004-T1. El sombreado alterna regímenes.""",
              r"""La deuda remunerada pasó de unos 35 % del crédito en 2004 a más de 125 % en 2023: el BCRA le
debía a los bancos más de lo que estos le prestaban a las empresas y familias. La acumulación de 2020–2023 coincide
con la caída del crédito real y el desarme de 2024 con su recuperación; la de 2016–2017, en cambio, convivió con un
crédito en alza. Esa correlación parcial es la que motiva H2 y H9; las secciones 5 y 6 muestran cuánto de ella
sobrevive a una estrategia de identificación.""")
    D.caja("hallazgo", "Huecos de datos que condicionan los resultados", r"""
- **Expectativas de inflación (REM): no hay dato entre septiembre de 2012 y mayo de 2016.** En ese tramo no
  existe tasa real ex ante y no se rellena: las muestras que la usan pierden casi todo el Cepo I.
- **PIB trimestral clásico congelado en 2024-T4.** El EMAE es el sustituto mensual vivo; la FBKF también termina
  en 2024-T4, así que H2 sobre inversión no cubre el desarme.
- **Deuda del Tesoro: hueco entre junio de 2010 y septiembre de 2012**, y el denominador de $z_t$ (necesidad de
  financiamiento total) sigue sin fuente. Eso bloquea H3 y H7 en su versión completa.
""")

    # ---------------------------------------------------------------- 3. estrategia
    D.sec("3. Estrategia econométrica común")
    D.p(r"""
Los tres eslabones se estiman por separado con proyecciones locales (Jordà, 2005), un estimador por horizonte que
no impone la dinámica de un VAR:

$$Y_{t+h}=\alpha_h+\beta_h\,s_{t-1}+\rho_h\,Y_{t-1}+X_{t}'\theta_h+\varepsilon_{t+h},\qquad h=0,1,\dots,H .$$

Las reglas que se fueron aprendiendo en H1 y se aplicaron desde el principio en H2 y H9:

1. **Regresores estandarizados.** Un stock real per cápita (del orden de $10^{-10}$) y una tasa (decenas) en la
   misma regresión generan un número de condición de $10^{13}$. Los coeficientes se leen como el efecto de un
   desvío estándar del shock.
2. **Un rezago de la dependiente** como control, y Durbin-Watson a la vista.
3. **Errores Newey-West** (4 rezagos trimestrales, 6 mensuales, 7 diarios) en todo, porque las series son muy
   persistentes. Por separado, **RLM** (Huber) para la influencia de *outliers*: responden preguntas distintas.
4. **Partir por régimen antes de creer un resultado agrupado.** Un coeficiente agrupado puede ser solo la
   diferencia de nivel entre regímenes.
5. **Shock en primeras diferencias** en el loop de horizontes. Con el shock en nivel y un regresor persistente,
   el coeficiente crece con $h$ por persistencia compartida y parece una respuesta que se amplifica.
6. **Cuidado con los "malos controles"**: no controlar por otra medida candidata de la misma variable (el EMBI
   cuando la dependiente es la BADLAR) ni por un eslabón del propio canal.
7. **Mirar la cobertura de fechas de cada control nuevo.** El dólar CCL existe desde 2017 y el informal desde
   2002: usar el primero recortaba la muestra sin aviso.
""")

    # ---------------------------------------------------------------- 4. H1
    D.sec("4. H1: deuda remunerada y tasa de interés")
    D.p(r"""
**Pregunta.** ¿Un stock mayor de deuda remunerada del BCRA predice una tasa más alta, como pide
$r_t=\bar r+\phi\,b_{t-1}$? Se probaron tres medidas de la tasa (BADLAR, tasa de pases y riesgo país EMBI), en
frecuencia diaria y mensual, con el stock en nivel y en diferencias, y con controles por la tasa de la Fed, los
términos de intercambio y la brecha cambiaria.
""")
    D.fig(figura_h1(), "**Figura 2.** Deuda remunerada del BCRA, BADLAR y riesgo país, 2003–2026. Las tres series "
                       "cambian de nivel juntas entre regímenes: ese comovimiento entre regímenes es el que produce "
                       "el $\\phi$ \"significativo\" de la muestra agrupada.")
    D.lectura(r"""Tres series mensuales desde 2003 con los regímenes sombreados: la deuda remunerada real per
cápita como índice (promedio 2016 = 100), la BADLAR nominal y el riesgo país.""",
              r"""Las tres series cambian de nivel entre regímenes y tienen sus picos en los mismos episodios de
estrés (2018–2019 y 2022–2023). Si se las regresa una contra otra en toda la muestra, esos saltos comunes aparecen
como una relación fuerte entre deuda y tasa. Dentro de un régimen, en cambio, la deuda se mueve poco día a día y
la tasa reacciona sobre todo a la política monetaria y a la presión cambiaria: esa es la variación que queda para
identificar $\phi$, y no alcanza.""")
    filas_h1 = [
        ["Stock en nivel, diaria", "BADLAR", "agrupada", "5.511", "$0{,}059^{***}$", "<0,001"],
        ["", "", "A (2002–2019)", "3.849", "–", "0,38"],
        ["", "", "B (2019–2026)", "1.662", "–", "0,26"],
        ["Stock en diferencias, diaria", "BADLAR", "agrupada", "–", "$-0{,}023^{*}$", "0,065"],
        ["", "", "A", "–", "$-0{,}008$", "0,29"],
        ["", "", "B", "–", "$-0{,}045$", "0,24"],
        ["Stock en nivel, mensual", "BADLAR", "agrupada", "–", "$1{,}20^{***}$", "<0,001"],
        ["", "", "A / B", "–", "–", "0,31 / 0,13"],
        ["Sin EMBI como control", "BADLAR", "B", "–", "$0{,}19^{**}$", "0,021"],
        ["  + brecha CCL rezagada", "BADLAR", "B", "1.108", "–", "0,19"],
        ["Con brecha informal (cobertura 2002+)", "EMBI", "B", "1.606", "$+$", "0,026–0,039 (NW)"],
        ["Proyección local, shock en nivel", "EMBI", "B", "–", "8,25 (h=1) a 154 (h=20)", "<0,01 en todo h"],
        ["Proyección local, shock en Δ", "EMBI", "B", "–", "sin patrón", "0,05–0,57"],
        ["Con brecha informal", "pases 1 día", "agrupada", "–", "$0{,}059^{**}$", "0,022 (NW)"],
        ["", "", "A / B (hasta 2024)", "–", "–", "0,68 / 0,37 (NW)"],
    ]
    D.tabla("Tabla 3. H1: efecto del stock de deuda remunerada sobre la tasa (coeficiente estandarizado)",
            ["Especificación", "Dependiente", "Muestra", "n", "Coef.", "p"], filas_h1, alin="lllrrr",
            sep_filas=(2, 5, 7, 10, 12),
            nota="Panel diario salvo indicación. Controles: un rezago de la dependiente, tasa de la Fed, términos de "
                 "intercambio y (según la fila) EMBI y brecha cambiaria. A = Post-default + Cepo I + Liberación cambiaria; "
                 "B = Cepo II + Bandas. La serie del CCL no tiene datos en 2025 (de ahí n = 1.108). Fuente: `H1/analisis_datos_completo.ipynb`, §3–§8 (números de "
                 "`H1/hallazgos.md`). $^{***}$ p<0,01; $^{**}$ p<0,05; $^{*}$ p<0,1.")
    D.lectura(r"""Cada fila es una especificación probada en H1, con la dependiente, la muestra y el coeficiente
estandarizado del stock de deuda remunerada (cuánto sube la tasa por un desvío más de deuda). Las líneas horizontales
separan grupos de pruebas, en el orden en que se hicieron.""",
              r"""El único resultado fuerte es el de la primera fila, y se cae en las dos filas siguientes al partir
por régimen. Con el shock en diferencias el signo es negativo. Las filas de Cepo II + Bandas muestran el recorrido
del confusor cambiario: el efecto aparece al sacar el EMBI, desaparece al controlar por la brecha, reaparece con el
riesgo país como dependiente y finalmente no sobrevive a la proyección local en diferencias.""")
    D.caja("hallazgo", "Resultado de H1", r"""
**No hay evidencia robusta de $\phi>0$.** El coeficiente positivo y muy significativo de la muestra agrupada
desaparece dentro de cada régimen: era la diferencia de nivel entre regímenes. Con el shock en diferencias no hay
nada, ni siquiera el signo. En Cepo II + Bandas la deuda parecía mover la BADLAR una vez que se sacaba el EMBI de
los controles, pero ese efecto desaparece al controlar por la brecha cambiaria: cuando sube la presión cambiaria,
el BCRA acumula pasivos remunerados **y** convalida tasas más altas a la vez (correlación 0,80 entre deuda y
brecha). El candidato más firme, el riesgo país en Cepo II + Bandas, sobrevive a Newey-West y a RLM en $h=1$, pero
con el shock en diferencias ningún horizonte es significativo: es persistencia compartida, no causalidad.
""")
    D.caja("teoria", "Qué implica para el modelo", r"""
En el modelo $r_t$ es una tasa de mercado que se mueve con la deuda. En la Argentina la BADLAR y la tasa de pases
fueron, buena parte del período, **tasas administradas**: el BCRA fija lo que paga por $\ell_t$. Así, el $\phi$ que se
puede estimar con datos diarios o mensuales mezcla la regla de política con la prima de riesgo, y ambas reaccionan
al mismo shock cambiario. Que no aparezca $\phi>0$ en las tasas domésticas no refuta la prima de riesgo soberana,
pero sí impide calibrar $b^*_{\max}$ con un $\hat\phi$ argentino: la calibración tendrá que usar un rango de la
literatura (Schmitt-Grohé y Uribe, 2003) o un modelo de umbral (Hansen) sobre la muestra completa, que es la vía
que queda abierta, junto con la convexidad de H6.
""")

    # ---------------------------------------------------------------- 5. H2
    D.sec("5. H2: tasa de interés, inversión y crédito")
    D.p(r"""
**Pregunta.** ¿La tasa deprime la inversión y el crédito, como pide el eslabón $r\to y$ de
$d_t=\bar d+\gamma\,r_t$? La primera versión (v1) usaba como shock el stock de deuda remunerada y daba el signo
contrario al esperado: más deuda, más inversión. La segunda versión separa el **precio** (tasa real ex ante) de la
**cantidad** (stock de deuda), usa errores Newey-West en todo, agrega el crédito como dependiente, compara cuatro
deflactores y corre el test de horizontes con el shock en diferencias.

$$\text{FBKF}_t=\alpha+\gamma_1\,s_{t-1}+\beta_1\,\text{FBKF}_{t-1}+\beta_2\,\text{EMAE}_t+\beta_3\,\text{ITCRM}_t+\varepsilon_t,$$

trimestral, 2006–2024, con todos los regresores estandarizados. El efecto se expresa en **porcentaje de la media de
la dependiente por un desvío estándar del shock**, para poder comparar inversión y crédito.
""")
    D.fig(FIG_PAPER / "fig_h2_tasa_real_exante.png",
          "**Figura 3.** Tasa real ex ante: BADLAR (TEA) deflactada por las expectativas de inflación a 12 meses del "
          "REM. El sombreado rayado es el hueco del REM (septiembre de 2012 a mayo de 2016).")
    D.lectura(r"""La línea es la tasa real ex ante mensual en % anual: lo que rinde un plazo fijo a 30 días en
BADLAR una vez descontada la inflación que espera el mercado para los próximos 12 meses. Arriba de cero, el ahorro
en pesos le gana a la inflación esperada; abajo, pierde.""",
              r"""La tasa real fue moderada y positiva hasta 2011, saltó a 25–30 % en la crisis de 2018–2019,
fue negativa en buena parte de Cepo II (represión financiera) y volvió a picos de 30 % en 2025. Esa variación entre
regímenes y dentro de cada uno es la que usa H2; el hueco del REM explica por qué la sub-muestra A tiene menos
observaciones que con el stock de deuda.""")
    t1 = pd.read_csv(R2 / "h2_fbkf_dos_shocks.csv")
    MUESTRAS = ["Agrupada", "Post-default+Cepo I+Flotación", "Cepo II+Bandas"]
    ETQ = {"Agrupada": "Agrupada", "Post-default+Cepo I+Flotación": "A (2006–2019)", "Cepo II+Bandas": "B (2019–2024)"}
    filas = []
    for shock, nom in [("ell_t_percapita", "Stock de deuda (v1)"), ("r_real_exante", "Tasa real ex ante")]:
        for m in MUESTRAS:
            x = t1[(t1["shock"] == shock) & (t1["especificacion"] == "base") & (t1["muestra"] == m)].iloc[0]
            filas.append([nom if m == "Agrupada" else "", ETQ[m], f"{int(x['n'])}",
                          f"${ar(x['efecto_%media'], 1, True).replace(',', '{,}')}{estrellas(x['p_nw'])}$",
                          f"± {ar(x['ic95_%media'], 1)}", pval(x["p_nw"]), ar(x["dw"], 2)])
    D.tabla("Tabla 4. H2: el precio contra la cantidad, FBKF real (deflactor IPC), especificación base",
            ["Shock", "Muestra", "n", "Efecto (% media)", "IC 95 %", "p (NW)", "DW"], filas, alin="llrrrrr",
            sep_filas=(2,), nota="Efecto de un desvío estándar del shock rezagado, en % de la media de la FBKF real "
            "per cápita. Errores Newey-West con 4 rezagos. $^{***}$ p<0,01; $^{**}$ p<0,05; $^{*}$ p<0,1. "
            "Fuente: `H2/resultados/h2_fbkf_dos_shocks.csv`.")
    _b = t1[(t1["especificacion"] == "base")].set_index(["shock", "muestra"])
    D.lectura(r"""Cada fila es una regresión distinta. *Efecto* es cuánto cambia la FBKF real, en % de su media,
cuando el shock del trimestre anterior sube un desvío estándar; el *IC 95 %* es su margen de error. Un efecto
negativo es lo que predice H2. *DW* (Durbin-Watson) cerca de 2 indica que no queda autocorrelación en los residuos.""",
              f"""Los dos shocks dan signos opuestos en las tres muestras. El stock de deuda tiene signo positivo
({ar(_b.loc[("ell_t_percapita", "Agrupada"), "efecto_%media"], 1, True)} % agrupado): más deuda, más inversión, al
revés de lo esperado. La tasa real ex ante tiene el signo de H2
({ar(_b.loc[("r_real_exante", "Agrupada"), "efecto_%media"], 1, True)} % agrupado y
{ar(_b.loc[("r_real_exante", "Cepo II+Bandas"), "efecto_%media"], 1, True)} % en Cepo II + Bandas), significativo
en las tres muestras. El Durbin-Watson de 1,4–1,5 muestra algo de autocorrelación residual, por eso todos los
p-valores son Newey-West.""")
    tr = t1[t1["shock"] == "r_real_exante"]
    n_neg = int(((tr["coef"] < 0) & (tr["p_nw"] < 0.05)).sum())
    D.p(f"""
**Con la tasa real el signo se da vuelta y es el que predice H2.** De las {len(tr)} combinaciones de los seis
modelos (base y cinco confusores: crédito contemporáneo y rezagado, tendencia, EMBI, VIX + tasa de la Fed) y las
tres muestras, {n_neg} dan un efecto negativo y significativo al 5 % con Newey-West. El resultado también se
sostiene en la misma muestra que el stock, con los dos shocks juntos (correlación entre ellos: −0,24, son canales
distintos), sin 2020 y con RLM.
""")
    D.fig(FIG_PAPER / "fig_h2_coeficientes.png",
          "**Figura 4.** Efecto de un desvío del shock, especificación base, con IC 95 % Newey-West. Azul: stock de "
          "deuda remunerada; rojo: tasa real ex ante. (a) Inversión, (b) crédito al sector privado.")
    D.lectura(r"""Cada punto es un coeficiente de la especificación base y la línea horizontal su IC 95 %; si la
línea cruza el cero vertical, el efecto no es significativo. Azul (círculo) es el stock de deuda; rojo (cuadrado),
la tasa real ex ante. Las filas son las tres muestras.""",
              r"""En inversión (panel a) los rojos están todos a la izquierda del cero y los azules a la derecha:
la tasa deprime la inversión y el stock no. En crédito (panel b) el patrón cambia por régimen: antes de 2019 el rojo
es negativo (actúa el precio), y en Cepo II + Bandas es el azul el que pasa a ser negativo (actúa la cantidad). En
la muestra agrupada del crédito ningún efecto es distinto de cero, porque los dos regímenes se compensan.""")
    D.sub("5.1 El deflactor de la inversión")
    filas = []
    for defl in ["IPC empalmado", "IPC oficial", "CER", "Deflactor FBKF (INDEC)"]:
        fila = [f"**{defl}**" if "INDEC" in defl else defl]
        for shock in ["r_real_exante", "ell_t_pc"]:
            for m in MUESTRAS:
                x = f2[(f2["deflactor"] == defl) & (f2["shock"] == shock) & (f2["muestra"] == m)].iloc[0]
                fila.append(f"${ar(x['efecto_%media'], 1, True).replace(',', '{,}')}{estrellas(x['p_nw'])}$")
        filas.append(fila)
    D.tabla("Tabla 5. El mismo modelo con cuatro deflactores de la FBKF (efecto en % de la media)",
            ["Deflactor", "Tasa: agr.", "Tasa: A", "Tasa: B", "Stock: agr.", "Stock: A", "Stock: B"], filas,
            alin="l|rrr|rrr", nota="Stock = deuda remunerada real per cápita, ya corregida la doble división por "
            "población de v1 (no cambia nada: correlación 0,998). Fuente: `H2/resultados/h2_fbkf_deflactores.csv`.")
    D.lectura(r"""Las filas cambian solo la forma de pasar la FBKF nominal a real; todo lo demás es la
especificación base. Las tres columnas de la izquierda son el efecto de la tasa real y las tres de la derecha el del
stock de deuda, en las tres muestras. Las estrellas marcan la significatividad.""",
              r"""Las columnas de la tasa son negativas y significativas con los cuatro deflactores: el resultado
de H2 no depende de cómo se mida la inversión real. Las columnas del stock cambian: positivas con los deflactores de
consumo y casi nulas con el deflactor de la FBKF, salvo en B. La fila en negrita es la medida correcta de inversión
real, y con ella el "signo equivocado" del stock desaparece.""")
    D.p(r"""
Las tres series deflactadas por precios al consumidor correlacionan apenas 0,15–0,23 con la FBKF real de Cuentas
Nacionales: miden inversión nominal en unidades de consumo y mezclan la cantidad invertida con el precio relativo
de los bienes de capital, que depende mucho del tipo de cambio. **Con el deflactor propio de la FBKF, el signo
positivo del stock desaparece** (salvo en Cepo II + Bandas) **y el de la tasa se vuelve más nítido** en las tres
muestras. El rompecabezas de v1 era, sobre todo, un problema de medición.
""")
    D.sub("5.2 El test de horizontes")
    lp = pd.read_csv(R2 / "h2_proyecciones_locales.csv")
    filas = []
    for dep in ["FBKF (deflactor INDEC)", "FBKF (IPC empalmado)", "Crédito privado"]:
        for shock, nom in [("r_real_exante", "Δ tasa real"), ("ell_t_pc", "Δ stock")]:
            if dep.startswith("FBKF (IPC") and shock == "ell_t_pc":
                continue
            fila = [dep, nom]
            for m in MUESTRAS:
                x = lp[(lp["dependiente"] == dep) & (lp["shock"] == shock) & (lp["shock_def"] == "Δ") & (lp["muestra"] == m)]
                sig = x[x["p_nw"] < 0.05]
                if len(sig) == 0:
                    fila.append("ninguno")
                else:
                    sg = "−" if (sig["efecto_%media"] < 0).all() else "+" if (sig["efecto_%media"] > 0).all() else "±"
                    hs = sig["h"].tolist()
                    fila.append(f"{sg} en h = {','.join(map(str, hs))}" if len(hs) <= 4 else
                                f"{sg} en {len(hs)} de 9 (h = {hs[0]}…{hs[-1]})")
            filas.append(fila)
    D.tabla("Tabla 6. Proyecciones locales $h=0\\ldots8$, shock en primeras diferencias: horizontes con p<0,05",
            ["Dependiente", "Shock", "Agrupada", "A", "B"], filas, alin="lllll",
            nota="$Y_{t+h}$ sobre $\\Delta s_{t-1}$, $\\Delta s_{t-2}$, $Y_{t-1}$, EMAE$_{t-1}$ e ITCRM$_{t-1}$; Newey-West "
                 "con $\\max(4,h+1)$ rezagos. En B la FBKF termina en 2024-T4, así que n cae de 22 a 14. "
                 "Fuente: `H2/resultados/h2_proyecciones_locales.csv`.")
    D.lectura(r"""Cada celda lista los horizontes $h$ (trimestres después del shock, de 0 a 8) en los que el
efecto es significativo al 5 %, con su signo. "Ninguno" quiere decir que la respuesta no se distingue de cero en
ningún horizonte. El shock está en diferencias, que es la definición que no produce respuestas espurias.""",
              r"""La FBKF real (deflactor INDEC) responde negativamente a la tasa en casi todos los horizontes
antes de 2019, y en la muestra agrupada lo hace la FBKF deflactada por IPC desde $h=3$. En B no hay respuesta
significativa: con 14 a 22 trimestres falta potencia. La fila del crédito ante el stock muestra el contraste entre
regímenes (positivo en A, negativo en B), que la tabla 7 y la sección 6 terminan de explicar.""")
    D.fig(FIG_PAPER / "fig_h2_proyecciones_locales.png",
          "**Figura 5.** Respuestas por horizonte a un desvío del shock en diferencias. (a) FBKF real ante la tasa real "
          "ex ante; (b) crédito ante la deuda remunerada. Marcadores: p<0,05.")
    D.lectura(r"""El eje horizontal es el horizonte en trimestres después del shock y el vertical el efecto de
un desvío del shock, en % de la media de la dependiente. La banda es el IC 95 % y los marcadores señalan los
horizontes significativos. Azul: sub-muestra A; rojo: sub-muestra B.""",
              r"""En el panel (a), la inversión de la sub-muestra A cae entre 2 % y 9 % y se mantiene abajo seis
trimestres; la línea roja de B oscila alrededor de cero con una banda muy ancha. En el panel (b), el crédito de B cae
de forma sostenida ante un aumento de la deuda remunerada, hasta −18 % de la media al año. Como muestra la nota al
pie y la sección 6, ese efecto rojo depende por completo del episodio 2024–2026.""")
    cr = pd.read_csv(R2 / "h2_credito_dos_shocks.csv")
    cr = cr[(cr["especificacion"] == "base") & (cr["ventana"] == "hasta 2026-Q2")]
    filas = []
    for shock, nom in [("ell_t_percapita", "Stock de deuda"), ("r_real_exante", "Tasa real ex ante")]:
        fila = [nom]
        for m in MUESTRAS:
            x = cr[(cr["shock"] == shock) & (cr["muestra"] == m)].iloc[0]
            fila.append(f"${ar(x['efecto_%media'], 1, True).replace(',', '{,}')}{estrellas(x['p_nw'])}$")
        filas.append(fila)
    D.tabla("Tabla 7. Crédito al sector privado real como dependiente (efecto en % de la media, hasta 2026-T2)",
            ["Shock", "Agrupada", "A", "B"], filas, alin="lrrr",
            nota="Misma especificación que la tabla 4 con el crédito real per cápita. Fuente: "
                 "`H2/resultados/h2_credito_dos_shocks.csv`.")
    D.lectura(r"""Igual que la tabla 4, pero con el crédito real al sector privado como dependiente y la muestra
extendida hasta 2026-T2 (el crédito no está atado a la FBKF, que termina en 2024).""",
              r"""Antes de 2019 (A) la tasa real reduce el crédito y el stock de deuda lo acompaña con signo
positivo: deuda y crédito crecen juntos con la profundización financiera. En Cepo II + Bandas (B) se invierte: el
stock reduce el crédito y la tasa deja de importar. En la muestra agrupada nada es significativo. La lectura de
"desplazamiento por cantidad bajo represión financiera" que sugiere la columna B es la que pone a prueba H9.""")
    D.sub("5.3 Con una tasa activa")
    ta = pd.read_csv(R2 / "h2_tasa_activa.csv")
    TASAS_DOC = ["BADLAR (pasiva)", "Documentos a sola firma", "Adelantos en cuenta corriente"]
    filas = []
    for tasa in TASAS_DOC:
        x = ta[ta["tasa"] == tasa]
        fila = [tasa]
        for m in MUESTRAS:
            b = x[(x["especificacion"] == "base") & (x["muestra"] == m)].iloc[0]
            fila.append(f"${ar(b['efecto_%media'], 1, True).replace(',', '{,}')}{estrellas(b['p_nw'])}$")
        ok = ((x["coef"] < 0) & (x["p_nw"] < 0.05)).sum()
        fila.append(f"{ok} de {len(x)}")
        filas.append(fila)
    D.tabla("Tabla 7b. La tasa real ex ante con dos tasas activas (FBKF deflactor INDEC, efecto en % de la media)",
            ["Tasa", "Agrupada", "A", "B", "Negativas y p<0,05"], filas, alin="lrrrr",
            nota="Misma construcción que la BADLAR (TEA a 30 días deflactada por el REM a 12 meses, promedio "
                 "trimestral). Documentos a sola firma: id 1216 de la API del BCRA; adelantos en cuenta corriente: id "
                 "1199. La última columna cuenta las 24 especificaciones por tasa (base, cinco confusores, sin 2020 y "
                 "RLM, en las tres muestras). Fuente: `H2/resultados/h2_tasa_activa.csv`.")
    D.lectura(r"""Cada fila repite la especificación base de la FBKF real (deflactor INDEC) cambiando solo la tasa
nominal con la que se construye la tasa real ex ante. La BADLAR es la tasa que pagan los bancos por depósitos
grandes; las otras dos son tasas que cobran a empresas.""",
              r"""El efecto se mantiene con las tasas activas: entre −3,6 % y −6,3 % de la media por desvío, todos
con p<0,01, y negativo y significativo en 71 de las 72 especificaciones (la única excepción es documentos sin 2020 en
Cepo II + Bandas, con 18 trimestres, p=0,14). Las tres tasas reales correlacionan 0,93–0,95 entre sí. En las
proyecciones locales con el shock en diferencias el patrón también se repite: respuesta negativa persistente antes
de 2019 (h=0 a 6) y nada en Cepo II + Bandas. La crítica de que la BADLAR es una tasa pasiva y administrada no
cambia el resultado.""")
    D.caja("hallazgo", "Resultado de H2", f"""
**La tasa real deprime la inversión.** Con la FBKF real de Cuentas Nacionales, un desvío estándar más de tasa real
ex ante ({ar(sd_r, 1)} pp en la muestra agrupada, con media {ar(media_r, 1)} %) se asocia a una inversión
{ar(efecto_ag, 1)} % por debajo de su media; antes de 2019 el efecto persiste seis trimestres en las proyecciones
locales con el shock en diferencias. En Cepo II + Bandas el efecto de impacto es claro pero el test de horizontes no
tiene potencia (14 a 22 trimestres).

**Sobre el crédito, el canal depende del régimen.** Antes de 2019 actúa el precio; en Cepo II + Bandas actúa la
cantidad: más deuda remunerada, menos crédito. Pero ese segundo efecto está identificado **solo** por el desarme
2024–2026: cortando la muestra en 2023-T4 desaparece. Es, entonces, una pregunta de H9.
""")
    D.caja("teoria", "Qué implica para el modelo", r"""
El primer paso de $\gamma$ ($r\uparrow\Rightarrow y\downarrow$) tiene apoyo empírico, y por el canal que el modelo
supone: el costo del capital. En la notación del capítulo, la tasa más alta reduce $K_t$ por la condición de
arbitraje $Pmgk_t=r^k_t$ y con eso cae $y_t$. Falta el segundo paso (actividad → recaudación) para tener
$\hat\gamma$ en unidades de déficit, que es lo que entra en $B$ y $C$ de la ecuación cuadrática. Que el stock de deuda
no tenga efecto propio una vez que se controla por la tasa también es coherente con el modelo: allí la deuda
desplaza al capital **a través** de $r_t$, no por fuera de ella.
""")

    # ---------------------------------------------------------------- 6. H9
    D.sec("6. H9: el desarme de la deuda remunerada, 2023–2026")
    D.p(r"""
**Pregunta.** Si la deuda remunerada desplaza crédito, su desarme debería devolverlo (*crowding in*). Entre el 13 de
diciembre de 2023 y julio de 2025 el BCRA desmontó sus pasivos remunerados: dejó de licitar LELIQ (diciembre de
2023), eliminó los pases pasivos y los bancos pasaron esos pesos a LEFI, letras del Tesoro (22 de julio de 2024), y
las LEFI dejaron de ofrecerse en julio de 2025. Es un shock grande, discreto y fechado. Pero llega junto con la
desinflación, la remonetización, la devaluación de diciembre de 2023 y la salida parcial del cepo, así que la
serie agregada sirve como motivación y el diseño identificado es **entre bancos**.
""")
    D.sub("6.1 La serie agregada")
    its = pd.read_csv(R9 / "h9_its_quiebres.csv")
    regs = [("nivel_dic23", "Nivel dic-23"), ("pendiente_dic23", "Pendiente dic-23"),
            ("nivel_jul24", "Nivel jul-24"), ("pendiente_jul24", "Pendiente jul-24")]
    filas = []
    for esp in its["especificacion"].unique():
        x = its[its["especificacion"] == esp].set_index("regresor")
        filas.append([esp] + [f"${ar(x.loc[k, 'coef'], 1, True).replace(',', '{,}')}{estrellas(x.loc[k, 'p_nw'])}$"
                              for k, _ in regs] + [ar(x["dw"].iloc[0], 2)])
    D.tabla("Tabla 8. Series de tiempo interrumpidas: log del crédito privado real (×100), enero de 2022 a mayo de 2026",
            ["Especificación"] + [n for _, n in regs] + ["DW"], filas, alin="lrrrrr",
            nota="Tendencia lineal más saltos de nivel y de pendiente en cada quiebre; controles según la fila "
                 "(inflación mensual, log del EMAE, rezago de la dependiente). n = 53, Newey-West con 6 rezagos. "
                 "Fuente: `H9/resultados/h9_its_quiebres.csv`.")
    _i = its.set_index(["especificacion", "regresor"])
    D.lectura(r"""Cada fila es una regresión del log del crédito real sobre una tendencia y cuatro términos: el
salto de *nivel* en cada quiebre (cuánto sube o baja el crédito de golpe) y el cambio de *pendiente* (cuánto cambia su
ritmo mensual). Los coeficientes están en puntos logarítmicos: +30 equivale a un crédito unos 35 % más alto.""",
              f"""Sin controles, el crédito salta {ar(_i.loc[("(1) sin controles", "nivel_jul24"), "coef"], 1, True)}
puntos en julio de 2024; con inflación y EMAE el salto es {ar(_i.loc[("(3) inflación + EMAE", "nivel_jul24"), "coef"], 1, True)},
todavía significativo al 5 %. Al agregar el rezago de la dependiente (fila 4) el salto de julio deja de ser
significativo y el cambio aparece en la pendiente de diciembre de 2023. La serie confirma un giro del crédito, pero
no puede decir cuál de los dos eventos lo produjo. El Durbin-Watson de las tres primeras filas es bajo: hay mucha
autocorrelación, y con 53 meses los p-valores de Newey-West son optimistas.""")
    D.fig(FIG_PAPER / "fig_h9_estudio_eventos.png",
          "**Figura 6.** Crédito privado real observado contra dos contrafactuales estimados en enero de 2022 a mayo de "
          "2023 (con y sin tendencia), con placebo en junio a noviembre de 2023.")
    D.lectura(r"""La línea negra es el crédito observado. Las otras dos son lo que se habría esperado sin el
desarme, estimado con datos de enero de 2022 a mayo de 2023: una extrapola la tendencia de ese período y la otra no.
La ventana de junio a noviembre de 2023 es un placebo: ahí todavía no había tratamiento y el crédito debería coincidir
con el contrafactual.""",
              r"""Sin tendencia, el placebo se cumple: ningún mes sale de la banda. **Con tendencia no se cumple:** tres de los
seis meses (junio, julio y octubre de 2023) quedan afuera, así que ese contrafactual es menos confiable. En la primera
mitad de 2024 queda por debajo (devaluación e inflación de diciembre), y desde julio de 2024 se separa hacia arriba
de los dos contrafactuales. La distancia final (de +35 a +105 puntos logarítmicos) depende de qué contrafactual se
crea, y el mismo dibujo es compatible con la desinflación y la remonetización: por eso el diseño identificado es el
de bancos.""")
    D.p(r"""
La serie agregada se despega de los dos contrafactuales después de julio de 2024, pero el tamaño depende de si el
contrafactual extrapola la caída de 2022–2023 (+35 a +105 puntos logarítmicos a mayo de 2026; el extremo alto es el que no pasa el placebo), y con el rezago de
la dependiente el giro se atribuye a la pendiente de diciembre de 2023 y no al salto de julio de 2024. Con siete
meses entre los dos eventos, la serie agregada no los separa.
""")
    D.sub("6.2 ¿La deuda pública en los bancos bajó, o solo cambió de emisor?")
    comp = pd.read_csv(R9 / "h9_bancos_composicion_activo.csv", parse_dates=["fecha"]).set_index("fecha")
    fechas = ["2022-01-31", "2023-11-30", "2024-03-31", "2024-06-30", "2024-08-31", "2025-06-30"]
    fechas = [pd.Timestamp(f) for f in fechas] + [comp.index.max()]
    nombres = {"deuda_bcra": "Deuda BCRA (LELIQ, NOTALIQ, pases)", "lefi": "LEFI (cuentas propias)",
               "titulos_publicos_pesos": "Otros títulos públicos en pesos", "deuda_publica": "**Deuda pública total**",
               "prestamos_spnf": "**Préstamos al sector privado**"}
    filas = [[n] + [ar(comp.loc[f, c], 1) for f in fechas] for c, n in nombres.items()]
    D.tabla("Tabla 9. Composición del activo del sistema bancario (% del activo)",
            ["Rubro"] + [f"{f:%m-%y}" for f in fechas], filas, alin="l" + "r" * len(fechas), sep_filas=(3,),
            nota="Suma de las entidades del panel por banco. Las LEFI se registran mayormente en las cuentas genéricas "
                 "de títulos públicos, no en las propias. Fuente: `H9/resultados/h9_bancos_composicion_activo.csv`.")
    D.lectura(r"""Cada columna es un mes (mes-año) y cada fila un rubro del activo de todos los bancos del panel,
en % del activo total. Las tres primeras filas suman la deuda pública total; la última es el crédito al sector
privado.""",
              r"""Entre noviembre de 2023 y agosto de 2024 la deuda del BCRA pasa de 22 % a cero, pero la deuda
pública total primero sube (43 % en marzo de 2024) porque los bancos compran títulos del Tesoro. Recién desde
mediados de 2024 la deuda pública total baja de verdad, a unos 25–26 %, mientras el crédito sube de 28 % a 45 % del
activo. El desarme fue primero un cambio de emisor y después una reducción.""")
    D.fig(FIG_PAPER / "fig_h9_composicion_activo.png",
          "**Figura 7.** Composición del activo bancario. La deuda del BCRA pasa a deuda del Tesoro durante 2024; desde "
          "mediados de 2024 la deuda pública total baja y el crédito privado sube.")
    D.lectura(r"""Las áreas apiladas son la deuda pública en pesos en el activo bancario, separada por emisor
(rojo: BCRA; rosa: LEFI en sus cuentas propias; azul: otros títulos públicos en pesos). La línea negra es el crédito
al sector privado. Todo en % del activo del sistema; las líneas punteadas marcan los tres hitos del desarme.""",
              r"""El rojo desaparece en dos escalones (diciembre de 2023 y julio de 2024) y lo reemplaza el azul,
así que la altura total del área cambia mucho menos que el rojo. La línea del crédito cruza por encima del área total
a fines de 2024: desde entonces los bancos tienen más crédito privado que deuda pública. Es la versión agregada de
la pregunta: ¿ese cruce vino de los bancos que liberaron balance?""")
    D.sub("6.3 El diseño banco por banco")
    D.p(r"""
Se compara a los bancos según su **exposición** en noviembre de 2023, $E_b$ = (LELIQ + NOTALIQ + pases con el BCRA)
/ activo, que va de 0 a 65 % (media 22 %) en las 61 entidades de la muestra (panel balanceado de enero de 2022 a
agosto de 2026, sin balances atrasados y con crédito de al menos 5 % del activo). Todos los bancos viven los mismos
shocks macro, que absorben los efectos fijos de mes:

$$y_{b,t}=\alpha_b+\delta_t+\sum_{p}\gamma_p\,E_b\,\mathbf 1\{t\in p\}+\sum_k \mathbf 1\{t=k\}\,X_b'\theta_k+\varepsilon_{b,t},$$

con tramos $p$ = dic-23..jun-24 (fin de LELIQ, pases), jul-24..jun-25 (LEFI) y jul-25..ago-26, comparados con el
promedio previo. $X_b$ son características de noviembre de 2023 (tamaño, capital, depósitos y crédito sobre activo,
banco público) interactuadas con el mes. Errores agrupados por banco; ponderado por activo.
""")
    filas = []
    orden = ["deuda BCRA (pp del activo nov-23)", "títulos del Tesoro (pp del activo nov-23)",
             "deuda pública total (pp del activo nov-23)", "crédito privado (pp del activo nov-23)",
             "log crédito privado real", "log crédito a empresas", "log crédito a familias",
             "depósitos (pp del activo nov-23)"]
    for dep in orden:
        x = did_w.loc[dep]
        fila = [dep.replace(" (pp del activo nov-23)", " (pp)")]
        for tr_ in ["dic-23..jun-24", "jul-24..jun-25", "jul-25..fin"]:
            c, pv, ee = x[f"_coef {tr_}"], x[f"_p {tr_}"], x[f"_ee {tr_}"]
            fila.append(f"${ar(c, 1, True).replace(',', '{,}')}{estrellas(pv)}$")
            fila.append(f"[{ar(c - 1.96 * ee, 1)}; {ar(c + 1.96 * ee, 1)}]")
        filas.append(fila)
    D.tabla("Tabla 10. Diferencias en diferencias por tramo: un desvío más de exposición en noviembre de 2023",
            ["Dependiente", "dic-23..jun-24", "IC 95 %", "jul-24..jun-25", "IC 95 %", "jul-25..ago-26", "IC 95 %"],
            filas, alin="lrrrrrr", sep_filas=(2, 6),
            nota="(pp) = puntos porcentuales del activo real del banco en noviembre de 2023. Log = 100 × log real, "
                 "relativo a noviembre de 2023. Ponderado por activo; errores agrupados por banco (61 entidades). "
                 "Fuente: `H9/resultados/h9_bancos_did_tramos.csv`.")
    D.lectura(r"""Cada coeficiente compara a un banco con un desvío estándar más de exposición en noviembre de
2023 (unos 17 puntos más de LELIQ y pases sobre su activo) contra el resto, en ese tramo respecto del promedio previo.
Las filas en pp están en puntos del activo del banco; las de log, en 100 × log. Si el IC 95 % contiene el cero, el
efecto no es significativo.""",
              r"""El bloque de arriba es la primera etapa: los bancos expuestos pierden deuda del BCRA (−11 pp) y
la reemplazan solo en parte con títulos del Tesoro, así que su deuda pública total cae entre 7 y 10 pp. El bloque del
medio es la respuesta: el crédito no se mueve (en pp y en log, para empresas y familias), y el intervalo de
jul-24..jun-25 descarta efectos grandes. La última fila muestra a dónde se fue el ajuste: a los depósitos.""")
    D.fig(FIG_PAPER / "fig_h9_bancos_estudio_eventos.png",
          "**Figura 8.** Estudio de eventos con tratamiento continuo: crédito real de los bancos más expuestos, por un "
          "desvío de exposición, relativo a noviembre de 2023.")
    D.lectura(r"""Cada punto de la línea es un coeficiente mensual: cuánto más (o menos) creció desde noviembre
de 2023 el crédito real de un banco con un desvío más de exposición. Noviembre de 2023 vale cero por construcción. La
zona gris es el período previo, donde los coeficientes deberían estar cerca de cero (tendencias paralelas).""",
              r"""Antes del tratamiento los coeficientes oscilan entre −5 y +4 sin tendencia clara. Después,
siguen alrededor de cero, con o sin controles, y las bandas incluyen el cero en todo el período. Si el desarme
hubiera liberado crédito en los bancos más expuestos, la línea tendría que subir después de julio de 2024, y no lo
hace.""")
    fu = pd.read_csv(RAIZ / "proyecto_final_macro3" / "documento_trabajo_2018" / "resultados" / "did_fusiones.csv")
    fu = fu[fu["especificacion"] == "Base"]
    tr_f = ["dic-23 a jun-24", "jul-24 a jun-25", "jul-25 a ago-26"]
    filas = [[x["muestra"], {"prestamos_spnf": "Crédito privado (pp)", "depositos": "Depósitos (pp)"}[x["dependiente"]]] +
             [f"${ar(x[f'b_{t}'], 1, True).replace(',', '{,}')}{estrellas(x[f'p_{t}'])}$" for t in tr_f]
             for _, x in fu.iterrows()]
    D.tabla("Tabla 10b. El mismo diseño con las fusiones consolidadas", ["Muestra", "Dependiente"] + tr_f, filas, alin="llrrr",
            nota="Fusiones pro forma: HSBC se suma a Galicia, Itaú a Macro e IUDU a Supervielle desde el inicio de la muestra. "
                 "Fuente: `documento_trabajo_2018/resultados/did_fusiones.csv`.")
    D.lectura(r"""Las dos primeras filas repiten la tabla 10. En las otras, el banco absorbente y el absorbido se suman
desde el inicio, así que la compra de un banco no cuenta como crecimiento de depósitos.""",
              r"""El crédito sigue sin responder. La caída de depósitos del último tramo baja de 11,7 a 8,3 puntos y deja de
ser significativa (p = 0,11): parte de la pérdida relativa venía de que bancos poco expuestos absorbieron a otros. El máximo
del balance liberado que pudo ir a crédito entre julio de 2024 y junio de 2025 sube de 21 % a 42 %.""")
    D.sub("6.4 Fondeo y exposición alternativa")
    fo = pd.read_csv(R9 / "h9_bancos_fondeo.csv")
    fo = fo[fo["ponderación"] == "activo"].set_index("dependiente")
    filas = []
    for dep, nom in [("plazo fijo en pesos (pp del activo nov-23)", "Plazo fijo en pesos (pp)"),
                     ("vista en pesos (pp)", "Vista en pesos (pp)"), ("moneda extranjera (pp)", "Moneda extranjera (pp)"),
                     ("sector público y financiero (pp)", "Sector público (pp)"),
                     ("tasa pasiva implícita, TNA vs. mediana (pp)", "Tasa pasiva implícita vs. mediana (pp de TNA)")]:
        x = fo.loc[dep]
        filas.append([nom] + [f"${ar(x[f'_coef {t}'], 1, True).replace(',', '{,}')}{estrellas(x[f'_p {t}'])}$"
                              for t in ["dic-23..jun-24", "jul-24..jun-25", "jul-25..fin"]])
    D.tabla("Tabla 11. ¿Qué depósitos perdieron los bancos expuestos?",
            ["Dependiente", "dic-23..jun-24", "jul-24..jun-25", "jul-25..ago-26"], filas, alin="lrrr",
            nota="Mismo diseño que la tabla 10. La tasa pasiva implícita es el interés pagado por plazo fijo en pesos "
                 "en el mes, anualizado, sobre el stock promedio. Fuente: `H9/resultados/h9_bancos_fondeo.csv`.")
    D.lectura(r"""Mismo diseño que la tabla 10, con los depósitos separados por tipo y la tasa que paga cada banco
por sus plazos fijos, medida como diferencia contra la mediana de los bancos en el mes.""",
              r"""Si los bancos expuestos hubieran perdido depósitos porque dejaron de pagar tasas altas, la caída
estaría en plazo fijo y su tasa pasiva habría bajado más. No pasa ninguna de las dos cosas: el plazo fijo no cae de
forma significativa y la tasa, si algo, sube. Lo que cae son los depósitos a la vista y los del sector público.""")
    al = pd.read_csv(R9 / "h9_bancos_exposicion_alternativa.csv")
    filas = []
    for expo, nom in [("E", "nov-2023"), ("E_2023", "promedio 2023"), ("E_2022", "promedio 2022")]:
        for dep, nd in [("crédito privado (pp)", "Crédito (pp)"), ("deuda pública total (pp)", "Deuda pública (pp)"),
                        ("depósitos (pp)", "Depósitos (pp)")]:
            x = al[(al["exposición"] == expo) & (al["dependiente"] == dep)].iloc[0]
            filas.append([nom if nd.startswith("Crédito") else "", nd] +
                         [f"${ar(x[f'_coef {t}'], 1, True).replace(',', '{,}')}{estrellas(x[f'_p {t}'])}$"
                          for t in ["dic-23..jun-24", "jul-24..jun-25", "jul-25..fin"]])
    D.tabla("Tabla 12. Exposición medida antes de noviembre de 2023",
            ["Exposición", "Dependiente", "dic-23..jun-24", "jul-24..jun-25", "jul-25..ago-26"], filas,
            alin="llrrr", sep_filas=(2, 5),
            nota="Una exposición más alejada del tratamiento es más predeterminada: en 2022–2023 los bancos venían "
                 "rotando de títulos del Tesoro a LELIQ. La de 2022 tiene una leve tendencia previa (+3,0 pp en el "
                 "primer tramo). Fuente: `H9/resultados/h9_bancos_exposicion_alternativa.csv`.")
    D.lectura(r"""Repite tres filas de la tabla 10 cambiando cómo se mide la exposición: en noviembre de 2023, como
promedio de enero a noviembre de 2023 y como promedio de 2022. Cuanto más lejos del tratamiento, menos puede reflejar
una decisión de cartera tomada a último momento.""",
              r"""La primera etapa (deuda pública) y la caída de depósitos se mantienen, y crecen, con las tres
medidas. El crédito nunca responde positivamente: es nulo con noviembre de 2023 y se vuelve negativo con las
exposiciones previas (−12 pp con la de 2022 desde julio de 2025). Ninguna definición produce *crowding in*.""")
    D.sub("6.5 Inferencia con pocos bancos")
    inf = pd.read_csv(R9 / "h9_bancos_inferencia.csv")
    pl = pd.read_csv(R9 / "h9_bancos_placebo_fecha.csv")
    filas = []
    for dep in inf["dependiente"].unique():
        for _, x in inf[inf["dependiente"] == dep].iterrows():
            filas.append([dep if x["tramo"] == "dic-23..jun-24" else "", x["tramo"].replace("fin", "ago-26"),
                          f"${ar(x['coef'], 1, True).replace(',', '{,}')}$", pval(x["p_cluster"]),
                          pval(x["p_permutacion"]), pval(x["p_wild"])])
    D.tabla("Tabla 12b. La Tabla 10 con inferencia para pocos grupos",
            ["Dependiente", "Tramo", "Coef.", "p agrupado", "p permutación", "p wild bootstrap"], filas,
            alin="llrrrr", sep_filas=(3, 6, 9),
            nota="Permutación: 999 reasignaciones al azar de la exposición entre bancos. Wild cluster bootstrap "
                 "restringido (Rademacher, 1.999 repeticiones). Ponderado por activo, 61 entidades. Fuente: "
                 "`H9/resultados/h9_bancos_inferencia.csv`.")
    n_sig = int((pl["p"] < 0.05).sum())
    D.lectura(r"""Cada fila es un coeficiente de la tabla 10 con tres p-valores: el de los errores agrupados, el de
una permutación de la exposición entre bancos (no depende de aproximaciones asintóticas) y el del *wild cluster
bootstrap*, la corrección estándar cuando hay pocos grupos.""",
              f"""Los tres p-valores cuentan la misma historia. El crédito no se mueve con ninguno (p entre 0,27 y
0,88 en pp; el más bajo es el log en el segundo tramo, 0,05 a 0,13, con signo negativo). La primera etapa (deuda
pública) y la caída de depósitos del último tramo siguen significativas al 5 % con las tres. Además, un **placebo de
fecha** que finge el tratamiento en cada mes entre junio de 2022 y junio de 2023, usando solo datos previos al
desarme, da {n_sig} coeficientes significativos de {len(pl)} (cuatro dependientes × 13 fechas falsas). Los errores
agrupados con 61 bancos no están exagerando la precisión.""")

    D.sub("6.6 ¿Qué depósitos a la vista perdieron los bancos expuestos?")
    vi = pd.read_csv(R9 / "h9_bancos_depositos_vista.csv")
    vent = ["placebo nov-22→nov-23", "nov-23→jun-24", "nov-23→jun-25", "nov-23→ago-26"]
    filas = []
    for comp_ in vi["componente"].unique():
        x = vi[vi["componente"] == comp_].set_index("ventana")
        filas.append([comp_] + [f"${ar(x.loc[v, 'coef'], 1, True).replace(',', '{,}')}{estrellas(x.loc[v, 'p'])}$"
                                for v in vent])
    D.tabla("Tabla 12c. Cambio de cada tipo de depósito por un desvío de exposición (pp del activo de nov-23)",
            ["Componente", "Placebo nov-22→nov-23", "nov-23→jun-24", "nov-23→jun-25", "nov-23→ago-26"], filas,
            alin="lrrrr", sep_filas=(4,),
            nota="Diferencia larga entre bancos: cambio de cada componente sobre la exposición estandarizada y los "
                 "controles de noviembre de 2023, ponderado por activo, errores HC1 (57 a 60 entidades con dato). "
                 "Cuentas corrientes: 311706/12/23/24; caja de ahorros: 311718/22; cuenta sueldo: 311726. Fuente: "
                 "`H9/resultados/h9_bancos_depositos_vista.csv` (datos: `datos/bcra/descargar_depositos_detalle.py`).")
    D.lectura(r"""Cada celda es cuánto más cambió ese tipo de depósito (en puntos del activo del banco) en un banco
con un desvío más de exposición, entre las dos fechas de la columna. La primera columna es un placebo: el año previo
al desarme.""",
              r"""La pérdida de depósitos a la vista de los bancos expuestos está casi entera en **cuentas
corrientes privadas**, la cuenta típica de las empresas: −3,7 pp de los −4,1 pp de la vista privada a agosto de 2026.
Caja de ahorros, cuenta sueldo y otras cuentas a la vista no se mueven. Con cinco meses y no la serie mensual, la
diferencia larga tiene menos potencia que la tabla 11 y ningún coeficiente llega al 5 %; el placebo está limpio. El
tercil más expuesto no perdió cuentas sueldo aunque eran el 30 % de su vista (sobre todo bancos públicos): la
fuga fue de empresas. Cruzar con FCI *money market* y billeteras no se pudo hacer: la API del BCRA no publica esos
saldos.""")

    D.sub("6.7 El agregado: remonetización e intermediación")
    dc = pd.read_csv(R9 / "h9_descomposicion_credito.csv")
    filas = [[x["ventana"], ar(x["Δ log crédito real"], 1, True), ar(x["remonetización (Δ log depósitos)"], 1, True),
              ar(x["intermediación (Δ log crédito/depósitos)"], 1, True), ar(x["crédito/depósitos inicial (%)"], 1),
              ar(x["crédito/depósitos final (%)"], 1)] for _, x in dc.iterrows()]
    D.tabla("Tabla 12d. Crédito real de los bancos = depósitos reales × crédito por peso depositado (100 × Δ log)",
            ["Ventana", "Crédito", "Remonetización", "Intermediación", "C/D inicial (%)", "C/D final (%)"], filas,
            alin="lrrrrr",
            nota="Suma de los balances de todas las entidades, deflactada por IPC. Crédito al sector privado no "
                 "financiero y depósitos totales, en pesos y moneda extranjera. Es una identidad contable, no una "
                 "estimación causal. Fuente: `H9/resultados/h9_descomposicion_credito.csv`.")
    D.fig(FIG_PAPER / "fig_h9_descomposicion_credito.png",
          "**Figura 8b.** Crédito real de los bancos desde noviembre de 2023, separado en remonetización (depósitos "
          "reales) e intermediación (crédito por peso depositado).")
    D.lectura(r"""La identidad $\Delta\log C=\Delta\log D+\Delta\log(C/D)$ separa cuánto creció el crédito porque
creció el fondeo (remonetización) y cuánto porque cada peso depositado se prestó más (intermediación). El balance
liberado por el desarme solo puede haber actuado por el segundo término.""",
              r"""Del piso de febrero de 2024 a agosto de 2026 el crédito real crece 92 puntos logarítmicos: 25
vienen de más depósitos y 67 de más crédito por peso depositado (el cociente pasa de 36 % a 70 %). Además, entre la mitad
y tres cuartos del aumento real de depósitos es en moneda extranjera. La recuperación fue **sobre todo de intermediación,
no de remonetización**. Eso no contradice el resultado por banco (la intermediación subió igual en bancos expuestos
y no expuestos), pero sí matiza la lectura de que la recuperación "es compatible con la remonetización": el término
que domina es justamente el que comparten un canal de cantidad común a todo el sistema y una recuperación de la
demanda de crédito, y este diseño no los separa.""")
    D.caja("hallazgo", "Resultado de H9", f"""
**La primera etapa funciona y la segunda no.** Los bancos más expuestos pierden su deuda del BCRA y solo la
reemplazan en parte con deuda del Tesoro: su deuda pública total cae {ar(-deuda_pp['_coef jul-24..jun-25'], 1)} a
{ar(-deuda_pp['_coef jul-25..fin'], 1)} puntos del activo por desvío de exposición. **Ese espacio no va a crédito**:
el intervalo de jul-24..jun-25 descarta un traspaso de más de una quinta parte (42 % si se consolidan las fusiones), y con exposiciones medidas antes
(2023, 2022) el efecto sobre el crédito es incluso negativo. Lo que cae son los **depósitos**, a la vista y del
sector público, no los plazos fijos (los bancos expuestos tampoco bajaron su tasa pasiva más que el resto), aunque con las
fusiones consolidadas esa caída no es significativa (tabla 10b). La
expansión del crédito de 2024–2026 fue común a todos los bancos.
""")
    D.caja("teoria", "Qué implica para el modelo", r"""
**El desplazamiento por cantidad no tiene apoyo, y eso ordena la interpretación.** El modelo no necesita un canal
de balance bancario: allí la deuda desplaza al capital porque sube $r_t$. H9 muestra que, a nivel banco, liberar
balance no se tradujo en más crédito; H2 muestra que la tasa real sí mueve la inversión. Las dos piezas juntas
dicen que el mecanismo relevante es el de **precio**, que es el que la ecuación de movimiento formaliza.

**El Apéndice E (Tesoro y BCRA como entidades separadas) importa empíricamente.** El desarme no eliminó la deuda
remunerada: durante 2024 la pasó del balance del BCRA al del Tesoro (LEFI y luego LECAP), y el costo de los
intereses pasó de déficit cuasifiscal a fiscal. Medir $b_t$ solo con los pasivos del BCRA ($\ell_t$) exagera el
desarme. La variable relevante para el techo $b^*_{\max}$ es la deuda consolidada en pesos.
""")

    # ---------------------------------------------------------------- 7. síntesis
    D.sec("7. Síntesis y vínculo con la teoría")
    D.p(r"""
| Pieza del modelo | Evidencia | Estado |
|---|---|---|
| $r_t=\bar r+\phi b_{t-1}$, con $\phi>0$ | El stock de deuda del BCRA no predice la tasa dentro de un régimen; deuda y tasa reaccionan juntas a la presión cambiaria | <span class="tag no">no identificado</span> |
| $y=y(r)$, con $dy/dr<0$ (primer paso de $\gamma$) | La tasa real ex ante deprime la FBKF real, robusto en impacto y persistente antes de 2019 | <span class="tag si">confirmado</span> |
| $d_t=\bar d+\gamma r_t$ (paso actividad → recaudación) | No estimado todavía | <span class="tag pend">pendiente</span> |
| Desplazamiento por cantidad de crédito | Nulo a nivel banco en el desarme 2024–2026 | <span class="tag no">no aparece</span> |
| Deuda consolidada (Apéndice E) | La deuda migró del BCRA al Tesoro antes de bajar | <span class="tag si">relevante</span> |
| $\gamma\phi<1$ y $b^*_{\max}(z)$ | Sin $\hat\phi$ no se puede calibrar con datos argentinos | <span class="tag parcial">abierto</span> |

**Lectura para la tesis.** La parte del mecanismo que más depende del comportamiento de la economía real (la tasa
deprime la inversión) tiene apoyo. La parte que depende de cómo se fija la tasa ($\phi$) no se puede identificar
con tasas domésticas que fueron, buena parte del período, decisiones de política. Esto no debilita la trampa de la
esterilización como argumento lógico, pero sí cambia cómo se cuenta empíricamente: en la Argentina el BCRA
**eligió** la tasa que pagaba por $\ell_t$, así que la secuencia "más deuda → más tasa" funcionó como regla de
política reactiva a la presión cambiaria y no como una prima de mercado. Una forma de incorporarlo al modelo es
tratar $\phi$ como un parámetro de reacción de política, $r_t=\bar r+\phi(\text{presión cambiaria})\,b_{t-1}$, en
lugar de una elasticidad de mercado.

**Próximos pasos, por prioridad.**

1. Llevar esta síntesis al director antes de seguir.
2. **Calibración (Etapa 3)** con $\phi$ de la literatura y el $\gamma$ de H2 traducido a déficit: hace falta el paso
   actividad → recaudación (elasticidades por impuesto del EMAE, eslabón 3 de H9).
3. **Modelo de umbral (Hansen)** para $\phi$ con la deuda como variable de umbral (H1 y H6).
4. **SVAR de estanflación (H8)**, ahora con la tasa real como variable de tasa.
5. Cubrir el hueco del REM con otra medida de expectativas y conseguir el denominador de $z_t$.
""")
    return D.html()


# =========================================================================================== replicación
def replicacion():
    D = Doc("r")
    D.sec("Cómo reproducir este documento")
    D.p(r"""
Todo el trabajo está en el repositorio [`sw-tasa-endogena`](https://github.com/pedro-bonafe/sw-tasa-endogena). El `README.md` de la raíz tiene el orden
completo; acá va lo necesario para este documento.

**Requisitos.** Python 3.13 con los paquetes de `requirements.txt` (pandas 2.2.3, numpy 2.1.3, statsmodels 0.14.4,
matplotlib 3.9.2, requests, openpyxl, nbconvert, nbformat, nbclient, ipykernel, mistune) y 7-Zip para los balances
por banco.

**1. Datos (opcional: los paneles ya están versionados).** Desde cada carpeta:

```
cd empirico/datos/bcra       && python descargar_series_bcra.py
                                python descargar_balances_entidades.py   # H9, ~1,2 GB de .7z en caché
cd ../externas               && python descargar_fuentes_externas.py   # y los actualizar_*.py
cd ../paneles                && python armonizar_datos.py
cd ..                        && python validar_datos.py
```

**2. Este documento.**

```
python empirico/documento/armar_documento.py              # re-ejecuta los 5 notebooks (unos minutos)
python empirico/documento/armar_documento.py --sin-ejecutar   # reusa las copias ya ejecutadas
```

El script ejecuta una copia de cada notebook con una celda de estilo inyectada (`estilo_notebooks.py`: paleta
común validada para daltonismo, tipografía serif, tablas de pandas en LaTeX) y arma
`empirico/documento/documento_trabajo_empirico.html`. Los notebooks originales no se modifican. El texto y las
tablas del documento de trabajo están en `contenido.py`; las tablas de H2 y H9 se leen de los CSV de
`H*/resultados/`.
""")
    filas = [["`H1/analisis_datos_completo.ipynb`", "H1: deuda → tasa (log completo)", "—"],
             ["`H2/analisis_datos.ipynb`", "H2 v1: stock → FBKF, confusores", "—"],
             ["`H2/analisis_tasa_real.ipynb`", "H2: tasa real, crédito, deflactores, horizontes", "`h2_*.csv`, `fig_h2_*.png`"],
             ["`H9/estudio_eventos_agregado.ipynb`", "H9: estudio de eventos agregado", "`h9_its_*.csv`, `fig_h9_estudio_eventos.png`"],
             ["`H9/estudio_eventos_bancos.ipynb`", "H9: diseño banco por banco", "`h9_bancos_*.csv`, `fig_h9_composicion_activo.png`, `fig_h9_bancos_*.png`"]]
    D.p("| Notebook | Qué estima | Salidas |\n|---|---|---|\n" + "\n".join("| " + " | ".join(f) + " |" for f in filas))
    D.sec("Convenciones")
    D.p(r"""
- Números con punto de miles y coma decimal. Signos: $^{***}$ p<0,01; $^{**}$ p<0,05; $^{*}$ p<0,1, siempre con
  errores robustos (Newey-West en series de tiempo; agrupados por banco en el panel de bancos).
- Efectos de H2 en % de la media de la dependiente por un desvío estándar del shock. Efectos de H9 en puntos
  porcentuales del activo de noviembre de 2023 o en 100 × log, por un desvío de exposición.
- A = Post-default + Cepo I + Liberación cambiaria; B = Cepo II + Bandas. Los notebooks conservan el rótulo anterior,
  `flotacion`, para el período dic-2015 a ago-2019.
""")
    return D.html()
