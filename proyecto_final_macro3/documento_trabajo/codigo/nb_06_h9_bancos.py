# Sección 6: el desarme banco por banco (H9 bancos)
md(r"""
# 6. El desarme banco por banco

**Idea del diseño.** Todos los bancos vivieron los mismos shocks macro (desinflación, devaluación, salida del cepo,
elecciones), pero no tenían la misma proporción de su activo en LELIQ y pases cuando empezó el desarme. Si la deuda
desplazaba crédito **ocupando el balance** (canal de cantidad), los bancos más expuestos en noviembre de 2023 deberían
haber expandido más su crédito al perder esos activos. Los efectos fijos de mes absorben todo lo común; lo que queda es
la diferencia entre bancos según su exposición. Es un diseño en la línea de Khwaja y Mian (2008).

**Exposición.**
$$E_b = \frac{\text{LELIQ}_b + \text{NOTALIQ}_b + \text{pases con el BCRA}_b + \text{otros BCRA en pesos}_b}{\text{Activo}_b}\Bigg|_{\text{nov-2023}},$$
estandarizada (los coeficientes se leen "por un desvío estándar más de exposición").

**Datos.** El balance mensual de cada entidad que publica el BCRA en datos abiertos (balance de saldos por cuenta y
balance resumido), en miles de pesos corrientes, deflactado por el IPC oficial.
""")

code(r"""
REF = pd.Timestamp("2023-11-30")
MES_REF = REF.strftime("%Y-%m")
QUIEBRES_B = {"dic-23": "2023-12-01", "jul-24": "2024-07-01", "jul-25": "2025-07-01"}
b9 = pb.copy()
b9["ipc"] = b9["fecha"].map(pm["ipc_oficial"].dropna())
print("Meses sin IPC:", sorted(b9.loc[b9["ipc"].isna(), "fecha"].dt.strftime("%Y-%m").unique()))
b9 = b9[b9["ipc"].notna()].copy()
b9["deuda_bcra"] = b9[["leliq", "notaliq", "pases_bcra", "otros_bcra_pesos"]].sum(axis=1)
b9["deuda_tesoro"] = b9[["lefi", "titulos_publicos_pesos"]].sum(axis=1)
b9["deuda_publica"] = b9["deuda_bcra"] + b9["deuda_tesoro"]
b9["prestamos_empresas"] = b9[["prestamos_adelantos", "prestamos_documentos"]].sum(axis=1)
b9["prestamos_familias"] = b9[["prestamos_personales", "prestamos_tarjetas", "prestamos_prendarios", "prestamos_hipotecarios"]].sum(axis=1)
print(f"{len(b9):,} filas, {b9['entidad'].nunique()} entidades, {b9['fecha'].min():%m/%Y} a {b9['fecha'].max():%m/%Y}".replace(",", "."))
""")

md(r"""
## 6.1 Chequeo de escala: la suma de los bancos contra el agregado del BCRA

Antes de usar los balances hay que verificar que **sumados reproduzcan** las series agregadas del panel mensual. Si no,
el plan de cuentas está mal mapeado.
""")

code(r"""
tot = b9.groupby("fecha")[["leliq", "notaliq", "pases_bcra", "prestamos_spnf"]].sum() / 1e3
comp = pd.DataFrame({"LELIQ+NOTALIQ: bancos": tot["leliq"] + tot["notaliq"],
                     "LELIQ+NOTALIQ: BCRA": pm["leliq_notaliq"].reindex(tot.index),
                     "Pases: bancos": tot["pases_bcra"], "Pases: BCRA": pm["pases_posicion_pasiva"].reindex(tot.index),
                     "Préstamos: bancos": tot["prestamos_spnf"], "Préstamos: BCRA": pm["prestamos_sector_privado"].reindex(tot.index)})
sel = comp.loc[pd.to_datetime(["2022-06-30", "2023-06-30", "2023-11-30", "2024-03-31", "2024-08-31", "2025-08-31"])] / 1e6
sel.index = [f"{MESES[f.month - 1]}-{f:%y}" for f in sel.index]; sel.index.name = "Mes"
tabla_latex(sel, "Tabla 6.1. La suma de los bancos contra las series del BCRA (billones de pesos corrientes)", "t6_1_escala", dec=2,
            nota="Pases del BCRA: posición pasiva total (incluye contrapartes que no son bancos). Préstamos de los bancos: "
                 "al sector privado no financiero en pesos y moneda extranjera; los del BCRA, en pesos.")
anotar("H9 bancos", "LELIQ+NOTALIQ nov-23, suma de bancos (billones)", sel.loc["nov-23", "LELIQ+NOTALIQ: bancos"], 6.7, "§3: 6,7 billones")
anotar("H9 bancos", "LELIQ+NOTALIQ nov-23, serie BCRA (billones)", sel.loc["nov-23", "LELIQ+NOTALIQ: BCRA"], 6.8, "§3: 6,8 billones")
""")

md(r"""
**Cómo leer la tabla.** Para cada fecha, pares de columnas comparan la suma de los balances con la serie del BCRA, en
billones de pesos. Si el mapeo es correcto, los pares tienen que ser parecidos.
""")
analisis("H9B_ESCALA")

md(r"""
## 6.2 ¿La deuda pública en los bancos bajó o solo cambió de emisor? (figura de composición del activo del apéndice del paper)

El desarme sacó la deuda del BCRA del activo de los bancos. La pregunta previa es si **la deuda pública total** bajó, o
si los bancos solo cambiaron LELIQ por títulos del Tesoro. Se suman todos los bancos y se expresa cada rubro en % del
activo total del sistema.
""")

code(r"""
sis = b9.groupby("fecha")[["deuda_bcra", "lefi", "titulos_publicos_pesos", "deuda_publica", "prestamos_spnf", "activo"]].sum()
part = sis.div(sis["activo"], axis=0)[["deuda_bcra", "lefi", "titulos_publicos_pesos", "deuda_publica", "prestamos_spnf"]] * 100
part.to_csv(RES / "h9_bancos_composicion_activo.csv")
fechas = list(pd.to_datetime(["2022-01-31", "2023-06-30", "2023-11-30", "2024-03-31", "2024-06-30", "2024-08-31",
                               "2025-06-30", "2025-08-31"])) + [part.index.max()]
T62 = part.loc[fechas].rename(columns={"deuda_bcra": "Deuda del BCRA", "lefi": "LEFI", "titulos_publicos_pesos": "Otros títulos en pesos",
                                       "deuda_publica": "Deuda pública total", "prestamos_spnf": "Crédito privado"})
T62.index = [f"{MESES[f.month - 1]}-{f:%y}" for f in T62.index]; T62.index.name = "Mes"
tabla_latex(T62, "Tabla 6.2. Composición del activo del sistema bancario (% del activo)", "t6_2_composicion", dec=1,
            negrita=pd.DataFrame({c: [i in ("nov-23", "mar-24") and c == "Deuda pública total" for i in T62.index] for c in T62.columns}, index=T62.index))
for f, c, v in [("nov-23", "Deuda del BCRA", 22), ("nov-23", "Deuda pública total", 32), ("mar-24", "Deuda pública total", 43),
                ("nov-23", "Crédito privado", 28)]:
    anotar("H9 bancos", f"{c}, {f} (% del activo)", T62.loc[f, c], v, "§5.3")
anotar("H9 bancos", "Deuda pública total, último mes (% del activo)", T62.iloc[-1]["Deuda pública total"], 26, "§5.3: 26 % en 2026")
anotar("H9 bancos", "Crédito privado, último mes (% del activo)", T62.iloc[-1]["Crédito privado"], 45, "§5.3: 45 %")

fig, ax = plt.subplots(figsize=(6.5, 3.0))
ax.stackplot(part.index, part["deuda_bcra"], part["lefi"], part["titulos_publicos_pesos"], colors=[ROJO, "#E39A8F", "#8FA9D6"],
             labels=["BCRA (LELIQ, NOTALIQ, pases)", "LEFI", "Otros títulos públicos en pesos"], lw=0)
ax.plot(part.index, part["prestamos_spnf"], color=INK, lw=1.8, label="Préstamos al sector privado")
for nombre, f in QUIEBRES_B.items():
    ax.axvline(pd.Timestamp(f), color=MUTED, lw=0.8, ls="--")
    ax.text(pd.Timestamp(f), 1, f" {nombre}", fontsize=7.5, color=MUTED, va="bottom")
ax.set_ylabel("% del activo del sistema")
ax.set_title("Figura 6.1 (composición del activo, apéndice del paper). Composición del activo bancario: deuda pública en pesos y crédito privado", loc="left", fontsize=9, color=INK)
ax.xaxis.set_major_formatter(fmt_mes); limpiar(ax)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), fontsize=7.5, frameon=False, ncol=2)
ax.set_ylim(0, part[["deuda_publica", "prestamos_spnf"]].max().max() * 1.08)
fig.tight_layout(); guardar(fig, "fig6_1_composicion_activo"); plt.show()
""")

md(r"""
**Cómo leer la tabla y la figura.** El área apilada es la deuda pública en pesos en el activo de los bancos, separada
por emisor: rojo, el BCRA; rosa, las LEFI; azul claro, los demás títulos del Tesoro. La altura total del área es la deuda
pública total. La línea negra es el crédito al sector privado. Todo en % del activo del sistema. Las líneas punteadas
marcan el fin de las LELIQ (dic-23), el traspaso de pases a LEFI (jul-24) y el fin de las LEFI (jul-25).
""")
analisis("H9B_COMPOSICION")

md(r"""
## 6.3 Muestra y exposición

Criterios para entrar en la muestra:

1. Presentes **todos los meses** desde enero de 2022 con crédito privado positivo (panel balanceado: sin fusiones, altas
   ni bajas en la ventana).
2. Sin balances **atrasados**: algunas entidades repiten un balance viejo en el archivo de un mes (`fecha_balance`
   distinta del mes); una de ellas repite noviembre de 2023 hasta abril de 2024, justo en el tratamiento.
3. Crédito privado de al menos 5 % del activo en noviembre de 2023: se excluyen bancos de inversión, de tesorería o en
   liquidación, donde el logaritmo del crédito es ruido.

Los controles $Z_b$ son características de noviembre de 2023: tamaño (log del activo), capital (patrimonio neto /
activo), depósitos / activo, crédito / activo y una dummy de banco público.
""")

code(r"""
VENTANA = "2022-01-31"
v = b9[b9["fecha"] >= VENTANA]
n_meses = v["fecha"].nunique()
cobertura = v[v["prestamos_spnf"] > 0].groupby("entidad")["fecha"].nunique()
atrasadas = v.loc[v["fecha_balance"].astype(str) != v["fecha"].dt.strftime("%Y%m"), "entidad"].unique()
balanceadas = cobertura[(cobertura == n_meses) & ~cobertura.index.isin(atrasadas)].index

base = b9[b9["fecha"] == REF].set_index("entidad")
deuda_ref = base[["leliq", "notaliq", "pases_bcra", "otros_bcra_pesos"]].sum(axis=1)
base["E"] = deuda_ref / base["activo"]
base["E_dep"] = deuda_ref / base["depositos"]
base["credito_activo"] = base["prestamos_spnf"] / base["activo"]
base["log_activo"] = np.log(base["activo"])
base["capital"] = base["patrimonio_neto"] / base["activo"]
base["depositos_activo"] = base["depositos"] / base["activo"]
PUBLICOS = {"00011", "00014", "00020", "00029", "00065", "00083", "00093", "00094", "00097", "00268", "00300", "00309", "00311"}
base["publico"] = base.index.isin(PUBLICOS).astype(int)
muestra_b = base[base.index.isin(balanceadas) & (base["credito_activo"] >= 0.05)].copy()

embudo = pd.DataFrame({"Entidades": [b9["entidad"].nunique(), len(base), len(base) - len(set(atrasadas) & set(base.index)),
                                     len(balanceadas), len(muestra_b)]},
                      index=pd.Index(["En el panel (2021–2026)", "Con balance en nov-23", "Sin balances atrasados",
                                      "Balanceadas desde ene-22 (y sin atrasos)", "Con crédito ≥ 5 % del activo: muestra"], name="Paso"))
tabla_latex(embudo, "Tabla 6.3. De las entidades del panel a la muestra", "t6_3_embudo", dec=0,
            nota="Entidades excluidas por balances atrasados: " + ", ".join(atrasadas) + ".")

desc = (muestra_b["E"] * 100).describe()
T64 = pd.DataFrame({"Exposición E (% del activo)": [desc["mean"], desc["std"], desc["min"], desc["25%"], desc["50%"], desc["75%"], desc["max"]]},
                   index=pd.Index(["Media", "Desvío estándar", "Mínimo", "Percentil 25", "Mediana", "Percentil 75", "Máximo"], name="Estadístico"))
tabla_latex(T64, f"Tabla 6.4. Distribución de la exposición en noviembre de 2023 ({len(muestra_b)} entidades)", "t6_4_exposicion", dec=1)
top = muestra_b.sort_values("E", ascending=False).head(10)
T65 = pd.DataFrame({"Exposición (%)": 100 * top["E"].values, "Crédito / activo (%)": 100 * top["credito_activo"].values,
                    "Público": ["sí" if p else "no" for p in top["publico"]]},
                   index=pd.Index([n.title()[:42] for n in top["nombre"]], name="Entidad"))
tabla_latex(T65, "Tabla 6.5. Las diez entidades más expuestas", "t6_5_top10", dec=1)
anotar("H9 bancos", "Entidades en la muestra", len(muestra_b), 61, "§4 / Tabla 2")
anotar("H9 bancos", "Exposición media (%)", desc["mean"], 22, "§4: media de 22 %")
anotar("H9 bancos", "Exposición máxima (%)", desc["max"], 65, "§4: de 0 % a 65 %")
anotar("H9 bancos", "Desvío estándar de la exposición (pp)", desc["std"], 17, "Nota de la Tabla 2: 17 puntos")
""")

md(r"""
**Cómo leer las tablas.** La 6.3 es el embudo de selección. La 6.4 describe la variable de tratamiento: qué fracción de
su activo tenía cada banco en deuda del BCRA en noviembre de 2023; el desvío estándar es la unidad en que se miden
todos los efectos de esta sección. La 6.5 lista los más expuestos.
""")
analisis("H9B_MUESTRA")

md(r"""
## 6.4 Estudio de eventos mes a mes (figura del estudio de eventos por banco del apéndice del paper)

Para cada mes $k$ distinto de noviembre de 2023:
$$y_{b,t} = \alpha_b + \delta_t + \sum_{k \neq \text{nov-23}} \beta_k\, E_b\, \mathbf{1}\{t=k\} + \sum_{k} \mathbf{1}\{t=k\}\, Z_b'\theta_k + \varepsilon_{b,t},$$
con $y_{b,t} = 100\,[\log \text{crédito real}_{b,t} - \log \text{crédito real}_{b,\text{nov-23}}]$. $\beta_k$ dice cuánto
más creció (o cayó) el crédito real de un banco con un desvío más de exposición, respecto de noviembre de 2023. **Antes
de diciembre de 2023 los $\beta_k$ deberían ser cercanos a cero** (tendencias previas paralelas). Errores agrupados por
banco. Se estima sin y con los controles $Z_b$ interactuados con el mes.
""")

code(r"""
d = b9[b9["entidad"].isin(muestra_b.index) & (b9["fecha"] >= VENTANA)].copy()
for c in ["prestamos_spnf", "prestamos_empresas", "prestamos_familias", "deuda_tesoro", "depositos"]:
    real = np.log(d[c].clip(lower=1) / d["ipc"])
    ref_ = real[d["fecha"] == REF].groupby(d.loc[d["fecha"] == REF, "entidad"]).first()
    d[f"y_{c}"] = 100 * (real - d["entidad"].map(ref_))
for c in ["E", "E_dep", "log_activo", "capital", "depositos_activo", "credito_activo", "publico"]:
    d[c] = d["entidad"].map(muestra_b[c])
d["mes"] = d["fecha"].dt.strftime("%Y-%m")
CONTROLES = ["log_activo", "capital", "depositos_activo", "credito_activo", "publico"]

def estudio_eventos(datos, y, expo="E", controles=CONTROLES):
    x = datos.copy()
    ref_ = muestra_b.loc[muestra_b.index.isin(x["entidad"]), expo]
    x["Ez"] = (x[expo] - ref_.mean()) / ref_.std()
    cols = []
    for m in sorted(x["mes"].unique()):
        if m == MES_REF:
            continue
        nombre = f"b_{m.replace('-', '_')}"
        x[nombre] = x["Ez"] * (x["mes"] == m)
        cols.append(nombre)
        for c in controles:
            x[f"{c}_{nombre}"] = x[c] * (x["mes"] == m)
    ctrl_cols = [f"{c}_{n}" for n in cols for c in controles]
    X = pd.concat([x[cols + ctrl_cols], pd.get_dummies(x["entidad"], prefix="b", drop_first=True, dtype=float),
                   pd.get_dummies(x["mes"], prefix="t", drop_first=True, dtype=float)], axis=1)
    m = sm.OLS(x[y], sm.add_constant(X)).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(x["entidad"])[0]})
    out = pd.DataFrame({"mes": [c[2:].replace("_", "-") for c in cols], "beta": m.params[cols].values,
                        "ee": m.bse[cols].values, "p": m.pvalues[cols].values})
    out.loc[len(out)] = [MES_REF, 0.0, 0.0, np.nan]
    out["fecha"] = pd.to_datetime(out["mes"]) + pd.offsets.MonthEnd(0)
    return out.sort_values("fecha").reset_index(drop=True)

TRAMOS_ES = {"pre (ene-22 a oct-23)": ("2022-01-31", "2023-10-31"), "dic-23 a jun-24": ("2023-12-31", "2024-06-30"),
             "jul-24 a jun-25": ("2024-07-31", "2025-06-30"), "jul-25 a ago-26": ("2025-07-31", "2030-01-01")}
def por_tramo(es):
    return pd.DataFrame({k: es[(es["fecha"] >= a) & (es["fecha"] <= b)]["beta"].agg(["mean", "min", "max"])
                         for k, (a, b) in TRAMOS_ES.items()}).T

es_sin = estudio_eventos(d, "y_prestamos_spnf", controles=[])
es_con = estudio_eventos(d, "y_prestamos_spnf")
es_con.to_csv(RES / "h9_bancos_estudio_eventos.csv", index=False)
a, b = por_tramo(es_sin), por_tramo(es_con)
T66 = pd.DataFrame({"Sin controles: media": a["mean"], "Sin controles: rango": [f"[{ar(x)}; {ar(y)}]" for x, y in zip(a["min"], a["max"])],
                    "Con controles: media": b["mean"], "Con controles: rango": [f"[{ar(x)}; {ar(y)}]" for x, y in zip(b["min"], b["max"])]},
                   index=pd.Index(list(TRAMOS_ES), name="Tramo"))
tabla_latex(T66, "Tabla 6.6. Coeficientes mensuales del estudio de eventos, resumidos por tramo", "t6_6_es_tramos", dec=1,
            nota="Promedio, mínimo y máximo de los β_k de cada tramo: puntos de 100 × log del crédito real por un desvío "
                 "estándar de exposición, respecto de nov-23.")

fig, ax = plt.subplots(figsize=(6.5, 3.1))
ax.axvspan(pd.Timestamp("2022-01-01"), REF, color=SOMBRA, lw=0, zorder=0)
ax.text(pd.Timestamp("2022-12-15"), 0.97, "pre-tratamiento", transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=7.5, color=MUTED)
for es, color, et, dx in [(es_sin, AZUL, "Sin controles", -6), (es_con, ROJO, "Con controles × mes", 6)]:
    x = es["fecha"] + pd.Timedelta(days=dx)
    ax.fill_between(x, es["beta"] - 1.96 * es["ee"], es["beta"] + 1.96 * es["ee"], color=color, alpha=0.12, lw=0)
    ax.plot(x, es["beta"], color=color, lw=1.8, label=et)
ax.axhline(0, color=MUTED, lw=0.8)
for nombre, f in QUIEBRES_B.items():
    ax.axvline(pd.Timestamp(f), color=MUTED, lw=0.8, ls="--")
    ax.text(pd.Timestamp(f), 0.02, f" {nombre}", transform=ax.get_xaxis_transform(), fontsize=7.5, color=MUTED)
ax.set_ylabel("Δ log crédito real vs. nov-23 (×100)\npor 1 desvío de exposición")
ax.set_title("Figura 6.2 (estudio de eventos por banco, apéndice del paper). Crédito real de los bancos más expuestos a LELIQ y pases en nov-2023", loc="left", fontsize=9, color=INK)
ax.xaxis.set_major_formatter(fmt_mes); limpiar(ax); ax.legend(loc="lower left", fontsize=8, frameon=False)
fig.tight_layout(); guardar(fig, "fig6_2_bancos_estudio_eventos"); plt.show()
""")

md(r"""
**Cómo leer la figura.** Cada punto de una línea es un $\beta_k$: cuánto más (o menos) creció el crédito real, desde
noviembre de 2023, en un banco con un desvío estándar más de exposición que otro. Noviembre de 2023 vale cero por
construcción. La zona gris es el período previo al tratamiento, donde las líneas deberían oscilar alrededor de cero; a
la derecha de "dic-23", un *crowding in* se vería como líneas que suben y se despegan de cero. Las bandas son IC al
95 % agrupados por banco.
""")
analisis("H9B_ES")

md(r"""
## 6.5 Robustez del estudio de eventos

El mismo estudio de eventos (con controles) con otra exposición, otras muestras y otras dependientes. Se reporta el
promedio de los $\beta_k$ en cada tramo.
""")

code(r"""
grandes = muestra_b.sort_values("activo", ascending=False).index[:5]
variantes = {"base": (d, "y_prestamos_spnf", "E"),
             "exposición / depósitos": (d[d["E_dep"].notna() & np.isfinite(d["E_dep"])], "y_prestamos_spnf", "E_dep"),
             "sin bancos públicos": (d[d["publico"] == 0], "y_prestamos_spnf", "E"),
             "sin los 5 más grandes": (d[~d["entidad"].isin(grandes)], "y_prestamos_spnf", "E"),
             "crédito a empresas": (d, "y_prestamos_empresas", "E"),
             "crédito a familias": (d, "y_prestamos_familias", "E"),
             "títulos del Tesoro en cartera": (d, "y_deuda_tesoro", "E"),
             "depósitos": (d, "y_depositos", "E")}
filas = {}
for nombre, (datos, y, expo) in variantes.items():
    ctrl = [c for c in CONTROLES if not (c == "publico" and datos["publico"].nunique() == 1)]
    t = por_tramo(estudio_eventos(datos, y, expo=expo, controles=ctrl))["mean"]
    t["Bancos"] = datos["entidad"].nunique()
    filas[nombre] = t
rob = pd.DataFrame(filas).T
rob.to_csv(RES / "h9_bancos_robustez.csv")
rob.index.name = "Variante (100 × log)"
tabla_latex(rob, "Tabla 6.7. Estudio de eventos: promedio de los coeficientes por tramo, variantes", "t6_7_robustez",
            dec={**{c: 1 for c in rob.columns}, "Bancos": 0}, lineas_antes=("crédito a empresas",),
            nota="Con controles × mes. Las cuatro primeras filas son el crédito privado total; las siguientes cambian la dependiente.")
""")

md(r"""
**Cómo leer la tabla.** Cada fila es una variante y cada columna, el promedio de los coeficientes mensuales en un tramo
(en puntos de $100\times\log$, por un desvío de exposición). Lo que importa es la **diferencia entre el tramo previo y
los posteriores**: un nivel distinto de cero ya en el tramo previo indica que esa serie es ruidosa o que hay
tendencias distintas antes del tratamiento.
""")
analisis("H9B_ROBUSTEZ")

md(r"""
## 6.6 Diferencias en diferencias por tramo (Tabla 2 del paper)

Los promedios anteriores no dicen si el cambio es significativo. Se estima directamente un coeficiente por tramo,
**relativo al promedio previo** (enero de 2022 a noviembre de 2023):
$$y_{b,t} = \alpha_b + \delta_t + \sum_{p=1}^{3} \beta_p\, E_b\, \mathbf{1}\{t \in p\} + \sum_{k} \mathbf{1}\{t=k\}\, Z_b'\theta_k + \varepsilon_{b,t},$$
con los tramos $p$: fin de las LELIQ (dic-23 a jun-24), LEFI (jul-24 a jun-25) y posterior (jul-25 a ago-26).

Además de los logaritmos, las dependientes se miden **en puntos porcentuales del activo de noviembre de 2023**,
$100\cdot x^{real}_{b,t}/\text{activo}^{real}_{b,\text{nov-23}}$, que no explotan en bancos con saldos chicos y tienen
una ventaja clave: **la deuda del BCRA, los títulos del Tesoro, el crédito y los depósitos quedan en la misma unidad**,
de modo que se puede comparar cuánto balance se liberó con cuánto fue a crédito. La versión **ponderada por activo**
responde a la pregunta agregada (cuánto pesan los bancos expuestos en el sistema); es la del paper.
""")

code(r"""
TRAMOS = {"dic-23 a jun-24": ("2023-12-31", "2024-06-30"), "jul-24 a jun-25": ("2024-07-31", "2025-06-30"),
          "jul-25 a ago-26": ("2025-07-31", "2030-01-01")}
act_ref_real = d.loc[d["fecha"] == REF].set_index("entidad")["activo"] / d.loc[d["fecha"] == REF].set_index("entidad")["ipc"]
for c in ["prestamos_spnf", "deuda_tesoro", "deuda_bcra", "deuda_publica", "depositos"]:
    d[f"pp_{c}"] = 100 * (d[c] / d["ipc"]) / d["entidad"].map(act_ref_real)

def did_tramos(datos, y, expo="E", controles=CONTROLES, ponderar=False):
    x = datos.copy()
    ref_ = muestra_b.loc[muestra_b.index.isin(x["entidad"]), expo]
    x["Ez"] = (x[expo] - ref_.mean()) / ref_.std()
    cols = []
    for nombre, (a, b) in TRAMOS.items():
        x["g_" + nombre] = x["Ez"] * x["fecha"].between(a, b)
        cols.append("g_" + nombre)
    ctrl = []
    for m in sorted(x["mes"].unique())[1:]:
        for c in controles:
            x[f"{c}_{m}"] = x[c] * (x["mes"] == m)
            ctrl.append(f"{c}_{m}")
    X = sm.add_constant(pd.concat([x[cols + ctrl], pd.get_dummies(x["entidad"], prefix="b", drop_first=True, dtype=float),
                                   pd.get_dummies(x["mes"], prefix="t", drop_first=True, dtype=float)], axis=1))
    grupos = pd.factorize(x["entidad"])[0]
    mod = (sm.WLS(x[y], X, weights=x["entidad"].map(muestra_b["activo"])) if ponderar else sm.OLS(x[y], X))
    m = mod.fit(cov_type="cluster", cov_kwds={"groups": grupos})
    return {nombre: (m.params[c], m.pvalues[c], m.bse[c]) for nombre, c in zip(TRAMOS, cols)}

DEP_DID = {"Deuda del BCRA (pp)": "pp_deuda_bcra", "Títulos del Tesoro (pp)": "pp_deuda_tesoro",
           "Deuda pública total (pp)": "pp_deuda_publica", "Crédito privado (pp)": "pp_prestamos_spnf",
           "Depósitos (pp)": "pp_depositos", "Crédito privado real (100·log)": "y_prestamos_spnf",
           "  a empresas (100·log)": "y_prestamos_empresas", "  a familias (100·log)": "y_prestamos_familias"}
filas = []
for etiqueta, y in DEP_DID.items():
    for ponderar in (True, False):
        r = did_tramos(d, y, ponderar=ponderar)
        filas.append({"dependiente": etiqueta, "ponderacion": "activo" if ponderar else "ninguna",
                      **{f"coef {k}": v[0] for k, v in r.items()}, **{f"p {k}": v[1] for k, v in r.items()},
                      **{f"ee {k}": v[2] for k, v in r.items()}})
did = pd.DataFrame(filas)
did.to_csv(RES / "h9_bancos_did_tramos.csv", index=False)

def tabla_did(df, pond):
    x = df[df["ponderacion"] == pond].set_index("dependiente")
    out = {}
    for dep in x.index:
        out[dep] = [cel(x.loc[dep, f"coef {t}"], x.loc[dep, f"p {t}"]) for t in TRAMOS]
        out[f"  ({dep.strip()})"] = ["(" + ar(x.loc[dep, f"ee {t}"]) + ")" for t in TRAMOS]
    T = pd.DataFrame(out, index=list(TRAMOS)).T
    T.index = [i if not i.startswith("  (") else "" for i in T.index]
    T.index.name = "Dependiente"
    return T
T68 = tabla_did(did, "activo")
tabla_latex(T68, "Tabla 6.8 (Tabla 2 del paper). Bancos más expuestos a LELIQ y pases: DiD por tramo, ponderado por activo",
            "t6_8_did", alinear="rrr", lineas_antes=("Crédito privado real (100·log)",),
            negrita=pd.DataFrame({c: [i in ("Crédito privado (pp)",) for i in T68.index] for c in T68.columns}, index=T68.index),
            nota=f"Cada celda: cambio de la variable respecto de su promedio ene-22 a nov-23 para un banco con un desvío "
                 f"estándar más de exposición ({ar(100 * muestra_b['E'].std())} puntos de su activo). {len(muestra_b)} "
                 "entidades, ene-22 a ago-26; efectos fijos de banco y de mes; características de nov-23 × mes. "
                 "Errores agrupados por banco entre paréntesis.")
T68b = tabla_did(did, "ninguna")
tabla_latex(T68b, "Tabla 6.9. La misma tabla sin ponderar", "t6_9_did_sin_ponderar", alinear="rrr",
            lineas_antes=("Crédito privado real (100·log)",))
x = did[did["ponderacion"] == "activo"].set_index("dependiente")
anotar("H9 bancos", "DiD: deuda del BCRA, jul-24 a jun-25 (pp)", x.loc["Deuda del BCRA (pp)", "coef jul-24 a jun-25"], -11, "§5.4: 'perdió 11 puntos'")
for t, v in [("jul-24 a jun-25", -7.5), ("jul-25 a ago-26", -9.9)]:
    anotar("H9 bancos", f"DiD: deuda pública total, {t} (pp)", x.loc["Deuda pública total (pp)", f"coef {t}"], v, "§5.4: 'entre 7,5 y 9,9'")
anotar("H9 bancos", "DiD: depósitos, jul-25 a ago-26 (pp)", x.loc["Depósitos (pp)", "coef jul-25 a ago-26"], -11.7, "§5.4: 11,7 puntos")
c, e = x.loc["Crédito privado (pp)", "coef jul-24 a jun-25"], x.loc["Crédito privado (pp)", "ee jul-24 a jun-25"]
liberado = -x.loc["Deuda pública total (pp)", "coef jul-24 a jun-25"]
anotar("H9 bancos", "Traspaso máximo a crédito (IC 95 % sup. / balance liberado), jul-24 a jun-25", (c + 1.96 * e) / liberado, 0.2,
       "§5.4: 'descarta que más de una quinta parte'")
print(f"Crédito (pp), jul-24 a jun-25: {ar(c)} (IC 95 %: {ar(c - 1.96 * e)} a {ar(c + 1.96 * e)}); "
      f"balance liberado (deuda pública total): {ar(liberado)} pp; traspaso máximo compatible: {ar(100 * (c + 1.96 * e) / liberado, 0)} %")
""")

md(r"""
**Cómo leer la tabla.** Cada celda es un $\beta_p$: el cambio de la variable, respecto de su promedio previo, en un
banco con un desvío estándar más de exposición, con el error estándar agrupado por banco debajo. En el bloque de arriba
todas las variables están en puntos del activo de noviembre de 2023, así que se pueden sumar y restar: si la deuda del
BCRA cae 11 puntos y la deuda pública total cae 9, el banco liberó 9 puntos de balance, y la pregunta es cuántos de esos
9 fueron a crédito. El bloque de abajo está en logaritmos (≈ % de cambio). En negrita, la fila clave: el crédito en
puntos del activo.
""")
analisis("H9B_DID")

md(r"""
## 6.7 El fondeo: ¿qué depósitos perdieron los bancos expuestos?

La sección 6.6 muestra que los bancos expuestos perdieron depósitos en vez de prestar más. Una hipótesis natural es que
fondeaban las LELIQ con **plazos fijos remunerados**: al desaparecer el activo que pagaba la tasa, dejaron de pagarla y
los plazos fijos se fueron. Si es así, la caída tiene que concentrarse en plazos fijos en pesos (no en vista ni en
moneda extranjera), y esos bancos tienen que haber bajado su **tasa pasiva** más que el resto.

**Tasa pasiva implícita** (TNA, %): intereses por plazos fijos en pesos del mes (diferencia del acumulado del
ejercicio), por 12, sobre el stock promedio de plazos fijos. Es ruidosa en bancos chicos: se excluyen los meses con
menos de $1.000 millones de plazo fijo y se recorta a [0, 300]; se mide contra la mediana de los bancos en el mes.
""")

code(r"""
d["dep_publico_fin"] = d["depositos"] - d["depositos_spnf"]
for c in ["dep_plazo_pesos_priv", "dep_vista_pesos_priv", "dep_me_priv", "dep_publico_fin"]:
    d[f"pp_{c}"] = 100 * (d[c] / d["ipc"]) / d["entidad"].map(act_ref_real)
tasa = b9.sort_values(["entidad", "fecha"]).copy()
flujo = tasa["int_plazo_pesos_acum"] - tasa.groupby("entidad")["int_plazo_pesos_acum"].shift(1)
tasa["flujo_int"] = flujo.where(tasa["fecha"].dt.month != 1, tasa["int_plazo_pesos_acum"])
stock_medio = (tasa["dep_plazo_pesos_total"] + tasa.groupby("entidad")["dep_plazo_pesos_total"].shift(1)) / 2
tasa["tna_pf"] = (100 * 12 * tasa["flujo_int"] / stock_medio).where(stock_medio > 1e6).clip(0, 300)
d = d.merge(tasa[["entidad", "fecha", "tna_pf"]], on=["entidad", "fecha"], how="left")
d["tna_pf_rel"] = d["tna_pf"] - d.groupby("fecha")["tna_pf"].transform("median")
med = d.groupby("fecha")["tna_pf"].median()
print("Tasa pasiva implícita, mediana entre bancos (TNA %):",
      ", ".join(f"{MESES[f.month - 1]}-{f:%y} {ar(med.loc[f])}" for f in pd.to_datetime(["2023-06-30", "2023-11-30", "2024-03-31", "2024-08-31", "2025-08-31"])))

DEP_FONDEO = {"Plazo fijo en pesos (pp)": "pp_dep_plazo_pesos_priv", "A la vista en pesos (pp)": "pp_dep_vista_pesos_priv",
              "En moneda extranjera (pp)": "pp_dep_me_priv", "Sector público y financiero (pp)": "pp_dep_publico_fin",
              "Tasa pasiva implícita vs. mediana (pp de TNA)": "tna_pf_rel"}
filas = []
for etiqueta, y in DEP_FONDEO.items():
    r = did_tramos(d.dropna(subset=[y]), y, ponderar=True)
    filas.append({"dependiente": etiqueta, **{f"coef {k}": v[0] for k, v in r.items()}, **{f"p {k}": v[1] for k, v in r.items()},
                  **{f"ee {k}": v[2] for k, v in r.items()}})
fondeo = pd.DataFrame(filas)
fondeo.to_csv(RES / "h9_bancos_fondeo.csv", index=False)

ratio = b9.assign(r=b9["deuda_bcra"] / b9["activo"])
for nombre, (a, b) in {"E_2023": ("2023-01-31", "2023-11-30"), "E_2022": ("2022-01-31", "2022-12-31")}.items():
    muestra_b[nombre] = ratio[ratio["fecha"].between(a, b)].groupby("entidad")["r"].mean().reindex(muestra_b.index)
    d[nombre] = d["entidad"].map(muestra_b[nombre])
corr_E = muestra_b[["E", "E_2023", "E_2022"]].corr()
filas_alt = []
for expo in ["E_2023", "E_2022"]:
    for etiqueta, y in [("Crédito privado (pp)", "pp_prestamos_spnf"), ("Deuda pública total (pp)", "pp_deuda_publica"),
                        ("Depósitos (pp)", "pp_depositos")]:
        r = did_tramos(d, y, expo=expo, ponderar=True)
        filas_alt.append({"exposicion": expo, "dependiente": etiqueta, **{f"coef {k}": v[0] for k, v in r.items()},
                          **{f"p {k}": v[1] for k, v in r.items()}, **{f"ee {k}": v[2] for k, v in r.items()}})
privados = d[d["publico"] == 0]
for expo in ["E", "E_2023", "E_2022"]:
    r = did_tramos(privados, "pp_prestamos_spnf", expo=expo, ponderar=True, controles=[c for c in CONTROLES if c != "publico"])
    filas_alt.append({"exposicion": expo, "dependiente": "Crédito privado (pp), solo bancos privados",
                      **{f"coef {k}": v[0] for k, v in r.items()}, **{f"p {k}": v[1] for k, v in r.items()}, **{f"ee {k}": v[2] for k, v in r.items()}})
alt = pd.DataFrame(filas_alt)
alt.to_csv(RES / "h9_bancos_exposicion_alternativa.csv", index=False)

out = {"A. Depósitos y tasa pasiva (exposición de nov-23)": ["", "", ""]}
for _, r in fondeo.iterrows():
    out[r["dependiente"]] = [cel(r[f"coef {t}"], r[f"p {t}"]) for t in TRAMOS]
NOM_E = {"E": "nov-23", "E_2023": "promedio 2023", "E_2022": "promedio 2022"}
out["B. Exposición medida antes del tratamiento"] = ["", "", ""]
for _, r in alt.iterrows():
    out[f"{r['dependiente']}, exposición {NOM_E[r['exposicion']]}"] = [cel(r[f"coef {t}"], r[f"p {t}"]) for t in TRAMOS]
TA5 = pd.DataFrame(out, index=list(TRAMOS)).T
TA5.index.name = "Dependiente"
tabla_latex(TA5, "Tabla 6.10 (tabla de fondeo del apéndice del paper). Fondeo y exposición alternativa", "t6_10_fondeo", alinear="rrr",
            lineas_antes=("B. Exposición medida antes del tratamiento",),
            nota="Mismo diseño que la Tabla 6.8 (ponderado por activo, errores agrupados por banco). Correlación de la "
                 f"exposición de nov-23 con la de 2023: {ar(corr_E.loc['E', 'E_2023'], 2)}; con la de 2022: {ar(corr_E.loc['E', 'E_2022'], 2)}.")
xa = alt.set_index(["exposicion", "dependiente"])
anotar("H9 bancos", "Exposición 2022: crédito (pp), jul-25 a ago-26", xa.loc[("E_2022", "Crédito privado (pp)"), "coef jul-25 a ago-26"], -11.8, "§5.4: −11,8")
anotar("H9 bancos", "Exposición 2022: crédito, p jul-25 a ago-26", xa.loc[("E_2022", "Crédito privado (pp)"), "p jul-25 a ago-26"], 0.003, "§5.4: p=0,003")
""")

md(r"""
**Cómo leer la tabla.** En el bloque A, cada fila es un tipo de depósito (en puntos del activo de nov-23) o la tasa
pasiva relativa; los coeficientes se leen como en la Tabla 6.8. Si los plazos fijos explicaran la caída de depósitos,
la primera fila tendría que ser la más negativa. En el bloque B se repite el diseño con la exposición promedio de 2023 y
de 2022, más lejos del tratamiento y por lo tanto menos sujeta a decisiones de cartera de último momento.
""")
analisis("H9B_FONDEO")

md(r"""
## 6.8 Reasignación entre bancos: ¿el DiD esconde un canal de cantidad a nivel sistema?

El DiD compara bancos expuestos con bancos poco expuestos. Si los fondos liberados **se movieron entre bancos** (los
depósitos que perdieron los expuestos aparecieron en los otros, y esos prestaron más), el grupo de comparación queda
contaminado: el supuesto de que el tratamiento de un banco no afecta a los demás (SUTVA) falla, y un efecto de cantidad
a nivel sistema podría quedar invisible. Tres pruebas:

1. **Cociente crédito / depósitos.** Si los expuestos usaron el balance liberado para sostener crédito pese a perder
   fondeo, el cociente sube en ellos. Se calcula solo en entidades que se fondean con depósitos (depósitos ≥ 40 % del
   activo); las financieras de automotrices casi no captan y su cociente llega a miles de puntos.
2. **Participación por terciles de exposición** en los depósitos y en el crédito del panel: ¿quién ganó?
3. **¿El crédito siguió al fondeo?** Regresión entre bancos del cambio del crédito sobre el cambio de los depósitos,
   noviembre de 2023 a agosto de 2026, en puntos del activo.
""")

code(r"""
con_dep = muestra_b.index[muestra_b["depositos_activo"] >= 0.40]
en_c = d["entidad"].isin(con_dep)
d["cred_dep"] = (100 * d["prestamos_spnf"] / d["depositos"]).where(en_c)
d["cred_dep_pn"] = (100 * d["prestamos_spnf"] / (d["depositos"] + d["patrimonio_neto"])).where(en_c)
filas = []
for etiqueta, y in {"Crédito / depósitos (pp)": "cred_dep", "Crédito / (depósitos + patrimonio) (pp)": "cred_dep_pn",
                    "Depósitos reales (100·log)": "y_depositos", "Crédito real (100·log)": "y_prestamos_spnf"}.items():
    x = d.dropna(subset=[y])
    r = did_tramos(x, y, ponderar=True)
    filas.append({"dependiente": etiqueta, "bancos": x["entidad"].nunique(), **{f"coef {k}": v[0] for k, v in r.items()},
                  **{f"p {k}": v[1] for k, v in r.items()}, **{f"ee {k}": v[2] for k, v in r.items()}})
reas = pd.DataFrame(filas)
reas.to_csv(RES / "h9_bancos_reasignacion_did.csv", index=False)
T611 = pd.DataFrame({t: [f"{cel(r[f'coef {t}'], r[f'p {t}'])} ({ar(r[f'ee {t}'])})" for _, r in reas.iterrows()] for t in TRAMOS},
                    index=pd.Index(reas["dependiente"], name="Dependiente"))
T611["Bancos"] = reas["bancos"].astype(str).values
tabla_latex(T611, "Tabla 6.11. Cocientes de fondeo: DiD por tramo, ponderado por activo", "t6_11_cocientes", alinear="rrrr",
            nota=f"Cocientes en {len(con_dep)} entidades con depósitos ≥ 40 % del activo "
                 f"({ar(100 * muestra_b.loc[con_dep, 'activo'].sum() / muestra_b['activo'].sum())} % del activo de la muestra). "
                 f"Mediana del cociente crédito/depósitos en nov-23: {ar(d.loc[d['fecha'] == REF, 'cred_dep'].median())} %. "
                 "Error estándar agrupado entre paréntesis.")

muestra_b["tercil"] = pd.qcut(muestra_b["E"], 3, labels=["bajo", "medio", "alto"])
d["tercil"] = d["entidad"].map(muestra_b["tercil"])
tot_t = d.groupby(["fecha", "tercil"], observed=True)[["depositos", "prestamos_spnf"]].sum()
part_t = (tot_t / tot_t.groupby("fecha").transform("sum") * 100).unstack("tercil")
FT = {"nov-23": REF, "jun-25": pd.Timestamp("2025-06-30"), "ago-26": d["fecha"].max()}
filas = []
for var, nom in [("depositos", "Depósitos"), ("prestamos_spnf", "Crédito privado")]:
    for t in ["bajo", "medio", "alto"]:
        v = {k: part_t.loc[f, (var, t)] for k, f in FT.items()}
        rng = muestra_b[muestra_b["tercil"] == t]["E"]
        filas.append({"Variable": nom, "Tercil": f"{t} ({ar(100 * rng.min(), 0)}–{ar(100 * rng.max(), 0)} %)",
                      **{f"Part. {k}": v[k] for k in v}, "Δ nov-23 → ago-26": ar(v["ago-26"] - v["nov-23"], 1, signo=True)})
T612 = sin_repetir(pd.DataFrame(filas).set_index("Variable"))
pd.DataFrame(filas).to_csv(RES / "h9_bancos_reasignacion_terciles.csv", index=False)
tabla_latex(T612, "Tabla 6.12. Participación de cada tercil de exposición en los depósitos y el crédito del panel (%)",
            "t6_12_terciles", dec=1, alinear="lrrrr", lineas_antes=("Crédito privado",),
            nota="Terciles de la exposición de nov-23; entre paréntesis, el rango de exposición del tercil (% del activo).")

fig, axes = plt.subplots(1, 2, figsize=(6.8, 3.0))
for ax, (var, tit) in zip(axes, [("depositos", "(a) Depósitos"), ("prestamos_spnf", "(b) Crédito al sector privado")]):
    for t, color in {"bajo": AZUL, "medio": VERDE, "alto": ROJO}.items():
        s = part_t[(var, t)]
        ax.plot(s.index, s, color=color, lw=1.8, label=f"Exposición {t}")
        ax.text(s.index[-1] + pd.Timedelta(days=20), s.iloc[-1], t, color=color, fontsize=7.5, va="center")
    for f in QUIEBRES_B.values():
        ax.axvline(pd.Timestamp(f), color=MUTED, lw=0.8, ls="--")
    ax.set_title(tit + ", % del total del panel", loc="left", fontsize=8.5, color=INK)
    ax.xaxis.set_major_locator(mdates.YearLocator()); ax.xaxis.set_major_formatter(fmt_mes); limpiar(ax)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.52, 1.08), fontsize=8)
fig.text(0.01, -0.05, "Figura 6.3. Terciles de la exposición a LELIQ, NOTALIQ y pases en nov-23. Líneas punteadas: dic-23, jul-24 y jul-25.",
         fontsize=7.5, color=MUTED)
fig.tight_layout(); guardar(fig, "fig6_3_reasignacion"); plt.show()

ini = d[d["fecha"] == REF].set_index("entidad"); fin = d[d["fecha"] == d["fecha"].max()].set_index("entidad")
cambios = pd.DataFrame({"d_credito": fin["pp_prestamos_spnf"] - ini["pp_prestamos_spnf"], "d_depositos": fin["pp_depositos"] - ini["pp_depositos"],
                        "E": muestra_b["E"], "activo": muestra_b["activo"]}).dropna()
cambios["Ez"] = (cambios["E"] - cambios["E"].mean()) / cambios["E"].std()
filas = []
for nombre, regs, pond in [("Δ crédito ~ Δ depósitos", ["d_depositos"], True),
                           ("Δ crédito ~ Δ depósitos + exposición", ["d_depositos", "Ez"], True),
                           ("Δ crédito ~ Δ depósitos (sin ponderar)", ["d_depositos"], False)]:
    X = sm.add_constant(cambios[regs])
    m = (sm.WLS(cambios["d_credito"], X, weights=cambios["activo"]) if pond else sm.OLS(cambios["d_credito"], X)).fit(cov_type="HC1")
    for r in regs:
        filas.append({"Modelo": nombre, "Regresor": "Δ depósitos (pp)" if r == "d_depositos" else "exposición (1 desvío)",
                      "Coef.": cel(m.params[r], m.pvalues[r], 2), "ee (HC1)": ar(m.bse[r], 3), "p": pv(m.pvalues[r]),
                      "R²": ar(m.rsquared, 2), "n": str(int(m.nobs))})
T613 = sin_repetir(pd.DataFrame(filas).set_index("Modelo"))
pd.DataFrame(filas).to_csv(RES / "h9_bancos_reasignacion_regresion.csv", index=False)
tabla_latex(T613, "Tabla 6.13. ¿El crédito siguió al fondeo? Cambios entre bancos, nov-23 a ago-26 (pp del activo de nov-23)",
            "t6_13_credito_fondeo", alinear="lrrrrr", nota="Errores robustos a heterocedasticidad (HC1). Ponderado por activo de nov-23 salvo indicación.")
""")

md(r"""
**Cómo leer las tablas y la figura.** La Tabla 6.11 repite el DiD con cocientes de fondeo. La 6.12 y la Figura 6.3
muestran qué porción de los depósitos y del crédito de los 61 bancos tiene cada tercil de exposición: si una línea sube,
ese grupo de bancos ganó participación. La 6.13 es una regresión de corte transversal: cuántos puntos de crédito ganó un
banco por cada punto de depósitos que ganó, y si la exposición agrega algo una vez que se conoce el cambio de depósitos.
""")
analisis("H9B_REASIGNACION")

md(r"""
## 6.9 Inferencia con pocos bancos: placebo de fecha, permutación y *wild cluster bootstrap* (tabla del apéndice del paper)

La Tabla 2 del paper (Tabla 6.8) usa errores agrupados por banco con 61 grupos. Con pocos grupos y ponderación por
activo (unos pocos bancos grandes pesan mucho), el error agrupado puede **subestimar la incertidumbre**. Tres chequeos
sobre las cuatro dependientes principales de la Tabla 2, ponderadas por activo:

1. **Placebo de fecha.** Solo con datos previos al desarme (enero de 2022 a noviembre de 2023), se finge que el
   tratamiento empezó en cada mes entre junio de 2022 y junio de 2023, y se estima
   $E_b\times\mathbf 1\{t>\text{fecha falsa}\}$ con los mismos efectos fijos y controles. Si el diseño es sano, no
   debería aparecer nada.
2. **Inferencia por permutación.** Se reasigna la exposición $E_b$ al azar entre los bancos (999 veces) y se reestiman
   los tres coeficientes por tramo. El $p$-valor es la fracción de permutaciones con un coeficiente al menos tan grande
   (en valor absoluto) como el observado:
   $$p_{\text{perm}} = \frac{1 + \#\{r : |\hat\beta^{(r)}| \ge |\hat\beta|\}}{999 + 1}.$$
   No depende de ninguna aproximación asintótica.
3. **Wild cluster bootstrap restringido** (pesos de Rademacher por banco, 1.999 repeticiones, con la nula
   $\beta_p=0$ impuesta), sobre el estadístico $t$ agrupado. Es la corrección estándar con pocos grupos (Cameron,
   Gelbach y Miller, 2008).

Para que las 999 + 1.999 reestimaciones sean rápidas se usa **Frisch-Waugh-Lovell**: los efectos fijos y los
controles × mes se proyectan una sola vez (descomposición QR con pivoteo) y cada repetición solo reestima los tres
coeficientes de tratamiento. El primer bloque verifica que, con la muestra completa, esa estimación coincide con la de
la Tabla 6.8.
""")

code(r"""
from scipy.linalg import qr as qr_pivot

def proyector_fijos(datos, controles=CONTROLES, ponderar=True):
    # Base ortonormal de [constante, controles × mes, efectos fijos de banco y de mes], ponderada por activo.
    x = datos.reset_index(drop=True)
    meses = sorted(x["mes"].unique())
    ctrl = [(x[c] * (x["mes"] == m)).to_numpy(float) for m in meses[1:] for c in controles]
    F = np.column_stack([np.ones(len(x)), *ctrl,
                         pd.get_dummies(x["entidad"], drop_first=True, dtype=float).to_numpy(),
                         pd.get_dummies(x["mes"], drop_first=True, dtype=float).to_numpy()])
    w = x["entidad"].map(muestra_b["activo"]).to_numpy(float) if ponderar else np.ones(len(x))
    sw = np.sqrt(w / w.mean())
    Q, R, _ = qr_pivot(F * sw[:, None], mode="economic", pivoting=True)
    rango = int((np.abs(np.diag(R)) > 1e-8 * np.abs(R[0, 0])).sum())
    return Q[:, :rango], sw, rango

def residualizar(Q, v):
    return v - Q @ (Q.T @ v)

def tratamientos(datos, Ez_b, tramos):
    x = datos.reset_index(drop=True)
    ez = x["entidad"].map(Ez_b).to_numpy(float)
    return np.column_stack([ez * x["fecha"].between(a, b).to_numpy() for a, b in tramos.values()])

def ols_cluster(T, y, grupos, k_total):
    # Coeficientes y errores agrupados con la misma corrección de muestra chica que statsmodels.
    # y puede ser un vector o una matriz n × B (una columna por repetición del bootstrap).
    Y = y[:, None] if y.ndim == 1 else y
    bread = np.linalg.inv(T.T @ T)
    b = bread @ (T.T @ Y)
    e = Y - T @ b
    G = grupos.max() + 1
    Gm = np.zeros((G, len(Y)))
    Gm[grupos, np.arange(len(Y))] = 1.0
    S = np.stack([Gm @ (T[:, [k]] * e) for k in range(T.shape[1])], axis=1)   # G × K × B
    n = len(Y)
    c = G / (G - 1) * (n - 1) / (n - k_total)
    meat = np.einsum("gkb,glb->bkl", S, S)
    V = c * np.einsum("kl,blm,mn->bkn", bread, meat, bread)
    ee = np.sqrt(np.einsum("bkk->bk", V)).T
    return (b[:, 0], ee[:, 0]) if y.ndim == 1 else (b, ee)

DEP_INF = {"Crédito privado (pp)": "pp_prestamos_spnf", "Crédito privado real (100·log)": "y_prestamos_spnf",
           "Depósitos (pp)": "pp_depositos", "Deuda pública total (pp)": "pp_deuda_publica"}
Ez_banco = (muestra_b["E"] - muestra_b["E"].mean()) / muestra_b["E"].std()

Q, sw, rango = proyector_fijos(d)
grupos = pd.factorize(d.reset_index(drop=True)["entidad"])[0]
T0 = residualizar(Q, tratamientos(d, Ez_banco, TRAMOS) * sw[:, None])
b_fwl, ee_fwl = ols_cluster(T0, residualizar(Q, d["pp_prestamos_spnf"].to_numpy(float) * sw), grupos, rango + 3)
ref_did = did_tramos(d, "pp_prestamos_spnf", ponderar=True)
print("Crédito (pp), coeficientes  FWL:", np.round(b_fwl, 4), "  Tabla 6.8:", np.round([v[0] for v in ref_did.values()], 4))
print("Crédito (pp), errores       FWL:", np.round(ee_fwl, 4), "  Tabla 6.8:", np.round([v[2] for v in ref_did.values()], 4))
""")

code(r"""
# 6.9.1 Placebo de fecha: solo meses previos al desarme; tratamiento ficticio en cada mes de jun-22 a jun-23
pre = d[d["fecha"] <= REF].reset_index(drop=True)
Qp, swp, rangop = proyector_fijos(pre)
gp = pd.factorize(pre["entidad"])[0]
filas = []
for falsa in pd.date_range("2022-06-30", "2023-06-30", freq="ME"):
    Tp = residualizar(Qp, tratamientos(pre, Ez_banco, {"post": (falsa + pd.offsets.MonthEnd(1), REF)}) * swp[:, None])
    for etiqueta, y in DEP_INF.items():
        b_, e_ = ols_cluster(Tp, residualizar(Qp, pre[y].to_numpy(float) * swp), gp, rangop + 1)
        filas.append({"fecha_falsa": f"{falsa:%Y-%m}", "dependiente": etiqueta, "coef": b_[0], "ee": e_[0],
                      "p": 2 * (1 - stats.norm.cdf(abs(b_[0] / e_[0])))})
placebo = pd.DataFrame(filas)
placebo.to_csv(RES / "h9_bancos_placebo_fecha.csv", index=False)
res_pl = placebo.assign(sig=placebo["p"] < 0.05).groupby("dependiente", sort=False).agg(
    sig=("sig", "sum"), cmin=("coef", "min"), cmax=("coef", "max"), pmin=("p", "min"))
T614 = pd.DataFrame({"Significativos (p < 0,05)": [f"{int(s)} de 13" for s in res_pl["sig"]],
                     "Coef. mínimo": [ar(v, 2) for v in res_pl["cmin"]], "Coef. máximo": [ar(v, 2) for v in res_pl["cmax"]],
                     "p mínimo": [pv(v) for v in res_pl["pmin"]]}, index=pd.Index(res_pl.index, name="Dependiente"))
tabla_latex(T614, "Tabla 6.14. Placebo de fecha: tratamiento ficticio en cada mes de jun-22 a jun-23", "t6_14_placebo_fecha",
            alinear="rrrr", nota="Solo datos de ene-22 a nov-23. Mismo diseño que la Tabla 6.8 (ponderado por activo, efectos "
                                  "fijos de banco y de mes, controles × mes); errores agrupados por banco.")
print(f"Placebos significativos al 5 %: {int((placebo['p'] < 0.05).sum())} de {len(placebo)}; al 10 %: {int((placebo['p'] < 0.10).sum())}")
anotar("H9 bancos", "Placebo de fecha: coeficientes significativos al 10 % (de 52)", int((placebo["p"] < 0.10).sum()), 0,
       "Apéndice, nota de la tabla de inferencia: 'ninguno de los 52'")

fig, ax = plt.subplots(figsize=(6.5, 2.8))
for (etiqueta, _), color in zip(DEP_INF.items(), [ROJO, INK, AZUL, VERDE]):
    x = placebo[placebo["dependiente"] == etiqueta]
    f = pd.to_datetime(x["fecha_falsa"]) + pd.offsets.MonthEnd(0)
    ax.fill_between(f, x["coef"] - 1.96 * x["ee"], x["coef"] + 1.96 * x["ee"], color=color, alpha=0.08, lw=0)
    ax.plot(f, x["coef"], color=color, lw=1.6, marker="o", ms=3, label=etiqueta)
ax.axhline(0, color=MUTED, lw=0.8)
ax.set_xlabel("fecha falsa de inicio del tratamiento"); ax.set_ylabel("coeficiente placebo")
ax.set_title("Figura 6.4. Placebo de fecha: ningún efecto antes del desarme", loc="left", fontsize=9, color=INK)
ax.xaxis.set_major_formatter(fmt_mes); limpiar(ax); ax.legend(frameon=False, fontsize=7, ncol=2, loc="upper left")
fig.tight_layout(); guardar(fig, "fig6_4_placebo_fecha"); plt.show()
""")

code(r"""
# 6.9.2 Permutación de la exposición entre bancos y 6.9.3 wild cluster bootstrap restringido
gen = np.random.default_rng(20261210)
N_PERM, N_BOOT = 999, 1999
x_full = d.reset_index(drop=True)
perms = [pd.Series(gen.permutation(Ez_banco.to_numpy()), index=Ez_banco.index) for _ in range(N_PERM)]
T_perm = [residualizar(Q, tratamientos(x_full, p_, TRAMOS) * sw[:, None]) for p_ in perms]
G = grupos.max() + 1
filas = []
for etiqueta, yname in DEP_INF.items():
    y = residualizar(Q, x_full[yname].to_numpy(float) * sw)
    b_, e_ = ols_cluster(T0, y, grupos, rango + 3)
    b_perm = np.array([np.linalg.lstsq(Tp, y, rcond=None)[0] for Tp in T_perm])     # N_PERM × 3
    for k, tramo in enumerate(TRAMOS):
        otros = [j for j in range(3) if j != k]                                       # nula impuesta: beta_k = 0
        ajuste0 = T0[:, otros] @ np.linalg.lstsq(T0[:, otros], y, rcond=None)[0]
        u0 = y - ajuste0
        v = gen.choice([-1.0, 1.0], size=(G, N_BOOT))
        bb, eeb = ols_cluster(T0, ajuste0[:, None] + u0[:, None] * v[grupos], grupos, rango + 3)
        t_obs = b_[k] / e_[k]
        filas.append({"dependiente": etiqueta, "tramo": tramo, "coef": b_[k], "ee_cluster": e_[k],
                      "p_cluster": 2 * (1 - stats.norm.cdf(abs(t_obs))),
                      "p_permutacion": (1 + (np.abs(b_perm[:, k]) >= abs(b_[k])).sum()) / (N_PERM + 1),
                      "p_wild": (np.abs(bb[k] / eeb[k]) >= abs(t_obs)).mean()})
inferencia = pd.DataFrame(filas)
inferencia.to_csv(RES / "h9_bancos_inferencia.csv", index=False)
T615 = sin_repetir(pd.DataFrame({
    "Dependiente": inferencia["dependiente"], "Tramo": inferencia["tramo"],
    "Coef.": [cel(c, p, 2) for c, p in zip(inferencia["coef"], inferencia["p_cluster"])],
    "p agrupado": [pv(v) for v in inferencia["p_cluster"]], "p permutación": [pv(v) for v in inferencia["p_permutacion"]],
    "p wild": [pv(v) for v in inferencia["p_wild"]]}).set_index("Dependiente"))
tabla_latex(T615, "Tabla 6.15. Tabla 2 del paper con tres formas de inferencia", "t6_15_inferencia", alinear="lrrrr",
            lineas_antes=tuple(list(DEP_INF)[1:]),
            nota="Ponderado por activo. p agrupado: error agrupado por banco, aproximación normal (el de la Tabla 6.8). "
                 "p permutación: 999 reasignaciones aleatorias de la exposición entre bancos. p wild: wild cluster bootstrap "
                 "restringido, Rademacher, 1.999 repeticiones. Estrellas con el p agrupado.")
# Conciliación celda a celda contra la tabla de inferencia del paper (se lee el .tex que \input-ea el paper)
import re as _re
tex_inf = (RAIZ / "proyecto_final_macro3" / "tablas" / "tabA_inferencia.tex").read_text(encoding="utf-8")
num_tex = lambda s: None if "<" in s else float(s.replace("$-$", "-").replace(",", ".").strip())
filas_tex, dep_tex = [], None
for linea in tex_inf.splitlines():
    m_ = _re.match(r"\\multicolumn\{5\}\{l\}\{\\emph\{(.+?)\}\}", linea.strip())
    if m_:
        dep_tex = m_.group(1).replace("$100\\cdot\\log$", "100·log")
    elif linea.strip().startswith("\\quad"):
        celdas = [c.strip() for c in linea.strip()[5:].rstrip("\\ ").split("&")]
        filas_tex.append([dep_tex, celdas[0]] + [num_tex(c) for c in celdas[1:]])
tex_df = pd.DataFrame(filas_tex, columns=["dependiente", "tramo", "coef", "p_cluster", "p_permutacion", "p_wild"])
tex_df["tramo"] = tex_df["tramo"].map(dict(zip(["dic-23 a jun-24", "jul-24 a jun-25", "jul-25 a ago-26"], TRAMOS)))
print("Filas leídas de la tabla del paper:", len(tex_df))
for (_, r_nb), (_, r_tx) in zip(inferencia.iterrows(), tex_df.iterrows()):
    assert r_nb["dependiente"] == r_tx["dependiente"] and r_nb["tramo"] == r_tx["tramo"], (r_nb["dependiente"], r_tx["dependiente"])
    for col, nom in [("coef", "coef."), ("p_cluster", "p agrupado"), ("p_permutacion", "p permutación"), ("p_wild", "p wild")]:
        anotar("H9 bancos", f"Inferencia: {r_nb['dependiente']}, {r_nb['tramo']}, {nom}", r_nb[col], r_tx[col],
               "Apéndice, tabla de inferencia" + (" ('<0,001')" if r_tx[col] is None else ""))
dif = (inferencia[["p_permutacion", "p_wild"]].sub(inferencia["p_cluster"], axis=0)).abs()
print(f"Máxima diferencia con el p agrupado: permutación {ar(dif['p_permutacion'].max(), 3)}, wild {ar(dif['p_wild'].max(), 3)}")
cambia = inferencia[((inferencia["p_cluster"] < 0.05) != (inferencia["p_wild"] < 0.05)) |
                    ((inferencia["p_cluster"] < 0.05) != (inferencia["p_permutacion"] < 0.05))]
print("Celdas que cambian de lado del 5 %:", "ninguna" if cambia.empty else cambia[["dependiente", "tramo"]].values.tolist())
""")

md(r"""
**Cómo leer la tabla y la figura.** En la Tabla 6.14, cada fila es una dependiente y resume 13 regresiones placebo,
una por fecha falsa: cuántas dan $p<0{,}05$ (con un test al 5 % se esperaría, por azar, alrededor de uno de cada
veinte) y entre qué valores se mueve el coeficiente. La Figura 6.4 muestra esos coeficientes, con su IC al 95 %, por
fecha falsa. En la Tabla 6.15, cada fila es un coeficiente de la Tabla 2 con tres $p$-valores: el agrupado del paper,
el de permutación y el del *wild bootstrap*. Si los tres cuentan la misma historia, los errores agrupados con 61
bancos no están engañando.
""")
analisis("H9B_INFERENCIA")

md(r"""
## 6.10 ¿Qué depósitos a la vista perdieron los bancos expuestos?

La sección 6.7 mostró que los bancos expuestos perdieron depósitos **a la vista** en pesos y del **sector público**,
no plazo fijo. El plan de cuentas permite abrir la vista privada en **cuentas corrientes** (sobre todo empresas),
**caja de ahorros** (sobre todo familias), **cuenta sueldo y previsional** y otras. Los datos salen de
`empirico/datos/bcra/descargar_depositos_detalle.py`, que baja cinco meses (nov-22, nov-23, jun-24, jun-25 y ago-26) y
no toca el panel versionado.

Como hay cinco meses y no la serie completa, se usa la **diferencia larga entre bancos**: el cambio de cada componente
desde noviembre de 2023, en puntos del activo real de noviembre de 2023, sobre la exposición estandarizada y los mismos
controles de noviembre de 2023,
$$\Delta y_b = \alpha + \beta\, E^z_b + Z_b'\theta + u_b ,$$
ponderado por activo y con errores HC1. La diferencia **nov-22 → nov-23** es el placebo: antes del desarme no debería
haber nada.
""")

code(r"""
det = pd.read_csv(RAIZ / "empirico" / "datos" / "bcra" / "depositos_detalle_entidades.csv", parse_dates=["fecha"], dtype={"entidad": str})
det = det[det["entidad"].isin(muestra_b.index)].copy()
IPC_M = pm["ipc_oficial"].dropna()
det["ipc"] = det["fecha"].map(IPC_M)
COMP = {"cc_priv": "cuentas corrientes privadas", "ca_priv": "caja de ahorros privada",
        "sueldo_priv": "cuenta sueldo y previsional", "otras_vista_priv": "otras a la vista privadas",
        "plazo_priv": "plazo fijo privado", "vista_pub": "vista sector público", "plazo_pub": "plazo sector público"}
VISTA = ["cc_priv", "ca_priv", "sueldo_priv", "otras_vista_priv"]
cob = det.groupby("fecha")["entidad"].nunique()
print("Bancos de la muestra con dato en cada mes:", ", ".join(f"{MESES[f.month - 1]}-{f:%y}: {n}" for f, n in cob.items()))

chk = det.merge(pb[["entidad", "fecha", "dep_vista_pesos_priv", "dep_plazo_pesos_priv"]], on=["entidad", "fecha"])
print("Chequeo de escala. Vista privada, detalle / panel =", ar(chk[VISTA].sum().sum() / chk["dep_vista_pesos_priv"].sum(), 4),
      "| plazo fijo privado, detalle / panel =", ar(chk["plazo_priv"].sum() / chk["dep_plazo_pesos_priv"].sum(), 4))

act_real = muestra_b["activo"] / IPC_M[REF]
for c in COMP:
    det[f"pp_{c}"] = 100 * (det[c] / det["ipc"]) / det["entidad"].map(act_real)
ancho = det.pivot(index="entidad", columns="fecha", values=[f"pp_{c}" for c in COMP])

ini_det = det[det["fecha"] == REF].set_index("entidad")
ini_det["tercil"] = muestra_b["tercil"]
comp_ini = ini_det.groupby("tercil", observed=True)[VISTA].sum()
T616 = 100 * comp_ini.div(comp_ini.sum(axis=1), axis=0)
T616.columns = [COMP[c] for c in VISTA]
T616.index = [f"Tercil {t}" for t in T616.index]; T616.index.name = "Exposición en nov-23"
tabla_latex(T616, "Tabla 6.16. Composición de la vista privada en pesos en nov-23, por tercil de exposición (%)",
            "t6_16_composicion_vista", dec=1, nota="Suma de los bancos de cada tercil; cada fila suma 100.")
""")

code(r"""
CTRL_X = ["log_activo", "capital", "depositos_activo", "credito_activo", "publico"]
VENTANAS = {"placebo nov-22→nov-23": ("2022-11-30", "2023-11-30"), "nov-23→jun-24": ("2023-11-30", "2024-06-30"),
            "nov-23→jun-25": ("2023-11-30", "2025-06-30"), "nov-23→ago-26": ("2023-11-30", "2026-08-31")}

def dif_larga(dy):
    z = pd.concat([dy.rename("dy"), Ez_banco.rename("Ez"), muestra_b[CTRL_X + ["activo"]]], axis=1).dropna()
    return sm.WLS(z["dy"], sm.add_constant(z[["Ez"] + CTRL_X]), weights=z["activo"]).fit(cov_type="HC1"), z

filas = []
for c, nombre in COMP.items():
    for ventana, (a, b) in VENTANAS.items():
        m, z = dif_larga(ancho[(f"pp_{c}", pd.Timestamp(b))] - ancho[(f"pp_{c}", pd.Timestamp(a))])
        filas.append({"componente": nombre, "ventana": ventana, "coef": m.params["Ez"], "ee": m.bse["Ez"],
                      "p": m.pvalues["Ez"], "n": int(m.nobs), "cambio_medio_pond": np.average(z["dy"], weights=z["activo"])})
vista = pd.DataFrame(filas)
vista.to_csv(RES / "h9_bancos_depositos_vista.csv", index=False)

sumas = {}
for nombre, pz in {"Vista privada (suma)": VISTA, "Sector público (vista + plazo)": ["vista_pub", "plazo_pub"]}.items():
    sumas[nombre] = {}
    for ventana, (a, b) in VENTANAS.items():
        m, _ = dif_larga(sum(ancho[(f"pp_{c}", pd.Timestamp(b))] - ancho[(f"pp_{c}", pd.Timestamp(a))] for c in pz))
        sumas[nombre][ventana] = (m.params["Ez"], m.pvalues["Ez"])

out = {}
for nombre in COMP.values():
    x = vista[vista["componente"] == nombre].set_index("ventana")
    out[nombre[0].upper() + nombre[1:]] = [f"{cel(x.loc[v, 'coef'], x.loc[v, 'p'], 2)} ({pv(x.loc[v, 'p'])})" for v in VENTANAS]
for nombre, s in sumas.items():
    out[nombre] = [f"{cel(s[v][0], s[v][1], 2)} ({pv(s[v][1])})" for v in VENTANAS]
T617 = pd.DataFrame(out, index=list(VENTANAS)).T
T617.index.name = "Componente (pp del activo nov-23)"
tabla_latex(T617, "Tabla 6.17. Cambio de cada tipo de depósito por un desvío más de exposición: diferencias largas entre bancos",
            "t6_17_depositos_vista", alinear="rrrr", lineas_antes=("Vista privada (suma)",),
            negrita=pd.DataFrame({c: [i == "Cuentas corrientes privadas" and c == "nov-23→ago-26" for i in T617.index] for c in T617.columns}, index=T617.index),
            nota="Coeficiente de la exposición estandarizada (p-valor HC1 entre paréntesis), ponderado por activo, con los "
                 "controles de nov-23. La primera columna es el placebo.")

x = vista[vista["ventana"] == "nov-23→ago-26"].set_index("componente")
fig, ax = plt.subplots(figsize=(6.5, 2.9))
orden = list(COMP.values())[::-1]
for i, nombre in enumerate(orden):
    r = x.loc[nombre]
    color = ROJO if nombre in [COMP[c] for c in VISTA] else AZUL
    ax.plot([r["coef"] - 1.96 * r["ee"], r["coef"] + 1.96 * r["ee"]], [i, i], color=color, lw=2)
    ax.plot(r["coef"], i, "o", color=color, ms=6, mec="white", mew=1.2)
ax.axvline(0, color=MUTED, lw=0.8)
ax.set_yticks(range(len(orden))); ax.set_yticklabels(orden, fontsize=8)
ax.set_xlabel("pp del activo de nov-23, por 1 desvío de exposición")
ax.set_title("Figura 6.5. Cambio nov-23 → ago-26 de cada depósito (IC 95 %, HC1)", loc="left", fontsize=9, color=INK)
limpiar(ax, ("top", "right", "left")); ax.tick_params(axis="y", length=0)
fig.tight_layout(); guardar(fig, "fig6_5_depositos_vista"); plt.show()
v_tot = sumas["Vista privada (suma)"]["nov-23→ago-26"][0]
print(f"Vista privada, nov-23→ago-26: {ar(v_tot, 2)} pp; de eso, cuentas corrientes: {ar(x.loc['cuentas corrientes privadas', 'coef'], 2)} pp")
""")

md(r"""
**Cómo leer las tablas y la figura.** La Tabla 6.16 dice cómo estaba compuesta la vista privada de cada tercil antes
del desarme. En la Tabla 6.17, cada celda es el $\hat\beta$ de una regresión entre bancos: cuántos puntos del activo
de noviembre de 2023 cambió ese depósito, desde noviembre de 2023 hasta el mes de la columna, en un banco con un desvío
más de exposición (con el $p$-valor entre paréntesis). La primera columna es el placebo; las dos últimas filas suman
componentes. En negrita, la celda clave. La figura muestra la última columna con su IC al 95 %: en rojo la vista
privada y en azul el resto.
""")
analisis("H9B_VISTA")
