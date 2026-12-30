# Sargent & Wallace con tasa endógena — replicación

Capítulo de tesis doctoral en macroeconomía: extensión del modelo de "aritmética monetarista
desagradable" de Sargent y Wallace (1981) a economías emergentes, con prima de riesgo soberano
endógena ($r_t=\bar r+\phi\,b_{t-1}$), déficit endógeno ($d_t=\bar d+\gamma\,r_{t-1}$) y un parámetro de
esterilización $z$. Incluye la validación empírica para Argentina (hipótesis H1–H9) y un paper
derivado para Macroeconomía III (UCEMA).

Este README explica **cómo reproducir cada número y cada figura** a partir de las fuentes.

## Replicación de punta a punta (resumen)

Todos los comandos se corren desde la raíz del repositorio salvo donde se indica `cd`.

| Paso | Qué hace | Comando | Salida |
|---|---|---|---|
| 1. Descarga | Series del BCRA, fuentes externas y balances por banco | ver [Paso 1](#paso-1--datos-opcional-los-paneles-ya-están-versionados) | `empirico/datos/{bcra,externas}/*.csv` |
| 2. Paneles | Armoniza y valida | `cd empirico/datos && python paneles/armonizar_datos.py && python validar_datos.py` | `empirico/datos/paneles/panel_*.csv` |
| 3. Notebooks | Estimaciones de H1, H2 y H9 | ver [Paso 2](#paso-2--estimaciones) | `empirico/H*/resultados/*.csv`, `proyecto_final_macro3/figuras/fig_h*.png` |
| 4. Tablas y figuras del paper | Tablas LaTeX desde los CSV y Figura 1 | `python proyecto_final_macro3/codigo/tablas_paper.py` y `python proyecto_final_macro3/codigo/fig1_motivacion.py` | `proyecto_final_macro3/tablas/*.tex`, `figuras/fig1_motivacion.{pdf,png}` |
| 5. Paper | Compila | `cd proyecto_final_macro3 && pdflatex paper && bibtex paper && pdflatex paper && pdflatex paper` | `proyecto_final_macro3/paper.pdf` |

Los paneles (paso 2) están versionados, así que los pasos 3 a 5 reproducen exactamente el paper sin volver a
descargar nada. El orden importa: las tablas del paper (paso 4) leen los CSV que escriben los notebooks
(paso 3).

## Estructura

| Carpeta | Contenido |
|---|---|
| `teorico/` | Manuscritos LaTeX, `referencias.bib`, material de referencia |
| `empirico/datos/` | Pipeline de datos: descarga (BCRA, fuentes externas) → paneles armonizados → validación |
| `empirico/H1` … `empirico/H9` | Un notebook (o más) por hipótesis, más `hallazgos.md` (bitácora) y `resultados/` (tablas CSV) |
| `proyecto_final_macro3/` | Paper de Macroeconomía III: `paper.tex`, `codigo/`, `figuras/`, `documento_trabajo/` (notebook y HTML de revisión), `documento_trabajo_2018/` (ídem, crisis de 2018), `crisis_2018/` y `comentarios_profesor/` (datos, scripts e informes) |
| `scripts empiricos/` | Reservada: acá van las versiones normalizadas de los scripts cuando termine el análisis empírico |

## Requisitos

- **Python 3.13** y los paquetes de `requirements.txt`:
  ```
  pip install -r requirements.txt
  ```
- **LaTeX** (MiKTeX o TeX Live) con `pdflatex`, `biber` (manuscrito de tesis) y `bibtex` (paper de
  Macro III).
- **7-Zip** (`7z.exe` en el PATH o en `C:/Program Files/7-Zip`), solo para descargar los balances
  por banco. Los `.7z` mensuales (~1,2 GB en total) se guardan en `empirico/datos/bcra/entidades_crudos/`
  (no versionado) o en la carpeta que indique la variable `BCRA_ENTIDADES_CRUDOS`.
- **`FRED_API_KEY`** como variable de entorno, solo para descargar la tasa Fed y el VIX. Sin ella, el
  script de descarga saltea esas dos series y sigue.
  ```powershell
  $env:FRED_API_KEY = "..."
  ```

## Paso 1 — Datos (opcional: los paneles ya están versionados)

Los paneles `empirico/datos/paneles/panel_{diario,mensual,trimestral}.csv` y el panel por banco
`panel_bancos_mensual.csv` están en el repositorio y son **la base exacta que usan todos los resultados**
(agregados: versión del 27-sep-2026; bancos: 2021-01 a 2026-08, descargado el 1-dic-2026). Volver a descargar
puede cambiar los números, porque las fuentes revisan datos preliminares. Para reconstruirlos, corré
cada script **desde su propia carpeta**:

```
cd empirico/datos/bcra      && python descargar_series_bcra.py
cd ../externas              && python descargar_fuentes_externas.py
                               python descargar_deuda_tesoro.py
                               python actualizar_indec_hacienda.py   # y los demás actualizar_*.py
cd ../bcra                  && python descargar_balances_entidades.py  # H9: balances por banco (requiere 7-Zip)
                               python descargar_depositos_detalle.py   # H9 §12: depósitos por tipo de cuenta, 5 meses (no toca el panel)
                               python descargar_tasas_activas.py       # H2 §10: tasas de documentos y adelantos (no toca el panel)
cd ../paneles               && python armonizar_datos.py
cd ..                       && python validar_datos.py               # sale con código 1 si hay errores
```

La metodología de cada etapa está en `empirico/datos/*/metodologia_*.md`.

## Paso 2 — Estimaciones

Cada notebook lee solo los paneles. Ejecución headless, desde la carpeta de cada notebook (las rutas
internas son relativas):

```
cd empirico/H1 && jupyter nbconvert --to notebook --execute --inplace analisis_datos_completo.ipynb
cd ../H2       && jupyter nbconvert --to notebook --execute --inplace analisis_datos.ipynb
                  jupyter nbconvert --to notebook --execute --inplace analisis_tasa_real.ipynb
cd ../H9       && jupyter nbconvert --to notebook --execute --inplace estudio_eventos_agregado.ipynb
                  jupyter nbconvert --to notebook --execute --inplace estudio_eventos_bancos.ipynb
```

Tiempos aproximados: H1 30 s, cada H2 15–30 s, H9 agregado 15 s, H9 por banco 2 minutos.

| Notebook | Qué estima | Salidas |
|---|---|---|
| `empirico/H1/analisis_datos_completo.ipynb` | H1: deuda → tasa | (en el notebook) |
| `empirico/H2/analisis_datos.ipynb` | H2 v1: stock de deuda → FBKF, búsqueda de confusores | (en el notebook) |
| `empirico/H2/analisis_tasa_real.ipynb` | H2: tasa real ex ante como shock, crédito como dependiente, Newey-West, deflactores de FBKF, proyecciones locales h=0…8, robustez con la FBKF deflactada por INDEC (§9), tasa activa (documentos, adelantos) en vez de BADLAR (§10) | `H2/resultados/h2_*.csv`, `fig_h2_*.png` |
| `empirico/H9/estudio_eventos_agregado.ipynb` | H9: estudio de eventos mensual 2022–2026 del crédito real; descomposición del crédito en remonetización e intermediación (§4) | `H9/resultados/h9_*.csv`, `fig_h9_estudio_eventos.png`, `fig_h9_descomposicion_credito.png` |
| `empirico/H9/estudio_eventos_bancos.ipynb` | H9: exposición por banco a LELIQ/pases (nov-23, 2023, 2022) → crédito, deuda pública, depósitos por tipo y tasa pasiva; reasignación entre bancos (cocientes de fondeo, terciles de exposición, crédito sobre depósitos); inferencia con pocos bancos (placebo de fecha, permutación, wild cluster bootstrap, §11); depósitos a la vista por tipo de cuenta (§12) | `H9/resultados/h9_bancos_*.csv` (incl. `h9_bancos_reasignacion_*.csv` y las series mensuales por tercil que usa la presentación), `fig_h9_composicion_activo.png`, `fig_h9_bancos_estudio_eventos.png`, `fig_h9_reasignacion.png` |

Los resultados y su interpretación están en el `hallazgos.md` de cada hipótesis.

### Documento de trabajo empírico

`empirico/documento/documento_trabajo_empirico.html` reúne todo lo anterior en una sola página: el
documento de trabajo (modelo, datos, resultados de H1, H2 y H9, vínculo con la teoría) con tablas en
LaTeX, más los cinco notebooks completos. Se regenera con

```
python empirico/documento/armar_documento.py                 # re-ejecuta copias de los notebooks
python empirico/documento/armar_documento.py --sin-ejecutar  # reusa las copias de documento/_ejecutados/
```

La versión que re-ejecuta inyecta una celda de estilo y reescribe las figuras de `proyecto_final_macro3/figuras/`
con otra estética: después de correrla, `git checkout -- proyecto_final_macro3/figuras/`.

Las copias se ejecutan con una celda de estilo inyectada (`estilo_notebooks.py`: paleta y tipografía
comunes, tablas de pandas en LaTeX); los notebooks originales no se tocan. Al ejecutarse, algunos
notebooks vuelven a escribir las figuras de `proyecto_final_macro3/figuras/` con diferencias mínimas de
bytes: si no hubo cambios de datos, conviene descartarlas con `git checkout -- proyecto_final_macro3/figuras/`.
El texto y las tablas del documento están en `empirico/documento/contenido.py`.

## Paso 3 — Figuras y paper de Macroeconomía III

| Figura (`proyecto_final_macro3/figuras/`) | La genera |
|---|---|
| `fig1_motivacion.{pdf,png}` | `python proyecto_final_macro3/codigo/fig1_motivacion.py` |
| `fig2_did_bancos.{pdf,png}` (alternativa gráfica a la Tabla 2) | `python proyecto_final_macro3/codigo/fig2_did_bancos.py` (lee `empirico/H9/resultados/h9_bancos_did_tramos.csv`) |
| `tablas/*.tex` (tablas del paper) | `python proyecto_final_macro3/codigo/tablas_paper.py` (lee los CSV de `empirico/H*/resultados/`) |
| `fig_h2_tasa_real_exante.png`, `fig_h2_coeficientes.png`, `fig_h2_proyecciones_locales.png` | `empirico/H2/analisis_tasa_real.ipynb` |
| `fig_h9_estudio_eventos.png`, `fig_h9_descomposicion_credito.png` | `empirico/H9/estudio_eventos_agregado.ipynb` |
| `fig_h9_composicion_activo.png`, `fig_h9_bancos_estudio_eventos.png`, `fig_h9_reasignacion.png` | `empirico/H9/estudio_eventos_bancos.ipynb` |

Compilación del paper, desde `proyecto_final_macro3/`:

```
pdflatex paper && bibtex paper && pdflatex paper && pdflatex paper
```

Versión con la Figura 2 en el cuerpo en lugar de la Tabla 2 (la tabla pasa al apéndice), en `paper_did_figura.pdf`:

```
J=paper_did_figura; A='\def\didfigura{}\input{paper}'
pdflatex -jobname=$J "$A" && bibtex $J && pdflatex -jobname=$J "$A" && pdflatex -jobname=$J "$A"
```

### Documento de trabajo del paper

`proyecto_final_macro3/documento_trabajo/` rehace todo el paper desde los paneles en un solo notebook, para
revisarlo paso a paso: datos y fuentes, Figura 1, modelo, eslabón 1 (H1), eslabón 2 (H2), desarme agregado y
por banco (H9), con el código de cada bloque, cómo leer cada tabla y gráfico, y el análisis de sus resultados.
Cierra con una conciliación cifra por cifra contra el paper y una comparación celda a celda contra los CSV de
`empirico/H*/resultados/`. Se regenera (desde cualquier carpeta) con

```
python proyecto_final_macro3/documento_trabajo/codigo/construir_notebook.py   # arma y ejecuta el notebook (~2 min)
python proyecto_final_macro3/documento_trabajo/codigo/armar_html.py           # HTML autocontenido
```

El HTML está publicado en GitHub Pages (rama `main`, raíz del repo; `index.html` redirige a él y
`.nojekyll` evita el procesamiento con Jekyll): <https://pedro-bonafe.github.io/sw-tasa-endogena/>. Se
actualiza solo al hacer push de un `documento_trabajo_macro3.html` nuevo.

| Salida (`proyecto_final_macro3/documento_trabajo/`) | Contenido |
|---|---|
| `documento_trabajo_macro3.ipynb` | Notebook ejecutado; lo arman las partes `codigo/nb_00_intro.py` … `nb_08_conclusion.py` y los textos de análisis de `codigo/analisis.py` |
| `documento_trabajo_macro3.html` | Pestañas: notebook completo (tablas en LaTeX con MathJax), acceso a los datos (paneles descargables, fuentes, diccionario), conciliación con el paper, paper y replicación |
| `figuras/*.png`, `tablas/*.tex`, `resultados/*.csv` | Cada figura, tabla (booktabs) y resultado del notebook |

Si se reconstruyen los paneles o se edita el paper, revisar los textos de `analisis.py` (citan números) y la
pestaña de conciliación. El HTML pesa ~3,6 MB: para verlo en el navegador del escritorio, abrirlo directamente
o servir la carpeta con `python -m http.server`.

### Documento de trabajo sobre la crisis de 2018

`proyecto_final_macro3/documento_trabajo_2018/` extiende el paper a la crisis de 2018 y a los comentarios del
profesor: datos nuevos y su verificación, marco conceptual, qué pasó en 2018, tenedor de los pasivos remunerados,
réplica de Gallacher, Granados y Mann (2024), 2018 contra 2024, diseño por banco (fusiones, crédito por moneda,
encajes de 2018) y correcciones propuestas. Usa los paneles y los datos ya bajados en `crisis_2018/datos/` y
`comentarios_profesor/datos/`; no modifica el paper ni los paneles.

```
python proyecto_final_macro3/documento_trabajo_2018/codigo/construir_notebook.py   # arma y ejecuta (~1,5 min)
python proyecto_final_macro3/documento_trabajo_2018/codigo/armar_html.py           # HTML autocontenido
```

El `.ipynb` se genera desde `codigo/nb_0*.py` y `codigo/analisis.py` (cita números: revisarlo si cambian los
datos). `comun_*.py` son copias de las funciones y la estética de `documento_trabajo/`. No está publicado en
GitHub Pages.

## Paso 4 — Manuscrito de tesis

Desde `teorico/manuscritos/`:

```
python compilacion.py     # pdflatex → biber → pdflatex → pdflatex
```

### Verificación simbólica del modelo

`teorico/verificacion/verificacion_simbolica_SW.ipynb` rederiva con sympy, desde las primitivas, la ley de movimiento con
esterilización, los equilibrios $b^*_{\min}$ y $b^*_{\max}$, su estabilidad, $\partial b^*_{\max}/\partial z$, el umbral $z^*$ y el $z$
crítico, y documenta en LaTeX las correcciones aplicadas al manuscrito el 11-dic-2026 (ec. 741, Proposición de la trampa de
la esterilización, ec. 796–809). Incluye barridos numéricos al azar (semillas fijas). Se ejecuta con

```
cd teorico/verificacion && jupyter nbconvert --to notebook --execute --inplace verificacion_simbolica_SW.ipynb
```

Necesita `sympy` (se corrió con sympy 1.14.0 y numpy 2.2.6). Las celdas comparten estado: ejecutarlas en orden.

## Notas para quien replique

- **Hueco del REM (sep-2012 → may-2016):** la tasa real ex ante no existe en ese tramo y no se rellena.
  Las muestras que la usan son más cortas por eso.
- **Regímenes:** la columna `regimen` de los paneles define las sub-muestras (`post_default`, `cepo_i`,
  `flotacion`, `cepo_ii`, `bandas`).
- La bibliografía de terceros en PDF (`teorico/bibliografia a citar/`) no se versiona. Las referencias
  completas están en `teorico/referencias.bib` y `proyecto_final_macro3/referencias_pf.bib`.
