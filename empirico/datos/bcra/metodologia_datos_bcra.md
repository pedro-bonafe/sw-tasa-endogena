# Metodología de recolección de datos del BCRA para la validación empírica del Modelo S&W Ampliado

**Fecha:** 2026-08-03
**Insumos previos:** `teorico/manuscritos/manuscrito_v2 (citas).tex` (modelo teórico), `../../plan_empirico.md` (plan de validación empírica, hipótesis H1-H8)
**Productos de este trabajo:** `catalogo_bcra.{csv,xlsx}`, `series_bcra_{wide,long}.csv`, `diccionario_variables_bcra.csv`, y los scripts `scrape_catalogo_bcra.py` y `descargar_series_bcra.py` (todos en esta misma carpeta).

---

## 1. Objetivo y alcance

El capítulo teórico (`manuscrito_v2 (citas).tex`) plantea una dinámica de deuda con tasa de interés endógena y esterilización, cuyo objeto empírico central es la deuda remunerada del Banco Central (LELIQs/Pases) y su interacción con actividad, déficit e inflación (`plan_empirico.md`, §1, H1-H8). Antes de estimar nada, se necesitaba resolver dos preguntas de infraestructura de datos:

1. **¿Qué series publica efectivamente el BCRA, con qué frecuencia y desde cuándo?** (inventario del catálogo de datos del organismo)
2. **¿Cómo se descargan de forma programática, limpia y reproducible?** (identificación y uso de la API real, no de las páginas HTML de presentación)

Este documento describe el proceso de dos etapas —inventario del catálogo, luego descarga dirigida de series— y, lo más relevante para el capítulo de datos de la tesis, el mapeo explícito entre cada serie descargada y la notación/hipótesis del modelo teórico.

---

## 2. Etapa 1 — Inventario del catálogo de datos del BCRA

### 2.1 Problema de accesibilidad

La página `https://www.bcra.gob.ar/catalogo_de_datos/` no es HTML estático: es una *single-page application* en Vue.js que renderiza las tarjetas de datos (`data-card`) contra un backend propio en tiempo de carga. Un `curl` o `requests.get` convencional sobre esa URL devuelve un `<div id="ver-catalogo"></div>` vacío — el contenido no existe en el documento, se inyecta después vía JavaScript. Confirmado inspeccionando el HTML exportado por el usuario (`pagina datos bcra/`): de 526 líneas, la sección del catálogo es un `div` sin contenido.

### 2.2 Ingeniería inversa del endpoint

Se inspeccionó el bundle minificado `catalog-OZBrzb7p.js.descarga` (el componente Vue `CatalogApp`) para identificar contra qué URL hace `fetch`. El código resuelve la URL base en tiempo de ejecución vía `window.bcra_config.api_url`, con fallback a un puerto de desarrollo local:

```js
const r = () => typeof window<"u" && window.bcra_config
  ? window.bcra_config.api_url
  : "http://localhost:5173/api/";
```

El HTML de producción inyecta ese valor en un `<script>` inline:

```html
var bcra_config = {"api_url":"https://svc-index.bcra.gob.ar"};
```

Y el componente hace `fetch(`${apiUrl}/catalog-search?${params}`)`, con `params` = `q, tema, frecuencia, formato, page, size`. Es un índice Elasticsearch (`_index":"wp_prod"`, estructura `hits.hits[]._source`) expuesto sin autenticación. Verificado con `curl` directo — responde 200 con JSON completo, sin necesidad de cabeceras especiales ni de sortear protecciones anti-bot.

### 2.3 Estructura de los datos y extracción

Cada resultado (`_source.processed_meta`) trae: `tema`, `descripcion`, `cobertura_temporal_desde/hasta`, `frecuencia[]`, `palabras_claves`, `formatos_disponibles[]`, `notas_adicionales`, y `enlaces[]` (uno o más botones de acción, cada uno con `{url, texto_boton}` — esto es lo que en la tarjeta HTML aparece como *card-actions*). Con `size=100` se obtienen los 46 registros del catálogo en una sola llamada (`hits.total.value = 46`).

**Resultado:** `catalogo_bcra.csv` / `.xlsx`, 46 filas × 14 columnas, distribuidas en 6 temas:

| Tema | # fuentes |
|---|---|
| Estadísticas monetarias y financieras | 13 |
| Mercado de cambios y sector externo | 10 |
| Servicios al usuario y transparencia | 9 |
| Medios de pago e inclusión financiera | 8 |
| Sistema financiero | 4 |
| Relevamientos y encuestas | 2 |

### 2.4 Código

`scrape_catalogo_bcra.py` — sin dependencias más allá de `requests`/`pandas`. Sin paginación real necesaria (todo entra en una página), pero el código pagina de todos modos por robustez ante crecimientos futuros del catálogo.

### 2.5 Resultado del inventario: qué de esto sirve para el paper

De las 46 fuentes, la inmensa mayoría son **publicaciones** (PDF/XLSX de periodicidad fija: informes, comisiones bancarias, indicadores de inclusión financiera, normativa) sin serie temporal descargable de forma programática — son documentos, no datos tabulares versionados. Solo una fuente es estructuralmente distinta: **"Principales variables monetarias y financieras"** (id de catálogo `46194`, tema *Estadísticas monetarias y financieras*, formato declarado `API`), cuyo enlace de acción apunta a `https://www.bcra.gob.ar/apis-banco-central/`. Esa es la puerta de entrada a la Etapa 2.

---

## 3. Etapa 2 — API de Estadísticas Monetarias del BCRA (v4.0)

### 3.1 De la página de aterrizaje a la especificación técnica

`apis-banco-central/` es, de nuevo, una página de presentación (Divi/WordPress) con acordeones que enlazan a manuales en PDF. La API relevante es **"Estadísticas Monetarias v4.0"** (las versiones v1-v3 están deprecadas, con fecha de baja programada: v3 el 28/02/2026, v2 el 01/06/2025, v1 el 15/06/2024 — es decir, v4 es la única con vida útil hacia adelante y la que corresponde usar). El manual (`principales-variables-v4.pdf`, descargado y leído íntegro) documenta dos endpoints, sin autenticación:

| Endpoint | Método | Parámetros | Propósito |
|---|---|---|---|
| `GET api.bcra.gob.ar/estadisticas/v4.0/monetarias` | — | `idVariable, categoria, tipoSerie, periodicidad, unidadExpresion, offset, limit` (default 1000) | Catálogo de variables disponibles |
| `GET api.bcra.gob.ar/estadisticas/v4.0/monetarias/{idVariable}` | — | `desde, hasta` (ISO 8601), `offset`, `limit` (**máx. 3000**) | Serie histórica de una variable puntual |

El catálogo de variables devuelve, por cada una: `idVariable`, `descripcion`, `categoria`, `tipoSerie`, `periodicidad` (`D`/`M`/`T`), `unidadExpresion`, `moneda`, `primerFechaInformada`, `ultFechaInformada`, `ultValorInformado`. Se relevó el catálogo completo: **1.581 variables** en 10 categorías (`Principales Variables`, `Activos y pasivos del BCRA`, `Series.xlsm`, `Informe Monetario Diario`, `Depósitos por cuenta`, `Depósitos por tipo de titular`, `Préstamos por línea`, `Préstamos por tipo de titular`, `Préstamos por tipo de titular y destino`, `Tasas de interés de depósitos`).

### 3.2 Criterio de selección de variables

De 1.581 variables se seleccionaron 22, con dos criterios simultáneos:

1. **Correspondencia con la notación del modelo teórico** (ver §4) — prioridad a series que son la contraparte empírica directa de un objeto del capítulo teórico ($AT_t$, $M_t$, $\ell_t$).
2. **Correspondencia con las hipótesis testeables H1-H8** de `plan_empirico.md` — prioridad a series que aparecen explícitamente en la tabla de datos de ese plan (§3: stock LELIQs+Pases, tasa de política, crédito privado, tipo de cambio, inflación) o que sirven de control en las *local projections*/SVAR de la Etapa 1-2 de la estrategia econométrica.

Se descartaron deliberadamente ~150 variables de "sector privado" desagregadas por línea de crédito y tipo de titular (préstamos hipotecarios/prendarios/personales por separado, por persona humana/jurídica) — son insumo de un capítulo sobre microdatos crediticios, no del sistema teórico agregado que se está testeando aquí. Si en el Capítulo 4 hace falta desagregar el canal de *crowding-out* por tipo de crédito, están disponibles y catalogadas (categorías `Préstamos por línea` / `Préstamos por tipo de titular`).

### 3.3 Código

`descargar_series_bcra.py`. Decisión de diseño relevante: la API limita cada respuesta a 3.000 observaciones. Para series diarias desde 1996 (~30 años × ~365 días ≈ 11.000 observaciones) eso obliga a paginar. En vez de confiar en `offset` (cuyo orden de recorrido — ascendente o descendente en fecha — no está documentado con precisión en el manual), el script pagina **explícitamente por año calendario** (`desde=YYYY-01-01&hasta=YYYY-12-31`): cada tramo anual tiene como máximo 366 filas, muy por debajo del límite de 3.000, y el rango de fechas queda bajo control explícito del código en vez de depender de un supuesto sobre el ordenamiento del servidor. Costo: ~570 llamadas HTTP en total para las 22 series (algunas con rangos de más de 80 años en variables mensuales); no se observaron límites de tasa durante la ejecución (~2 minutos).

Salidas:
- `series_bcra_long.csv` — formato largo: `fecha, id_variable, variable, rol, hipotesis, valor`. Es el formato correcto para *reshape* posterior o para cargar en R/Python sin perder la trazabilidad de a qué hipótesis corresponde cada dato.
- `series_bcra_wide.csv` — un `pivot_table` por fecha, una columna por variable. Es el formato de trabajo directo para SVAR/local projections (hay que resamplear frecuencias antes de usarlo, ver §5.3).
- `diccionario_variables_bcra.csv` — el "codebook": por cada `id_variable`, su rol en el modelo, la hipótesis asociada, y la cobertura temporal efectivamente obtenida (para detectar de inmediato si una serie viene más corta de lo esperado).

---

## 4. Mapeo teoría–datos

Esta es la sección con mayor valor para el capítulo de datos de la tesis: no alcanza con decir "se usaron datos del BCRA", hay que mostrar que cada serie es la contraparte empírica de un objeto definido en el modelo.

### 4.1 La identidad de balance del BCRA (Apéndice E) como ancla

El Apéndice E del capítulo teórico deriva la ley de movimiento de la deuda remunerada del Banco Central a partir de su restricción de balance. En términos per cápita (nivel poblacional $N_t$, crecimiento $n$):

$$
\left(a_t - \frac{a_{t-1}}{1+n}\right) + \frac{r_t\,\ell_{t-1}}{1+n} \;=\; \underbrace{\left(m_t - \frac{m_{t-1}}{1+n}\right)}_{\text{señoreaje}} + \underbrace{\left(\ell_t - \frac{\ell_{t-1}}{1+n}\right)}_{\text{esterilización con deuda}}
$$

donde (notación del capítulo, tabla de símbolos):

| Símbolo | Definición teórica | Rol |
|---|---|---|
| $AT_t$ (nominal), $a_t$ (per cápita) | Adelantos transitorios del BCRA al Tesoro | Financiamiento monetario del déficit |
| $M_t$ (nominal), $m_t$ (per cápita real) | Base monetaria | Pasivo no remunerado del BCRA |
| $\ell_t$ | Pasivos remunerados del Banco Central (per cápita) | LELIQs/Pases — el objeto central de la "Trampa de la Esterilización" |
| $r_t$ | Tasa de interés (por arbitraje, $r=r^L=r^T=r^k$) | Endógena a $b_{t-1}$ vía $\phi$ |
| $b^T_t$ | Deuda del Tesoro, per cápita | Corresponsable de la "contaminación" del balance del BCRA vía $\phi$ (H5) |

Esta identidad es, literalmente, la ecuación que se busca disciplinar empíricamente. El trabajo de esta etapa fue encontrar la contraparte de cada término del lado izquierdo/derecho en las 1.581 series disponibles.

### 4.2 Tabla de correspondencia (notación → serie BCRA → hipótesis)

| Notación del modelo | Serie BCRA (id) | Nombre en `series_bcra_wide.csv` | Cobertura obtenida | Hipótesis |
|---|---|---|---|---|
| $AT_t$ | 1268 | `adelantos_transitorios_bcra_tesoro` | 2003-01-02 → 2026-07-30 (diaria) | H5 |
| $M_t$ | 1248 | `base_monetaria` | 1996-01-02 → 2026-07-29 (diaria) | H1, H7 |
| — (componente de $M_t$) | 1249 | `circulacion_monetaria` | 1996-01-02 → 2026-07-29 | H7 |
| $\ell_t$ (predecesor institucional, 2002-2018) | 1258 | `lebac_nobac_otras_letras_ars` | 2002-03-15 → 2026-07-29 | H1, H3, H5 |
| $\ell_t$ (régimen LELIQ, 2018-2023) | 1260 | `leliq_notaliq` | 2018-01-02 → 2026-07-29 | H1, H3, H5 |
| $\ell_t$ (posición neta de pases) | 1261 | `pases_posicion_neta` | 1996-01-02 → 2026-07-29 | H1, H3, H5 |
| $\ell_t$ (pata pasiva de pases) | 1262 | `pases_posicion_pasiva` | 1996-01-02 → 2026-07-29 | H1, H3, H5 |
| control de $H1$/$H8$ | 1244 | `reservas_internacionales_usd` | 1996-01-03 → 2026-07-29 | H1, H8 |
| $r_t$ proxy (tasa de política vía pases, hasta jul-2024) | 162 | `tasa_pases_pasivos_1d` | 2004-05-28 → 2024-07-19 | H1, H2 |
| $r_t$ proxy (pases activos, hasta jul-2025) | 164 | `tasa_pases_activos_1d` | 2007-10-17 → 2025-07-10 | H1, H2 |
| $r_t$ proxy (interbancaria, serie continua) | 150 | `tasa_pases_terceros_1d` | 2008-01-02 → 2026-07-30 | H1, H2 |
| $r_t$ proxy (mercado, benchmark histórico) | 7 | `badlar_bancos_privados_tna` | 1999-01-04 → 2026-07-30 | H1, H2, H4 |
| $r_t$ proxy (benchmark vigente desde oct-2024) | 44 | `tamar_bancos_privados_tna` | 2024-10-01 → 2026-07-30 | H1, H2, H4 |
| Canal de *crowding-out* (H2) | 26 | `prestamos_sector_privado` | 1996-04-01 → 2026-07-29 | H2 |
| Tipo de cambio oficial (control, brecha) | 5 | `tipo_cambio_mayorista_referencia` | 2002-03-04 → 2026-07-31 | H2, H4 |
| Tipo de cambio minorista | 4 | `tipo_cambio_minorista` | 2010-06-01 → 2026-07-31 | control |
| Régimen cambiario (banda inferior) | 1187 | `banda_cambiaria_limite_inferior` | 2025-04-14 → 2026-08-03 | H4 |
| Régimen cambiario (banda superior) | 1188 | `banda_cambiaria_limite_superior` | 2025-04-14 → 2026-08-03 | H4 |
| Inflación (para $\pi^*(z)$, Apéndice G) | 27, 28 | `inflacion_mensual`, `inflacion_interanual` | 1943/1944 → 2026-06 (mensual) | H7, H8 |
| Expectativas de inflación (robustez H7) | 29 | `rem_ipc_mediana_12m` | 2004-01-31 → 2026-06-30 (mensual) | H7 |
| Deflactor real (control) | 30 | `cer` | 2002-02-02 → 2026-08-03 (diaria) | control |

**Nota sobre $\ell_t$:** no existe una única serie "pasivos remunerados del BCRA" continua entre 1996 y hoy porque el instrumento cambió de nombre institucional tres veces (Lebac/Nobac → LELIQ/NOTALIQ desde 2018 → predominancia de Pases desde 2023-2024). La serie utilizable para el modelo es la **suma** de 1258+1260+1261 (con ceros donde el instrumento aún no existía), no ninguna de ellas por separado. Esto queda documentado en el código pero **no se calculó automáticamente en esta entrega** — es una transformación a aplicar en el script de limpieza de datos del Capítulo 3, con una verificación visual previa de que el "empalme" entre instrumentos (ej. Lebac cayendo a cero mientras LELIQ crece en 2018) no genera saltos artificiales en la suma.

### 4.3 $b^T_t$ (deuda del Tesoro) y $z_t$: lo que el BCRA no puede darnos

Dos objetos centrales del modelo **no tienen contraparte en esta API por definición institucional**, y no es un problema de búsqueda sino de mandato: el BCRA no es el ente que administra la deuda del Tesoro Nacional, y $z$ (fracción del déficit esterilizada) no es una serie publicada por nadie — es un objeto que se **construye**:

- $b^T_t$: corresponde a la Secretaría de Finanzas (Ministerio de Economía), no al BCRA. Fuera del alcance de este scraping.
- $z_t$: `plan_empirico.md` (§6, punto 2) ya anticipa esto y sugiere $z_t = \Delta(\text{LELIQs+Pases}) / \text{Necesidad de Financiamiento Total}$. El numerador ya está disponible con los datos descargados aquí ($\Delta \ell_t$, sección 4.2); el denominador (necesidad de financiamiento total) depende de la serie de déficit/Tesoro, que es la tarea pendiente de la sección siguiente.

---

## 5. Limitaciones y advertencias metodológicas

Estas son las notas que hay que trasladar textualmente (o casi) al Capítulo 3 de la tesis, porque afectan la especificación econométrica:

### 5.1 Ruptura de la tasa de política monetaria (relevante para H1, H2, H4)

El BCRA dejó de tener una tasa de política monetaria única y continua. LELIQ fue el instrumento de referencia 2018-2023; luego migró a Pases (tasa de pases pasivos/activos a 1 día, series 162/164, que **se cortan** en julio de 2024 y julio de 2025 respectivamente); desde octubre de 2024 el benchmark de mercado pasó a ser TAMAR (serie 44, arranca recién en esa fecha); y desde abril de 2025 rige un **régimen de bandas cambiarias** sin ancla de tasa fija (de ahí que existan las series 1187/1188 recién desde esa fecha). No hay una sola serie de $r_t$ utilizable de punta a punta: cualquier especificación de H1/H2 sobre la muestra completa 1996-2026 necesita **empalmar tramos de distintas series** (BADLAR como la más continua, complementada/sustituida por TAMAR en el tramo reciente) y — más importante — esto es evidencia directa a favor de la recomendación de `plan_empirico.md` §4 de usar sub-muestras o *dummies* de régimen en vez de un único modelo para todo el período. Es, de hecho, el tipo de quiebre institucional que H4 (parámetros cambiantes, $\gamma\phi$ cruzando 1) está diseñada para capturar.

### 5.2 Calidad del IPC oficial (relevante para H7, H8)

Las series 27/28 (`inflacion_mensual`, `inflacion_interanual`) son el IPC de INDEC republicado por el BCRA, no una elaboración propia del Banco Central. Heredan el problema ya señalado en `plan_empirico.md` (§3, nota al pie de la tabla de datos): el período 2007-2015 tiene una medición oficial ampliamente cuestionada por intervención institucional en INDEC. Para ese tramo, la tesis necesita sustituir o contrastar con series privadas (IPC Congreso, PriceStats/Billion Prices Project u otra fuente reconocida en la literatura), que **no están en el BCRA** y quedan pendientes de otra fuente.

### 5.3 Transformación pendiente: nominal → real per cápita

El modelo está expresado en variables per cápita y, en la parte de precios, en términos reales ($m_t$ = base monetaria real per cápita, $a_t$, $\ell_t$ análogamente). Todo lo descargado en esta etapa está en **niveles nominales agregados** (millones de ARS o USD corrientes). Antes de estimar hace falta:

1. Deflactar por el IPC (series 27/28, o CER —serie 30— según qué se esté ajustando) para pasar a términos reales.
2. Dividir por población ($N_t$) — la serie de población **no forma parte de este scraping** (es responsabilidad de INDEC/proyecciones demográficas, no del BCRA) y debe incorporarse aparte.

Esta es exactamente la "nota metodológica" que `plan_empirico.md` (§3) marca como pendiente de documentar explícitamente; este documento dEja registro de que la transformación **no se aplicó todavía** — los CSV entregados son insumo crudo, no la serie lista para regresión.

### 5.4 Frecuencias mixtas

Las series descargadas son diarias (la mayoría del balance del BCRA y tasas) o mensuales (inflación, REM). El plan empírico además necesita series semanales (stock LELIQs+Pases, según la tabla de datos de `plan_empirico.md` §3) y trimestrales (FBKF, que ni siquiera es del BCRA). `series_bcra_wide.csv` conserva la frecuencia nativa de cada serie (con `NaN` en las fechas sin observación) deliberadamente, para no imponer un criterio de resampleo (punta de mes vs. promedio del período vs. último dato disponible) sin que esa decisión quede documentada y justificada en el propio código de limpieza del Capítulo 3 — mezclar frecuencias silenciosamente en la etapa de scraping habría escondido una decisión metodológica que debe ser explícita y visible.

---

## 6. Qué queda fuera del BCRA (bloque de trabajo pendiente)

Cruzando la tabla de datos de `plan_empirico.md` (§3) contra lo que efectivamente puede salir de `api.bcra.gob.ar`:

| Serie requerida por el plan empírico | Por qué no está acá | Fuente a usar |
|---|---|---|
| Deuda del Tesoro Nacional | No es competencia del BCRA | Secretaría de Finanzas / Ministerio de Economía (Mecon) |
| Spread soberano (EMBI Argentina/Global) | Índice de un banco privado, no del BCRA | JP Morgan (vía Ámbito, Rava, o Bloomberg/Refinitiv si hay acceso institucional) |
| Inversión (FBKF) | Cuentas nacionales, competencia de INDEC | INDEC (Cuentas Nacionales trimestrales) |
| Déficit primario / Necesidad de Financiamiento Total | Competencia fiscal, no monetaria | Secretaría de Hacienda |
| IPC alternativo para 2007-2015 | El BCRA solo republica el IPC oficial de INDEC | IPC Congreso / PriceStats / series privadas de la literatura |
| Brecha cambiaria (pata CCL/MEP) | Cotizaciones de mercado de capitales, no reguladas por el BCRA | Mercado (ej. cierre diario de ADRs/bonos vía IOL, Rava, o BYMA) — nótese que `trading_bcra/get_bonos_lebacs.py` (proyecto previo del usuario) ya tiene un cliente funcionando contra la API de ByMA, reutilizable para esto |
| Tasa Fed, EMBI Global, VIX, términos de intercambio | Series globales | FRED (Federal Reserve Economic Data) — API pública, requiere API key gratuita |
| Población ($N_t$) | Demografía, no monetaria | INDEC (proyecciones poblacionales) |

Este bloque es el siguiente paso natural: son al menos tres organismos y una API externa (FRED) distintos, cada uno con su propio formato y (en el caso de FRED) su propio esquema de autenticación.

---

## 7. Reproducibilidad

- Ambos scripts (`scrape_catalogo_bcra.py`, `descargar_series_bcra.py`) son idempotentes: se pueden re-ejecutar en cualquier momento y sobrescriben sus salidas con datos actualizados a la fecha de ejecución. No requieren credenciales.
- El diccionario de variables (`diccionario_variables_bcra.csv`) incluye `primera_fecha_obtenida` / `ultima_fecha_obtenida` por serie — es la forma rápida de auditar, en cualquier corrida futura, si alguna serie cambió de rango o dejó de publicarse (como ya ocurrió con las series de pases, §5.1).
- Si el BCRA publica una v5.0 de la API (como ya hizo con v1→v2→v3→v4), el único cambio necesario en el código es la constante `API_BASE`; la estructura de request/response documentada en este archivo es la que hay que volver a verificar contra el manual PDF correspondiente antes de asumir compatibilidad.
