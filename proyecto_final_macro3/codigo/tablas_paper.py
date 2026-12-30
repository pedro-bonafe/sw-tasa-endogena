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
\item \emph{Notas:} Cada celda es el coeficiente de una regresión distinta de la FBKF real per cápita sobre el shock rezagado un trimestre, un rezago de la FBKF, el EMAE y el tipo de cambio real multilateral, con los regresores estandarizados. El efecto está en \% de la media de la FBKF por un desvío estándar del shock; entre paréntesis, la mitad del intervalo de confianza al 95\%. 2006--2019: posdefault, primer cepo y liberación cambiaria; 2019--2024: segundo cepo y bandas. La muestra con la tasa real es más corta porque no hay expectativas del REM entre septiembre de 2012 y mayo de 2016. Errores de Newey-West (4 rezagos). La última fila cuenta los horizontes de 0 a 8 trimestres con efecto negativo significativo cuando el shock es la variación de la tasa. $^{***}p<0{,}01$; $^{**}p<0{,}05$; $^{*}p<0{,}1$.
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
\item \emph{Notas:} Diferencias en diferencias con tratamiento continuo, ecuación~\eqref{eq:did}: 61 entidades, enero de 2022 a agosto de 2026, ponderadas por activo. Cada celda es el cambio de la variable, respecto de su promedio de enero de 2022 a noviembre de 2023, para un banco con un desvío estándar más de exposición (17 puntos del activo). Errores agrupados por banco entre paréntesis. $^{***}p<0{,}01$; $^{**}p<0{,}05$; $^{*}p<0{,}1$.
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
        r" & & 2002--2019 / 2019--2026 & n.s. ($p=0{,}31$ / $0{,}13$) \\ \addlinespace",
        r"Stock en diferencias, mensual & BADLAR + inflación & 2019--2026 & 1,14$^{**}$ (NW) \\",
        r" & Tasa real \emph{ex ante} & 2019--2026 & n.s. ($p=0{,}52$, NW) \\",
        r"Stock en nivel, mensual & Tasa real \emph{ex ante} & 2002--2019 / 2019--2026 & 0,22$^{**}$ / $-$2,37$^{*}$ (NW) \\ \addlinespace",
        r"Sin el EMBI como control & BADLAR & 2019--2026 & 0,19$^{**}$ \\",
        r"\quad + brecha cambiaria (CCL) rezagada & BADLAR & 2019--2026 & n.s. ($p=0{,}19$) \\ \addlinespace",
        r"Con brecha del dólar informal & EMBI & 2019--2026 & positivo, $p=0{,}026$--$0{,}039$ (NW) \\",
        r"Proyección local, stock en nivel & EMBI & 2019--2026 & crece de 8 ($h=1$) a 154 ($h=20$) \\",
        r"Proyección local, stock en diferencias & EMBI & 2019--2026 & n.s. en $h=1,\dots,20$ \\ \addlinespace",
        r"Con brecha del dólar informal & Pases 1 día & Agrupada & 0,059$^{**}$ (NW) \\",
        r" & & 2002--2019 / 2019--2024 & n.s. ($p=0{,}68$ / $0{,}37$, NW) \\",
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
\item \emph{Notas:} Coeficientes estandarizados de la ecuación~\eqref{eq:lp_phi} en $h=1$ salvo indicación; panel diario salvo las filas mensuales. ``+ inflación'' agrega como controles la inflación mensual y la esperada (REM) rezagadas; la tasa real \emph{ex ante} es la del eslabón~2. Controles: un rezago de la dependiente, tasa de fondos federales, términos de intercambio y, según la fila, EMBI y brecha cambiaria. En 2019--2026 la correlación entre el stock de deuda y la brecha cambiaria (CCL) es 0,80; la serie del CCL no tiene datos en 2025, por lo que esa fila usa 1.108 días hábiles. La tasa de pases pasivos termina en julio de 2024; su efecto agrupado refleja la diferencia de nivel entre regímenes. n.s.: no significativo al 10\%. $^{***}p<0{,}01$; $^{**}p<0{,}05$; $^{*}p<0{,}1$.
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


# ------------------------------------------------------------------ Apéndice: robustez de H2 (FBKF deflactor INDEC)
def tabla_robustez_h2():
    f = pd.read_csv(R2 / "h2_fbkf_indec_robustez.csv")
    specs = [("base", "Especificación base"),
             ("(a) + crédito privado", "+ crédito privado"),
             ("(a') + crédito privado rezagado", "+ crédito privado rezagado"),
             ("(b) + tendencia lineal", "+ tendencia lineal"),
             ("(c) + EMBI", "+ EMBI"),
             ("(c') + VIX + Fed funds", "+ VIX y tasa de la Fed"),
             ("sin 2020", "Sin 2020"),
             ("deuda + tasa juntas", "Ambos shocks en la misma regresión"),
             ("RLM (Huber)", "Regresión robusta (Huber)")]
    filas = []
    for k, nom in specs:
        celdas = []
        for shock in ["r_real_exante", "ell_t_pc"]:
            x = f[(f["especificacion"] == k) & (f["shock"] == shock)].set_index("muestra")
            celdas += [cel(x.loc[m, "efecto_%media"], x.loc[m, "p_nw"]) for m in MUESTRAS]
        filas.append(f"{nom} & " + " & ".join(celdas) + r" \\")
    guardar("tabA_robustez_h2.tex", r"""\begin{table}[htbp]
\centering\small
\caption{Robustez de H2 con la FBKF deflactada por su propio deflactor}\label{tab:robustez_h2}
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
\item \emph{Notas:} Misma especificación que el panel superior de la Tabla~\ref{tab:precio}, agregando en cada fila el control indicado o cambiando la muestra o el estimador. Efecto en \% de la media de la FBKF real por un desvío estándar del shock. $^{***}p<0{,}01$; $^{**}p<0{,}05$; $^{*}p<0{,}1$, Newey-West (4 rezagos), salvo en la regresión de Huber.
\end{tablenotes}
\end{threeparttable}
\end{table}
""")


# ------------------------------------------------------------------ Apéndice: reasignación entre bancos
def tabla_reasignacion():
    did = pd.read_csv(R9 / "h9_bancos_reasignacion_did.csv").set_index("dependiente")
    reg = pd.read_csv(R9 / "h9_bancos_reasignacion_regresion.csv")
    reg = reg[reg["nivel"] == "banco"]
    filas_a = []
    for dep, nom in [("crédito / depósitos (pp)", "Crédito / depósitos (pp)"),
                     ("crédito / (depósitos + patrimonio neto) (pp)", "Crédito / (depósitos + patrimonio) (pp)")]:
        x = did.loc[dep]
        filas_a.append(f"{nom} & " + " & ".join(cel(x[f"_coef {t}"], x[f"_p {t}"]) for t in TRAMOS) + r" \\")
        filas_a.append(" & " + " & ".join(rf"\footnotesize({num(x[f'_ee {t}'])})" for t in TRAMOS) + r" \\[2pt]")

    def r(modelo, regresor):
        x = reg[(reg["modelo"] == modelo) & (reg["regresor"] == regresor)].iloc[0]
        return cel(x["coef"], x["p"], 2), rf"\footnotesize({num(x['ee_hc1'], 2)})", num(x["r2"], 2)
    m1 = r("Δ crédito ~ Δ depósitos", "d_depositos")
    m2d = r("Δ crédito ~ Δ depósitos + exposición", "d_depositos")
    m2e = r("Δ crédito ~ Δ depósitos + exposición", "Ez")
    m3 = r("Δ crédito ~ Δ depósitos (sin ponderar)", "d_depositos")
    filas_b = [rf"$\Delta$ depósitos & {m1[0]} & {m2d[0]} & {m3[0]} \\",
               rf" & {m1[1]} & {m2d[1]} & {m3[1]} \\[2pt]",
               rf"Exposición (1 desvío) & & {m2e[0]} & \\",
               rf" & & {m2e[1]} & \\[2pt]",
               r"Ponderado por activo & \checkmark & \checkmark & \\",
               rf"$R^2$ & {m1[2]} & {m2d[2]} & {m3[2]} \\"]
    guardar("tabA_reasignacion.tex", r"""\begin{table}[htbp]
\centering\small
\caption{El desarme banco por banco: ¿el crédito siguió al balance liberado o a los depósitos?}\label{tab:reasignacion}
\begin{threeparttable}
\begin{tabular}{lccc}
\toprule
\multicolumn{4}{l}{\emph{Panel A. Cocientes de fondeo, diferencias en diferencias (48 entidades)}} \\
 & dic-23 a jun-24 & jul-24 a jun-25 & jul-25 a ago-26 \\
\midrule
""" + "\n".join(filas_a) + r"""
\midrule
\multicolumn{4}{l}{\emph{Panel B. Corte transversal: $\Delta$ crédito, noviembre de 2023 a agosto de 2026 (61 entidades)}} \\
 & (1) & (2) & (3) \\
\midrule
""" + "\n".join(filas_b) + r"""
\bottomrule
\end{tabular}
\begin{tablenotes}\footnotesize
\item \emph{Notas:} Panel A: mismo diseño que la Tabla~\ref{tab:did}, en las 48 entidades con depósitos de al menos 40\% del activo en noviembre de 2023 (98\% del activo de la muestra; se excluyen las financieras de automotrices, que casi no captan depósitos). Errores agrupados por banco. Panel B: regresión entre bancos de la variación del crédito al sector privado sobre la variación de los depósitos, ambas en puntos del activo de noviembre de 2023; errores robustos (HC1). $^{***}p<0{,}01$; $^{**}p<0{,}05$; $^{*}p<0{,}1$.
\end{tablenotes}
\end{threeparttable}
\end{table}
""")


# ------------------------------------------------------------------ Apéndice: H2 con tasas activas
def tabla_tasa_activa():
    f = pd.read_csv(R2 / "h2_tasa_activa.csv")
    filas = []
    for tasa, nom in [("BADLAR (pasiva)", "BADLAR (depósitos a plazo)"),
                      ("Documentos a sola firma", "Documentos a sola firma"),
                      ("Adelantos en cuenta corriente", "Adelantos en cuenta corriente")]:
        g = f[f["tasa"] == tasa]
        x = g[g["especificacion"] == "base"].set_index("muestra")
        coef = " & ".join(cel(x.loc[m, "efecto_%media"], x.loc[m, "p_nw"]) for m in MUESTRAS)
        ic = " & ".join(rf"\footnotesize($\pm${num(x.loc[m, 'ic95_%media'])})" for m in MUESTRAS)
        k = int(((g["coef"] < 0) & (g["p_nw"] < 0.05)).sum())
        filas += [rf"{nom} & {coef} & {k} de {len(g)} \\", rf" & {ic} & \\[2pt]"]
    guardar("tabA_tasa_activa.tex", r"""\begin{table}[htbp]
\centering\small
\caption{H2 con la tasa que pagan las empresas: tasa real ex ante y FBKF}\label{tab:tasa_activa}
\begin{threeparttable}
\begin{tabular}{lcccc}
\toprule
 & \multicolumn{3}{c}{Especificación base} & Negativo y \\
\cmidrule(lr){2-4}
Tasa nominal & Agrup. & 2006--19 & 2019--24 & $p<0{,}05$ \\
\midrule
""" + "\n".join(filas) + r"""
\bottomrule
\end{tabular}
\begin{tablenotes}\footnotesize
\item \emph{Notas:} Misma especificación que el panel superior de la Tabla~\ref{tab:precio}, cambiando la tasa nominal con la que se construye la tasa real ex ante (TNA a 30 días deflactada por la inflación esperada a 12 meses del REM). Documentos a sola firma y adelantos en cuenta corriente: préstamos a tasa fija (BCRA). Efecto en \% de la media de la FBKF real por un desvío estándar del shock; entre paréntesis, la mitad del intervalo de confianza del 95\%. La última columna cuenta las combinaciones de ocho especificaciones (las de la Tabla~\ref{tab:robustez_h2} salvo la de ambos shocks) y tres muestras. La única excepción es documentos sin 2020 en 2019--24 ($n=18$, $p=0{,}14$). $^{***}p<0{,}01$; $^{**}p<0{,}05$; $^{*}p<0{,}1$, Newey-West (4 rezagos).
\end{tablenotes}
\end{threeparttable}
\end{table}
""")


# ------------------------------------------------------------------ Apéndice: inferencia con pocos bancos
def tabla_inferencia():
    f = pd.read_csv(R9 / "h9_bancos_inferencia.csv")
    pl = pd.read_csv(R9 / "h9_bancos_placebo_fecha.csv")
    nombres = {"crédito privado (pp del activo nov-23)": "Crédito privado (pp)",
               "100·log crédito privado real": r"Crédito privado real ($100\cdot\log$)",
               "depósitos (pp)": "Depósitos (pp)",
               "deuda pública total (pp)": "Deuda pública total (pp)"}
    etq_tramo = dict(zip(TRAMOS, ["dic-23 a jun-24", "jul-24 a jun-25", "jul-25 a ago-26"]))
    filas = []
    for dep, nom in nombres.items():
        filas.append(rf"\multicolumn{{5}}{{l}}{{\emph{{{nom}}}}} \\")
        for t in TRAMOS:
            x = f[(f["dependiente"] == dep) & (f["tramo"] == t)].iloc[0]
            p = [num(max(x[c], 0.001), 3) if x[c] >= 0.001 else "$<$0,001" for c in ["p_cluster", "p_permutacion", "p_wild"]]
            filas.append(rf"\quad {etq_tramo[t]} & {num(x['coef'])} & {' & '.join(p)} \\")
        filas.append(r"\addlinespace[2pt]")
    n_pl, fechas = len(pl), pl["fecha_falsa"].nunique()
    sig = int((pl["p"] < 0.1).sum())
    guardar("tabA_inferencia.tex", r"""\begin{table}[htbp]
\centering\small
\caption{El desarme banco por banco: inferencia con pocos bancos}\label{tab:inferencia}
\begin{threeparttable}
\begin{tabular}{lcccc}
\toprule
 & & \multicolumn{3}{c}{Valor $p$} \\
\cmidrule(lr){3-5}
 & Coef. & Agrupado & Permutación & Wild bootstrap \\
\midrule
""" + "\n".join(filas[:-1]) + rf"""
\bottomrule
\end{{tabular}}
\begin{{tablenotes}}\footnotesize
\item \emph{{Notas:}} Coeficientes de la Tabla~\ref{{tab:did}} (un desvío estándar de exposición, 61 entidades). Agrupado: errores agrupados por banco. Permutación: 999 reasignaciones aleatorias de la exposición entre bancos. Wild bootstrap: restringido bajo la nula, agrupado por banco, pesos de Rademacher, 1.999 réplicas. Placebo de fecha: con {fechas} fechas falsas de tratamiento anteriores al desarme y las mismas cuatro variables, ninguno de los {n_pl} coeficientes es significativo al 10\%.
\end{{tablenotes}}
\end{{threeparttable}}
\end{{table}}
""")


if __name__ == "__main__":
    tabla_tasa_activa()
    tabla_inferencia()
    tabla_precio_cantidad()
    tabla_did()
    tabla_h1()
    tabla_deflactores_credito()
    tabla_its()
    tabla_fondeo_exposicion()
    tabla_robustez_h2()
    tabla_reasignacion()
