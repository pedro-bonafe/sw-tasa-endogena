# Metodología de recolección de datos externos al BCRA para la validación empírica del Modelo S&W Ampliado

**Fecha:** 2026-08-04 (secciones 1-8 y 10); **actualizado 2026-09-22** (secciones 6-7, nuevas; 9-11 renumeradas y actualizadas)
**Insumos previos:** `../../plan_empirico.md` (hipótesis H1-H8), `../bcra/metodologia_datos_bcra.md` (datos del BCRA, Etapa 1-2), `analisis_fuentes_externas.md` (evaluación de disponibilidad/calidad de las 8 fuentes externas, Etapa 3)
**Productos de este trabajo:** `series_externas_{wide,long}.csv`, `diccionario_variables_externas.csv`, y los scripts `descargar_fuentes_externas.py`, `actualizar_deficit_historico.py` y `descargar_deuda_tesoro.py` (todos en esta misma carpeta).

---

## 1. Objetivo y alcance

`analisis_fuentes_externas.md` clasificó las 8 fuentes que el BCRA no puede proveer en un semáforo: 6 de 10 sub-ítems quedaron en verde (disponibles con API o descarga estructurada), 2 requerían una decisión metodológica menor, y 2 parecían exigir trabajo manual genuino sin atajo de scraping (deuda del Tesoro; déficit primario 2007-2015). Este documento describe la construcción del descargador para los ítems en verde — y de paso, para los dos de decisión menor, la decisión que efectivamente se tomó al escribir el código. **Actualización 2026-09-22 (§6-7):** los dos gaps que parecían exigir trabajo manual sí tenían atajos de scraping — solo estaban fuera de `apis.datos.gob.ar`, en las páginas propias de la Secretaría de Hacienda y de Finanzas.

A diferencia de la Etapa 1-2 (una sola fuente, la API del BCRA), acá hay **cuatro proveedores de datos distintos**, cada uno con su propio formato y sus propias reglas no escritas. El criterio de diseño del script fue no tratarlos de manera uniforme a la fuerza: cada proveedor tiene su propia función de descarga, y solo convergen al final en el mismo formato de salida (ancho/largo/diccionario) que ya se usó para `series_bcra_wide.csv`, precisamente para que ambos conjuntos de datos se puedan mergear por fecha sin fricción en el Capítulo 3.

---

## 2. Riesgo país (EMBI Argentina) y brecha cambiaria — ambito.com

### 2.1 Qué son y por qué importan

- **Riesgo país / EMBI Argentina**: instrumento externo para H1 (`plan_empirico.md` §2, Etapa 1) — sirve para identificar el vínculo deuda→tasa sin depender exclusivamente de la variación doméstica del stock de pasivos remunerados.
- **Brecha cambiaria (CCL, MEP, blue)**: control de H2 y H4 — la brecha es, en la literatura de crisis cambiarias argentinas, un termómetro de estrés que se mueve antes que el tipo de cambio oficial, relevante para los sub-períodos de cepo.

### 2.2 Cómo se consiguieron

`analisis_fuentes_externas.md` §2 y §6 ya había identificado los endpoints JSON no documentados que alimentan las propias páginas de ambito.com (mismo tipo de hallazgo por ingeniería inversa que el índice del catálogo del BCRA en la Etapa 1):

```
GET https://mercados.ambito.com/riesgopais/historico-general/{desde}/{hasta}
GET https://mercados.ambito.com/dolarrava/cl/historico-general/{desde}/{hasta}    (CCL)
GET https://mercados.ambito.com/dolarrava/mep/historico-general/{desde}/{hasta}   (MEP)
GET https://mercados.ambito.com/dolar/informal/historico-general/{desde}/{hasta}  (blue)
```

**Decisión de diseño (paginación forzada):** ya se había verificado que los endpoints de dólar devuelven HTTP 400 en rangos largos, con un límite no documentado. En vez de intentar encontrar el límite exacto, `fetch_ambito()` pagina siempre por año calendario para las cuatro series — incluida `riesgopais`, que sí tolera pedirse entera de una — porque es más robusto no depender de un comportamiento no garantizado por un proveedor no oficial. El costo es insignificante (unos 25 pedidos por serie en vez de 1).

**Parsing:** el JSON de respuesta usa formato argentino (coma decimal, `dd/mm/yyyy` o `dd-mm-yyyy` según el endpoint) y, en el caso del dólar informal, dos columnas (`Compra`/`Venta`) en vez de una. La función:
- reemplaza `,` por `.` para el punto decimal (no hay separador de miles en los valores observados, así que no hace falta lidiar con eso),
- para el dólar blue, **toma el promedio simple de compra y venta** como valor único de la serie — una decisión de simplificación explícita: si el Capítulo 3 necesita el spread compra-venta como variable adicional (poco probable, pero posible como proxy de iliquidez del mercado informal), hay que volver a esta función y exponer ambas columnas en vez de promediarlas.

### 2.3 Cobertura efectivamente obtenida (corrida real, 2026-08-04)

| Serie | Observaciones | Cobertura | Nota |
|---|---|---|---|
| `riesgo_pais_embi` | 6.859 | 2000-01-03 → 2026-08-03 | continua, sin huecos relevantes |
| `dolar_ccl` | 2.383 | 2017-01-03 → 2026-08-03 | consistente con lo previsto en el análisis |
| `dolar_mep` | 1.615 | **2020-03-20** → 2026-08-03 | **cobertura menor a la esperada** — ver 2.4 |
| `dolar_informal` | 6.016 | 2002-01-11 → 2026-08-03 | continua |

### 2.4 Hallazgo no anticipado: el MEP arranca en 2020, no en 2017

`analisis_fuentes_externas.md` había estimado (correctamente, para el CCL) que la brecha cambiaria en ambito.com arrancaba alrededor de 2017. Al correr la descarga real, el **MEP** resultó tener datos recién desde el **20 de marzo de 2020** — coincide, casi al día, con el reestablecimiento pleno del cepo cambiario de 2019/2020 (controles de cambio de septiembre de 2019 y profundización en 2020). Es decir: ambito.com empezó a trackear el MEP como serie diaria sistemática recién cuando volvió a ser una variable de interés público, no antes — mientras que el CCL, al ser el instrumento más usado por empresas para girar divisas incluso con cepos más laxos, tiene series más largas. **Implicancia para el Capítulo 3:** cualquier especificación que use CCL y MEP juntos como "la" brecha cambiaria queda acotada de facto a 2020 en adelante por el más corto de los dos, aunque el CCL individualmente tenga 3 años más.

---

## 3. Formación Bruta de Capital Fijo, IPC de Mendoza y Población — datos.gob.ar

### 3.1 Endpoint y parámetros

```
GET https://apis.datos.gob.ar/series/api/series?ids={id}&limit=5000
```

A diferencia de la API del BCRA (límite de 3.000 filas por página, forzando paginación por año en `descargar_series_bcra.py`), esta API tiene un límite máximo de **5.000 filas por pedido** (`limit` por encima de eso devuelve error explícito, verificado empíricamente en la Etapa 3). Ninguna de las series usadas acá supera unos pocos cientos de observaciones (son series mensuales/trimestrales/anuales, no diarias), así que **no hace falta paginar**: una sola llamada por serie alcanza. `fetch_datos_gob_ar()` es, por eso, deliberadamente más simple que `fetch_ambito()` o que el downloader del BCRA — la complejidad de paginación se agrega solo cuando el volumen de datos lo exige, no por uniformidad de código.

### 3.2 Series descargadas y su rol

| id | Variable | Rol / hipótesis | Cobertura obtenida |
|---|---|---|---|
| `166.2_F_BRUTAIJO_0_0_19` | `fbkf_trimestral` — FBKF (INDEC) | Inversión, variable dependiente de H2 | 76 obs, 2006-01 → 2024-10 (trimestral) |
| `113.2_IDGIT_2004_T_29` | `fbkf_deflactor` — índice de precios implícitos de la FBKF | Deflactor para pasar la FBKF a términos reales | 87 obs, 2004-01 → 2025-07 |
| `195.1_NIVEL_GENERAL_0_0_13` | `ipc_mendoza` — IPC provincia de Mendoza, base 2010=100 | Proxy de inflación para el tramo 2007-2015 donde el IPC-INDEC está cuestionado (H7, H8) | 697 obs, 1968-01 → 2026-01 (mensual) |
| `9.1_POB_2004_A_9` | `poblacion_anual` | $N_t$, transformación per cápita | 22 obs, 2004 → 2025 (anual) |
| `9.2_P_2004_T_9` | `poblacion_trimestral` | $N_t$, transformación per cápita (interpolación oficial a frecuencia trimestral) | 89 obs, 2004-01 → 2026-01 (trimestral) |

**Nota sobre `ipc_mendoza`:** la serie arranca en **1968** y sigue viva hasta enero de 2026 — es decir, es utilizable no solo como parche del agujero 2007-2015 sino, si se quisiera, como serie de precios alternativa para *toda* la muestra (con la salvedad, ya señalada en `analisis_fuentes_externas.md` §5, de que mide una sola provincia y no reemplaza al IPC nacional como variable principal).

**Corrección (2026-08-04):** la cobertura "sin huecos en 2007-2015" que se daba por verificada en la Etapa 3 resultó incompleta -- esa verificación solo chequeó el inicio (2007) y el final (2026) de la serie, no el medio. Al construir el pipeline de limpieza (`../paneles/armonizar_datos.py`) apareció un hueco real de **abril-2012 a diciembre-2015 (45 de los 108 meses de la ventana)**. El detalle de cómo se resolvió (fallback a la tasa oficial en esos meses, documentado explícitamente) está en `../paneles/metodologia_limpieza_armonizacion.md` §3.

---

## 4. Índice de Precios de las Materias Primas de exportación (IPMP) — BCRA, vía Excel estático

### 4.1 Por qué no está en la API de Estadísticas Monetarias

El IPMP había sido identificado en el catálogo original (`catalogo_bcra.csv`, id `46209`) como el mejor proxy doméstico de términos de intercambio — mejor que salir a buscar un índice de commodities genérico en FRED, porque está ponderado específicamente por la composición del comercio exterior argentino. Pero al intentar incorporarlo al descargador de la Etapa 2 (`descargar_series_bcra.py`) se confirmó que **no es parte del catálogo de 1.581 variables de `api.bcra.gob.ar/estadisticas/v4.0/monetarias`** (búsqueda por "materias primas" sobre ese catálogo: 0 resultados) — el IPMP lo publica una línea de trabajo distinta del BCRA (Investigación Económica, no Estadísticas Monetarias), y su canal de distribución es un **archivo Excel estático**, no una API.

### 4.2 Cómo se obtuvo

Se inspeccionó la página de aterrizaje (`bcra.gob.ar/precios-de-materias-primas/`) buscando el enlace de descarga declarado en el catálogo (formato `XLSX`), y se encontró una URL fija y predecible:

```
https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/IPMPSerie.xlsx
```

El archivo trae 5 hojas (diaria, mensual, trimestral, anual, y ponderadores); se usa la hoja **"IPMP diario desde dic-01"**, con columnas Período, IPMP general, IPMP Agropecuario, IPMP Metales, IPMP Petróleo (todas con base dic-01=100). `fetch_ipmp()` descarga el archivo con `requests` y lo parsea en memoria con `pandas.read_excel` (sin escribir el `.xlsx` a disco).

**Detalle de limpieza necesario:** el archivo trae, al final de la hoja, dos filas de texto libre ("Nota: Datos provisorios sujetos a revisión.", "Fuente: INDEC, Bloomberg y Banco Mundial") en la misma columna que las fechas. Un primer intento de `pd.to_datetime()` directo falló al toparse con esas filas (`DateParseError`). La solución fue parsear con `errors="coerce"` (fechas inválidas → `NaT`) y `pd.to_numeric(errors="coerce")` sobre las columnas de valores, descartando después cualquier fila sin fecha o sin valor del índice general — un patrón de limpieza defensiva que vale la pena recordar para cualquier otro Excel del BCRA que traiga metadatos al pie de la serie (varias de las 46 fuentes del catálogo original son XLS/XLSX, no solo esta).

### 4.3 Resultado

4 series (general + 3 componentes), **9.009 observaciones cada una, diarias, 2001-12-01 → 2026-07-31** — cobertura excelente y sin huecos, buena calidad al ser una elaboración con metodología pública del propio BCRA (nota al pie: fuentes primarias INDEC, Bloomberg y Banco Mundial).

---

## 5. Tasa Fed (DFF) y VIX (VIXCLS) — FRED, pendiente de activación

El código está escrito y probado en su lógica (`fetch_fred()`), pero **no se ejecutó**: requiere una API key gratuita de auto-registro en `fred.stlouisfed.org/docs/api/api_key.html`, que el usuario todavía no tiene. Se decidió (en conjunto con el usuario) no bloquear el resto del downloader por esto: el script lee la key de la variable de entorno `FRED_API_KEY` y, si no está definida, imprime la instrucción de activación y sigue con las demás fuentes sin fallar.

Para completar esta parte cuando exista la key:

```powershell
$env:FRED_API_KEY = "la_key_que_te_de_fred"
python "descargar_fuentes_externas.py"
```

Series a obtener: `DFF` (Effective Federal Funds Rate, diaria) y `VIXCLS` (CBOE Volatility Index, diaria) — ambas con historia larga y continua en FRED, sin problemas de calidad esperables.

**Pendiente sin resolver, y no es un problema de esta corrida sino de fondo:** el EMBI *Global* (a diferencia del EMBI *Argentina*, ya resuelto en §2) no tiene réplica exacta ni en FRED ni en ambito.com. `analisis_fuentes_externas.md` §7 ya señalaba esto como una decisión metodológica (aceptar un proxy tipo `BAMLEMPBPUBSICRPIEY` de FRED, o directamente prescindir de ese control) — sigue abierta.

---

## 6. Déficit primario 2007-2015 — Oficina Nacional de Presupuesto (ONP/Secretaría de Hacienda)

### 6.1 Por qué había quedado pendiente

`analisis_fuentes_externas.md` §4 había clasificado este gap como "sin atajo de scraping": el portal `apis.datos.gob.ar` tiene el resultado primario en dos vintages metodológicos (1993-2006 y 2016-2026) pero **no** para 2007-2015 — el mismo tramo, no por casualidad, en que el IPC oficial está cuestionado (intervención del INDEC). La búsqueda inicial se había limitado a ese portal agregador.

### 6.2 Cómo se encontró la fuente correcta

La Oficina Nacional de Presupuesto (ONP, la Secretaría de Hacienda renombrada; dominio `mecon.gob.ar`, hereda de `economia.gob.ar/onp` vía redirect 302) sigue publicando, para cada mes desde al menos 2003, un informe **"Ejecución Base Caja"** en Excel, con URL 100% predecible:

```
https://www.mecon.gob.ar/onp/documentos/resultado/caja/c{AAAA}/archivos/{mes3}{AA}.xls
```

donde `{mes3}` es la abreviatura de 3 letras del mes en español (`ene`, `feb`, ..., `dic`) y `{AA}` los 2 últimos dígitos del año (ej. `ene10.xls` para enero de 2010). Verificado manualmente con pedidos HTTP directos que el patrón sostiene desde `c2003` hasta `c2016` sin cambios de esquema.

**Nota técnica:** `mecon.gob.ar` sirve estos archivos con una cadena de certificados TLS que las librerías estándar (`requests`, y también el `WebFetch` de este asistente) no pueden validar — no es un problema de intermediario malicioso, es una configuración de servidor legacy de un dominio oficial. El script descarga con `verify=False` y silencia la advertencia correspondiente, documentado en su docstring.

### 6.3 Estructura del archivo y variable extraída

Cada archivo trae una sola hoja con el "Esquema Ahorro-Inversión-Financiamiento" del Sector Público Argentino Base Caja, desagregado por segmento (Tesoro Nacional, Recursos Afectados, Organismos Descentralizados, Instituciones de Seguridad Social, Ex-Cajas Provinciales, PAMI/Fondos Fiduciarios/Otros) con una columna final "T O T A L" que es el consolidado del Sector Público Nacional No Financiero (SPNF) — **el mismo perímetro conceptual** que ya usa la serie IMIG 2016-2026 (`resultado_primario_spnf`, id datos.gob.ar `452.3_RESULTADO_RIO_0_M_18_54`, "Resultado primario del Sector Público Nacional No Financiero"). La fila de interés es "SUPERAVIT PRIMARIO TOTAL (XI-XII)" (o, en los años donde el informe no distingue esa variante de "SIN PRIVATIZAC.", directamente "SUPERAVIT PRIMARIO (XI-XII)").

**Decisión de parsing (no de posición fija de fila/columna):** la posición exacta de esa fila cambia de año a año (a veces es la fila "XIII)", a veces la "XIV)"; algunos meses repiten el bloque completo más abajo en la misma hoja, sin valores). Se optó por buscar la fila por **coincidencia de texto** ("SUPERAVIT PRIMARIO", excluyendo "SIN PRIVATIZAC") y tomar el **último valor numérico de esa fila** (la columna "T O T A L" es siempre la última), en vez de asumir un índice de fila/columna fijo — más robusto ante el drift de formato entre 2003 y 2016 que se confirmó empíricamente al inspeccionar archivos de 2007, 2010, 2012, 2013 y 2015.

### 6.4 Cobertura obtenida y hueco residual

**107 de 108 meses** (enero-2007 a diciembre-2015) descargados y parseados correctamente. Falta **septiembre de 2007**: tanto el archivo mensual (`sep07.xls`) como el trimestral que hubiera podido suplirlo (`3ertrim07.xls`) devuelven HTTP 404 pese a que el link a `sep07.xls` figura en la página de navegación del sitio (`onp/ejecucion/2007`) — es un archivo genuinamente roto en el servidor de origen, no un límite del script ni de la URL utilizada. Se decidió no perseguir ese único dato vía el informe en PDF equivalente (`sep07.pdf`), que hubiera exigido extracción de tablas de PDF para un solo punto de una serie de 233 observaciones — costo desproporcionado al beneficio.

La serie `resultado_primario_spnf` en `series_externas_{long,wide}.csv` queda así con **233 observaciones, 2007-01-01 a 2026-06-01**, con un único mes en `NaN` (sep-2007) en vez de las ~108 filas completamente ausentes que había antes.

### 6.5 Implementación

`actualizar_deficit_historico.py` (mismo patrón aditivo que `actualizar_indec_hacienda.py`/`actualizar_fred.py`: descarga, reemplaza únicamente las filas 2007-2015 de `resultado_primario_spnf` en los CSV existentes —sin tocar las de 2016+ que ya puso `actualizar_indec_hacienda.py`— y actualiza el diccionario con la cobertura y la fuente correctas). Idempotente: correrlo de nuevo vuelve a descargar y reemplazar el mismo tramo sin duplicar filas.

---

## 7. Deuda del Tesoro (stock) — Secretaría de Finanzas

### 7.1 Por qué había quedado pendiente

`analisis_fuentes_externas.md` §1 había concluido que no existía una serie única con API — la Secretaría de Finanzas publica archivos individuales por trimestre/mes, sin consolidado, y el veredicto original estimaba "20-25 archivos históricos a mano" sin atajo razonable, porque no encontró una página que los listara con URL predecible.

### 7.2 El hallazgo que cambió el veredicto: un anexo con la serie anual completa

Al inspeccionar el contenido interno (no solo el listado de archivos) de los informes trimestrales de deuda pública de la Secretaría de Finanzas, se encontró que el informe correspondiente al **4° trimestre de 2009** (`https://www.argentina.gob.ar/sites/default/files/deuda_publica_31-12-2009.xls`) trae, en su hoja **`A.11.2`** ("Serie de la Deuda del Sector Público Nacional por año y por instrumento"), la **serie ANUAL completa 1992-2009 en un solo archivo** (fila "I- TOTAL DEUDA PUBLICA", 18 observaciones de fin de año, en millones de USD). No hace falta reconstruir ese tramo trimestre a trimestre.

Para el resto de la serie (2010-2026), cada informe trimestral trae una hoja de **"serie por trimestre"** (`A.11.1` en el esquema viejo hasta ~2012; `A.2.1` en el esquema nuevo desde ~2013) con los **últimos ~5 trimestres hacia atrás**, no solo el trimestre corriente. Esto significa que **un archivo por año** (el de diciembre, cuando existe) alcanza para reconstruir la serie trimestral completa por superposición entre años consecutivos — no hacen falta los ~76 archivos trimestrales individuales que preveía el análisis original.

### 7.3 Los tres "vintages" de formato, y cómo se identificó la fila correcta en cada uno

Se verificó manualmente la estructura de archivos de 3 épocas distintas antes de escribir el parser genérico:

| Período | Hoja | Terminología de la fila de interés |
|---|---|---|
| 1992-2009 (anual) | `A.11.2` | "I- TOTAL DEUDA PUBLICA ( II+III )" |
| ~2010-2012 (trimestral) | `A.11.1` | "I- TOTAL DEUDA PÚBLICA ( II+III+IV )" |
| ~2013-2026 (trimestral) | `A.2.1` | "I- DEUDA BRUTA + VALORES NEGOCIABLES VINCULADOS AL PBI" (suma warrants atados al PBI) **y**, dos filas más abajo, "II- DEUDA BRUTA" / "II- TOTAL DEUDA PÚBLICA BRUTA" (sin esos warrants) |

**Decisión de parsing:** se prioriza la fila "II-" que contiene las palabras "DEUDA" y "BRUTA" cuando existe (es la más comparable, deuda bruta sin agregar los warrants del PBI); si no existe en ese vintage (formato pre-2013, que no usa la palabra "bruta"), se cae a la fila "I- TOTAL DEUDA ..." del informe, que en esos años es efectivamente el total sin ese desglose adicional. Validado contra 5 archivos de distintos años (2009, 2010, 2013, 2016, 2026) verificando manualmente que el valor extraído coincidiera con el que se lee a simple vista en la hoja de Excel — incluida una validación cruzada exacta entre el anexo anual (dic-2009 = 147.119,43 millones de USD) y el mismo dato tal como aparece en el informe trimestral siguiente (mar-2010).

### 7.4 Decisiones metodológicas del usuario (2026-09-22)

Se le presentaron al usuario dos decisiones de modelización antes de programar la integración al panel, porque afectan la interpretación económica de la variable, no solo su extracción:

1. **Concepto de deuda ("deuda bruta total, sin ajustar"):** se toma la fila que cada informe llama su total de deuda bruta, tal cual la define ese informe, sin forzar un perímetro idéntico entre vintages. Alternativas descartadas: excluir deuda intra-sector-público (ese desglose no está disponible de forma consistente en todos los vintages) o usar solo deuda en moneda extranjera (dejaría afuera la deuda en pesos/CER, significativa en 2003-2015). **Limitación heredada y documentada:** el perímetro no es idéntico entre 1992-2015 (concepto "Sector Público Nacional") y 2016-2026 (concepto "Administración Central") — es una limitación de las propias fuentes públicas, no del script, y se señala explícitamente en el diccionario de variables.
2. **Conversión USD → ARS ("mark-to-market" con el tipo de cambio del día):** todos los informes publican en USD; se convierte a ARS multiplicando por `tipo_cambio_mayorista_referencia` del **día correspondiente** (no el tipo de cambio "del trimestre" que usa cada informe para sus propios cálculos internos). Se prefirió esta opción a mantener la serie en USD reales porque el pasivo del Tesoro es mayoritariamente en moneda extranjera: una devaluación aumenta genuinamente el costo en pesos de esa deuda aunque no se haya emitido deuda nueva ese día, que es el fenómeno económico que el modelo teórico necesita capturar en $b^T_t$.

### 7.5 Cobertura obtenida y hueco residual (jun-2010 a sep-2012)

**75 observaciones, 1992-12-31 a 2026-03-31** (18 anuales 1992-2009 + 1 trimestre de 2010 + 56 trimestres 2013-2026, con superposiciones entre años consecutivos descartadas por duplicado). Queda un **hueco real de ~2,75 años, junio-2010 a septiembre-2012** (10 trimestres): en ese tramo específico, la Secretaría de Finanzas solo publicó (a) la base de datos completa bono-por-bono en formato Microsoft Access (`.mdb`, ~60 MB, sin ninguna tabla de totales — se descargó y verificó el contenido, ver §7.6) o (b) el informe narrativo en PDF, sin tabla estructurada extraíble de forma directa. Ninguno de los dos es un Excel con el total ya calculado como el resto de la serie.

**Se decidió no cerrar este hueco sin confirmarlo antes con el usuario**, porque hacerlo exige un orden de magnitud más de trabajo que el resto de la serie (parsear una base Access bono-por-bono y sumar manualmente el stock vigente a cada fecha de corte, o extraer tablas de un PDF no estructurado) — es una decisión de alcance, no una limitación de scraping. Afecta a H5 (que depende de $b^T_t$ del Tesoro) específicamente en ese sub-tramo; no afecta a H1/H2/H4/H8, que no usan esta variable.

### 7.6 Verificación de que no hay atajo más simple en el tramo faltante

Se descargó y verificó el contenido del archivo `basesigade_2011-12-31.zip` (uno de los correspondientes al hueco): descomprime a `2003-Para el Sitio basesigade 2011-12-31.mdb`, una base de datos Access de 60.317.696 bytes — confirmado que es una base relacional bono-por-bono (miles de instrumentos individuales), no una tabla de totales agregados. Parsear esto requeriría un driver de Access (`pyodbc` + Microsoft Access Database Engine, o `mdbtools` en Linux) y sumar el saldo vigente de cada instrumento a cada fecha de corte — confirmando que el veredicto de "no vale la pena sin decisión explícita del usuario" es correcto y no una suposición sin verificar.

### 7.7 Implementación e integración al panel

`descargar_deuda_tesoro.py` agrega la variable cruda `deuda_tesoro_bruta_usd` (millones de USD, trimestral con el hueco documentado) a `series_externas_{long,wide}.csv` y al diccionario. La conversión a ARS y el deflactado ocurren en la etapa de limpieza, no acá — ver `../paneles/metodologia_limpieza_armonizacion.md` §12 para el detalle de `construir_deuda_tesoro_ars()` en `armonizar_datos.py`, incluido un bug real encontrado y corregido en esa etapa (un `ffill()` sin límite que tapaba el hueco 2010-2012 en silencio).

---

## 8. Qué se descargó, en conjunto

`series_externas_wide.csv`: **20 columnas, 1968-01-01 → 2026-08-03** (el rango lo determina la serie más larga, `ipc_mendoza`; la mayoría de las demás empiezan bastante después, con `NaN` en las fechas sin dato — mismo criterio de "no resamplear en la etapa de scraping" ya aplicado en `descargar_series_bcra.py`, §5.4 de `metodologia_datos_bcra.md`).

| Variable | Fuente | Frecuencia nativa |
|---|---|---|
| `riesgo_pais_embi` | ambito.com | diaria |
| `dolar_ccl`, `dolar_mep`, `dolar_informal` | ambito.com | diaria |
| `fbkf_trimestral`, `fbkf_deflactor` | datos.gob.ar (INDEC) | trimestral |
| `ipc_mendoza` | datos.gob.ar (DEIE Mendoza) | mensual |
| `poblacion_anual` | datos.gob.ar (INDEC/Mecon) | anual |
| `poblacion_trimestral` | datos.gob.ar (INDEC/Mecon) | trimestral |
| `ipmp_general`, `ipmp_agropecuario`, `ipmp_metales`, `ipmp_petroleo` | BCRA (Excel) | diaria |
| `fed_funds_rate`, `vix` | FRED | diaria |
| `emae_original`, `emae_desestacionalizado` | datos.gob.ar (INDEC) | mensual |
| `pib_nominal_trimestral` | datos.gob.ar (INDEC) | trimestral (congelado desde 2024-Q4) |
| `resultado_primario_spnf` | datos.gob.ar (2016+) + ONP/Hacienda (2007-2015, §6) | mensual |
| `deuda_tesoro_bruta_usd` | Secretaría de Finanzas (§7) | trimestral/anual, con hueco 2010-2012 |

`diccionario_variables_externas.csv` documenta, por cada variable, su descripción, fuente, rol en el modelo, hipótesis asociada y cobertura obtenida — mismo esquema que `diccionario_variables_bcra.csv`, para que ambos diccionarios se puedan concatenar sin reconciliar formatos cuando llegue el momento de armar el panel único para las *local projections*/SVAR.

---

## 9. Advertencias específicas de esta etapa (para el Capítulo 3)

1. **Varias fuentes no son oficiales u oficiales-pero-no-API** (ambito.com para riesgo país y brecha cambiaria; los informes Excel de Hacienda/Finanzas para déficit 2007-2015 y deuda del Tesoro): ninguna es una API publicada con compromiso de estabilidad — hay que decirlo explícitamente en la sección de datos de la tesis en vez de presentarlas como si fueran series API oficiales homogéneas.
2. **El MEP tiene 3 años menos de historia que el CCL** (2020 vs. 2017) — cualquier ejercicio que use ambos como "brecha cambiaria" queda acotado por el más corto.
3. **El dólar blue está promediado (compra+venta)/2** por decisión de simplificación del código — revisar si el Capítulo 3 necesita el spread compra-venta en vez del punto medio.
4. **El IPMP no vino de la misma API que el resto de los datos del BCRA** — es un archivo Excel de otra área del banco, con notas al pie que exigieron limpieza adicional.
5. **El perímetro de `deuda_tesoro_bruta_usd` no es idéntico entre vintages** (Sector Público Nacional hasta ~2015, Administración Central desde 2016) — decisión explícita de no forzar comparabilidad perfecta, ver §7.4.
6. **`deuda_tesoro_bruta_usd` tiene un hueco real jun-2010/sep-2012** (~2,75 años) — afecta a H5 en ese sub-tramo, no al resto de las hipótesis. Ver §7.5-7.6 para por qué no se cerró y qué exigiría cerrarlo.
7. **`resultado_primario_spnf` tiene un único mes faltante, sep-2007** — archivo roto en el servidor de origen, no perseguido por desproporción costo/beneficio (§6.4).
8. Sigue sin resolverse, y no tiene atajo de scraping identificado: el **denominador de $z_t$** (Necesidad de Financiamiento Total) — el numerador (`delta_ell_bcra_ars`) ya está construido en la etapa de limpieza.

---

## 10. Reproducibilidad

- `descargar_fuentes_externas.py`, `actualizar_deficit_historico.py` y `descargar_deuda_tesoro.py` son idempotentes y no requieren credenciales (`descargar_fuentes_externas.py` sí usa, opcionalmente, `FRED_API_KEY`).
- El diccionario de variables trae `primera_fecha_obtenida`/`ultima_fecha_obtenida` por serie — el chequeo rápido para detectar si alguna fuente cambió de rango o dejó de responder en una corrida futura (particularmente relevante acá, dado que ninguna de las fuentes de §2, §6 y §7 es una API oficial estable).
- Si ambito.com cambia la estructura de su endpoint (columnas, formato de fecha, ruta), la función a revisar es `fetch_ambito()`; si datos.gob.ar cambia de versión de API, `fetch_datos_gob_ar()`; si la ONP/Hacienda cambia el esquema de los informes de caja mensual, `extraer_superavit_primario_total()` en `actualizar_deficit_historico.py`; si la Secretaría de Finanzas cambia el esquema de los informes de deuda, `_buscar_fila_deuda_bruta()`/`parse_ventana_trimestral()` en `descargar_deuda_tesoro.py`; el resto de cada script (agregación a long/wide, diccionario) no debería necesitar cambios.
- `descargar_deuda_tesoro.py` tiene las URLs de los informes 2013-2018 hardcodeadas (no siguen un patrón único, ver §7.2-7.3) — si se necesita extender la serie más allá de 2026-Q1, hay que agregar la URL del informe más reciente a `ARCHIVOS_TRIMESTRALES` siguiendo el patrón `deuda_publica_31-12-{año}.xlsx` (vigente desde 2019).

---

## 11. Addendum (2026-09-27) — ITCRM (tipo de cambio real multilateral), control de H2

**Por qué:** al arrancar H2 (tasa → inversión/crédito), `H2/CLAUDE.md` señalaba que faltaba un tipo de cambio *real* como control — el panel solo tenía el nominal (`tipo_cambio_mayorista_referencia`). El plan (`plan_empirico.md` §1) pide explícitamente "tipo de cambio real" como control de esa hipótesis.

**Cómo se obtuvo:** mismo patrón que el IPMP (§4) — la fuente no es la API de Estadísticas Monetarias sino un Excel estático publicado por otra área del BCRA. Se confirmó vía `catalogo_bcra.csv` (id `46211`, "Índices de Tipo de Cambio Multilateral para medir competitividad", formato XLSX) y se encontró la URL fija inspeccionando la página de aterrizaje (`bcra.gob.ar/indices-de-tipo-de-cambio-multilateral/`):

```
https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/ITCRMSerie.xlsx
```

El archivo trae 3 hojas (diaria, mensual, ponderadores); se usa la hoja **"ITCRM y bilaterales"** (diaria, base 17-12-2015=100), tomando solo la columna B (`ITCRM`) — las bilaterales por país (Brasil, Chile, EE.UU., etc.) no hacen falta para el control de H2. Mismo patrón de limpieza que IPMP: dos filas de encabezado (título + nombres de columna) se saltean con `skiprows=2`, y las notas al pie ("Nota: Datos provisorios...", "Fuente: INDEC...") se descartan con `dropna(subset=["fecha","itcrm"])` tras `pd.to_numeric(errors="coerce")`.

**Resultado:** 10.860 observaciones diarias, 1997-01-01 → 2026-09-25, sin huecos — misma calidad que IPMP (elaboración con metodología pública propia del BCRA). Integrado al panel vía `actualizar_itcrm.py` (mismo patrón aditivo que `actualizar_fred.py`/`actualizar_indec_hacienda.py`: parchea `series_externas_{long,wide}.csv` y el diccionario in-place) y clasificado en `COLUMNAS_TASA_PROMEDIO` de `armonizar_datos.py` (es un índice de mercado que varía todos los días, no un escalón mensual — mismo tratamiento que `ipmp_general` y los tipos de cambio nominales, no el de los índices de precios ffilleados).

**Pendiente, no bloqueante:** no se agregó recontraste en vivo en `validar_datos.py` para `itcrm` (sí lo tiene IPMP) — sería una extensión mecánica de `recontrastar_ipmp()` apuntando a la hoja "ITCRM y bilaterales" en vez de "IPMP diario desde dic-01", queda para cuando se retome esa parte del script.
