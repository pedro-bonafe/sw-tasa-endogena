"""Arma documento_trabajo_empirico.html: el documento de trabajo de la validación empírica.

Uso (desde cualquier carpeta):
    python empirico/documento/armar_documento.py              # re-ejecuta los notebooks y arma el HTML
    python empirico/documento/armar_documento.py --sin-ejecutar   # reusa las copias ya ejecutadas

Qué hace
  1. Ejecuta una COPIA de cada notebook empírico (los originales no se tocan) con una celda inicial
     inyectada (estilo_notebooks.py) que unifica la estética de los gráficos y hace que toda tabla de
     pandas se muestre también como LaTeX. Las copias ejecutadas quedan en documento/_ejecutados/
     (no versionado). Ojo: al ejecutarse, H2/analisis_tasa_real y los notebooks de H9 vuelven a
     escribir sus tablas en resultados/ (mismo contenido: son deterministas) y sus figuras en
     proyecto_final_macro3/figuras/. Las FIGURAS NO quedan iguales: la celda de estilo inyectada
     cambia la estética y el tamaño de los PNG. Después de correr este script, restaurarlas con
     `git checkout -- proyecto_final_macro3/figuras/` o re-ejecutar los notebooks originales.
  2. Arma el texto del documento de trabajo (contenido.py), con las tablas construidas desde los
     CSV de H*/resultados/ y renderizadas en LaTeX (MathJax).
  3. Escribe documento/documento_trabajo_empirico.html: un único archivo con las figuras
     incrustadas, con pestañas (documento, un notebook por hipótesis y replicación).
"""
from __future__ import annotations

import base64
import html
import re
import sys
import time
from pathlib import Path

import mistune
import nbformat
from nbclient import NotebookClient

AQUI = Path(__file__).resolve().parent
EMP = AQUI.parent
RAIZ = EMP.parent
EJEC = AQUI / "_ejecutados"
SALIDA = AQUI / "documento_trabajo_empirico.html"
ESTILO = (AQUI / "estilo_notebooks.py").read_text(encoding="utf-8")

NOTEBOOKS = {
    "H1": [("H1/analisis_datos_completo.ipynb", "Deuda remunerada y tasa: el log de trabajo completo")],
    "H2": [("H2/analisis_datos.ipynb", "Primera especificación: stock de deuda y FBKF (v1)"),
           ("H2/analisis_tasa_real.ipynb", "Tasa real ex ante, crédito, deflactores y horizontes")],
    "H9": [("H9/estudio_eventos_agregado.ipynb", "Estudio de eventos agregado 2022–2026"),
           ("H9/estudio_eventos_bancos.ipynb", "Diseño banco por banco")],
}

MD = mistune.create_markdown(plugins=["table", "strikethrough"], escape=False)


# ------------------------------------------------------------------------------------------ utilidades
def md2html(s: str) -> str:
    """Markdown -> HTML protegiendo la matemática ($$…$$ y $…$) para que MathJax la dibuje."""
    guard = []

    def g(m):
        guard.append(m.group(0))
        return f"@@M{len(guard) - 1}@@"
    s = re.sub(r"\$\$.+?\$\$", g, s, flags=re.S)
    s = re.sub(r"(?<![\\$])\$(?!\s)[^$\n]+?(?<!\s)\$", g, s)
    out = MD(s)
    for i, x in enumerate(guard):
        out = out.replace(f"@@M{i}@@", html.escape(x, quote=False))
    return out


def img64(ruta: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(ruta.read_bytes()).decode()


def resaltar_python(code: str) -> str:
    out = []
    for linea in html.escape(code).splitlines():
        if linea.lstrip().startswith("#"):
            out.append(f'<span class="c">{linea}</span>')
        else:
            out.append(re.sub(r"(\s#\s.*)$", r'<span class="c">\1</span>', linea))
    return "\n".join(out)


# ------------------------------------------------------------------------------------------ ejecución
def ejecutar(rel: str, reusar: bool) -> nbformat.NotebookNode:
    origen = EMP / rel
    copia = EJEC / rel.replace("/", "__")
    if reusar and copia.exists():
        return nbformat.read(copia, as_version=4)
    nb = nbformat.read(origen, as_version=4)
    nb.cells.insert(0, nbformat.v4.new_code_cell(ESTILO))
    t0 = time.time()
    NotebookClient(nb, timeout=3600, kernel_name="python3",
                   resources={"metadata": {"path": str(origen.parent)}}).execute()
    nb.cells.pop(0)
    EJEC.mkdir(exist_ok=True)
    nbformat.write(nb, copia)
    print(f"  ejecutado {rel} en {time.time() - t0:.0f} s")
    return nb


# ------------------------------------------------------------------------------------------ notebook -> HTML
def render_nb(nb, pref: str, titulo: str, rel: str) -> tuple[str, list]:
    cuerpo, toc = [], [("1", f"{pref}0", titulo)]
    cuerpo.append(f'<h1 class="nb-tit" id="{pref}0">{html.escape(titulo)}</h1>'
                  f'<p class="nota">Notebook <code>empirico/{html.escape(rel)}</code>, re-ejecutado para este '
                  f'documento con la estética común de gráficos y las tablas en LaTeX.</p>')
    for c in nb.cells:
        if c.cell_type == "markdown":
            h = md2html(c.source)

            def ancla(m):
                nivel, texto = m.group(1), m.group(2)
                slug = f"{pref}{len(toc)}"
                if nivel in ("1", "2"):
                    toc.append(("2", slug, re.sub(r"<.*?>", "", texto)))
                n = min(int(nivel) + 1, 4)
                return f'<h{n} id="{slug}">{texto}</h{n}>'
            h = re.sub(r"<h([1-3])>(.*?)</h\1>", ancla, h)
            cuerpo.append(f'<section class="md">{h}</section>')
            continue
        if not c.source.strip():
            continue
        n = c.source.count("\n") + 1
        abierto = " open" if n <= 6 else ""
        cuerpo.append(f'<details class="py"{abierto}><summary>Código Python ({n} líneas)</summary>'
                      f'<pre class="code">{resaltar_python(c.source)}</pre></details>')
        for o in c.get("outputs", []):
            d = o.get("data", {})
            if o.get("output_type") == "stream":
                cuerpo.append(f'<pre class="out">{html.escape(o["text"])}</pre>')
            elif o.get("output_type") == "error":
                cuerpo.append(f'<pre class="out err">{html.escape(o.get("ename", ""))}: '
                              f'{html.escape(o.get("evalue", ""))}</pre>')
            elif "text/latex" in d:
                cuerpo.append(f'<div class="tabla">{html.escape(d["text/latex"], quote=False)}</div>')
            elif "image/png" in d:
                cuerpo.append(f'<figure><img src="data:image/png;base64,{d["image/png"]}" '
                              f'alt="Gráfico del notebook {html.escape(rel)}" loading="lazy"></figure>')
            elif "text/plain" in d and not d["text/plain"].startswith("<Figure"):
                cuerpo.append(f'<pre class="out">{html.escape(d["text/plain"])}</pre>')
    return "".join(cuerpo), toc


def toc_html(toc) -> str:
    return "".join(f'<a class="t{n}" href="#{s}">{html.escape(t)}</a>' for n, s, t in toc)


# ------------------------------------------------------------------------------------------ página
CSS = (AQUI / "estilo_documento.css").read_text(encoding="utf-8")

PLANTILLA = """<title>Validación empírica S&amp;W</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;600&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&display=swap">
<style>{css}</style>
<script>
MathJax = {{ tex: {{ inlineMath: [['$','$']], displayMath: [['$$','$$']] }}, svg: {{ fontCache: 'global', scale: 0.95 }} }};
</script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/mathjax/3.2.2/es5/tex-svg.min.js"></script>
<div class="wrap">
<header class="top">
  <p class="eyebrow">Documento de trabajo · validación empírica</p>
  <h1>Deuda remunerada, tasa de interés y crédito en la Argentina</h1>
  <p class="sub">Extensión del modelo de Sargent y Wallace (1981) con tasa endógena: qué dicen los datos sobre
  las hipótesis H1, H2 y H9. Pedro Nicolás Bonafé · capítulo empírico de la tesis · versión del {fecha}.</p>
</header>
<div class="tabs" role="tablist" aria-label="Secciones del documento">
{botones}
</div>
{paneles}
</div>
<script>
(function () {{
  const botones = document.querySelectorAll('.tabs button');
  const paneles = document.querySelectorAll('.panel');
  function mostrar(id) {{
    botones.forEach(b => b.setAttribute('aria-selected', b.dataset.tab === id ? 'true' : 'false'));
    paneles.forEach(p => {{ p.hidden = p.id !== id; }});
    try {{ localStorage.setItem('tab-sw', id); }} catch (e) {{}}
  }}
  botones.forEach(b => b.addEventListener('click', () => {{ mostrar(b.dataset.tab); window.scrollTo(0, 0); }}));
  document.addEventListener('click', e => {{
    const a = e.target.closest('a[href^="#"]');
    if (!a) return;
    const destino = document.getElementById(a.getAttribute('href').slice(1));
    const panel = destino && destino.closest('.panel');
    if (panel && panel.hidden) mostrar(panel.id);
  }});
  let inicial = 'documento';
  try {{ const g = localStorage.getItem('tab-sw'); if (g && document.getElementById(g)) inicial = g; }} catch (e) {{}}
  mostrar(inicial);
}})();
</script>
"""


def panel(id_, cuerpo, toc, intro="") -> str:
    return (f'<div class="panel" id="{id_}" role="tabpanel">{intro}<div class="layout">'
            f'<nav class="toc" aria-label="Índice">{toc_html(toc)}</nav><main>{cuerpo}</main></div></div>')


def main() -> None:
    reusar = "--sin-ejecutar" in sys.argv
    sys.path.insert(0, str(AQUI))
    import contenido  # noqa: E402  (después de fijar el path)

    pestañas = [("documento", "Documento de trabajo")]
    paneles = []

    cuerpo_doc, toc_doc = contenido.documento()
    paneles.append(panel("documento", cuerpo_doc, toc_doc))

    for hip, nbs in NOTEBOOKS.items():
        partes, toc = [], []
        for k, (rel, titulo) in enumerate(nbs):
            print(f"{hip}: {rel}")
            nb = ejecutar(rel, reusar)
            h, t = render_nb(nb, f"{hip.lower()}n{k}_", titulo, rel)
            partes.append(h)
            toc += t
        intro = f'<p class="nota panel-intro">{contenido.INTRO_NOTEBOOKS[hip]}</p>'
        paneles.append(panel(hip.lower(), "".join(partes), toc, intro))
        pestañas.append((hip.lower(), f"Notebooks {hip}"))

    cuerpo_rep, toc_rep = contenido.replicacion()
    paneles.append(panel("replicacion", cuerpo_rep, toc_rep))
    pestañas.append(("replicacion", "Datos y replicación"))

    botones = "\n".join(f'<button role="tab" data-tab="{i}" aria-selected="false">{html.escape(t)}</button>'
                        for i, t in pestañas)
    pagina = PLANTILLA.format(css=CSS, botones=botones, paneles="\n".join(paneles),
                              fecha=time.strftime("%d-%m-%Y"))
    SALIDA.write_text(pagina, encoding="utf-8")
    print(f"\n{SALIDA} ({SALIDA.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
