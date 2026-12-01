# CLAUDE.md — empirico/datos/

The empirical data pipeline: everything is Spanish-commented, hand-run (no test suite, no CI,
no requirements.txt — dependencies are `pandas`, `numpy`, `requests`). Every script has a
substantial module docstring explaining *why*, not just what — read it before modifying, it
usually documents a prior gotcha.

## Pipeline order (each stage's output feeds the next)

```
bcra/                      →  externas/                →  paneles/                  →  validar_datos.py
descargar_series_bcra.py      descargar_fuentes_           armonizar_datos.py            (this folder; validates
(22 BCRA series)               externas.py (13 series)      (merges both wide CSVs        everything downstream,
                                                              into 3 frequency panels)     live, at once)
```

- **`bcra/descargar_series_bcra.py`** — pulls from the official BCRA stats API
  (`api.bcra.gob.ar/estadisticas/v4.0/monetarias`, no auth). `VARIABLES` dict maps BCRA
  `idVariable` → model notation (AT_t, M_t, ℓ_t components) and which hypothesis (H1–H8) it
  feeds. Outputs `series_bcra_{long,wide}.csv` + `diccionario_variables_bcra.csv` in the same
  folder. Methodology detail: `bcra/metodologia_datos_bcra.md`.
- **`bcra/descargar_balances_entidades.py`** (H9, added 2026-12-01) — bank-by-bank monthly
  balance sheets from the BCRA's "Información de Entidades Financieras" open-data `.7z`
  (one per month, ~17 MB). URLs come from an internal API the public page uses
  (`/api/endpoints/informacion-entidades.php?action=fechas|archivos`). Reads only
  `Entfin/Tec_Cont/{baldet,balres}/COMPLETO.TXT`. The docstring maps which chart-of-accounts
  codes are LELIQ/NOTALIQ/pases/LEFI/public securities. Needs 7-Zip. Raw `.7z` cache is
  gitignored and relocatable with `BCRA_ENTIDADES_CRUDOS`. Writes
  `bcra/balances_entidades_long.csv` and a **separate bank × month panel**
  `paneles/panel_bancos_mensual.csv`, which is not merged by `armonizar_datos.py`. Some months
  contain an entity's previous-month balance; these are flagged in `fecha_balance`.
- **`externas/descargar_fuentes_externas.py`** — pulls EMBI/brecha cambiaria (ambito.com
  unofficial JSON endpoints, must paginate by calendar year or long ranges 400), FBKF/población/IPC
  Mendoza (`apis.datos.gob.ar/series`), IPMP (static BCRA Excel), Fed funds rate + VIX (FRED,
  needs `FRED_API_KEY` env var — script degrades gracefully and skips those two series if
  unset). Outputs `series_externas_{long,wide}.csv`.
  - `actualizar_fred.py`, `actualizar_indec_hacienda.py`, `actualizar_deficit_historico.py`, and
    `actualizar_itcrm.py` are incremental companions that import functions from
    `descargar_fuentes_externas.py` (without running its `main()`) to refresh just FRED,
    INDEC/Hacienda activity series, the 2007-2015 primary-deficit gap, or the ITCRM (real
    multilateral exchange rate, H2's real-FX control, BCRA static Excel like IPMP) without
    re-hitting every other source.
  - `descargar_deuda_tesoro.py` reconstructs the Treasury debt stock (no API — annual archive
    file 1992-2009 + one December report per year 2013-2026, real gap jun-2010/sep-2012).
  - Methodology/evaluation detail: `externas/metodologia_datos_externos.md`,
    `externas/analisis_fuentes_externas.md`.
- **`paneles/armonizar_datos.py`** — merges both wide CSVs into three frequency panels
  (`panel_{diario,mensual,trimestral}.csv`). Key design decisions baked in (confirmed with the
  user, don't change without asking): BADLAR is the primary r_t proxy; three price deflators
  computed in parallel (`ipc_oficial`, `ipc_empalmado` with a Mendoza-CPI splice for 2007–2015,
  `cer_rebasado`), all rebased to Dec-2016=100; panel starts 1996-01-01 (pre-1996 series are
  almost entirely NaN and mislabel the exchange-rate-regime column); price-index columns are
  treated as stocks (ffill + last), not averaged — averaging a monthly step-function dilutes it
  with the previous month's value; Treasury debt stock is mark-to-market converted to ARS with
  the daily exchange rate, not the exchange rate of each quarterly report. Methodology detail:
  `paneles/metodologia_limpieza_armonizacion.md`.
- **`validar_datos.py`** (this folder) — re-fetches the latest values live from every original
  source and diffs against the CSVs, plus plausibility/monotonicity checks over full history.
  Run after any pipeline change, from this folder:
  ```
  python validar_datos.py       # summary
  python validar_datos.py -v    # line-by-line detail
  ```
  Discrepancies >1% are flagged as `[ERROR]`; <1% as `[REVISION]` (treated as the source's own
  preliminary-data correction, not a bug). Exits 1 if any error/warning, so it's CI-checkable.
  When adding new plausibility ranges for long Argentine time series, don't assume "normal"
  ranges — the inflation series (1943–2026) includes the real 1989–90 hyperinflation and 1954
  deflation.

All scripts assume they're run **from their own folder** (`bcra/`, `externas/`, or this
folder for `paneles/armonizar_datos.py` and `validar_datos.py`) — paths inside them are bare
relative strings (except `armonizar_datos.py`, which resolves `bcra/` and `externas/` relative
to its own file location via `Path(__file__)`, so it works from any cwd).

## Environment

`FRED_API_KEY` must be set (PowerShell: `$env:FRED_API_KEY = "..."`) for any script touching
FRED series (`externas/descargar_fuentes_externas.py`, `externas/actualizar_fred.py`, the FRED
recontrast in `validar_datos.py`). Never hardcode it in a script — read it from the env var,
matching existing code.

## Consumers

The three panels here (`paneles/panel_{diario,mensual,trimestral}.csv`) are the single input
to every hypothesis folder in `../H1/` .. `../H8/` — see `../CLAUDE.md` for the hypothesis
overview and `../plan_empirico.md` / `../plan_trabajo_restante.md` for the econometric plan.
