# Sargent & Wallace con tasa endógena — replicación

Capítulo de tesis doctoral en macroeconomía: extensión del modelo de "aritmética monetarista
desagradable" de Sargent y Wallace (1981) a economías emergentes, con prima de riesgo soberano
endógena ($r_t=\bar r+\phi\,b_{t-1}$), déficit endógeno ($d_t=\bar d+\gamma\,r_{t-1}$) y un parámetro de
esterilización $z$. Incluye la validación empírica para Argentina (hipótesis H1–H9) y un paper
derivado para Macroeconomía III (UCEMA).

Este README explica **cómo reproducir cada número y cada figura** a partir de las fuentes.

## Estructura

| Carpeta | Contenido |
|---|---|
| `teorico/` | Manuscritos LaTeX, `referencias.bib`, material de referencia |
| `empirico/datos/` | Pipeline de datos: descarga (BCRA, fuentes externas) → paneles armonizados → validación |
| `empirico/H1` … `empirico/H9` | Un notebook (o más) por hipótesis, más `hallazgos.md` (bitácora) y `resultados/` (tablas CSV) |
| `proyecto_final_macro3/` | Paper de Macroeconomía III: `paper.tex`, `codigo/`, `figuras/` |
| `scripts empiricos/` | Reservada: acá van las versiones normalizadas de los scripts cuando termine el análisis empírico |

## Requisitos

- **Python 3.13** y los paquetes de `requirements.txt`:
  ```
  pip install -r requirements.txt
  ```
- **LaTeX** (MiKTeX o TeX Live) con `pdflatex`, `biber` (manuscrito de tesis) y `bibtex` (paper de
  Macro III).
- **`FRED_API_KEY`** como variable de entorno, solo para descargar la tasa Fed y el VIX. Sin ella, el
  script de descarga saltea esas dos series y sigue.
  ```powershell
  $env:FRED_API_KEY = "..."
  ```

## Paso 1 — Datos (opcional: los paneles ya están versionados)

Los paneles `empirico/datos/paneles/panel_{diario,mensual,trimestral}.csv` están en el repositorio y
son **la base exacta que usan todos los resultados** (versión del 27-sep-2026). Volver a descargar
puede cambiar los números, porque las fuentes revisan datos preliminares. Para reconstruirlos, corré
cada script **desde su propia carpeta**:

```
cd empirico/datos/bcra      && python descargar_series_bcra.py
cd ../externas              && python descargar_fuentes_externas.py
                               python descargar_deuda_tesoro.py
                               python actualizar_indec_hacienda.py   # y los demás actualizar_*.py
cd ../bcra                  && python descargar_balances_entidades.py  # H9: balances por banco (requiere 7-Zip)
cd ../paneles               && python armonizar_datos.py
cd ..                       && python validar_datos.py               # sale con código 1 si hay errores
```

La metodología de cada etapa está en `empirico/datos/*/metodologia_*.md`.

## Paso 2 — Estimaciones

Cada notebook lee solo los paneles. Ejecución headless, desde la carpeta del notebook:

```
cd empirico/H2 && jupyter nbconvert --to notebook --execute --inplace analisis_tasa_real.ipynb
cd ../H9       && jupyter nbconvert --to notebook --execute --inplace estudio_eventos_agregado.ipynb
```

| Notebook | Qué estima | Salidas |
|---|---|---|
| `empirico/H1/analisis_datos_completo.ipynb` | H1: deuda → tasa | (en el notebook) |
| `empirico/H2/analisis_datos.ipynb` | H2 v1: stock de deuda → FBKF, búsqueda de confusores | (en el notebook) |
| `empirico/H2/analisis_tasa_real.ipynb` | H2: tasa real ex ante como shock, crédito como dependiente, Newey-West, deflactores de FBKF, proyecciones locales h=0…8 | `H2/resultados/h2_*.csv`, `fig_h2_*.png` |
| `empirico/H9/estudio_eventos_agregado.ipynb` | H9: estudio de eventos mensual 2022–2026 del crédito real | `H9/resultados/h9_*.csv`, `fig_h9_estudio_eventos.png` |
| `empirico/H9/estudio_eventos_bancos.ipynb` | H9: exposición por banco a LELIQ/pases (nov-23, 2023, 2022) → crédito, deuda pública, depósitos por tipo y tasa pasiva | `H9/resultados/h9_bancos_*.csv`, `fig_h9_composicion_activo.png`, `fig_h9_bancos_estudio_eventos.png` |

Los resultados y su interpretación están en el `hallazgos.md` de cada hipótesis.

### Documento de trabajo empírico

`empirico/documento/documento_trabajo_empirico.html` reúne todo lo anterior en una sola página: el
documento de trabajo (modelo, datos, resultados de H1, H2 y H9, vínculo con la teoría) con tablas en
LaTeX, más los cinco notebooks completos. Se regenera con

```
python empirico/documento/armar_documento.py                 # re-ejecuta copias de los notebooks
python empirico/documento/armar_documento.py --sin-ejecutar  # reusa las copias de documento/_ejecutados/
```

Las copias se ejecutan con una celda de estilo inyectada (`estilo_notebooks.py`: paleta y tipografía
comunes, tablas de pandas en LaTeX); los notebooks originales no se tocan. Al ejecutarse, algunos
notebooks vuelven a escribir las figuras de `proyecto_final_macro3/figuras/` con diferencias mínimas de
bytes: si no hubo cambios de datos, conviene descartarlas con `git checkout -- proyecto_final_macro3/figuras/`.
El texto y las tablas del documento están en `empirico/documento/contenido.py`.

## Paso 3 — Figuras y paper de Macroeconomía III

| Figura (`proyecto_final_macro3/figuras/`) | La genera |
|---|---|
| `fig1_motivacion.{pdf,png}` | `python proyecto_final_macro3/codigo/fig1_motivacion.py` |
| `tablas/*.tex` (tablas del paper) | `python proyecto_final_macro3/codigo/tablas_paper.py` (lee los CSV de `empirico/H*/resultados/`) |
| `fig_h2_tasa_real_exante.png`, `fig_h2_coeficientes.png`, `fig_h2_proyecciones_locales.png` | `empirico/H2/analisis_tasa_real.ipynb` |
| `fig_h9_estudio_eventos.png` | `empirico/H9/estudio_eventos_agregado.ipynb` |
| `fig_h9_composicion_activo.png`, `fig_h9_bancos_estudio_eventos.png` | `empirico/H9/estudio_eventos_bancos.ipynb` |

Compilación del paper, desde `proyecto_final_macro3/`:

```
pdflatex paper && bibtex paper && pdflatex paper && pdflatex paper
```

## Paso 4 — Manuscrito de tesis

Desde `teorico/manuscritos/`:

```
python compilacion.py     # pdflatex → biber → pdflatex → pdflatex
```

## Notas para quien replique

- **Hueco del REM (sep-2012 → may-2016):** la tasa real ex ante no existe en ese tramo y no se rellena.
  Las muestras que la usan son más cortas por eso.
- **Regímenes:** la columna `regimen` de los paneles define las sub-muestras (`post_default`, `cepo_i`,
  `flotacion`, `cepo_ii`, `bandas`).
- La bibliografía de terceros en PDF (`teorico/bibliografia a citar/`) no se versiona. Las referencias
  completas están en `teorico/referencias.bib` y `proyecto_final_macro3/referencias_pf.bib`.
