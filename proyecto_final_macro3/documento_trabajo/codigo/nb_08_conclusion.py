# Sección 8: conclusión del documento de trabajo
md(r"""
# 8. Conclusión: qué obtuvimos, dónde estamos y qué falta

La pregunta del trabajo es si la deuda remunerada del BCRA desplazó al crédito privado. Si lo hizo, su desarme de
2023–2024 tendría que haber producido un *crowding in*: más crédito porque los bancos dejaron de tener un activo
remunerado sin riesgo. Esta sección junta en una tabla las cifras de todo el notebook que hablan de esa pregunta,
clasificadas según qué dicen sobre el *crowding in*, y cierra con la lectura de conjunto.
""")

code(r"""
fin_ = d9.index.max()
inf_ = pm["inflacion_mensual"].dropna()
r_m = pm["r_real_exante"].dropna()
its3 = its.query("especificacion == '(3)' and regresor == 'nivel_jul24'").iloc[0]
dp_ = descomp.iloc[1]                                                  # piso (feb-24) → fin
nf_ = descomp.iloc[2]                                                  # nov-23 → fin
xd = did[did["ponderacion"] == "activo"].set_index("dependiente")
c_, e_ = xd.loc["Crédito privado (pp)", "coef jul-24 a jun-25"], xd.loc["Crédito privado (pp)", "ee jul-24 a jun-25"]
lib_ = -xd.loc["Deuda pública total (pp)", "coef jul-24 a jun-25"]
p_cred = inferencia[inferencia["dependiente"] == "Crédito privado (pp)"][["p_cluster", "p_permutacion", "p_wild"]].min().min()
vv = vista[vista["ventana"] == "nov-23→ago-26"].set_index("componente")
tb = tdefl[(tdefl["deflactor"] == "Deflactor FBKF (INDEC)") & (tdefl["shock"] == "r_real_exante")]["efecto_%media"]
FAV, NEU, CON = "coherente con crowding in", "no distingue", "en contra (canal de cantidad)"
filas = [
    ("A. Serie agregada", "", "", ""),
    ("Salto del crédito real en jul-24, ITS (3)", f"{cel(its3['coef'], its3['p_nw'])} puntos log", FAV,
     "el quiebre coincide con el fin de los pases, no con el cambio de gobierno"),
    ("Efecto total de los dos quiebres a " + f"{MESES[fin_.month - 1]}-{fin_:%y}", f"{ar(ef['_e'].iloc[-1])} puntos log", FAV, "positivo y creciente desde jul-24"),
    ("Desvío contra los contrafactuales", f"{ar(desvios['sin tendencia']['desvio'].iloc[-1], 0)} a {ar(desvios['con tendencia']['desvio'].iloc[-1], 0)} puntos log",
     FAV, "el tamaño depende de qué se suponga sin desarme"),
    ("Inflación mensual: dic-23 → promedio de los últimos 12 meses", f"{ar(inf_.loc['2023-12-31'])} % → {ar(inf_.iloc[-12:].mean())} %", NEU,
     "la desinflación ocurre en los mismos meses que el desarme"),
    ("Remonetización: depósitos reales, feb-24 → ago-26", f"+{ar(dp_['remonetización (Δ log depósitos)'])} de +{ar(dp_['Δ log crédito real'])} puntos log",
     NEU, "explica de forma directa un cuarto de la suba del crédito"),
    ("Intermediación: crédito/depósitos nov-23 / feb-24 / ago-26",
     f"{ar(nf_['crédito/depósitos inicial (%)'])} / {ar(dp_['crédito/depósitos inicial (%)'])} / {ar(dp_['crédito/depósitos final (%)'])} %", NEU,
     "la caída a feb-24 es licuación; la suba posterior puede ser demanda o un efecto común"),
    ("Tasa real ex ante: ene-22–nov-23 → desde jul-24 (promedio)",
     f"{ar(r_m.loc['2022-01':'2023-11'].mean())} % → {ar(r_m.loc['2024-07':].mean())} %", "en contra (canal de precio)",
     "el crédito se recuperó con el costo real del crédito en alza"),
    ("B. Banco por banco", "", "", ""),
    ("Primera etapa: deuda pública total, jul-24 a jun-25", f"{ar(-lib_)} pp del activo", NEU, "el desarme sí liberó balance en los expuestos"),
    ("Crédito (pp), jul-24 a jun-25, y traspaso máximo (IC 95 %)", f"{ar(c_)} pp; ≤ {ar(100 * (c_ + 1.96 * e_) / lib_, 0)} % del balance liberado", CON,
     "los bancos liberados no prestaron más que el resto"),
    ("Depósitos (pp), jul-25 a ago-26", f"{ar(xd.loc['Depósitos (pp)', 'coef jul-25 a ago-26'])} pp", CON,
     "el fondeo se fue de los bancos liberados; el crédito siguió a los depósitos"),
    ("De la vista privada perdida, en cuentas corrientes", f"{ar(vv.loc['cuentas corrientes privadas', 'coef'], 2)} de {ar(sumas['Vista privada (suma)']['nov-23→ago-26'][0], 2)} pp",
     NEU, "se fueron cuentas operativas de empresas, no plazos fijos"),
    ("Inferencia: placebos significativos / p mínimo del crédito", f"{int((placebo['p'] < 0.05).sum())} de {len(placebo)} / {ar(p_cred, 2)}", CON,
     "el nulo no es un artefacto de los errores agrupados"),
    ("C. Mecanismo", "", "", ""),
    ("Tasa real → FBKF en cantidades (1 desvío)", f"{ar(tb.max())} % a {ar(tb.min())} % de la media", "canal de precio identificado",
     "una tasa real más alta deprime la inversión"),
]
T81 = pd.DataFrame(filas, columns=["Evidencia", "Cifra", "Qué dice", "Por qué"]).set_index("Evidencia")
tabla_latex(T81, "Tabla 8.1. La evidencia sobre el crowding in, en una tabla", "t8_1_evidencia", alinear="lll",
            lineas_antes=("B. Banco por banco", "C. Mecanismo"),
            nota="Todas las cifras se calculan en este notebook (secciones 1 a 6) y se actualizan si se reconstruyen los paneles.")
""")

md(r"""
**Cómo leer la tabla.** Cada fila es una pieza de evidencia del notebook, con su cifra, una clasificación según lo que
dice sobre el *crowding in* y el motivo en pocas palabras. "No distingue" quiere decir que la cifra es igual de
compatible con un *crowding in* que con la desinflación y la remonetización. El bloque A es la serie agregada, el B el
diseño por banco y el C el mecanismo de precios.
""")
analisis("CONCLUSION_FINAL")
