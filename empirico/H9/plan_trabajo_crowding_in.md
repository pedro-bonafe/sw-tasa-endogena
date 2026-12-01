# Plan de trabajo — H9: el desarme de los pasivos remunerados y el *crowding in* (2024–2026)

**Fecha:** 2026-11-30
**Origen:** sugerencia del profesor de Macroeconomía III. Si la tesis sostiene que financiar al Tesoro con deuda remunerada del BCRA desplaza crédito privado, inversión y recaudación (H1 + H2), entonces es complementario —y casi necesario— mostrar que al cerrarse esa "canilla" ocurre lo inverso.
**Relación con el resto:** es el contrapunto de H2 (mismo mecanismo, en sentido contrario) y conecta con el Apéndice E del capítulo teórico (Tesoro y BCRA como entidades separadas, déficit cuasifiscal).

---

## 1. Pregunta

> ¿El desarme de la deuda remunerada en pesos que tenían los bancos (LELIQ → pases → LEFI, dic-2023 a jul-2025) liberó sus balances hacia el crédito privado (*crowding in*)? Y si fue así, ¿ese crédito se tradujo en más inversión y actividad y, por esa vía, en más recaudación de los impuestos sensibles al ciclo?

**Predicción, si el mecanismo de la tesis es simétrico:**
1. Los bancos más expuestos a LELIQ/pases en nov-2023 expanden más su crédito privado después del desarme.
2. Más crédito → más inversión (FBKF, importaciones de bienes de capital, construcción) y más actividad.
3. Más actividad → más recaudación de IVA, Ganancias de sociedades, seguridad social y débitos y créditos, por encima de lo que explican los cambios de alícuotas y la desinflación.

---

## 2. Cronología del tratamiento

| Fecha | Hecho |
|---|---|
| 13-dic-2023 | Tasa de pases pasivos 126% → 100% TNA (la de LELIQ queda en 133%) |
| 18/19-dic-2023 | Se dejan de licitar LELIQ; desde el 19-dic la tasa de política es la de pases pasivos a 1 día. Último vencimiento de LELIQ: 11-ene-2024 |
| 22-jul-2024 | Se elimina la ventanilla de pases pasivos; los bancos pasan ~$10,85 billones a **LEFI** (deuda del Tesoro). El costo de los intereses pasa del BCRA al Tesoro |
| abr-2025 | Régimen de bandas y salida parcial del cepo (ya en `regimen = bandas`) |
| 10-jul-2025 | Se dejan de ofrecer LEFI (vencen el 17-jul); el stock en cartera del BCRA se canjea por LECAP/BONCAP. Poco después vuelven los pases pasivos y hay una licitación del Tesoro fuera de calendario |

**Tres momentos a usar como quiebres:** dic-2023 (fin de LELIQ), jul-2024 (paso al Tesoro), jul-2025 (fin de LEFI).

---

## 3. Problemas de identificación y cómo los encara el diseño

| Problema | Por qué importa | Respuesta del diseño |
|---|---|---|
| **La deuda cambió de emisor, no desapareció** | `ell_t_bcra` cae a cero, pero buena parte pasó a deuda del Tesoro (LEFI, LECAP, encajes integrados con títulos) | Tratamiento = **deuda pública en pesos en cartera bancaria (BCRA + Tesoro) / depósitos**, no solo ℓ_t |
| **La tasa real subió** | De muy negativa (2023–ene-2024) a positiva desde mediados de 2024. Si hubo *crowding in*, fue por **cantidades** y no por la tasa (canal r = r̄ + φb del modelo) | Separar canal de cantidad (espacio en el balance) y canal de precio (tasa real ex ante). Puede explicar el signo "equivocado" de H2 |
| **El déficit se movió por decisión política** | El ajuste fiscal de 2024 hace que el resultado primario no sirva como variable de resultado | Usar **recaudación por impuesto**, limpia de cambios tributarios (PAIS, Ganancias 4ª, blanqueo/moratoria, retenciones, Bienes Personales) |
| **Olivera-Tanzi al revés** | La desinflación sola sube la recaudación real | Descomposición explícita: actividad vs. política tributaria vs. inflación |
| **Shocks simultáneos** | Desinflación/remonetización (sube la demanda de crédito), devaluación de dic-2023, sequía 2023, salida del cepo, elecciones 2025 | **Diseño por banco**: los shocks comunes caen en los efectos fijos de tiempo; solo queda la variación por exposición |
| **Muestra corta** | ~30 meses post-tratamiento | Frecuencia mensual; reportar intervalos y advertir sobre la baja potencia |

---

## 4. Fases

### Fase 0 — Decisiones previas (antes de bajar datos)

- [ ] Ventana: pre = ene-2022 a nov-2023 (para chequear tendencias previas), post = dic-2023 a último dato disponible.
- [ ] Frecuencia principal: **mensual** (balances por banco y recaudación son mensuales).
- [ ] Deflactor: el mismo que H1/H2 (`ipc_oficial` alcanza para 2022–2026, el empalme Mendoza es irrelevante en esta ventana).
- [ ] Definición de exposición $E_b$: (LELIQ + pases pasivos)$_b$ / activo$_b$ a nov-2023. Alternativa de robustez: / depósitos$_b$.
- [ ] Conversar con el director/profesor si H9 entra como sección del Capítulo 4 o como capítulo propio.

### Fase 1 — Datos (pipeline en `../datos/`, mismo esquema que lo existente)

| # | Serie | Fuente | Frec. | Script sugerido | Prioridad |
|---|---|---|---|---|---|
| 1 | **Balance por entidad** (títulos BCRA, títulos del Tesoro, préstamos al sector privado por línea, depósitos, activo, patrimonio) | BCRA — Información de Entidades Financieras | mensual | `datos/bcra/descargar_balances_entidades.py` | 🔴 núcleo |
| 2 | Stock de LEFI (jul-2024 a jul-2025) | BCRA / Secretaría de Finanzas | diaria/mensual | ampliar `descargar_series_bcra.py` | 🔴 |
| 3 | Tenencia bancaria de títulos públicos por emisor y encajes integrados con títulos | BCRA — Informe sobre Bancos (anexo xlsx) | mensual | `datos/bcra/descargar_infbanc_anexo.py` | 🔴 |
| 4 | **Recaudación tributaria mensual por impuesto** (IVA, Ganancias —separando sociedades y 4ª—, seguridad social, débitos y créditos, PAIS, derechos de exportación e importación, Bienes Personales) | ARCA / Secretaría de Hacienda | mensual | `datos/externas/descargar_recaudacion.py` | 🔴 núcleo |
| 5 | Préstamos por línea y tipo de titular (empresas vs. familias) | BCRA | diaria/mensual | ya catalogados en `metodologia_datos_bcra.md`; solo hay que habilitarlos | 🟠 |
| 6 | Tasas activas por línea (adelantos, documentos, personales, tarjetas) | BCRA | diaria | ampliar `descargar_series_bcra.py` | 🟠 |
| 7 | Importaciones de bienes de capital, ISAC (construcción), IPI manufacturero | INDEC | mensual | ampliar `actualizar_indec_hacienda.py` | 🟠 |
| 8 | FBKF posterior a 2024-Q4 | INDEC (verificar si salió con nueva base o id nuevo) | trimestral | ídem | 🟠 |
| 9 | Intereses de la deuda pública (resultado financiero, incluido el costo de LEFI) | Hacienda — Ejecución base caja | mensual | ampliar `actualizar_deficit_historico.py` | 🟡 |
| 10 | Liquidación de divisas del agro / producción (control por la sequía de 2023) | CIARA-CEC / MAGyP | mensual | `datos/externas/descargar_agro.py` | 🟡 |
| 11 | Calendario de cambios tributarios (dummies) | Boletín Oficial, armado propio | evento | `datos/externas/calendario_tributario.csv` | 🔴 (sin esto la Fase 6 no se interpreta) |

- [ ] Cada serie nueva: entrada en el diccionario correspondiente + chequeos en `validar_datos.py` (cobertura de fechas, saltos, signos).
- [ ] Armonizar las series agregadas en `panel_mensual.csv` y crear un **panel nuevo banco × mes** (`datos/paneles/panel_bancos_mensual.csv`): no encaja en los paneles agregados existentes.

### Fase 2 — Construcción de variables

- [ ] `deuda_publica_bancos_ars` = LELIQ + pases pasivos + LEFI + títulos del Tesoro en cartera bancaria (+ encajes integrados con títulos, en una variante aparte).
- [ ] `ratio_deuda_publica_depositos` (tratamiento agregado) y su versión por banco.
- [ ] `exposicion_nov23_b` = $E_b$ (fijo por banco).
- [ ] `tasa_real_exante` = tasa nominal mensualizada − expectativa REM (`rem_ipc_mediana_12m`) mensualizada.
- [ ] `recaudacion_ciclica_real` = IVA + Ganancias sociedades + seguridad social + débitos y créditos, real y desestacionalizada. `recaudacion_no_ciclica_real` = PAIS + derechos de exportación + blanqueo/moratoria + Bienes Personales.
- [ ] Gráfico de control: `ell_t_bcra` vs. `deuda_publica_bancos_ars`, para mostrar visualmente la "migración" (va al texto como motivación).

### Fase 3 — Descriptiva y estudio de eventos agregado

- [ ] Series 2022–2026 con líneas verticales en los tres quiebres: tratamiento consolidado, crédito privado real (empresas vs. familias), tasa real ex ante, EMAE, bienes de capital, recaudación cíclica real.
- [ ] Serie de tiempo interrumpida: nivel y pendiente antes y después de cada quiebre, con controles (EMBI, ITCRM, commodities, agro).
- [ ] **Chequeo clave:** ¿la proporción de deuda pública en el activo bancario efectivamente bajó? Si solo cambió de emisor, el *crowding in* agregado queda en duda y todo el peso pasa al diseño por banco.

### Fase 4 — Eslabón 1: deuda pública en bancos → crédito privado (núcleo)

Estudio de eventos con tratamiento continuo:

$$\Delta \log \text{crédito}_{b,t} = \sum_{k \neq -1} \beta_k \, E_b \cdot \mathbf{1}\{t = k\} + \alpha_b + \delta_t + X_{b,t-1}'\theta + \varepsilon_{b,t}$$

- $\alpha_b$: efecto fijo de banco; $\delta_t$: efecto fijo de mes (absorbe desinflación, devaluación, sequía, elecciones).
- Controles $X$: tamaño, liquidez, capital, depósitos, banco público/privado/extranjero.
- [ ] Tendencias previas: $\beta_k \approx 0$ para k < 0 (2022–nov-2023).
- [ ] Heterogeneidad: crédito a empresas vs. a familias; plazo (adelantos/documentos vs. hipotecarios).
- [ ] Robustez: excluir bancos públicos (BNA, provinciales), excluir los 5 más grandes, exposición sobre depósitos en vez de activo, errores agrupados por banco.
- [ ] Separar el efecto de cada quiebre (dic-2023, jul-2024, jul-2025): si el traspaso a LEFI no generó *crowding in* (los bancos siguieron con deuda pública, ahora del Tesoro), eso es un resultado en sí mismo.

### Fase 5 — Eslabón 2: crédito → inversión y actividad

- [ ] Local projections mensuales: shock = Δ crédito real a empresas (o el componente predicho por la exposición de la Fase 4, a modo de instrumento "Bartik").
- [ ] Variables de resultado: importaciones de bienes de capital, ISAC, IPI, EMAE; FBKF trimestral como confirmación.
- [ ] Aplicar las lecciones de H1/H2: regresores estandarizados, rezago de la dependiente, shocks en diferencias, Newey-West y RLM.

### Fase 6 — Eslabón 3: actividad → recaudación

- [ ] Estimar elasticidades de cada impuesto respecto del EMAE en el período previo (2016–2023, por régimen).
- [ ] Proyectar la recaudación contrafactual 2024–2026 "solo por actividad" y comparar con la observada.
- [ ] Descomponer el cambio de la recaudación real en: (a) actividad, (b) cambios de política tributaria (dummies de la Fase 1, ítem 11), (c) efecto inflación / Olivera-Tanzi, (d) residuo.
- [ ] Resultado esperado si H9 se cumple: el componente (a) es positivo y relevante en IVA, Ganancias de sociedades y seguridad social.

### Fase 7 — Test de simetría y vuelta al modelo

- [ ] Local projections agregadas 2006–2026 con el shock partido: $\Delta\ell^+$ (acumulación) vs. $\Delta\ell^-$ (desarme). ¿Los coeficientes son iguales y de signo opuesto?
- [ ] Comparar con el coeficiente de H2 y discutir el canal: si el *crowding in* aparece por cantidades y no por tasa, se refuerza la lectura de "represión financiera" para H2 y conviene una nota en el capítulo teórico (el desplazamiento opera sobre el volumen de crédito, no solo vía r_t).
- [ ] Calibración: ¿el desarme movió a la economía lejos de $b^*_{\max}$? Usar las fórmulas del capítulo con el tratamiento consolidado.

### Fase 8 — Escritura

- [ ] Sección "El experimento inverso: desarme de pasivos remunerados 2024–2026" en el Capítulo 4.
- [ ] `hallazgos.md` en esta carpeta, con el mismo formato que H1/H2 (un hallazgo entra solo si cambia una decisión de estimación).
- [ ] Notebook `analisis_datos.ipynb` en esta carpeta.

---

## 5. Orden recomendado

1. Fase 0 + ítems 🔴 de la Fase 1 (balances por banco, LEFI, títulos en cartera, recaudación, calendario tributario).
2. Fase 2 + Fase 3: ya con esto se ve si el tratamiento consolidado bajó o solo cambió de emisor. **Es la primera respuesta para llevarle al profesor.**
3. Fase 4 (núcleo).
4. Ítems 🟠 de la Fase 1 → Fase 5 → Fase 6.
5. Fase 7 y escritura.

---

## 6. Riesgos

| Riesgo | Mitigación |
|---|---|
| El portal de entidades financieras del BCRA no permite descarga masiva | Usar el anexo del Informe sobre Bancos (agregado por grupo de bancos) como alternativa de menor resolución |
| Recaudación por impuesto con cambios de cobertura (AFIP → ARCA) | Validar contra los totales publicados por Hacienda; documentar el empalme |
| Pocas entidades con exposición alta → poca variación | Usar grupos de bancos y reportar la distribución de $E_b$ antes de estimar |
| Muestra post corta | Mensual, intervalos de confianza explícitos y no sobreinterpretar horizontes largos |
| Resultado nulo o de signo contrario | También es un resultado: indicaría asimetría o que el canal de la tesis no opera por cantidades en el desarme. Llevarlo al director tal cual (misma regla que en H2) |
