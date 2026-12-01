# Plan de trabajo — Extensión empírica del Modelo S&W Ampliado

**Objetivo:** dar sustento empírico a la idea original — cómo la acumulación de deuda remunerada del BCRA (LELIQs, Pases) interactúa con la performance de la inversión, la actividad y el déficit — apoyándose en las implicaciones testeables que ya están, implícita o explícitamente, en `manuscrito_v2 (citas).tex`.

---

## 1. De la teoría a hipótesis testeables

El capítulo teórico no es solo una narrativa: cada mecanismo que describe es una relación entre variables observables. Mapeo cada una a la ecuación de la que sale.

| # | Hipótesis | Ecuación del modelo | Qué predice |
|---|---|---|---|
| H1 | La deuda remunerada eleva la tasa de interés/spread soberano | $r_t = \bar r + \phi\, b_{t-1}$ | $\phi>0$: mayor stock de deuda (Tesoro + LELIQs/Pases) rezagado predice mayor tasa/spread hoy |
| H2 | La tasa de interés deprime inversión/actividad y por esa vía el déficit | $d_t = \bar d + \gamma\, r_t$ | $\gamma>0$: mayor tasa predice menor inversión (FBKF), menor recaudación, mayor déficit |
| H3 | Mayor esterilización reduce el espacio fiscal | $b^*_{\max}(z)$ decreciente en $z$ (Proposición de la Trampa de la Esterilización) | Períodos de mayor $z$ (más esterilización relativa) preceden a episodios de estrés de deuda de corto plazo |
| H4 | Existen regímenes de estabilidad vs. inestabilidad estructural | $\gamma\phi \lessgtr 1$ (Apéndice B / H) | El producto de las elasticidades estimadas cruza el umbral 1 en sub-períodos identificables (ej. 2018, 2023) |
| H5 | La deuda del Tesoro "contamina" el costo de los pasivos del BCRA | Término cruzado $\frac{\phi}{1+n}b_{t-1}^T \ell_{t-1}$ (Apéndice E) | La tasa de LELIQs/Pases responde a la deuda del Tesoro, no solo a su propio stock |
| H6 *(stretch)* | La relación deuda→tasa es convexa, no lineal, cerca del límite | $r(B_{t-1})=\Theta_t/(N_y^R S_y^R-B_{t-1})$ (Apéndice F, extensión) | Un término cuadrático/no lineal en deuda es significativo, especialmente en sub-muestras de deuda alta |
| H7 | Mayor esterilización se traduce en mayor inflación de largo plazo | $\pi^*(z)$ (Apéndice G, extensión) | Relación positiva entre $z$ observado y la inflación de mediano plazo, controlando por agregados monetarios |
| H8 | Estanflación: un shock de deuda/tasa golpea actividad e inflación a la vez | Síntesis de H1+H2+H7 | IRF conjunta: shock a LELIQs/Pases → caída de inversión/actividad Y suba de inflación simultáneas |

H1, H2 y H8 son exactamente tu idea original, ahora descompuesta en objetos estimables. H3-H7 son las hipótesis adicionales que salen de leer el capítulo completo — le dan al director un menú más amplio del que elegir, y muestran que la tesis empírica no es una ocurrencia aislada sino que testea el modelo teórico punto por punto.

---

## 2. Estrategia econométrica, en etapas

### Etapa 1 — Los dos vínculos estructurales por separado (H1, H2)

Antes de un sistema conjunto, cada vínculo se estima solo, porque requiere menos supuestos de identificación:

- **H1 (deuda → tasa):** *local projections* (Jordà) de la tasa de LELIQs/Pases (o el spread soberano) sobre el stock rezagado de pasivos remunerados del BCRA + deuda del Tesoro, controlando por tasa de la Fed, EMBI Global y términos de intercambio (factores globales, exógenos a la política doméstica).
- **H2 (tasa → actividad/inversión/déficit):** local projections de inversión (FBKF) o crédito privado/PIB sobre el stock/tasa de pasivos remunerados, controlando por PIB y tipo de cambio real. El proxy más limpio: participación de LELIQs+Pases en los activos del sistema bancario vs. crédito privado/PIB — mide desplazamiento (*crowding-out*) directamente, con datos que ya publica el BCRA.

### Etapa 2 — Sistema conjunto (H8, estanflación)

SVAR con orden de Cholesky: déficit primario → deuda → tasa de LELIQ/Pases → inflación (de más a menos exógeno contemporáneamente). Robustecer con órdenes alternativos y, si es posible, restricciones de signo (Uhlig) en vez de depender de un único supuesto de recursividad.

### Etapa 3 — Calibración y contraste con la teoría

Con $\hat\phi$ y $\hat\gamma$ estimados en la Etapa 1, se calculan los $b^*_{\min}, b^*_{\max}$ implícitos (fórmulas ya derivadas en el capítulo teórico) y se comparan contra el stock observado de deuda remunerada en momentos críticos (2018, 2023): ¿la economía estuvo cerca del techo teórico antes de esos episodios? Es un ejercicio de validación fuera de muestra, no una regresión más.

### Etapa 4 — Extensiones opcionales (H4, H5, H6, H7)

- H4: estimar $\phi,\gamma$ con ventanas móviles o un modelo de parámetros cambiantes en el tiempo, y verificar si $\hat\gamma\hat\phi$ cruza 1 en los sub-períodos de crisis.
- H5: panel/regresión conjunta de la tasa de LELIQs sobre *ambos* stocks (BCRA propio + Tesoro) para testear el término cruzado del Apéndice E.
- H6 y H7 dependen de los Apéndices F y G (la extensión matemática nueva) — quedan como *stretch goals*, no como núcleo de la tesis empírica; se retoman si el tiempo lo permite.

---

## 3. Datos

| Serie | Fuente | Frecuencia |
|---|---|---|
| Stock LELIQs + Pases | Balance semanal BCRA | Semanal (mapea directo con $\ell_t$ del Apéndice E) |
| Deuda del Tesoro | Secretaría de Finanzas / Mecon | Mensual |
| Tasa de política / LELIQ / Pases | BCRA | Diaria/semanal |
| Spread soberano (EMBI Argentina) | JP Morgan / Ámbito / Rava | Diaria |
| Inversión (FBKF) | INDEC | Trimestral |
| Crédito al sector privado | BCRA | Mensual |
| Déficit primario | Secretaría de Hacienda | Mensual |
| Inflación (IPC) | INDEC (con series privadas para el período sin IPC oficial confiable) | Mensual |
| Brecha cambiaria | FX oficial vs. contado con liqui / MEP | Diaria |
| Tasa Fed, EMBI Global, VIX, términos de intercambio | FRED, JP Morgan | Diaria/mensual |

**Nota metodológica ya señalada en la revisión teórica:** el modelo está en términos per cápita ($b_t=B_t/N_t$); los datos disponibles suelen venir como % del PIB. Documentar explícitamente qué transformación se aplica.

---

## 4. Riesgo de quiebre estructural

2003–2023 cruza fin de la salida de la convertibilidad, controles de cambio kirchneristas, liberalización de Macri, pandemia, cepo cambiario y la crisis de 2023. No poner todo el período en un solo modelo sin más:

- Sub-muestras por régimen cambiario/monetario, o
- Dummies de régimen interactuadas con los regresores clave, o
- Modelo Markov-switching si el objetivo es robustez por sobre parsimonia.

---

## 5. Estructura de capítulos sugerida

- **Capítulo 2** (ya escrito): modelo teórico — este es `manuscrito_v2 (citas).tex`.
- **Capítulo 3**: datos y estrategia econométrica — Etapas 1 y 2 de arriba.
- **Capítulo 4**: resultados, calibración y contraste con la teoría — Etapa 3, con las extensiones de Etapa 4 si el tiempo alcanza.
- **Capítulo 5**: conclusiones y implicancias de política.

---

## 6. Para la conversación con tu director

Los puntos que probablemente generen preguntas, en orden de lo más a lo menos probable:

1. **Endogeneidad completa** ("todo depende de todo"): la respuesta ya está en la Etapa 1 — separar los vínculos individuales con instrumentos externos (Fed, EMBI Global) antes de ir a un sistema conjunto es precisamente la manera de mitigar esto sin resolverlo por completo.
2. **z como variable observable**: hay que construirla vos misma (no existe una serie oficial de "esterilización"). Sugerencia operativa: $z_t = \Delta(\text{LELIQs+Pases})/\text{Necesidad de Financiamiento Total}$, documentando alternativas (déficit primario vs. necesidades totales) como se señaló en `errores_correcciones.md`.
3. **Estabilidad de parámetros en 20 años de régimen cambiante**: la respuesta es la Sección 4 de arriba (sub-muestras/dummies/Markov-switching), no un VAR único para todo el período.
