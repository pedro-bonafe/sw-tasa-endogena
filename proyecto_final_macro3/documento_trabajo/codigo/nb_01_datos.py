# Sección 1: datos
md(r"""
# 1. Datos

## 1.1 Acceso a los datos

Todo el trabajo usa **cuatro paneles** armados con código propio a partir de fuentes públicas. Los tres agregados
(diario, mensual y trimestral) cubren enero de 1996 a septiembre de 2026; el de bancos, enero de 2021 a agosto de 2026.
Están versionados en el repositorio, en `empirico/datos/paneles/`, y son **la base exacta** de todos los resultados:
volver a descargar puede cambiar algún número, porque las fuentes revisan datos preliminares.

**Dónde está cada cosa.**

| Archivo | Qué es | Lo genera |
|---|---|---|
| `empirico/datos/paneles/panel_diario.csv` | 74 series diarias, 1996–2026 (eslabón 1) | `empirico/datos/paneles/armonizar_datos.py` |
| `empirico/datos/paneles/panel_mensual.csv` | las mismas series en frecuencia mensual (Fig. 1, desarme agregado) | ídem |
| `empirico/datos/paneles/panel_trimestral.csv` | ídem trimestral (eslabón 2) | ídem |
| `empirico/datos/paneles/panel_bancos_mensual.csv` | balance mensual de 81 entidades, 2021–2026 (diseño por banco) | `empirico/datos/bcra/descargar_balances_entidades.py` |
| `empirico/datos/paneles/diccionario_variables_panel.csv` | cómo se construye cada variable derivada | — |
| `empirico/datos/*/metodologia_*.md` | metodología de descarga, limpieza y armonización | — |

**Fuentes y cómo se descargan** (el detalle está en la Tabla 1.1):

- **BCRA, API de Estadísticas Monetarias v4.0** (`https://api.bcra.gob.ar/estadisticas/v4.0/monetarias`): deuda
  remunerada (LEBAC/NOBAC, LELIQ/NOTALIQ, pases), BADLAR, tasa de pases, préstamos al sector privado, inflación, REM,
  tipo de cambio. Script: `empirico/datos/bcra/descargar_series_bcra.py`.
- **BCRA, archivos Excel**: tipo de cambio real multilateral (`.../PublicacionesEstadisticas/ITCRMSerie.xlsx`) y
  precios de materias primas (`.../IPMPSerie.xlsx`).
- **INDEC y DEIE Mendoza vía la API de Series de Tiempo** (`https://apis.datos.gob.ar/series/api/series`): FBKF y su
  deflactor, EMAE, población, IPC de Mendoza. Script: `empirico/datos/externas/descargar_fuentes_externas.py`.
- **FRED** (`https://api.stlouisfed.org/fred/series/observations`, series `DFF` y `VIXCLS`): tasa de fondos federales
  y VIX. Requiere la variable de entorno `FRED_API_KEY`.
- **Ámbito Financiero, series históricas** (`https://mercados.ambito.com/...`): riesgo país (EMBI) y dólar informal y
  CCL. Es una fuente periodística, sin documentación oficial.
- **BCRA, Información de Entidades Financieras** (datos abiertos, un `.7z` mensual por todas las entidades): balance
  de saldos por cuenta y balance resumido de cada banco. Requiere 7-Zip.

Para reconstruir todo desde cero, el orden es el del `README.md` de la raíz (descarga → `armonizar_datos.py` →
`validar_datos.py`, que corre 255 chequeos de consistencia). En este notebook no se descarga nada: se leen los paneles.
""")

code(r"""
pd_ = pd.read_csv(PANELES / "panel_diario.csv", parse_dates=["fecha"], index_col="fecha")
pm = pd.read_csv(PANELES / "panel_mensual.csv", parse_dates=["fecha"], index_col="fecha")
pt = pd.read_csv(PANELES / "panel_trimestral.csv", parse_dates=["fecha"], index_col="fecha")
pb = pd.read_csv(PANELES / "panel_bancos_mensual.csv", parse_dates=["fecha"],
                 dtype={"entidad": str, "fecha_balance": str})

resumen = pd.DataFrame({
    "Frecuencia": ["diaria", "mensual", "trimestral", "mensual, por banco"],
    "Desde": [f"{x.index.min():%m/%Y}" for x in (pd_, pm, pt)] + [f"{pb['fecha'].min():%m/%Y}"],
    "Hasta": [f"{x.index.max():%m/%Y}" for x in (pd_, pm, pt)] + [f"{pb['fecha'].max():%m/%Y}"],
    "Filas": [len(pd_), len(pm), len(pt), len(pb)],
    "Columnas": [pd_.shape[1], pm.shape[1], pt.shape[1], pb.shape[1]],
}, index=pd.Index(["panel_diario", "panel_mensual", "panel_trimestral", "panel_bancos_mensual"], name="Panel"))
tabla_latex(resumen, "Tabla 1.0. Los cuatro paneles de datos", "t1_0_paneles", dec=0,
            nota=f"El panel de bancos tiene {pb['entidad'].nunique()} entidades. Las filas del panel diario incluyen "
                 "fines de semana y feriados: las series de mercado (tasas, EMBI) solo tienen dato en días hábiles.")
""")

md(r"""
**Cómo leer la tabla.** Cada fila es un archivo. *Desde* y *Hasta* son la primera y la última fecha del índice (no de
cada serie: cada variable tiene su propia cobertura, que se ve en la tabla siguiente). Los tres paneles agregados
tienen las mismas variables en distinta frecuencia; el mensual y el trimestral agregan, además, la variación del stock
de deuda remunerada (`delta_ell_bcra_ars`).
""")

md(r"""
## 1.2 Las variables que usa este trabajo

De las 74 columnas de los paneles, el trabajo usa una veintena. La tabla muestra, para cada una, de dónde sale, desde
cuándo y hasta cuándo tiene datos en el panel mensual, y qué parte del trabajo la usa. Las versiones "reales per
cápita" se obtienen dividiendo la serie nominal por la población interpolada y por un índice de precios con base
diciembre de 2016 = 100 (`diccionario_variables_panel.csv`).
""")

code(r"""
VARIABLES = [
    ("ell_t_bcra", "Deuda remunerada del BCRA (LEBAC/NOBAC + LELIQ/NOTALIQ + pases netos), millones de $", "BCRA API", "Fig. 1, eslabones 1 y 2"),
    ("ell_t_bcra_real_ipc_empalmado", "ídem, real per cápita (IPC empalmado)", "construida", "eslabones 1 y 2"),
    ("prestamos_sector_privado", "Préstamos al sector privado no financiero en pesos, millones de $", "BCRA API", "Fig. 1"),
    ("prestamos_sector_privado_real_ipc_empalmado", "ídem, real per cápita (IPC empalmado)", "construida", "eslabón 2, desarme agregado"),
    ("badlar_bancos_privados_tna", "BADLAR bancos privados, TNA %", "BCRA API", "eslabones 1 y 2"),
    ("tasa_pases_pasivos_1d", "Tasa de pases pasivos a 1 día, TNA %", "BCRA API", "eslabón 1"),
    ("riesgo_pais_embi", "Riesgo país (EMBI Argentina), puntos básicos", "Ámbito", "eslabón 1"),
    ("rem_ipc_mediana_12m", "Inflación esperada a 12 meses, mediana del REM, %", "BCRA API", "tasa real ex ante"),
    ("inflacion_mensual", "Inflación mensual (IPC), %", "BCRA API / INDEC", "desarme agregado"),
    ("fbkf_trimestral_real_deflactor_indec", "FBKF real per cápita, deflactor implícito de la FBKF", "INDEC", "eslabón 2"),
    ("fbkf_trimestral_real_ipc_empalmado", "FBKF real per cápita, deflactada por IPC empalmado", "construida", "eslabón 2"),
    ("emae_desestacionalizado", "EMAE desestacionalizado", "INDEC", "controles"),
    ("itcrm", "Tipo de cambio real multilateral", "BCRA Excel", "controles"),
    ("fed_funds_rate", "Tasa de fondos federales, %", "FRED", "controles"),
    ("vix", "VIX", "FRED", "confusor"),
    ("ipmp_general", "Índice de precios de materias primas (términos de intercambio)", "BCRA Excel", "controles"),
    ("dolar_informal", "Dólar informal, $ por US$", "Ámbito", "brecha cambiaria"),
    ("tipo_cambio_mayorista_referencia", "Tipo de cambio mayorista (Com. A 3500)", "BCRA API", "brecha cambiaria"),
    ("poblacion_interpolada", "Población, interpolada", "INDEC", "per cápita"),
    ("regimen", "Régimen cambiario (categórica)", "construida", "sub-muestras"),
]
filas = []
for v, desc, fuente, uso in VARIABLES:
    s = pm[v]
    ok = s.dropna()
    filas.append({"Variable": v, "Descripción": desc, "Fuente": fuente,
                  "Desde": f"{ok.index.min():%m/%Y}", "Hasta": f"{ok.index.max():%m/%Y}", "Uso": uso})
dic = pd.DataFrame(filas).set_index("Variable")
tabla_latex(dic, "Tabla 1.1. Variables usadas, fuente y cobertura en el panel mensual", "t1_1_variables",
            alinear="llllll",
            nota="'construida': calculada en armonizar_datos.py a partir de las series de origen. La FBKF termina en "
                 "2024 porque INDEC dejó de publicar la serie trimestral clásica; el REM tiene un hueco entre "
                 "septiembre de 2012 y mayo de 2016 (ver 1.4).")
""")

md(r"""
**Cómo leer la tabla.** *Desde/Hasta* es el primer y el último mes con dato en el panel mensual. Las coberturas
desiguales definen las muestras de cada ejercicio: el eslabón 2 no puede ir más allá de 2024 con la FBKF, y la tasa
pases pasivos deja de existir en julio de 2024, cuando el BCRA eliminó ese instrumento.
""")

md(r"""
## 1.3 Regímenes cambiarios

La columna `regimen` clasifica cada observación en seis regímenes. Se usa para **partir la muestra**: una relación que
aparece en la muestra completa pero desaparece dentro de cada régimen suele ser una diferencia de nivel entre
regímenes, no una relación de comportamiento. Esa lección (sección 3) organiza todo el trabajo. Se excluye la
convertibilidad, cuando los pasivos remunerados del BCRA casi no existían como instrumento de política.

Los dos grupos que se comparan en todas las estimaciones son:

- **Grupo A, 2002–2019:** posdefault, primer cepo y liberación cambiaria (tasas de mercado, al menos en parte).
- **Grupo B, 2019–2026:** segundo cepo y bandas (tasa administrada, represión financiera).
""")

code(r"""
reg = (pm["regimen"].to_frame("r").assign(g=lambda x: (x["r"] != x["r"].shift()).cumsum())
       .reset_index().groupby("g").agg(r=("r", "first"), ini=("fecha", "min"), fin=("fecha", "max"), n=("fecha", "size")))
reg_tab = pd.DataFrame({"Desde": reg["ini"].dt.strftime("%m/%Y").values, "Hasta": reg["fin"].dt.strftime("%m/%Y").values,
                        "Meses": reg["n"].values,
                        "Grupo": ["excluido" if r == "convertibilidad" else ("A (2002–2019)" if r in ("post_default", "cepo_i", "flotacion") else "B (2019–2026)")
                                  for r in reg["r"]]},
                       index=pd.Index([NOMBRES_REG[r] for r in reg["r"]], name="Régimen"))
tabla_latex(reg_tab, "Tabla 1.2. Regímenes cambiarios en el panel mensual", "t1_2_regimenes", dec=0, alinear="rrrl",
            nota="Fechas de corte en armonizar_datos.py: salida de la convertibilidad (ene-2002), primer cepo "
                 "(nov-2011), liberación cambiaria (17-dic-2015), segundo cepo (2-sep-2019) y bandas (11-abr-2025).")
""")

md(r"""
## 1.4 Variables construidas

**Deuda remunerada del BCRA.** Es la suma de los tres instrumentos que existieron en cada momento; un instrumento que
todavía no existía cuenta como stock cero:
$$\ell_t = \text{LEBAC/NOBAC}_t + \text{LELIQ/NOTALIQ}_t + \text{Pases netos}_t .$$

**Variables reales per cápita.** Para una serie nominal $X_t$, con $N_t$ la población y $P_t$ un índice de precios
(base diciembre de 2016 = 100),
$$x_t = \frac{X_t}{N_t \, (P_t/100)} .$$
Como el IPC oficial de 2007–2015 está cuestionado, el índice principal es el **IPC empalmado**: se encadena la inflación
mensual oficial, pero en 2007–2015 se reemplaza por la del IPC de Mendoza. Los resultados se repiten con el IPC oficial
y con el CER.

**Tasa real *ex ante*.** La BADLAR es una tasa nominal anual de depósitos a 30 días. Se la lleva a tasa efectiva anual
capitalizando a 30 días, y se la deflacta por la inflación esperada a 12 meses del REM:
$$r^{\,ex\,ante}_t = \frac{1+\text{TEA}^{BADLAR}_t}{1+\pi^{e}_{t,12m}} - 1, \qquad
\text{TEA}_t = \Big(1+\text{TNA}_t\,\tfrac{30}{365}\Big)^{365/30} - 1 .$$
Se calcula por mes y se promedia por trimestre **solo si los tres meses tienen dato**.

**Brecha cambiaria.** $\text{brecha}_t = \text{dólar informal}_t / \text{tipo de cambio oficial}_t - 1$.

El bloque siguiente verifica que $\ell_t$ sea exactamente la suma de sus componentes, construye la tasa real *ex ante*
y cuenta cuántos meses tienen REM en cada año.
""")

code(r"""
comp = pm[["lebac_nobac_otras_letras_ars", "leliq_notaliq", "pases_posicion_neta"]].fillna(0).sum(axis=1)
dif = (pm["ell_t_bcra"] - comp).abs().max()
print(f"Máxima diferencia entre ell_t_bcra y la suma de componentes: {dif:.6f} millones de $")

tea = (1 + pm["badlar_bancos_privados_tna"] / 100 * 30 / 365) ** (365 / 30) - 1
pm["r_real_exante"] = ((1 + tea) / (1 + pm["rem_ipc_mediana_12m"] / 100) - 1) * 100
g = pm["r_real_exante"].resample("QE")
pt["r_real_exante"] = g.mean().where(g.count() == 3).reindex(pt.index)

rem = pm["rem_ipc_mediana_12m"].notna().groupby(pm.index.year).sum().loc[2004:]
rem_tab = pd.DataFrame([rem.values], columns=[str(a) for a in rem.index], index=pd.Index(["Meses con REM"], name="Año"))
tabla_latex(rem_tab.iloc[:, :12], "Tabla 1.3a. Meses con expectativas del REM por año, 2004–2015", "t1_3a_rem", dec=0)
tabla_latex(rem_tab.iloc[:, 12:], "Tabla 1.3b. Meses con expectativas del REM por año, 2016–2026", "t1_3b_rem", dec=0)
r = pt["r_real_exante"]
print(f"Tasa real ex ante trimestral: {r.notna().sum()} trimestres; mínimo {ar(r.min())} %, máximo {ar(r.max())} %, "
      f"desvío estándar {ar(r.std())} pp")
anotar("Datos", "Desvío estándar de la tasa real ex ante (pp)", r[pt['regimen'] != 'convertibilidad'].std(), 8.0,
       "§5.2: 'un desvío estándar más de tasa real, unos 8 puntos porcentuales'")
""")

md(r"""
**Cómo leer las tablas.** Cada celda es la cantidad de meses del año con dato de inflación esperada. Un año completo
tiene 12.

**Qué muestran.** El REM tiene un **hueco de septiembre de 2012 a mayo de 2016**: 2013, 2014 y 2015 tienen cero meses.
En ese tramo no existe la tasa real *ex ante* y **no se rellena** con la inflación observada, porque eso sería otra
variable (una tasa real *ex post* o con expectativas adaptativas). La consecuencia práctica es que la sub-muestra
2002–2019 del eslabón 2 pierde casi todo el primer cepo y el comienzo de la liberación cambiaria. La diferencia entre
`ell_t_bcra` y la suma de componentes es cero: la variable está bien construida.
""")

code(r"""
def bloques(regimen):
    b = (regimen.to_frame("r").assign(g=lambda x: (x["r"] != x["r"].shift()).cumsum())
         .reset_index().groupby("g").agg(r=("r", "first"), ini=("fecha", "min"), fin=("fecha", "max")))
    return b[b["r"] != "convertibilidad"]

serie = pm.loc["2004":, "r_real_exante"]
fig, ax = plt.subplots(figsize=(6.5, 3.0))
for i, b in enumerate(bloques(pm.loc["2004":, "regimen"]).itertuples()):
    if i % 2 == 1:
        ax.axvspan(b.ini, b.fin, color=SOMBRA, zorder=0, lw=0)
    ax.text(b.ini + (b.fin - b.ini) / 2, 36, NOMBRES_REG[b.r], ha="center", va="top", fontsize=7.5, color=MUTED)
ax.axvspan(pd.Timestamp("2012-09-01"), pd.Timestamp("2016-05-31"), facecolor="none", edgecolor=GRID, hatch="////", lw=0, zorder=0)
ax.text(pd.Timestamp("2014-07-15"), -14, "sin dato\nde REM", ha="center", fontsize=7.5, color=MUTED)
ax.axhline(0, color=MUTED, lw=0.8)
ax.plot(serie.index, serie, color=ROJO, lw=1.4)
ax.set_ylabel("% anual"); ax.set_ylim(-22, 38)
ax.set_title("Figura 1.1. Tasa real ex ante: BADLAR (TEA) deflactada por expectativas REM a 12 meses",
             loc="left", fontsize=9.5, color=INK)
limpiar(ax)
ax.xaxis.set_major_locator(mdates.YearLocator(2)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
fig.tight_layout(); guardar(fig, "fig1_1_tasa_real_exante"); plt.show()
""")

md(r"""
**Cómo leer el gráfico.** La línea roja es la tasa real *ex ante* mensual, en % anual. Por encima de cero, la BADLAR
le gana a la inflación esperada; por debajo, el ahorrista espera perder poder de compra. Las franjas grises alternan
regímenes cambiarios y el rayado marca el hueco del REM.
""")
analisis("DATOS_TASA_REAL")

md(r"""
## 1.5 Figura 1 del paper: deuda remunerada y crédito privado, 2004–2026

Es la figura de motivación. El panel (a) mide la deuda remunerada del BCRA **en relación con el crédito privado**,
ambos en pesos corrientes, de modo que el cociente no depende del deflactor. El panel (b) muestra el crédito privado
real per cápita como índice (primer trimestre de 2004 = 100). Las dos series son promedios trimestrales de datos
mensuales. Este bloque reproduce `proyecto_final_macro3/codigo/fig1_motivacion.py`.
""")

code(r"""
d1 = pd.DataFrame({"ratio": (pm["ell_t_bcra"] / pm["prestamos_sector_privado"] * 100).clip(lower=0),
                   "cred": pm["prestamos_sector_privado_real_ipc_empalmado"]}).loc["2004":"2026-06"].resample("QE").mean()
d1["cred"] = d1["cred"] / d1["cred"].iloc[0] * 100
REGIMENES_FIG = [("Post-default", "2004-01-01", "2011-11-01"), ("Cepo I", "2011-11-01", "2015-12-17"),
                 ("Liberación", "2015-12-17", "2019-09-02"), ("Cepo II", "2019-09-02", "2025-04-11"),
                 ("Bandas", "2025-04-11", "2026-06-30")]
fig, axes = plt.subplots(2, 1, figsize=(6.5, 4.6), sharex=True)
for ax, (col, color, titulo, ylab) in zip(axes, [
        ("ratio", ROJO, "(a) Deuda remunerada del BCRA, % del crédito al sector privado", "%"),
        ("cred", "#22304F", "(b) Crédito al sector privado real per cápita (2004-T1 = 100)", "índice")]):
    for i, (nombre, a, b) in enumerate(REGIMENES_FIG):
        if i % 2 == 1:
            ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color=SOMBRA, zorder=0, lw=0)
    ax.plot(d1.index, d1[col], color=color, lw=1.8, zorder=3)
    ax.set_title(titulo, loc="left", fontsize=9.5, color=INK); ax.set_ylabel(ylab); ax.set_ylim(bottom=0)
    limpiar(ax)
for nombre, a, b in REGIMENES_FIG:
    mid = pd.Timestamp(a) + (pd.Timestamp(b) - pd.Timestamp(a)) / 2
    axes[0].text(mid, axes[0].get_ylim()[1] * 0.97, nombre, ha="center", va="top", fontsize=7.5, color=MUTED)
axes[1].xaxis.set_major_locator(mdates.YearLocator(2)); axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
fig.tight_layout(); guardar(fig, "fig1_motivacion"); plt.show()

pico = d1["ratio"].idxmax()
anios = d1["ratio"].groupby(d1.index.year).mean()
cr = d1["cred"]
tab = pd.DataFrame({
    "Valor": [d1.loc[:"2019", "ratio"].min(), d1.loc[:"2019", "ratio"].max(), d1["ratio"].max(),
              d1.loc["2024-10":"2026-06", "ratio"].mean(), cr.loc[:"2019"].max(), cr.loc["2023-10":"2023-12"].mean(),
              cr.iloc[-1]],
    "Cuándo": ["2004–2019", "2004–2019", f"{pico.year}-T{pico.quarter}", "desde 2024-T4",
               f"{cr.loc[:'2019'].idxmax().year}-T{cr.loc[:'2019'].idxmax().quarter}", "2023-T4",
               f"{cr.index[-1].year}-T{cr.index[-1].quarter}"]},
    index=pd.Index(["Ratio deuda/crédito: mínimo", "Ratio deuda/crédito: máximo", "Ratio deuda/crédito: pico",
                    "Ratio deuda/crédito: promedio", "Crédito real per cápita: máximo", "Crédito real per cápita",
                    "Crédito real per cápita: último"], name="Indicador"))
tabla_latex(tab, "Tabla 1.4. Los números de la Figura 1", "t1_4_fig1", dec=1, alinear="rl",
            nota="Ratio en %; crédito como índice 2004-T1 = 100. Promedios trimestrales.")
anotar("Datos", "Pico del ratio deuda remunerada / crédito privado (%)", d1["ratio"].max(), 140, "§1: 'cerca de 140% en 2023'")
anotar("Datos", "Crédito real 2023-T4 / máximo 2018 (%)", 100 * cr.loc["2023-10":"2023-12"].mean() / cr.loc[:"2019"].max(),
       42, "§1: 'menos de la mitad (42%) de su máximo de 2018'")
""")

md(r"""
**Cómo leer la figura.** En el panel (a), un valor de 100 % significa que el stock de LELIQ, LEBAC y pases era igual al
stock de préstamos de los bancos al sector privado: por cada peso prestado a empresas y familias, el sistema tenía otro
peso colocado en el BCRA. En el panel (b), un valor de 50 significa que el crédito real por habitante era la mitad que
a comienzos de 2004. Las franjas grises alternan regímenes; los nombres están arriba del panel (a).
""")
analisis("DATOS_FIG1")
