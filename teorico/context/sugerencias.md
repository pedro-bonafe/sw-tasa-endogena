# Sugerencias para el Desarrollo del Trabajo

## Estado: Generadas durante la estructuración del LaTeX (mayo 2026)

---

## SECCIÓN TEÓRICA

### S1. Agregar diagrama de fase para ilustrar la dinámica cuadrática

**Motivación:** La ecuación de movimiento cuadrática (ec. 10 del LaTeX) tiene
propiedades geométricas poderosas que un diagrama de fase comunica de manera
más efectiva que el álgebra sola.

**Implementación sugerida:** Graficar f(b) = A·b² + B(z)·b + C(z) junto con
la bisectriz b_t = b_{t-1}. Las intersecciones son los estados estacionarios;
la posición relativa de la parábola respecto de la bisectriz visualiza
inmediatamente la trampa.

**Código Python/R:** Se puede generar con matplotlib o ggplot2 variando z para
mostrar cómo la parábola "sube" y el punto de tangencia (b*_max) se desplaza
hacia la izquierda al aumentar z.

---

### S2. Incluir simulación numérica de trayectorias

**Motivación:** Una sección breve de calibración numérica con parámetros de
Argentina (2018-2023) permitiría:
- Ilustrar la dinámica real del modelo
- Validar cualitativamente la trampa de esterilización
- Dar base para la respuesta al director de tesis

**Parámetros de referencia sugeridos:**
- n = 0.01 (crecimiento demográfico 1% anual)
- r̄ = 0.03 (tasa libre de riesgo 3%)
- φ ∈ [0.02, 0.08] (prima de riesgo, calibrar con datos EMBI)
- γ ∈ [0.1, 0.5] (elasticidad fiscal, calibrar con datos)
- d̄ = 0.02-0.04 (déficit primario estructural 2-4% PIB)

**Condición a verificar en la simulación:** γ·φ vs. 1 (Riesgo de Resonancia)

---

### S3. Explorar versión con expectativas racionales

**Motivación:** El modelo actual es un modelo de "backward-looking dynamics".
Una versión con forward-looking expectations (FTPL - Fiscal Theory of the
Price Level, Woodford 1994; Cochrane 2001) cambiaría la condición de selección
del equilibrio y podría enriquecer el análisis de sostenibilidad.

**Decisión:** Esta extensión puede quedar fuera del presente capítulo pero
mencionarse como trabajo futuro en las Conclusiones.

---

### S4. Formalizar el modelo OLG más completamente

**Descripción:** Actualmente el Apéndice A describe el problema del hogar
pero no cierra el modelo de equilibrio general (mercado de capitales, función
de producción, ecuación de Fisher).

**Sugerencia:** Agregar:
- Función de producción Cobb-Douglas: Y_t = K_t^α (N_t)^{1-α}
- Condición de vaciamiento del mercado de capitales: k_{t+1} = s_t/(1+n)
- Ecuación de Fisher: (1+r_t)(1+π_{t+1}) = R_{k,t+1}

Esto da fundamentos más robustos a la condición de no arbitraje y permite
derivar la función de producción del paper directamente del OLG.

---

## SECCIÓN EMPÍRICA

### S5. Estrategia recomendada: SVAR con identificación de Cholesky

**Motivación:** La endogeneidad "todo depende de todo" señalada por el director
es el problema central. El SVAR con descomposición de Cholesky permite imponer
restricciones de contemporaneidad que reflejan la estructura del modelo teórico.

**Ordenamiento de Cholesky sugerido** (de más a menos exógeno):
1. Déficit fiscal primario (más exógeno: determinado por política fiscal)
2. Deuda pública total (acumula el pasado)
3. Tasa de interés de política / LELIQ
4. Inflación (más endógena: resultado de la monetización)

**Identificación:** La restricción es que las variables más "arriba" no responden
contemporáneamente a las de "abajo", lo que es consistente con los rezagos del modelo.

**Series de datos sugeridas (Argentina, frecuencia trimestral):**
- Deuda pública: INDEC / Mecon (% PIB)
- Tasa LELIQ: BCRA
- Inflación: IPC INDEC
- Déficit primario: Secretaría de Hacienda
- Período: 2003-2023 (excluir crisis 2001-2002)

---

### S6. Alternativa: Calibración numérica con datos argentinos

**Ventaja:** Evita completamente el problema de endogeneidad econométrica.
Se calibran los parámetros {φ, γ, r̄, d̄} para que el modelo reproduzca
los momentos de los datos (media y varianza de b_t/PIB, r_t, d_t/PIB).

**Procedimiento sugerido:**
1. Estimar φ con OLS: regresión del EMBI sobre b_{t-1}/PIB (relativamente exógeno)
2. Estimar γ con IV: instrumentar r_{t-1} con rezagos de política monetaria global (tasa Fed)
3. Calibrar {r̄, d̄} como promedios del período de referencia
4. Simular el modelo y comparar con datos observados (ejercicio de validación)

---

### S7. Considerar GMM/IV como tercera opción

**Instrumentos externos sugeridos para la tasa de interés:**
- Tasa de interés de la Fed (política monetaria global)
- Índice de aversión al riesgo global (VIX)
- Precio de las commodities (términos de intercambio)

Estos instrumentos son exógenos a la política doméstica argentina pero correlacionados
con las condiciones financieras domésticas, cumpliendo las condiciones de relevancia
y exogeneidad del IV.

---

## PRESENTACIÓN Y ESCRITURA

### S8. Escribir el Abstract y la Introducción al final

**Motivación:** Con el álgebra completamente cerrada y la estrategia empírica
definida, el Abstract y la Introducción deben reflejar los hallazgos exactos.
Escribirlos antes introduce el riesgo de que no coincidan con los resultados
finales.

**Elementos que deben estar en el Abstract:**
- La extensión propuesta (tres modificaciones a S&W)
- El resultado central (Trampa de la Esterilización, Proposición 2)
- La condición de estabilidad (Riesgo de Resonancia, γφ < 1)
- La metodología empírica elegida

---

### S9. Agregar tabla de notación al inicio

**Sugerencia:** Incluir una tabla de referencia rápida con todos los símbolos
del modelo al comienzo del documento (después del Abstract). Esto es estándar
en papers de macro teórica con muchos parámetros.

---

### S10. Considerar renombrar "Trampa de la Esterilización"

**Discusión:** El término "Trampa de la Esterilización" (Sterilization Trap)
es descriptivo y memorable. Sin embargo, en inglés el término "trap" tiene
connotaciones específicas en la literatura (liquidity trap, debt trap).

**Alternativas:**
- "Paradoja de la Esterilización" (Sterilization Paradox) — más conservador
- "Dominancia Cuasifiscal" (Quasi-fiscal Dominance) — más técnico
- Mantener "Trampa de la Esterilización" (recomendado) — original y descriptivo

---

### S11. Relacionar con la literatura de Fiscal Theory of the Price Level (FTPL)

**Autores clave a citar:**
- Leeper (1991): regímenes fiscal-monetario activo/pasivo
- Woodford (1994, 1995): fundamentos de la FTPL
- Cochrane (2001): deuda de largo plazo y política fiscal
- Bianchi y Mondragon-Velez (2022): sterilization bonds y reservas

La Trampa de la Esterilización puede enmarcarse como un caso de "fiscally
dominant regime" (Leeper 1991) donde la política monetaria activa no es
sostenible.

---
