# Sección 4: eslabón 2, tasa real -> inversión y crédito (H2)
md(r"""
# 4. Eslabón 2: ¿la tasa real deprime la inversión? Precio contra cantidad

**Pregunta.** El modelo supone que el déficit crece con la tasa porque una tasa alta deprime la inversión, la actividad
y la recaudación. El primer paso de esa cadena es testeable: ¿la tasa real *ex ante* reduce la formación bruta de
capital fijo (FBKF)? Y, en paralelo, ¿el **stock** de deuda remunerada la reduce aunque la tasa no se mueva (canal de
cantidad)?

**Especificación.** Con el panel trimestral, para cada *shock* $s$ y cada muestra:
$$k_{t} = \alpha + \beta\, s_{t-1} + \rho\, k_{t-1} + \theta\,\text{EMAE}_t + \kappa\,\text{ITCRM}_t + [\text{confusor}] + \varepsilon_t ,$$
con $k_t$ la FBKF real per cápita, todos los regresores estandarizados y errores de **Newey-West con 4 rezagos** (un
año de autocorrelación trimestral). Para comparar dependientes distintas, el coeficiente se expresa como
$$\text{efecto} = 100\,\frac{\hat\beta}{\bar k}\quad\text{(\% de la media de la dependiente por un desvío estándar del shock)},$$
y el intervalo de confianza al 95 % como $\pm 100 \cdot 1{,}96\,\widehat{ee}_{NW}/\bar k$.

Los dos *shocks* son el **precio**, la tasa real *ex ante* (sección 1.4), y la **cantidad**, el stock de deuda
remunerada real per cápita. Las muestras son la agrupada (sin convertibilidad), 2006–2019 y 2019–2024 (la FBKF
termina en 2024).
""")

code(r"""
FB = "fbkf_trimestral_real_ipc_empalmado"           # versión inicial (deflactada por IPC)
FBI = "fbkf_trimestral_real_deflactor_indec"         # FBKF real de Cuentas Nacionales
PR = "prestamos_sector_privado_real_ipc_empalmado"
NW_LAGS = 4
pt["ell_t_percapita"] = pt["ell_t_bcra_real_ipc_empalmado"] / pt["poblacion_interpolada"]   # versión original (doble división)
pt["ell_t_pc"] = pt["ell_t_bcra_real_ipc_empalmado"]                                        # corregida
DEFLACTORES = {"IPC empalmado": FB, "IPC oficial": "fbkf_trimestral_real_ipc_oficial",
               "CER": "fbkf_trimestral_real_cer", "Deflactor FBKF (INDEC)": FBI}
for c in ["ell_t_percapita", "ell_t_pc", "r_real_exante", PR, *DEFLACTORES.values()]:
    pt[f"{c}_lag1"] = pt[c].shift(1)
pt["tendencia"] = np.arange(len(pt))
muestra = pt[pt["regimen"] != "convertibilidad"].copy()

REG_A = ["post_default", "cepo_i", "flotacion"]
REG_B = ["cepo_ii", "bandas"]
MUESTRAS = {"Agrupada": None, "2006–2019": REG_A, "2019–2024": REG_B}
NOM_SHOCK = {"r_real_exante": "Tasa real ex ante", "ell_t_pc": "Stock de deuda remunerada",
             "ell_t_percapita": "Stock de deuda (v1)"}

def estimar(dep, shock, extra=(), regimenes=None, hasta=None, quitar=None):
    regs = [f"{shock}_lag1", f"{dep}_lag1", "emae_desestacionalizado", "itcrm", *extra]
    d = muestra.dropna(subset=[dep, *regs])
    if hasta is not None:
        d = d.loc[:hasta]
    if regimenes is not None:
        d = d[d["regimen"].isin(regimenes)]
    if quitar is not None:
        d = d[~quitar(d)]
    X = sm.add_constant((d[regs] - d[regs].mean()) / d[regs].std())
    return d, X, sm.OLS(d[dep], X).fit(), sm.OLS(d[dep], X).fit(cov_type="HAC", cov_kwds={"maxlags": NW_LAGS})

def fila(dep, shock, etiqueta, muestra_nombre, **kw):
    d, X, ols, nw = estimar(dep, shock, **kw)
    k, media = f"{shock}_lag1", d[dep].mean()
    return {"dep": dep, "shock": shock, "especificacion": etiqueta, "muestra": muestra_nombre,
            "periodo": f"{d.index.min():%Y}–{d.index.max():%Y}", "n": int(ols.nobs), "coef": ols.params[k],
            "p_ols": ols.pvalues[k], "p_nw": nw.pvalues[k], "dw": sm.stats.stattools.durbin_watson(ols.resid),
            "efecto_%media": 100 * ols.params[k] / media, "ic95_%media": 100 * 1.96 * nw.bse[k] / media}
print("Trimestres con tasa real ex ante (sin convertibilidad):", muestra["r_real_exante"].notna().sum())
print("Correlación entre la deuda v1 (doble división) y la corregida:", ar(pt[["ell_t_percapita", "ell_t_pc"]].corr().iloc[0, 1], 4))
""")

md(r"""
**Nota sobre la doble división.** La primera versión dividía por la población una serie que ya era per cápita. Las dos
series tienen una correlación de prácticamente 1 (difieren por el crecimiento de la población, ~1 % anual) y, como el
regresor se estandariza, la corrección no cambia nada sustantivo. Desde acá se usa la serie corregida (`ell_t_pc`),
salvo en las tablas que reproducen la versión inicial.

## 4.1 Tabla 1 del paper: el precio contra la cantidad

Cuatro combinaciones de dependiente y *shock*, en tres muestras. La dependiente principal es la **FBKF deflactada por
su propio deflactor** (cantidades); la segunda es la versión inicial, deflactada por el IPC, que mezcla cantidad con el
precio relativo de los bienes de capital.
""")

code(r"""
filas = []
for nombre, dep in DEFLACTORES.items():
    for shock in ["r_real_exante", "ell_t_pc"]:
        for m, r in MUESTRAS.items():
            f = fila(dep, shock, "base", m, regimenes=r)
            f["deflactor"] = nombre
            filas.append(f)
tdefl = pd.DataFrame(filas)
tdefl.to_csv(RES / "h2_fbkf_deflactores.csv", index=False)

def bloque(defl):
    out = {}
    for shock in ["r_real_exante", "ell_t_pc"]:
        x = tdefl[(tdefl["deflactor"] == defl) & (tdefl["shock"] == shock)].set_index("muestra")
        out[f"{NOM_SHOCK[shock]}"] = [cel(x.loc[m, "efecto_%media"], x.loc[m, "p_nw"]) for m in MUESTRAS]
        out[f"  IC 95 % ({NOM_SHOCK[shock].split()[0].lower()})"] = [f"±{ar(x.loc[m, 'ic95_%media'])}" for m in MUESTRAS]
        out[f"  n ({NOM_SHOCK[shock].split()[0].lower()})"] = [str(int(x.loc[m, "n"])) for m in MUESTRAS]
    return out

H_MAX = 8
def proyeccion_local(dep, shock, regimenes=None, diferencia=True, H=H_MAX, hasta=None):
    d = pt.copy() if hasta is None else pt.loc[:hasta].copy()
    s = d[shock].diff() if diferencia else d[shock]
    d["S"], d["S2"], d["Yl"] = s.shift(1), s.shift(2), d[dep].shift(1)
    d["E"], d["I"] = d["emae_desestacionalizado"].shift(1), d["itcrm"].shift(1)
    cols, filas = ["S", "S2", "Yl", "E", "I"], []
    for h in range(H + 1):
        d["Y"] = d[dep].shift(-h)
        x = d[d["regimen"] != "convertibilidad"].dropna(subset=["Y", *cols])
        if regimenes is not None:
            x = x[x["regimen"].isin(regimenes)]
        X = sm.add_constant((x[cols] - x[cols].mean()) / x[cols].std())
        m = sm.OLS(x["Y"], X).fit(cov_type="HAC", cov_kwds={"maxlags": max(NW_LAGS, h + 1)})
        media = x[dep].mean()
        filas.append({"h": h, "n": len(x), "efecto_%media": 100 * m.params["S"] / media,
                      "ic95_%media": 100 * 1.96 * m.bse["S"] / media, "p_nw": m.pvalues["S"]})
    return pd.DataFrame(filas)

lp_tasa = {m: proyeccion_local(FBI, "r_real_exante", regimenes=r) for m, r in MUESTRAS.items()}
cuenta = [f"{int(((t['p_nw'] < 0.05) & (t['efecto_%media'] < 0)).sum())} de 9" for t in lp_tasa.values()]

t1 = {}
for defl, etq in [("Deflactor FBKF (INDEC)", "A. FBKF real (deflactor de la FBKF)"), ("IPC empalmado", "B. FBKF deflactada por IPC (versión inicial)")]:
    t1[etq] = ["", "", ""]
    t1.update({f"{k} [{etq[0]}]": v for k, v in bloque(defl).items()})
t1["C. Proyección local, tasa real en Δ: horizontes con efecto negativo (p<0,05)"] = cuenta
T1 = pd.DataFrame(t1, index=list(MUESTRAS)).T
T1.columns = ["Agrupada", "2006–2019", "2019–2024"]
T1.index = [re.sub(r" \[[AB]\]$", "", i) for i in T1.index]
T1.index.name = "Efecto en % de la media"
tabla_latex(T1, "Tabla 4.1 (Tabla 1 del paper). Inversión real: el precio contra la cantidad", "t4_1_precio_cantidad",
            alinear="rrr", lineas_antes=("B. FBKF deflactada por IPC (versión inicial)",
                                         "C. Proyección local, tasa real en Δ: horizontes con efecto negativo (p<0,05)"),
            negrita=pd.DataFrame({c: [i == "Tasa real ex ante" for i in T1.index] for c in T1.columns}, index=T1.index),
            nota="Cada celda es una regresión de la FBKF real per cápita sobre el shock rezagado, un rezago de la FBKF, el "
                 "EMAE y el ITCRM, con regresores estandarizados. Efecto en % de la media de la FBKF por un desvío "
                 "estándar del shock. Newey-West (4 rezagos). La fila C cuenta los horizontes h = 0,…,8 con efecto "
                 "negativo significativo cuando el shock es la variación de la tasa (sección 4.6).")
x = tdefl[tdefl["deflactor"] == "Deflactor FBKF (INDEC)"].set_index(["shock", "muestra"])
for m, ref in [("Agrupada", -4.6), ("2006–2019", -6.0), ("2019–2024", -6.5)]:
    anotar("H2", f"Tabla 1: tasa real, FBKF INDEC, {m} (% media)", x.loc[("r_real_exante", m), "efecto_%media"], ref, "Tabla 1 / §5.2")
anotar("H2", "Tabla 1: horizontes con efecto negativo, 2006–2019", int(cuenta[1].split()[0]), 8, "§5.2: '8 de los 9 horizontes'")
""")

md(r"""
**Cómo leer la tabla.** Cada número es el efecto de un desvío estándar más del *shock* sobre la FBKF, en % de su media:
"−4,6" significa que la inversión real es 4,6 % más baja que su promedio. Debajo de cada efecto está la mitad del
intervalo de confianza al 95 % y la cantidad de trimestres. El bloque A usa la FBKF en cantidades (la medida correcta);
el B, la versión inicial deflactada por el IPC. La fila C resume el test de horizontes de la sección 4.6.
""")
analisis("H2_TABLA1")

md(r"""
## 4.2 Cinco confusores

¿El efecto de la tasa sobre la FBKF (versión inicial, deflactada por IPC) sobrevive a controlar por variables que
podrían mover a la vez la tasa y la inversión? Se agregan, de a uno: (a) el crédito privado contemporáneo, (a′) el
crédito rezagado, (b) una tendencia lineal, (c) el EMBI y (c′) el VIX más la tasa de la Fed. Son 6 especificaciones × 3
muestras = 18 regresiones por *shock*.
""")

code(r"""
ESPECIFICACIONES = {"base": [], "(a) + crédito privado": [PR], "(a') + crédito rezagado": [f"{PR}_lag1"],
                    "(b) + tendencia lineal": ["tendencia"], "(c) + EMBI": ["riesgo_pais_embi"],
                    "(c') + VIX + Fed": ["vix", "fed_funds_rate"]}
filas = [fila(FB, s, e, m, extra=x, regimenes=r) for s in ["r_real_exante", "ell_t_percapita"]
         for e, x in ESPECIFICACIONES.items() for m, r in MUESTRAS.items()]
tconf = pd.DataFrame(filas)
tconf.to_csv(RES / "h2_fbkf_dos_shocks.csv", index=False)
piv = {}
for s in ["r_real_exante", "ell_t_percapita"]:
    x = tconf[tconf["shock"] == s]
    for e in ESPECIFICACIONES:
        y = x[x["especificacion"] == e].set_index("muestra")
        piv[(NOM_SHOCK[s], e)] = [cel(y.loc[m, "efecto_%media"], y.loc[m, "p_nw"]) for m in MUESTRAS]
T42 = pd.DataFrame(piv, index=["Agrupada", "2006–2019", "2019–2024"]).T
T42.index = [f"{a}: {b}" for a, b in T42.index]; T42.index.name = "Shock: especificación"
tabla_latex(T42, "Tabla 4.2. FBKF (deflactada por IPC): la tasa real y el stock con cinco confusores", "t4_2_confusores",
            alinear="rrr", lineas_antes=("Stock de deuda (v1): base",),
            nota="Efecto en % de la media por un desvío estándar; estrellas con Newey-West (4 rezagos). El stock es la "
                 "versión inicial (v1), como en el análisis original.")
tasa = tconf[tconf["shock"] == "r_real_exante"]
n_ok = int(((tasa["p_nw"] < 0.05) & (tasa["efecto_%media"] < 0)).sum())
print(f"Tasa real: efecto negativo y significativo al 5 % en {n_ok} de {len(tasa)} combinaciones")
anotar("H2", "Tasa real con confusores: combinaciones negativas y significativas (de 18)", n_ok, 16, "Apéndice C: '16 de 18 combinaciones'")
""")

md(r"""
**Cómo leer la tabla.** Las seis primeras filas son la tasa real; las seis últimas, el stock de deuda. En cada fila se
agrega un confusor a la especificación base. Un efecto que conserva signo y estrellas a lo largo de su bloque es robusto
a esos confusores.
""")
analisis("H2_CONFUSORES")

md(r"""
## 4.3 Misma muestra, los dos *shocks* juntos, sin 2020 y regresión robusta

Tres chequeos más sobre la versión inicial:

- **Misma muestra.** La tasa real tiene menos observaciones que el stock (por el hueco del REM). Si se estiman en la
  misma muestra y los resultados no cambian, la diferencia no es de muestra.
- **Juntos.** Si los dos *shocks* sobreviven en la misma regresión, son canales distintos.
- **Sin 2020 y regresión de Huber.** El año de la pandemia es un outlier evidente; la regresión robusta (estimador M de
  Huber) pondera menos las observaciones extremas sin eliminarlas.
""")

code(r"""
base = [f"{FB}_lag1", "emae_desestacionalizado", "itcrm"]
comun = muestra.dropna(subset=[FB, "ell_t_percapita_lag1", "r_real_exante_lag1", *base])
filas = []
for m, r in MUESTRAS.items():
    d = comun if r is None else comun[comun["regimen"].isin(r)]
    for nombre, shocks in [("solo deuda", ["ell_t_percapita_lag1"]), ("solo tasa", ["r_real_exante_lag1"]),
                           ("deuda + tasa", ["ell_t_percapita_lag1", "r_real_exante_lag1"])]:
        X = sm.add_constant((d[shocks + base] - d[shocks + base].mean()) / d[shocks + base].std())
        nw = sm.OLS(d[FB], X).fit(cov_type="HAC", cov_kwds={"maxlags": NW_LAGS})
        for s in shocks:
            filas.append({"Muestra": m, "Modelo": nombre, "Regresor": "deuda" if "ell" in s else "tasa real",
                          "Coef. × 1.000": cel(nw.params[s] * 1000, nw.pvalues[s], 2), "p NW": pv(nw.pvalues[s]), "n": len(d),
                          "_coef": nw.params[s], "_p": nw.pvalues[s]})
mm_ = pd.DataFrame(filas)
mm_.drop(columns=["Coef. × 1.000", "p NW"]).to_csv(RES / "h2_fbkf_misma_muestra.csv", index=False)
T43 = sin_repetir(mm_.drop(columns=["_coef", "_p"]).set_index("Muestra"))
tabla_latex(T43, "Tabla 4.3. FBKF (IPC): los dos shocks en la misma muestra y juntos", "t4_3_misma_muestra",
            alinear="llrrr", lineas_antes=("2006–2019", "2019–2024"),
            nota="Coeficientes × 1.000 (la FBKF real per cápita está en miles de pesos de 2016 por habitante). "
                 "Newey-West (4 rezagos).")

sin2020 = lambda d: d.index.year == 2020
filas = []
for m, r in [("Agrupada", None), ("2019–2024", REG_B)]:
    d, X, ols, nw = estimar(FB, "r_real_exante", regimenes=r, quitar=sin2020)
    filas.append({"Chequeo": f"Sin 2020, {m}", "Coef. × 1.000": cel(1000 * ols.params["r_real_exante_lag1"], nw.pvalues["r_real_exante_lag1"], 2),
                  "p": pv(nw.pvalues["r_real_exante_lag1"]), "n": int(ols.nobs)})
d, X, ols, nw = estimar(FB, "r_real_exante")
rlm = sm.RLM(d[FB], X, M=sm.robust.norms.HuberT()).fit()
filas.append({"Chequeo": "Huber (RLM), Agrupada", "Coef. × 1.000": cel(1000 * rlm.params["r_real_exante_lag1"], rlm.pvalues["r_real_exante_lag1"], 2),
              "p": pv(rlm.pvalues["r_real_exante_lag1"]), "n": int(ols.nobs)})
T44 = pd.DataFrame(filas).set_index("Chequeo")
corr_dt = muestra[["ell_t_percapita", "r_real_exante"]].corr().iloc[0, 1]
tabla_latex(T44, "Tabla 4.4. FBKF (IPC) y tasa real: sin 2020 y regresión robusta", "t4_4_robustez", alinear="rrr",
            nota=f"Sin 2020: p de Newey-West. Huber: p del estimador M. Correlación trimestral entre la deuda y la "
                 f"tasa real: {ar(corr_dt, 2)}.")
anotar("H2", "Correlación entre deuda y tasa real (trimestral)", corr_dt, -0.24, "Apéndice C: −0,24")
""")

md(r"""
**Cómo leer las tablas.** En la 4.3, cada bloque de muestra tiene tres modelos: solo la deuda, solo la tasa, y los dos
juntos (dos filas, una por regresor). Los coeficientes están multiplicados por 1.000 para que se lean. En la 4.4, cada
fila es un chequeo de robustez del efecto de la tasa.
""")
analisis("H2_ROBUSTEZ")

md(r"""
## 4.4 El deflactor de la inversión resuelve el "signo equivocado" del stock

La versión inicial encontraba que **más deuda se asociaba a más inversión**, el signo contrario al del modelo. El panel
trae cuatro versiones de la FBKF real per cápita: tres deflactadas por precios al consumidor (IPC oficial, IPC
empalmado y CER), que miden inversión nominal **en unidades de consumo**, y una deflactada por el **deflactor implícito
de la FBKF** de Cuentas Nacionales, que mide cantidades. Como buena parte de los bienes de capital es importada, el
precio relativo de la inversión se mueve con el tipo de cambio, y las tres primeras mezclan cantidad con ese precio.
""")

code(r"""
corr = pt[list(DEFLACTORES.values())].set_axis(list(DEFLACTORES), axis=1).corr()
corr.index.name = "Correlación (niveles)"
tabla_latex(corr, "Tabla 4.5. Correlación entre las cuatro versiones de la FBKF real per cápita", "t4_5_corr_deflactores", dec=2)
anotar("H2", "Correlación FBKF IPC empalmado vs. FBKF INDEC", corr.loc["IPC empalmado", "Deflactor FBKF (INDEC)"], 0.2, "§5.2: 'apenas 0,2'")

ccr = []
for hasta, ventana in [("2024-12-31", "hasta 2024-T4"), (None, "hasta 2026-T2")]:
    for shock in ["r_real_exante", "ell_t_percapita"]:
        for e in ["base", "(b) + tendencia lineal", "(c) + EMBI", "(c') + VIX + Fed"]:
            for m, r in {"Agrupada": None, "2006–2019": REG_A, "2019–2026": REG_B}.items():
                f = fila(PR, shock, e, m, extra=ESPECIFICACIONES[e], regimenes=r, hasta=hasta)
                f["ventana"] = ventana
                ccr.append(f)
tcred = pd.DataFrame(ccr)
tcred.to_csv(RES / "h2_credito_dos_shocks.csv", index=False)

filas = {}
for defl in DEFLACTORES:
    celdas = []
    for shock in ["r_real_exante", "ell_t_pc"]:
        x = tdefl[(tdefl["deflactor"] == defl) & (tdefl["shock"] == shock)].set_index("muestra")
        celdas += [cel(x.loc[m, "efecto_%media"], x.loc[m, "p_nw"]) for m in MUESTRAS]
    filas[f"A. FBKF, {defl}"] = celdas
x = tcred[(tcred["especificacion"] == "base") & (tcred["ventana"] == "hasta 2026-T2")]
celdas = []
for shock in ["r_real_exante", "ell_t_percapita"]:
    y = x[x["shock"] == shock].set_index("muestra")
    celdas += [cel(y.loc[m, "efecto_%media"], y.loc[m, "p_nw"]) for m in ["Agrupada", "2006–2019", "2019–2026"]]
filas["B. Crédito privado real, hasta 2026-T2"] = celdas
TA4 = pd.DataFrame(filas, index=["Tasa: Agrup.", "Tasa: 2006–19", "Tasa: 2019–24", "Stock: Agrup.", "Stock: 2006–19", "Stock: 2019–24"]).T
TA4.index.name = "Dependiente"
tabla_latex(TA4, "Tabla 4.6 (tabla de deflactores del apéndice del paper). Deflactores de la inversión y crédito como dependiente", "t4_6_deflactores",
            alinear="rrrrrr", lineas_antes=("B. Crédito privado real, hasta 2026-T2",),
            negrita=pd.DataFrame({c: [i == "A. FBKF, Deflactor FBKF (INDEC)" and c.startswith("Stock") for i in TA4.index] for c in TA4.columns}, index=TA4.index),
            nota="Especificación base; efecto en % de la media por un desvío estándar del shock; Newey-West. En el bloque "
                 "B las sub-muestras llegan hasta 2019 y hasta 2026, y el stock es la versión v1.")
for m in MUESTRAS:
    anotar("H2", f"Tabla de deflactores: stock, FBKF INDEC, {m} (% media)",
           tdefl[(tdefl.deflactor == "Deflactor FBKF (INDEC)") & (tdefl.shock == "ell_t_pc") & (tdefl.muestra == m)]["efecto_%media"].iloc[0],
           None, "§5.2: sin efecto agrupada ni antes de 2019; positivo en el segundo cepo")
""")

md(r"""
**Cómo leer las tablas.** La 4.5 es una matriz de correlaciones: 1 es la diagonal, y los valores bajos de la última
columna dicen que las versiones deflactadas por IPC **no miden lo mismo** que la FBKF real de Cuentas Nacionales. En la
4.6, las tres primeras columnas son la tasa real y las tres últimas el stock de deuda; cada fila del bloque A cambia el
deflactor. En negrita, el stock con la FBKF en cantidades.
""")
analisis("H2_DEFLACTORES")

md(r"""
## 4.5 Gráfico de coeficientes: inversión y crédito

Resume la especificación base de la versión inicial: el efecto de cada *shock* (azul, la deuda; rojo, la tasa real) en
cada muestra, para la FBKF y para el crédito privado como dependiente.
""")

code(r"""
fig, axes = plt.subplots(1, 2, figsize=(6.8, 3.1), sharey=True)
paneles = [("(a) Inversión: FBKF real per cápita\n(deflactada por IPC), 2006–2024", tconf, ["Agrupada", "2006–2019", "2019–2024"]),
           ("(b) Crédito al sector privado real\nper cápita, 2004–2026", tcred[tcred["ventana"] == "hasta 2026-T2"], ["Agrupada", "2006–2019", "2019–2026"])]
estilo = {"ell_t_percapita": (AZUL, "o", -0.14, "Stock de deuda remunerada"), "r_real_exante": (ROJO, "s", 0.14, "Tasa real ex ante")}
for ax, (titulo, tabla, mues) in zip(axes, paneles):
    t = tabla[tabla["especificacion"] == "base"]
    for shock, (color, mk, dy, lab) in estilo.items():
        for i, m in enumerate(mues):
            r = t[(t["shock"] == shock) & (t["muestra"] == m)].iloc[0]
            ax.plot([r["efecto_%media"] - r["ic95_%media"], r["efecto_%media"] + r["ic95_%media"]], [i + dy] * 2, color=color, lw=2)
            ax.plot(r["efecto_%media"], i + dy, marker=mk, ms=7, color=color, mec="white", mew=1.5, ls="none", label=lab if i == 0 else None)
    ax.axvline(0, color=MUTED, lw=0.8)
    ax.set_title(titulo, loc="left", fontsize=8.5, color=INK); ax.set_xlabel("% de la media, por 1 desvío del shock")
    ax.grid(axis="x", color=GRID, lw=0.5)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
axes[0].set_yticks(range(3)); axes[0].set_yticklabels(["Agrupada", "Post-default +\nCepo I + Liberación", "Cepo II +\nBandas"])
axes[0].invert_yaxis()
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.55, 1.08), fontsize=8.5)
fig.text(0.01, -0.04, "Figura 4.1. Especificación base, IC 95 % Newey-West.", fontsize=8, color=MUTED)
fig.tight_layout(); guardar(fig, "fig4_1_coeficientes"); plt.show()
""")

md(r"""
**Cómo leer la figura.** Cada punto es un efecto en % de la media de la dependiente; la barra horizontal es su
intervalo de confianza al 95 %. Si la barra cruza la línea vertical del cero, el efecto no es significativo. Arriba de
cada muestra está la deuda (círculo azul) y abajo la tasa real (cuadrado rojo).
""")
analisis("H2_FIGCOEF")

md(r"""
## 4.6 Proyecciones locales con el *shock* en diferencias ($h=0,\dots,8$)

Este es el test que el eslabón 1 no superó. Con un regresor tan persistente como un stock o una tasa, una proyección
local en niveles da coeficientes que crecen con el horizonte por pura persistencia compartida. El *shock* correcto es la
variación:
$$Y_{t+h} = \alpha_h + \beta_h\,\Delta s_{t-1} + \delta_h\,\Delta s_{t-2} + \rho_h Y_{t-1} + \theta_h\,\text{EMAE}_{t-1} + \kappa_h\,\text{ITCRM}_{t-1} + \varepsilon_{t+h}.$$
Los controles se fechan en $t-1$ (predeterminados) y Newey-West usa $\max(4, h+1)$ rezagos. El $n$ cae con $h$: en
2019–2024 la FBKF va de 22 a 14 trimestres, con poca potencia.
""")

code(r"""
DEPS_LP = {"FBKF (IPC empalmado)": FB, "FBKF (deflactor INDEC)": FBI, "Crédito privado": PR}
partes = []
for dn, dep in DEPS_LP.items():
    for shock in ["r_real_exante", "ell_t_pc"]:
        for dif in (True, False):
            for m, r in MUESTRAS.items():
                t = proyeccion_local(dep, shock, regimenes=r, diferencia=dif)
                t.insert(0, "muestra", m); t.insert(0, "shock_def", "Δ" if dif else "nivel")
                t.insert(0, "shock", shock); t.insert(0, "dependiente", dn)
                partes.append(t)
lp = pd.concat(partes, ignore_index=True)
lp.to_csv(RES / "h2_proyecciones_locales.csv", index=False)

def resumen(t):
    sig = t[t["p_nw"] < 0.05]
    signo = "−" if (sig["efecto_%media"] < 0).all() else "+" if (sig["efecto_%media"] > 0).all() else "mixto"
    return f"{signo} en h = {','.join(map(str, sig['h']))}" if len(sig) else "ninguno"
filas = {}
for dn in DEPS_LP:
    for shock in ["r_real_exante", "ell_t_pc"]:
        x = lp[(lp["dependiente"] == dn) & (lp["shock"] == shock) & (lp["shock_def"] == "Δ")]
        filas[f"{dn} ← Δ {NOM_SHOCK[shock].lower()}"] = [resumen(x[x["muestra"] == m]) for m in MUESTRAS]
T46 = pd.DataFrame(filas, index=list(MUESTRAS)).T
T46.index.name = "Dependiente ← shock"
tabla_latex(T46, "Tabla 4.7. Horizontes con efecto significativo (p < 0,05), shock en primeras diferencias", "t4_7_lp_resumen",
            alinear="lll", negrita=pd.DataFrame({c: [i == "FBKF (deflactor INDEC) ← Δ tasa real ex ante" and c == "2006–2019" for i in T46.index] for c in T46.columns}, index=T46.index),
            nota="Signo de los efectos significativos y horizontes (trimestres) en que lo son. Newey-West con max(4, h+1) rezagos.")

PANELES_LP = [("(a) FBKF real (deflactor INDEC) ante\nun aumento de la tasa real ex ante", FBI, "r_real_exante"),
              ("(b) Crédito privado real ante un\naumento de la deuda remunerada", PR, "ell_t_pc")]
fig, axes = plt.subplots(1, 2, figsize=(6.8, 3.0))
for ax, (titulo, dep, shock) in zip(axes, PANELES_LP):
    for m, (color, mk, dx, et) in {"2006–2019": (AZUL, "o", -0.08, "Post-default + Cepo I + Liberación"),
                                   "2019–2024": (ROJO, "s", 0.08, "Cepo II + Bandas")}.items():
        t = proyeccion_local(dep, shock, regimenes=MUESTRAS[m]); x = t["h"] + dx
        ax.fill_between(x, t["efecto_%media"] - t["ic95_%media"], t["efecto_%media"] + t["ic95_%media"], color=color, alpha=0.12, lw=0)
        ax.plot(x, t["efecto_%media"], color=color, lw=2, label=et)
        sig = t["p_nw"] < 0.05
        ax.plot(x[sig], t.loc[sig, "efecto_%media"], marker=mk, ms=6, color=color, mec="white", mew=1.2, ls="none")
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_title(titulo, loc="left", fontsize=8.5, color=INK); ax.set_xlabel("Horizonte (trimestres)")
    ax.set_xticks(range(H_MAX + 1)); limpiar(ax)
axes[0].set_ylabel("% de la media, por 1 desvío del shock")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.53, 1.07), fontsize=8.5)
fig.text(0.01, -0.05, "Figura 4.2 (figura de respuestas por horizonte del apéndice del paper). Bandas: IC 95 % Newey-West. Marcadores: p < 0,05. Shock en primeras diferencias.",
         fontsize=7.5, color=MUTED)
fig.tight_layout(); guardar(fig, "fig4_2_proyecciones_locales"); plt.show()
x = lp_tasa["2006–2019"]
neg = x[(x["p_nw"] < 0.05) & (x["efecto_%media"] < 0)]
print(f"FBKF INDEC ← Δ tasa, 2006–2019: efectos significativos entre {ar(neg['efecto_%media'].max())} % y {ar(neg['efecto_%media'].min())} % de la media")
""")

md(r"""
**Cómo leer la tabla y la figura.** La tabla dice, para cada combinación, en qué horizontes (trimestres después del
*shock*) el efecto es significativo y con qué signo. En la figura, cada línea es una respuesta: el valor en $h$ es el
efecto sobre la dependiente $h$ trimestres después de un aumento de un desvío estándar del *shock*; la banda es el IC al
95 % y los marcadores, los horizontes con $p<0{,}05$. Azul es 2006–2019 y rojo 2019–2024.
""")
analisis("H2_LP")

md(r"""
## 4.7 ¿El canal de cantidad sobre el crédito depende del desarme?

En el segundo cepo, la variación de la deuda reduce el crédito en todos los horizontes. Pero esa muestra incluye el
desarme de 2024, cuando la deuda cayó a cero y el crédito se recuperó. Si el efecto desaparece al cortar la muestra en
2023, está identificado **solo** por ese episodio.
""")

code(r"""
filas = []
for ventana, hasta in [("hasta 2026-T2", None), ("hasta 2023-T4 (antes del desarme)", "2023-12-31")]:
    t = proyeccion_local(PR, "ell_t_pc", regimenes=REG_B, hasta=hasta)
    for _, r in t.iterrows():
        filas.append({"h": int(r["h"]), "ventana": ventana, "celda": cel(r["efecto_%media"], r["p_nw"]), "n": int(r["n"])})
x = pd.DataFrame(filas)
T47 = pd.DataFrame({"Hasta 2026-T2": x[x.ventana.str.startswith("hasta 2026")]["celda"].values,
                    "n (2026)": x[x.ventana.str.startswith("hasta 2026")]["n"].values,
                    "Hasta 2023-T4": x[x.ventana.str.startswith("hasta 2023")]["celda"].values,
                    "n (2023)": x[x.ventana.str.startswith("hasta 2023")]["n"].values},
                   index=pd.Index([str(h) for h in range(H_MAX + 1)], name="h"))
tabla_latex(T47, "Tabla 4.8. Crédito privado ante la variación de la deuda, segundo cepo y bandas, con y sin el desarme",
            "t4_8_desarme", dec=0, nota="Efecto en % de la media del crédito por un desvío estándar de Δ deuda; Newey-West.")
""")

md(r"""
**Cómo leer la tabla.** Cada fila es un horizonte. Las dos columnas de efectos son la misma proyección local con la
muestra cortada en dos fechas distintas. Si el efecto fuera un rasgo estable del segundo cepo, debería verse en las dos.
""")
analisis("H2_DESARME")

md(r"""
## 4.8 ¿Y con una tasa activa? Documentos a sola firma y adelantos en cuenta corriente (tabla del apéndice del paper)

La BADLAR es una tasa **pasiva** (lo que los bancos pagan por depósitos grandes), y en buena parte de la muestra la
administró el BCRA. Quien invierte enfrenta una tasa **activa**. Si el canal de precio es real, el efecto tiene que
mantenerse con la tasa que efectivamente paga quien invierte. Se repite el ejercicio con dos tasas activas de la API del
BCRA (descargadas por `empirico/datos/bcra/descargar_tasas_activas.py`, que no toca los paneles):

- **Documentos a sola firma a tasa fija** (serie 1216): la línea típica de capital de trabajo e inversión de empresas.
- **Adelantos en cuenta corriente a tasa fija** (serie 1199): crédito de corto plazo a empresas.

La tasa real *ex ante* se construye igual que en la sección 1.4: la TNA se capitaliza a 30 días, se descuenta la
inflación esperada del REM a 12 meses y se promedia por trimestre solo si están los tres meses:
$$r^{\,j}_t = \left[\frac{\left(1 + \tfrac{i^{\,j}_t}{100}\cdot\tfrac{30}{365}\right)^{365/30}}{1 + \pi^e_{t,12}/100} - 1\right]\cdot 100,
\qquad j \in \{\text{BADLAR},\ \text{documentos},\ \text{adelantos}\}.$$
La dependiente es la **FBKF en cantidades** (deflactor de Cuentas Nacionales). Para cada tasa y cada muestra hay ocho
especificaciones: la base, los cinco confusores de la sección 4.2, sin 2020 y la regresión de Huber. Son 3 tasas × 3
muestras × 8 = 72 regresiones.
""")

code(r"""
ta = pd.read_csv(RAIZ / "empirico" / "datos" / "bcra" / "tasas_activas_mensual.csv", parse_dates=["fecha"], index_col="fecha")
TASAS = {"r_real_exante": "BADLAR (pasiva)", "r_real_documentos": "Documentos a sola firma",
         "r_real_adelantos": "Adelantos en cuenta corriente"}
for nombre, col in [("r_real_documentos", "tasa_documentos_tna"), ("r_real_adelantos", "tasa_adelantos_tna")]:
    tea_a = (1 + ta[col].reindex(pm.index) / 100 * 30 / 365) ** (365 / 30) - 1
    pm[nombre] = ((1 + tea_a) / (1 + pm["rem_ipc_mediana_12m"] / 100) - 1) * 100
    g = pm[nombre].resample("QE")
    pt[nombre] = g.mean().where(g.count() == 3).reindex(pt.index)
    pt[f"{nombre}_lag1"] = pt[nombre].shift(1)
muestra = pt[pt["regimen"] != "convertibilidad"].copy()     # se rearma con las columnas nuevas

corr_ta = muestra[list(TASAS)].rename(columns=TASAS).corr()
T48a = corr_ta.map(lambda v: ar(v, 3))
T48a.loc["Media (% anual)"] = [ar(v, 1) for v in muestra[list(TASAS)].mean()]
T48a.loc["Trimestres con dato"] = [str(int(v)) for v in muestra[list(TASAS)].notna().sum()]
T48a.index.name = "Tasa real ex ante"
tabla_latex(T48a, "Tabla 4.9. Las tres tasas reales ex ante: correlaciones y medias (trimestral, sin convertibilidad)",
            "t4_9_tasas_activas_corr", alinear="rrr", lineas_antes=("Media (% anual)",),
            nota="Las tres primeras filas son la matriz de correlaciones; las dos últimas, la media y la cantidad de trimestres.")

fig, ax = plt.subplots(figsize=(6.5, 2.8))
for (col, nom), color in zip(TASAS.items(), [INK, AZUL, ROJO]):
    s = pt.loc["2003":, col]
    ax.plot(s.index, s, color=color, lw=1.8 if col == "r_real_exante" else 1.4, label=nom)
ax.axhline(0, color=MUTED, lw=0.8)
ax.set_ylabel("% anual")
ax.set_title("Figura 4.3. Tasa real ex ante: la pasiva (BADLAR) y dos activas", loc="left", fontsize=9, color=INK)
ax.legend(frameon=False, fontsize=8, loc="lower left"); limpiar(ax)
fig.tight_layout(); guardar(fig, "fig4_3_tasas_activas"); plt.show()
""")

md(r"""
**Cómo leer la tabla y la figura.** La tabla es una matriz de correlaciones entre las tres tasas reales (1 en la
diagonal) con dos filas debajo: la media de cada tasa y cuántos trimestres tienen dato. La figura muestra las tres
series. Las activas están por encima de la pasiva (el diferencial es el margen del banco), pero lo que importa para la
regresión, que estandariza el regresor, es si **se mueven juntas**.
""")

code(r"""
ESP_I = {**ESPECIFICACIONES}
filas = []
for shock in TASAS:
    for etiqueta, extra in ESP_I.items():
        for m, r in MUESTRAS.items():
            filas.append(fila(FBI, shock, etiqueta, m, extra=extra, regimenes=r))
    for m, r in MUESTRAS.items():
        filas.append(fila(FBI, shock, "sin 2020", m, regimenes=r, quitar=sin2020))
        d_, X, ols, nw = estimar(FBI, shock, regimenes=r)
        k = f"{shock}_lag1"
        rlm_ = sm.RLM(d_[FBI], X, M=sm.robust.norms.HuberT()).fit()
        filas.append({"dep": FBI, "shock": shock, "especificacion": "RLM (Huber)", "muestra": m, "n": int(ols.nobs),
                      "coef": rlm_.params[k], "p_ols": rlm_.pvalues[k], "p_nw": rlm_.pvalues[k], "dw": np.nan,
                      "efecto_%media": 100 * rlm_.params[k] / d_[FBI].mean(), "ic95_%media": 100 * 1.96 * rlm_.bse[k] / d_[FBI].mean()})
tasa_activa = pd.DataFrame(filas)
tasa_activa["tasa"] = tasa_activa["shock"].map(TASAS)
tasa_activa.to_csv(RES / "h2_tasa_activa.csv", index=False)

base_ta = tasa_activa[tasa_activa["especificacion"] == "base"]
out = {}
for shock, nom in TASAS.items():
    x = base_ta[base_ta["shock"] == shock].set_index("muestra")
    out[nom] = [cel(x.loc[m, "efecto_%media"], x.loc[m, "p_nw"]) for m in MUESTRAS]
    out[f"  IC 95 % ({nom.split()[0].lower()})"] = [f"±{ar(x.loc[m, 'ic95_%media'])}" for m in MUESTRAS]
    out[f"  n ({nom.split()[0].lower()})"] = [str(int(x.loc[m, "n"])) for m in MUESTRAS]
T49 = pd.DataFrame(out, index=list(MUESTRAS)).T
T49.index.name = "Tasa real ex ante"
tabla_latex(T49, "Tabla 4.10. FBKF en cantidades ante la tasa real: pasiva contra activas (especificación base)",
            "t4_10_tasas_activas_base", alinear="rrr",
            nota="Efecto en % de la media de la FBKF (deflactor INDEC) por un desvío estándar de la tasa; estrellas con "
                 "Newey-West (4 rezagos).")

ok = (tasa_activa["coef"] < 0) & (tasa_activa["p_nw"] < 0.05)
res_ta = (tasa_activa.assign(ok=ok).groupby(["tasa", "muestra"], sort=False)
          .agg(neg=("ok", "sum"), tot=("ok", "size"), emin=("efecto_%media", "min"), emax=("efecto_%media", "max"),
               pmax=("p_nw", "max")))
T410 = pd.DataFrame({"Negativas con p < 0,05": [f"{int(a)} de {int(b)}" for a, b in zip(res_ta["neg"], res_ta["tot"])],
                     "Efecto mínimo": [ar(v, 1) for v in res_ta["emin"]], "Efecto máximo": [ar(v, 1) for v in res_ta["emax"]],
                     "p máximo": [pv(v) for v in res_ta["pmax"]]},
                    index=[f"{a}: {b}" for a, b in res_ta.index])
T410.index.name = "Tasa: muestra"
tabla_latex(T410, "Tabla 4.11. Las ocho especificaciones por tasa y muestra: cuántas dan un efecto negativo y significativo",
            "t4_11_tasas_activas_resumen", alinear="rrrr",
            lineas_antes=("Documentos a sola firma: Agrupada", "Adelantos en cuenta corriente: Agrupada"),
            nota="Ocho especificaciones: base, cinco confusores (sección 4.2), sin 2020 y Huber. Efectos en % de la media "
                 "por un desvío estándar; p de Newey-West (de Huber en la regresión robusta).")
NOTA_TA = "Apéndice, tabla de la tasa activa"
for shock, nom in [("r_real_documentos", "documentos"), ("r_real_adelantos", "adelantos")]:
    x = base_ta[base_ta["shock"] == shock].set_index("muestra")
    for m, v in zip(MUESTRAS, {"r_real_documentos": [-3.6, -5.5, -5.7], "r_real_adelantos": [-4.3, -6.2, -6.3]}[shock]):
        anotar("H2", f"Tasa activa ({nom}), base, {m} (% media)", x.loc[m, "efecto_%media"], v, NOTA_TA)
cuenta_ta = tasa_activa.assign(ok=ok).groupby("shock")["ok"].sum()
for shock, nom, v in [("r_real_exante", "BADLAR", 24), ("r_real_documentos", "documentos", 23), ("r_real_adelantos", "adelantos", 24)]:
    anotar("H2", f"Tasa activa: negativas con p<0,05, {nom} (de 24)", cuenta_ta[shock], v, NOTA_TA + ", última columna")
anotar("H2", "Tasa activa: negativas con p<0,05, las dos activas (de 48)", cuenta_ta[["r_real_documentos", "r_real_adelantos"]].sum(), 47,
       "Apéndice, Robustez: '47 de 48 combinaciones'")
exc = tasa_activa[(tasa_activa["shock"] == "r_real_documentos") & (tasa_activa["especificacion"] == "sin 2020") & (tasa_activa["muestra"] == "2019–2024")].iloc[0]
anotar("H2", "Tasa activa: excepción (documentos, sin 2020, 2019–2024), p", exc["p_nw"], 0.14, NOTA_TA + ", nota")
anotar("H2", "Tasa activa: excepción, n", exc["n"], 18, NOTA_TA + ", nota")
fallas = tasa_activa[~ok]
print(f"Negativas y significativas al 5 %: {int(ok.sum())} de {len(tasa_activa)}")
print("Las que no:", fallas[["tasa", "especificacion", "muestra", "efecto_%media", "p_nw"]].round(3).to_string(index=False))

filas = []
for shock, nom in TASAS.items():
    for m, r in MUESTRAS.items():
        t = proyeccion_local(FBI, shock, regimenes=r)
        filas.append({"tasa": nom, "muestra": m, "horizontes": resumen(t), "efecto medio h=0..8": t["efecto_%media"].mean(),
                      "n (h=0→8)": f"{t['n'].iloc[0]}→{t['n'].iloc[-1]}"})
lp_ta = pd.DataFrame(filas)
lp_ta.to_csv(RES / "h2_tasa_activa_lp.csv", index=False)
T411 = lp_ta.pivot(index="tasa", columns="muestra", values="horizontes").loc[list(TASAS.values()), list(MUESTRAS)]
T411.index.name = "FBKF ← Δ tasa real"
tabla_latex(T411, "Tabla 4.12. Proyecciones locales con la tasa en diferencias: horizontes con efecto significativo",
            "t4_12_tasas_activas_lp", alinear="lll",
            nota="Como la Tabla 4.7: signo de los efectos con p < 0,05 y horizontes (trimestres) en que lo son. FBKF deflactor INDEC.")
""")

md(r"""
**Cómo leer las tablas.** La 4.10 es la Tabla 1 del paper (fila de la tasa) repetida con cada tasa: si las filas de
las activas se parecen a la de la BADLAR, el resultado no depende de usar una tasa pasiva. La 4.11 resume las ocho
especificaciones de cada combinación: cuántas dan un efecto negativo con $p<0{,}05$ y entre qué valores se mueve el
efecto. La 4.12 repite el test de horizontes de la sección 4.6, que es el más exigente.
""")
analisis("H2_TASA_ACTIVA")
