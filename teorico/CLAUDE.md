# CLAUDE.md — teorico/

This is the theoretical half of the thesis: LaTeX manuscripts, the bibliography, and
supporting reference material. See the repo-root `CLAUDE.md` for how this fits with the
empirical half in `../empirico/`.

## Manuscripts

Three parallel drafts exist at different stages of polish; **`manuscritos/manuscrito_v2 (citas).tex`**
is the most current one (has real bibliography via biblatex+biber, resolved against
`referencias.bib` one level up). `manuscritos/versiones_anteriores/paper_SW_ampliado.tex`,
`manuscritos/versiones_anteriores/manuscrito_v2 (1).tex`, and `manuscritos/extension_manuscritoV2.tex`
are earlier/parallel versions — check with the user before assuming which one to edit.

Compile with `manuscritos/compilacion.py` (run from that directory), which runs the required
pdflatex → biber → pdflatex → pdflatex sequence (a single pdflatex pass, or bibtex instead of
biber, leaves citations unresolved since the preamble declares `backend=biber`):

```
python compilacion.py
```

Requires `pdflatex` and `biber` on PATH (MiKTeX/TeX Live). Output PDF and citation-resolution
check land in the same directory (`manuscritos/`).

**Known formatting debt** (catalogued, not yet fixed — see memory `project_manuscrito_formato`
for full detail with line numbers): no `\label`/`\ref`/`\caption`/`\appendix`/`\tableofcontents`
anywhere; TikZ figures live in bare `minipage`s instead of `figure` floats; duplicate
`\geometry{}` calls where the second silently overrides the first; inconsistent `equation` vs
`equation*`; mixed footnote mechanisms; class-notes styling (colored/boxed equations,
`\Rightarrow` as prose connector) instead of formal paper prose. Fix opportunistically when
touching a section, not all at once unless asked.

## Directory reference

- `verificacion/` — `verificacion_simbolica_SW.ipynb`: sympy re-derivation of the model in
  `manuscrito_v2 (citas).tex` and the record (with LaTeX) of the corrections applied on 2026-12-11.
  Re-run it after changing any equation of the model.
- `referencias.bib` — the bibliography database (biblatex/biber). Referenced by the two
  current manuscripts as `../referencias.bib`, so it must stay one level above `manuscritos/`.
- `bibliografia a citar/` — source PDFs for citations, with `resumenes/` for summaries.
- `context/` — early scaffolding notes (a reconstructed Gemini conversation, an
  errors/suggestions catalogue) from when the LaTeX was first assembled from a scanned source
  PDF.
- `docs/` — reference PDFs including the original scanned idea document
  (`Idea modelo Sargent & Wallace Ampliado.pdf`) and two early compiled drafts of the same
  working title, kept distinct: `docs/S_W_con_R_endogena.pdf` (skeleton draft with placeholder
  author/institution) and `manuscritos/versiones_anteriores/compilado_paper_SW_ampliado.pdf`
  (a further-along compiled draft) — they are **not duplicates**, don't merge or delete either
  without checking content first.
