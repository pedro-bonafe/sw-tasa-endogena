# Hallazgos — H9 (simetría / *crowding in*)

Bitácora de H9, con el mismo formato que `../H1/hallazgos.md` y `../H2/hallazgos.md`. Diseño
completo en `plan_trabajo_crowding_in.md`.

---

## 2026-12-01 — Estudio de eventos agregado mensual 2022–2026 (`estudio_eventos_agregado.ipynb`)

**Qué es y qué no es:** es la versión agregada del eslabón 1 (deuda pública en bancos → crédito
privado). Sirve como motivación y línea de base, **no identifica**: en una sola serie no hay efectos
fijos de tiempo que absorban la desinflación, la remonetización ni la salida del cepo de abr-2025.
Tablas en `resultados/h9_*.csv`; figura en `../../proyecto_final_macro3/figuras/fig_h9_estudio_eventos.png`.

**Datos:** $y_t=100\log$ `prestamos_sector_privado_real_ipc_empalmado` (real per cápita, mismo
deflactor que H2). Controles: `inflacion_mensual` y $100\log$ `emae_desestacionalizado`. Muestra
ene-2022 → may-2026, n=53 (el EMAE pone el límite). Newey-West con 6 rezagos.

**1. Series de tiempo interrumpidas, quiebres de nivel y pendiente en dic-2023 y jul-2024**
(coef. en puntos log; p_nw entre paréntesis):

| | (1) sin controles | (2) inflación | (3) infl. + EMAE | (4) (3) + $y_{t-1}$ |
|---|---|---|---|---|
| nivel dic-23 | −14.2 (0.045) | −25.0 (0.035) | −17.8 (0.17) | −13.7 (0.049) |
| pendiente dic-23 | −0.6 (0.77) | +2.6 (0.44) | +1.6 (0.63) | **+3.2 (0.027)** |
| nivel jul-24 | **+39.8 (0.003)** | **+35.8 (0.007)** | **+30.4 (0.048)** | +5.8 (0.59) |
| pendiente jul-24 | +4.4 (0.030) | +1.4 (0.63) | +1.8 (0.57) | −2.4 (0.089) |

Efecto total implícito de (3) respecto de la tendencia previa sin quiebres: −18 en dic-23 y −8 en
jun-24 (ninguno significativo); +24 en jul-24 (p=0.03); +41 en dic-24, +62 en jun-25, +82 en dic-25 y
+99 en may-26 (todos p<0.01). Estos números extrapolan la tendencia 2022–2023, así que comparten el
sesgo del contrafactual "con tendencia" de abajo.

**2. Estudio de eventos contra un contrafactual.** Se estima en ene-2022 → may-2023 y se dejan
jun → nov-2023 como placebo:

- **Pre-tendencia limpia:** 0 de 6 meses de placebo fuera de la banda del 95 % con los dos
  contrafactuales (desvío medio +2.3 y +0.3 puntos log).
- **Corto plazo negativo:** el desvío es negativo y significativo entre ene/feb y abr/jun-2024. Es la
  devaluación de dic-2023 más el pico de inflación, que el control mensual de inflación no alcanza a
  absorber.
- **Después de jul-2024, crédito por encima de los dos contrafactuales.** Desvío en puntos log:

| | dic-24 | jun-25 | dic-25 | may-26 | significativo desde |
|---|---|---|---|---|---|
| Contrafactual con tendencia | +65 | +96 | +115 | +119 | jul-2024 |
| Contrafactual sin tendencia | +13 | +32 | +39 | +38 | mar-2025 |

**Lectura:**

1. **La dirección (*crowding in*) es robusta; el tamaño no está identificado.** Va de ≈+38 a ≈+119
   puntos log según el contrafactual. El que tiene tendencia extrapola 30 meses la caída de 2022–2023
   y casi seguro exagera. El que no tiene tendencia es la cota conservadora (≈+46 % sobre lo que
   explican la inflación y el EMAE).
2. **La fecha del giro es ambigua.** Con el rezago de la dependiente (4), el cambio se atribuye a la
   pendiente desde dic-2023 y no al salto de jul-2024. Con siete meses entre los dos eventos, la serie
   agregada no los separa.
3. **El EMAE es un control malo en potencia** (el crédito → actividad es el eslabón 2). Sin controles,
   el salto de jul-2024 es más grande (+39.8), así que controlar por EMAE probablemente se come parte
   del efecto.
4. **Coherente con H2** (`../H2/hallazgos.md`, 2026-12-01): bajo `cepo_ii+bandas` el crédito responde
   a la *cantidad* de deuda remunerada y no a la tasa real. Las tasas reales subieron con el desarme y
   aun así el crédito creció.

**Próximos pasos:**

1. **Tratamiento consolidado:** reemplazar los quiebres fechados por la deuda pública en pesos en
   manos de bancos (BCRA + Tesoro: LEFI, LECAP) sobre depósitos. Hace falta bajar el stock de LEFI y
   las tenencias por emisor (plan, Fase 1).
2. **Diseño por banco** (balances mensuales banco por banco, exposición nov-2023): el núcleo de H9.
3. **Placebo de fecha:** mover los quiebres a fechas falsas de 2022–2023 y comparar la distribución.

## 2026-12-01 (misma sesión) — Diseño banco por banco: no hay *crowding in* entre bancos (`estudio_eventos_bancos.ipynb`)

Cubre los pasos 1 y 2 de la entrada anterior. Datos: balances mensuales por entidad del BCRA
(`../datos/bcra/descargar_balances_entidades.py` → `../datos/paneles/panel_bancos_mensual.csv`,
ene-2021 a ago-2026, 81 entidades). Validación contra el agregado del panel: LELIQ+NOTALIQ y préstamos
calzan; los pases de los bancos (cuenta 141144) son menores que los pases pasivos totales del BCRA,
porque estos incluyen contrapartes no bancarias. Tablas: `resultados/h9_bancos_*.csv`. Figuras:
`fig_h9_composicion_activo.png` y `fig_h9_bancos_estudio_eventos.png`.

**Tratamiento consolidado (agregado del sistema, % del activo):**

| | nov-23 | mar-24 | jun-24 | ago-24 | jun-25 | ago-26 |
|---|---|---|---|---|---|---|
| Deuda BCRA (LELIQ, NOTALIQ, pases) | 22.2 | 21.6 | 9.2 | 0.0 | 0.0 | 0.0 |
| Títulos públicos en pesos (incl. LEFI) | 10.2 | 21.1 | 31.1 | 34.0 | 26.2 | 25.7 |
| **Deuda pública total** | **32.4** | 42.6 | 40.4 | 34.0 | 26.2 | **25.7** |
| Préstamos al sector privado | 28.0 | 22.2 | 26.0 | 30.6 | 41.6 | 45.0 |

La deuda cambió de emisor (primero sube la del Tesoro), pero desde mediados de 2024 la deuda pública
total en el balance bancario sí baja, unos 7 pp. Las LEFI se registran mayormente en las cuentas
genéricas de títulos públicos, no en las propias (121091–3).

**Diseño:** 61 entidades (panel balanceado ene-22..ago-26, sin balances atrasados, crédito ≥5 % del
activo). Exposición $E_b$ = (LELIQ + NOTALIQ + pases BCRA) / activo en nov-23: media 22 %, rango
0–65 %. Efectos fijos de banco y mes, y controles de nov-23 (tamaño, capital, depósitos/activo,
crédito/activo, público) × mes. Errores agrupados por banco.

**DiD por tramo, por un desvío de exposición (ponderado por activo), cambio vs. promedio pre:**

| Dependiente | dic-23..jun-24 | jul-24..jun-25 | jul-25..ago-26 |
|---|---|---|---|
| Deuda BCRA (pp activo nov-23) | −0.4 | **−11.3** (p<0.001) | **−11.5** (p<0.001) |
| Títulos del Tesoro (pp) | −0.5 | +3.8 (0.29) | +1.7 (0.48) |
| Deuda pública total (pp) | −0.9 | **−7.5** (0.014) | **−9.9** (p<0.001) |
| **Crédito privado (pp)** | −0.2 [−2.1, +1.8] | **−1.8 [−5.2, +1.6]** | −1.7 [−7.6, +4.2] |
| Log crédito privado real | −4.7 (0.25) | −7.7 (0.10) | −7.2 (0.23) |
| Depósitos (pp) | −1.4 | −6.3 (0.18) | **−11.7** (0.030) |

Sin ponderar da lo mismo (crédito en pp: +0.1, +1.2, +2.6, todos con p>0.6). Robustez (exposición
sobre depósitos, sin bancos públicos, sin los 5 más grandes) y split empresas/familias: nada
significativo.

**Lectura:**

1. **La primera etapa funciona:** los bancos más expuestos perdieron su deuda BCRA y solo la
   reemplazaron en parte con deuda del Tesoro, así que se les liberó balance (−7.5 a −10 pp).
2. **Ese espacio no fue a crédito.** Con ponderación por activo, el intervalo de jul-24..jun-25
   descarta un traspaso a crédito mayor a ~20 % del espacio liberado. Lo que cayó fueron los
   **depósitos**: los bancos expuestos se achicaron. Es coherente con que fondeaban LELIQ y pases con
   plazos fijos remunerados, que se fueron cuando desapareció el activo que los pagaba.
3. **La expansión del crédito 2024–26 fue común a todos los bancos** (la absorben los efectos fijos
   de mes). Es demanda/macro (desinflación, remonetización), no una reasignación desde los balances
   que se liberaron. Esto **contradice el canal de cantidad de H9** como está planteado, y explica por
   qué el resultado de H2 §7.1 (crédito ← stock en `cepo_ii+bandas`) desaparece fuera del episodio:
   en el agregado, el desarme coincide con esos shocks comunes.
4. **Límites:** 61 entidades; series en log ruidosas antes del tratamiento; $E_b$ es en parte
   endógena (en 2022–23 los bancos rotaron de títulos del Tesoro a LELIQ). El diseño identifica efectos
   *relativos* entre bancos: si el desarme subió el crédito de todos por igual (por ejemplo, vía tasas
   o expectativas), eso no se ve acá.

**Próximos pasos:**

1. Llevar al director: **resultado nulo a nivel banco, con primera etapa fuerte**. Por la regla del
   plan (§6, riesgos), es un resultado en sí mismo: el *crowding in* agregado no se explica por los
   balances liberados.
2. Corroborar el canal de depósitos: separar plazo fijo y vista, y mirar la tasa pasiva por banco.
3. Exposición alternativa con promedio 2023 (en vez de nov-23) para atenuar la endogeneidad de la
   rotación Tesoro → LELIQ.

## 2026-12-01 (misma sesión) — Canal de fondeo y exposición alternativa (`estudio_eventos_bancos.ipynb` §7–§8)

Nuevas variables en el panel por banco (`descargar_balances_entidades.py`): depósitos privados en
pesos a plazo / a la vista, depósitos en moneda extranjera e intereses por plazo fijo en pesos (para
una tasa pasiva implícita). Escala verificada: plazo fijo privado en pesos = 13.2 billones en
nov-23; TNA implícita mediana ~106–175 % en 2023 y ~50 % a fines de 2024. Tablas:
`resultados/h9_bancos_fondeo.csv` y `resultados/h9_bancos_exposicion_alternativa.csv`.

**1. ¿Qué depósitos perdieron los bancos expuestos?** (DiD por tramo, por desvío de exposición nov-23,
ponderado por activo, pp del activo de nov-23)

| | dic-23..jun-24 | jul-24..jun-25 | jul-25..ago-26 |
|---|---|---|---|
| Plazo fijo en pesos | −0.4 | −1.6 (0.30) | −1.4 (0.48) |
| Vista en pesos | +0.6 | −3.0 (0.17) | **−4.5** (0.019) |
| Moneda extranjera | −0.5 | −0.8 | −2.9 (0.27) |
| Sector público y financiero | −1.1 | −0.7 | **−2.6** (0.044) |
| Tasa pasiva implícita vs. mediana (pp de TNA) | +0.5 | +1.4 (0.40) | +2.7 (0.081) |

**La hipótesis de "se fueron los plazos fijos remunerados" se descarta.** Los bancos expuestos no
perdieron plazo fijo en pesos ni bajaron su tasa pasiva más que el resto (si algo, la subieron). La
caída de depósitos está en **vista**, **sector público** y algo de moneda extranjera.

**2. Exposición alternativa (promedio ene-nov 2023 y promedio 2022), ponderado por activo:**

| Exposición | Dependiente | dic-23..jun-24 | jul-24..jun-25 | jul-25..ago-26 |
|---|---|---|---|---|
| nov-23 | crédito privado (pp) | −0.2 | −1.8 (0.29) | −1.7 (0.57) |
| 2023 | crédito privado (pp) | +1.4 | −2.6 (0.13) | −6.0 (0.10) |
| 2022 | crédito privado (pp) | +3.0 (0.027) | −3.4 (0.07) | **−11.8** (0.003) |
| 2022 | log crédito real | +4.0 | −8.3 (0.10) | **−17.1** (0.004) |
| nov-23 / 2023 / 2022 | deuda pública total (pp) | | −7.5 / −13.2 / −14.4 | −9.9 / −17.1 / −17.4 (todas p<0.02) |
| nov-23 / 2023 / 2022 | depósitos (pp) | | −6.3 / −10.5 / −14.9 | −11.7 / −16.9 / −24.2 (todas p<0.03) |

Solo bancos privados: crédito nulo con nov-23 (+0.6) y 2023 (+0.8); −11.7 (p=0.087) con 2022. Los
depósitos caen también entre privados (−13 a −28 pp desde jul-25).

**Lectura:**

- Con ninguna definición de exposición aparece *crowding in*. Con exposiciones más predeterminadas
  (2022), el signo del crédito es **negativo**: los bancos históricamente cargados de deuda del BCRA
  prestaron relativamente menos después del desarme.
- El patrón robusto es **la pérdida de depósitos (vista y sector público)**, también entre privados.
  Por qué se fueron esos depósitos (ajuste fiscal, migración a billeteras o FCI) queda abierto.
- La exposición de 2022 tiene un pre-trend leve en el primer tramo (+3.0 pp, p=0.027). Tomar la
  versión de 2022 como robustez, no como especificación principal.

**Estado de H9 (eslabón 1):** resultado nulo o negativo a nivel banco, con primera etapa fuerte. El
*crowding in* agregado de 2024–26 no se explica por los balances liberados por el desarme. Esto va al
director tal cual.

**Próximos pasos:**

1. Llevar al director la síntesis H2 + H9: canal de tasa sobre la inversión (H2) sí; canal de
   cantidad sobre el crédito, a nivel banco, no.
2. Si se quiere seguir con H9: descomponer los depósitos a la vista que se fueron (cuenta sueldo vs.
   cuentas corrientes de empresas) y cruzar con la expansión de las billeteras/FCI money market.
3. Eslabones 2–3 (crédito → actividad → recaudación) pierden prioridad: sin eslabón 1 identificado a
   nivel banco, solo quedan como descripción agregada.

## 2026-12-02 — Reasignación entre bancos: ¿el DiD subestima un canal de cantidad a nivel sistema? (`estudio_eventos_bancos.ipynb` §9)

Pregunta: si los depósitos que perdieron los bancos expuestos se fueron a los no expuestos y esos prestaron
más, el grupo de control está contaminado (SUTVA) y el DiD relativo podría esconder un canal de cantidad a nivel
sistema. Mismo panel (61 entidades, ene-22..ago-26), exposición de nov-23, efectos fijos, controles × mes,
ponderación por activo y errores agrupados que la Tabla 2 del paper. Tablas:
`resultados/h9_bancos_reasignacion_{did,terciles,regresion}.csv`. Figura:
`../../proyecto_final_macro3/figuras/fig_h9_reasignacion.png`.

**1. Cocientes de fondeo (DiD por tramo, por desvío de exposición):**

| Dependiente | dic-23..jun-24 | jul-24..jun-25 | jul-25..ago-26 |
|---|---|---|---|
| Crédito / depósitos (pp) | −0,9 [−5,1; +3,4] | −1,7 [−6,0; +2,6] | +1,7 [−3,4; +6,7] |
| Crédito / (depósitos + PN) (pp) | −0,3 | −0,9 | +0,9 |
| 100·log depósitos reales | −0,3 | −6,6 | −14,7 (p=0,11) |
| 100·log crédito real | −4,7 | −7,7 (p=0,10) | −7,2 |

Los cocientes se estiman en las 48 entidades con depósitos ≥ 40 % del activo en nov-23 (98,3 % del activo de la
muestra). Las financieras de automotrices (Mercedes-Benz, Toyota, RCI, FCA, etc.) casi no captan depósitos y
su cociente llega a miles o millones de puntos; con ellas adentro el intervalo era de ±19.000 pp. Mediana del
cociente en nov-23: 38 %. **Ningún cociente se mueve**: los expuestos no usaron el balance liberado para prestar
más allá de su fondeo.

**2. Participación por tercil de exposición en el total del panel (%):**

| | Tercil | nov-23 | jun-25 | ago-26 | Δ nov-23→ago-26 |
|---|---|---|---|---|---|
| Depósitos | bajo (0–12 % de E) | 11,4 | 13,4 | 13,5 | +2,1 |
| | medio (12–29 %) | 62,0 | 66,0 | 67,8 | +5,8 |
| | alto (32–65 %) | 26,6 | 20,5 | 18,7 | **−7,8** |
| Crédito | bajo | 14,7 | 15,5 | 14,9 | +0,2 |
| | medio | 64,4 | 67,3 | 68,0 | +3,6 |
| | alto | 20,9 | 17,2 | 17,2 | **−3,7** |

Hubo reasignación, pero **en contra** de los expuestos: el tercil alto pierde depósitos y crédito, y lo gana
sobre todo el tercil medio. El tercil bajo gana depósitos pero casi nada de crédito. La pérdida de crédito del
tercil alto ocurre entre dic-23 y mar-24; la de depósitos, sobre todo desde jul-24.

**3. ¿El crédito siguió al fondeo?** Entre bancos, Δ crédito (pp del activo de nov-23, nov-23→ago-26) sobre Δ
depósitos: **0,49** (EE 0,08, p<0,001, R² = 0,45, ponderado). Agregando la exposición, el coeficiente de
depósitos no cambia (0,49) y el de exposición es nulo (−0,1, p = 0,95). Sin ponderar: 0,18 (n.s.). Por tercil
(ponderado): bajo +26,2 pp de depósitos y +29,9 de crédito; medio +26,9 y +34,3; alto −5,8 y +16,1.

**Qué cambia para la conclusión del paper:**

- Se sostiene: **"no hubo reasignación hacia los bancos liberados"**. El fondeo se fue de los bancos expuestos y
  su crédito lo siguió; condicionando en depósitos, haber tenido LELIQ y pases no suma crédito.
- **No** se puede afirmar a secas "no hubo canal de cantidad": el DiD es relativo y el control recibió
  depósitos (SUTVA no se cumple). Pero el movimiento va en la dirección opuesta a la que escondería un canal de
  cantidad: no hay indicio de que el balance liberado se haya convertido en crédito en otro lado. La frase
  defendible para el paper es **"el crédito siguió a los depósitos, no al balance liberado"**.
- Advertencia de composición: el tercil alto está dominado por Provincia de Buenos Aires, Ciudad, Credicoop e
  Hipotecario, y el medio por el Nación y los grandes privados. Parte de la caída de depósitos del tercil alto
  son depósitos del sector público (§7), que bajaron con el ajuste fiscal.

## 2026-12-10 — Inferencia con pocos bancos, depósitos a la vista y descomposición agregada (`estudio_eventos_bancos.ipynb` §11–§12, `estudio_eventos_agregado.ipynb` §4)

**1. Inferencia (§11).** Sobre las cuatro dependientes principales de la Tabla 2 (ponderadas por activo). Tabla:
`resultados/h9_bancos_inferencia.csv`.

| Dependiente | Tramo | Coef. | p agrupado | p permutación (999) | p wild bootstrap (1.999) |
|---|---|---|---|---|---|
| Crédito (pp) | dic-23..jun-24 / jul-24..jun-25 / jul-25..ago-26 | −0,2 / −1,8 / −1,7 | 0,87 / 0,29 / 0,57 | 0,88 / 0,27 / 0,69 | 0,86 / 0,29 / 0,56 |
| 100·log crédito real | ídem | −4,7 / −7,7 / −7,2 | 0,25 / 0,10 / 0,23 | 0,13 / 0,05 / 0,27 | 0,26 / 0,13 / 0,22 |
| Depósitos (pp) | ídem | −1,4 / −6,3 / −11,7 | 0,72 / 0,18 / 0,030 | 0,46 / 0,08 / 0,032 | 0,71 / 0,19 / 0,025 |
| Deuda pública total (pp) | ídem | −0,9 / −7,5 / −9,9 | 0,84 / 0,014 / <0,001 | 0,73 / 0,005 / 0,001 | 0,84 / 0,019 / <0,001 |

Placebo de fecha (solo ene-22..nov-23, tratamiento ficticio en cada mes de jun-22 a jun-23): **0 de 52**
coeficientes con p<0,05 (`resultados/h9_bancos_placebo_fecha.csv`). Implementación por Frisch-Waugh-Lovell
(QR con pivoteo); reproduce exactamente `did_tramos`. Los errores agrupados con 61 bancos no exageran la precisión.

**2. ¿Qué depósitos a la vista? (§12).** Detalle por cuenta para nov-22, nov-23, jun-24, jun-25 y ago-26
(`../datos/bcra/descargar_depositos_detalle.py` → `../datos/bcra/depositos_detalle_entidades.csv`; no toca el
panel). Diferencia larga entre bancos sobre la exposición y los controles de nov-23, ponderada, HC1 (57–60
entidades). Por desvío de exposición, nov-23 → ago-26 (pp del activo de nov-23): cuentas corrientes privadas −3,7
(p=0,19); caja de ahorros −0,4; cuenta sueldo +0,0; otras vista −0,0; plazo fijo privado +0,1; vista sector público
−0,8; plazo sector público −1,3. Placebo nov-22 → nov-23: todo n.s. La pérdida de vista está casi entera en
**cuentas corrientes (empresas)**; el tercil alto no perdió cuentas sueldo pese a que eran el 30 % de su vista.
Con cinco meses la diferencia larga tiene menos potencia que el DiD mensual de §7 (vista −4,5, p=0,019). El cruce
con FCI *money market* y billeteras no se hizo: la API del BCRA no publica esos saldos.

**3. Remonetización e intermediación (agregado §4).** Identidad $\Delta\log C=\Delta\log D+\Delta\log(C/D)$ sobre
la suma de los balances, deflactada por IPC (`resultados/h9_descomposicion_credito.csv`,
`fig_h9_descomposicion_credito.png`).

| Ventana | Δ log crédito | Remonetización | Intermediación | C/D |
|---|---|---|---|---|
| nov-23 → piso (feb-24) | −24,8 | −2,4 | −22,4 | 44,7 % → 35,7 % |
| feb-24 → ago-26 | +92,1 | +25,0 | +67,1 | 35,7 % → 69,8 % |
| nov-23 → ago-26 | +67,3 | +22,6 | +44,7 | 44,7 % → 69,8 % |

Dos tercios de la recuperación son intermediación (más crédito por peso depositado), no remonetización, y buena
parte del aumento real de depósitos es en moneda extranjera (+9,6 de +12,3 billones de pesos de nov-23 entre nov-23
y ago-26). **Matiza la frase del paper** ("más compatible con la desinflación y la remonetización"): el término
dominante es el que comparten un canal de cantidad común a todos los bancos y una recuperación de la demanda de
crédito, y el diseño por banco no los separa.

---

## 2026-12-22 — Corrección del deflactor de los stocks reales

**Qué pasó:** `armonizar_datos.py` tomaba el último dato diario del stock real. Cuando el último día hábil no era fin de mes, ese
dato llevaba el IPC del mes anterior e inflaba el crédito real en 1+π. Afectaba 95 meses y 36 trimestres del crédito. Ahora el
stock se deflacta con el IPC y la población del propio período. Los números de la entrada del 2026-12-01 quedan como registro.

| | (1) | (2) | (3) | (4) |
|---|---|---|---|---|
| nivel dic-23 | −23.4*** | −21.4** | −13.7 | −4.8* |
| pendiente dic-23 | +1.3 | +0.7 | −0.2 | +1.4** |
| nivel jul-24 | +36.5*** | +37.2*** | +31.5** (p=0.021) | −1.4 |
| pendiente jul-24 | +2.4* | +3.0 | +3.3 | −1.9*** |
| Durbin-Watson | 0.63 | 0.64 | 0.66 | 2.35 |

| Desvío (puntos log) | dic-24 | jun-25 | dic-25 | may-26 | Significativo desde | Placebo fuera de banda |
|---|---|---|---|---|---|---|
| Con tendencia | +54.8 | +86.3 | +101.4 | +105.1 | jul-2024 | **3 de 6** |
| Sin tendencia | +10.3 | +31.2 | +36.8 | +35.2 | feb-2025 | 0 de 6 |

**Qué cambia:** el contrafactual con tendencia deja de pasar su placebo. El ruido del deflactor ensanchaba la banda y tapaba
autocorrelación (DW de 1.25–1.28 a 0.63–0.66). El efecto total de (3) en jul-24 baja de +24 (p=0.03) a +16.2 (p=0.12).
**Qué no cambia:** el signo y el momento del giro; el diseño por banco, que no usa esta serie.
