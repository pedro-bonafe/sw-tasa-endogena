# CLAUDE.md — empirico/H5/

**Hypothesis:** Treasury debt "contaminates" the cost of the BCRA's own liabilities — cross
term $\frac{\phi}{1+n}b_{t-1}^T \ell_{t-1}$ (Apéndice E). Predicts: the LELIQ/Pases rate
responds to Treasury debt, not only to its own stock. Full context in `../plan_empirico.md` §1
and Etapa 4 of the econometric plan.

**Status: not started.**

## Data available

`deuda_tesoro_ars_real_*` (real, per the 3 deflators) is available in
`../datos/paneles/panel_*.csv`, **except** a real gap jun-2010/sep-2012 (~2.75 years, left as
explicit `NaN` — see `../datos/externas/analisis_fuentes_externas.md` §1). Run on the rest of
the sample without needing to exclude H5 entirely; only that sub-window is unusable.

## Next steps

1. Panel/joint regression of the LELIQ rate on *both* stocks (BCRA's own ℓ_t + Treasury debt)
   to test the cross term from Apéndice E.
2. Decide whether the 2010-2012 gap needs closing (Access `.mdb` parsing, per
   `../datos/externas/analisis_fuentes_externas.md` §1) or can stay excluded — not blocking for
   the rest of the sample.
