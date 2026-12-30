# Sección 3: eslabón 1, deuda -> tasa (H1)
md(r"""
# 3. Eslabón 1: ¿la deuda remunerada sube la tasa de interés? ($\phi$)

**Pregunta.** El modelo supone $r_t=\bar r+\phi\,b_{t-1}$ con $\phi>0$. Si el stock de LELIQ, LEBAC y pases eleva la tasa,
la deuda desplaza al crédito **por precio**.

**Estrategia.** Proyecciones locales (Jordà, 2005) con el panel diario: para cada horizonte $h$, una regresión distinta
$$r_{t+h} = \alpha_h + \beta^{\phi}_h\, s_{t-1} + \rho_h\, r_{t-1} + \Gamma_h' X_t + \varepsilon_{t+h},$$
donde $r_t$ es la BADLAR, la tasa de pases pasivos o el EMBI, el *shock* $s_{t-1}$ es la deuda remunerada real per
cápita del día hábil anterior (en nivel o en primera diferencia) y $X_t$ son controles globales (tasa de la Fed,
precios de materias primas) y, según el caso, el EMBI y la brecha cambiaria. Todos los regresores se **estandarizan**
(media 0, desvío 1): el coeficiente se lee como "cuántos puntos sube la tasa por un desvío estándar más de deuda".

Esta sección recorre el camino completo, con sus callejones sin salida, porque cada uno enseña algo que después se
aplica al eslabón 2: (1) la regresión espuria, (2) el resultado agrupado que desaparece por régimen, (3) el *shock* en
diferencias, (4) el control malo, (5) el confusor cambiario y (6) el horizonte.
""")

md(r"""
## 3.1 La muestra diaria: solo días hábiles

La deuda per cápita se construye dividiendo la serie real (que **ya** es per cápita) otra vez por la población, como
en la versión original del análisis. Es un reescalado casi constante (la población crece ~1 % por año) y, como el
regresor se estandariza, no cambia ningún resultado; se mantiene para reproducir exactamente los números del paper.

Las tasas y el EMBI solo cotizan en días hábiles. El bloque cuenta los días sin BADLAR por día de la semana: si son
sábados, domingos y feriados, **no hay que rellenarlos** (eso inventaría cotizaciones que no existieron).
""")

code(r"""
pd_["ell_t_percapita"] = pd_["ell_t_bcra_real_ipc_empalmado"] / pd_["poblacion_interpolada"]
mh1 = pd_[pd_["regimen"] != "convertibilidad"].copy()
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
nul = mh1.loc[mh1["badlar_bancos_privados_tna"].isna()].index.dayofweek.value_counts().sort_index()
tab = pd.DataFrame({"Días sin BADLAR": nul.values}, index=pd.Index([DIAS[i] for i in nul.index], name="Día"))
tabla_latex(tab, "Tabla 3.0. Días sin dato de BADLAR por día de la semana (2002–2026)", "t3_0_nulos", dec=0)
""")

md(r"""
**Cómo leer la tabla.** Cada fila cuenta los días de ese día de la semana sin cotización de BADLAR.

**Qué muestra.** Casi todos los faltantes son sábados y domingos (en la misma cantidad, como corresponde). Entre
semana, los lunes tienen más faltantes que el resto, por los feriados trasladables a lunes. El patrón es institucional,
no un problema de la fuente: se trabaja solo con días hábiles, que es lo que hace de todos modos la regresión al
descartar filas incompletas.
""")

md(r"""
## 3.2 Primera regresión: escala y regresión espuria

Tres versiones de la misma regresión de la BADLAR sobre la deuda del día anterior, con la tasa de la Fed, los precios
de materias primas y el EMBI como controles:

1. **Sin transformar.** La deuda per cápita es del orden de $10^{-10}$: el coeficiente sale gigantesco y el número de
   condición de la matriz de regresores, enorme.
2. **Estandarizada.** Resuelve la escala, pero el estadístico de **Durbin-Watson** (DW) queda cerca de 0. Un DW cercano
   a 2 indica residuos sin autocorrelación; cercano a 0, autocorrelación positiva extrema: es la firma de una
   **regresión espuria** entre dos series muy persistentes (Granger y Newbold, 1974), con estadísticos $t$ inflados.
3. **Estandarizada + un rezago de la dependiente.** Es la corrección estándar en proyecciones locales: el rezago de la
   tasa absorbe su inercia y el DW vuelve a 2.
""")

code(r"""
COLS_H1 = ["ell_t_percapita", "badlar_bancos_privados_tna", "fed_funds_rate", "ipmp_general", "riesgo_pais_embi"]
dl = mh1[COLS_H1].dropna().copy()
dl["regimen"] = mh1["regimen"].reindex(dl.index)
dl["shock"] = dl["ell_t_percapita"].shift(1)                  # rezago de 1 día hábil
dl["d_shock"] = dl["ell_t_percapita"].diff().shift(1)         # variación del día anterior
dl["badlar_lag1"] = dl["badlar_bancos_privados_tna"].shift(1)
GA = dl["regimen"].isin(["post_default", "cepo_i", "flotacion"])
GB = dl["regimen"].isin(["cepo_ii", "bandas"])
Y = "badlar_bancos_privados_tna"
CTRL = ["fed_funds_rate", "ipmp_general", "riesgo_pais_embi"]

def h1(datos, y, shock, extras, mask=None, hac=None, estandarizar=True):
    # Regresión de y sobre el shock y los controles en las filas de `mask`; regresores estandarizados.
    idx = datos.index if mask is None else datos.index[mask]
    X = datos.loc[idx, [shock, *extras]]
    if estandarizar:
        X = (X - X.mean()) / X.std()
    m = sm.OLS(datos.loc[idx, y], sm.add_constant(X), missing="drop")
    return m.fit() if hac is None else m.fit(cov_type="HAC", cov_kwds={"maxlags": hac})

dw = lambda m: sm.stats.stattools.durbin_watson(m.resid)
modelos = {"(1) sin transformar": h1(dl, Y, "shock", CTRL, estandarizar=False),
           "(2) estandarizada": h1(dl, Y, "shock", CTRL),
           "(3) + rezago de la BADLAR": h1(dl, Y, "shock", ["badlar_lag1", *CTRL])}
tab = pd.DataFrame({k: {"Coef. de la deuda": (f"{m.params['shock']:.3g}".replace(".", ",") if k.startswith("(1)") else ar(m.params["shock"], 4)),
                        "p (MCO)": pv(m.pvalues["shock"]), "R²": ar(m.rsquared, 3), "Durbin-Watson": ar(dw(m), 3),
                        "N° de condición": f"{np.linalg.cond(m.model.exog):.3g}".replace(".", ","), "n": ar(m.nobs, 0)}
                    for k, m in modelos.items()}).T
tab.index.name = "Especificación"
tabla_latex(tab, "Tabla 3.1. BADLAR sobre deuda remunerada del día anterior: escala y autocorrelación", "t3_1_espuria",
            negrita=pd.DataFrame({c: [False, c == "Durbin-Watson", c == "Durbin-Watson"] for c in tab.columns}, index=tab.index),
            nota="Panel diario, días hábiles, sin convertibilidad. Controles: tasa de la Fed, precios de materias primas "
                 "y EMBI. N° de condición de la matriz de regresores (con constante).")
anotar("H1", "BADLAR, stock en nivel, agrupada: coeficiente", modelos["(3) + rezago de la BADLAR"].params["shock"], 0.059, "tabla de φ del apéndice")
""")

md(r"""
**Cómo leer la tabla.** Cada fila es una regresión. *Coef. de la deuda* es el efecto de la deuda del día anterior
sobre la BADLAR (en la fila 1, por peso real per cápita; en las filas 2 y 3, por un desvío estándar, en puntos de TNA).
El número de condición mide qué tan mal condicionada está la matriz de regresores (por encima de 30 hay problemas). En
negrita, el Durbin-Watson antes y después de la corrección.
""")
analisis("H1_ESPURIA")

md(r"""
## 3.3 El resultado agrupado desaparece al partir por régimen, al usar diferencias y en frecuencia mensual

La especificación (3) da un efecto positivo y muy significativo. Antes de creerlo hay que hacer tres pruebas:

- **Por régimen.** Si la relación es de comportamiento, tiene que aparecer *dentro* de cada grupo de regímenes. Si solo
  aparece agrupada, es la diferencia de nivel entre regímenes: en 2019–2026 la deuda y la tasa son más altas que en
  2002–2019, y eso basta para generar correlación aunque día a día no haya relación.
- **En diferencias.** El *shock* de manual en una proyección local es una innovación, no un stock. Con un stock tan
  persistente, el nivel confunde tendencias compartidas con causalidad.
- **Mensual.** La misma especificación en el panel mensual, para ver si es un problema de ruido diario.
""")

code(r"""
CT = ["badlar_lag1", *CTRL]
filas = []
for nombre, shock in [("Stock en nivel, diaria", "shock"), ("Stock en diferencias, diaria", "d_shock")]:
    for mnom, mask in [("Agrupada", None), ("2002–2019", GA), ("2019–2026", GB)]:
        m = h1(dl, Y, shock, CT, mask)
        filas.append({"Especificación": nombre, "Muestra": mnom, "Coef.": cel(m.params[shock], m.pvalues[shock], 4),
                      "p": pv(m.pvalues[shock]), "DW": ar(dw(m), 2), "n": ar(m.nobs, 0), "_p": m.pvalues[shock]})

# Versión mensual: mismo diseño en el panel mensual
pm["ell_t_percapita"] = pm["ell_t_bcra_real_ipc_empalmado"] / pm["poblacion_interpolada"]
mm = pm[pm["regimen"] != "convertibilidad"]
dm = mm[COLS_H1].dropna().copy()
dm["regimen"] = mm["regimen"].reindex(dm.index)
dm["badlar_lag1"] = dm[Y].shift(1)
dm["shock"] = dm["ell_t_percapita"].shift(1)
for mnom, mask in [("Agrupada", None), ("2002–2019", dm["regimen"].isin(["post_default", "cepo_i", "flotacion"])),
                   ("2019–2026", dm["regimen"].isin(["cepo_ii", "bandas"]))]:
    m = h1(dm, Y, "shock", CT, mask)
    filas.append({"Especificación": "Stock en nivel, mensual", "Muestra": mnom, "Coef.": cel(m.params["shock"], m.pvalues["shock"], 3),
                  "p": pv(m.pvalues["shock"]), "DW": ar(dw(m), 2), "n": ar(m.nobs, 0), "_p": m.pvalues["shock"]})
t33 = pd.DataFrame(filas)
P_H1 = {(r["Especificación"], r["Muestra"]): r["_p"] for _, r in t33.iterrows()}
t33 = sin_repetir(t33.drop(columns="_p").set_index("Especificación"))
tabla_latex(t33, "Tabla 3.2. BADLAR: el efecto de la deuda por régimen, en diferencias y mensual", "t3_2_regimen",
            alinear="lrrrr", lineas_antes=("Stock en diferencias, diaria", "Stock en nivel, mensual"),
            negrita=pd.DataFrame({c: [c == "p" and x != "Agrupada" for x in t33["Muestra"]] for c in t33.columns}, index=t33.index),
            nota="Controles: un rezago de la BADLAR, tasa de la Fed, materias primas y EMBI; regresores estandarizados. "
                 "p de MCO (con el rezago de la dependiente el DW del panel diario está cerca de 2). "
                 "2002–2019: posdefault, primer cepo y liberación cambiaria; 2019–2026: segundo cepo y bandas.")
for k, v, ref in [(("Stock en nivel, diaria", "2002–2019"), 0.38, "tabla de φ del apéndice: n.s. (p=0,38)"),
                  (("Stock en nivel, diaria", "2019–2026"), 0.26, "tabla de φ del apéndice: n.s. (p=0,26)"),
                  (("Stock en diferencias, diaria", "2002–2019"), 0.29, "tabla de φ del apéndice: p=0,29"),
                  (("Stock en diferencias, diaria", "2019–2026"), 0.24, "tabla de φ del apéndice: p=0,24"),
                  (("Stock en nivel, mensual", "2002–2019"), 0.31, "tabla de φ del apéndice: p=0,31"),
                  (("Stock en nivel, mensual", "2019–2026"), 0.13, "tabla de φ del apéndice: p=0,13")]:
    anotar("H1", f"p, {k[0]}, {k[1]}", P_H1[k], v, ref)
""")

md(r"""
**Cómo leer la tabla.** Cada fila es una regresión de la BADLAR sobre la deuda, con un rezago de la propia BADLAR y los
controles. *Coef.* está en puntos de TNA por un desvío estándar de deuda (o de su variación diaria), con las estrellas
de significatividad. En negrita, los p-valores dentro de cada grupo de regímenes.
""")
analisis("H1_REGIMEN")

md(r"""
## 3.4 El EMBI como "control malo" y el confusor cambiario

Hasta acá el EMBI estaba entre los controles. Pero el EMBI no es un control exógeno: es **otra medida candidata de la
misma $r_t$**. Si el canal es deuda → prima de riesgo → tasa doméstica, controlar por la prima bloquea el propio
mecanismo que se quiere medir y sesga $\hat\phi$ hacia cero (un *bad control*, en la terminología de Angrist y
Pischke). Se saca el EMBI y se mira el segundo cepo.

Si al sacarlo aparece un efecto, hay que preguntarse si es causal o si deuda y tasa responden a un tercer factor. El
candidato natural es la **presión cambiaria**: cuando sube la brecha entre el dólar paralelo y el oficial, el BCRA
absorbe pesos con LELIQ y pases y, al mismo tiempo, convalida tasas más altas. Se agrega la brecha con el contado con
liquidación (CCL), rezagada un día, y la deuda del Tesoro (el candidato de la "contaminación" del costo de fondeo).
""")

code(r"""
CT_SIN = ["badlar_lag1", "fed_funds_rate", "ipmp_general"]
pd_["brecha_ccl"] = pd_["dolar_ccl"] / pd_["tipo_cambio_mayorista_referencia"] - 1
dl["brecha_ccl_lag1"] = pd_["brecha_ccl"].shift(1).reindex(dl.index)
dl["tesoro_lag1"] = (pd_["deuda_tesoro_ars_real_ipc_empalmado"] / pd_["poblacion_interpolada"]).shift(1).reindex(dl.index)
casos = [("Con EMBI (base)", "Agrupada", None, CT), ("Con EMBI (base)", "2019–2026", GB, CT),
         ("Sin EMBI", "Agrupada", None, CT_SIN), ("Sin EMBI", "2002–2019", GA, CT_SIN), ("Sin EMBI", "2019–2026", GB, CT_SIN),
         ("Sin EMBI + brecha CCL", "2019–2026", GB, [*CT_SIN, "brecha_ccl_lag1"]),
         ("Sin EMBI + deuda del Tesoro", "2019–2026", GB, [*CT_SIN, "tesoro_lag1"]),
         ("Sin EMBI + ambos", "2019–2026", GB, [*CT_SIN, "brecha_ccl_lag1", "tesoro_lag1"])]
filas = []
for esp, mnom, mask, ctr in casos:
    m = h1(dl, Y, "shock", ctr, mask)
    filas.append({"Especificación": esp, "Muestra": mnom, "Coef.": cel(m.params["shock"], m.pvalues["shock"], 3),
                  "p": pv(m.pvalues["shock"]), "n": ar(m.nobs, 0)})
    if esp == "Sin EMBI" and mnom == "2019–2026":
        anotar("H1", "Sin EMBI, 2019–2026: coeficiente", m.params["shock"], 0.19, "tabla de φ del apéndice: 0,19**")
        anotar("H1", "Sin EMBI, 2019–2026: p", m.pvalues["shock"], 0.021, "§5.1: p=0,021")
    if esp == "Sin EMBI + brecha CCL":
        anotar("H1", "Sin EMBI + brecha CCL, 2019–2026: p", m.pvalues["shock"], 0.19, "§5.1 y tabla de φ del apéndice: p=0,19")
t34 = sin_repetir(pd.DataFrame(filas).set_index("Especificación"))
idx_b = dl.index[GB & dl["brecha_ccl_lag1"].notna()]
corr_b = dl.loc[idx_b, "shock"].corr(dl.loc[idx_b, "brecha_ccl_lag1"])
anotar("H1", "Correlación deuda–brecha CCL en 2019–2026", corr_b, 0.80, "§5.1 y nota de la tabla de φ del apéndice")
tabla_latex(t34, "Tabla 3.3. BADLAR en el segundo cepo: el EMBI como control malo y la brecha cambiaria", "t3_3_confusor",
            alinear="lrrr", lineas_antes=("Sin EMBI", "Sin EMBI + brecha CCL"),
            negrita=pd.DataFrame({c: [c == "p" and e in ("Sin EMBI + brecha CCL",) for e in t34.index] for c in t34.columns}, index=t34.index),
            nota=f"Base: rezago de la BADLAR, tasa de la Fed, materias primas. Brecha CCL = dólar CCL / mayorista − 1, "
                 f"rezagada (existe desde 2017, por eso n cae). Correlación entre la deuda y la brecha en 2019–2026: {ar(corr_b, 2)}.")
""")

md(r"""
**Cómo leer la tabla.** Las filas van agregando o quitando controles. La comparación importante es entre "Sin EMBI" y
"Sin EMBI + brecha CCL" en 2019–2026: si el coeficiente de la deuda se cae al controlar por la brecha, el efecto
"encontrado" era la brecha.
""")
analisis("H1_CONFUSOR")

md(r"""
## 3.5 Otras medidas de $r_t$: EMBI y tasa de pases, con la brecha del dólar informal

El dólar CCL existe recién desde 2017, así que controlar por esa brecha recorta el período 2002–2019 a solo dos años. El
**dólar informal** existe desde 2002 y correlaciona 0,98 con el CCL donde se superponen; con él, la brecha cubre toda la
muestra. Se repite la regresión con tres medidas de $r_t$, **sin cruzarlas como controles** (son candidatas de la misma
variable): BADLAR, EMBI y tasa de pases pasivos a 1 día. Se reportan dos p-valores: el de MCO y el de **Newey-West**
con 7 rezagos ($L=\lfloor 4(T/100)^{2/9}\rfloor$), que corrige la autocorrelación residual que todavía queda (con el
EMBI el DW no llega a 2).
""")

code(r"""
pd_["brecha_blue"] = pd_["dolar_informal"] / pd_["tipo_cambio_mayorista_referencia"] - 1
mh1["brecha_blue"] = pd_["brecha_blue"].reindex(mh1.index)

def preparar(y):
    d = mh1[["ell_t_percapita", y, "fed_funds_rate", "ipmp_general", "brecha_blue"]].dropna().copy()
    d["regimen"] = mh1["regimen"].reindex(d.index)
    d["y_lag1"] = d[y].shift(1)
    d["brecha_blue_lag1"] = d["brecha_blue"].shift(1)
    d["shock"] = d["ell_t_percapita"].shift(1)
    d["d_shock"] = d["ell_t_percapita"].diff().shift(1)
    return d

CT_BLUE = ["y_lag1", "fed_funds_rate", "ipmp_general", "brecha_blue_lag1"]
DEPS_H1 = {"BADLAR": "badlar_bancos_privados_tna", "EMBI": "riesgo_pais_embi", "Pases 1 día": "tasa_pases_pasivos_1d"}
DH1 = {}
filas = []
for nom, y in DEPS_H1.items():
    d = preparar(y); DH1[nom] = d
    for mnom, mask in [("Agrupada", None), ("2002–2019", d["regimen"].isin(["post_default", "cepo_i", "flotacion"])),
                       ("2019–2026", d["regimen"].isin(["cepo_ii", "bandas"]))]:
        m = h1(d, y, "shock", CT_BLUE, mask)
        nw = h1(d, y, "shock", CT_BLUE, mask, hac=7)
        idx = d.index if mask is None else d.index[mask]
        filas.append({"Dependiente": nom, "Muestra": mnom, "Período": f"{idx.min():%Y}–{idx.max():%Y}",
                      "Coef.": cel(m.params["shock"], nw.pvalues["shock"], 3), "p MCO": pv(m.pvalues["shock"]),
                      "p Newey-West": pv(nw.pvalues["shock"]), "DW": ar(dw(m), 2), "n": ar(m.nobs, 0)})
        if nom == "EMBI" and mnom == "2019–2026":
            anotar("H1", "EMBI, 2019–2026, brecha informal: p Newey-West (L=7)", nw.pvalues["shock"], 0.0275,
                   "tabla de φ del apéndice: p=0,026–0,039 (NW)")
        if nom == "Pases 1 día":
            anotar("H1", f"Pases 1 día, {mnom}: p Newey-West (L=7)", nw.pvalues["shock"],
                   {"Agrupada": 0.022, "2002–2019": 0.68, "2019–2026": 0.37}[mnom], "tabla de φ del apéndice, brecha informal")
t35_full = pd.DataFrame(filas).set_index("Dependiente")
t35 = sin_repetir(t35_full)
tabla_latex(t35, "Tabla 3.4. Tres medidas de la tasa, controlando por la brecha del dólar informal", "t3_4_dependientes",
            alinear="lrrrrrrr", lineas_antes=("EMBI", "Pases 1 día"),
            negrita=pd.DataFrame({c: [c == "p Newey-West" and r["Muestra"] != "Agrupada" and float(r[c].replace("< ", "").replace(",", ".")) < 0.05
                                      for _, r in t35.iterrows()] for c in t35.columns}, index=t35.index),
            nota="Controles: un rezago de la dependiente, tasa de la Fed, materias primas y brecha del dólar informal "
                 "rezagada. Estrellas con el p de Newey-West (7 rezagos). La tasa de pases pasivos termina en julio de 2024.")
""")

md(r"""
**Cómo leer la tabla.** Un bloque por medida de la tasa y tres muestras en cada uno. Las estrellas usan el p de
Newey-West, que es el que corresponde con residuos autocorrelacionados; el de MCO se muestra para ver cuánto cambia. En
negrita, los p de Newey-West menores a 0,05 dentro de un grupo de regímenes.
""")
analisis("H1_DEPENDIENTES")

md(r"""
## 3.6 El test del horizonte: nivel contra diferencias, $h=1,\dots,20$

El único candidato que sobrevive es el EMBI en el segundo cepo. La prueba más exigente es extender la regresión a los
horizontes $h=1,\dots,20$ días hábiles (la proyección local propiamente dicha), con el *shock* definido de dos formas:
en **nivel** (la que sobrevivió) y en **diferencias** (la definición de manual). Newey-West con $\max(7, h+2)$ rezagos,
porque el solapamiento de los horizontes agrega autocorrelación por construcción.

**Qué esperar si es un efecto genuino:** respuestas significativas con las dos definiciones. **Qué esperar si es
persistencia compartida:** con el nivel, coeficientes que crecen casi linealmente con $h$ (el stock persistente se
correlaciona con la deriva acumulada del EMBI); con las diferencias, nada.
""")

code(r"""
d = DH1["EMBI"]
ib = d.index[d["regimen"].isin(["cepo_ii", "bandas"])]
filas = []
for h in range(1, 21):
    y_h = d.loc[ib, "riesgo_pais_embi"].shift(-(h - 1))
    for nombre, sh in [("nivel", "shock"), ("diferencias", "d_shock")]:
        X = d.loc[ib, [sh, *CT_BLUE]]
        df_ = pd.concat([y_h.rename("y_h"), X], axis=1).dropna()
        Xs = sm.add_constant((df_[X.columns] - df_[X.columns].mean()) / df_[X.columns].std())
        m = sm.OLS(df_["y_h"], Xs).fit(cov_type="HAC", cov_kwds={"maxlags": max(7, h + 2)})
        lo, hi = m.conf_int().loc[sh]
        filas.append({"h": h, "shock": nombre, "coef": m.params[sh], "lo": lo, "hi": hi, "p": m.pvalues[sh]})
lp_h1 = pd.DataFrame(filas)
lp_h1.to_csv(RES / "h1_proyecciones_locales_embi.csv", index=False)

fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0))
for ax, (nombre, color, tit) in zip(axes, [("nivel", AZUL, "(a) Shock en nivel"), ("diferencias", ROJO, "(b) Shock en diferencias")]):
    t = lp_h1[lp_h1["shock"] == nombre]
    ax.fill_between(t["h"], t["lo"], t["hi"], color=color, alpha=0.15, lw=0)
    ax.plot(t["h"], t["coef"], color=color, lw=1.8)
    sig = t["p"] < 0.05
    ax.plot(t.loc[sig, "h"], t.loc[sig, "coef"], "o", color=color, ms=4, mec="white", mew=0.8)
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_title(tit, loc="left", fontsize=9, color=INK); ax.set_xlabel("horizonte h (días hábiles)")
    ax.set_xticks([1, 5, 10, 15, 20]); limpiar(ax)
axes[0].set_ylabel("pb de EMBI por 1 desvío del shock")
fig.suptitle("Figura 3.1. Respuesta del EMBI a la deuda remunerada, segundo cepo y bandas (IC 95 % Newey-West)",
             x=0.01, ha="left", fontsize=9.5, color=INK)
fig.tight_layout(); guardar(fig, "fig3_1_lp_embi"); plt.show()

sel = lp_h1[lp_h1["h"].isin([1, 5, 10, 15, 20])].pivot(index="h", columns="shock", values=["coef", "p"])
t36 = pd.DataFrame({"Nivel: coef.": [cel(sel.loc[h, ("coef", "nivel")], sel.loc[h, ("p", "nivel")]) for h in sel.index],
                    "Nivel: p": [pv(sel.loc[h, ("p", "nivel")]) for h in sel.index],
                    "Diferencias: coef.": [cel(sel.loc[h, ("coef", "diferencias")], sel.loc[h, ("p", "diferencias")]) for h in sel.index],
                    "Diferencias: p": [pv(sel.loc[h, ("p", "diferencias")]) for h in sel.index]},
                   index=pd.Index([str(h) for h in sel.index], name="h"))
tabla_latex(t36, "Tabla 3.5. Proyección local del EMBI, horizontes seleccionados", "t3_5_lp_embi",
            nota="Puntos básicos de EMBI por un desvío estándar del shock. Newey-West con max(7, h+2) rezagos.")
n_sig_dif = int((lp_h1.query("shock == 'diferencias'")["p"] < 0.05).sum())
anotar("H1", "Proyección local EMBI, nivel: coeficiente en h=1", sel.loc[1, ("coef", "nivel")], 8, "tabla de φ del apéndice: crece de 8 (h=1)")
anotar("H1", "Proyección local EMBI, nivel: coeficiente en h=20", sel.loc[20, ("coef", "nivel")], 154, "tabla de φ del apéndice: a 154 (h=20)")
anotar("H1", "Proyección local EMBI, diferencias: horizontes con p<0,05", n_sig_dif, 0, "tabla de φ del apéndice: n.s. en h=1,...,20")
""")

md(r"""
**Cómo leer la figura.** Cada punto es el coeficiente de una regresión distinta: cuántos puntos básicos de EMBI más hay
$h$ días hábiles después de un día con un desvío estándar más de deuda (panel a) o de aumento de la deuda (panel b). La
banda es el intervalo de confianza al 95 %; los círculos marcan $p<0{,}05$. Si la banda incluye el cero, no se puede
descartar que no haya efecto.
""")
analisis("H1_HORIZONTE")

md(r"""
## 3.7 ¿Tasa nominal o tasa real?

Todas las regresiones anteriores usan tasas **nominales** (BADLAR, pases) contra una deuda **real** per cápita, y
ninguna controla por inflación. El $r_t$ del modelo es una tasa real: en Sargent y Wallace los bonos compiten con el
capital, que rinde en bienes. Es el mismo tipo de desajuste que tenía la primera versión del eslabón 2 (la FBKF
deflactada por el IPC). Con una inflación de dos dígitos, la BADLAR nominal es sobre todo inflación esperada, y la
inflación esperada puede estar correlacionada con el stock de deuda: una variable omitida.

Se repite la especificación en el **panel mensual**, donde existen la inflación y el REM, de tres formas: (a) la
BADLAR nominal, como antes; (b) la BADLAR nominal controlando por la inflación mensual y la esperada a 12 meses
(rezagadas); (c) la **tasa real *ex ante*** (BADLAR TEA deflactada por el REM, la misma del eslabón 2). Con el shock en
nivel y en diferencias. Al final, dos chequeos sobre el único efecto que aparece: medir la deuda sin deflactor (sobre
la base monetaria) y cortar la muestra antes del desarme.
""")

code(r"""
pm["brecha_blue"] = pm["dolar_informal"] / pm["tipo_cambio_mayorista_referencia"] - 1
pm["ell_base"] = pm["ell_t_bcra"] / pm["base_monetaria"]      # cociente nominal/nominal: no usa deflactor
mr = pm[pm["regimen"] != "convertibilidad"]
MUES_M = {"Agrupada": mr["regimen"].notna(),
          "2002–2019": mr["regimen"].isin(["post_default", "cepo_i", "flotacion"]),
          "2019–2026": mr["regimen"].isin(["cepo_ii", "bandas"])}

def h1_mensual(y, shock, infl, mask, dif):
    # y_t sobre el shock en t-1, un rezago de y y controles; regresores estandarizados; Newey-West 6 rezagos.
    d = pd.DataFrame({"y": mr[y], "s": (mr[shock].diff() if dif else mr[shock]).shift(1), "y_lag1": mr[y].shift(1),
                      "fed": mr["fed_funds_rate"], "ipmp": mr["ipmp_general"], "brecha": mr["brecha_blue"].shift(1)})
    if infl:
        d["pi"] = mr["inflacion_mensual"].shift(1)
        d["pi_e"] = mr["rem_ipc_mediana_12m"].shift(1)
    d = d[mask].dropna()
    X = d.drop(columns="y"); X = (X - X.mean()) / X.std()
    return sm.OLS(d["y"], sm.add_constant(X)).fit(cov_type="HAC", cov_kwds={"maxlags": 6})

DEP_R = [("BADLAR nominal", "badlar_bancos_privados_tna", False),
         ("BADLAR nominal + inflación", "badlar_bancos_privados_tna", True),
         ("Tasa real ex ante", "r_real_exante", False)]
filas, REAL = [], {}
for dnom, y, infl in DEP_R:
    for snom, dif in [("nivel", False), ("diferencias", True)]:
        fila = {"Dependiente": dnom, "Shock": snom}
        for mnom, mask in MUES_M.items():
            m = h1_mensual(y, "ell_t_percapita", infl, mask, dif)
            fila[mnom] = f"{cel(m.params['s'], m.pvalues['s'], 2)} ({pv(m.pvalues['s'])})"
            REAL[(dnom, snom, mnom)] = (m.params["s"], m.pvalues["s"], int(m.nobs))
        filas.append(fila)
t37 = sin_repetir(pd.DataFrame(filas).set_index("Dependiente"))
tabla_latex(t37, "Tabla 3.6. La deuda y la tasa en el panel mensual: nominal contra real", "t3_6_tasa_real",
            alinear="lrrr", lineas_antes=("BADLAR nominal + inflación", "Tasa real ex ante"),
            negrita=pd.DataFrame({c: [c == "2019–2026" and s == "diferencias" for s in t37["Shock"]] for c in t37.columns},
                                 index=t37.index),
            nota="Panel mensual sin convertibilidad. Shock: deuda remunerada real per cápita en t−1 (nivel o primera "
                 "diferencia). Controles: un rezago de la dependiente, tasa de la Fed, materias primas y brecha del dólar "
                 "informal rezagada; '+ inflación' agrega la inflación mensual y la esperada (REM) rezagadas. Coeficiente "
                 "en puntos porcentuales por un desvío estándar; estrellas y p (entre paréntesis) de Newey-West con 6 rezagos. "
                 "La tasa real ex ante no existe entre sep-2012 y may-2016 (sin REM).")

# Chequeos sobre el shock en diferencias en 2019–2026
B_ = MUES_M["2019–2026"]
VENT = {"2019–2026": B_, "2019–nov 2023 (antes del desarme)": B_ & (mr.index <= "2023-11-30")}
filas = []
for snom, sh in [("Deuda real per cápita", "ell_t_percapita"), ("Deuda / base monetaria (sin deflactor)", "ell_base")]:
    for vnom, mask in VENT.items():
        a = h1_mensual("badlar_bancos_privados_tna", sh, True, mask, True)
        b = h1_mensual("r_real_exante", sh, False, mask, True)
        filas.append({"Shock en diferencias": snom, "Muestra": vnom,
                      "BADLAR nominal + inflación": f"{cel(a.params['s'], a.pvalues['s'], 2)} ({pv(a.pvalues['s'])})",
                      "Tasa real ex ante": f"{cel(b.params['s'], b.pvalues['s'], 2)} ({pv(b.pvalues['s'])})",
                      "_pa": a.pvalues["s"], "_pb": b.pvalues["s"]})
# Descomposición del cociente: Δlog deuda nominal y Δlog base monetaria, juntas en la misma regresión
mr = mr.assign(dlog_ell=np.log(mr["ell_t_bcra"].clip(lower=1)).diff(), dlog_base=np.log(mr["base_monetaria"]).diff())

def h1_dos(y, infl, mask):
    d = pd.DataFrame({"y": mr[y], "dlog_ell": mr["dlog_ell"].shift(1), "dlog_base": mr["dlog_base"].shift(1),
                      "y_lag1": mr[y].shift(1), "fed": mr["fed_funds_rate"], "ipmp": mr["ipmp_general"],
                      "brecha": mr["brecha_blue"].shift(1)})
    if infl:
        d["pi"] = mr["inflacion_mensual"].shift(1)
        d["pi_e"] = mr["rem_ipc_mediana_12m"].shift(1)
    d = d[mask].dropna()
    X = d.drop(columns="y"); X = (X - X.mean()) / X.std()
    return sm.OLS(d["y"], sm.add_constant(X)).fit(cov_type="HAC", cov_kwds={"maxlags": 6})

DESC = {}
for vnom, mask in VENT.items():
    a = h1_dos("badlar_bancos_privados_tna", True, mask)
    b = h1_dos("r_real_exante", False, mask)
    for v, nom in [("dlog_ell", "Δlog deuda nominal (junto con la base)"), ("dlog_base", "Δlog base monetaria (junto con la deuda)")]:
        filas.append({"Shock en diferencias": nom, "Muestra": vnom,
                      "BADLAR nominal + inflación": f"{cel(a.params[v], a.pvalues[v], 2)} ({pv(a.pvalues[v])})",
                      "Tasa real ex ante": f"{cel(b.params[v], b.pvalues[v], 2)} ({pv(b.pvalues[v])})",
                      "_pa": a.pvalues[v], "_pb": b.pvalues[v]})
        DESC[(v, vnom)] = (b.params[v], b.pvalues[v])
t37b_full = pd.DataFrame(filas).sort_values("Shock en diferencias", key=lambda s: s.map(
    {k: i for i, k in enumerate(dict.fromkeys(r["Shock en diferencias"] for r in filas))}), kind="stable")
t37b = sin_repetir(t37b_full.drop(columns=["_pa", "_pb"]).set_index("Shock en diferencias"))
tabla_latex(t37b, "Tabla 3.7. El efecto en diferencias del segundo cepo: sin deflactor, antes del desarme y descompuesto",
            "t3_7_tasa_real_chequeos", alinear="lrr",
            lineas_antes=("Deuda / base monetaria (sin deflactor)", "Δlog deuda nominal (junto con la base)",
                          "Δlog base monetaria (junto con la deuda)"),
            nota="Misma especificación que la Tabla 3.6, shock en primeras diferencias. Coeficiente (p Newey-West). "
                 "Las dos últimas filas salen de una misma regresión con las variaciones logarítmicas de la deuda nominal "
                 "y de la base monetaria como shocks simultáneos.")

pd.DataFrame([{"dependiente": k[0], "shock": k[1], "muestra": k[2], "coef": v[0], "p_nw": v[1], "n": v[2]}
              for k, v in REAL.items()]).to_csv(RES / "h1_tasa_nominal_real.csv", index=False)
cor = mr.loc[MUES_M["2019–2026"], ["badlar_bancos_privados_tna", "rem_ipc_mediana_12m", "ell_t_percapita"]].corr()
print(f"2019–2026: corr(BADLAR, REM) = {ar(cor.iloc[0, 1], 2)}; corr(deuda real, REM) = {ar(cor.iloc[2, 1], 2)}")
anotar("H1", "Mensual, Δ deuda, BADLAR nominal + inflación, 2019–2026: p NW",
       REAL[("BADLAR nominal + inflación", "diferencias", "2019–2026")][1], 0.012, "§5.1 y tabla de φ del apéndice")
anotar("H1", "Mensual, Δ deuda, tasa real ex ante, 2019–2026: p NW",
       REAL[("Tasa real ex ante", "diferencias", "2019–2026")][1], 0.52, "§5.1 y tabla de φ del apéndice")
anotar("H1", "Mensual, deuda en nivel, tasa real ex ante, 2019–2026: coeficiente",
       REAL[("Tasa real ex ante", "nivel", "2019–2026")][0], -2.37, "tabla de φ del apéndice")
""")

md(r"""
**Cómo leer las tablas.** En la Tabla 3.6 cada celda es una regresión: el coeficiente de la deuda en $t-1$ (en puntos
porcentuales de tasa por un desvío estándar) y, entre paréntesis, su p de Newey-West. Los bloques cambian la
dependiente; dentro de cada bloque, el shock en nivel o en diferencias. En negrita, el caso que cambia entre bloques.
La Tabla 3.7 somete ese caso a dos chequeos.
""")
analisis("H1_TASA_REAL")

md(r"""
## 3.8 La tabla de $\phi$ del apéndice del paper, reconstruida

En el paper, la tabla del eslabón 1 está **transcripta** de la bitácora de H1 (`empirico/H1/hallazgos.md`), porque el
notebook original no exporta resultados. Acá se arma **desde los cálculos de esta sección**, con la misma estructura,
para poder compararla celda por celda (sección 7).
""")

code(r"""
def fila_tab(esp, dep, mues, texto):
    return {"Especificación": esp, "Dependiente": dep, "Muestra": mues, "Coeficiente del stock": texto}

m_pool = modelos["(3) + rezago de la BADLAR"]
rows = [fila_tab("Stock en nivel, diaria", "BADLAR", "Agrupada", cel(m_pool.params["shock"], m_pool.pvalues["shock"], 3)),
        fila_tab("", "", "2002–2019", f"n.s. (p = {ar(P_H1[('Stock en nivel, diaria', '2002–2019')], 2)})"),
        fila_tab("", "", "2019–2026", f"n.s. (p = {ar(P_H1[('Stock en nivel, diaria', '2019–2026')], 2)})")]
m_d = h1(dl, Y, "d_shock", CT)
rows += [fila_tab("Stock en diferencias, diaria", "BADLAR", "Agrupada", cel(m_d.params["d_shock"], m_d.pvalues["d_shock"], 3)),
         fila_tab("", "", "2002–2019 / 2019–2026", f"n.s. (p = {ar(P_H1[('Stock en diferencias, diaria', '2002–2019')], 2)} / "
                                                     f"{ar(P_H1[('Stock en diferencias, diaria', '2019–2026')], 2)})")]
m_m = h1(dm, Y, "shock", CT)
rows += [fila_tab("Stock en nivel, mensual", "BADLAR", "Agrupada", cel(m_m.params["shock"], m_m.pvalues["shock"], 2)),
         fila_tab("", "", "2002–2019 / 2019–2026", f"n.s. (p = {ar(P_H1[('Stock en nivel, mensual', '2002–2019')], 2)} / "
                                                     f"{ar(P_H1[('Stock en nivel, mensual', '2019–2026')], 2)})")]
_r = lambda d, s, m: cel(REAL[(d, s, m)][0], REAL[(d, s, m)][1], 2)
rows += [fila_tab("Stock en diferencias, mensual", "BADLAR + inflación", "2019–2026",
                  _r("BADLAR nominal + inflación", "diferencias", "2019–2026") + " (NW)"),
         fila_tab("", "Tasa real ex ante", "2019–2026",
                  f"n.s. (p = {ar(REAL[('Tasa real ex ante', 'diferencias', '2019–2026')][1], 2)}, NW)"),
         fila_tab("Stock en nivel, mensual", "Tasa real ex ante", "2002–2019 / 2019–2026",
                  _r("Tasa real ex ante", "nivel", "2002–2019") + " / " + _r("Tasa real ex ante", "nivel", "2019–2026") + " (NW)")]
m_s =h1(dl, Y, "shock", CT_SIN, GB); m_c = h1(dl, Y, "shock", [*CT_SIN, "brecha_ccl_lag1"], GB)
rows += [fila_tab("Sin el EMBI como control", "BADLAR", "2019–2026", cel(m_s.params["shock"], m_s.pvalues["shock"], 2)),
         fila_tab("  + brecha cambiaria (CCL) rezagada", "BADLAR", "2019–2026", f"n.s. (p = {ar(m_c.pvalues['shock'], 2)})")]
pe = [h1(DH1["EMBI"], "riesgo_pais_embi", "shock", CT_BLUE, DH1["EMBI"]["regimen"].isin(["cepo_ii", "bandas"]), hac=L).pvalues["shock"]
      for L in (5, 7, 10, 15, 20)]
rows += [fila_tab("Con brecha del dólar informal", "EMBI", "2019–2026", f"positivo, p = {ar(min(pe), 3)}–{ar(max(pe), 3)} (NW)"),
         fila_tab("Proyección local, stock en nivel", "EMBI", "2019–2026",
                  f"crece de {ar(sel.loc[1, ('coef', 'nivel')], 0)} (h=1) a {ar(sel.loc[20, ('coef', 'nivel')], 0)} (h=20)"),
         fila_tab("Proyección local, stock en diferencias", "EMBI", "2019–2026",
                  "n.s. en h = 1,…,20" if n_sig_dif == 0 else f"{n_sig_dif} de 20 horizontes con p < 0,05")]
pp = t35_full.loc["Pases 1 día", "p Newey-West"].tolist()
pm_ = t35_full.loc["Pases 1 día", "p MCO"].tolist()
pases = t35_full.loc["Pases 1 día"]
rows += [fila_tab("Con brecha del dólar informal", "Pases 1 día", "Agrupada", pases["Coef."].iloc[0] + " (NW)"),
         fila_tab("", "", "2002–2019 / 2019–2024", f"n.s. (p = {pp[1]} / {pp[2]}, NW)")]
tA_h1 = pd.DataFrame(rows).set_index("Especificación")
tabla_latex(tA_h1, "Tabla 3.8 (tabla de φ del apéndice del paper, reconstruida). La deuda remunerada y la tasa de interés (φ)", "tA2_h1", alinear="lll",
            nota="Coeficientes estandarizados en h = 1. Estrellas con p de MCO salvo indicación (NW: Newey-West). "
                 "n.s.: no significativo al 10 %.")
""")
analisis("H1_TABLA")
