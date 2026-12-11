"""Arma el HTML del documento de trabajo a partir del notebook ejecutado.

Uso (desde cualquier carpeta):   python proyecto_final_macro3/documento_trabajo/codigo/armar_html.py

Entradas
  - documento_trabajo/documento_trabajo_macro3.ipynb      notebook ejecutado (construir_notebook.py)
  - documento_trabajo/resultados/conciliacion_paper.csv
  - documento_trabajo/resultados/*.csv                  resultados que el notebook guarda
  - empirico/datos/paneles/*.csv                    paneles versionados (se embeben para descargar)
Salida
  - documento_trabajo/documento_trabajo_macro3.html         documento autocontenido (las figuras y los CSV van
                                                    embebidos; las ecuaciones y tablas las dibuja MathJax)
"""
import base64
import html
import re
from pathlib import Path

import mistune
import nbformat
import pandas as pd

TC = Path(__file__).resolve().parents[1]          # proyecto_final_macro3/documento_trabajo
PF = TC.parent                                     # proyecto_final_macro3
RAIZ = PF.parent                                   # raíz del repositorio
PANELES = RAIZ / "empirico" / "datos" / "paneles"
NB = TC / "documento_trabajo_macro3.ipynb"
SALIDA = TC / "documento_trabajo_macro3.html"
REPO = "https://github.com/pedro-bonafe/sw-tasa-endogena"

MD = mistune.create_markdown(plugins=["table", "strikethrough"], escape=False)


def md2html(s):
    """Markdown -> HTML protegiendo la matemática ($$…$$ y $…$) para que la dibuje MathJax."""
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


def resaltar_python(code):
    out = []
    for l in html.escape(code).splitlines():
        if l.lstrip().startswith("#"):
            out.append(f'<span class="c">{l}</span>')
        else:
            out.append(re.sub(r"(\s#\s.*)$", r'<span class="c">\1</span>', l))
    return "\n".join(out)


def ar(x, dec=1):
    s = f"{x:,.{dec}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def tam(p):
    b = p.stat().st_size
    return f"{ar(b / 1e6, 1)} MB" if b >= 1e6 else f"{ar(b / 1e3, 0)} KB"


def data_uri(p, mime="text/csv"):
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"


# ---------------------------------------------------------------- notebook -> HTML
nb = nbformat.read(NB, as_version=4)


def render(nb, pref="nb"):
    cuerpo, toc = [], []
    for c in nb.cells:
        if c.cell_type == "markdown":
            src = c.source
            es_analisis = src.lstrip().startswith("<!-- analisis -->")
            h = md2html(src)

            def ancla(m):
                nivel, texto = m.group(1), m.group(2)
                slug = f"{pref}{len(toc)}"
                if nivel in ("1", "2"):
                    toc.append((nivel, slug, html.unescape(re.sub(r"<.*?>", "", texto))))
                return f'<h{nivel} id="{slug}">{texto}</h{nivel}>'
            h = re.sub(r"<h([1-3])>(.*?)</h\1>", ancla, h)
            clase = "md respuesta" if es_analisis else "md"
            cuerpo.append(f'<section class="{clase}">{h}</section>')
            continue
        if c.source.strip():
            n = c.source.count("\n") + 1
            abierto = " open" if n <= 40 else ""
            cuerpo.append(f'<details class="py"{abierto}><summary><span class="chip">Python</span> '
                          f'Código ({n} líneas)</summary><pre class="code">{resaltar_python(c.source)}</pre></details>')
        for o in c.outputs:
            d = o.get("data", {})
            if o.get("output_type") == "stream":
                if o.get("name") == "stderr":
                    continue
                cuerpo.append(f'<pre class="out">{html.escape(o["text"])}</pre>')
            elif o.get("output_type") == "error":
                cuerpo.append(f'<pre class="out err">{html.escape(o.get("ename", ""))}: {html.escape(o.get("evalue", ""))}</pre>')
            elif "image/png" in d:
                cuerpo.append(f'<figure><img src="data:image/png;base64,{d["image/png"]}" alt="Figura del notebook"></figure>')
            elif "text/latex" in d:
                cuerpo.append(f'<div class="tabla">{html.escape(d["text/latex"], quote=False)}</div>')
            elif "text/markdown" in d:
                cuerpo.append(f'<div class="tabla-tit">{md2html(d["text/markdown"])}</div>')
            elif "text/html" in d:
                cuerpo.append(f'<div class="tabla">{d["text/html"]}</div>')
    toc_html = "".join(f'<a class="t{n}" href="#{s}">{html.escape(t)}</a>' for n, s, t in toc)
    return "".join(cuerpo), toc_html


cuerpo_nb, toc_nb = render(nb)

# ---------------------------------------------------------------- pestaña Datos
FUENTES = [
    ("BCRA, API de Estadísticas Monetarias v4.0", "https://api.bcra.gob.ar/estadisticas/v4.0/monetarias",
     "deuda remunerada (LEBAC/NOBAC, LELIQ/NOTALIQ, pases), BADLAR, pases a 1 día, préstamos, tipo de cambio mayorista, REM, inflación; "
     "tasas activas de documentos a sola firma (1216) y adelantos (1199), sección 4.8"),
    ("BCRA, planillas Excel (ITCRM e IPMP)", "https://www.bcra.gob.ar/PublicacionesEstadisticas/Indices_tipo_cambio_multilateral.asp",
     "tipo de cambio real multilateral e índice de precios de materias primas"),
    ("BCRA, información de entidades financieras (balances, .7z)", "https://www.bcra.gob.ar/SistemasFinancierosYdePagos/Entidades_financieras.asp",
     "balances mensuales por banco: panel de bancos (sección 6) y detalle de depósitos por tipo de cuenta en cinco meses (sección 6.10)"),
    ("Series de Tiempo de la Argentina (datos.gob.ar)", "https://apis.datos.gob.ar/series/api/",
     "FBKF trimestral y su deflactor, EMAE, población, IPC (INDEC)"),
    ("FRED, Reserva Federal de St. Louis", "https://fred.stlouisfed.org/", "tasa de fondos federales (DFF) y VIX (VIXCLS)"),
    ("Ámbito Financiero", "https://www.ambito.com/contenidos/riesgo-pais-historico.html", "riesgo país (EMBI), dólar informal y CCL"),
]
fuentes_html = "".join(f'<tr><td><a href="{u}" target="_blank" rel="noopener">{html.escape(n)}</a></td><td>{html.escape(q)}</td></tr>'
                       for n, u, q in FUENTES)

PANEL_DESC = {
    "panel_diario.csv": "Panel diario 1996–2026: tasas, deuda del BCRA, EMBI, tipos de cambio (eslabón 1).",
    "panel_mensual.csv": "Panel mensual 1996–2026: Figura 1, tasa real ex ante, serie agregada del desarme (sección 5).",
    "panel_trimestral.csv": "Panel trimestral 1996–2026: FBKF, crédito, tasa real (eslabón 2).",
    "panel_bancos_mensual.csv": "Panel mensual por banco, ene-2021 a ago-2026: balances de 81 entidades (sección 6).",
    "diccionario_variables_panel.csv": "Diccionario de las variables construidas: de qué series salen y cómo se transforman.",
}
EMBEBER_MAX = 2_000_000   # el panel diario (6 MB) no se embebe: se enlaza
filas_pan = []
for nombre, desc in PANEL_DESC.items():
    p = PANELES / nombre
    if not p.exists():
        continue
    rel = f"../../empirico/datos/paneles/{nombre}"
    if nombre.startswith("panel_"):
        t = pd.read_csv(p, nrows=None, usecols=[0])
        n_filas = len(t)
        n_cols = len(pd.read_csv(p, nrows=0).columns) - 1   # sin la columna de fecha
        dims = f"{ar(n_filas, 0)} × {n_cols}"
    else:
        dims = ""
    if p.stat().st_size <= EMBEBER_MAX:
        desc_btn = f'<a class="btn-s" href="{data_uri(p)}" download="{nombre}">Descargar</a>'
    else:
        desc_btn = f'<a class="btn-s sec" href="{REPO}/blob/main/empirico/datos/paneles/{nombre}" target="_blank" rel="noopener">En GitHub</a>'
    filas_pan.append(f"<tr><td><code>{nombre}</code></td><td>{html.escape(desc)}</td><td class='n'>{dims}</td>"
                     f"<td class='n'>{tam(p)}</td><td>{desc_btn} <a class='btn-s sec' href='{rel}'>Copia local</a></td></tr>")
paneles_html = "".join(filas_pan)

BCRA_AUX = PANELES.parent / "bcra"
AUX_DESC = {
    "tasas_activas_mensual.csv": ("descargar_tasas_activas.py",
                                  "TNA mensual de documentos a sola firma (1216) y adelantos en cuenta corriente (1199), sección 4.8."),
    "depositos_detalle_entidades.csv": ("descargar_depositos_detalle.py",
                                        "Depósitos por tipo de cuenta y banco en nov-22, nov-23, jun-24, jun-25 y ago-26, sección 6.10."),
}
filas_aux = []
for nombre, (script, desc) in AUX_DESC.items():
    p_ = BCRA_AUX / nombre
    if not p_.exists():
        continue
    n_filas = len(pd.read_csv(p_, usecols=[0]))
    n_cols = len(pd.read_csv(p_, nrows=0).columns)
    filas_aux.append(f"<tr><td><code>{nombre}</code></td><td>{html.escape(desc)} Lo descarga <code>{script}</code>.</td>"
                     f"<td class='n'>{ar(n_filas, 0)} × {n_cols}</td><td class='n'>{tam(p_)}</td>"
                     f"<td><a class='btn-s' href='{data_uri(p_)}' download='{nombre}'>Descargar</a> "
                     f"<a class='btn-s sec' href='../../empirico/datos/bcra/{nombre}'>Copia local</a></td></tr>")
aux_html = "".join(filas_aux)

dic = pd.read_csv(PANELES / "diccionario_variables_panel.csv", encoding="utf-8-sig")
dic_html = dic.fillna("").to_html(index=False, classes="dic", border=0, escape=True)

RES_DESC = {
    "conciliacion_paper.csv": "Cifras del notebook contra las del paper (sección 7.1).",
    "h1_proyecciones_locales_embi.csv": "Proyección local del EMBI, nivel y diferencias, h = 1…20 (Tabla 3.5, Figura 3.1).",
    "h2_fbkf_deflactores.csv": "FBKF con cuatro deflactores (Tablas 4.1 y 4.6).",
    "h2_fbkf_dos_shocks.csv": "FBKF: tasa y stock con confusores (Tabla 4.2).",
    "h2_fbkf_misma_muestra.csv": "FBKF: los dos shocks en la misma muestra (Tabla 4.3).",
    "h2_credito_dos_shocks.csv": "Crédito privado como dependiente (Tabla 4.6, panel B).",
    "h2_proyecciones_locales.csv": "Proyecciones locales, h = 0…8 (Tabla 4.7, Figura 4.2).",
    "h9_its_quiebres.csv": "Series de tiempo interrumpidas (Tabla 5.1).",
    "h9_its_efecto_total.csv": "Efecto total de los dos quiebres (Tabla 5.2).",
    "h9_estudio_eventos_desvios.csv": "Desvíos contra los contrafactuales (Tabla 5.3, Figura 5.1).",
    "h9_bancos_composicion_activo.csv": "Composición del activo del sistema (Tabla 6.2, Figura 6.1).",
    "h9_bancos_estudio_eventos.csv": "Estudio de eventos por banco (Tabla 6.6, Figura 6.2).",
    "h9_bancos_robustez.csv": "Variantes del estudio de eventos (Tabla 6.7).",
    "h9_bancos_did_tramos.csv": "DiD por tramo (Tablas 6.8 y 6.9).",
    "h9_bancos_fondeo.csv": "Depósitos y tasa pasiva (Tabla 6.10, panel A).",
    "h9_bancos_exposicion_alternativa.csv": "Exposición medida antes del tratamiento (Tabla 6.10, panel B).",
    "h9_bancos_reasignacion_did.csv": "Cocientes de fondeo (Tabla 6.11).",
    "h9_bancos_reasignacion_terciles.csv": "Participación por tercil de exposición (Tabla 6.12).",
    "h9_bancos_reasignacion_regresion.csv": "Regresión de corte transversal (Tabla 6.13).",
    "h2_tasa_activa.csv": "FBKF ante la tasa real con BADLAR, documentos y adelantos: 72 regresiones (Tablas 4.10 y 4.11).",
    "h2_tasa_activa_lp.csv": "Proyecciones locales con las tres tasas (Tabla 4.12).",
    "h9_descomposicion_credito.csv": "Crédito real: remonetización e intermediación (Tabla 5.4, Figura 5.2).",
    "h9_bancos_placebo_fecha.csv": "Placebo de fecha, 13 fechas falsas × 4 dependientes (Tabla 6.14, Figura 6.4).",
    "h9_bancos_inferencia.csv": "Tabla 2 con p agrupado, de permutación y wild bootstrap (Tabla 6.15).",
    "h9_bancos_depositos_vista.csv": "Depósitos por tipo de cuenta, diferencias largas entre bancos (Tabla 6.17, Figura 6.5).",
}
filas_res = []
for nombre, desc in RES_DESC.items():
    p = TC / "resultados" / nombre
    if p.exists():
        filas_res.append(f"<tr><td><code>{nombre}</code></td><td>{html.escape(desc)}</td><td class='n'>{tam(p)}</td>"
                         f"<td><a class='btn-s' href='{data_uri(p)}' download='{nombre}'>Descargar</a></td></tr>")
resultados_html = "".join(filas_res)

# ---------------------------------------------------------------- pestaña Conciliación
conc = pd.read_csv(TC / "resultados" / "conciliacion_paper.csv")
CLASE = {"coincide": "ok", "≈": "casi", "cualitativa": "cual", "difiere": "mal"}


def num(x):
    if pd.isna(x):
        return "–"
    x = float(x)
    if abs(x) >= 100:
        return ar(x, 1)
    if abs(x) >= 1:
        return ar(x, 2)
    return ar(x, 3)


filas_c = "".join(
    f'<tr class="{CLASE.get(r.estado, "")}"><td>{html.escape(r.seccion)}</td><td class="izq">{html.escape(r.cifra)}</td>'
    f'<td>{num(r.notebook)}</td><td>{num(r.paper)}</td><td>{html.escape(r.estado)}</td>'
    f'<td class="izq fuente">{html.escape(str(r.fuente_paper))}</td></tr>'
    for r in conc.itertuples())
cuenta = conc["estado"].value_counts()
resumen_conc = " · ".join(f"<b>{cuenta.get(k, 0)}</b> {k}" for k in ["coincide", "≈", "cualitativa", "difiere"])
A = {}
exec((Path(__file__).with_name("analisis.py")).read_text(encoding="utf-8"), A)
analisis_conc = md2html(A.get("CONCILIACION", ""))

CSS = """
:root { --bg:#f6f7f9; --panel:#ffffff; --fg:#1c2430; --muted:#5b6676; --line:#dde2e9; --accent:#1f4e79;
  --accent-2:#a3214a; --code-bg:#eef2f7; --ok:#1d7a46; --warn:#9a6a00; --bad:#b3261e; --cual:#5b6676;
  --f-head:"IBM Plex Sans", "Segoe UI", system-ui, sans-serif; --f-body:"Source Serif 4", Georgia, serif;
  --f-mono:"IBM Plex Mono", Consolas, monospace; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg:#0f141b; --panel:#161d27; --fg:#e3e8ef;
  --muted:#9aa6b6; --line:#2a3442; --accent:#7fb0e0; --accent-2:#e77a9c; --code-bg:#1b2431;
  --ok:#5cc58a; --warn:#e0b04a; --bad:#ef7a72; --cual:#9aa6b6; color-scheme: dark; } }
body { background:var(--bg); color:var(--fg); font-family:var(--f-body); font-size:16px; line-height:1.55; margin:0; }
.wrap { max-width:1220px; margin:0 auto; padding-block:24px 64px;
  padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); }
header.top h1 { font-family:var(--f-head); font-size:1.7rem; margin:0 0 4px; text-wrap:balance; }
header.top p { color:var(--muted); margin:0; font-family:var(--f-head); font-size:.92rem; }
.tabs { display:flex; gap:8px; flex-wrap:wrap; margin:20px 0 16px; border-bottom:1px solid var(--line); }
.tabs button { font-family:var(--f-head); font-size:.95rem; background:none; border:0; padding:10px 14px; color:var(--muted);
  border-bottom:3px solid transparent; cursor:pointer; }
.tabs button[aria-selected="true"] { color:var(--fg); border-bottom-color:var(--accent); font-weight:600; }
.tabs button:focus-visible, a:focus-visible, summary:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
.layout { display:grid; grid-template-columns:250px minmax(0,1fr); gap:28px; }
nav.toc { position:sticky; top:12px; align-self:start; max-height:calc(100vh - 24px); overflow:auto; font-family:var(--f-head);
  font-size:.82rem; display:flex; flex-direction:column; gap:2px; }
nav.toc a { color:var(--muted); text-decoration:none; padding:3px 6px; border-radius:4px; }
nav.toc a.t1 { color:var(--fg); font-weight:600; margin-top:8px; }
nav.toc a:hover { background:var(--code-bg); color:var(--fg); }
main { min-width:0; }
section.md { max-width:80ch; }
section.md h1, section.md h2, section.md h3, section.md h4 { font-family:var(--f-head); text-wrap:balance; line-height:1.25; }
section.md h1 { font-size:1.6rem; border-top:2px solid var(--fg); padding-top:18px; margin-top:44px; }
section.md h2 { font-size:1.28rem; margin-top:34px; }
section.md h3 { font-size:1.06rem; }
section.md table, .panel-doc table { border-collapse:collapse; font-size:.86rem; display:block; overflow-x:auto; }
section.md td, section.md th { border:1px solid var(--line); padding:4px 8px; vertical-align:top; }
code { font-family:var(--f-mono); font-size:.86em; background:var(--code-bg); padding:1px 4px; border-radius:3px; }
a { color:var(--accent); }
section.respuesta { background:var(--panel); border:1px solid var(--line); border-left:4px solid var(--accent-2);
  padding:4px 20px 8px; margin:18px 0 26px; border-radius:4px; }
section.respuesta strong:first-child { color:var(--accent-2); }
.chip { background:var(--accent); color:var(--panel); font-size:.72rem; letter-spacing:.06em; text-transform:uppercase;
  padding:2px 8px; border-radius:3px; }
details.py { margin:10px 0 4px; }
summary { font-family:var(--f-head); font-size:.88rem; cursor:pointer; color:var(--accent); padding:4px 0; }
pre { overflow-x:auto; font-family:var(--f-mono); font-size:.79rem; line-height:1.45; padding:12px; border-radius:4px; margin:6px 0 10px; }
pre.code { background:var(--code-bg); color:var(--fg); }
pre.code .c { color:var(--muted); font-style:italic; }
pre.out { background:var(--panel); border:1px solid var(--line); color:var(--fg); }
pre.err { color:var(--bad); }
.tabla { overflow-x:auto; margin:4px 0 6px; font-size:.9rem; }
.tabla-tit { font-family:var(--f-head); font-size:.9rem; margin-top:14px; max-width:90ch; }
.tabla-tit p { margin:0 0 4px; } .tabla-tit small { color:var(--muted); }
figure { margin:14px 0; } figure img { max-width:100%; height:auto; background:#fff; border:1px solid var(--line); border-radius:4px; }
.panel-doc { max-width:1000px; }
.panel-doc h2 { font-family:var(--f-head); font-size:1.3rem; margin-top:30px; }
.panel-doc h3 { font-family:var(--f-head); font-size:1.05rem; margin-top:22px; }
.panel-doc p, .panel-doc li { max-width:85ch; }
table.lista { border-collapse:collapse; font-family:var(--f-head); font-size:.86rem; width:100%; }
table.lista th, table.lista td { border-bottom:1px solid var(--line); padding:6px 10px; text-align:left; vertical-align:top; }
table.lista td.n { text-align:right; white-space:nowrap; font-variant-numeric:tabular-nums; }
table.lista td:last-child { white-space:nowrap; }
.scroll { overflow:auto; max-height:560px; border:1px solid var(--line); border-radius:4px; }
table.dic { border-collapse:collapse; font-size:.8rem; font-family:var(--f-head); }
table.dic th { position:sticky; top:0; background:var(--panel); }
table.dic th, table.dic td { border-bottom:1px solid var(--line); padding:4px 8px; text-align:left; vertical-align:top; }
table.dic td:first-child { font-family:var(--f-mono); white-space:nowrap; }
table.conc { border-collapse:collapse; font-family:var(--f-head); font-size:.84rem; font-variant-numeric:tabular-nums; }
table.conc th, table.conc td { border-bottom:1px solid var(--line); padding:5px 10px; text-align:right; vertical-align:top; }
table.conc .izq { text-align:left; } table.conc .fuente { color:var(--muted); font-size:.8rem; }
tr.ok td:nth-child(5) { color:var(--ok); } tr.casi td:nth-child(5) { color:var(--warn); }
tr.cual td:nth-child(5) { color:var(--cual); } tr.mal td:nth-child(5) { color:var(--bad); font-weight:600; }
tr.mal { background:color-mix(in srgb, var(--bad) 8%, transparent); }
.btn { display:inline-block; font-family:var(--f-head); background:var(--accent); color:var(--panel); text-decoration:none;
  padding:10px 18px; border-radius:5px; font-weight:600; }
.btn-s { display:inline-block; font-family:var(--f-head); font-size:.8rem; background:var(--accent); color:var(--panel);
  text-decoration:none; padding:3px 10px; border-radius:4px; }
.btn-s.sec { background:none; color:var(--accent); border:1px solid var(--accent); }
.nota { color:var(--muted); font-family:var(--f-head); font-size:.88rem; max-width:95ch; }
@media (max-width: 860px) { .layout { grid-template-columns:1fr; } nav.toc { position:static; max-height:240px; } }
"""

JS = """
const tabs = document.querySelectorAll('.tabs button');
const ids = [...tabs].map(b => b.dataset.tab);
function mostrar(id) {
  tabs.forEach(b => b.setAttribute('aria-selected', b.dataset.tab === id ? 'true' : 'false'));
  document.querySelectorAll('.panel').forEach(p => p.hidden = p.id !== id);
  const panel = document.getElementById(id);
  if (window.MathJax && MathJax.typesetPromise && panel && !panel.dataset.mj) {
    panel.dataset.mj = '1'; MathJax.typesetPromise([panel]).catch(() => {});
  }
}
tabs.forEach(b => b.addEventListener('click', () => { mostrar(b.dataset.tab); try { history.replaceState(null, '', '#' + b.dataset.tab); } catch (e) {} }));
const h = (location.hash || '').slice(1);
mostrar(ids.includes(h) ? h : 'campo');
"""

MATHJAX = """<script>window.MathJax = { tex: { inlineMath: [['$','$']], displayMath: [['$$','$$']] }, chtml: { scale: 0.95 },
  startup: { typeset: false, pageReady: () => MathJax.startup.defaultPageReady().then(() => {
    const p = document.querySelector('.panel:not([hidden])'); if (p) { p.dataset.mj = '1'; return MathJax.typesetPromise([p]); } }) } };</script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/mathjax/3.2.2/es5/tex-chtml.min.js"></script>"""

FONTS = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&'
         'family=IBM+Plex+Sans:wght@400;600&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&display=swap">')

REPLICACION = f"""
<h2>Cómo se arma este documento</h2>
<p>Todo sale de los paneles versionados en <code>empirico/datos/paneles/</code>: no hace falta descargar nada para
reproducir el notebook. Desde la raíz del repositorio:</p>
<pre class="code">python proyecto_final_macro3/documento_trabajo/codigo/construir_notebook.py
python proyecto_final_macro3/documento_trabajo/codigo/armar_html.py</pre>
<p>El primero arma <code>documento_trabajo_macro3.ipynb</code> a partir de las partes <code>codigo/nb_00_intro.py</code> …
<code>nb_08_conclusion.py</code> y los textos de <code>codigo/analisis.py</code>, y lo ejecuta (unos dos minutos). Con
<code>--sin-ejecutar</code> solo lo escribe. El segundo convierte el notebook ejecutado en este HTML.</p>
<h3>Qué escribe el notebook</h3>
<ul>
<li><code>documento_trabajo/figuras/*.png</code>: cada figura, a 200 dpi.</li>
<li><code>documento_trabajo/tablas/*.tex</code>: cada tabla en formato <i>booktabs</i>, lista para <code>\\input</code>.</li>
<li><code>documento_trabajo/resultados/*.csv</code>: los coeficientes de cada estimación, con más decimales que las tablas.</li>
</ul>
<h3>Cómo se relaciona con el resto del repositorio</h3>
<ul>
<li>Los paneles se construyen con <code>empirico/datos/</code> (descarga y armonización: <code>armonizar_datos.py</code>).
Si se reconstruyen, hay que volver a correr el notebook y revisar la conciliación.</li>
<li>Los notebooks exploratorios originales están en <code>empirico/H1</code>, <code>H2</code> y <code>H9</code>; este
notebook rehace sus estimaciones y la sección 7.2 verifica que los resultados coincidan con sus CSV.</li>
<li>Las tablas del paper se generan con <code>proyecto_final_macro3/codigo/tablas_paper.py</code> y la Figura 1 con
<code>codigo/fig1_motivacion.py</code>; las del notebook son una reconstrucción independiente.</li>
</ul>
<p>Repositorio: <a href="{REPO}" target="_blank" rel="noopener">{REPO}</a>. Versiones probadas de las librerías:
<code>requirements.txt</code> en la raíz.</p>
"""

contenido = f"""<title>Documento de trabajo — Deuda remunerada del BCRA y crédito privado</title>
{FONTS}
<style>{CSS}</style>
@@CUERPO@@<div class="wrap">
<header class="top">
  <h1>¿Desplazó la deuda remunerada del BCRA al crédito privado? — Documento de trabajo</h1>
  <p>Pedro Bonafé — Macroeconomía III, Maestría en Economía, Universidad del CEMA · diciembre de 2026</p>
  <p>Todo lo hecho para el paper, paso a paso: datos, código, tablas, gráficos, cómo leerlos y qué dicen</p>
</header>
<div class="tabs" role="tablist">
  <button role="tab" data-tab="campo" aria-selected="true">Documento de trabajo</button>
  <button role="tab" data-tab="datos" aria-selected="false">Datos</button>
  <button role="tab" data-tab="conciliacion" aria-selected="false">Conciliación con el paper</button>
  <button role="tab" data-tab="paper" aria-selected="false">Paper</button>
  <button role="tab" data-tab="replicacion" aria-selected="false">Replicación</button>
</div>
<div class="panel" id="campo">
  <p class="nota">El notebook <code>documento_trabajo_macro3.ipynb</code> completo y ejecutado: cada bloque de código con
  su explicación, sus salidas, las tablas (dibujadas con MathJax), los gráficos, cómo leer cada uno y, en los recuadros
  con borde rojo, el análisis de los resultados. Los bloques de código de más de 40 líneas están plegados: hacé clic en
  “Código” para verlos.</p>
  <div class="layout"><nav class="toc" aria-label="Índice del notebook">{toc_nb}</nav><main>{cuerpo_nb}</main></div>
</div>
<div class="panel panel-doc" id="datos" hidden>
  <h2>Acceso a los datos</h2>
  <p>El trabajo usa cuatro paneles construidos con código a partir de fuentes públicas. Los paneles chicos se pueden
  descargar desde acá (van embebidos en este archivo); el diario, que pesa 6 MB, está en el repositorio. “Copia local”
  abre el archivo del repositorio clonado, si este HTML se abre desde su carpeta.</p>
  <h3>Paneles</h3>
  <table class="lista"><thead><tr><th>Archivo</th><th>Contenido</th><th>Filas × columnas</th><th>Tamaño</th><th></th></tr></thead>
  <tbody>{paneles_html}</tbody></table>
  <h3>Datos auxiliares (fuera de los paneles)</h3>
  <p>Dos análisis posteriores al paper usan series del BCRA que no forman parte de los paneles versionados. Las bajan
  scripts propios de <code>empirico/datos/bcra/</code>, que no modifican los paneles.</p>
  <table class="lista"><thead><tr><th>Archivo</th><th>Contenido</th><th>Filas × columnas</th><th>Tamaño</th><th></th></tr></thead>
  <tbody>{aux_html}</tbody></table>
  <h3>Fuentes</h3>
  <table class="lista"><thead><tr><th>Fuente</th><th>Qué se toma</th></tr></thead><tbody>{fuentes_html}</tbody></table>
  <p class="nota">La descarga y la armonización están en <code>empirico/datos/</code>; la metodología, en
  <code>empirico/datos/paneles/metodologia_limpieza_armonizacion.md</code>. La sección 1 del notebook detalla qué
  variables usa este trabajo, su cobertura y cómo se construyen la deuda remunerada y la tasa real.</p>
  <h3>Diccionario de las variables construidas</h3>
  <div class="scroll">{dic_html}</div>
  <h3>Resultados que guarda el notebook</h3>
  <table class="lista"><thead><tr><th>Archivo</th><th>Contenido</th><th>Tamaño</th><th></th></tr></thead>
  <tbody>{resultados_html}</tbody></table>
</div>
<div class="panel panel-doc" id="conciliacion" hidden>
  <h2>Conciliación: el notebook contra el paper</h2>
  <p>Cada cifra que el paper cita se recalculó en el notebook. “Coincide”: igual al decimal que informa el paper;
  “≈”: igual al redondeo del texto; “cualitativa”: el paper afirma algo sin número y el cálculo lo confirma;
  “difiere”: hay que revisar el texto.</p>
  <p>{resumen_conc}</p>
  <section class="md respuesta">{analisis_conc}</section>
  <div class="scroll" style="max-height:none"><table class="conc"><thead><tr><th class="izq">Sección</th><th class="izq">Cifra</th>
  <th>Notebook</th><th>Paper</th><th>Estado</th><th class="izq">Dónde lo dice el paper</th></tr></thead>
  <tbody>{filas_c}</tbody></table></div>
</div>
<div class="panel panel-doc" id="paper" hidden>
  <h2>El paper</h2>
  <p>“¿Desplazó la deuda remunerada del BCRA al crédito privado?”, trabajo final de Macroeconomía III. La respuesta
  corta: el canal de precios funciona (la tasa real deprime la inversión), el de cantidad no aparece (los bancos que
  más deuda del BCRA tenían no prestaron más al liberarse su balance) y la sensibilidad de la tasa a la deuda
  (φ) no está identificada.</p>
  <p><a class="btn" href="../paper.pdf" target="_blank" rel="noopener">Abrir el paper (PDF)</a></p>
  <p class="nota">El enlace abre <code>proyecto_final_macro3/paper.pdf</code>, por eso funciona cuando este HTML se abre
  desde su carpeta del repositorio. Fuente LaTeX: <code>proyecto_final_macro3/paper.tex</code>.</p>
</div>
<div class="panel panel-doc" id="replicacion" hidden>{REPLICACION}</div>
</div>
{MATHJAX}
<script>{JS}</script>
"""

cabeza, cuerpo_html = contenido.split("@@CUERPO@@")
NL = "\n"
doc = ("<!doctype html>" + NL + '<html lang="es">' + NL + "<head>" + NL + '<meta charset="utf-8">' + NL
       + '<meta name="viewport" content="width=device-width, initial-scale=1">' + NL
       + cabeza + "</head>" + NL + "<body>" + NL + cuerpo_html + "</body>" + NL + "</html>" + NL)
SALIDA.write_text(doc, encoding="utf-8")
print("escrito", SALIDA, f"({len(doc) / 1e6:.1f} MB)")
