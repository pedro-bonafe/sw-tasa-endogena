# Errores y Correcciones Detectadas

## Estado: Registrado durante la generación del LaTeX (mayo 2026)

---

## 1. Error algebraico: factor 4 en el discriminante (CORREGIDO en LaTeX)

**Descripción:** En versiones previas del manuscrito, el discriminante de la
ecuación cuadrática en diferencias era expresado incorrectamente sin el factor 4.

**Formulación incorrecta:**
$$\Delta = (\bar{r} - n + z\gamma\phi)^2 - \phi z(\bar{d} + \gamma\bar{r})$$

**Formulación correcta** (ecuación ax² + bx + c = 0 con a = φ, b = r̄-n+zγφ, c = z(d̄+γr̄)):
$$\Delta = (\bar{r} - n + z\gamma\phi)^2 - 4\phi z(\bar{d} + \gamma\bar{r})$$

**Impacto:** El umbral crítico de deuda máxima sostenible y el umbral z* se
calculan incorrectamente sin el factor 4. Todas las simulaciones numéricas deben
usar la versión corregida.

**Estado:** Corregido en el LaTeX generado (ec. \eqref{eq:discriminant}).

---

## 2. Error de omisión: ausencia de l_{t-1} en el Apéndice E (CORREGIDO en LaTeX)

**Descripción:** En la formulación original del Apéndice E (desagregación
institucional), el término de contaminación cruzada omitía la dependencia
en los pasivos del Banco Central del período anterior.

**Formulación incompleta:**
$$\text{Término de contaminación} = \frac{\phi}{1+n} b_{t-1}^T$$

**Formulación correcta:**
$$\text{Término de contaminación} = \frac{2\phi}{1+n} b_{t-1}^T l_{t-1}$$

donde $l_{t-1}$ son los pasivos remunerados del Banco Central en t-1.
El factor 2 surge de la expansión del cuadrado $(b^T + l)^2$.

**Impacto:** Sin l_{t-1}, el resultado de la Proposición sobre explosividad del
déficit cuasifiscal no está correctamente enunciado. La condición de explosividad
depende del nivel tanto de la deuda del Tesoro como de los pasivos del BCRA.

**Estado:** Corregido en el Apéndice E del LaTeX generado.

---

## 3. Errores tipográficos del manuscrito manuscrito (no aplicable al LaTeX)

Los siguientes errores tipográficos fueron mencionados en el resumen de la
conversación con Gemini como pendientes de corrección en el manuscrito original:

- "acelera" → revisar conjugación y contexto gramatical
- "esterilizar" → posible variante ortográfica contextual
- "cuadrática" → verificar tilde en contextos de mayúsculas

**Nota:** El LaTeX generado usa las formas correctas en todos los casos.

---

## 4. Aclaración conceptual: interpretación de z en la restricción presupuestaria

**Descripción:** La restricción presupuestaria consolidada (ec. 3 en el LaTeX)
usa z como fracción del déficit TOTAL (incluyendo intereses implícitos). Es
importante que al estimar el modelo empíricamente se clarifique si z es sobre
el déficit primario o el déficit total (incluyendo cuasifiscal).

**Recomendación:** En la sección empírica, construir dos series alternativas
de z basadas en:
- (a) z = Δ(LELIQs + Pases) / Déficit Primario del Tesoro
- (b) z = Δ(LELIQs + Pases) / Necesidades Financieras Totales del Sector Público

---

## 5. Consistencia dimensional: per cápita vs. como fracción del PIB

**Descripción:** El modelo está formulado en términos per cápita (b_t = B_t/N_t).
Los datos disponibles generalmente expresan la deuda como fracción del PIB (B_t/Y_t).
La conversión requiere dividir por el producto per cápita y_t.

**Corrección necesaria:** En la sección empírica, documentar explícitamente si
se trabaja con b/N o b/Y y qué transformaciones se aplican.

---

## 6. Supuesto implícito: misma tasa r_t para Tesoro y BCRA

**Descripción:** En el Apéndice E, se asume que la tasa que remunera los pasivos
del BCRA (LELIQs) es la misma que la del Tesoro (condición de no arbitraje).
En la práctica, la tasa de LELIQs es fijada administrativamente por el BCRA
y puede diferir sistemáticamente de la tasa de bonos del Tesoro.

**Corrección sugerida:** Introducir una tasa diferenciada:
- r_t^T = tasa de bonos del Tesoro (endógena, ec. 4)
- r_t^L = tasa de LELIQs (fijada por política monetaria, potencialmente exógena)

Esto modifica la condición de contaminación cruzada en el Apéndice E.

---
