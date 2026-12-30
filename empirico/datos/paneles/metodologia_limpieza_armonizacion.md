# Metodología de limpieza y armonización de datos para la validación empírica del Modelo S&W Ampliado

**Fecha:** 2026-08-04
**Insumos previos:** `../../plan_empirico.md` (hipótesis H1-H8), `../bcra/metodologia_datos_bcra.md`, `../externas/metodologia_datos_externos.md`, `../externas/analisis_fuentes_externas.md`
**Producto de este trabajo:** `panel_diario.csv`, `panel_mensual.csv`, `panel_trimestral.csv`, `diccionario_variables_panel.csv`, y el script `armonizar_datos.py` (todos en esta misma carpeta).

---

## 1. Objetivo

Las Etapas 1-2 (`metodologia_datos_bcra.md`, `metodologia_datos_externos.md`) dejaron 35 series crudas, validadas, pero en dos archivos separados, en niveles nominales, y sin ninguna de las transformaciones que la notación del modelo teórico exige ($m_t$, $a_t$, $\ell_t$ son per cápita y reales, no niveles nominales agregados). Este documento describe el pipeline que cierra esa brecha: unifica ambas fuentes, construye las variables derivadas que pide el modelo, y entrega tres paneles listos para las distintas piezas de la estrategia econométrica de `plan_empirico.md`.

Antes de escribir código se plantearon tres decisiones de diseño al usuario (ver el plan aprobado); las tres quedaron confirmadas y son la columna vertebral de este pipeline:

1. **Salida en 3 paneles por frecuencia** (diario, mensual, trimestral) en vez de una única frecuencia forzada.
2. **BADLAR (`badlar_bancos_privados_tna`) como serie principal de $r_t$**, por ser la única sin cortes institucionales entre 1999 y 2026; las tasas de pases y TAMAR quedan como series de control/robustez en el mismo panel.
3. **Deflactar con tres índices de precios en paralelo** (`ipc_oficial`, `ipc_empalmado`, `cer_rebasado`), para poder contrastar resultados en el Capítulo 4 en vez de comprometerse a un único deflactor.

---

## 2. Construcción de $\ell_t$ (pasivos remunerados del BCRA)

$\ell_t$ no existe como serie única en la fuente — es la suma de tres instrumentos que se sucedieron institucionalmente (Lebac/Nobac → LELIQ/NOTALIQ desde 2018 → predominancia de pases desde 2023-2024, ver `metodologia_datos_bcra.md` §5.1):

```
ell_t_bcra = lebac_nobac_otras_letras_ars + leliq_notaliq + pases_posicion_neta
```

### 2.1 Bug encontrado y corregido: fin de semana tratado como "instrumento inexistente"

La primera implementación hacía `fillna(0)` directo sobre las tres series antes de sumar, razonando que "NaN antes de 2018 significa que LELIQ no existía, stock=0" (ya verificado en `validar_datos.py`). Eso es cierto para el NaN *previo a la creación del instrumento*, pero **no** para el NaN de fines de semana y feriados (el BCRA no publica esos días, pero el stock no desaparece). El resultado, visible de inmediato en la verificación de la transición Lebac→LELIQ (dic-2017/ene-2018) que el propio script imprime en consola, era que $\ell_t$ caía a **cero exacto cada sábado, domingo y feriado** — un artefacto sin ningún sentido económico.

**Corrección:** cada componente se lleva primero por `ffill()` (propaga el último valor conocido hacia adelante, dentro del calendario diario ya reindexado) y recién después se aplica `fillna(0)` — que en ese punto solo afecta el NaN líder que el `ffill()` no pudo completar, es decir, exactamente el tramo anterior a que el instrumento existiera. El mismo problema, con la misma solución, se aplicó a la agregación mensual/trimestral (§6): `resample(...).last()` toma literalmente la última fila del período, que puede caer en un día no hábil: sin `ffill()` previo, meses/trimestres que terminan en fin de semana habrían quedado con `NaN` en vez del último stock real.

---

## 3. Tres índices de precios, rebasados a diciembre de 2016 = 100

### 3.1 Método: retropolación por tasas de variación, no por niveles

1. **`ipc_oficial`**: se reconstruye un nivel encadenando mes a mes la variación % oficial (`inflacion_mensual`, disponible desde 1943), sin corregir nada: $idx_t = idx_{t-1}\cdot(1+\pi_t/100)$.
2. **`ipc_empalmado`**: idéntico a (1) hasta diciembre de 2006; entre enero de 2007 y diciembre de 2015 se reemplaza, mes a mes, la variación oficial por la variación % de `ipc_mendoza` (la retropolación estándar se hace sobre tasas de variación, nunca empalmando niveles de dos fuentes con bases distintas directamente); desde enero de 2016 se retoma la variación oficial, encadenando desde donde quedó el nivel al final de 2015.
3. **`cer_rebasado`**: el CER del BCRA (id 30) ya es un índice de nivel — se usa tal cual, solo reescalado a la misma base para que las tres columnas sean comparables en magnitud.

### 3.2 Bug encontrado y corregido: el hueco de Mendoza (abril-2012 a diciembre-2015)

`analisis_fuentes_externas.md` §5 había verificado que `ipc_mendoza` tenía datos en enero-octubre de 2007 y que la serie seguía viva hasta 2026 — pero **nunca se chequeó que no faltara ningún mes en el medio de la ventana 2007-2015**. Al construir `ipc_empalmado`, la primera versión hacía `pct_empalmado[ventana] = pct_mendoza[ventana]` sin comprobar si `pct_mendoza` tenía datos ahí, y el `fillna(0)` posterior convertía cualquier mes sin dato de Mendoza en **0% de inflación** — silenciosamente incorrecto, no "sin dato".

La señal de alarma fue puramente económica, no técnica: el índice empalmado (que debería mostrar **más** inflación acumulada 2007-2015 que el oficial, dado el sub-reporte documentado del INDEC en esos años) mostraba **menos** (169,58% acumulado oficial vs. 106,08% empalmado). Investigando la causa se encontró que `ipc_mendoza` tiene **45 meses sin dato entre abril-2012 y diciembre-2015**, exactamente dentro de la ventana de reemplazo.

**Corrección:** se agregó un fallback explícito — donde `ipc_mendoza` no tiene dato dentro de la ventana 2007-2015, `ipc_empalmado` usa la tasa oficial en su lugar (la mejor alternativa disponible, documentada como tal, no un cero). El script imprime en cada corrida cuántos meses de la ventana usan Mendoza y cuántos caen en el fallback (63 y 45, respectivamente, sobre 108 meses totales). Con la corrección, `ipc_empalmado` pasó a acumular **más** inflación que `ipc_oficial` entre 2006 y 2016, como corresponde, y ambos convergen exactamente en el punto de re-empalme (dic-2015/ene-2016) — la verificación de este punto de unión se imprime en cada corrida del script. Se corrigieron `analisis_fuentes_externas.md` §5 y `metodologia_datos_externos.md` §3 para reflejar este hallazgo con la fecha en que se detectó.

**Implicancia para el Capítulo 3:** cualquier resultado que dependa de `ipc_empalmado` en el sub-tramo abril-2012/diciembre-2015 en realidad está usando la tasa oficial ahí (no Mendoza) — es decir, en esos 45 meses `ipc_empalmado` no corrige el sesgo que motivó construirlo. Vale la pena, si el tiempo lo permite, buscar una segunda fuente provincial (San Luis, CABA) que cubra ese sub-tramo específico.

---

## 4. Población interpolada

`poblacion_trimestral` (INDEC/Mecon, ya usada en la Etapa 2) se lleva a diaria y mensual por interpolación lineal (`interpolate(method="time")`). Se documenta explícitamente en el diccionario de salida que los puntos entre observaciones trimestrales son interpolación, no dato oficial — relevante porque toda variable "per cápita" del panel hereda esta aproximación.

---

## 5. Variables reales per cápita

Solo se deflactan los stocks/flujos nominales en pesos corrientes que corresponden a objetos $b_t=B_t/N_t$ del modelo: `adelantos_transitorios_bcra_tesoro`, `base_monetaria`, `ell_t_bcra`, `prestamos_sector_privado`, `fbkf_trimestral`. No se deflactan tasas, tipos de cambio, índices de precios, riesgo país ni la población misma — dividirlos por un índice de precios no tiene interpretación económica.

Para cada una de las 5, tres columnas de salida (una por deflactor): `{variable}_real_ipc_oficial`, `{variable}_real_ipc_empalmado`, `{variable}_real_cer` — todas divididas también por `poblacion_interpolada`. `fbkf_trimestral` además conserva una cuarta versión, `fbkf_trimestral_real_deflactor_indec`, usando el deflactor implícito propio de Cuentas Nacionales (`fbkf_deflactor`) como referencia "oficial" separada de las tres macro-deflactadas. `reservas_internacionales_usd` se pasa a per cápita sin deflactar (ya está en USD, no en pesos corrientes).

Verificación de sanidad tras la corrida: ninguna de las 16 columnas reales resultantes tiene valores infinitos ni negativos económicamente absurdos (el único caso al borde de cero es `ell_t_bcra_real_*`, que puede tocar un valor negligiblemente negativo si `pases_posicion_neta` es transitoriamente negativo -pases activos > pasivos-, no un error).

---

## 6. Régimen cambiario/monetario (columna `regimen`, para H4)

Periodización estándar de la literatura sobre historia monetaria/cambiaria argentina, con cortes de fecha ajustables:

| Régimen | Desde | Hasta |
|---|---|---|
| `convertibilidad` | inicio del panel (1996-01-01) | 2001-12-06 |
| `post_default` | 2001-12-06 | 2011-11-01 |
| `cepo_i` | 2011-11-01 | 2015-12-17 |
| `flotacion` | 2015-12-17 | 2019-09-02 |
| `cepo_ii` | 2019-09-02 | 2025-04-11 |
| `bandas` | 2025-04-11 | fin del panel |

### 6.1 Bug encontrado y corregido: el panel arrancaba en 1943, no en 1996

Los CSV crudos traen `inflacion_mensual` desde 1943 (es una serie histórica larga que el BCRA republica), y como el merge de todas las series usa la unión de fechas, el calendario del panel heredaba ese arranque de 1943 aunque casi ninguna otra serie exista tan atrás. Dos problemas: (a) ~53 años de filas casi enteramente `NaN` sin ningún propósito para este modelo, y (b) la columna `regimen` quedaba mal etiquetada — los primeros 705 meses (1943-2001) caían todos en el bucket `convertibilidad`, que en realidad empezó en 1991.

**Corrección:** se acotó el calendario del panel a partir de **1996-01-01**, que es cuando arrancan las primeras series de balance del BCRA (`base_monetaria`, `reservas_internacionales_usd`, `pases_posicion_neta`) y ya cubre con margen la ventana empírica de interés de `plan_empirico.md` (2003-2023). Esto no descarta ningún dato relevante: el historial completo de `inflacion_mensual` sigue disponible sin recortar en `series_bcra_wide.csv` para quien lo necesite fuera de este panel.

### 6.2 Actualización (2026-08-04): Fed funds rate y VIX ya integrados

El usuario consiguió la API key de FRED y corrió `../externas/actualizar_fred.py` (un script complementario a `descargar_fuentes_externas.py` que solo baja `fed_funds_rate` y `vix` y los mezcla en los CSV ya existentes, sin repetir las llamadas a ambito.com/datos.gob.ar/BCRA). Ambas series ya están en `series_externas_wide.csv` (1996-2026) y, por lo tanto, en los tres paneles de este pipeline — se agregaron a `COLUMNAS_TASA_PROMEDIO` para que se promedien correctamente al agregar a mensual/trimestral. El gap de FRED que `metodologia_datos_externos.md` §5 dejaba pendiente queda resuelto.

---

## 7. $z_t$ — solo el numerador

`delta_ell_bcra_ars` = diferencia período a período de `ell_t_bcra`, calculada en los paneles mensual y trimestral. Es el numerador de $z_t = \Delta\ell_t / \text{NFT}_t$ (`plan_empirico.md` §6, punto 2) — el denominador (Necesidad de Financiamiento Total) sigue bloqueado por la falta de una serie de déficit/deuda del Tesoro sin agujeros (`analisis_fuentes_externas.md` §1 y §4). La columna queda en el panel con ese nombre y esa limitación documentada explícitamente en `diccionario_variables_panel.csv`, no oculta.

---

## 8. Agregación a mensual y trimestral

Regla por tipo de variable:

- **Stocks** (`adelantos_transitorios_bcra_tesoro`, `base_monetaria`, componentes de $\ell_t$, reservas, préstamos, `ell_t_bcra`, población, reservas per cápita): último valor válido del período, con el `ffill()` previo descrito en §2.1 para evitar el problema de "último día del período cae en fin de semana".
- **Tasas/precios/índices diarios** (BADLAR, TAMAR, tasas de pases, tipos de cambio oficial/CCL/MEP/blue, riesgo país, IPMP, los tres índices de precios): promedio simple del período — `pandas` ya ignora los `NaN` al promediar, así que los fines de semana no necesitan tratamiento especial acá.
- **`inflacion_mensual`**, al agregar a trimestral: se encadena por producto compuesto ($\prod(1+\pi_i/100)-1$), no se promedia — promediar tasas de inflación mensuales para obtener la trimestral es un error común y da un número distinto (y sesgado) del correcto.
- **FBKF y su deflactor**: nativas trimestrales; en el panel mensual aparecen solo en los meses de cierre de trimestre, `NaN` en los demás — no se inventa un dato intermedio por interpolación.

### 8.1 Bug encontrado y corregido: los índices de precios promediados en vez de tomar el último valor

Los tres índices de precios (`ipc_oficial`, `ipc_empalmado`, `cer_rebasado`) quedaron inicialmente clasificados junto con BADLAR/tipo de cambio en el grupo "tasas/precios: promedio del período" (arriba). Pero, a diferencia de una tasa de interés que efectivamente varía día a día, estos tres índices son **escalones mensuales** llevados al calendario diario por `ffill()` (§3): dentro de un mismo mes valen lo mismo todos los días, y ese valor "salta" recién el primer día en que el dato del mes siguiente está disponible. Promediar un mes de esa serie da un número dominado por ~30 días del valor del mes *anterior* y solo 1 día del valor correcto.

El bug se detectó extendiendo `validar_datos.py` con un chequeo de que los tres índices valieran ≈100 en diciembre de 2016 (la base elegida): daban 98,85/98,85/98,07 en vez de 100 — la contaminación por el promedio con noviembre. **Corrección:** los tres índices se movieron al grupo de "stocks" (mismo tratamiento `ffill()`+`last()` que un stock de balance, aunque conceptualmente no lo sean) — es el tratamiento correcto para cualquier serie tipo escalón, no solo para balances contables. Con la corrección, los tres valen exactamente 100,00 en dic-2016.

---

### 8.2 Bug encontrado y corregido (2026-12-22): stocks reales con el IPC del mes anterior

El índice de precios entra en el panel diario el último día calendario del mes. Al agregar con "último valor", un stock real cuyo
último dato es del último día hábil llevaba el IPC del mes anterior si ese día no era fin de mes, y quedaba inflado en 1+π
(95 meses y 36 trimestres del crédito al sector privado; 1 dato de la deuda del Tesoro). `agregar_a_periodo` recalcula ahora cada
stock real con el IPC y la población del propio período, y conserva los faltantes. El panel diario no cambia. Los paneles mensual y
trimestral se regeneraron desde el panel diario versionado (datos hasta el 25-sep-2026), sin sumar datos nuevos.

## 9. Qué NO resuelve este pipeline (para no repetir la lista completa de `analisis_fuentes_externas.md`)

Denominador de $z_t$ (Necesidad de Financiamiento Total) — sigue siendo trabajo de las Etapas anteriores, no de la limpieza (Fed funds rate y VIX ya se resolvieron, ver §6.2; deuda del Tesoro y déficit primario 2007-2015 se resolvieron en §12, con el hueco residual jun-2010/sep-2012 documentado ahí). Además, `ipc_empalmado` heredó una limitación nueva y específica de este pipeline: no corrige el sub-tramo abril-2012/diciembre-2015 (§3.2).

---

## 10. Verificación

`validar_datos.py` (raíz del proyecto) se extendió con una Parte 3 dedicada a estos tres paneles — 20 chequeos, todos en verde en la corrida del 2026-08-04:

- Fechas ordenadas y sin duplicados en los 3 paneles.
- `ell_t_bcra` coincide exactamente con su reconstrucción desde los 3 componentes (chequeo de regresión para el bug de §2.1).
- Sin ceros espurios de `ell_t_bcra` en una ventana de 214 días (jun-dic 2018) donde el instrumento estaba sólidamente activo (regresión del mismo bug).
- Los tres índices de precios valen exactamente 100,00 en dic-2016 (regresión del bug de §8.1).
- `ipc_oficial` e `ipc_empalmado` convergen con diferencia de punto flotante (7,44e-16) desde ene-2016, como corresponde al diseño del empalme.
- `fbkf_trimestral` aparece en exactamente los mismos 76 meses en el panel mensual que observaciones tiene el panel trimestral (76) — no se infló por interpolación.
- `regimen` sin `NaN` y con exactamente las 6 categorías esperadas, en los 3 paneles.
- Ninguna de las 17 columnas reales/per cápita tiene valores infinitos, en ningún panel.
- Un chequeo de "sin negativos grandes" excluye explícitamente la ventana ene-abr/2025 (ver el hallazgo de "Fase 3" a continuación) en vez de ensanchar el umbral sin dejar rastro de por qué.

**Hallazgo adicional (no un bug, un dato real a documentar para el Capítulo 4):** `pases_posicion_neta` se vuelve fuertemente negativa entre mediados de enero y fines de abril de 2025 (ej. -1,27 millones de millones de ARS el 17-ene-2025), suficiente para que `ell_t_bcra` completo pase a terreno negativo esos días pese a que `lebac_nobac_otras_letras_ars` seguía siendo positivo. La ventana coincide con la transición al régimen de bandas cambiarias de abril de 2025 y es consistente con la desarticulación de pasivos remunerados del BCRA que precedió a ese cambio de régimen ("Fase 3" del programa económico vigente). `validar_datos.py` excluye explícitamente esta ventana del chequeo de valores negativos en vez de tratarla como error; queda documentada acá para que, si se usa en la estimación, se trate como el evento real que es y no se filtre por accidente como outlier.

---

## 11. Actualización (2026-08-05): PIB/actividad y resultado primario

Siguiendo `../../plan_trabajo_restante.md` §1 y §7 (pasos 1-2), se agregaron 4 series vía `../externas/actualizar_indec_hacienda.py` (mismo patrón incremental que `actualizar_fred.py`, sin repetir las llamadas a ambito.com/BCRA):

- **`emae_original`** y **`emae_desestacionalizado`** (INDEC, ids `143.3_NO_PR_2004_A_21`/`143.3_NO_PR_2004_A_31`): el Estimador Mensual de Actividad Económica, mensual, vivo hasta mayo-2026. Se buscaba originalmente el PIB trimestral que pide `plan_empirico.md` para el ratio crédito privado/PIB (id `166.2_PPIB_0_0_3`, dataset "Ingreso nacional... Base 2004") pero **ese PIB dejó de actualizarse después de 2024-Q4** (`is_updated: false` en el propio catálogo — mismo dataset del que sale `fbkf_trimestral`, que hereda la misma congelación). El EMAE, siendo el proxy mensual de actividad que usa toda la literatura argentina precisamente para esos casos, es la mejor opción como control de actividad en el panel mensual y no tiene ese problema.
- **`pib_nominal_trimestral`** (INDEC, id `166.2_PPIB_0_0_3`): se descargó de todos modos porque es el único PIB en pesos corrientes disponible (un índice como el EMAE no sirve como denominador de un ratio en unidades monetarias) — pero **queda congelado en 2024-Q4**, así que el ratio crédito/PIB solo puede calcularse hasta ahí con esta serie, no hasta el presente.
- **`resultado_primario_spnf`** (Hacienda/IMIG, id `452.3_RESULTADO_RIO_0_M_18_54`): resultado primario del Sector Público Nacional No Financiero, mensual, 2016-2026, vivo. Es el tramo "post-2016" que desbloquea el SVAR de H8 (Etapa 2) aunque el agujero 2007-2015 siga sin resolver (`analisis_fuentes_externas.md` §4).

**Tratamiento en la agregación** (ver §8): `emae_original`/`emae_desestacionalizado` se agregan por promedio (es un índice de actividad, no un stock ni una tasa puntual — promediar el nivel del período es más razonable que quedarse con el último mes del trimestre). `resultado_primario_spnf` es un **flujo** mensual en pesos: al trimestralizar se **suma** (resultado acumulado del trimestre), no se promedia ni se toma el último mes — mismo criterio que ya se aplicaba a `inflacion_mensual` (ahí por compuesto, acá por suma, según corresponda a la naturaleza de cada variable). `resultado_primario_spnf` se agregó también a `VARIABLES_A_DEFLACTAR` (real per cápita con los 3 deflactores).

**Corrección a `validar_datos.py`:** el chequeo de "sin negativos grandes" (pensado para stocks que deberían ser ≥0 salvo el evento de Fase 3, §8.1) inicialmente marcó como error los ~84 meses en que `resultado_primario_spnf_real_*` es negativo — pero un déficit fiscal negativo es su estado normal y frecuente en Argentina, no una anomalía. Se excluyó esta variable de ese chequeo específico (no del chequeo de infinitos, que sigue aplicando).

Validación: las 4 series nuevas pasan el recontraste en vivo contra `apis.datos.gob.ar` sin discrepancias. Total acumulado: **255 chequeos OK, 0 errores**.

---

## 12. Actualización (2026-09-22): deuda del Tesoro y cierre del agujero de déficit 2007-2015

Siguiendo `../../plan_trabajo_restante.md` §2 ("bloque de decisión con el director"), se
resolvieron los dos gaps genuinos, con dos scripts nuevos en `../externas/`:

**`actualizar_deficit_historico.py`** empalma `resultado_primario_spnf` en el tramo
2007-2015 con los informes mensuales de "Ejecución Base Caja" de la Secretaría de
Hacienda (`mecon.gob.ar/onp/documentos/resultado/caja/c{AAAA}/archivos/{mes}{AA}.xls`,
un archivo por mes, URL 100% predecible) — el mismo perímetro SPNF que ya usa la serie
IMIG 2016+. Resultado: 107/108 meses (falta sep-2007, el único mes cuyo archivo está
genuinamente roto en el servidor de origen, no es un límite del script). La serie ahora
cubre 2007-01 a 2026-06 sin el agujero.

**`descargar_deuda_tesoro.py`** agrega `deuda_tesoro_bruta_usd` (nueva variable, USD,
"deuda bruta total sin ajustar" tal como la define cada informe -- decisión del usuario,
2026-09-22): serie anual 1992-2009 desde el anexo de un único informe (hoja `A.11.2`,
informe dic-2009) + serie trimestral 2010 y 2013-2026 stitcheando un informe por año
(cada uno trae ~5 trimestres hacia atrás en la hoja `A.2.1`/`A.11.1`). **Queda un hueco
real jun-2010/sep-2012** (~2,75 años): en ese tramo la Secretaría de Finanzas solo
publicó la base bono-por-bono en Access (.mdb, sin tabla de totales) o el informe en
PDF, ninguno de los dos un Excel con el total ya calculado -- cerrarlo exigiría parsear
uno de esos dos formatos, que no se hizo sin confirmar antes con el usuario (ver
docstring del script).

**Conversión a ARS y deflactado** (`construir_deuda_tesoro_ars`, nueva función en
`armonizar_datos.py`): `deuda_tesoro_ars = deuda_tesoro_bruta_usd (ffill) *
tipo_cambio_mayorista_referencia (ffill)` -- mark-to-market con el tipo de cambio de
CADA día, no con el de cada informe trimestral (decisión del usuario: una devaluación
sube el costo en pesos de la deuda en dólares aunque no se emita deuda nueva, que es lo
económicamente correcto para un pasivo mayormente en moneda extranjera). Se agregó a
`VARIABLES_A_DEFLACTAR` -- mismos 3 deflactores y transformación per cápita que el resto.

**Bug encontrado y corregido durante esta actualización:** `deuda_tesoro_bruta_usd` se
ffillea con **límite de 370 días** (no sin límite): un `ffill()` sin límite tapaba en
silencio el hueco real de 2,75 años con el último valor conocido (mar-2010) en vez de
dejarlo como `NaN` -- el mismo tipo de error de "concatenar en silencio" que este
documento ya viene evitando en otros lados (§8.1, §3.2). El límite de 370 días (no más
corto) es necesario porque 1992-2009 son puntos *anuales* (~365 días entre sí) que sí
se sostienen durante todo el año como mejor proxy disponible. Además, `agregar_a_periodo`
(§8) tiene un segundo `ffill()` sin límite para el resto de los stocks (pensado para
bridging de fin de semana/feriado) que hubiera vuelto a tapar el hueco en la agregación
mensual/trimestral si no se excluía explícitamente a `deuda_tesoro_bruta_usd` y
`deuda_tesoro_ars` de ese segundo paso (`COLUMNAS_STOCK_YA_FFILLEADAS`).

Validación: `validar_datos.py` no tiene recontraste en vivo para estas dos fuentes
nuevas (no vienen de una API con endpoint estable, ver docstrings de ambos scripts para
el detalle de por qué), pero la Parte 3 (paneles armonizados) pasa sin errores con las
columnas nuevas incluidas -- en particular, sin infinitos ni fechas desordenadas.

---

## 13. Reproducibilidad

`armonizar_datos.py` es idempotente, no requiere red ni credenciales (opera enteramente sobre los CSV ya descargados en `../bcra/` y `../externas/`) y puede correrse desde cualquier directorio (las rutas se resuelven relativas a la ubicación del propio script, no al directorio de trabajo). Si se vuelven a descargar los CSV crudos con datos más recientes, alcanza con re-correr este script para regenerar los tres paneles.
