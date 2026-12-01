# CLAUDE.md — empirico/H1/

**Hypothesis:** debt raises the interest rate / sovereign risk premium — $r_t = \bar r + \phi\,
b_{t-1}$. Predicts $\phi>0$: higher lagged remunerated-debt stock (BCRA LELIQs/Pases, plus
Treasury debt) predicts a higher domestic rate/spread today. Full context in `../plan_empirico.md`
§1 and the econometric strategy in `../plan_trabajo_restante.md` §3.1.

## Files

- `analisis_datos_completo.ipynb` — the full step-by-step working log (every dead end kept in:
  a badly-chosen scale factor, a `pct_change()` that breaks, a spurious regression, and how
  each was fixed). Read this to understand *why* a specification was rejected, not just that it
  was. **The only notebook** — `analisis_datos.ipynb` (a shorter/earlier duplicate) was
  confirmed on 2026-09-26 to add nothing beyond `modelo_h1_v4` and was deleted.
- `hallazgos.md` — the distilled findings only, dated log format, no step-by-step reasoning.
  Read this first for a fast catch-up; go to the notebook for the "why" behind a rejected
  approach. **Note:** the 2026-09-17 entries on regime-split (levels) and the Δℓ sub-samples
  originally had numbers that didn't reproduce from any saved code — corrected in place on
  2026-09-26, with the reconstructed values now backed by code+output in the notebook (§4.1-§4.4).

Reads `../datos/paneles/panel_{diario,mensual,trimestral}.csv`.

## Key panel columns

- Shock (deuda remunerada BCRA, real, per cápita): `ell_t_bcra_real_ipc_empalmado` (or the
  other two deflator variants) divided by `poblacion_interpolada`.
- Dependent variables tried: `badlar_bancos_privados_tna`, `riesgo_pais_embi`,
  `tasa_pases_pasivos_1d` — see status below. Whichever is the dependent, do **not** put the
  other two in as controls (same "bad control" issue as `riesgo_pais_embi`/`brecha_ccl` below).
- Controls: `fed_funds_rate`, `ipmp_general`, and (as of 2026-09-26) an FX-gap control —
  confirmed confound, see below. Use `brecha_blue_lag1 =
  dolar_informal/tipo_cambio_mayorista_referencia - 1` lagged one day, **not**
  `brecha_ccl_lag1`: `dolar_ccl` only exists from 2017-01-03 on (drops `post_default`/`cepo_i`
  entirely), while `dolar_informal` covers 2002-01-11 on and correlates 0.98 with `brecha_ccl`
  where both overlap — same confound, full coverage.
- Sub-sample: exclude `regimen == "convertibilidad"` (ℓ_t barely existed as a policy instrument
  then).

## Current status (as of the 2026-09-26 review, see `hallazgos.md` for full detail)

**With `riesgo_pais_embi` as a contemporaneous control: weak/no robust evidence of φ>0 with
BADLAR as the dependent variable**, once regime sub-samples or a variation-based shock
definition are used instead of pooled levels:

- Pooled-levels daily local projection (h=1) with a `badlar_lag1` control: `ell_t_percapita_lag1`
  significant (p<0.001, standardized coef. 0.059) with the correct sign — but this survives
  only in the *pooled* sample.
- Split by regime sub-sample (`post_default+cepo_i+flotacion` vs. `cepo_ii+bandas`): **not
  significant in either sub-sample** (n=3849/p=0.38, n=1662/p=0.26) — the pooled result looks
  like a between-regime level artifact, not a genuine daily relationship.
- Shock as first difference ($\Delta\ell_{t-1}$) instead of level: not significant anywhere,
  and wrong sign in the pooled sample (coef=-0.023, p=0.065).
- Monthly-level version: significant pooled (p=0.00014) but again not significant by
  sub-sample, *and* Durbin-Watson (~0.99) shows residual autocorrelation isn't even resolved
  there.

**Finding, then resolved as an artifact (2026-09-26, same review):** dropping
`riesgo_pais_embi` (a "bad control" — it's itself a candidate dependent variable for H1, not
an exogenous control) made the `cepo_ii+bandas` (2019-2026, administered-rate regime)
sub-sample significant at 5% (coef=0.19, p=0.021, correct sign). Testing the identification
question directly (notebook §5): adding the **FX gap** (`brecha_ccl_lag1 =
dolar_ccl/tipo_cambio_mayorista_referencia - 1`) as a control kills the significance (p=0.40,
sign flips) — not from losing observations (same n without that control: still p=0.014). The
two series are highly correlated in this regime (corr=0.79): when FX stress rises, the BCRA
both accumulates more remunerated debt *and* validates higher rates, as a joint response to
the same pressure, not debt causing the rate. Treasury debt (the H5 "contamination" candidate)
tested clean — adding it does not change the result. **Verdict: no specification tried so far
shows robust evidence of φ>0 with BADLAR** once both autocorrelation and the FX-gap confound
are controlled for.

**Alternative dependent variables and the FX-gap confound, walked through in three rounds
(2026-09-26, same session — see `hallazgos.md` for the blow-by-blow):**

1. With `brecha_ccl_lag1` (2017+ coverage only) as control, `riesgo_pais_embi` in
   `cepo_ii+bandas` gave a marginal signal (p=0.039-0.080) that did **not** survive Newey-West
   (HAC p≈0.11-0.15 full window, 0.067-0.080 excluding Mar-Sep/2020) — the RLM check alone
   (outlier-robust, not autocorrelation-robust) was misleading here.
2. Switching to `brecha_blue_lag1` (`dolar_informal`-based, full 2002-2026 coverage,
   corr=0.98 with `brecha_ccl` where they overlap) **restores significance and makes it
   robust**: `cepo_ii+bandas` (n=1606) gives p=0.0082 (OLS), p=0.0031 (RLM), and p=0.020-0.039
   (Newey-West, stable across 5 lag lengths, with and without the 2020 window). `badlar` and
   `tasa_pases_pasivos_1d` still show no evidence anywhere with this wider-coverage control.
3. **But the $h=1..20$ Newey-West horizon loop walks it back again.** With the shock in
   *level* (`ell_t_percapita_lag1`), the coefficient grows almost linearly with horizon
   (8.25→154, always p<0.01) — a classic artifact of LP-in-levels with a highly persistent
   regressor and only one lag of $y$ as control (shared persistence/trend, not an amplifying
   causal response). With the shock in *first difference* ($\Delta\ell_{t-1}$, the textbook LP
   shock definition), **no horizon is significant** (p=0.05-0.57), consistent with the
   `badlar`/Δℓ result in §4.3. This is the more trustworthy test, and it finds nothing.

**Non-linearity (H6/Apéndice F convexity), tested two ways, neither conclusive:** a quadratic
term is not identifiable within the single `cepo_ii+bandas` regime (corr(shock,shock²)=0.97 —
not enough independent variation in the debt level over ~5 years); a median-split
high-vs-low-debt comparison gives p=0.058 (high) vs p=0.167 (low) — suggestive of H6's
direction but neither crosses 5%. Open question, not resolved either way; would need a proper
threshold (Hansen) model, not the ad-hoc regime split used throughout.

**Bottom line after the full review: H1 does not find robust statistical confirmation with
any data/specification tried.** No evidence at all with `badlar` or `tasa_pases_pasivos_1d`.
The closest thing to a positive result — `riesgo_pais_embi` in `cepo_ii+bandas`, level shock,
h=1 — is real (survives regime split, FX-gap confound with full coverage, and outlier
robustness) but fails the most demanding check (correct shock definition at horizons beyond
h=1), which points to shared persistence between two highly autocorrelated series rather than
a clean causal channel.

## Next steps (priority order, from `hallazgos.md`)

1. **Report this full, nuanced synthesis to the thesis director** — not a "confirmed" or
   flatly "rejected" H1, but: no evidence with two of three rate proxies, and a
   suggestive-but-not-robust signal with the third that fails the most rigorous check.
2. A proper threshold (Hansen) regression on the full sample, using the debt level itself as
   the threshold variable, is the one methodologically sound path left to say something firmer
   about H1/H6 without needing more data than already exists.
3. H2 is still pending the *same full* methodological discipline (sub-sample + FX-gap confound
   + HAC + horizon check) developed here for H1.
