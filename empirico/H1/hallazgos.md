# Hallazgos — exploración empírica (`analisis_datos_completo.ipynb`)

Bitácora de lo que vamos encontrando al explorar `../datos/paneles/panel_{mensual,trimestral}.csv` siguiendo `../plan_empirico.md`. Un hallazgo entra acá cuando aporta algo para decidir cómo estimar (H1-H8), no cada gráfico de rutina.

---

## 2026-09-17 — Primera mirada general (H1: deuda → tasa)

**Nulos del panel mensual, explicados (no son huecos de armado):**
- `banda_cambiaria_limite_{superior,inferior}` (95% NaN): el régimen de bandas recién arrancó en 2025.
- `tamar_bancos_privados_tna` (94% NaN): benchmark nuevo del BCRA, publicado desde oct-2024.
- `dolar_mep` (82% NaN): la fuente (ambito.com) solo tiene esa serie desde 2020-03-20.
- `poblacion_anual` (94% NaN): es una serie *anual* dentro de un panel mensual — para trabajar con población usar `poblacion_interpolada` (0% NaN), no esta.

**`regimen` cuadra con la cronología real:** 368 meses totales = exactamente 1996-01 a 2026-08 sin huecos. Duraciones: `cepo_i` 49 meses (dic-2011 a dic-2015), `flotacion` 45 meses (ene-2016 a sep-2019), `bandas` 17 meses (abr-2025 a ago-2026) — todas exactas contra las fechas históricas reales.

**Regímenes sombreados sobre `ell_t_bcra_real`, `badlar`, `riesgo_pais_embi` (H1):**
- Los saltos de `riesgo_pais_embi` (~7000) y `badlar` (~125) caen justo en el borde `convertibilidad`→`post_default` (default dic-2001).
- `ell_t_bcra_real` es ~0 durante toda `convertibilidad` (LEBAC/NOBAC nace en 2002, Pases eran marginales antes).
- Las tres series suben juntas y pegan pico **exactamente en el borde `flotacion`→`cepo_ii`** (crisis cambiaria ago-2019, que gatilló la vuelta del cepo) — no es un quiebre dentro de un régimen, es el evento que define el cambio de régimen. Mismo patrón en el pico de 2023 dentro de `cepo_ii`, justo antes de pasar a `bandas`.
- **Relevante para la Etapa 3 del plan** (que usa 2018 y 2023 como "momentos críticos" para contrastar $b^*_{max}$ teórico vs. deuda remunerada observada): en ambos momentos deuda, tasa y riesgo país se mueven juntos — el patrón que H8 (estanflación) predice.
- La caída simultánea de las tres series en el borde `cepo_ii`→`bandas` (abr-2025) es coherente con la desarticulación de pasivos remunerados ("Fase 3") + baja de tasas + mejora de riesgo país bajo la nueva gestión, ya documentada en la memoria del proyecto.

**Validación cruzada:** todo esto es consistente con los 255 chequeos automáticos de `validar_datos.py` — la inspección visual no encontró nada que corregir en el panel.

---

## 2026-09-17 — H2: tasa → inversión/crédito

**`fbkf_trimestral_real_ipc_empalmado` en el panel *mensual* NO está forward-filleada** (confirmado: `.notna().sum()` da 76 en mensual y 76 en trimestral, igual cantidad de datos). Solo hay valor en un mes de cada trimestre; los otros dos son NaN. Implicancia: si en algún momento se quiere trabajar H2 en frecuencia mensual, hay que decidir explícitamente si forward-fillear esta columna a mano — `armonizar_datos.py` no lo resolvió para esta serie (a diferencia de los stocks/índices de precios, que sí van ffill).

**Detalle de convención de fecha:** el valor trimestral cae en el **primer** mes del trimestre (ej. 2023-01-31, 2023-04-30), no en el último (mar/jun). Importa si más adelante se mezcla esta columna con otra serie trimestral o se hace un resample — el trimestre está etiquetado por su mes de inicio, no de cierre.

**`crowding_out_proxy` (`ell_t_bcra_real / prestamos_sector_privado_real`) vs. `fbkf_trimestral_real_ipc_empalmado`, en niveles — hallazgo importante:** las dos series se mueven en la **misma dirección** casi toda la muestra (suben juntas 2004-08, caen juntas 2009, suben juntas en `cepo_i` y `flotacion`), lo opuesto a lo que predice H2 (mayor deuda remunerada/tasa → menor inversión). El tramo más marcado es `cepo_ii` (2020-2023): el proxy casi se triplica (0.5→1.35) y la FBKF real también sube fuerte (0.018→0.051) — comovimiento positivo, no negativo. Recién se desacoplan en el borde `cepo_ii`→`bandas` (2025), pero por el desarme institucional de `ell_t` (Fase 3), no por una relación económica.

**Interpretación — no invalida H2, pero exige la metodología correcta:** ambas series comparten una tendencia de largo plazo (profundización financiera / recuperación real) que en niveles tapa cualquier relación de corto plazo entre ellas, y 2020-2023 probablemente mezcla causas comunes (recuperación pos-pandemia, boom agro-dólar) en vez de causalidad directa. Confirma por qué el plan pide *local projections* con rezagos y controles (PIB/tipo de cambio real) en vez de comparación de niveles crudos — una mirada superficial de este gráfico sugeriría erróneamente que deuda remunerada e inversión van de la mano.

**`pct_change()` del `crowding_out_proxy` rompe por el cruce por cero de `ell_t_bcra` en 2025:** el mismo episodio de desarme de pasivos remunerados (ene-abr/2025, `ell_t_bcra` va a terreno negativo — ver memoria del proyecto) hace que la variación % de ese trimestre salga ~-250%, aplastando la escala del gráfico y tapando cualquier patrón en el resto de la serie. `pct_change()` no es confiable cuando la serie de base cruza por cero. Solución aplicada: acotar el eje y (`ax.set_ylim(-1, 1)`) o recortar la ventana a antes de 2024 antes de calcular la variación.

**Variación % (`pct_change`, recortada a `:2023-12` para evitar el artefacto de 2025) — sin patrón de rezago visible:** las dos series oscilan con volatilidad similar alrededor de cero, sin que a simple vista una anticipe a la otra. El único comovimiento fuerte y claro es el salto conjunto de 2020-Q2 (proxy +78%, FBKF +63%) — el rebote en V pos-pandemia, un shock común a ambas series, no evidencia de causalidad. **Conclusión de esta ronda de exploración visual:** ni en niveles ni en variación % se ve a simple vista la relación inversa que predice H2 — se llegó al límite de lo que se puede inferir graficando; el paso siguiente es correr *local projections* con rezagos explícitos (Etapa 1 de `plan_empirico.md`), no seguir buscando el patrón a ojo.

## 2026-09-17 — Primera regresión H1 (deuda → tasa, h=1, panel_diario)

**Iteración 1 (niveles, sin estandarizar):** `ell_t_percapita_lag1` (= `ell_t_bcra_real_ipc_empalmado / poblacion_interpolada`, rezagada 1 día) dio coeficiente `9.24e+10` con `Cond. No.=1.4e13` y advertencia de matriz casi singular — puro artefacto de escala (la variable per cápita es del orden de `1e-10`), no un resultado económico.

**Iteración 2 (estandarizando todos los regresores, z-score):** `Cond. No.` bajó a 1.32, problema de escala resuelto. Pero `Durbin-Watson=0.008` — autocorrelación positiva extrema en los residuos, síntoma clásico de regresión espuria con series diarias muy persistentes (badlar, riesgo país). Los t-stats de esa iteración (todos >20) no son confiables.

**Iteración 3 (agregando `badlar_lag1` como control, estándar en local projections de Jordà):** `Durbin-Watson` saltó a **2.172** — problema de autocorrelación prácticamente resuelto con un solo rezago de la dependiente. `ell_t_percapita_lag1` se mantiene significativo (`p<0.001`, coef. estandarizado 0.059) con el signo correcto ($\phi>0$) — primer indicio empírico a favor de H1, sobreviviendo al control por inercia de la tasa. `fed_funds_rate` y `riesgo_pais_embi` dejaron de ser significativos (probablemente su información ya está en `badlar_lag1`).

**Revisión de outliers (`Kurtosis=387`, `Skew=-7.3`) — resuelta, con un hallazgo no anticipado:** los 15 residuos más grandes de `modelo_h1_v4` se concentran todos en **2022-2025**, no en 2001-02/2018-19 como se esperaba. Fechas puntuales: 2023-08-15 (post-PASO), 2023-12-19 (post-asunción de Milei y megadevaluación del 12-dic), 2023-10-17 (pre-elecciones generales), varias de abr-may/2024 (recortes agresivos y escalonados de tasa de la nueva gestión), 2022-08-12 (asunción de Massa como "superministro"), y varias de ago-oct/2025 (elecciones de medio término). **Interpretación:** en 2022-2025 la tasa se movió por decisiones administrativas discretas y grandes, no por mercado suave día a día — un modelo con un solo rezago de la propia tasa predice bien los días "normales" pero falla el día del anuncio. No es ruido/error de datos, es la firma de un régimen de tasa fijada administrativamente.

**Implicancia para el diseño (conecta con H4):** el supuesto de un $\phi$ constante en toda la muestra 1996-2026 es fuerte. Sugiere correr esta especificación también por sub-muestra de régimen (al menos separando `cepo_ii`/`bandas` del resto) en vez de asumir un único coeficiente para toda la serie — exactamente la pregunta que plantea H4 (¿$\hat\gamma\hat\phi$ cambia por sub-período?).

**Partición por sub-muestra de régimen — hallazgo importante, matiza el resultado anterior:** se repitió la misma especificación (shock + `badlar_lag1` + controles, estandarizado) separando `post_default+cepo_i+flotacion` (2002-2019) de `cepo_ii+bandas` (2019-2026, tasa administrada). En **ninguna de las dos sub-muestras** `ell_t_percapita_lag1` es significativo, pese a que en la muestra completa agrupada había dado `p<0.001`. El `Durbin-Watson` está bien en ambas — no es un problema de autocorrelación residual esta vez.

> **Corrección (2026-09-26):** los números de este párrafo tal como habían quedado escritos originalmente (p=0.78 y p=0.66, n=2991 y n=1288) **no reproducen** — no había código guardado que los respaldara, y además esos dos tamaños de sub-muestra sumaban 4279 en vez de los 5511 de la muestra completa (inconsistencia interna, ya que `regimen` no tiene nulos y las dos sub-muestras cubren el 100% del panel usado). Se reconstruyó el análisis desde cero en `analisis_datos_completo.ipynb` §4.2: **n=3849 (p=0.38) y n=1662 (p=0.26)** respectivamente, `Durbin-Watson`=2.65 y 2.06. La conclusión cualitativa no cambia (ninguna sub-muestra es significativa), solo los valores puntuales.

**Interpretación:** el coeficiente "significativo" de la muestra agrupada probablemente no capturaba una relación genuina día a día dentro de un régimen, sino la diferencia de *nivel* entre regímenes (`ell_t_percapita` y `badlar` saltan juntos de un régimen a otro — ver el hallazgo del sombreado más arriba) colándose como si fuera relación causal al agrupar todo. Dentro de una sub-muestra homogénea, un *stock* como `ell_t_percapita` casi no varía día a día, y una vez que `badlar_lag1` absorbe la inercia, no queda variación diaria genuina para identificar $\phi$.

**No invalida H1, pero sí la especificación actual (nivel rezagado, frecuencia diaria).** Dos salidas a explorar, no excluyentes: (a) redefinir el shock como *variación* ($\Delta\ell_t$) o innovación en vez de nivel — la definición estándar de "shock" en local projections; (b) testear H1 en frecuencia *mensual* en vez de diaria, ya que un stock que casi no se mueve día a día sí puede tener variación mes a mes económicamente interpretable (contrario a lo que sugiere `plan_trabajo_restante.md` §3.1 sobre usar el panel diario).

**Test con shock en variación ($\Delta\ell_{t-1}$, panel diario) — no hay evidencia de H1 en esta especificación:** se repitió el ejercicio con `delta_ell_percapita_lag1 = ell_t_percapita.diff().shift(1)` en vez del nivel. Muestra completa: coef=-0.023, p=0.065 (al borde del 10%, y con signo **negativo**, no el $\phi>0$ que predice H1). Sub-muestra 2002-2019: coef=-0.008, p=0.29. Sub-muestra 2019-2026: coef=-0.045, p=0.24. Ninguna significativa. (Reconstruido y verificado en `analisis_datos_completo.ipynb` §4.3, 2026-09-26; la sub-muestra 2002-2019 había quedado documentada originalmente como p=0.74, que tampoco reprodujo — mismo tipo de error de transcripción que en la partición de niveles.) Confirma que el resultado positivo y significativo de la especificación en niveles (iteración anterior) era mayormente un artefacto de agrupar regímenes con niveles muy distintos de deuda y tasa, no evidencia genuina de $\phi>0$. **Con `badlar` como dependiente y shock diario en variación, no hay evidencia de H1** — resultado negativo genuino, a documentar tal cual, no a descartar.

**Hipótesis a explorar (no probada todavía):** `badlar` es una tasa de depósitos de bancos privados, no la tasa que el BCRA paga directamente sobre $\ell_t$ (LELIQ/Pases). Como $\ell_t$ son los propios pasivos remunerados del BCRA, la tasa que el Banco Central paga sobre esos instrumentos (`tasa_pases_pasivos_1d` u otra tasa de política directa) podría ser una prueba más directa de H1 que `badlar`, que refleja la transmisión (posiblemente amortiguada/demorada) al mercado privado. Pendiente de probar.

**Test en frecuencia mensual (nivel, mismo diseño que la versión diaria) — mismo patrón, con un problema extra:** `ell_t_percapita_lag1` en `panel_mensual`: muestra completa coef=1.20, p=0.00014 (muy significativo); pero sub-muestra 2002-2019 p=0.31 y sub-muestra 2019-2026 p=0.12 — vuelve a caer al partir por régimen. Además, a diferencia del caso diario, acá un solo rezago de `badlar` **no alcanzó** para resolver la autocorrelación: `Durbin-Watson`=0.99 (muestra completa) y 0.96 (2019-2026) siguen lejos de 2, así que ni siquiera esos dos p-valores son del todo confiables.

**Síntesis de la ronda de pruebas de H1 (diario nivel / diario Δ / mensual nivel):** en ningún caso donde se corrigió por regímenes homogéneos o se usó una definición de shock más apropiada (variación en vez de nivel) apareció evidencia robusta de $\phi>0$. Los únicos resultados "significativos" son los agrupados en niveles (diario y mensual), y hay buenas razones para desconfiar de ambos: artefacto de variación entre-regímenes (confirmado al partir la muestra) y, en el caso mensual, autocorrelación residual sin resolver. **Conclusión provisoria: con `badlar` como variable dependiente, la evidencia a favor de H1 es débil o inexistente en las especificaciones probadas hasta ahora.**

## 2026-09-26 — Revisión de reproducibilidad + hallazgo nuevo: `riesgo_pais_embi` como "bad control"

Al retomar H1 para revisarlo se encontró que ninguno de los dos notebooks (`analisis_datos.ipynb`, `analisis_datos_completo.ipynb`) tenía código más allá de `modelo_h1_v4` — los cuatro análisis de la sección anterior (outliers, partición por régimen, Δℓ, mensual) se habían corrido interactivamente el 2026-09-17 sin guardarse. Se reconstruyeron los cuatro en `analisis_datos_completo.ipynb` §4.1-§4.4 (código + outputs reales). Dos de los cuatro (mensual, Δℓ) reprodujeron bien; la partición por régimen en niveles no reprodujo con los números que habían quedado escritos (ver correcciones más arriba) — se toman como vigentes los valores reconstruidos.

**Hallazgo metodológico nuevo (§4.5 del notebook):** en las cuatro versiones del modelo hasta acá, `riesgo_pais_embi` entra **contemporáneo** (mismo día que `badlar`) como control. Pero `riesgo_pais_embi` es la otra variable dependiente candidata para H1, no un control exógeno — controlarla puede estar absorbiendo el propio canal deuda→prima de riesgo→tasa que H1 predice ("bad control"). Al sacarla del todo, la sub-muestra `cepo_ii+bandas` (2019-2026, tasa administrada) pasa de **no significativa (p=0.26)** a **significativa al 5% (coef=0.19, p=0.021)**, signo correcto. Rezagarla en vez de sacarla (t-1 en vez de t) **no** recupera la significatividad (p=0.21) — lo que importa es que `riesgo_pais_embi` y `badlar` comparten tanta información que una absorbe a la otra, no el momento en que se mide. La sub-muestra 2002-2019 sigue sin ser significativa en cualquiera de las dos variantes.

**No es una confirmación de H1 todavía** — abre una pregunta de identificación sin resolver: en el régimen de tasa administrada, ¿la deuda remunerada mueve la tasa, o ambas responden a una tercera variable común (presión fiscal, necesidad de financiamiento) sin relación causal directa entre ellas? Esa pregunta es el próximo paso más importante, por delante de probar `tasa_pases_pasivos_1d`.

**Pregunta de identificación resuelta (2026-09-26, misma revisión) — era comovimiento con la brecha cambiaria, no un canal genuino.** Se probaron dos confusores candidatos disponibles en el panel: brecha cambiaria (`dolar_ccl/tipo_cambio_mayorista_referencia - 1`) y deuda del Tesoro per cápita (candidato de H5). Al agregar `brecha_ccl_lag1` como control en `cepo_ii+bandas`, `ell_t_percapita_lag1` **deja de ser significativo** (p=0.40, cambia de signo) — y no es por perder observaciones (con el mismo n=1428 pero sin `brecha_ccl_lag1` en la regresión, sigue significativo, p=0.014). La correlación entre `ell_t_percapita_lag1` y `brecha_ccl_lag1` en ese régimen es altísima (0.79): cuando sube el estrés cambiario, el BCRA acumula más pasivos remunerados y convalida tasas más altas al mismo tiempo, como respuesta conjunta a la misma presión, no por causalidad deuda→tasa. La deuda del Tesoro, en cambio, no es el confusor (agregarla sola no cambia la significatividad, p=0.015) — el candidato de H5 no aplica acá.

**Conclusión actualizada de H1 con `badlar`:** no queda ninguna especificación robusta con evidencia de $\phi>0$ una vez controlado correctamente por autocorrelación y por el confusor cambiario. El resultado de la sección anterior era él mismo un artefacto, de otro tipo pero artefacto al fin. Ver `analisis_datos_completo.ipynb` §5 para el código y los outputs completos.

## 2026-09-26 (misma revisión) — `riesgo_pais_embi` y `tasa_pases_pasivos_1d` como dependientes alternativas

Se probaron por primera vez las dos alternativas a `badlar` que el plan sugería desde el inicio, ya con `brecha_ccl_lag1` como control desde el diseño (lección de la sección anterior) y sin `badlar`/`riesgo_pais_embi` cruzados como control entre sí (mismo argumento de "bad control": son medidas candidatas del mismo $r_t$, no controles exógenos).

**Aviso de muestra:** `dolar_ccl` solo existe desde 2017-01-03. Exigir `brecha_ccl_lag1` no nulo reduce la partición "post_default+cepo_i+flotacion" en la práctica a solo el tramo final de `flotacion` (2017-2019) — post_default y cepo_i quedan sin ninguna observación en esta sección.

**`riesgo_pais_embi`: la señal más prometedora hasta ahora, pero frágil.** Significativa en `flotacion` 2017-2019 (coef=6.47, p=0.015) y marginal en `cepo_ii+bandas` (coef=5.07, p=0.080), signo correcto en ambas, sobreviviendo al control cambiario (a diferencia de `badlar`). Pero: Kurtosis extrema en ambas (142 y 73) — los residuos más grandes en `cepo_ii+bandas` se concentran en marzo-septiembre de 2020 (renegociación de deuda soberana de Guzmán, pandemia), y `Durbin-Watson` no llega a 2 (1.68 y 1.75) — autocorrelación residual todavía no resuelta del todo.

**`tasa_pases_pasivos_1d`: sin evidencia robusta.** No significativa en ninguna sub-muestra (pooled p=0.054, flotación p=0.89, cepo_ii p=0.12), pierde el régimen `bandas` por completo (0% cobertura). `Durbin-Watson` sano (2.02-2.35) pero Kurtosis igual de extrema que las otras dos (58-127).

**Conclusión de esta ronda:** de las tres variables dependientes probadas hasta ahora (badlar, riesgo_pais_embi, tasa_pases_pasivos_1d), solo `riesgo_pais_embi` muestra una señal de $\phi>0$ que sobrevive al confusor cambiario — pero es frágil (kurtosis extrema, posible dominancia de la ventana de 2020) y no se puede reportar como confirmación todavía sin antes chequear su robustez a outliers. Ver notebook §6.

## 2026-09-26 (misma revisión) — Chequeo de robustez: resultado positivo y robusto en `cepo_ii+bandas`

Se aplicaron dos chequeos independientes a los dos resultados marginales de `riesgo_pais_embi` (`flotacion` p=0.015, `cepo_ii+bandas` p=0.080): (a) excluir la ventana de outliers identificada y re-correr con MCO, y (b) correr una regresión robusta a outliers (`RLM`, Huber) sobre toda la muestra sin excluir nada.

**`cepo_ii+bandas` (2019-2026) sobrevive los dos chequeos, y mejora:** sin la ventana mar-sep/2020 (renegociación de deuda Guzmán), p=0.039 (mejor que el original 0.080); con RLM sobre toda la muestra sin excluir nada, p=0.0074, más fuerte todavía. La relación no depende de los días de 2020 — downweightearlos (RLM) o sacarlos a mano da el mismo resultado cualitativo, más nítido que con MCO ingenuo.

**`flotacion` (2017-2019) NO sobrevive:** los 10 residuos más grandes de MCO están todos concentrados en agosto de 2019 (PASO del 11-08-2019 y la corrida cambiaria consecuente). Con RLM, el coeficiente cae de 6.47 a 1.07 y deja de ser significativo (p=0.19) — el resultado de MCO ahí era un artefacto de un shock puntual de tres semanas.

**Conclusión de §6.1 (matizada en §6.2 más abajo — no queda como definitiva):** hay evidencia de $\phi>0$ con `riesgo_pais_embi` como dependiente, específicamente en `cepo_ii+bandas` (2019-2026), que sobrevive exclusión de outliers y regresión robusta. No hay evidencia en `flotacion` (artefacto de las PASO 2019) ni con `badlar`/`tasa_pases_pasivos_1d` en ninguna sub-muestra. Ver notebook §6.1.

## 2026-09-26 (misma revisión) — Newey-West revierte el veredicto de §6.1: la robustez a outliers no alcanzaba

El `Durbin-Watson` de §6/§6.1 (1.68-1.75) ya señalaba autocorrelación residual sin resolver — RLM (§6.1) corrige la *influencia* de observaciones extremas sobre el coeficiente, pero no corrige los errores estándar por esa autocorrelación, que es un problema distinto. Se corrieron errores Newey-West (HAC) sobre la especificación de `riesgo_pais_embi` en `cepo_ii+bandas`, con el largo de rezago estándar ($L=\lfloor 4(T/100)^{2/9}\rfloor=7$ para este tamaño de muestra) y se chequeó estabilidad probando también $L=5,10,15,20$.

**Resultado, estable en los 5 largos de rezago probados:**
- Con la ventana completa (incluye mar-sep/2020): p≈0.11-0.15 — ya no significativo ni al 10%.
- Sin mar-sep/2020: p≈0.067-0.080 — marginal, al borde del 10%, no significativo al 5% en ningún largo de rezago.

**Qué queda del hallazgo:** el signo es sistemáticamente correcto ($\phi>0$) y el coeficiente es estable en magnitud (4.8-5.1) en todas las variantes — no es ruido puro ni cambia de signo como con `badlar`. Pero no llega a ser significativo al 5% una vez corregido correctamente por autocorrelación, ni en la versión más favorable.

**Conclusión de §6.2 (matizada de nuevo más abajo, §7-9):** no hay evidencia estadísticamente robusta de $\phi>0$ con `brecha_ccl` (cobertura 2017+) como control — ni `badlar`, ni `tasa_pases_pasivos_1d`, ni `riesgo_pais_embi` sobreviven simultáneamente sub-muestra de régimen + confusor cambiario + errores corregidos por autocorrelación.

## 2026-09-26 (misma sesión) — Tres líneas de continuación: ampliar cobertura del confusor, loop de horizontes, no linealidad

**§7 — `brecha_blue` (dólar informal) en vez de `brecha_ccl`, cobertura completa 2002-2026.** `dolar_ccl` solo existe desde 2017; `dolar_informal` ("blue") existe desde 2002-01-11 y correlaciona 0.98 con `brecha_ccl` donde ambas se superponen — mismo fenómeno, mucha más cobertura. Al repetir las tres variables dependientes con `brecha_blue_lag1` como control y sub-muestras completas (2004-2019 vs 2019-2026, no ya recortadas a 2017+): **`riesgo_pais_embi` en `cepo_ii+bandas` (n=1606, toda la ventana 2019-2026) da p=0.0082** — significativo, con `badlar` y `tasa_pases_pasivos_1d` sin evidencia en ninguna sub-muestra (igual que antes). **§7.1 — repitiendo RLM + Newey-West con esta cobertura ampliada, el resultado se sostiene:** RLM p=0.0031; Newey-West estable en 5 largos de rezago, p entre 0.026-0.039 (ventana completa) y 0.020-0.026 (sin mar-sep 2020) — **significativo al 5% en todos los chequeos**, a diferencia de lo que pasaba con `brecha_ccl` (§6.2). La diferencia se explica por mejor cobertura de datos (n=1606 vs 1429), no por una elección arbitraria de control.

**§8 — Loop de horizontes h=1..20 con Newey-West sobre esta especificación.** Con el shock en **nivel** (la definición que venía sobreviviendo), el coeficiente crece casi linealmente con el horizonte (8.25 en h=1 a 154 en h=20, siempre p<0.01) — pero esto es un patrón típico de *local projections* en niveles con un regresor muy persistente (`ell_t_percapita` casi no varía día a día) y un solo rezago de control: refleja persistencia/tendencia compartida entre las dos series, no necesariamente una respuesta causal que se amplifica con el tiempo. **Con el shock en variación ($\Delta\ell_{t-1}$, la definición correcta de un shock en local projections), no hay significancia en ningún horizonte** (p entre 0.05 y 0.57, sin patrón) — coherente con lo ya visto con `badlar` en §4.3. El loop debilita, no refuerza, la confianza en el resultado de §7.1: sugiere que incluso esa señal puede ser persistencia compartida, no causalidad.

**§9 — No linealidad/convexidad (H6, Apéndice F).** Dos pruebas, ninguna concluyente: (a) término cuadrático del shock: no identificable, `corr(shock, shock²)=0.97` dentro de un único régimen — el rango de variación de la deuda no alcanza para separar nivel de nivel-al-cuadrado; (b) partición por mediana de deuda: grupo de deuda alta da p=0.058 (marginal) vs p=0.167 en el grupo bajo — apunta, si acaso, en la dirección de H6, pero ninguno cruza el 5%. No linealidad queda como pregunta abierta, no resuelta — requeriría un modelo de umbral propiamente dicho (Hansen), no la partición ad-hoc por régimen usada hasta acá.

**Síntesis final de H1 tras esta revisión completa:** con `badlar` y `tasa_pases_pasivos_1d`, no hay evidencia de $\phi>0$ en ninguna especificación. Con `riesgo_pais_embi`, hay una señal consistente en signo y magnitud en `cepo_ii+bandas` que sobrevive partición por régimen + confusor cambiario (con cobertura completa) + robustez a outliers — pero se debilita en el loop de horizontes con la definición de shock correcta. **H1 no encuentra confirmación estadística robusta con los datos y especificaciones probadas; la versión más cercana a una señal positiva es sugestiva pero no concluyente.** Ver notebook §7-§9 para código y outputs completos.

**Próximas líneas a explorar, en orden de prioridad actualizado:**
1. **Comunicar al director esta síntesis matizada**: no hay confirmación robusta de H1; la señal más prometedora (`riesgo_pais_embi` en `cepo_ii+bandas`) es sugestiva pero se debilita en el chequeo más exigente (horizonte + shock en variación).
2. Un modelo de umbral propiamente dicho (Hansen threshold regression) sobre la muestra completa, con el nivel de deuda como variable de umbral — la única vía que queda abierta para decir algo más firme sobre H1/H6 sin necesitar más datos.
3. H2 sigue pendiente de la misma disciplina metodológica completa (sub-muestra + confusor + HAC) aplicada acá.

## 2026-12-10 — Conciliación con el panel versionado: tres números de esta bitácora ya no se reproducen

El documento de trabajo del paper de Macro III (`proyecto_final_macro3/documento_trabajo/`, sección 7) recalculó desde el
panel versionado todas las cifras de H1 que cita el paper. Tres no se reproducen con los valores de arriba:

- **Brecha CCL en `cepo_ii+bandas`** (2026-09-26): p=0.40 con n=1428. Con el `panel_diario.csv` versionado,
  `dolar_ccl` no tiene datos en 2025, así que la regresión usa n=1108 y da coef −0.16, **p=0.19**; la correlación
  deuda–brecha es 0.795. La conclusión (deja de ser significativo y cambia de signo) se mantiene.
- **Mensual, `cepo_ii+bandas`**: p=0.133 (la Tabla A del paper decía 0.12).
- **`tasa_pases_pasivos_1d`**: el "pooled p=0.054" es de la especificación con brecha CCL. Con la brecha del dólar
  informal (que cubre toda la muestra) la agrupada es significativa (coef 0.059, p MCO=0.002, p NW L=7 = 0.022) y
  las sub-muestras no (p NW 0.68 y 0.37): el patrón espurio "entre regímenes" de la BADLAR.

El paper (§1, §5.1 y Tabla A de H1, vía `proyecto_final_macro3/codigo/tablas_paper.py`) se corrigió a estos
valores el 2026-12-10. Los números de las entradas anteriores quedan como registro histórico; para citar, usar
estos o `proyecto_final_macro3/documento_trabajo/resultados/conciliacion_paper.csv`.

## 2026-12-10 — Tasa nominal vs. tasa real: el desajuste existía, pero corregirlo no rescata a φ

Todas las pruebas anteriores usan tasas **nominales** (BADLAR, pases) contra deuda **real** per cápita, sin controlar
por inflación. El $r_t$ del modelo es real (es el mismo tipo de error que la FBKF deflactada por IPC en H2). Se repitió
en el panel mensual (Newey-West, 6 rezagos; controles: rezago de la dependiente, Fed, materias primas, brecha del dólar
informal rezagada) con tres dependientes: BADLAR nominal, BADLAR nominal + inflación mensual y REM rezagadas, y tasa
real *ex ante* (BADLAR TEA / REM). Código y tablas en `proyecto_final_macro3/documento_trabajo/` §3.7
(`resultados/h1_tasa_nominal_real.csv`).

- **La inflación esperada sesgaba a favor de φ>0, no en contra.** En 2019–2026, corr(BADLAR, REM) = 0,95 y
  corr(deuda real, REM) = 0,59. Al controlarla, el coeficiente en nivel pasa de 0,22 a −0,83; con la tasa real es
  −2,37 (p = 0,066): signo opuesto a H1.
- **Hallazgo nuevo en frecuencia mensual:** la *variación* de la deuda en 2019–2026 anticipa una BADLAR nominal más alta
  (1,14, p = 0,012, aun con controles de inflación), algo que en diario no aparecía. Con la tasa real desaparece
  (0,32, p = 0,52). Lectura: el BCRA absorbe pesos y sube la tasa nominal a la vez cuando sube la inflación, sin subir
  el costo real.
- **No es el deflactor de la deuda:** IPC empalmado, CER y el cociente deuda/base monetaria (sin deflactor) dan lo
  mismo. Con deuda/base y la tasa real aparece un efecto marginal (p = 0,080; p = 0,045 antes del desarme), pero al
  separar Δlog deuda nominal y Δlog base en la misma regresión la deuda no aporta (p = 0,80/0,82): el efecto, débil,
  es de la base (más emisión, tasa real algo más baja).
- 2002–2019 con tasa real: nivel +0,22 (p = 0,045) y diferencias −0,85 (p = 0,014), signos contradictorios.

**Conclusión:** con la tasa que pide el modelo, la deuda remunerada no eleva el costo real del financiamiento en
ninguna muestra ni definición del shock. Refuerza la conclusión de H1. Incorporado al paper (§5.1 y tres filas de la
Tabla A de H1).

## Gaps conocidos

**Gap conocido, no resuelto (afecta la versión "ideal" del proxy):** el proxy "ideal" del plan (LELIQs+Pases / activos del sistema bancario vs. crédito privado/PIB) requiere PIB, que está congelado desde 2024-Q4 (ver memoria del proyecto y `../plan_trabajo_restante.md` §1). Mientras tanto se usa la versión simplificada sin PIB.
