# CLAUDE.md — empirico/H4/

**Hypothesis:** stability vs. structural-instability regimes exist — $\gamma\phi \lessgtr 1$
(Apéndice B/H). Predicts: the product of the estimated elasticities crosses the threshold 1 in
identifiable sub-periods (e.g. 2018, 2023). Full context in `../plan_empirico.md` §1 and Etapa
4 of the econometric plan.

**Status: not started — depends on H1's φ̂ and H2's γ̂ estimates first.**

## Data available

No new data needed: the `regimen` column and controls already in
`../datos/paneles/panel_*.csv` are enough to estimate by rolling windows or by regime
sub-sample, per `../plan_trabajo_restante.md` §6.

## Next steps

1. Wait for H1 (φ̂) and H2 (γ̂) to reach a specification that survives regime sub-sample checks
   (see `../H1/CLAUDE.md`'s current-status caveat: the pooled H1 estimate did **not** survive
   splitting by regime, so H4 should reuse whatever specification eventually does).
2. Estimate $\hat\phi,\hat\gamma$ either by rolling window or by `regimen` sub-sample, and check
   whether $\hat\gamma\hat\phi$ crosses 1 around the crisis sub-periods.
