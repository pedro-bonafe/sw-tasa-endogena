"""Compila manuscrito_v2 (citas).tex con la secuencia correcta para biblatex + biber.

El botón play del editor a veces solo corre pdflatex una vez, o corre bibtex
en lugar de biber (el backend declarado en el preámbulo con
`backend=biber`), y las citas quedan sin resolver. Este script corre la
secuencia completa en el orden que biblatex/biber necesitan:

    1. pdflatex   -> genera el .aux y el .bcf (con la lista de citas)
    2. biber      -> lee el .bcf, busca en referencias.bib, escribe el .bbl
    3. pdflatex   -> inserta las citas ya resueltas del .bbl
    4. pdflatex   -> asienta referencias cruzadas (páginas, numeración)

Uso:
    python compilacion.py

Requiere pdflatex y biber en el PATH (vienen con MiKTeX/TeX Live).
"""

import subprocess
import sys
from pathlib import Path

# En consolas de Windows con codepage distinto de UTF-8, los acentos salen
# mal ("Compilaci�n") si no forzamos la codificación de salida.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TEX_FILE = "manuscrito_v2 (citas).tex"
DIR = Path(__file__).resolve().parent
BASENAME = Path(TEX_FILE).stem


def run(cmd, step_name):
    print(f"\n{'=' * 60}\n{step_name}\n{'=' * 60}")
    result = subprocess.run(cmd, cwd=DIR, capture_output=True, text=True)
    output = result.stdout + result.stderr
    # Solo mostramos la cola: ahí suele estar el resumen o el error puntual.
    print(output[-2500:])
    if result.returncode != 0:
        print(f"\n[FALLÓ] {step_name} devolvió código {result.returncode}")
        return False, output
    print(f"[OK] {step_name}")
    return True, output


def check_log_for_citation_issues():
    log_path = DIR / f"{BASENAME}.log"
    if not log_path.exists():
        return
    text = log_path.read_text(encoding="utf-8", errors="ignore")
    problems = [line for line in text.splitlines() if "undefined" in line.lower() and "cit" in line.lower()]
    if problems:
        print("\n[ATENCIÓN] El .log final todavía menciona citas sin resolver:")
        for line in problems:
            print(f"  {line.strip()}")
    else:
        print("\n[OK] Sin citas sin resolver en el .log final.")


def main():
    steps = [
        (["pdflatex", "-interaction=nonstopmode", "-halt-on-error", TEX_FILE],
         "Paso 1/4: pdflatex (primera pasada -- genera .aux/.bcf)"),
        (["biber", BASENAME],
         "Paso 2/4: biber (resuelve citas contra referencias.bib)"),
        (["pdflatex", "-interaction=nonstopmode", "-halt-on-error", TEX_FILE],
         "Paso 3/4: pdflatex (segunda pasada -- inserta citas resueltas)"),
        (["pdflatex", "-interaction=nonstopmode", "-halt-on-error", TEX_FILE],
         "Paso 4/4: pdflatex (tercera pasada -- asienta referencias cruzadas)"),
    ]

    for cmd, name in steps:
        ok, _ = run(cmd, name)
        if not ok:
            print(f"\nCompilación interrumpida en: {name}")
            print(f"Revisá {BASENAME}.log para el detalle del error.")
            sys.exit(1)

    check_log_for_citation_issues()

    pdf_path = DIR / f"{BASENAME}.pdf"
    print(f"\n{'=' * 60}")
    if pdf_path.exists():
        print(f"Compilación completa: {pdf_path}")
    else:
        print("Terminó la secuencia pero no encuentro el .pdf generado -- revisar log.")
    print("=" * 60)


if __name__ == "__main__":
    main()
