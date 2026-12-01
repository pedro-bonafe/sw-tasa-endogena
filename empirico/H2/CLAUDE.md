# CLAUDE.md — empirico/H2/

**Hypothesis:** the interest rate depresses investment/activity, and through that channel the
deficit — $d_t = \bar d + \gamma\, r_t$. Predicts $\gamma>0$: higher rate/remunerated debt
predicts lower investment (FBKF), lower tax collection, higher deficit. Full context in
`../plan_empirico.md` §1 (Etapa 1) and `../plan_trabajo_restante.md` §3.2.

**Status (2026-12-01): rate channel found — see `analisis_tasa_real.ipynb` and the 2026-12-01
entry in `hallazgos.md`.** With the ex-ante real rate (BADLAR TEA deflated by REM 12m) as the
shock, the FBKF coefficient is **negative** (H2's predicted sign): pooled −5.6 % of mean per SD
(p_nw=0.011, n=60), robust to the 5 confounders, same-sample, joint-with-stock, ex-2020 and RLM.
The stock keeps its positive sign — it's a separate channel, not a contradiction. With private
credit as the dependent, the channel is regime-dependent: price (rate) pre-2019, quantity
(stock) under `cepo_ii+bandas`. All p-values there are Newey-West (4 lags). Tables in
`resultados/`, paper figures in `../../proyecto_final_macro3/figuras/fig_h2_*.png`.
Data caveats found: **REM gap sep-2012 → may-2016** (no ex-ante rate there; don't fill
silently), and **`ell_t_percapita` divides by population twice** (`ell_t_bcra_real_*` is
already per capita) — kept in v1/replication for exactness, fix in the final version.

**History — first formal specification run (2026-09-27), see `analisis_datos.ipynb`.** Earlier, only exploratory (non-regression) plots existed in
`../H1/analisis_datos_completo.ipynb` §2: levels of a simplified crowding-out proxy
(`ell_t_bcra_real / prestamos_sector_privado_real`) vs. FBKF real moved in the same direction
almost everywhere (opposite of what H2 predicts), attributed there to a shared long-run trend
rather than causality.

**The first real local projection (lags + controls + standardization) confirms the same
wrong sign, and — unlike H1 — it is not a between-regime artifact.** `ell_t_percapita_lag1`
on FBKF, controlling for `fbkf_lag1` + `emae_desestacionalizado` + `itcrm`: pooled
coef=+0.0019 (p<0.001, n=75, 2006-2024); split by regime, `post_default+cepo_i+flotacion`
(n=53) coef=+0.0011 (p=0.0009) and `cepo_ii+bandas` (n=22) coef=+0.0030 (p=0.0022) — same
positive sign, significant in both. `Durbin-Watson=1.37`, not fully resolved.

**Confound search (2026-09-27, same session) — came back empty, unlike H1.** Tried 5
candidates (private credit contemporaneous/lagged, linear trend, EMBI, VIX+Fed funds) × 3
samples (pooled + 2 regime splits) = 15 specs; the positive coefficient never disappears
(stays between +0.0008 and +0.0036, always significant). Reverse causality (does past
activity predict future debt growth, i.e. procyclical sterilization?) tested and not
supported — if anything the opposite (`fbkf_lag1` coef negative on `ell_t_percapita`,
p=0.022). Outlier robustness (RLM) confirms the sign and significance (coef=0.00153,
p=0.0001), residual skew/kurtosis are moderate (0.79/0.99, nothing like H1's 140-390). **No
confound tried so far explains this away** — a genuinely different situation from H1, where
the FX gap resolved every spurious result. See `hallazgos.md`'s 2026-09-27 entries
(§1 and the confound-search follow-up) for full detail.

**Leading hypotheses, none tested yet:** (1) the crowding-out channel may work through the
*rate* (badlar/tasa_pases), not the debt *stock* — the next concrete test; (2) an untested
confound — capital-flow volume/access to debt markets, distinct from EMBI (which prices risk,
not flow volume); (3) a non-linear/threshold mechanism (connects to H6); (4) or the positive
sign is simply the finding, and needs to go to the thesis director rather than be explained
away further.

## Data already available

- Dependent: `fbkf_trimestral_real_ipc_empalmado` (or another deflator variant), in
  `../datos/paneles/panel_trimestral.csv`.
- Variable of interest: `badlar_bancos_privados_tna` or `ell_t_bcra_real_*`.
- Controls: `poblacion_trimestral` (already used for per-capita); `emae_original`/
  `emae_desestacionalizado` as the PIB substitute (classic quarterly PIB frozen since
  2024-Q4). **`itcrm` (real multilateral exchange rate, 2026-09-27):** built and in all three
  panels — `dolar_informal`/`dolar_ccl`-style static-Excel source
  (`bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/ITCRMSerie.xlsx`, same pattern as
  IPMP), 1997-2026, no gaps. Use this instead of `tipo_cambio_mayorista_referencia` (nominal)
  wherever the spec calls for a *real* exchange rate control. See
  `../datos/externas/metodologia_datos_externos.md` §11 for how it was built.
- The "ideal" crowding-out proxy from `plan_empirico.md` (LELIQs+Pases share of bank assets vs.
  crédito privado/PIB) is blocked until PIB unfreezes — see `../CLAUDE.md`'s known-gaps
  section; `emae_original`/`emae_desestacionalizado` can substitute for now.

## Lessons carried over from H1 (apply from the start, don't rediscover)

- Standardize all regressors (z-score) before running OLS — the scale mismatch between a
  per-capita real stock (~1e-10) and a rate (tens) blows up the condition number otherwise.
- Add a lag of the dependent variable as a control — resolves most daily/quarterly
  autocorrelation in one step; check Durbin-Watson before trusting any p-value.
- Split by `regimen` sub-sample before believing a pooled-sample result — a pooled
  "significant" coefficient can be a between-regime level artifact, not a real relationship.
  H1 lost its headline result this way twice.
- Watch for "bad controls": don't control for a variable that is itself part of the causal
  channel or another candidate measure of the same underlying concept (e.g. controlling for
  `riesgo_pais_embi` while testing whether debt affects `badlar` — both are candidate measures
  of $r_t$). For H2, this likely means: don't control for FBKF's own drivers if they're part
  of the crowding-out channel itself.
- Prefer a shock defined as a *change* (first difference), not a level, when running the
  $h=1..H$ horizon loop — level-shock local projections with a persistent regressor produce a
  spurious-looking monotonically growing coefficient across horizons (shared persistence, not
  amplifying causality). Confirm with both definitions before trusting a horizon pattern.
- RLM (outlier-robustness) and Newey-West (HAC, autocorrelation-robustness) answer different
  questions — check both, neither substitutes for the other.
- Check any new control's actual date coverage before using it (`dolar_ccl` only from 2017 vs.
  `dolar_informal` from 2002 — cost H1 an entire round of premature conclusions).

**Update (2026-12-01, same day, notebook §5–§8):**
- **Population fix:** `ell_t_pc` (= `ell_t_bcra_real_ipc_empalmado`, no second division)
  changes nothing.
- **FBKF deflator matters:** the three consumer-price-deflated FBKF series correlate only
  0.15–0.23 with `fbkf_trimestral_real_deflactor_indec`, the true real investment. With the
  INDEC deflator the stock's positive sign **disappears** in pooled and pre-2019 samples; v1's
  "wrong sign" was mostly the relative price of capital goods. The real-rate effect stays
  negative with all four deflators, and is sharpest with INDEC (p<0.001 everywhere). Proposed:
  INDEC-deflated FBKF as H2's main dependent.
- **Horizon LP h=0..8, shock in Δ:** the rate→FBKF (INDEC) channel survives and persists
  pre-2019. It is not detected in `cepo_ii+bandas` (n 22→14, low power).
- **Credit←Δstock in `cepo_ii+bandas`:** negative at all horizons, but **vanishes when cut at
  2023-Q4**. It is identified only by the 2024–26 unwind, so it belongs to H9, not H2.

## Next steps (priority order, from `hallazgos.md` 2026-12-01, second entry)

1. Take to the thesis director: (i) the INDEC deflator switch, and (ii) that the
   credit/quantity channel is H9 evidence, not H2.
2. If approved, re-run §3 (confounders) with INDEC-deflated FBKF as the main dependent.
3. Cover the REM gap with an alternative expectations measure (e.g. UTDT survey) as a separate
   robustness check, not as a fill.
