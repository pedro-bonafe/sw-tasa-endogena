# CLAUDE.md — empirico/H8/

**Hypothesis:** stagflation — a debt/rate shock hits activity and inflation at the same time,
synthesizing H1+H2+H7. Predicts: a joint IRF where a LELIQ/Pases shock causes investment/activity
to fall AND inflation to rise simultaneously. Full context in `../plan_empirico.md` §1 (Etapa
2, "sistema conjunto").

**Status: not started — needs H1 and H2 estimates first**, both to inform the SVAR ordering
and for the Etapa 3 calibration step that follows it.

## Planned approach

SVAR with Cholesky ordering: déficit primario → deuda → tasa de LELIQ/Pases → inflación (most
to least contemporaneously exogenous). Robustness: alternative orderings and, if time allows,
sign restrictions (Uhlig) instead of relying on a single recursiveness assumption.

## Data available

All variables needed are already in `../datos/paneles/panel_{mensual,trimestral}.csv`:

- Debt: `ell_t_bcra_real_*`.
- Rate: `badlar_bancos_privados_tna`.
- Inflation: `inflacion_mensual` (or its compounded quarterly version, already in
  `panel_trimestral.csv`).
- Primary deficit: `resultado_primario_spnf`, now complete 2007-2026 in all 3 panels (the
  2007-2015 hole is resolved except sep-2007) — the SVAR can run on the full 2007-2026 sample,
  though it remains sensible to respect `regimen` cuts given the structural-break risk flagged
  in `../plan_empirico.md` §4.

## Next steps

1. Wait for H1/H2 to settle on working specifications (see `../H1/CLAUDE.md` — H1's current
   provisional conclusion is weak/no evidence of φ>0 with BADLAR, so the SVAR's rate variable
   choice may need revisiting too).
2. Once H1/H2 are ready: build the SVAR, test alternative Cholesky orderings, then move to
   Etapa 3 (calibration against $b^*_{\max}$, $b^*_{\min}$ at the 2018/2023 critical moments).
