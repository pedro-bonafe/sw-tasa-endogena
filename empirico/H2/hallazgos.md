# Hallazgos — exploración empírica (`analisis_datos.ipynb`)

Bitácora de lo que se va encontrando al explorar `../datos/paneles/panel_trimestral.csv`
siguiendo `../plan_empirico.md`. Mismo formato que `../H1/hallazgos.md`: un hallazgo entra acá
cuando aporta algo para decidir cómo estimar H2, no cada gráfico de rutina.

---

## 2026-09-27 — Primera especificación formal (local projection, panel trimestral)

**Antes de arrancar:** se construyó `itcrm` (tipo de cambio real multilateral, control que
faltaba) — ver `../datos/externas/metodologia_datos_externos.md` §11 y `H2/CLAUDE.md`.

**Cobertura:** tras excluir `convertibilidad` y pedir sin nulos en `ell_t_percapita`, FBKF,
`emae_desestacionalizado` e `itcrm`: **n=75 trimestres, 2006-2024** (FBKF congelada desde
2024-Q4 corta la muestra ahí). Por régimen: `post_default` 23, `cepo_i` 16, `flotacion` 15,
`cepo_ii` 22, **`bandas` 0** (sin dato de FBKF/EMAE todavía en ese tramo).

**Especificación:** FBKF$_t$ ~ `ell_t_percapita_lag1` + `fbkf_lag1` + `emae_desestacionalizado`
+ `itcrm`, todos los regresores estandarizados, shock rezagado 1 trimestre (mismo diseño que
`modelo_h1_v4` de H1 §3).

**Resultado, sorprendente pero coherente con la exploración visual de H1 §2: el signo es
POSITIVO, no negativo.** `ell_t_percapita_lag1` da coef. estandarizado +0.0019 (p<0.001) en la
muestra agrupada — el signo opuesto al que predice H2 ($\gamma>0$ implica que más deuda
remunerada/tasa debería *bajar* la inversión). `emae` es significativo y positivo (esperable).
`itcrm` no es significativo (p=0.40) en esta primera pasada. `Durbin-Watson=1.37` — no
resuelto del todo (con solo ~75 observaciones un único rezago no alcanza a absorber toda la
inercia, a diferencia de H1 donde llegó a 2.17).

**A diferencia de H1, el resultado NO es un artefacto de la muestra agrupada.** Partido por
régimen: `post_default+cepo_i+flotacion` (n=53) coef=+0.0011, p=0.0009; `cepo_ii+bandas`
(n=22, tasa administrada) coef=+0.0030, p=0.0022 — mismo signo positivo, significativo en
ambos, incluso más grande en el régimen de tasa administrada. La partición por régimen (la
prueba que en H1 desarmó el resultado agrupado dos veces) acá no desarma nada.

**Interpretación provisoria, no una conclusión:** consistente con lo que H1 §2 ya había
anotado a nivel exploratorio (sin regresión formal) — deuda remunerada del BCRA y FBKF
comparten una tendencia de fondo (profundización financiera, recuperación real pos-crisis)
que ni `fbkf_lag1` ni `emae` alcanzan a absorber. No alcanza para descartar H2 ni para
confirmar el signo contrario — falta el mismo trabajo de buscar un confusor común explícito
que en H1 resolvió (para bien o para mal) cada resultado preliminar.

## 2026-09-27 (misma sesión) — Búsqueda de confusor común: no se encontró ninguno

Se probaron 5 candidatos a confusor (crédito privado real contemporáneo y rezagado, tendencia
lineal, EMBI, VIX+tasa Fed), cada uno en 3 muestras (pooled + 2 sub-muestras de régimen) — 15
especificaciones en total. **En ninguna desaparece el coeficiente positivo** de
`ell_t_percapita_lag1` sobre FBKF: se mantiene siempre positivo y significativo, entre +0.0008
y +0.0036 según la especificación. Muy distinto de H1, donde la brecha cambiaria mató la
significatividad de un saque.

**Chequeo de causalidad inversa:** ¿la actividad/inversión pasada predice más deuda futura
(esterilización procíclica)? No — `fbkf_lag1` predice **menos** `ell_t_percapita` al trimestre
siguiente (p=0.022, signo negativo), lo opuesto a esa hipótesis. `emae_lag1` no es
significativo (p=0.19). Descarta la explicación de causalidad inversa más obvia, sin sobre
interpretar un solo coeficiente marginal con n=75.

**Chequeo de robustez a outliers:** los residuos de `modelo_h2_v1` tienen skew=0.79 y
kurtosis=0.99 (moderados, muy lejos de los valores extremos de H1) y se concentran en 2020
(pandemia) y 2022-2024 (sin un evento puntual tan claro como en H1). RLM (Huber) da
coef=0.00153, p=0.0001 — confirma el signo y la significatividad, más chico que MCO pero no
desaparece.

**Síntesis: a diferencia de H1, acá la búsqueda de confusor no encontró nada que desarme el
resultado.** No confirma H2 (que predice signo negativo) pero tampoco deja un camino obvio
para descartarlo como artefacto. Interpretaciones posibles, ninguna probada: (1) el mecanismo
de H2 puede operar vía la *tasa* (badlar/tasa_pases) y no vía el *stock* de deuda — el
próximo paso más directo; (2) un confusor no probado (flujos de capital/acceso a mercados de
deuda, distinto del EMBI que mide precio del riesgo, no volumen); (3) el mecanismo podría ser
no lineal (conecta con H6); (4) o el signo positivo es, sencillamente, el hallazgo — vale la
pena llevárselo al director antes de seguir buscando cómo hacerlo desaparecer. Ver notebook
§2/§2.1/§2.2 para código y outputs completos.

**Próximas líneas a explorar, en orden de prioridad actualizado:**
1. Repetir toda la búsqueda de confusor con `badlar_bancos_privados_tna` (o
   `tasa_pases_pasivos_1d`) en vez de `ell_t_percapita` como variable de interés — la prueba
   más directa de si el mecanismo es de tasa y no de stock.
2. Si el signo positivo se sostiene también con la tasa, comunicar el resultado al director tal
   cual: la evidencia disponible no apoya el signo que predice H2 en la forma lineal simple
   probada, y no se encontró un confusor que lo explique.
3. Considerar `prestamos_sector_privado_real` como variable dependiente alternativa (no solo
   control) — el plan lo sugiere como proxy de *crowding-out* más directo que FBKF.
4. Newey-West (HAC) sobre la especificación final antes de reportar cualquier p-valor con
   confianza — el `Durbin-Watson≈1.37-1.42` no está resuelto del todo.

## 2026-12-01 — Canal de tasa: con la tasa real ex ante el signo se da vuelta (`analisis_tasa_real.ipynb`)

Ataca los pasos 1, 3 y 4 de la lista anterior. Notebook nuevo `analisis_tasa_real.ipynb`; tablas
completas en `resultados/h2_*.csv`; figuras en `../../proyecto_final_macro3/figuras/`
(`fig_h2_tasa_real_exante.png`, `fig_h2_coeficientes.png`).

**Construcción del shock:** $r^{ex\,ante}_t = (1+\text{TEA}^{BADLAR}_t)/(1+\pi^{e,REM}_{12m}) - 1$,
con TEA $=(1+\text{TNA}\cdot30/365)^{365/30}-1$. Se calcula mensual, se promedia por trimestre (exige
3 meses) y los rezagos se arman sobre el índice completo antes de `dropna`. Rango: −15.6 % a +26.5 %
trimestral.

**Dos problemas de datos detectados al construirlo:**

- **Hueco del REM sep-2012 → may-2016** (`rem_ipc_mediana_12m` cubre 2004–ago-2012 y retoma en
  jun-2016). Sin tasa ex ante en ese tramo, la sub-muestra `post_default+cepo_i+flotacion` baja de
  n=53 a n=38 con FBKF. No se rellenó.
- **`ell_t_percapita` de v1 divide dos veces por población**: `ell_t_bcra_real_ipc_empalmado` ya es
  per cápita según `diccionario_variables_panel.csv`. Como el regresor está estandarizado, el efecto
  es marginal (un factor de crecimiento poblacional ~1 % anual). Se mantuvo igual para que la réplica
  fuera exacta, pero conviene corregirlo en la versión final.

**Réplica de v1 con Newey-West (4 rezagos):** coeficientes idénticos (+0.00188, n=75). El p-valor
agrupado pasa de <0.0001 (MCO) a **0.020 (NW)**; en las sub-muestras sigue en ≤0.0006. El signo
positivo del stock sobrevive a HAC.

**FBKF con la tasa real ex ante como shock: signo NEGATIVO, como predice H2.** Especificación base
(efecto de 1 desvío en % de la media de FBKF):

| Muestra | n | coef | p_nw | efecto |
|---|---|---|---|---|
| Agrupada 2006–2024 | 60 | −0.0016 | 0.011 | −5.6 % |
| Post-default + Cepo I + Flotación | 38 | −0.0007 | 0.015 | −2.9 % |
| Cepo II + Bandas | 22 | −0.0030 | <0.001 | −8.1 % |

Con los cinco confusores de la búsqueda anterior: en la agrupada y en `cepo_ii+bandas` el signo es
negativo y significativo con NW en **las seis especificaciones**. En `post_default+cepo_i+flotacion`
es negativo en las seis y significativo al 5 % en cuatro; se cae con EMBI (p=0.34) y queda en el
límite con VIX + Fed (p=0.051).

**No es un efecto de muestra ni de outliers:**

- Con la misma muestra para ambos shocks (n=60), el stock sigue en +0.0022 (p=0.024) y la tasa en
  −0.0016 (p=0.011).
- Con los dos en la misma regresión, ambos sobreviven en la agrupada (stock +0.0018 p=0.002; tasa
  −0.0014 p=0.018) y en `cepo_ii+bandas` (stock +0.0017 p<0.001; tasa −0.0021 p<0.001). En
  `post_default+cepo_i+flotacion` la tasa desaparece (p=0.70).
- Sin 2020: agrupada −0.0011 (p=0.012), B −0.0023 (p<0.001). RLM (Huber): −0.0016 (p<0.001).
- La correlación entre el stock y la tasa real es de solo −0.24: son canales distintos.

**Crédito privado real como dependiente (`prestamos_sector_privado_real_ipc_empalmado`):** el canal
depende del régimen. Ventana hasta 2026-Q2 (el EMAE pone el límite), especificación base:

| Muestra | stock: efecto (p_nw) | tasa real: efecto (p_nw) |
|---|---|---|
| Agrupada | −1.5 % (0.36) | −0.1 % (0.93) |
| Post-default + Cepo I + Flotación | **+6.1 % (<0.001)** | **−4.1 % (<0.001)** |
| Cepo II + Bandas (n=28) | **−6.0 % (0.003)** | +0.7 % (0.64) |

Con (b) tendencia, (c) EMBI y (c′) VIX + Fed se mantiene el patrón. La excepción es el stock en
`cepo_ii+bandas` con EMBI (p=0.088). Cortando en 2024-Q4 (comparable con FBKF) el patrón es el mismo.

**Interpretación:**

- **Inversión:** el *crowding out* de H2 opera por el **precio** (tasa real), no por la cantidad. El
  coeficiente positivo del stock que la búsqueda de confusores no logró desarmar no contradice H2:
  mide otra cosa, posiblemente la profundización financiera común.
- **Crédito:** antes de 2019 actúa el precio. Bajo `cepo_ii+bandas` (tasa administrada, represión
  financiera) actúa la **cantidad**: más deuda remunerada, menos crédito privado, y la tasa no
  importa. Es lo que anticipaba `../H9/CLAUDE.md` (problema 2) y conecta directamente con H9.
- **Agrupada:** en crédito no muestra nada porque los dos regímenes se cancelan, otra vez la lección
  de H1.

**Limitaciones:** el hueco del REM recorta la sub-muestra pre-2019; `cepo_ii+bandas` tiene n=22–28;
el Durbin-Watson con FBKF sigue en 1.2–1.6 (ahora los p-valores son HAC, pero la dinámica no está del
todo capturada); no se varió el deflactor de FBKF.

**Próximos pasos:**

1. Llevar al director la separación precio/cantidad: es el resultado más claro de H2 hasta ahora.
2. Corregir la doble división por población en `ell_t_percapita` y confirmar que no cambia nada.
3. Cubrir el hueco del REM con una medida alternativa de expectativas (p. ej. la encuesta UTDT), como
   robustez separada y no como relleno.
4. Proyecciones locales $h=1..H$ con el shock de tasa en primera diferencia (lección de H1).
5. Variar el deflactor de FBKF (pendiente desde v1).

## 2026-12-01 (misma sesión) — Población, deflactor y test de horizontes (`analisis_tasa_real.ipynb` §5–§8)

Cierra los pasos 2, 4 y 5 de la entrada anterior. Tablas: `resultados/h2_fbkf_deflactores.csv`,
`resultados/h2_proyecciones_locales.csv`. Figura: `fig_h2_proyecciones_locales.png`.

**Doble división por población (§5): corregida, no cambia nada.** `ell_t_pc` =
`ell_t_bcra_real_ipc_empalmado` tal cual (correlación 0.998 con la versión v1). FBKF agrupada:
+0.00188 → +0.00207 (p_nw 0.020 → 0.016); las sub-muestras quedan iguales. De acá en adelante
se usa `ell_t_pc`.

**Deflactor de la FBKF (§6): el hallazgo más importante de la tanda.** Especificación base,
efecto en % de la media por un desvío (p_nw):

| Deflactor | Shock | Agrupada | Post-default+Cepo I+Flot. | Cepo II+Bandas |
|---|---|---|---|---|
| IPC empalmado (v1) | tasa real | −5.6 % (0.011) | −2.9 % (0.015) | −8.1 % (<0.001) |
| IPC empalmado (v1) | stock | +7.0 % (0.016) | +4.4 % (<0.001) | +8.1 % (<0.001) |
| **Deflactor FBKF INDEC** | **tasa real** | **−4.6 % (<0.001)** | **−6.0 % (<0.001)** | **−6.5 % (<0.001)** |
| **Deflactor FBKF INDEC** | **stock** | −0.7 % (0.48) | +0.2 % (0.81) | +5.6 % (0.019) |

IPC oficial y CER dan lo mismo que el IPC empalmado. Las tres versiones deflactadas por precios al
consumidor correlacionan apenas 0.15–0.23 con la FBKF real de Cuentas Nacionales: miden inversión
nominal en unidades de consumo, así que mezclan cantidad con el precio relativo de los bienes de
capital (muy atado al tipo de cambio). **El "signo equivocado" del stock en v1 era en buena parte
ese precio relativo**: con la FBKF real de INDEC desaparece, salvo en `cepo_ii+bandas`. **La tasa real
sigue negativa y significativa con los cuatro deflactores.** Propuesta: adoptar la FBKF deflactada
por INDEC como dependiente principal de H2.

**Proyecciones locales h=0…8 con el shock en primeras diferencias (§7).** Este es el test que hundió
a H1. Especificación: $Y_{t+h}$ sobre $\Delta s_{t-1}$, $\Delta s_{t-2}$, $Y_{t-1}$, EMAE$_{t-1}$,
ITCRM$_{t-1}$, con Newey-West de $\max(4,h+1)$ rezagos.

| Dependiente ← shock (Δ) | Agrupada | Post-default+Cepo I+Flot. | Cepo II+Bandas |
|---|---|---|---|
| FBKF (IPC) ← tasa real | **negativo** h=3…8 | negativo solo en h=0 y h=5 | nada (n 22→14) |
| FBKF (INDEC) ← tasa real | nada | **negativo h=0…6 y h=8 (−2 % a −9 %)** | nada; h=8 positivo (n=14) |
| Crédito ← tasa real | nada | solo h=1 | nada |
| Crédito ← stock | nada | **positivo** h=0…5 | **negativo h=0…8 (hasta −16 %)** |

- **El canal de tasa sobre la inversión sobrevive al test de horizontes**, a diferencia de H1, pero
  no en todas partes. Es nítido y persistente antes de 2019 con la FBKF real de INDEC. En
  `cepo_ii+bandas` no se detecta, aunque con 14–22 observaciones la ausencia de evidencia dice poco.
- **El canal de cantidad sobre el crédito en `cepo_ii+bandas` depende de un solo episodio.** En Δ es
  negativo y significativo en los nueve horizontes. Pero **cortando en 2023-Q4 (antes del desarme)
  desaparece** (n 18→10; signos alternados, el único significativo grande es h=4 *positivo*). Lo
  identifica el desarme de LELIQ y pases 2024–2026, que es exactamente el evento de H9 y que en la
  serie agregada se confunde con la desinflación y la remonetización. No es evidencia independiente
  de H9.
- El shock en nivel reproduce el artefacto de H1 (coeficientes que crecen con $h$; p. ej.
  crédito ← nivel de tasa en `cepo_ii+bandas`, de +2 % a +27 %). No se usa.

**Estado de H2 tras esta tanda:** el resultado presentable es **tasa real ex ante → FBKF real
negativa**. Es robusto en el impacto (todas las muestras, deflactores y confusores) y persistente en
horizontes antes de 2019. El stock de deuda no tiene un efecto propio robusto sobre la inversión, y
sobre el crédito solo lo tiene a través del episodio 2024–2026, que pasa a H9.

**Próximos pasos:**

1. Llevar al director: (i) la adopción del deflactor INDEC y (ii) que el canal de cantidad sobre el
   crédito es H9, no H2.
2. ~~Re-correr las tablas de §3 (confusores) con la FBKF deflactada por INDEC como dependiente
   principal~~ — hecho el 2026-12-10, ver la entrada siguiente.
3. Cubrir el hueco del REM con una medida alternativa de expectativas (sigue pendiente).

## 2026-12-10 — Robustez con la FBKF deflactada por INDEC (`analisis_tasa_real.ipynb` §9)

El paper adopta la FBKF deflactada por su propio deflactor como dependiente principal y afirmaba que el
efecto de la tasa era robusto a confusores, a la misma muestra, sin 2020 y con RLM, pero esa batería (§3)
se había corrido con la FBKF deflactada por IPC. §9 la repite con `fbkf_trimestral_real_deflactor_indec`
y el stock corregido (`ell_t_pc`). Tabla: `resultados/h2_fbkf_indec_robustez.csv` → Tabla 6 del paper
(`tablas/tabA_robustez_h2.tex`).

| Especificación | Tasa: agrupada | 2006–19 | 2019–24 | Stock: agrupada | 2006–19 | 2019–24 |
|---|---|---|---|---|---|---|
| base | −4.6*** | −6.0*** | −6.5*** | −0.7 | +0.2 | +5.6** |
| + crédito privado | −5.5*** | −5.8*** | −7.4*** | −0.5 | +5.3*** | +9.4*** |
| + crédito rezagado | −4.7*** | −5.3*** | −7.3*** | −0.1 | +4.6*** | +7.1*** |
| + tendencia | −5.3*** | −5.1*** | −7.2*** | +3.3* | +5.4*** | +5.7** |
| + EMBI | −5.1*** | −6.5*** | −6.6*** | +0.1 | −1.0 | +6.3*** |
| + VIX + Fed | −5.0*** | −6.3*** | −5.5*** | −0.4 | +0.3 | +5.0** |
| sin 2020 | −3.8*** | −6.0*** | −4.2*** | −1.1 | +0.2 | +2.9** |
| deuda + tasa juntas | −4.9*** | −6.0*** | −5.3*** | −1.9 | −0.1 | +2.3 |
| RLM (Huber) | −4.6*** | −6.0*** | −6.9*** | −0.6 | +0.2 | +5.9** |

(efecto en % de la media por 1 desvío; estrellas con Newey-West, 4 rezagos; RLM con sus EE.)

- **Tasa real: negativa y significativa al 1 % en las 27 combinaciones** (p máx. 0.004), entre −3.8 % y
  −7.4 % de la media. Más robusta que con la FBKF por IPC (16/18 al 5 %): con el deflactor de INDEC ya no se
  cae con el EMBI antes de 2019.
- **Stock: nunca negativo y significativo.** Nulo en la base fuera de `cepo_ii+bandas`; se vuelve positivo
  antes de 2019 al controlar por crédito o tendencia; positivo en `cepo_ii+bandas` salvo con la tasa al lado.
  Estimado junto a la tasa no es significativo en ninguna muestra.
- "Misma muestra" coincide con la base para la tasa (toda observación con tasa tiene stock), por eso no
  figura en la tabla del paper.

## Gaps conocidos

**Gap conocido, no resuelto:** el proxy "ideal" de *crowding-out* del plan (participación de
LELIQs+Pases en activos del sistema bancario vs. crédito privado/PIB) sigue bloqueado por el
PIB congelado desde 2024-Q4 — se usa `emae_desestacionalizado` como sustituto, igual que en H1.

## 2026-12-10 — Tasa activa en vez de BADLAR (`analisis_tasa_real.ipynb` §10)

La BADLAR es una tasa pasiva y en buena parte de la muestra administrada. Se repite la batería de §9 (FBKF
deflactor INDEC, base + cinco confusores + sin 2020 + RLM, tres muestras) con la tasa real ex ante construida
igual pero sobre dos tasas activas de la API del BCRA (`../datos/bcra/descargar_tasas_activas.py` →
`../datos/bcra/tasas_activas_mensual.csv`; no toca los paneles): documentos a sola firma a tasa fija (id 1216) y
adelantos en cuenta corriente a tasa fija (id 1199). Tablas: `resultados/h2_tasa_activa.csv` y
`resultados/h2_tasa_activa_lp.csv`.

| Tasa (base, % de la media por desvío) | Agrupada (n=60) | A (n=38) | B (n=22) | Negativas y p<0,05 |
|---|---|---|---|---|
| BADLAR | −4,6 (p<0,001) | −6,0 (p<0,001) | −6,5 (p<0,001) | 24 de 24 |
| Documentos a sola firma | −3,6 (0,003) | −5,5 (p<0,001) | −5,7 (0,001) | 23 de 24 |
| Adelantos en cuenta corriente | −4,3 (p<0,001) | −6,2 (p<0,001) | −6,3 (p<0,001) | 24 de 24 |

La única excepción: documentos, sin 2020, Cepo II + Bandas (n=18): −2,3 %, p=0,14. Correlación entre las tres
tasas reales: 0,93–0,95. Proyecciones locales con shock en Δ: con las dos tasas activas la FBKF responde negativo en
h=0..6 antes de 2019 y nada en Cepo II + Bandas, igual que con la BADLAR.

**Lectura:** el canal de precio no depende de usar una tasa pasiva. La objeción de la consulta al profesor queda
respondida.

---

## 2026-12-22 — Corrección del deflactor de los stocks reales

Detalle del error en `../H9/hallazgos.md` y en `../datos/paneles/metodologia_limpieza_armonizacion.md` §8.2. En H2 solo cambia
el crédito como dependiente: tasa real 0.1 / −4.2*** / 1.4 y stock −2.1 / 5.4*** / −6.6*** (agrupada / hasta 2019 / 2019–2026,
% de la media por desvío estándar). La proyección local en el segundo cepo es negativa y significativa para h = 0…7 (antes 0…8),
con mínimo de −17.7 % en h = 4, y si la muestra se corta en 2023-T4 queda entre −2.5 y +0.9. La especificación base de la FBKF no cambia; las
que llevan crédito como control se mueven en décimas de punto (−5.5 → −5.7 % en la agrupada) sin cambiar de significancia al 5 %.
