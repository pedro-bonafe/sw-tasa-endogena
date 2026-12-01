"""Genera las tablas del paper (booktabs) desde los CSV de resultados de empirico/H*/resultados/.

Uso, desde cualquier carpeta:   python proyecto_final_macro3/codigo/tablas_paper.py
Salida: proyecto_final_macro3/tablas/*.tex, que paper.tex incluye con \\input.

Las tablas de H2 y H9 se leen de los CSV que escriben los notebooks (re-ejecutarlos antes si cambió el
panel). La de H1 se transcribe de empirico/H1/hallazgos.md, porque ese notebook no exporta CSV; cada
número está en las secciones §3–§8 de empirico/H1/analisis_datos_completo.ipynb.
Convención: coma decimal; estrellas con p-valores robustos (Newey-West o agrupados por banco).
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
R2 = RAIZ / "empirico" / "H2" / "resultados"
R9 = RAIZ / "empirico" / "H9" / "resultados"
OUT = RAIZ / "proyecto_final_macro3" / "tablas"
OUT.mkdir(exist_ok=True)

MUESTRAS = ["Agrupada", "Post-default+Cepo I+Flotación", "Cepo II+Bandas"]
TRAMOS = ["dic-23..jun-24", "jul-24..jun-25", "jul-25..fin"]


def num(x, d=1):
    s = f"{abs(x):,.{d}f}".replace(",", "@").replace(".", ",").replace("@", ".")
    return f"$-${s}" if x < 0 else s


def est(p):
    return "" if p is None or np.isnan(p) else ("***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.1 else "")


def cel(c, p, d=1):
    e = est(p)
    return num(c, d) + (f"$^{{{e}}}$" if e else "")


def guardar(nombre, cuerpo):
    (OUT / nombre).write_text(cuerpo, encoding="utf-8")
    print("escrita", nombre)


# ------------------------------------------------------------------ Tabla 1 (cuerpo): precio contra cantidad
def tabla_precio_cantidad():
    f = pd.read_csv(R2 / "h2_fbkf_deflactores.csv")
    lp = pd.read_csv(R2 / "h2_proyecciones_locales.csv")
    filas = []
    for defl, etq in [("Deflactor FBKF (INDEC)", "FBKF real (deflactor de la FBKF)"),
                      ("IPC empalmado", "FBKF deflactada por IPC (versión inicial)")]:
        filas.append(rf"\multicolumn{{4}}{{l}}{{\emph{{{etq}}}}} \\")
        for shock, nom in [("r_real_exante", "Tasa real ex ante"), ("ell_t_pc", "Stock de deuda remunerada")]:
            x = f[(f["deflactor"] == defl) & (f["shock"] == shock)].set_index("muestra")
            coef = " & ".join(cel(x.loc[m, "efecto_%media"], x.loc[m, "p_nw"]) for m in MUESTRAS)
            ic = " & ".join(rf"\footnotesize($\pm${num(x.loc[m, 'ic95_%media'])})" for m in MUESTRAS)
            n = " & ".join(rf"\footnotesize $n={int(x.loc[m, 'n'])}$" for m in MUESTRAS)
            filas += [rf"\quad {nom} & {coef} \\", rf" & {ic} \\[-1pt]", rf" & {n} \\[3pt]"]
    # proyecciones locales con el shock en diferencias, FBKF deflactor INDEC
    celdas = []
    for m in MUESTRAS:
        x = lp[(lp["dependiente"] == "FBKF (deflactor INDEC)") & (lp["shock"] == "r_real_exante")
               & (lp["shock_def"] == "Δ") & (lp["muestra"] == m)]
        sig = x[(x["p_nw"] < 0.05) & (x["efecto_%media"] < 0)]["h"].tolist()
        celdas.append("ninguno" if not sig else f"{len(sig)} de 9")
    filas.append(r"\midrule")
    filas.append(r"\multicolumn{4}{l}{\emph{Proyección local, tasa real en diferencias ($h=0,\dots,8$)}} \\")
    filas.append(r"\quad Horizontes con efecto negativo ($p<0{,}05$) & " + " & ".join(celdas) + r" \\")
    guardar("tab1_precio_cantidad.tex", r"""\begin{table}[t]
\centering\small
\caption{Inversión real: el precio (tasa real) contra la cantidad (stock de deuda)}\label{tab:precio}
\begin{threeparttable}
\begin{tabular}{lccc}
\toprule
 & Agrupada & 2006--2019 & 2019--2024 \\
\midrule
""" + "\n".join(filas) + r"""
\bottomrule
\end{tabular}
\begin{tablenotes}\footnotesize
\item \emph{Notas:} Cada celda es el coeficiente de una regresión distinta de la FBKF real per cápita sobre el shock rezagado un trimestre, un rezago de la FBKF, el EMAE y el tipo de cambio real multilateral, con los regresores estandarizados. El efecto está en \% de la media de la FBKF por un desvío estándar del shock; entre paréntesis, la mitad del intervalo de confianza al 95\%. 2006--2019: posdefault, primer cepo y flotación; 2019--2024: segundo cepo y bandas. La muestra con la tasa real es más corta porque no hay expectativas del REM entre septiembre de 2012 y mayo de 2016. Errores de Newey-West (4 rezagos). La última fila cuenta los horizontes de 0 a 8 trimestres con efecto negativo significativo cuando el shock es la variación de la tasa. $^{***}p<0{,}01$; $^{**}p<0{,}05$; $^{*}p<0{,}1$.
\end{tablenotes}
\end{threeparttable}
\end{table}
""")


# ------------------------------------------------------------------ Tabla 2 (cuerpo): DiD por banco
def tabla_did():
    d = pd.read_csv(R9 / "h9_bancos_did_tramos.csv")
    d = d[d["ponderación"] == "activo"].set_index("dependiente")
    filas_def = [("deuda BCRA (pp del activo nov-23)", "Deuda del BCRA (LELIQ, NOTALIQ, pases)"),
                 ("títulos del Tesoro (pp del activo nov-23)", "Títulos públicos del Tesoro"),
                 ("deuda pública total (pp del activo nov-23)", "Deuda pública total"),
                 ("__add__", None),
                 ("crédito privado (pp del activo nov-23)", "Crédito al sector privado"),
                 ("depósitos (pp del activo nov-23)", "Depósitos"),
                 ("__log__", None),
                 ("log crédito privado real", r"Crédito privado real ($100\times\log$)"),
                 ("log crédito a empresas", r"\quad a empresas"),
                 ("log crédito a familias", r"\quad a familias")]
    filas = [r"\multicolumn{4}{l}{\emph{En puntos porcentuales del activo de noviembre de 2023}} \\"]
    for dep, nom in filas_def:
        if dep == "__add__":
            filas.append(r"\addlinespace")
            continue
        if dep == "__log__":
            filas += [r"\midrule", r"\multicolumn{4}{l}{\emph{Variación logarítmica desde noviembre de 2023}} \\"]
            continue
        x = d.loc[dep]
        coef = " & ".join(cel(x[f"_coef {t}"], x[f"_p {t}"]) for t in TRAMOS)
        ee = " & ".join(rf"\footnotesize({num(x[f'_ee {t}'])})" for t in TRAMOS)
        filas += [rf"{nom} & {coef} \\", rf" & {ee} \\[2pt]"]
    guardar("tab2_did_bancos.tex", r"""\begin{table}[t]
\centering\small
\caption{El desarme banco por banco: bancos más expuestos a LELIQ y pases en noviembre de 2023}\label{tab:did}
\begin{threeparttable}
\begin{tabular}{lccc}
\toprule
 & dic-23 a jun-24 & jul-24 a jun-25 & jul-25 a ago-26 \\
 & \footnotesize fin de LELIQ & \footnotesize pases $\to$ LEFI & \footnotesize después de LEFI \\
\midrule
""" + "\n".join(filas) + r"""
\bottomrule
\end{tabular}
\begin{tablenotes}\footnotesize
\item \emph{Notas:} Diferencias en diferencias con tratamiento continuo, ecuación~\eqref{eq:did}. Cada celda es el cambio de la variable, respecto de su promedio de enero de 2022 a noviembre de 2023, para un banco con un desvío estándar más de exposición (17 puntos de su activo en LELIQ, NOTALIQ y pases en noviembre de 2023). 61 entidades, enero de 2022 a agosto de 2026; efectos fijos de banco y de mes; características de noviembre de 2023 (tamaño, capital, depósitos y crédito sobre activo, banco público) interactuadas con el mes. Ponderado por activo. Errores agrupados por banco entre paréntesis. $^{***}p<0{,}01$; $^{**}p<0{,}05$; $^{*}p<0{,}1$.
\end{tablenotes}
\end{threeparttable}
\end{table}
""")


# ------------------------------------------------------------------ Apéndice: H1
def tabla_h1():
    filas = [
        r"Stock en nivel, diaria & BADLAR & Agrupada & 0,059$^{***}$ \\",
        r" & & 2002--2019 & n.s. ($p=0{,}38$) \\",
        r" & & 2019--2026 & n.s. ($p=0{,}26$) \\ \addlinespace",
        r"Stock en diferencias, diaria & BADLAR & Agrupada & $-$0,023$^{*}$ \\",
        r" & & 2002--2019 / 2019--2026 & n.s. ($p=0{,}29$ / $0{,}24$) \\ \addlinespace",
        r"Stock en nivel, mensual & BADLAR & Agrupada & 1,20$^{***}$ \\",
        r" & & 2002--2019 / 2019--2026 & n.s. ($p=0{,}31$ / $0{,}12$) \\ \addlinespace",
        r"Sin el EMBI como control & BADLAR & 2019--2026 & 0,19$^{**}$ \\",
        r"\quad + brecha cambiaria (CCL) rezagada & BADLAR & 2019--2026 & n.s. ($p=0{,}40$) \\ \addlinespace",
        r"Con brecha del dólar informal & EMBI & 2019--2026 & positivo, $p=0{,}026$--$0{,}039$ (NW) \\",
        r"Proyección local, stock en nivel & EMBI & 2019--2026 & crece de 8 ($h=1$) a 154 ($h=20$) \\",
        r"Proyección local, stock en diferencias & EMBI & 2019--2026 & n.s. en $h=1,\dots,20$ \\ \addlinespace",
        r"Todas las especificaciones & Pases 1 día & todas & n.s. ($p\geq0{,}054$) \\",
    ]
    guardar("tabA_h1.tex", r"""\begin{table}[htbp]
\centering\small
\caption{La deuda remunerada y la tasa de interés ($\phi$)}\label{tab:h1}
\footnotesize
\begin{threeparttable}
\begin{tabular}{p{4.4cm}p{1.9cm}p{3.3cm}p{4.2cm}}
\toprule
Especificación & Dependiente & Muestra & Coeficiente del stock \\
\midrule
""" + "\n".join(filas) + r"""
\bottomrule
\end{tabular}
\begin{tablenotes}\footnotesize
\item \emph{Notas:} Coeficientes estandarizados de la ecuación~\eqref{eq:lp_phi} en $h=1$ salvo indicación; panel diario salvo la fila mensual. Controles: un rezago de la dependiente, tasa de fondos federales, términos de intercambio y, según la fila, EMBI y brecha cambiaria. En 2019--2026 la correlación entre el stock de deuda y la brecha cambiaria es 0,79. n.s.: no significativo al 10\%. $^{***}p<0{,}01$; $^{**}p<0{,}05$; $^{*}p<0{,}1$.
\end{tablenotes}
\end{threeparttable}
\end{table}
""")


# ------------------------------------------------------------------ Apéndice: deflactores y crédito
def tabla_deflactores_credito():
    f = pd.read_csv(R2 / "h2_fbkf_deflactores.csv")
    cr = pd.read_csv(R2 / "h2_credito_dos_shocks.csv")
    cr = cr[(cr["especificacion"] == "base") & (cr["ventana"] == "hasta 2026-Q2")]
    filas = [r"\multicolumn{7}{l}{\emph{Panel A. FBKF real con cuatro deflactores}} \\"]
    for defl in ["IPC empalmado", "IPC oficial", "CER", "Deflactor FBKF (INDEC)"]:
        celdas = []
        for shock in ["r_real_exante", "ell_t_pc"]:
            x = f[(f["deflactor"] == defl) & (f["shock"] == shock)].set_index("muestra")
            celdas += [cel(x.loc[m, "efecto_%media"], x.loc[m, "p_nw"]) for m in MUESTRAS]
        nom = "Deflactor de la FBKF (INDEC)" if "INDEC" in defl else defl
        filas.append(f"{nom} & " + " & ".join(celdas) + r" \\")
    filas += [r"\midrule", r"\multicolumn{7}{l}{\emph{Panel B. Crédito al sector privado real, hasta 2026-T2}} \\"]
    celdas = []
    for shock in ["r_real_exante", "ell_t_percapita"]:
        x = cr[cr["shock"] == shock].set_index("muestra")
        celdas += [cel(x.loc[m, "efecto_%media"], x.loc[m, "p_nw"]) for m in MUESTRAS]
    filas.append("Crédito privado (deflactor IPC) & " + " & ".join(celdas) + r" \\")
    guardar("tabA_deflactores.tex", r"""\begin{table}[htbp]
\centering\small
\caption{Robustez de H2: deflactores de la inversión y crédito como dependiente}\label{tab:deflactores}
\begin{threeparttable}
\begin{tabular}{lcccccc}
\toprule
 & \multicolumn{3}{c}{Tasa real ex ante} & \multicolumn{3}{c}{Stock de deuda} \\
\cmidrule(lr){2-4}\cmidrule(lr){5-7}
 & Agrup. & 2006--19 & 2019--24 & Agrup. & 2006--19 & 2019--24 \\
\midrule
""" + "\n".join(filas) + r"""
\bottomrule
\end{tabular}
\begin{tablenotes}\footnotesize
\item \emph{Notas:} Misma especificación que la Tabla~\ref{tab:precio}; efecto en \% de la media por un desvío estándar del shock. En el panel B las sub-muestras llegan hasta 2019 y hasta 2026. Las tres series deflactadas por precios al consumidor tienen una correlación de apenas 0,15 a 0,23 con la FBKF deflactada por su propio deflactor. $^{***}p<0{,}01$; $^{**}p<0{,}05$; $^{*}p<0{,}1$, Newey-West.
\end{tablenotes}
\end{threeparttable}
\end{table}
""")


# ------------------------------------------------------------------ Apéndice: series de tiempo interrumpidas
def tabla_its():
    its = pd.read_csv(R9 / "h9_its_quiebres.csv")
    regs = [("nivel_dic23", "Nivel, dic-23"), ("pendiente_dic23", "Pendiente, dic-23"),
            ("nivel_jul24", "Nivel, jul-24"), ("pendiente_jul24", "Pendiente, jul-24")]
    esps = list(its["especificacion"].unique())
    filas = []
    for k, nom in regs:
        celdas = []
        for e in esps:
            x = its[(its["especificacion"] == e) & (its["regresor"] == k)].iloc[0]
            celdas.append(cel(x["coef"], x["p_nw"]))
        filas.append(f"{nom} & " + " & ".join(celdas) + r" \\")
    controles = [("Inflación mensual", ["", r"\checkmark", r"\checkmark", r"\checkmark"]),
                 ("Log del EMAE", ["", "", r"\checkmark", r"\checkmark"]),
                 ("Rezago de la dependiente", ["", "", "", r"\checkmark"])]
    filas.append(r"\midrule")
    filas += [f"{c} & " + " & ".join(v) + r" \\" for c, v in controles]
    dw = " & ".join(num(its[its["especificacion"] == e]["dw"].iloc[0], 2) for e in esps)
    filas.append(f"Durbin-Watson & {dw} \\\\")
    guardar("tabA_its.tex", r"""\begin{table}[htbp]
\centering\small
\caption{El desarme en la serie agregada: series de tiempo interrumpidas}\label{tab:its}
\begin{threeparttable}
\begin{tabular}{lcccc}
\toprule
 & (1) & (2) & (3) & (4) \\
\midrule
""" + "\n".join(filas) + r"""
\bottomrule
\end{tabular}
\begin{tablenotes}\footnotesize
\item \emph{Notas:} Ecuación~\eqref{eq:its}. Dependiente: $100\times\log$ del crédito privado real (IPC empalmado), mensual, enero de 2022 a mayo de 2026 ($n=53$). Los saltos de nivel están en puntos logarítmicos; las pendientes, en puntos por mes. Todas las columnas incluyen una tendencia lineal. Errores de Newey-West (6 rezagos). $^{***}p<0{,}01$; $^{**}p<0{,}05$; $^{*}p<0{,}1$.
\end{tablenotes}
\end{threeparttable}
\end{table}
""")


# ------------------------------------------------------------------ Apéndice: fondeo y exposición alternativa
def _parse(s):
    m = re.match(r"([+\-−]?[\d.]+) \[([+\-−]?[\d.]+), ([+\-−]?[\d.]+)\] p=([\d.]+)", s)
    return float(m.group(1)), float(m.group(4))


def tabla_fondeo_exposicion():
    fo = pd.read_csv(R9 / "h9_bancos_fondeo.csv")
    fo = fo[fo["ponderación"] == "activo"].set_index("dependiente")
    al = pd.read_csv(R9 / "h9_bancos_exposicion_alternativa.csv")
    filas = [r"\multicolumn{4}{l}{\emph{Panel A. Depósitos por tipo y tasa pasiva (exposición de noviembre de 2023)}} \\"]
    for dep, nom in [("plazo fijo en pesos (pp del activo nov-23)", "Plazo fijo en pesos (pp)"),
                     ("vista en pesos (pp)", "A la vista en pesos (pp)"),
                     ("moneda extranjera (pp)", "En moneda extranjera (pp)"),
                     ("sector público y financiero (pp)", "Del sector público (pp)"),
                     ("tasa pasiva implícita, TNA vs. mediana (pp)", "Tasa pasiva implícita (pp de TNA)")]:
        x = fo.loc[dep]
        filas.append(f"{nom} & " + " & ".join(cel(x[f"_coef {t}"], x[f"_p {t}"]) for t in TRAMOS) + r" \\")
    filas += [r"\midrule", r"\multicolumn{4}{l}{\emph{Panel B. Exposición medida antes del tratamiento}} \\"]
    for expo, nom in [("E_2023", "Exposición promedio de enero a noviembre de 2023"),
                      ("E_2022", "Exposición promedio de 2022")]:
        filas.append(r"\multicolumn{4}{l}{\quad " + nom + r"} \\")
        for dep, nd in [("crédito privado (pp)", "Crédito privado (pp)"),
                        ("deuda pública total (pp)", "Deuda pública total (pp)"),
                        ("depósitos (pp)", "Depósitos (pp)")]:
            x = al[(al["exposición"] == expo) & (al["dependiente"] == dep)].iloc[0]
            filas.append(r"\quad\quad " + nd + " & "
                         + " & ".join(cel(x[f"_coef {t}"], x[f"_p {t}"]) for t in TRAMOS) + r" \\")
    guardar("tabA_fondeo.tex", r"""\begin{table}[htbp]
\centering\small
\caption{El desarme banco por banco: fondeo y exposición alternativa}\label{tab:fondeo}
\begin{threeparttable}
\begin{tabular}{lccc}
\toprule
 & dic-23 a jun-24 & jul-24 a jun-25 & jul-25 a ago-26 \\
\midrule
""" + "\n".join(filas) + r"""
\bottomrule
\end{tabular}
\begin{tablenotes}\footnotesize
\item \emph{Notas:} Mismo diseño que la Tabla~\ref{tab:did} (ponderado por activo, errores agrupados por banco). La tasa pasiva implícita es el interés pagado por plazos fijos en pesos en el mes, anualizado, sobre el stock promedio, menos la mediana de los bancos en ese mes. La exposición promedio de 2022 muestra una leve tendencia previa en el primer tramo. $^{***}p<0{,}01$; $^{**}p<0{,}05$; $^{*}p<0{,}1$.
\end{tablenotes}
\end{threeparttable}
\end{table}
""")


if __name__ == "__main__":
    tabla_precio_cantidad()
    tabla_did()
    tabla_h1()
    tabla_deflactores_credito()
    tabla_its()
    tabla_fondeo_exposicion()
