# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this
repository.

## What this is

A doctoral thesis chapter in macroeconomics: a theoretical extension of the Sargent & Wallace
(1981) "unpleasant monetarist arithmetic" model to emerging economies, adding an endogenous
sovereign risk premium (r_t = r̄ + φ·b_{t-1}), an endogenous fiscal deficit (d_t = d̄ + γ·r_{t-1}),
and a sterilization parameter z. This produces a second-order quadratic difference equation for
debt dynamics; the central result is the "Sterilization Trap" (∂b*_max/∂z < 0 wherever b*_max > 0; its first
term is -γ(1+n)/2, see `teorico/verificacion/`) under the
resonance-risk condition γφ < 1.

Git repository (initialized 2026-12-01, branch `main`, no remote). `README.md` is the
replication guide (pipeline order, which notebook produces which figure/table, compile
commands) — keep it in sync when adding a notebook or a paper figure. `requirements.txt` pins
the tested versions. `.gitignore` excludes LaTeX build products and the third-party PDFs in
`teorico/bibliografia a citar/`. Many files are OneDrive cloud-only placeholders (0 bytes on
disk until opened). There is no build system tying the two halves together — treat each
script/document independently. The thesis itself has two halves, each with its own `CLAUDE.md`
(plus a derived course paper, below):

- **`teorico/`** — the LaTeX manuscripts, bibliography, and reference material. See
  `teorico/CLAUDE.md`.
- **`empirico/`** — the Python ETL data pipeline and the per-hypothesis (H1-H8) empirical
  validation work. See `empirico/CLAUDE.md`.

- **`scripts empiricos/`** — intentionally empty for now. Once the empirical analysis is
  finished, the normalized, replication-ready versions of the scripts go here (the
  exploratory notebooks stay in `empirico/H*/`). Don't put work-in-progress code here.

Work on both sides can and does proceed in parallel — a theoretical extension in `teorico/`
(e.g. Apéndice F/G) can unblock a stretch hypothesis in `empirico/` (H6/H7) before the
empirical work on the core hypotheses (H1/H2/H8) is finished.

## `proyecto_final_macro3/` — course paper built on top of `empirico/`

A separate, self-contained paper (Macroeconomía III final project, UCEMA MAE, due Dec 2026):
"¿Desplazó la deuda remunerada del BCRA al crédito privado?". It reuses the empirical work
(mainly H1/H2 and the H9 crowding-in/unwinding design) rather than the full theoretical model.
Differences from `teorico/` that matter when editing:

- **Bibliography is natbib + BibTeX** (`\bibliographystyle{apalike}`, `referencias_pf.bib`
  local to this folder), not biblatex+biber with `../referencias.bib`. Compile with
  `pdflatex paper → bibtex paper → pdflatex paper → pdflatex paper` from this folder;
  `teorico/manuscritos/compilacion.py` does not apply.
- Unfinished text is marked with the `\pendiente{...}` macro (renders in red). As of
  2026-12-01 the paper is complete (no `\pendiente` left): body pages 1–10 (assignment limit
  7–10 pages, at most 3 main figures/tables in the body: Fig. 1, Tables 1–2; everything else
  in the appendix). Main answer: price channel yes (real rate → investment), quantity channel
  no (bank-level DiD), φ not identified.
- Tables are generated, not typed: `python codigo/tablas_paper.py` reads
  `../empirico/H*/resultados/*.csv` and writes `tablas/*.tex` (`\input` in the paper). The H1
  table is transcribed from `../empirico/H1/hallazgos.md` inside that script.
- Figures are generated, not hand-made: `codigo/fig1_motivacion.py` reads
  `../empirico/datos/paneles/panel_mensual.csv` and writes `figuras/fig1_motivacion.{pdf,png}`
  (the `.tex` includes the PDF). Re-run it from any directory after the panel is rebuilt:
  `python codigo/fig1_motivacion.py [panel_csv] [out_dir]`. Exchange-regime shading dates
  are hard-coded in the script and should match the `regimen` column of the panels.
- The bank-level DiD result has two body versions: Table 2 (default, `paper.pdf`) or Figure 2
  (`codigo/fig2_did_bancos.py` → `figuras/fig2_did_bancos.{pdf,png}`; Table 2 then moves to the
  appendix). Compile the figure version with `-jobname=paper_did_figura` and
  `"\def\didfigura{}\input{paper}"`; refer to the result in the text with `\didref`, never a
  hard-coded "Tabla/Figura". Both versions must keep the body within 10 pages.
- `ProyectoFinal_MacroIII_deuda_BCRA_credito.pptx` (8 slides) is edited in PowerPoint/python-pptx;
  slide 7 (reassignment) charts come from `empirico/H9/resultados/h9_bancos_reasignacion_terciles_mensual.csv`.
- `documento_trabajo/` is a review notebook + self-contained HTML that re-estimates the whole paper
  from the panels (not from the `empirico/` CSVs). The `.ipynb` is generated, never edited by hand:
  edit the parts `documento_trabajo/codigo/nb_0*.py` (cells via `md()`/`code()`) and the analysis
  texts in `codigo/analisis.py` (they quote numbers; re-check them after any panel rebuild), then
  run `construir_notebook.py` (executes, ~2 min) and `armar_html.py`. Section 7 conciliates every
  figure the paper quotes (`resultados/conciliacion_paper.csv`; add new ones with `anotar(...)`).
  On 2026-12-10 that conciliation found figures that did not reproduce, and the paper was
  corrected to the panel values: §1 "un tercio" → "menos de la mitad (44\%)" of the 2018 credit
  peak; Tabla A (H1) monthly 2019–2026 p 0,12 → 0,13; §5.1 + Tabla A CCL-gap p 0,40 → 0,19 and
  correlation 0,79 → 0,80 (the versioned daily panel has no `dolar_ccl` in 2025: n = 1.108, not the
  1.428 of `empirico/H1/hallazgos.md`); Tabla A pases row "todas n.s. (p≥0,054)" → pooled 0,059**
  (NW p 0,022, with informal-dollar gap) and n.s. within regimes. Conclusions unchanged. Those
  numbers live in `codigo/tablas_paper.py` (H1 table is transcribed) — never revert them to the
  hallazgos.md values; the paper must match what the versioned panels give.
