# Sección 5: el desarme en la serie agregada (H9 agregado)
md(r"""
# 5. El desarme en la serie agregada (2022–2026)

**El episodio.** En diciembre de 2023 el BCRA dejó de licitar LELIQ y pasó a usar los pases como tasa de política; en
julio de 2024 eliminó los pases pasivos y trasladó esa liquidez a letras del Tesoro (LEFI). La deuda remunerada del BCRA
cayó a cero en pocos meses. Si la deuda desplazaba crédito, su desarme debería producir *crowding in*: el crédito
privado debería cambiar de trayectoria.

Esta sección mira la serie agregada mensual. **Es motivación, no identificación**: una sola serie no separa el desarme de
la desinflación, la remonetización y la salida del cepo, que ocurrieron al mismo tiempo. Eso lo hace el diseño por banco
(sección 6).

**Muestra.** Enero de 2022 a mayo de 2026 (el EMAE pone el límite final). Dependiente: $y_t = 100\cdot\log$ del crédito
privado real per cápita, de modo que las diferencias se leen como puntos logarítmicos (≈ %). Controles: inflación
mensual y $100\cdot\log$ del EMAE. Errores de Newey-West con 6 rezagos.

**Advertencia de control malo.** El EMAE es en parte *resultado* del crédito. Controlar por él puede absorber parte del
efecto; por eso se muestran también las versiones sin controles y solo con inflación.
""")

code(r"""
NW9 = 6
d9 = pm.loc["2021-12":, [PR, "inflacion_mensual", "emae_desestacionalizado"]].copy()
d9["y"] = 100 * np.log(d9[PR])
d9["y_lag1"] = d9["y"].shift(1)
d9["log_emae"] = 100 * np.log(d9["emae_desestacionalizado"])
d9 = d9.loc["2022-01":].dropna(subset=["y", "inflacion_mensual", "log_emae"])
QUIEBRES = {"dic23": pd.Timestamp("2023-12-31"), "jul24": pd.Timestamp("2024-07-31")}
d9["t"] = np.arange(len(d9))
for k, f in QUIEBRES.items():
    t0 = d9.index.get_loc(f)
    d9[f"nivel_{k}"] = (d9["t"] >= t0).astype(int)
    d9[f"pendiente_{k}"] = np.maximum(d9["t"] - t0, 0)
QC = ["nivel_dic23", "pendiente_dic23", "nivel_jul24", "pendiente_jul24"]
print(f"Muestra: {d9.index.min():%m/%Y} a {d9.index.max():%m/%Y}, n = {len(d9)} meses")
""")

md(r"""
## 5.1 Series de tiempo interrumpidas con dos quiebres

$$y_t = \alpha + \lambda\, t + \sum_{j\in\{\text{dic-23},\,\text{jul-24}\}} \left[\theta_j\, \mathbf{1}\{t \ge T_j\} + \kappa_j\, (t - T_j)\, \mathbf{1}\{t \ge T_j\}\right] + \Gamma' X_t + u_t$$

$\theta_j$ es el **salto de nivel** en el quiebre $j$ (puntos logarítmicos) y $\kappa_j$ el **cambio de pendiente** (puntos
por mes). La tendencia $\lambda t$ captura la caída del crédito real previa. Cuatro especificaciones, que van agregando
controles; la (4) agrega el rezago de la dependiente.
""")

code(r"""
ESPEC9 = {"(1)": [], "(2)": ["inflacion_mensual"], "(3)": ["inflacion_mensual", "log_emae"],
          "(4)": ["inflacion_mensual", "log_emae", "y_lag1"]}
modelos9, filas = {}, []
for nombre, ctr in ESPEC9.items():
    X = sm.add_constant(d9[["t", *QC, *ctr]])
    ols = sm.OLS(d9["y"], X).fit()
    nw = sm.OLS(d9["y"], X).fit(cov_type="HAC", cov_kwds={"maxlags": NW9})
    modelos9[nombre] = nw
    for v in ["t", *QC, *ctr]:
        filas.append({"especificacion": nombre, "regresor": v, "coef": nw.params[v], "ee_nw": nw.bse[v], "p_nw": nw.pvalues[v],
                      "n": int(nw.nobs), "dw": sm.stats.stattools.durbin_watson(ols.resid)})
its = pd.DataFrame(filas)
its.to_csv(RES / "h9_its_quiebres.csv", index=False)

NOMB = {"nivel_dic23": "Nivel, dic-23", "pendiente_dic23": "Pendiente, dic-23", "nivel_jul24": "Nivel, jul-24",
        "pendiente_jul24": "Pendiente, jul-24"}
T51 = {}
for k, nom in NOMB.items():
    T51[nom] = [cel(its.query("especificacion == @e and regresor == @k")["coef"].iloc[0],
                    its.query("especificacion == @e and regresor == @k")["p_nw"].iloc[0]) for e in ESPEC9]
    T51[f"  ee ({nom.lower()})"] = ["(" + ar(its.query("especificacion == @e and regresor == @k")["ee_nw"].iloc[0]) + ")" for e in ESPEC9]
T51["Inflación mensual"] = ["", "✓", "✓", "✓"]
T51["Log del EMAE"] = ["", "", "✓", "✓"]
T51["Rezago de la dependiente"] = ["", "", "", "✓"]
T51["Durbin-Watson"] = [ar(its[its["especificacion"] == e]["dw"].iloc[0], 2) for e in ESPEC9]
T51 = pd.DataFrame(T51, index=list(ESPEC9)).T
T51.index.name = "Regresor"
tabla_latex(T51, "Tabla 5.1 (tabla de series interrumpidas del apéndice del paper). Series de tiempo interrumpidas", "t5_1_its", alinear="rrrr",
            lineas_antes=("Inflación mensual",),
            negrita=pd.DataFrame({c: [i == "Nivel, jul-24" for i in T51.index] for c in T51.columns}, index=T51.index),
            nota="Dependiente: 100 × log del crédito privado real per cápita, enero de 2022 a mayo de 2026 (n = 53). "
                 "Saltos en puntos log; pendientes en puntos por mes; todas las columnas con tendencia lineal. "
                 "Errores de Newey-West (6 rezagos) entre paréntesis.")
for e, ref in [("(1)", 36.5), ("(3)", 32)]:
    anotar("H9 agregado", f"ITS {e}: salto de nivel en jul-24 (puntos log)",
           its.query("especificacion == @e and regresor == 'nivel_jul24'")["coef"].iloc[0], ref, "§5.3" if e == "(3)" else "tabla de series interrumpidas del apéndice")
anotar("H9 agregado", "ITS (3): p del salto de jul-24", its.query("especificacion == '(3)' and regresor == 'nivel_jul24'")["p_nw"].iloc[0],
       0.021, "§5.3: p=0,021")
""")

md(r"""
**Cómo leer la tabla.** Cada columna es una especificación; cada par de filas, un coeficiente con su error estándar
entre paréntesis. "Nivel, jul-24 = 32" significa que en julio de 2024 el crédito real salta 32 puntos logarítmicos
(≈ 37 %) por encima de la trayectoria previa. Las filas de abajo marcan qué controles incluye cada columna. Un
Durbin-Watson lejos de 2 indica autocorrelación (por eso los errores son de Newey-West).
""")
analisis("H9A_ITS")

md(r"""
## 5.2 Efecto total acumulado de los dos quiebres

Con la especificación (3), el efecto total en una fecha $t$ es la combinación lineal
$\theta_{dic} + \kappa_{dic}(t-T_{dic}) + \mathbf{1}\{t\ge T_{jul}\}\,[\theta_{jul} + \kappa_{jul}(t-T_{jul})]$, con su
intervalo de Newey-West.
""")

code(r"""
m3 = modelos9["(3)"]
t_dic, t_jul = (d9.index.get_loc(f) for f in QUIEBRES.values())
filas = []
for f in ["2023-12-31", "2024-06-30", "2024-07-31", "2024-12-31", "2025-06-30", "2025-12-31", d9.index.max()]:
    t = d9.index.get_loc(pd.Timestamp(f))
    c = pd.Series(0.0, index=m3.params.index)
    c["nivel_dic23"], c["pendiente_dic23"] = 1, t - t_dic
    if t >= t_jul:
        c["nivel_jul24"], c["pendiente_jul24"] = 1, t - t_jul
    tt = m3.t_test(c.values.reshape(1, -1))
    lo, hi = tt.conf_int()[0]
    filas.append({"Fecha": f"{MESES[pd.Timestamp(f).month - 1]}-{pd.Timestamp(f):%y}", "Efecto (puntos log)": cel(float(tt.effect[0]), float(tt.pvalue)),
                  "IC 95 %": f"[{ar(lo)}; {ar(hi)}]", "p": pv(float(tt.pvalue)), "_e": float(tt.effect[0]), "_lo": lo, "_hi": hi})
ef = pd.DataFrame(filas)
ef.rename(columns={"_e": "efecto", "_lo": "ic_inf", "_hi": "ic_sup"}).drop(columns=["Efecto (puntos log)", "IC 95 %", "p"]).to_csv(RES / "h9_its_efecto_total.csv", index=False)
tabla_latex(ef.drop(columns=["_e", "_lo", "_hi"]).set_index("Fecha"), "Tabla 5.2. Efecto total implícito de los dos quiebres, especificación (3)",
            "t5_2_efecto_total", alinear="rrr")
""")

md(r"""
**Cómo leer la tabla.** Cada fila es una fecha: cuánto más alto (o más bajo) está el crédito real respecto de la
trayectoria que habría seguido sin los quiebres, según el modelo (3).
""")
analisis("H9A_TOTAL")

md(r"""
## 5.3 Estudio de eventos contra dos contrafactuales (figura de contrafactuales del apéndice del paper)

Una serie agregada no tiene efectos fijos de tiempo, así que el estudio de eventos se arma contra un **contrafactual**:
se estima $y_t$ en una ventana de referencia (enero de 2022 a mayo de 2023) y se proyecta hacia adelante con los
controles observados. El desvío $y_t-\hat y_t$ es el "efecto" mes a mes. Junio a noviembre de 2023 quedan **fuera de la
estimación** y funcionan como **placebo**: si el contrafactual es bueno, ahí los desvíos tienen que ser cercanos a cero.

La banda del 95 % es $\pm1{,}96\sqrt{x_t'\hat V_{NW}x_t + \hat\sigma^2}$: la incertidumbre del contrafactual más el ruido
propio del mes. Se comparan dos contrafactuales, porque la magnitud depende críticamente de esa elección:

- **Con tendencia** (tendencia lineal + inflación + EMAE): extrapola 30 meses la caída del crédito de 2022–2023;
  probablemente **sobrestima** el efecto.
- **Sin tendencia** (inflación + EMAE): supone que el crédito se habría quedado donde lo dejan la inflación y la
  actividad; es la cota **conservadora**.
""")

code(r"""
REF_FIN = "2023-05-31"
ref = d9.loc[:REF_FIN]
CONTRAF = {"con tendencia": ["t", "inflacion_mensual", "log_emae"], "sin tendencia": ["inflacion_mensual", "log_emae"]}
desvios = {}
for nombre, regs in CONTRAF.items():
    nw = sm.OLS(ref["y"], sm.add_constant(ref[regs])).fit(cov_type="HAC", cov_kwds={"maxlags": NW9})
    Xall = sm.add_constant(d9[regs])
    pred = Xall @ nw.params
    se = np.sqrt(np.einsum("ij,jk,ik->i", Xall.values, nw.cov_params().values, Xall.values) + nw.scale)
    desvios[nombre] = pd.DataFrame({"y_contrafactual": pred, "desvio": d9["y"] - pred, "ee": se})
pd.concat(desvios, axis=1).to_csv(RES / "h9_estudio_eventos_desvios.csv")

filas = []
for nombre, t in desvios.items():
    p = t.loc["2023-06-30":"2023-11-30"]
    fuera = int((p["desvio"].abs() > 1.96 * p["ee"]).sum())
    sig = t.loc["2024-07-31":]
    primero = sig.index[(sig["desvio"] - 1.96 * sig["ee"]) > 0]
    filas.append({"Contrafactual": nombre, "Placebo: desvío medio": ar(p["desvio"].mean()),
                  "Placebo: meses fuera de banda": f"{fuera} de {len(p)}",
                  "Desvío en may-26": cel(t["desvio"].iloc[-1], 2 * (1 - stats.norm.cdf(abs(t['desvio'].iloc[-1] / t['ee'].iloc[-1])))),
                  "Significativo desde": f"{MESES[primero[0].month - 1]}-{primero[0]:%y}" if len(primero) else "—"})
T53 = pd.DataFrame(filas).set_index("Contrafactual")
tabla_latex(T53, "Tabla 5.3. Placebo y desvío final contra cada contrafactual", "t5_3_contrafactual", alinear="rrrr",
            nota="Desvíos en puntos log. 'Significativo desde': primer mes desde jul-24 en que la banda del 95 % queda por encima de cero.")
for nombre, ref_ in [("sin tendencia", 35), ("con tendencia", 105)]:
    anotar("H9 agregado", f"Desvío a may-26, contrafactual {nombre} (puntos log)", desvios[nombre]["desvio"].iloc[-1], ref_, "§5.3: 'entre 35 y 105'")

colores = {"con tendencia": AZUL, "sin tendencia": ROJO}
base = d9.loc["2023-11-30", "y"]
idx = lambda s: 100 * np.exp((s - base) / 100)
fig, axes = plt.subplots(2, 1, figsize=(6.5, 5.4), sharex=True)
axes[0].plot(d9.index, idx(d9["y"]), color=INK, lw=2, label="Observado")
for nombre, t in desvios.items():
    axes[0].plot(t.index, idx(t["y_contrafactual"]), color=colores[nombre], lw=1.6, ls="--", label=f"Contrafactual {nombre}")
axes[0].set_ylabel("índice, nov-2023 = 100")
axes[0].set_title("(a) Crédito al sector privado real per cápita", loc="left", fontsize=9.5, color=INK)
axes[0].legend(frameon=False, fontsize=8, loc="lower left")
for nombre, t in desvios.items():
    axes[1].fill_between(t.index, t["desvio"] - 1.96 * t["ee"], t["desvio"] + 1.96 * t["ee"], color=colores[nombre], alpha=0.12, lw=0)
    axes[1].plot(t.index, t["desvio"], color=colores[nombre], lw=2, label=f"Contrafactual {nombre}")
axes[1].axhline(0, color=MUTED, lw=0.8)
axes[1].set_ylabel("desvío, puntos log")
axes[1].set_title("(b) Observado menos contrafactual, con banda del 95 % (Newey-West)", loc="left", fontsize=9.5, color=INK)
axes[1].legend(frameon=False, fontsize=8, loc="upper left")
for ax in axes:
    ax.axvspan(d9.index.min(), pd.Timestamp(REF_FIN), color=SOMBRA, lw=0, zorder=0)
    for f in ["2023-12-15", "2024-07-22"]:
        ax.axvline(pd.Timestamp(f), color=MUTED, lw=0.9, ls=":")
    limpiar(ax)
ymax = axes[0].get_ylim()[1]
for et, f in [("Fin LELIQ", "2023-12-15"), ("Fin pases\npasivos", "2024-07-22")]:
    axes[0].text(pd.Timestamp(f), ymax, " " + et, fontsize=7.5, color=MUTED, va="top")
axes[0].text(pd.Timestamp("2022-09-15"), ymax, "ventana de\nreferencia", fontsize=7.5, color=MUTED, va="top", ha="center")
axes[1].xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7])); axes[1].xaxis.set_major_formatter(fmt_mes)
fig.suptitle("Figura 5.1 (figura de contrafactuales del apéndice del paper). Crédito privado real contra dos contrafactuales", x=0.01, ha="left", fontsize=9.5, color=INK)
fig.tight_layout(); guardar(fig, "fig5_1_estudio_eventos"); plt.show()
""")

md(r"""
**Cómo leer la figura.** En el panel (a), la línea negra es el crédito real observado (noviembre de 2023 = 100) y las
punteadas, lo que predice cada contrafactual. El sombreado gris es la ventana con la que se estiman los contrafactuales.
En el panel (b), la distancia entre lo observado y cada contrafactual: cuando la banda queda entera por encima de cero,
el crédito está significativamente por encima de lo esperado. Las líneas punteadas verticales son el fin de las LELIQ y
el fin de los pases pasivos.
""")
analisis("H9A_FIG")

md(r"""
## 5.4 ¿De dónde salió la recuperación del crédito? Remonetización e intermediación (figura del apéndice del paper)

El paper dice que la recuperación del crédito de 2024–2026 es "más compatible con la desinflación" que con el balance
liberado. Esta sección lo pone en números con una **identidad contable** sobre el agregado de los bancos (la suma de los
balances de todas las entidades del panel de bancos, en pesos de noviembre de 2023 con el IPC):
$$\Delta\log C = \underbrace{\Delta\log D}_{\text{remonetización}} + \underbrace{\Delta\log (C/D)}_{\text{intermediación}}$$
$C$ es el crédito al sector privado no financiero (pesos y moneda extranjera) y $D$ los depósitos totales. La
**remonetización** es cuánto creció el fondeo en términos reales: con la desinflación, el público vuelve a tener pesos en
el banco. La **intermediación** es cuánto más crédito dio cada peso depositado. El balance que liberó el desarme solo
puede haber operado por el segundo término, así que ese término es una **cota superior** de lo que el canal de cantidad
podría explicar en el agregado (también entra ahí la demanda de crédito). Es una identidad, no una estimación causal.
""")

code(r"""
sis_a = pb.groupby("fecha")[["prestamos_spnf", "depositos", "depositos_spnf", "dep_vista_pesos_priv",
                             "dep_plazo_pesos_priv", "dep_me_priv", "activo"]].sum()
ipc_a = pm["ipc_oficial"].reindex(sis_a.index)
sis_a = sis_a[ipc_a.notna()]
real_a = sis_a.div(ipc_a.dropna(), axis=0) * ipc_a.loc["2023-11-30"] / 1e9     # billones de pesos de nov-23
real_a["dep_publico_fin"] = real_a["depositos"] - real_a["depositos_spnf"]
LA = pd.DataFrame({"credito": 100 * np.log(real_a["prestamos_spnf"]), "depositos": 100 * np.log(real_a["depositos"])})
LA["intermediacion"] = LA["credito"] - LA["depositos"]

piso = real_a.loc["2023-11-30":, "prestamos_spnf"].idxmin()
fin_a = real_a.index.max()
VENT = {"nov-23 → piso del crédito": ("2023-11-30", piso), "piso → fin": (piso, fin_a),
        "nov-23 → fin": ("2023-11-30", fin_a), "jul-24 → fin": ("2024-06-30", fin_a)}
filas = []
for nombre, (a, b) in VENT.items():
    dL = LA.loc[b] - LA.loc[a]
    filas.append({"ventana": f"{nombre} ({pd.Timestamp(a):%Y-%m} a {pd.Timestamp(b):%Y-%m})",
                  "Δ log crédito real": dL["credito"], "remonetización (Δ log depósitos)": dL["depositos"],
                  "intermediación (Δ log crédito/depósitos)": dL["intermediacion"],
                  "% por remonetización": 100 * dL["depositos"] / dL["credito"],
                  "crédito/depósitos inicial (%)": 100 * real_a.loc[a, "prestamos_spnf"] / real_a.loc[a, "depositos"],
                  "crédito/depósitos final (%)": 100 * real_a.loc[b, "prestamos_spnf"] / real_a.loc[b, "depositos"]})
descomp = pd.DataFrame(filas)
descomp.to_csv(RES / "h9_descomposicion_credito.csv", index=False)
print(f"Piso del crédito real después de nov-23: {piso:%Y-%m}")
T54 = pd.DataFrame({"Δ crédito": [ar(v, 1, signo=True) for v in descomp["Δ log crédito real"]],
                    "Remonetización": [ar(v, 1, signo=True) for v in descomp["remonetización (Δ log depósitos)"]],
                    "Intermediación": [ar(v, 1, signo=True) for v in descomp["intermediación (Δ log crédito/depósitos)"]],
                    "% remonet.": [ar(v, 0) for v in descomp["% por remonetización"]],
                    "C/D inicial (%)": [ar(v, 1) for v in descomp["crédito/depósitos inicial (%)"]],
                    "C/D final (%)": [ar(v, 1) for v in descomp["crédito/depósitos final (%)"]]},
                   index=pd.Index(descomp["ventana"], name="Ventana"))
tabla_latex(T54, "Tabla 5.4. Crédito real de los bancos: remonetización e intermediación (puntos de 100 × log)",
            "t5_4_descomposicion", alinear="rrrrrr",
            nota="Suma de los balances de todas las entidades, deflactada por el IPC. Δ crédito = remonetización + "
                 "intermediación. '% remonet.' es la parte del cambio del crédito que explica el cambio de los depósitos. "
                 "'jul-24 → fin' parte del saldo de fin de junio de 2024.")
NOTA_FIG = "Apéndice, nota de la figura de descomposición del crédito"
r_ = descomp.iloc[1]                                   # piso (feb-24) → fin (ago-26)
anotar("H9 agregado", "Crédito real, feb-24 → ago-26 (puntos log)", r_["Δ log crédito real"], 92, NOTA_FIG + ": 'sube 92 puntos'")
anotar("H9 agregado", "Crédito real, feb-24 → ago-26: parte por depósitos", r_["remonetización (Δ log depósitos)"], 25, NOTA_FIG + ": '25 por depósitos'")
anotar("H9 agregado", "Crédito real, feb-24 → ago-26: parte por intermediación", r_["intermediación (Δ log crédito/depósitos)"], 67, NOTA_FIG + ": '67 por crédito por peso depositado'")
anotar("H9 agregado", "Crédito/depósitos en feb-24 (%)", r_["crédito/depósitos inicial (%)"], 36, NOTA_FIG + ": 'de 36 %'")
anotar("H9 agregado", "Crédito/depósitos en ago-26 (%)", r_["crédito/depósitos final (%)"], 70, NOTA_FIG + ": 'a 70 %'")

piezas = {"vista privada en pesos": "dep_vista_pesos_priv", "plazo fijo privado en pesos": "dep_plazo_pesos_priv",
          "moneda extranjera privada": "dep_me_priv", "sector público y financiero": "dep_publico_fin"}
VD = [("2023-11-30", piso), (piso, fin_a), ("2023-11-30", fin_a)]
T55 = pd.DataFrame({f"{pd.Timestamp(a):%Y-%m} → {pd.Timestamp(b):%Y-%m}": [real_a.loc[b, v] - real_a.loc[a, v] for v in piezas.values()]
                    for a, b in VD}, index=list(piezas))
T55.loc["depósitos totales"] = T55.sum()
T55.index.name = "Depósitos (billones de $ de nov-23)"
tabla_latex(T55, "Tabla 5.5. Qué depósitos explican la remonetización: variación real por tipo", "t5_5_depositos_tipo",
            dec=1, lineas_antes=("depósitos totales",), nota="Billones de pesos de noviembre de 2023.")

fig, ax = plt.subplots(figsize=(6.5, 3.0))
z = LA.loc["2023-11-30":] - LA.loc["2023-11-30"]
ax.plot(z.index, z["credito"], color=INK, lw=2.2, label="Crédito real (total)")
ax.plot(z.index, z["depositos"], color=AZUL, lw=1.6, label="Remonetización: depósitos reales")
ax.plot(z.index, z["intermediacion"], color=ROJO, lw=1.6, ls="--", label="Intermediación: crédito / depósitos")
ax.axhline(0, color=MUTED, lw=0.8)
for f in QUIEBRES.values():
    ax.axvline(pd.Timestamp(f), color=MUTED, lw=0.8, ls=":")
ax.set_ylabel("cambio desde nov-23 (100·log)")
ax.set_title("Figura 5.2. Crédito real de los bancos: remonetización e intermediación", loc="left", fontsize=9, color=INK)
ax.legend(loc="upper left", fontsize=7.5, frameon=False)
ax.xaxis.set_major_formatter(fmt_mes); limpiar(ax)
fig.text(0.01, -0.03, "Suma de los balances de todas las entidades (BCRA), deflactada por IPC. Las dos líneas finas suman la gruesa.",
         fontsize=7, color=MUTED)
fig.tight_layout(); guardar(fig, "fig5_2_descomposicion_credito"); plt.show()
""")

md(r"""
**Cómo leer las tablas y la figura.** En la Tabla 5.4, cada fila es una ventana y las tres primeras columnas suman:
el cambio del crédito real (en puntos de $100\times\log$, ≈ %) es el cambio de los depósitos reales más el cambio del
cociente crédito/depósitos. Las dos últimas columnas muestran ese cociente al principio y al final de la ventana. La
Tabla 5.5 abre la remonetización por tipo de depósito, en billones de pesos de noviembre de 2023. En la figura, la
línea negra es el crédito y las dos finas son sus componentes; en cada mes, azul más rojo da negro.
""")
analisis("H9A_DESCOMP")
