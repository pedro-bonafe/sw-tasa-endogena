# Análisis de disponibilidad y calidad — fuentes externas al BCRA

**Fecha:** 2026-08-03
**Continúa de:** `../bcra/metodologia_datos_bcra.md` §6 (tabla de series requeridas por `../../plan_empirico.md` que el BCRA no puede proveer)
**Objetivo de este documento:** para cada una de las 8 series externas pendientes, determinar (a) si existe una API o descarga estructurada, (b) su cobertura temporal real, y (c) los problemas de calidad/comparabilidad que hay que documentar antes de usarla en la estimación. Es un documento de *evaluación*, no de descarga — el código de extracción es el paso siguiente, una vez resueltas las decisiones que quedan abiertas acá.

---

## 0. Hallazgo transversal: existe un segundo portal de series unificado

Antes de ir fuente por fuente: gran parte de lo que sigue no salió de INDEC, Hacienda o Mecon por separado, sino de un único portal que ya las agrega:

```
GET https://apis.datos.gob.ar/series/api/series?ids={id}&desde=&hasta=
GET https://apis.datos.gob.ar/series/api/search/?q={texto}
```

Es la **API de Series de Tiempo de la Administración Pública Nacional** (`datos.gob.ar` / `argentina.gob.ar/datos-abiertos/api-series-de-tiempo`), sin autenticación, que según su propia documentación agrega más de 30.000 series de organismos públicos (INDEC, Secretaría de Hacienda, Secretaría de Política Económica, BCRA, direcciones de estadística provinciales). El endpoint `/search` funciona como buscador de texto libre sobre las descripciones de todas esas series, y `/series` devuelve la serie con metadatos completos (fuente, unidad, cobertura, si está vigente) pidiendo `metadata=full`.

**Advertencia de calidad general de este portal**, verificada empíricamente en las búsquedas de abajo: convive contenido muy vigente (series `is_updated: true` actualizadas al mes en curso) con series claramente abandonadas de hace 10-15 años (muchas terminan en 2012-2013, especialmente en indicadores del sistema financiero). Cada serie hay que auditarla individualmente por su campo `ultFechaInformada`/`is_updated`, no asumir que "está en el portal" implica que está viva.

---

## 1. Deuda del Tesoro Nacional (stock) — **veredicto: sin API, requiere consolidación manual**

**Se buscó:** una serie continua del stock de deuda pública nacional, para operacionalizar $b^T_t$ del modelo.

**Se encontró:**
- En `apis.datos.gob.ar` no hay una serie de *stock* de deuda soberana (búsquedas por "deuda bruta", "stock de deuda", "deuda del sector público nacional" devuelven casi exclusivamente series de deuda *externa privada* del BCRA o de gasto en *servicio* de la deuda — no el stock de capital adeudado por el Tesoro).
- La fuente primaria es la Secretaría de Finanzas (`argentina.gob.ar/economia/finanzas/datos-trimestrales-de-la-deuda` y `.../datos-mensuales-de-la-deuda`): publica **archivos individuales por trimestre/mes** (Excel `.xlsx`, `.zip` con bases, y PDF), sin un archivo único consolidado y **sin API**. La serie mensual llega hasta 2019 hacia atrás en la página vigente; hay un enlace a "Datos Anteriores" que sugiere que existen períodos previos, pero dispersos en archivos separados (probablemente con cambios de formato entre gestiones).

**Problemas de calidad, además de la falta de API:**
- Valuación mixta (USD vs. ARS) y necesidad de decidir si se usa deuda bruta total, deuda en moneda extranjera, o solo deuda con el sector privado (excluyendo intra-sector-público, que es lo que un modelo de "deuda de mercado" debería mirar).
- Deuda indexada (CER) vs. no indexada: su valuación en pesos corrientes depende del propio CER (serie 30, ya en `series_bcra_wide.csv`), lo cual acopla esta serie a la limpieza que ya se hizo del lado del BCRA.

**Veredicto:** es, de las 8 fuentes, la que más trabajo manual/artesanal exige: descargar entre 20 y 25 archivos trimestrales/mensuales históricos y armar la serie a mano, verificando en cada corte si cambió la metodología o el desagregado. No hay atajo de scraping razonable porque no hay una página ni un JSON que liste todos los archivos históricos con una URL predecible.

**Corrección (2026-09-22):** el veredicto de arriba era demasiado pesimista. Sí hay una página con los archivos históricos (`.../datos-trimestrales-de-la-deuda/datos-anteriores`, no explorada en esta pasada), y el informe de diciembre-2009 trae un anexo (`A.11.2`) con la serie **anual completa 1992-2009 en un solo archivo** — no hace falta reconstruirla trimestre a trimestre. Para 2010-2026, cada informe trae ~5 trimestres hacia atrás, así que un archivo por año (no ~76 archivos trimestrales) alcanza para reconstruir la serie por superposición. Implementado en `descargar_deuda_tesoro.py`. Sí queda un hueco real jun-2010/sep-2012 (~2,75 años), donde el único formato disponible es la base bono-por-bono en Access o el informe en PDF — eso si exige el trabajo manual/artesanal que preveía el veredicto original, pero acotado a 2,5 años en vez de a toda la serie. Detalle completo en `metodologia_datos_externos.md` §7 (fuente y decisiones) y `../paneles/metodologia_limpieza_armonizacion.md` §12 (integración al panel).

---

## 2. Spread soberano — EMBI Argentina — **veredicto: disponible, fuente no oficial pero confiable**

**Se buscó:** serie diaria del EMBI+ Argentina (JP Morgan).

**Se encontró:** JP Morgan no republica su propio índice gratis. Pero **ambito.com** —el medio de referencia financiera argentino— tiene un endpoint JSON no documentado detrás de su página `/contenidos/riesgo-pais-historico.html`, verificado funcionando:

```
GET https://mercados.ambito.com/riesgopais/historico-general/{desde}/{hasta}
```

Formato: `[["Fecha","Puntos"], ["31-01-2000","..."], ...]`. **Probado con un solo pedido de rango completo 2000-01-01 a 2026-08-03: devolvió 6.862 observaciones diarias sin cortes**, desde el 3 de enero de 2000 hasta el 31 de julio de 2026 — sin necesidad de paginar (a diferencia de la API del BCRA o del propio ambito.com para otras series, ver §6).

**Calidad:** es un espejo del EMBI+ de JP Morgan, no una elaboración propia de ambito.com — los valores son los mismos que reportan la prensa y las mesas financieras. El riesgo es puramente operativo: es un endpoint no documentado, sin garantía de estabilidad (mismo tipo de riesgo que el índice del catálogo del BCRA que se resolvió en la Etapa 1, `metodologia_datos_bcra.md` §2.2).

**Veredicto:** disponible y de buena calidad, con la salvedad de la fuente no oficial. Cubre sin problema toda la ventana temporal 2003-2026 de interés.

---

## 3. Formación Bruta de Capital Fijo (inversión) — **veredicto: disponible, oficial, buena calidad**

**Se encontró** en `apis.datos.gob.ar`, publicado por INDEC:

| id | Descripción | Frecuencia | Cobertura |
|---|---|---|---|
| `166.2_F_BRUTAIJO_0_0_19` | Formación bruta de capital fijo | Trimestral | 2006-01-01 → 2024-10-01 |
| `166.1_F_BRUTAIJO_0_0_19` | Formación bruta de capital fijo | Anual | 2006-01-01 → 2024-01-01 |
| `113.2_IDGIT_2004_T_29` | Índice de precios implícitos de la FBKF | Trimestral | 2004-01-01 → 2025-07-01 |

**Calidad:** es la serie de Cuentas Nacionales homogeneizada a la base metodológica vigente (INDEC no suele exponer en este portal series con quiebre de base sin re-empalmar). El único límite es que no arranca antes de 2006 — si el ejercicio empírico necesita muestra desde 2003-2004 (post-convertibilidad), hay que buscar en el sitio de INDEC directamente la serie con la base metodológica anterior y empalmarla, con el cuidado de documentar el empalme (mismo criterio que se aplicó para $\ell_t$ del lado del BCRA).

**Veredicto:** buena fuente, lista para usar desde 2006; falta resolver el tramo 2003-2005 si hace falta.

---

## 4. Déficit primario / Necesidad de Financiamiento — **veredicto: disponible mayormente, con un quiebre metodológico de 3 tramos y un agujero de ~9 años**

Esta es la fuente con el hallazgo de calidad más importante de todo el análisis. En `apis.datos.gob.ar`, buscando "resultado primario" / "superávit primario", aparecen **series de Secretaría de Hacienda fragmentadas en vintages metodológicos que no se pisan entre sí**:

| Tramo | id (ejemplo) | Frecuencia | Cobertura | Metodología |
|---|---|---|---|---|
| Histórico viejo | `379.4_RESULTADO_006__36_27` (y variantes 375/376/377) | Mensual | 1993-01 → 2006-12 | "Metodología 1993-2006" |
| **(sin serie encontrada)** | — | — | **2007-01 → 2015-12** | — |
| Informe Mensual (IMIG) | `452.3_RESULTADO_RIO_0_M_18_54` | Mensual | 2016-01 → 2026-06 | corriente, `is_updated: true` |
| Esquema AIF Tesoro | `373.6_SUPERAVIT_017__23_65` | Trimestral | 2015-01 → 2026-04 | "Metodología 2017" |

**El tramo 2007-2015 no aparece bajo ninguna búsqueda razonable en este portal** ("resultado base caja 2007", "ejecución presupuestaria", "SPNF base caja", etc. no lo traen). Esto coincide, no por casualidad, con exactamente la misma ventana en la que el IPC oficial está cuestionado (§5) — son los años de mayor opacidad estadística del período kirchnerista en general, no solo en precios.

**Veredicto:** hay que decidir entre (a) conseguir el tramo faltante directamente del Boletín Fiscal histórico de Hacienda (probablemente en PDF/Excel, no en este portal) o (b) aceptar el agujero y tratar 2007-2015 como sub-muestra sin esta variable, lo cual además refuerza — con evidencia concreta — la recomendación de `plan_empirico.md` §4 de no correr un modelo único para todo 2003-2026 sino por sub-períodos.

**Corrección (2026-09-22):** opción (a) resultó viable y mucho más simple de lo previsto. El tramo faltante no está en un "Boletín Fiscal" en PDF sin estructura: la Oficina Nacional de Presupuesto (ex-Hacienda) sigue publicando, para cada mes desde por lo menos 2003, un informe "Ejecución Base Caja" en Excel con URL 100% predecible (`mecon.gob.ar/onp/documentos/resultado/caja/c{AAAA}/archivos/{mes}{AA}.xls`), con una fila "SUPERAVIT PRIMARIO TOTAL" ya calculada en el mismo perímetro SPNF que la serie 2016+. Implementado en `actualizar_deficit_historico.py`: 107 de 108 meses (falta solo sep-2007, archivo roto en el servidor de origen). El agujero está resuelto, no hace falta acotar la muestra por esta razón específica (el resto de los argumentos de quiebre estructural de `plan_empirico.md` §4 siguen aplicando igual). Detalle completo en `metodologia_datos_externos.md` §6 (fuente y decisiones) y `../paneles/metodologia_limpieza_armonizacion.md` §12 (integración al panel).

---

## 5. IPC alternativo para 2007-2015 — **veredicto: mejor de lo esperado — hay una serie oficial provincial continua**

`plan_empirico.md` (§3, nota) preveía tener que salir a buscar series privadas tipo "IPC Congreso" para este tramo. Se encontró algo mejor: el propio `apis.datos.gob.ar` republica el **IPC de la Provincia de Mendoza (DEIE), base 2010=100**:

```
id = 195.1_NIVEL_GENERAL_0_0_13
```

Verificado explícitamente pidiendo el tramo 2007: **hay datos mensuales sin huecos desde enero de 2007**, y verificado también en el otro extremo: la serie sigue viva y actualizada hasta **enero de 2026** (`is_updated`, últimos valores confirmados por pedido directo, pese a que el metadato `dataset.issued` diga 2017 — ese campo describe cuándo se registró el dataset en el catálogo, no su vigencia).

**Corrección (2026-08-04, detectada recién al construir `../paneles/armonizar_datos.py`):** la verificación de arriba solo chequeó el inicio y el final de la serie. **El medio tiene un hueco real de abril-2012 a diciembre-2015 (45 de los 108 meses de la ventana 2007-2015 sin dato)**, que no se había detectado antes. La serie de Mendoza cubre bien 2007-2012 y retoma en 2016, pero no todo 2007-2015 sin interrupciones como se afirmaba acá. El pipeline de limpieza usa un fallback explícito a la tasa oficial en esos 45 meses en vez de asumir continuidad (ver `../paneles/metodologia_limpieza_armonizacion.md` §3). Lección de método: verificar la cobertura de una serie mensual larga exige chequear que no falte ningún mes *dentro* del rango, no solo los extremos.

**Por qué importa que sea de Mendoza:** durante la intervención del INDEC (2007-2015) las direcciones de estadística provinciales que siguieron midiendo con metodología propia (Mendoza, San Luis, CABA, entre otras) fueron precisamente la base de los índices privados sustitutos que usó la literatura académica de la época (el llamado "IPC Congreso" era un promedio de este tipo de fuentes). Conseguir la serie de Mendoza *desde una fuente de datos abiertos del propio Estado nacional* (republicada por la ex-Subsecretaría de Programación Macroeconómica) es preferible a levantar un dataset armado por terceros sin trazabilidad de fuente.

**Calidad/limitación:** es la medición de una sola provincia (no nacional), con su propia canasta de consumo — no es un reemplazo perfecto del IPC nacional, es un proxy. Conviene, si el tiempo lo permite, cruzarla contra San Luis y/o CABA (ambas aparecen también en el catálogo, sin verificar todavía su cobertura exacta) para un empalme más robusto o al menos para reportar sensibilidad del resultado a la fuente de precios en el tramo cuestionado.

**Veredicto:** gap resuelto con una fuente aceptable; pendiente decidir si se usa sola o promediada con otras provinciales.

---

## 6. Brecha cambiaria (CCL / MEP) — **veredicto: disponible, misma fuente no oficial que el EMBI, con una limitación técnica**

**Se encontró**, en la misma familia de endpoints no documentados de ambito.com que el riesgo país:

```
GET https://mercados.ambito.com/dolarrava/cl/historico-general/{desde}/{hasta}    (Contado con Liqui)
GET https://mercados.ambito.com/dolarrava/mep/historico-general/{desde}/{hasta}   (MEP)
GET https://mercados.ambito.com/dolar/informal/historico-general/{desde}/{hasta}  (blue, por si hace falta como control adicional)
```

**Cobertura verificada:** datos reales desde 2017 en adelante (probado explícitamente enero de 2017: hay serie). Antes de 2017 el endpoint responde vacío (`[["Fecha","Referencia"]]`, sin filas) — consistente con que el CCL/MEP como variable de seguimiento diario sistemático es, en la práctica, un objeto post-2011/2015 (cepo cambiario), no algo que se mida de forma continua antes.

**Limitación técnica encontrada:** a diferencia del endpoint de riesgo país (que toleró los 26 años en un solo pedido), **este endpoint devuelve error HTTP 400 en rangos largos** (probado: falla pidiendo 2000→2026, 2011→2026, 2015→2026, 2019→2026; funciona bien pidiendo ventanas de ≤1 año, ej. 2023-01-01→2024-01-01). El límite exacto no está documentado — el downloader que se construya tiene que paginar por año o por semestre, con el mismo criterio defensivo ya usado para la API del BCRA (`descargar_series_bcra.py`, paginación por año calendario), no asumir que un pedido de rango completo funciona.

**Veredicto:** disponible y de buena calidad para el período que realmente importa (cepo cambiario en adelante), con la salvedad operativa de la paginación y la misma reserva de "fuente no oficial" que el punto 2.

---

## 7. Tasa Fed / EMBI Global / VIX / términos de intercambio — **veredicto: mixto — FRED cubre 3 de 4, el 4° hay que resolverlo con una decisión, no con más búsqueda**

**FRED (Federal Reserve Bank of St. Louis)** — confirmado accesible (`api.stlouisfed.org/fred/...`), **requiere API key gratuita** de autoregistro instantáneo (sin costo, sin aprobación manual — se pidió sin key y el error devuelto confirma que el único requisito es `api_key`). Series candidatas, todas de buena calidad y actualización diaria/continua conocida en la literatura:

| Necesidad | Serie FRED sugerida |
|---|---|
| Tasa Fed | `DFF` (Effective Federal Funds Rate, diaria) |
| VIX | `VIXCLS` (CBOE Volatility Index, diaria) |
| EMBI Global | **no hay serie FRED 1:1** — es propietaria de JP Morgan igual que el EMBI Argentina. Proxy razonable disponible en FRED: `BAMLEMPBPUBSICRPIEY` (ICE BofA Emerging Markets Corporate Plus Index, spread), que no es el mismo índice pero cumple el mismo rol conceptual de "spread EM global" como control. Alternativa: buscar si ambito.com u otro medio también expone un EMBI Global reverse-engineered (no verificado en esta pasada). |
| Términos de intercambio | **Ya resuelto sin FRED**: el propio catálogo del BCRA (`catalogo_bcra.csv`, fuente id `46209`, "Índice de Precios de las Materias Primas de exportación", serie diaria) es un proxy de términos de intercambio específico para Argentina, mejor que cualquier índice de commodities genérico de FRED — falta simplemente agregarlo a `descargar_series_bcra.py` (no se incluyó en la primera tanda de 22 variables) en vez de salir a buscarlo afuera. |

**Veredicto:** Fed funds rate y VIX resueltos y triviales de descargar; el índice de materias primas del BCRA resuelve términos de intercambio sin salir del ecosistema ya construido; el único punto abierto genuino es el proxy de EMBI Global, que es una decisión metodológica (qué proxy aceptar) más que un problema de búsqueda.

---

## 8. Población ($N_t$) — **veredicto: disponible, oficial, buena calidad**

En `apis.datos.gob.ar`, fuente conjunta INDEC + Secretaría de Política Económica:

| id | Frecuencia | Cobertura |
|---|---|---|
| `9.1_POB_2004_A_9` | Anual | 2004 → 2025 |
| `9.2_P_2004_T_9` | Trimestral (interpolada) | 2004 → 2026 |

**Calidad:** son proyecciones oficiales (INDEC no hace censos anuales; entre censos se usan proyecciones intercensales, que es lo estándar y lo esperable). No arranca antes de 2004 — para una muestra que empiece en 2003 falta apenas un año, resoluble con una extrapolación lineal trivial o aceptando que la muestra per cápita arranque en 2004 en vez de 2003.

**Veredicto:** gap resuelto sin reservas relevantes.

---

## 9. Tabla resumen

| # | Fuente | Disponibilidad | Calidad / cobertura | Acción pendiente |
|---|---|:---:|---|---|
| 1 | Deuda del Tesoro (stock) | 🟢 Resuelto (ver corrección 2026-09-22 arriba) | 1992-2010 anual, 2013-2026 trimestral; **hueco real jun-2010/sep-2012** (solo Access/.mdb o PDF) | Ninguna salvo cerrar 2010-2012 (parsear .mdb o PDF), no bloqueante |
| 2 | EMBI Argentina (spread) | 🟢 Endpoint no oficial, funciona | 2000-2026 completo, sin huecos, en un solo pedido | Ninguna — lista para descargar |
| 3 | FBKF (inversión) | 🟢 API oficial (INDEC) | 2006-2024/25, trimestral | Resolver empalme si se necesita 2003-2005 |
| 4 | Déficit primario / NFT | 🟢 Resuelto (ver corrección 2026-09-22 arriba) | 2007-2026 completo (falta solo sep-2007) | Ninguna |
| 5 | IPC alternativo 2007-2015 | 🟢 API oficial (IPC Mendoza) | 2007-2026 continuo | Opcional: cruzar con San Luis/CABA para robustez |
| 6 | Brecha cambiaria CCL/MEP | 🟢 Endpoint no oficial, funciona | 2017-2026 (antes, sin datos) | Paginar por año/semestre (limitación técnica del endpoint) |
| 7a | Tasa Fed / VIX | 🟢 FRED, requiere API key gratis | Completa y estándar | Registrarse en FRED (2 minutos) |
| 7b | Términos de intercambio | 🟢 Ya resuelto vía BCRA (IPMP, id 46209) | Diaria, ya mapeada en la Etapa 1 | Agregar a `descargar_series_bcra.py` |
| 7c | EMBI Global | 🟡 Sin réplica exacta | Proxy disponible en FRED (spread EM corporativo) | Decisión metodológica: aceptar el proxy o descartar el control |
| 8 | Población | 🟢 API oficial (INDEC/Mecon) | 2004-2026 | Ninguna |

**Lectura de conjunto (actualizada 2026-09-22):** de 10 sub-ítems, 8 están resueltos y listos para usar, y 2 requieren una decisión metodológica menor (empalme FBKF pre-2006, proxy de EMBI Global) — ninguno exige ya trabajo manual/artesanal bloqueante. Los dos gaps que originalmente parecían requerirlo (deuda del Tesoro, agujero 2007-2015 del resultado fiscal) tenían atajos de scraping que esta pasada no había encontrado; ver las correcciones fechadas 2026-09-22 en §1 y §4 y el detalle de implementación en `metodologia_datos_externos.md` §6-7 y `metodologia_limpieza_armonizacion.md` §12. Queda un hueco residual chico y ya acotado: deuda del Tesoro jun-2010/sep-2012 (~2,75 años, solo disponible en Access/.mdb o PDF), que afecta a H5 en ese sub-tramo específico pero no al resto de las hipótesis.

---

## 10. Nota metodológica transversal

Tanto en el BCRA (`metodologia_datos_bcra.md` §5.1, ruptura de la tasa de política) como acá (déficit primario en 3 vintages, deuda del Tesoro sin serie única) aparece el mismo patrón: **las series macro-fiscales argentinas de largo plazo casi nunca son series únicas — son empalmes de vintages metodológicos que hay que documentar explícitamente, no concatenar en silencio**. Esto no es un obstáculo lateral del capítulo de datos: es, en sí mismo, evidencia consistente con la premisa del modelo teórico (inestabilidad institucional recurrente en la gestión de la deuda y la política monetaria argentina) y vale la pena decirlo así en la redacción del Capítulo 3, en vez de tratarlo como un detalle técnico a esconder en una nota al pie.
