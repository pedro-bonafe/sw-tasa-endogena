# CLAUDE.md — empirico/H9/

**Hypothesis (symmetry / "crowding in" test, suggested by the Macro III professor, 2026-11-30):**
if remunerated public debt held by banks crowds out private credit, investment and therefore tax
revenue (H1+H2), then **unwinding** that debt should do the reverse. The 2023-2025 dismantling
of the BCRA's remunerated liabilities (LELIQ → pases pasivos → LEFI → LECAP/encajes) is a large,
discrete, dated shock to test it. Predicts: banks freed from public paper expand private credit
(crowding in) → investment/activity rise → **cycle-sensitive** tax revenue rises → the primary
balance improves beyond what discretionary fiscal measures explain.

Full work plan, phases and data list: **`plan_trabajo_crowding_in.md`** (this folder).

**Status (2026-12-01): aggregate monthly event study done** (`estudio_eventos_agregado.ipynb`,
`hallazgos.md`, `resultados/`, figure `../../proyecto_final_macro3/figuras/fig_h9_estudio_eventos.png`).
Breaks at dic-2023 and jul-2024, controls inflation + EMAE, NW(6). Placebo passes only without trend (with
trend 3 of 6 months fall outside the band, after the 2026-12-22 deflator fix);
private real credit ends well above both counterfactuals after jul-2024, but the size
(+35 to +105 log pts by may-2026) depends on whether the counterfactual extrapolates the
2022–23 trend, and the aggregate series can't separate the two break dates. Motivation only.

**Bank-level design done (2026-12-01, `estudio_eventos_bancos.ipynb`; data from
`../datos/bcra/descargar_balances_entidades.py` → `../datos/paneles/panel_bancos_mensual.csv`):**
- 61 banks, exposure = (LELIQ + NOTALIQ + BCRA repos) / assets in nov-23.
- The first stage is strong. More exposed banks lost ~11 pp of assets in BCRA debt. Only part was
  replaced by Treasury paper, so total public debt fell 7–10 pp.
- **No differential credit expansion** (credit in pp of assets: CI rules out more than ~20 %
  pass-through, asset-weighted). Exposed banks **shrank deposits** instead.
- The 2024–26 credit boom is common to all banks (absorbed by month FE). This is evidence
  *against* the quantity channel as framed.
- Consolidated treatment at the system level: public debt went 32 % → 26 % of bank assets.
  Most LEFI holdings are booked in generic public-securities accounts.

**Follow-up (same day, §7–§8):**
- Deposit loss is in **demand deposits and public-sector deposits**, not peso term deposits.
  Exposed banks didn't cut their implied deposit rate more than others. The "remunerated
  plazos fijos left" story is rejected.
- With earlier, more predetermined exposure (2023 or 2022 average), the credit effect turns
  **negative** (E_2022: −12 pp, p=0.003, with a mild pre-trend). Among private banks only, the
  credit effect is null. Deposit loss holds among private banks too.
- Status: link 1 is null/negative at bank level with a strong first stage. Links 2–3 are
  deprioritized.

**Reallocation across banks (2026-12-02, §9):** exposed banks' credit/deposit ratio didn't move;
deposit and credit shares moved *away* from the high-exposure tercile (−7.8 / −3.7 pp) toward the
middle one; across banks Δcredit = 0.49·Δdeposits and exposure adds nothing. Defensible paper wording:
"credit followed deposits, not freed balance sheets" — not a blanket "no quantity channel" (the
control group received deposits, SUTVA fails, but in the direction opposite to hiding one).

Pending: take the H2 + H9 synthesis to the director; optionally decompose which demand
deposits left (payroll vs. corporate) against wallet/MMF growth.

## Treatment timeline (dates verified 2026-11-30 against BCRA releases and press)

| Date | Event | Notes |
|---|---|---|
| 13-dic-2023 | Pases pasivos rate cut 126% → 100% TNA (LELIQ stays at 133%) | Real rates deeply negative |
| 18/19-dic-2023 | LELIQ auctions stopped; from 19-dic policy rate = 1-day pases pasivos (100%). Last LELIQ maturity 11-jan-2024 | Remunerated liabilities migrate LELIQ → pases |
| 22-jul-2024 | Pases pasivos window eliminated; banks moved ~$10.85 billones into **LEFI** (Treasury letters) | Interest cost shifts from BCRA to Treasury — **quasi-fiscal debt became fiscal debt, it did not disappear** |
| 10-jul-2025 | LEFI no longer offered (matured 17-jul-2025); BCRA's LEFI stock swapped for LECAP/BONCAP | Pases pasivos re-introduced shortly after; off-calendar Treasury auction to absorb pesos |
| apr-2025 | `bandas` regime starts (already in `regimen`) | Partial cepo exit — confounder |

In `../datos/paneles/panel_mensual.csv`, `ell_t_bcra` falls from its 2024-Q1 peak to ~0 by
jul-2024, while `prestamos_sector_privado_real_*` per capita rises ~2.6× from its jan-2024
trough by 2026 — the raw pattern points to crowding in, but see the identification problems below.

## Identification problems (read before estimating anything)

1. **The treatment is not `ell_t_bcra`.** Measured with BCRA liabilities only, the unwind looks
   like a drop to zero; in fact much of it migrated to Treasury paper (LEFI, then LECAP/BONCAP,
   plus encajes integrable with public securities). The right treatment is **consolidated
   public peso debt held by banks (BCRA + Treasury) relative to deposits/assets**. This maps to
   Apéndice E of the theory (Treasury and BCRA as separate entities).
2. **Real rates went up, not down.** Nominal rates fell, but real ex-ante rates moved from deeply
   negative (2023-early 2024) to positive. Any crowding in worked through **quantities** (bank
   balance-sheet space), not through the **price** channel $r_t=\bar r+\phi b_{t-1}$. This may
   also explain H2's wrong-signed stock coefficient: under financial repression the
   displacement is by volume. Keep the rate channel and the quantity channel separate.
3. **The deficit cannot be the outcome.** The primary balance moved by discretionary adjustment.
   Outcome = **tax revenue, split by tax**, cleaned of policy changes: impuesto PAIS (raised,
   then eliminated dec-2024), Ganancias 4ª categoría reinstated, 2024 blanqueo/moratoria,
   export-duty cuts, Bienes Personales changes. Also the **reverse Olivera-Tanzi effect**:
   disinflation by itself raises real revenue.
4. **Simultaneous shocks:** disinflation/remonetization (raises real credit demand on its own),
   dec-2023 devaluation, 2023 drought (depressed base year), apr-2025 cepo exit, 2025 election
   volatility. Aggregate time series alone cannot separate these → the **bank-level exposure
   design** is the core of H9 (common shocks are absorbed by time fixed effects).

## Design (three links, each estimated separately — same philosophy as H1/H2)

1. **Bank public-debt holdings → private credit.** Core: bank-level continuous-treatment DiD /
   event study. Exposure $E_b$ = (LELIQ + pases pasivos)$_b$ / assets$_b$ in nov-2023.
   $\Delta \log \text{credit}_{b,t} = \sum_k \beta_k E_b \cdot 1\{t=k\} + \alpha_b + \delta_t + X_{b,t}$.
   Check pre-trends 2022-2023; split firms vs households; robustness excluding public banks.
2. **Credit → investment/activity.** Aggregate monthly local projections (EMAE, capital-goods
   imports, ISAC, IPI; FBKF quarterly).
3. **Activity → cycle-sensitive revenue.** Estimate per-tax activity elasticities pre-2024,
   build the counterfactual revenue path, decompose 2024-2026 revenue changes into activity,
   tax-policy and inflation (Olivera-Tanzi) components.
4. **Symmetry test:** local projections with $\Delta\ell^+$ / $\Delta\ell^-$ split; compare with H2.

## Data

Already in the panels: `leliq_notaliq`, `pases_posicion_pasiva`, `ell_t_bcra*`,
`prestamos_sector_privado*`, `badlar_bancos_privados_tna`, `tamar_bancos_privados_tna`,
`rem_ipc_mediana_12m`, `emae_*`, `resultado_primario_spnf*`, `deuda_tesoro_*`, `itcrm`,
`riesgo_pais_embi`, `ipmp_*`, `fed_funds_rate`, `vix`, `regimen`.

Missing (see plan §Fase 1 for sources and script names): LEFI stock; bank holdings of public
securities by issuer + encajes integrated with securities; **bank-by-bank monthly balance
sheets**; loans by line/holder (already catalogued in `../datos/bcra/metodologia_datos_bcra.md`,
not downloaded); lending rates by line; **monthly tax revenue by tax**; tax-policy calendar
(dummies); interest payments on public debt; capital-goods imports, ISAC, IPI; FBKF after
2024-Q4; agro production/export liquidation (drought control).

## Lessons carried over from H1/H2 (apply from the start)

Standardize regressors; include a lag of the dependent variable and check Durbin-Watson;
shocks as first differences, not levels, in the horizon loop; check both RLM and Newey-West;
check every new control's actual date coverage; avoid bad controls (don't control for a
variable that is part of the channel — e.g. don't control for private credit when the outcome
is investment and credit is the mechanism being tested). Post-treatment sample is short
(~30 months): prefer monthly frequency and be explicit about low power.
