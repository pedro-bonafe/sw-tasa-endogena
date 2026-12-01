# CLAUDE.md — empirico/

The empirical validation of the theoretical chapter (`../teorico/manuscritos/manuscrito_v2 (citas).tex`):
Python ETL scripts that scrape Argentine macro data, feeding local projections / SVAR analysis
of hypotheses H1–H9 derived from the theory. Part of the root git repository (see
`../README.md` for the replication order); no build system ties this to `../teorico/`.
Notebooks are run headless with `jupyter nbconvert --to notebook --execute --inplace <nb>`
from their own folder; they write tables to `H*/resultados/` and paper figures to
`../proyecto_final_macro3/figuras/`.

## Layout

- **`datos/`** — the ETL pipeline (BCRA scraping → external sources → panel armonization →
  validation). See `datos/CLAUDE.md` for the pipeline order, script responsibilities, and
  environment setup. Everything downstream reads from `datos/paneles/panel_{diario,mensual,trimestral}.csv`.
- **`H1/` .. `H9/`** — one folder per hypothesis (see table below). Each has its own
  `CLAUDE.md` with that hypothesis's equation, which panel columns it uses, and its current
  status. `H1/`, `H2/` and `H9/` have real work; `H3/`-`H8/` are scaffolded, waiting to start.
- **`plan_empirico.md`** — the full econometric strategy (local projections for H1/H2, SVAR
  for H8, calibration against the theoretical thresholds, optional extensions H4-H7).
- **`plan_trabajo_restante.md`** — living status doc: what data gaps are resolved vs.
  outstanding, what's decided (e.g. tooling: Python + Jupyter, one notebook per hypothesis),
  and the recommended sequence of remaining steps.

## Hypotheses (from `plan_empirico.md` §1)

| # | Hypothesis | Model equation | Predicts | Status |
|---|---|---|---|---|
| H1 | Debt raises the interest rate/sovereign spread | $r_t = \bar r + \phi\, b_{t-1}$ | $\phi>0$ | In progress — see `H1/CLAUDE.md` |
| H2 | Rate depresses investment/activity, feeding back into deficit | $d_t = \bar d + \gamma\, r_t$ | $\gamma>0$ | Mostly done: ex-ante real rate → FBKF negative, robust incl. deflators and Δ-shock horizon LPs (pre-2019). The stock's positive sign was mostly an FBKF-deflator artifact. See `H2/CLAUDE.md` |
| H3 | More sterilization reduces fiscal space | $b^*_{\max}(z)$ decreasing in $z$ | High-$z$ periods precede debt-stress episodes | Not started |
| H4 | Stability vs. structural-instability regimes exist | $\gamma\phi \lessgtr 1$ | Estimated $\hat\gamma\hat\phi$ crosses 1 in identifiable sub-periods | Not started |
| H5 | Treasury debt "contaminates" the BCRA's own funding cost | Cross term $\frac{\phi}{1+n}b_{t-1}^T \ell_{t-1}$ | LELIQ/Pases rate responds to Treasury debt too | Not started (data ready except jun-2010/sep-2012 gap) |
| H6 *(stretch)* | Debt→rate relationship is convex near the limit | $r(B_{t-1})=\Theta_t/(N_y^R S_y^R-B_{t-1})$ | Significant nonlinear term, especially at high debt | Not started |
| H7 | More sterilization → higher long-run inflation | $\pi^*(z)$ | Positive relation between observed $z$ and medium-term inflation | Not started (usable with $\Delta\ell_t$ as provisional proxy, NFT denominator still missing) |
| H8 | Stagflation: a debt/rate shock hits activity and inflation together | Synthesis of H1+H2+H7 | Joint IRF: LELIQ/Pases shock → investment falls AND inflation rises | Not started (SVAR, needs H1/H2 estimates first) |
| H9 | Symmetry test: unwinding remunerated debt (dic-2023 → jul-2025) produces *crowding in* | Reverse of H2; treatment = consolidated public peso debt held by banks (Apéndice E) | Banks more exposed to LELIQ/Pases in nov-2023 expand private credit more → investment/activity → cycle-sensitive tax revenue | Aggregate event study (motivation) + bank-level DiD done: strong first stage, **no differential credit expansion** under any exposure definition (negative with 2022 exposure); exposed banks lost demand and public deposits, not term deposits. See `H9/CLAUDE.md` |

## Known data gaps (don't block most hypotheses)

- Treasury debt stock: resolved 1992-2010 (annual) and 2013-2026 (quarterly); real hole
  jun-2010/sep-2012 (Access/PDF only) — blocks H5 only in that sub-window.
- $z_t$ (sterilization intensity): numerator built (`delta_ell_bcra_ars`), denominator
  (Necesidad de Financiamiento Total) still unresolved — no scraping shortcut found yet.
- Classic quarterly PIB (INDEC) frozen since 2024-Q4 — `emae_original`/`emae_desestacionalizado`
  are the live monthly substitute already in the panels.

Use the `regimen` column in each panel to exclude the affected sub-period from a hypothesis
instead of dropping the whole sample.
