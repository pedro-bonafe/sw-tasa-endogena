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
