# Plan de trabajo — pasos restantes de la validación empírica

**Fecha:** 2026-08-04
**Punto de partida:** `plan_empirico.md` (hipótesis H1-H8 y estrategia econométrica por etapas), con la infraestructura de datos ya construida y validada (`datos/bcra/metodologia_datos_bcra.md`, `datos/externas/metodologia_datos_externos.md`, `datos/paneles/metodologia_limpieza_armonizacion.md`, `datos/validar_datos.py`).

---

## 0. Dónde estamos

Ya existe: 35 series crudas validadas (22 BCRA + 13 externas, incluyendo Fed funds rate y VIX desde que se activó FRED), armonizadas en tres paneles (`datos/paneles/panel_{diario,mensual,trimestral}.csv`) con $\ell_t$ construido, tres deflactores en paralelo, variables reales per cápita, columna de régimen cambiario/monetario, y el numerador de $z_t$. Todo pasa 231 chequeos automáticos de consistencia e integridad (`datos/validar_datos.py`).

Esto cierra el **Capítulo 3, sección de datos**. Lo que sigue es el Capítulo 3 (estrategia econométrica aplicada) y el Capítulo 4 (resultados) de `plan_empirico.md` §5.

---

## 1. ~~Gap nuevo detectado al planificar: falta el PIB~~ — RESUELTO (2026-08-05)

`plan_empirico.md` (Etapa 1, H2) especifica el proxy más limpio para el canal de *crowding-out* como "participación de LELIQs+Pases en los activos del sistema bancario **vs. crédito privado/PIB**". Los paneles no tenían el PIB — no se había descargado en ninguna de las dos etapas anteriores.

**Resuelto vía `datos/externas/actualizar_indec_hacienda.py`**, con un matiz importante descubierto en el camino: el PIB trimestral "clásico" (INDEC, id `166.2_PPIB_0_0_3`) **dejó de actualizarse después de 2024-Q4** (`is_updated: false`). Se descargó igual (`pib_nominal_trimestral`, único PIB en pesos corrientes disponible, necesario si se quiere un ratio en unidades monetarias) pero queda congelado en 2024-Q4. Como sustituto vivo se agregaron **`emae_original`** y **`emae_desestacionalizado`** (Estimador Mensual de Actividad Económica, INDEC, vivo hasta mayo-2026) — es el proxy mensual de actividad que usa la literatura argentina precisamente cuando el PIB trimestral no está al día, y encaja mejor con la frecuencia del panel mensual. Detalle completo en `datos/paneles/metodologia_limpieza_armonizacion.md` §11.

---

## 2. El bloque de decisión con el director — RESUELTO (2026-09-22), con un hueco residual chico

Los dos gaps genuinos documentados en `analisis_fuentes_externas.md` §1 y §4 resultaron
tener atajos de scraping que ese análisis no había encontrado (no estaban en
`apis.datos.gob.ar`, pero sí en las páginas propias de Hacienda/Finanzas fuera de ese
portal). Detalle completo en `metodologia_limpieza_armonizacion.md` §12.

| Gap | Estado | Resuelto con |
|---|---|---|
| Déficit primario 2007-2015 | ✅ Resuelto, 107/108 meses (falta sep-2007, archivo roto en el servidor de origen) | `datos/externas/actualizar_deficit_historico.py` — informes mensuales "Ejecución Base Caja" de la ONP/Hacienda, mismo perímetro SPNF que la serie 2016+ |
| Deuda del Tesoro (stock) | 🟡 Resuelto 1992-2010 (anual) y 2013-2026 (trimestral); **hueco real jun-2010/sep-2012** | `datos/externas/descargar_deuda_tesoro.py` — anexo anual de un informe (1992-2009) + un informe de diciembre por año (2013-2026). El tramo 2010-2012 solo existe en Access (.mdb) o PDF, no en Excel con el total ya calculado — cerrarlo es una decisión de alcance nueva, no bloqueante para H1/H2/H4/H8, sí para H5 en ese sub-tramo específico |

`z_t` sigue con el numerador solamente (`delta_ell_bcra_ars`) — el denominador (Necesidad
de Financiamiento Total) es la única pieza de este bloque que sigue sin resolver, y no
tiene un atajo de scraping identificado todavía.

---

## 3. Etapa 1 — Vínculos estructurales por separado (`plan_empirico.md` §2, Etapa 1)

### 3.1 H1: deuda → tasa (*local projections*, panel diario)

- **Variable de interés (shock):** $\ell_t$ real per cápita rezagado — `ell_t_bcra_real_ipc_empalmado` (u otro de los 3 deflactores, para robustez) en `panel_diario.csv`.
- **Variable dependiente:** `badlar_bancos_privados_tna` (la $r_t$ principal ya decidida) o, alternativamente, `riesgo_pais_embi` como el "spread soberano" que menciona `plan_empirico.md`.
- **Controles (ya en el panel, sin trabajo adicional):** `fed_funds_rate`, `riesgo_pais_embi` (si no es la dependiente), `ipmp_general` (términos de intercambio) — exactamente los tres controles que `plan_empirico.md` pide ("tasa de la Fed, EMBI Global, términos de intercambio"), con la única salvedad de que `riesgo_pais_embi` es el EMBI *Argentina*, no el *Global* (ver el gap de EMBI Global, `analisis_fuentes_externas.md` §7, todavía sin proxy resuelto).
- **Sub-muestra:** usar `regimen` para correr por separado en `post_default`+`cepo_i`+`flotacion`+`cepo_ii`+`bandas` (excluye la `convertibilidad`, donde $\ell_t$ prácticamente no existía como instrumento de política) o para interactuar con dummies de régimen si se decide ir directo a la versión de H4.
- **Qué falta para poder correr esto:** nada del lado de datos. Falta decidir el software (R con el paquete `lpirfs` es el estándar para local projections de Jordà; en Python, `linearmodels` o una implementación manual con `statsmodels` OLS por horizonte) y el horizonte máximo $h$ a proyectar.

### 3.2 H2: tasa → inversión/crédito (*local projections*, panel trimestral)

- **Variable dependiente:** `fbkf_trimestral_real_ipc_empalmado` (u otro deflactor) — ya disponible. El "proxy más limpio" (crédito privado/PIB) queda bloqueado hasta resolver el gap de PIB de la sección 1.
- **Variable de interés:** `badlar_bancos_privados_tna` o `ell_t_bcra_real_*`, en `panel_trimestral.csv`.
- **Controles:** `poblacion_trimestral` (ya usado para per cápita, no hace falta agregar), tipo de cambio real — no está construido un tipo de cambio *real* multilateral en el panel (`tipo_cambio_mayorista_referencia` es nominal); si hace falta el ITCRM real, es una serie más a agregar desde el catálogo original del BCRA (ya identificada en `catalogo_bcra.csv`, id 46211, "Índices de Tipo de Cambio Multilateral", no descargada todavía).

---

## 4. Etapa 2 — Sistema conjunto (`plan_empirico.md` §2, Etapa 2, H8)

SVAR con orden de Cholesky: déficit primario → deuda → tasa de LELIQ/Pases → inflación.

- **Deuda:** `ell_t_bcra_real_*` (mensual o trimestral).
- **Tasa:** `badlar_bancos_privados_tna`.
- **Inflación:** `inflacion_mensual` (o su versión trimestral compuesta, ya calculada en `panel_trimestral.csv`).
- **Déficit primario:** `resultado_primario_spnf`, ahora 2007-2026 en los 3 paneles (agujero 2007-2015 resuelto, sección 2 — falta solo sep-2007) — el SVAR ya puede correrse sobre la muestra completa 2007-2026, no solo 2016-2026, aunque sigue siendo razonable respetar los cortes de `regimen` por el riesgo de quiebre estructural que ya señala `plan_empirico.md` §4.
- **Robustez:** órdenes alternativos de Cholesky y, si el tiempo alcanza, restricciones de signo (Uhlig) — tal como pide `plan_empirico.md`.

---

## 5. Etapa 3 — Calibración y contraste con la teoría (`plan_empirico.md` §2, Etapa 3)

Con $\hat\phi$ (de H1) y $\hat\gamma$ (de H2) ya estimados, calcular $b^*_{\min}, b^*_{\max}$ (fórmulas del capítulo teórico, Apéndice B/H) y compararlos contra `ell_t_bcra_real_*` observado en 2018 y 2023 — el panel ya tiene exactamente la serie que hace falta para esta comparación, sin trabajo adicional de datos. Es puramente el paso siguiente a tener $\hat\phi$ y $\hat\gamma$ de la Etapa 1.

---

## 6. Etapa 4 — Extensiones opcionales (H4-H7)

- **H4** (parámetros cambiantes en el tiempo / $\hat\gamma\hat\phi$ cruzando 1): la columna `regimen` y los controles ya construidos alcanzan para estimar por ventanas móviles o por sub-muestra de régimen sin más trabajo de datos.
- **H5** (contaminación vía deuda del Tesoro): datos disponibles (`deuda_tesoro_ars_real_*`, sección 2) salvo el sub-tramo jun-2010/sep-2012, que queda como `NaN` explícito — corre sobre el resto de la muestra sin necesidad de excluir H5 entera.
- **H6** (convexidad, Apéndice F): *stretch goal* según el propio plan, no depende de datos nuevos, depende de tiempo para desarrollar la extensión matemática.
- **H7** (esterilización → inflación de largo plazo): usable ya con `ipc_oficial`/`ipc_empalmado`/`cer_rebasado` y `rem_ipc_mediana_12m` (expectativas) como control — el numerador de $z_t$ (`delta_ell_bcra_ars`) está listo, el denominador (NFT) sigue bloqueado (sección 2), así que H7 puede correr con $\Delta\ell_t$ solo (sin normalizar por NFT) como proxy provisorio de intensidad de esterilización, documentando la limitación.

---

## 7. Secuencia recomendada

1. ~~PIB trimestral~~ — **hecho (2026-08-05)**, con la salvedad de que se resolvió con EMAE (vivo) + PIB nominal congelado en 2024-Q4 (sección 1).
2. ~~Resultado primario 2016-2026~~ — **hecho (2026-08-05)**, `resultado_primario_spnf` en los 3 paneles.
3. ~~Decisión con el director sobre deuda del Tesoro y déficit 2007-2015~~ — **hecho (2026-09-22)**, sección 2 (queda un hueco residual jun-2010/sep-2012 en deuda del Tesoro, no bloqueante salvo para H5 en ese sub-tramo).
4. **Etapa 1 (H1, H2)** — ya está todo el dato que hace falta. Herramienta ya decidida: Python + Jupyter notebooks (ver sección 8, actualizada). Definir horizonte $h$ y correr las primeras *local projections*.
5. **Etapa 2 (SVAR, H8)** sobre la muestra completa 2007-2026 (déficit primario ya limpio en todo ese rango).
6. **Etapa 3 (calibración)** una vez estimados $\hat\phi,\hat\gamma$ en el punto 4.
7. **Etapa 4 (extensiones)** según tiempo disponible — H4, H5 y H7 ya sin gaps de datos bloqueantes (H5 con el hueco residual 2010-2012 documentado).

---

## 8. Herramienta: decidida — Python + Jupyter notebooks

El usuario decidió (2026-08-05) seguir en Python, con Jupyter notebooks para la Etapa 1 en adelante — código, gráficos y análisis en el mismo lugar, a diferencia de los scripts `.py` de las etapas de datos (que siguen siendo scripts porque son ETL determinístico, no exploración). Librerías candidatas: `statsmodels` (OLS por horizonte para las *local projections* de Jordà, más directo de auditar paso a paso que una librería empaquetada), `linearmodels` si hace falta panel data, `statsmodels.tsa.vector_ar` o `arch` para el SVAR de la Etapa 2. Convención de carpeta adoptada (reorg 2026-09-23): una carpeta `H{n}/` por hipótesis (ej. `H1/`, `H2/`), cada una con su notebook y su `hallazgos.md`, leyendo directamente los CSV de `../datos/paneles/`.
