# Sección 7: conciliación con el paper y síntesis
md(r"""
# 7. Conciliación y síntesis

## 7.1 Los números del notebook contra los del paper

A lo largo del notebook, cada cifra que el paper menciona en el texto o en una tabla se fue anotando junto con el valor
que figura en el paper. La tabla las compara. El criterio de "coincide" es que la diferencia sea menor que media unidad
del último dígito con que el paper reporta la cifra (por ejemplo, ±0,05 si el paper dice "4,6"); "≈" es una diferencia
de hasta 10 %, típicamente porque el paper redondea ("cerca de 140", "0,19"); "difiere" es todo lo demás. Las filas
sin valor del paper son cifras que el paper describe solo cualitativamente.
""")

code(r"""
def decimales(x):
    s = f"{x}"
    return len(s.split(".")[1]) if "." in s else 0

def estado(nb, pa):
    if pa is None or (isinstance(pa, float) and np.isnan(pa)):
        return "cualitativa"
    tol = 0.5 * 10 ** (-decimales(pa))
    if abs(nb - pa) <= tol + 1e-12:
        return "coincide"
    if abs(nb - pa) <= 0.10 * max(abs(pa), 1e-9):
        return "≈"
    return "difiere"

conc = pd.DataFrame(CIFRAS)
conc["estado"] = [estado(a, b) for a, b in zip(conc["notebook"], conc["paper"])]
conc.to_csv(RES / "conciliacion_paper.csv", index=False)
def fmt_v(x):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    ax_ = abs(x)
    return ar(x, 3 if ax_ < 1 else (2 if ax_ < 10 else 1))
T71 = pd.DataFrame({"Sección": conc["seccion"].values, "Notebook": [fmt_v(x) for x in conc["notebook"]],
                    "Paper": [fmt_v(x) if x is not None else "–" for x in conc["paper"]], "Estado": conc["estado"].values,
                    "Dónde": conc["fuente_paper"].values}, index=pd.Index(conc["cifra"].values, name="Cifra"))
tabla_latex(T71, "Tabla 7.1. Conciliación de cifras: notebook contra paper", "t7_1_conciliacion", alinear="lrrll",
            negrita=pd.DataFrame({c: [c == "Estado" and e == "difiere" for e in conc["estado"]] for c in T71.columns}, index=T71.index))
print(conc["estado"].value_counts().to_string())
""")

md(r"""
**Cómo leer la tabla.** Cada fila es una cifra: el valor calculado acá, el que dice el paper, el resultado de la
comparación y dónde aparece en el paper. Las filas en negrita merecen revisión.
""")
analisis("CONCILIACION")

md(r"""
## 7.2 Los resultados de este notebook contra los CSV de `empirico/`

Las tablas del paper se generan (`codigo/tablas_paper.py`) desde los CSV que escriben los notebooks de
`empirico/H2` y `empirico/H9`. Este notebook reescribió esos mismos cálculos de forma independiente y guardó sus propios
CSV en `documento_trabajo/resultados/`. El bloque compara, para cada tabla, el máximo desvío absoluto entre las dos
versiones de los coeficientes. La fila con asterisco es un análisis que el paper todavía no cita (sección 6.10), pero
también se verifica contra `empirico/`.
""")

code(r"""
MAPA_M = {"Post-default+Cepo I+Flotación": "2006–2019", "Cepo II+Bandas": "2019–2024"}
def comparar(nombre, nuestro, suyo, claves, valor):
    m = nuestro.merge(suyo, on=claves, suffixes=("_nb", "_emp"))
    dif = (m[f"{valor}_nb"] - m[f"{valor}_emp"]).abs()
    return {"Tabla": nombre, "Celdas comparadas": len(m), "Máx. |diferencia|": dif.max() if len(m) else np.nan,
            "Unidad": valor}

filas = []
suyo = pd.read_csv(RES_PAPER["H2"] / "h2_fbkf_deflactores.csv").replace({"muestra": MAPA_M})
filas.append(comparar("H2: FBKF con cuatro deflactores (Tabla 1 y A4)", tdefl, suyo, ["deflactor", "shock", "muestra"], "efecto_%media"))
suyo = pd.read_csv(RES_PAPER["H2"] / "h2_proyecciones_locales.csv").replace({"muestra": MAPA_M})
filas.append(comparar("H2: proyecciones locales (figura de respuestas por horizonte)", lp, suyo, ["dependiente", "shock", "shock_def", "muestra", "h"], "efecto_%media"))
suyo = pd.read_csv(RES_PAPER["H2"] / "h2_credito_dos_shocks.csv").replace({"muestra": {"Post-default+Cepo I+Flotación": "2006–2019", "Cepo II+Bandas": "2019–2026"},
                                                                         "ventana": {"hasta 2024-Q4": "hasta 2024-T4", "hasta 2026-Q2": "hasta 2026-T2"},
                                                                         "especificacion": {"(c') + VIX + Fed funds": "(c') + VIX + Fed"}})
filas.append(comparar("H2: crédito como dependiente (tabla de deflactores, panel B)", tcred, suyo, ["shock", "especificacion", "muestra", "ventana"], "efecto_%media"))
suyo = pd.read_csv(RES_PAPER["H9"] / "h9_its_quiebres.csv")
suyo["especificacion"] = suyo["especificacion"].str[:3]
filas.append(comparar("H9: series de tiempo interrumpidas (tabla del apéndice)", its, suyo, ["especificacion", "regresor"], "coef"))
suyo = pd.read_csv(RES_PAPER["H9"] / "h9_bancos_estudio_eventos.csv")
filas.append(comparar("H9: estudio de eventos por banco (figura del apéndice)", es_con[["mes", "beta"]], suyo[["mes", "beta"]], ["mes"], "beta"))
suyo = pd.read_csv(RES_PAPER["H9"] / "h9_bancos_did_tramos.csv")
MAPA_DID = {"deuda BCRA (pp del activo nov-23)": "Deuda del BCRA (pp)", "títulos del Tesoro (pp del activo nov-23)": "Títulos del Tesoro (pp)",
            "deuda pública total (pp del activo nov-23)": "Deuda pública total (pp)", "crédito privado (pp del activo nov-23)": "Crédito privado (pp)",
            "depósitos (pp del activo nov-23)": "Depósitos (pp)", "log crédito privado real": "Crédito privado real (100·log)",
            "log crédito a empresas": "  a empresas (100·log)", "log crédito a familias": "  a familias (100·log)"}
largo = []
for _, r in suyo.iterrows():
    for t_viejo, t_nuevo in zip(["dic-23..jun-24", "jul-24..jun-25", "jul-25..fin"], TRAMOS):
        largo.append({"dependiente": MAPA_DID[r["dependiente"]], "ponderacion": r["ponderación"], "tramo": t_nuevo, "coef": r[f"_coef {t_viejo}"]})
suyo_l = pd.DataFrame(largo)
nuestro_l = did.melt(id_vars=["dependiente", "ponderacion"], value_vars=[f"coef {t}" for t in TRAMOS], var_name="tramo", value_name="coef")
nuestro_l["tramo"] = nuestro_l["tramo"].str[5:]
filas.append(comparar("H9: DiD por tramo (Tabla 2)", nuestro_l, suyo_l, ["dependiente", "ponderacion", "tramo"], "coef"))
# Análisis agregados después del paper (no están en el texto del paper; se comparan con los CSV de empirico/)
MAPA_ESP = {"(a') + crédito privado rezagado": "(a') + crédito rezagado", "(c') + VIX + Fed funds": "(c') + VIX + Fed"}
suyo = pd.read_csv(RES_PAPER["H2"] / "h2_tasa_activa.csv").replace({"muestra": MAPA_M, "especificacion": MAPA_ESP})
filas.append(comparar("H2: tasa activa, 72 regresiones (§4.8)", tasa_activa, suyo, ["tasa", "especificacion", "muestra"], "efecto_%media"))
suyo = pd.read_csv(RES_PAPER["H2"] / "h2_tasa_activa_lp.csv").replace({"muestra": MAPA_M})
filas.append(comparar("H2: tasa activa, proyecciones locales (§4.8)", lp_ta, suyo, ["tasa", "muestra"], "efecto medio h=0..8"))
suyo = pd.read_csv(RES_PAPER["H9"] / "h9_descomposicion_credito.csv")
filas.append(comparar("H9: descomposición del crédito (§5.4, figura del apéndice)", descomp, suyo, ["ventana"], "Δ log crédito real"))
filas.append(comparar("H9: descomposición, intermediación (§5.4)", descomp, suyo, ["ventana"], "intermediación (Δ log crédito/depósitos)"))
MAPA_INF = {"crédito privado (pp del activo nov-23)": "Crédito privado (pp)", "100·log crédito privado real": "Crédito privado real (100·log)",
            "depósitos (pp)": "Depósitos (pp)", "deuda pública total (pp)": "Deuda pública total (pp)"}
MAPA_TR = dict(zip(["dic-23..jun-24", "jul-24..jun-25", "jul-25..fin"], TRAMOS))
suyo = pd.read_csv(RES_PAPER["H9"] / "h9_bancos_placebo_fecha.csv").replace({"dependiente": MAPA_INF})
filas.append(comparar("H9: placebo de fecha (§6.9)", placebo, suyo, ["fecha_falsa", "dependiente"], "coef"))
suyo = pd.read_csv(RES_PAPER["H9"] / "h9_bancos_inferencia.csv").replace({"dependiente": MAPA_INF, "tramo": MAPA_TR})
for v in ["p_permutacion", "p_wild"]:
    filas.append(comparar(f"H9: inferencia, {v.replace('_', ' ')} (§6.9)", inferencia, suyo, ["dependiente", "tramo"], v))
suyo = pd.read_csv(RES_PAPER["H9"] / "h9_bancos_depositos_vista.csv")
filas.append(comparar("H9: depósitos a la vista por tipo (§6.10)*", vista, suyo, ["componente", "ventana"], "coef"))
T72 = pd.DataFrame(filas).set_index("Tabla")
T72["Máx. |diferencia|"] = [f"{x:.1e}".replace(".", ",") for x in T72["Máx. |diferencia|"]]
tabla_latex(T72, "Tabla 7.2. Resultados de este notebook contra los CSV de empirico/ que usa el paper", "t7_2_csv", dec=0, alinear="rrl",
            nota="Diferencias del orden de 1e-10 o menores son errores de redondeo de punto flotante: los cálculos son idénticos. "
                 "*: análisis que el paper todavía no cita.")
""")

md(r"""
**Cómo leer la tabla.** Para cada tabla o figura del paper, cuántas celdas se compararon y la mayor diferencia absoluta
entre el valor de este notebook y el del CSV que usa el paper. Una diferencia de $10^{-12}$ es cero a efectos prácticos.
""")
analisis("CSV")

md(r"""
## 7.3 Síntesis: qué dicen los datos

| Pregunta | Respuesta | Evidencia en este notebook |
|---|---|---|
| ¿La deuda remunerada sube la tasa ($\phi>0$)? | **No se puede identificar.** El efecto agrupado es una diferencia de nivel entre regímenes; dentro de cada régimen, en diferencias o controlando por la brecha cambiaria, desaparece. Deuda y tasa responden juntas a la presión cambiaria. | Tablas 3.1 a 3.5, Figura 3.1 |
| ¿La tasa real deprime la inversión? | **Sí.** Un desvío estándar más de tasa real (≈ 8 pp) reduce la FBKF real entre 4,6 % y 6,5 % de su media; robusto a confusores, deflactores, outliers, a usar una tasa activa (documentos, adelantos) en vez de la BADLAR y, antes de 2019, al test de horizontes en diferencias. | Tablas 4.1 a 4.12, Figuras 4.1 a 4.3 |
| ¿El stock de deuda deprime la inversión? | **No.** El signo positivo de la versión inicial era un efecto del deflactor: con la FBKF en cantidades desaparece salvo en el segundo cepo. | Tablas 4.1, 4.5, 4.6 |
| ¿El crédito cambió con el desarme, en el agregado? | Sí, cambió de tendencia desde mediados de 2024, pero la serie agregada no separa el desarme de la desinflación y la remonetización. El tamaño depende del contrafactual (35 a 105 puntos log; el extremo alto no pasa su placebo). Desde el piso de feb-24, cerca de un cuarto de la suba es remonetización y el resto, más crédito por peso depositado, común a todo el sistema. | Tablas 5.1 a 5.5, Figuras 5.1 y 5.2 |
| ¿Los bancos liberados prestaron más? | **No.** La primera etapa funciona (pierden deuda pública), pero el crédito no aumenta más que en el resto con ninguna definición de exposición; los expuestos pierden depósitos (a la vista, casi todo cuentas corrientes, y del sector público, no plazos fijos). Placebo de fecha, permutación y *wild bootstrap* confirman la inferencia. | Tablas 6.8 a 6.10 y 6.14 a 6.17, Figuras 6.2, 6.4 y 6.5 |
| ¿Hubo reasignación hacia otros bancos que esconda un canal de cantidad? | No hacia los bancos liberados: el fondeo se fue de ellos y el crédito siguió a los depósitos. El diseño no descarta un efecto común a todo el sistema. | Tablas 6.11 a 6.13, Figura 6.3 |

**Para el modelo.** El eslabón tasa → actividad, que hace endógeno el déficit ($\gamma$), tiene apoyo empírico. El eslabón
deuda → tasa ($\phi$) no se puede identificar con tasas administradas: en Argentina funcionó más como una regla de
reacción de la política monetaria que como una prima de mercado. Y la deuda relevante es la **consolidada**: el desarme
trasladó primero la deuda del BCRA al Tesoro.

**Limitaciones que siguen abiertas.** Muestra corta después del desarme; la FBKF termina en 2024 (no se puede medir la
respuesta de la inversión al desarme); el diseño por banco identifica efectos **relativos**; la exposición es en parte
una elección. Extensiones: la elasticidad de la recaudación a la actividad (para medir $\gamma$ en unidades de déficit),
un modelo de umbral para $\phi$ con toda la muestra y datos de crédito por deudor.
""")
