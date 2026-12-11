"""Genera y ejecuta documento_trabajo/documento_trabajo_macro3.ipynb.

Uso, desde cualquier carpeta:
    python proyecto_final_macro3/documento_trabajo/codigo/construir_notebook.py            # arma y ejecuta
    python proyecto_final_macro3/documento_trabajo/codigo/construir_notebook.py --sin-ejecutar

Las celdas están definidas en los módulos nb_*.py de esta carpeta (uno por sección), que usan las funciones
md() y code() de acá. Los textos de análisis que dependen de los resultados están en analisis.py.
La ejecución corre en la carpeta documento_trabajo/ y escribe ahí figuras/, tablas/ y resultados/; no toca los
resultados de empirico/ ni las figuras del paper.
"""
import sys
import time
from pathlib import Path

import nbformat as nbf

AQUI = Path(__file__).resolve().parent
TC = AQUI.parent
DESTINO = TC / "documento_trabajo_macro3.ipynb"
PARTES = ["nb_00_intro.py", "nb_01_datos.py", "nb_02_modelo.py", "nb_03_h1.py", "nb_04_h2.py",
          "nb_05_h9_agregado.py", "nb_06_h9_bancos.py", "nb_07_cierre.py",
          "nb_08_conclusion.py"]

cells = []


def md(s):
    cells.append(nbf.v4.new_markdown_cell(s.strip("\n")))


def code(s):
    cells.append(nbf.v4.new_code_cell(s.strip("\n")))


A = {}
exec((AQUI / "analisis.py").read_text(encoding="utf-8"), A)


def analisis(clave):
    """Inserta el texto de análisis `clave` de analisis.py (si existe) como celda de respuesta."""
    if A.get(clave):
        md("<!-- analisis -->\n" + A[clave])


G = {"md": md, "code": code, "analisis": analisis, "A": A}
for p in PARTES:
    exec((AQUI / p).read_text(encoding="utf-8"), G)

nb = nbf.v4.new_notebook()
nb.cells = cells
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nb.metadata["language_info"] = {"name": "python"}

if "--sin-ejecutar" not in sys.argv:
    from nbclient import NotebookClient
    t0 = time.time()
    NotebookClient(nb, timeout=1800, kernel_name="python3", resources={"metadata": {"path": str(TC)}}).execute()
    print(f"ejecutado en {time.time() - t0:.0f} s")

nbf.write(nb, DESTINO)
print("escrito", DESTINO, f"({len(cells)} celdas)")
