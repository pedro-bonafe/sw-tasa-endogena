# CLAUDE.md — empirico/H3/

**Hypothesis:** more sterilization reduces fiscal space — $b^*_{\max}(z)$ decreasing in $z$
(the Sterilization Trap proposition). Predicts: periods of higher $z$ (more relative
sterilization) precede short-term debt-stress episodes. Full context in `../plan_empirico.md`
§1 and Etapa 4 of the econometric plan.

**Status: not started.**

## Data available

- $z_t$ numerator built: `delta_ell_bcra_ars`. **Denominator (Necesidad de Financiamiento
  Total) still unresolved** — no scraping shortcut identified yet, see `../CLAUDE.md`'s
  known-gaps section. Without it, $z_t$ isn't a normalized sterilization ratio yet, only a raw
  change in remunerated liabilities.
- Debt-stress episodes to test against: 2018 and 2023 are the "critical moments" the plan
  already flags (see `../H1/CLAUDE.md`'s status notes on regime shading around those dates).

## Next steps

1. Decide a provisional $z_t$ definition usable without the NFT denominator (e.g. normalizing
   by déficit primario instead, as `plan_empirico.md` §6 point 2 suggests as an alternative),
   documenting the substitution explicitly.
2. Define what counts as a "debt-stress episode" operationally before testing whether high-$z$
   periods precede them.
