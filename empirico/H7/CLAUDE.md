# CLAUDE.md — empirico/H7/

**Hypothesis:** more sterilization translates into higher long-run inflation — $\pi^*(z)$
(Apéndice G, a theoretical extension). Predicts: a positive relationship between observed $z$
and medium-term inflation, controlling for monetary aggregates. Full context in
`../plan_empirico.md` §1 and Etapa 4 of the econometric plan.

**Status: not started.**

## Data available

Usable already with `ipc_oficial`/`ipc_empalmado`/`cer_rebasado` and `rem_ipc_mediana_12m`
(inflation expectations) as a control, in `../datos/paneles/panel_*.csv`. The $z_t$ numerator
(`delta_ell_bcra_ars`) is ready; the denominator (Necesidad de Financiamiento Total) is still
blocked (see `../CLAUDE.md`'s known-gaps section) — H7 can run provisionally with $\Delta\ell_t$
alone as a sterilization-intensity proxy, documenting that it isn't normalized.

## Next steps

1. Finish the Apéndice G theoretical extension in the manuscript (`../../teorico/`) to pin down
   the exact functional form of $\pi^*(z)$ to test.
2. Run with $\Delta\ell_t$ as the provisional (unnormalized) sterilization proxy against
   medium-term inflation, controlling for `rem_ipc_mediana_12m` and monetary aggregates.
