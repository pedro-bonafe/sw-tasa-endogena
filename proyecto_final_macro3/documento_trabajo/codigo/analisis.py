# Textos de análisis de cada bloque. construir_notebook.py los inserta, con la marca
# <!-- analisis -->, después de la celda correspondiente; armar_html.py los muestra en un
# recuadro de respuesta. Los números salen de la ejecución del notebook (diciembre de 2026):
# si se reconstruyen los paneles, revisar que sigan valiendo.

DATOS_TASA_REAL = r"""
**Análisis.** La tasa real *ex ante* existe en 74 trimestres fuera de la convertibilidad: el REM empieza en 2004 y
tiene un hueco entre fines de 2012 y mediados de 2016 (Tablas 1.3a y 1.3b), cuando el relevamiento se interrumpió.
Ese hueco, más el fin de la FBKF en 2024, explica que la muestra agrupada del eslabón 2 tenga solo 60 trimestres.

La serie oscila entre −15,6 % y 26,5 % anual, con un desvío estándar de 8,3 pp. Ese desvío es la unidad de los
efectos de la sección 4: "un desvío estándar más de tasa real" quiere decir unos 8 puntos porcentuales, que es como
lo traduce el paper (§5.2). La tasa real fue negativa en 2004–2006 y, sobre todo, entre 2020 y mediados de 2024
(represión financiera con inflación alta, con el piso en 2023); fue positiva en 2008–2009, en 2016–2019 (con el pico
en los apretones de 2018–2019, cuando las LEBAC y LELIQ crecían más rápido) y de nuevo desde fines de 2024.
"""

DATOS_FIG1 = r"""
**Análisis.** La Figura 1 motiva la pregunta del paper. Entre 2004 y 2019 el stock de deuda remunerada osciló entre
24 % y 77 % del crédito privado; desde 2020 se disparó hasta un pico de 138,7 % en el tercer trimestre de 2023 (el
paper redondea a "cerca de 140 %"). En el mismo período el crédito real per cápita cayó de su máximo de 2018 (índice
611) a 255 a fines de 2023: el 42 % del máximo. El paper dijo primero "apenas un tercio" y, desde el 10-dic-2026, "menos
de la mitad (44 %)"; el 22-dic-2026 pasó a 42 %, al corregir el deflactor del panel (sección 7.1).

El panel (b) muestra el desarme: desde mediados de 2024 la deuda remunerada prácticamente desaparece (el promedio
del ratio desde 2024-T4 es 0,2 %) y el crédito se recupera hasta 491 en 2026-T2, el 80 % del máximo de 2018. La
correlación negativa a simple vista es la hipótesis de desplazamiento; las secciones 3 a 6 prueban si es causal y
por qué canal.
"""

MODELO = r"""
**Análisis.** Con los parámetros ilustrativos, la ley de movimiento tiene dos estados estacionarios mientras
$z<z_{\max}=0{,}822$; la fórmula cerrada de $z_{\max}$ coincide con la búsqueda numérica del discriminante, lo que
verifica el álgebra. Al subir $z$ de 0,25 a 0,75, $b^*_{\min}$ (estable) sube de 0,13 a 0,59 y $b^*_{\max}$ (el umbral
inestable) baja de 1,79 a 1,18: la cuenca de estabilidad se achica por los dos lados. La derivada
$\partial b^*_{\max}/\partial z$ es negativa y crece en valor absoluto (−0,89, −1,13, −2,20) a medida que $z$ se
acerca a $z_{\max}$, donde los dos equilibrios se juntan y desaparecen. Esa es la "trampa de esterilización": cuanto
más esteriliza el banco central, menos deuda puede sostener antes de entrar en la zona explosiva.

Para el trabajo empírico importa qué parámetro se puede medir. El eslabón 1 busca $\varphi$ (cuánto sube la tasa
con el stock); el eslabón 2, el efecto de la tasa y del stock sobre la inversión y el crédito.
"""

H1_ESPURIA = r"""
**Análisis.** Sin transformar, el coeficiente es del orden de $10^{11}$ y el número de condición de $10^{13}$: es
un problema de escala (la deuda está en pesos y la BADLAR en %), no de colinealidad, y desaparece al estandarizar
(número de condición 1,3). El problema serio es otro: con la BADLAR en nivel sin su rezago, el Durbin-Watson es
0,008, señal de una regresión espuria entre dos series muy persistentes. Al agregar el rezago, el DW pasa a 2,17,
el R² a 0,998 y el coeficiente de la deuda cae de 12,2 a 0,059. Ese 0,059 sigue significativo (p < 0,001), pero ya
es un efecto de un día, chico: un desvío estándar más de deuda sube la BADLAR del día siguiente en 0,06 pp.
"""

H1_REGIMEN = r"""
**Análisis.** El 0,059 agrupado no sobrevive a la partición por régimen: en 2002–2019 el coeficiente es 0,009
(p = 0,38) y en 2019–2026 es 0,10 (p = 0,26). Que la agrupada sea significativa y las partes no es la huella de un
efecto *entre* regímenes (deuda alta y tasa alta en el segundo cepo) y no *dentro* de cada régimen, que es lo que
identifica $\varphi$.

Las otras dos especificaciones apuntan igual. En diferencias, el coeficiente agrupado es negativo (−0,023, p = 0,065)
y ninguna parte es significativa (p = 0,29 y 0,24). En el panel mensual la agrupada vuelve a dar fuerte (1,20,
p < 0,001) con un DW de 0,99, y las partes no (p = 0,31 y 0,13). La tabla de φ del apéndice del paper decía p = 0,12 para
esta última celda (de una corrida anterior); se corrigió a 0,13 el 10-dic-2026. No cambia la conclusión.
"""

H1_CONFUSOR = r"""
**Análisis.** Sacar el EMBI de los controles cambia el resultado del segundo cepo: el coeficiente pasa de 0,10
(p = 0,26) a 0,19 (p = 0,021). El EMBI es un *mal control*: si la deuda sube la tasa porque sube el riesgo país,
controlar por el EMBI bloquea justamente el canal que se quiere medir. Por eso la especificación sin EMBI es la
relevante para $\varphi$.

Pero ese 0,19 no sobrevive a la brecha cambiaria: con la brecha CCL rezagada el coeficiente se vuelve negativo
(−0,16, p = 0,19). La deuda y la brecha se mueven juntas (correlación 0,80): cuando hay presión cambiaria el BCRA
emite más pasivos remunerados y convalida tasas más altas al mismo tiempo. Es comovimiento ante un tercer factor,
no un efecto de la deuda sobre la tasa. La deuda del Tesoro, en cambio, no explica nada (0,18, p = 0,027).

**Corrección en el paper.** El análisis original (`empirico/H1`, septiembre de 2026) obtuvo p = 0,40 con 1.428
días; con el panel versionado son 1.108 días y p = 0,19, porque la serie del dólar CCL no tiene datos en 2025. La
conclusión (no significativo, cambio de signo) es la misma. El 10-dic-2026 el §5.1 y la tabla de φ del apéndice pasaron a
p = 0,19 y correlación 0,80, con una nota sobre la muestra.
"""

H1_DEPENDIENTES = r"""
**Análisis.** La brecha del dólar informal (que existe desde 2002 y no pierde 2025) permite controlar en toda la
muestra. Con ese control:

- **BADLAR**: el efecto agrupado se debilita a 0,033 (p NW = 0,085) y desaparece por régimen. No hay $\varphi$ en la
  tasa de los depósitos.
- **EMBI**: es la única medida con efecto dentro de un régimen. En 2019–2026 un desvío estándar más de deuda sube el
  riesgo país en 8,3 pb al día siguiente (p NW = 0,028). Es la versión más cercana al $\varphi$ del modelo, que es
  una prima de riesgo soberano.
- **Pases a 1 día**: la agrupada es significativa (0,059, p MCO = 0,002, p NW = 0,022) y las partes no
  (p NW = 0,68 y 0,37). Es el mismo patrón espurio "entre regímenes" de la BADLAR.

**Corrección en el paper.** La tabla de φ del apéndice resumía la fila de pases como "todas n.s. (p ≥ 0,054)", un número que
venía de la especificación con brecha CCL (hallazgos de H1). Con la brecha del dólar informal, la agrupada sí es
significativa (p NW = 0,022) y las sub-muestras no. El 10-dic-2026 la fila se reemplazó por esos dos resultados, con
una nota que explica que el efecto agrupado es la diferencia de nivel entre regímenes. El mensaje del paper no
cambia: dentro de cada régimen no hay efecto.
"""

H1_HORIZONTE = r"""
**Análisis.** La proyección local del EMBI sobre el *nivel* de la deuda crece con el horizonte: 8 pb en h = 1,
42 pb en h = 5, 81 pb en h = 10 y 154 pb en h = 20, todos significativos. Pero ese crecimiento lineal es el que
produce cualquier par de series con tendencia común: si la deuda y el EMBI suben juntas durante el segundo cepo, la
proyección acumula esa tendencia horizonte a horizonte.

La prueba es la variable en *diferencias*: con la variación de la deuda como shock, ningún horizonte es
significativo al 5 % (el mayor es 10,3 pb en h = 10, p = 0,055) y los coeficientes no muestran patrón. Un $\varphi$
genuino tendría que aparecer también ante el cambio de la deuda. Conclusión del eslabón 1: el efecto de la deuda
sobre el riesgo país en el segundo cepo es frágil y compatible con tendencias comunes; $\varphi$ no está
identificado.
"""

H1_TASA_REAL = r"""
**Análisis.** Pasar de la tasa nominal a la real no rescata a $\varphi$: lo debilita. En el segundo cepo la BADLAR
nominal correlaciona 0,95 con la inflación esperada del REM, y el stock real de deuda, 0,59. La inflación esperada es
una variable omitida, pero sesga **a favor** de encontrar $\varphi>0$, no en contra. Al controlarla, el coeficiente de
la deuda en nivel en 2019–2026 pasa de 0,22 a −0,83, y con la tasa real *ex ante* es −2,37 (p = 0,066): más deuda,
tasa real algo *más baja*. Antes de 2019 la tasa real responde positivamente al nivel (0,22, p = 0,045) pero
negativamente a la variación (−0,85, p = 0,014): signos que se contradicen y no forman un patrón.

El único resultado nuevo está en negrita. En frecuencia mensual, y a diferencia de la diaria, la *variación* de la
deuda en el segundo cepo sí anticipa una BADLAR nominal más alta (1,14, p = 0,012, aun controlando por inflación). Pero
con la tasa real ese efecto desaparece (0,32, p = 0,52). La Tabla 3.7 muestra que no depende del deflactor de la deuda:
con el cociente deuda/base monetaria, que no usa ninguno, el patrón nominal se repite (2,17, p < 0,001). Con la tasa
real aparece un efecto marginal (0,84, p = 0,080; 1,16, p = 0,045 antes del desarme), pero la descomposición muestra que
no viene de la deuda: con las variaciones de la deuda nominal y de la base en la misma regresión, la deuda no aporta
nada (p = 0,80 y 0,82) y el efecto, débil, es de la base (más emisión, tasa real algo más baja). Mi lectura: cuando sube
la inflación, el BCRA absorbe más pesos y sube la tasa nominal a la vez, sin subir el costo real del dinero.

Conclusión: el desajuste nominal/real existía, pero corregirlo refuerza la conclusión del eslabón 1. Con la tasa que
pide el modelo, la deuda remunerada no eleva el costo real del financiamiento en ninguna muestra ni definición del shock.
"""

H1_TABLA = r"""
**Análisis.** Esta tabla reconstruye la tabla de φ del apéndice del paper desde cero, con el panel actual, y
coincide celda por celda con la versión corregida el 10-dic-2026, incluidas las tres filas de la tasa real (sección 3.7). Antes de esa corrección había tres diferencias: el
p mensual del segundo cepo (0,12 en el paper), el p con brecha CCL (0,40, de una muestra más larga) y la fila de
pases ("todas n.s."). Ninguna cambiaba la conclusión del paper: el efecto de la deuda sobre la tasa aparece solo entre regímenes
o en nivel, y desaparece dentro de cada régimen, en diferencias o al controlar por la presión cambiaria.
"""

H2_TABLA1 = r"""
**Análisis.** Esta es la Tabla 1 del paper y la respuesta al canal de precios. Con la FBKF deflactada por su propio
deflactor (panel A, la medida correcta de inversión real), un desvío estándar más de tasa real ex ante (unos 8 pp)
baja la inversión del trimestre siguiente 4,6 % de su media en la agrupada, 6,0 % en 2006–2019 y 6,5 % en el
segundo cepo, siempre al 1 %. Los intervalos no incluyen el cero y el efecto es parecido en los dos regímenes: el
canal de precios funciona.

El stock de deuda, en cambio, no tiene efecto en la agrupada (−0,7) ni antes de 2019 (0,2); en el segundo cepo es
**positivo** (5,6 %, p < 0,05), el signo contrario al desplazamiento. No hay canal de cantidad en la inversión.

El panel B muestra por qué importa el deflactor: con el IPC (la versión inicial del análisis) el stock parecía
aumentar la inversión en todas las muestras (7,0 %, 4,4 %, 8,1 %). Ese resultado era un artefacto: el IPC no mide el
precio de la inversión, y en Argentina los dos precios divergen mucho (Tabla 4.5). La fila C agrega la evidencia
dinámica: con la *variación* de la tasa como shock, 8 de 9 horizontes son negativos y significativos en 2006–2019.
"""

H2_CONFUSORES = r"""
**Análisis.** Con la FBKF deflactada por IPC y cinco controles adicionales (crédito, crédito rezagado, tendencia,
EMBI, VIX y Fed), la tasa real tiene efecto negativo y significativo al 5 % en **16 de 18** combinaciones. Las dos
excepciones están en 2006–2019: con EMBI (−0,9) y con VIX + Fed (−2,1, solo al 10 %). En el segundo cepo el efecto
es estable entre −8,1 % y −9,1 %. El canal de precios no depende de un control en particular.

El stock (v1) es positivo en las 18 combinaciones; como muestra la Tabla 4.1, ese signo positivo es del deflactor y
desaparece con la FBKF bien medida.
"""

H2_ROBUSTEZ = r"""
**Análisis.** La deuda y la tasa real casi no están correlacionadas en el trimestre (−0,24), así que no compiten
por la misma variación. Al ponerlas juntas (Tabla 4.3), en la agrupada y en el segundo cepo las dos conservan su
signo y significatividad; en 2006–2019 la tasa pierde significatividad con la deuda en la regresión (0,12,
p = 0,70), un resultado de la versión IPC que no se repite con el deflactor de la FBKF.

La Tabla 4.4 descarta que el efecto de la tasa venga de la pandemia o de valores extremos: sin 2020 sigue negativo
(−1,10 agrupada, −2,31 en el segundo cepo) y la regresión robusta de Huber da −1,60, casi igual al −1,63 de MCO.
"""

H2_DEFLACTORES = r"""
**Análisis.** Las tres versiones de la FBKF deflactadas por índices de precios al consumidor (IPC empalmado, IPC
oficial, CER) son prácticamente la misma serie (correlación 0,99), pero se parecen muy poco a la FBKF deflactada por
INDEC (0,15 a 0,23; el paper dice "apenas 0,2"). La razón es que el precio relativo de la inversión (mucho componente
importado y de construcción) se mueve con el tipo de cambio real, no con el IPC.

En la Tabla 4.6, la tasa real es negativa y significativa con los cuatro deflactores: el canal de precios es robusto
a la medición. El stock cambia de signo según el deflactor: positivo con los tres IPC, nulo o positivo solo en el
segundo cepo con INDEC. Por eso el paper apoya el resultado de cantidad en la medida INDEC y en el panel de bancos.

El bloque B usa el crédito privado como dependiente. La tasa lo reduce antes de 2019 (−4,2 %) y no después; el stock
tiene signo positivo antes de 2019 y negativo en 2019–2026 (−6,6 %). Ese −6,6 % es el que la sección 4.8 muestra que
viene del desarme de 2024, no del período de acumulación.
"""

H2_FIGCOEF = r"""
**Análisis.** La figura resume las Tablas 4.1 y 4.6 en una sola vista. Los puntos de la tasa real quedan todos a la
izquierda del cero y sus barras no lo cruzan: el efecto es negativo con cualquier deflactor y en cualquier muestra.
Los puntos del stock cambian de lado según el deflactor: a la derecha con los IPC, sobre el cero con INDEC (salvo el
segundo cepo). Visualmente, la cantidad es un resultado de medición; el precio no.
"""

H2_LP = r"""
**Análisis.** Las proyecciones locales con shocks en diferencias confirman la dinámica. Con la FBKF deflactada por
INDEC, la variación de la tasa real tiene efecto negativo en 8 de los 9 horizontes en 2006–2019, entre −2,3 % y
−8,8 % de la media; es el resultado que cita el paper ("8 de los 9 horizontes"). En la agrupada y en el segundo cepo
no hay horizontes significativos con esa medida: el segundo cepo tiene solo 22 trimestres y la variación de la tasa
es muy ruidosa.

El stock en diferencias es positivo en los primeros horizontes antes de 2019 (con ambos deflactores) y negativo en
2019–2024 con INDEC (h = 5, 6): de nuevo, ningún patrón estable de desplazamiento. Sobre el crédito, la variación
de la deuda es negativa en todos los horizontes en el segundo cepo (significativa hasta h = 7), lo que lleva a la pregunta de la sección 4.8.
"""

H2_DESARME = r"""
**Análisis.** El efecto negativo de la variación de la deuda sobre el crédito en el segundo cepo (−4,1 % en h = 0,
hasta −17,7 % en h = 4) desaparece si la muestra termina en 2023-T4, antes del desarme: los coeficientes quedan
entre −2,5 % y +0,9 %, con signos mezclados y solo uno significativo al 5 % (h = 5). Todo el efecto viene de los trimestres de
2024 a 2026, cuando la deuda del BCRA cayó a cero y el crédito real casi se duplicó.

Esto no prueba que el desarme *causara* el crecimiento del crédito: en esos mismos trimestres bajó la inflación,
se recuperó la actividad y cambió el régimen cambiario. Para separar el desarme de esos factores hacen falta los
diseños de las secciones 5 (contrafactual agregado) y 6 (bancos más y menos expuestos).
"""

H9A_ITS = r"""
**Análisis.** La serie interrumpida tiene dos quiebres: diciembre de 2023 (cambio de gobierno y paso de LELIQ a
pases) y julio de 2024 (fin de los pases y traspaso de la deuda al Tesoro). En diciembre de 2023 el nivel del
crédito cae entre 14 y 23 puntos log en las especificaciones sin rezago: es la licuación por la devaluación y el salto
inflacionario. En julio de 2024 el nivel sube 36,5 puntos sin controles y 31,5 con inflación y actividad (p = 0,021);
el paper redondea a 32.

La especificación (4), con rezago de la dependiente, absorbe el salto (−1,4, n.s.): con una serie tan persistente el
rezago captura casi todo el cambio de nivel y el salto se reparte en meses siguientes. Los DW de 0,63–0,66 en
(1)–(3) indican autocorrelación positiva fuerte, por eso los errores son de Newey-West. Con el deflactor sin corregir
estaban en 1,25–1,28: el error de medición metía ruido de un mes a otro y disimulaba la persistencia.
"""

H9A_TOTAL = r"""
**Análisis.** Combinando salto y cambio de pendiente, el efecto total de la especificación (3) no es significativo
al 5 % hasta julio de 2024 (−13,7 en dic-23, −15,1 en jun-24 y +16,2 en jul-24, p = 0,12) y después es positivo y
creciente: 32 puntos a fin de 2024, 50 a mediados de 2025 y 84 en mayo de 2026, todos significativos. El patrón coincide con el momento del
desarme y no con el del cambio de gobierno, lo que es consistente con un efecto del fin de la deuda remunerada,
aunque no lo separa de la desinflación que ocurrió en esos mismos meses.
"""

H9A_FIG = r"""
**Análisis.** Solo uno de los dos contrafactuales pasa el placebo. Sin tendencia, ninguno de los seis meses previos sale
de la banda (desvío medio de 2,0 puntos). **Con tendencia, salen tres de seis** (junio, julio y octubre de 2023; desvío
medio de 3,7). Con el deflactor sin corregir pasaban los dos: el ruido de medición ensanchaba la banda. Después del
desarme, el crédito observado queda por encima de los dos: 35,2 puntos en mayo de 2026 sin tendencia y 105,1 con la
tendencia de 2022–2023. El rango del paper ("entre 35 y 105") es este, y el extremo alto viene del que falla el placebo.

La amplitud del rango es la principal limitación: el resultado depende mucho de qué se suponga para el crédito sin
desarme. El contrafactual sin tendencia es significativo recién desde febrero de 2025; el con tendencia, desde julio
de 2024. A nivel agregado el desarme coincide con la recuperación del crédito; el panel de bancos es el que prueba
si hay un canal de cantidad.
"""

H9B_ESCALA = r"""
**Análisis.** La suma de los balances individuales reproduce la serie agregada del BCRA para las LELIQ y NOTALIQ
(6,71 contra 6,83 billones en noviembre de 2023; el paper usa 6,7 y 6,8). Los pases difieren más (8,8 contra 14,7
en noviembre de 2023) porque la serie del BCRA incluye contrapartes que no son bancos (fondos comunes de dinero,
sobre todo). Los préstamos de los bancos son algo mayores que los del BCRA porque incluyen moneda extranjera. La
escala del panel es la correcta: lo que miden los bancos es la deuda del BCRA que tenían en su activo.
"""

H9B_COMPOSICION = r"""
**Análisis.** La composición del activo muestra el mecanismo del desarme. En noviembre de 2023 la deuda del BCRA
era 22,2 % del activo y la deuda pública total 32,4 %. Entre diciembre de 2023 y julio de 2024 la deuda del BCRA se
reemplazó por títulos del Tesoro (LEFI y otros títulos en pesos), y la deuda pública total *subió* hasta 42,6 % en
marzo de 2024: el desarme no liberó balance en su primera fase, solo cambió de deudor.

Recién desde mediados de 2024 la deuda pública total empezó a bajar (34 % en ago-24, 26 % en jun-25, 25,7 % en
ago-26) y el crédito privado subió de 28 % a 45 % del activo. El paper cita estos números en §5.3. Que la deuda
del Tesoro reemplazara a la del BCRA es la razón por la que la DiD de la sección 6 mira la deuda pública total y no
solo la del BCRA.
"""

H9B_MUESTRA = r"""
**Análisis.** De 81 entidades quedan 61: se pierden las que no tienen balance en noviembre de 2023, cuatro con
balances atrasados, las que no tienen la serie completa desde enero de 2022 y las que casi no prestan (menos de 5 %
del activo en crédito). La exposición —deuda del BCRA sobre activo en noviembre de 2023— tiene media 22 %, desvío
16,8 pp y va de 0 a 65,4 %: hay mucha variación entre bancos, que es lo que el diseño necesita. Los más expuestos son
bancos chicos o provinciales con poco crédito (Dino, Santiago del Estero, Hipotecario, Neuquén), lo que obliga a
controlar por características previas y a ponderar por tamaño.
"""

H9B_ES = r"""
**Análisis.** Si los bancos más expuestos hubieran aumentado más el crédito al liberarse su balance, los
coeficientes después de noviembre de 2023 serían positivos. No lo son: sin controles los promedios por tramo están
entre −1,5 y 1,1 puntos y con controles entre −3,8 y −1,5, con rangos que cruzan el cero. Los coeficientes previos
(−1,3 y −2,3 en promedio) son de magnitud parecida, así que no hay quiebre visible en noviembre de 2023 ni en julio
de 2024. En la figura, las dos líneas se mantienen alrededor de cero y dentro de sus bandas.
"""

H9B_ROBUSTEZ = r"""
**Análisis.** El resultado nulo sobre el crédito total no depende de cómo se mide la exposición (sobre depósitos),
de los bancos públicos ni de los cinco más grandes: todas las variantes quedan entre −4,4 y −1,0 puntos.

Las variables de la segunda parte muestran por qué. Los bancos más expuestos aumentaron su cartera de títulos del
Tesoro (+95 a +119 puntos log por desvío): reemplazaron la deuda del BCRA por deuda del Tesoro. Y **perdieron
depósitos** (−17 a −53 puntos log): el fondeo se fue a los bancos menos expuestos. Dentro del crédito, el de empresas
cae en los más expuestos y el de familias sube, pero los dos tienen mucha dispersión.
"""

H9B_DID = r"""
**Análisis.** Esta es la Tabla 2 del paper y la respuesta al canal de cantidad. Un banco con un desvío más de
exposición (16,8 puntos de su activo) perdió 11 puntos de deuda del BCRA en su activo desde julio de 2024 —el
desarme pegó donde tenía que pegar— y entre 7,5 y 9,9 puntos de deuda pública total. Pero **su crédito no subió**:
−0,2, −1,8 y −1,7 pp, ninguno significativo. El intervalo del tramo jul-24 a jun-25 (−5,2 a 1,6 pp) descarta, con
95 % de confianza, que más del 21 % del balance liberado (7,5 pp) se haya ido a crédito; el paper lo redondea a "una
quinta parte".

Los depósitos ayudan a entender el resultado: los bancos más expuestos perdieron 11,7 pp de depósitos en el último
tramo. El balance que liberó el desarme se fue con los depósitos, no al crédito. Sin ponderar (Tabla 6.9) el
resultado es el mismo: crédito nulo (0,1 a 2,6), deuda pública y depósitos negativos.
"""

H9B_FONDEO = r"""
**Análisis.** El panel A descompone la pérdida de depósitos: se concentra en los depósitos a la vista en pesos
(−4,5 pp en el último tramo) y del sector público y financiero (−2,6 pp); los plazos fijos casi no cambian. La tasa
pasiva implícita de los más expuestos sube levemente respecto de la mediana (2,7 pp de TNA, solo al 10 %): pagaron
algo más por fondearse, sin evitar la salida.

El panel B mide la exposición antes del tratamiento. Con la exposición promedio de 2022, el crédito del último tramo
es −11,8 pp (p = 0,003), un resultado negativo que el paper discute: esa exposición está correlacionada solo 0,67 con
la de noviembre de 2023 y captura bancos que ya venían achicando su crédito. Al restringir a bancos privados el
efecto desaparece (0,6 a 1,4 pp, salvo −11,7 al 10 % con 2022). Con ninguna medida aparece el efecto positivo que
predice el desplazamiento.
"""

H9B_REASIGNACION = r"""
**Análisis.** Los cocientes de fondeo (Tabla 6.11) no cambian: crédito sobre depósitos y sobre depósitos más
patrimonio tienen coeficientes chicos y no significativos. Los bancos más expuestos prestaron la misma proporción de
sus depósitos que los demás; lo que bajó fue el tamaño de su fondeo (−14,7 puntos log de depósitos reales en el
último tramo, n.s.).

Por terciles (Tabla 6.12), el tercil más expuesto perdió 7,8 pp de participación en los depósitos del sistema (de
26,6 % a 18,7 %) y 3,7 pp en el crédito. La regresión de corte transversal (Tabla 6.13) cierra el argumento: cada
punto de depósitos que gana un banco se traduce en 0,49 puntos de crédito (p < 0,001, R² = 0,45), y la exposición
no agrega nada una vez que se controla por los depósitos (−0,15, p = 0,95). Sin ponderar la relación se debilita
(0,18, n.s.): la dominan los bancos grandes. El crédito siguió al fondeo; el desarme reasignó el fondeo entre bancos
sin que la exposición tuviera un efecto propio.
"""

CONCILIACION = r"""
**Análisis.** Todas las cifras que el paper cita se reproducen con el panel versionado: coinciden al decimal que
informa el paper, coinciden al redondeo del texto (≈) o son afirmaciones cualitativas que el cálculo confirma.

La primera versión de esta conciliación (10-dic-2026) encontró **tres cifras que diferían** y una celda imprecisa, y
el paper se corrigió ese mismo día:

1. §1, **"apenas un tercio de su máximo de 2018"**: el crédito real de 2023-T4 es el 44 % del máximo. Ahora dice
   "menos de la mitad (44 %)".
2. Tabla de φ del apéndice, **p mensual del segundo cepo**: decía 0,12 (de una corrida anterior); ahora 0,13.
3. §5.1 y tabla de φ del apéndice, **p con brecha CCL**: decía 0,40, estimado con 1.428 días cuando el panel tenía datos del
   CCL en 2025; con el panel versionado son 1.108 días y p = 0,19. La correlación deuda–brecha pasa de 0,79 a 0,80.
   La conclusión (no significativo, cambia de signo) es la misma, y la nota de la tabla aclara la muestra.
4. Tabla de φ del apéndice, **fila de pases**: decía "todas n.s. (p ≥ 0,054)", pero con la brecha del dólar informal la
   agrupada es significativa (p NW = 0,022). Ahora informa la agrupada y las sub-muestras por separado.

El **22-dic-2026** hubo una segunda ronda, a partir de los comentarios del profesor. Se corrigió el deflactor de los stocks
reales mensuales y trimestrales (`armonizar_datos.py` usaba el IPC del mes anterior cuando el último día hábil no era fin de
mes: 94 de 270 meses del crédito). Cambian §1 (44 % → 42 %), §5.3 (30 → 32 puntos, p de 0,048 a 0,021; "38 a 119" → "35 a
105"), la tabla de series interrumpidas y las filas con crédito de las tablas de robustez. No cambian la FBKF, el diseño por
banco ni los pasivos remunerados. Además, §5.4 informa ahora qué pasa al consolidar las fusiones.

Ninguna corrección cambia las conclusiones del paper, pero una sí cambia una prueba: el contrafactual con tendencia deja de
pasar su placebo.
"""

CSV = r"""
**Análisis.** Además de contrastar cifras sueltas, se compararon celda a celda los resultados de este notebook con
los CSV de `empirico/` de los que salen las tablas del paper: 526 celdas en seis tablas (deflactores, proyecciones
locales, crédito, series interrumpidas, estudio de eventos y DiD). La máxima diferencia es de $10^{-15}$, error de
redondeo de punto flotante: el notebook reproduce exactamente los cálculos del paper a partir de los paneles
versionados.

Los análisis que el paper sumó a su apéndice después (tasa activa, descomposición del crédito, placebo de fecha,
permutación y *wild bootstrap*) también coinciden, igual que el único que el paper todavía no cita (fila con
asterisco: depósitos a la vista por tipo), con diferencias de $10^{-15}$ o menos. Los $p$-valores de permutación y del *wild bootstrap* son idénticos porque las dos
versiones usan la misma semilla y sacan los números aleatorios en el mismo orden.
"""


H2_TASA_ACTIVA = r"""
**Análisis.** Las dos tasas activas se mueven casi igual que la BADLAR: la correlación trimestral es de 0,93 con
cada una y de 0,95 entre ellas. Lo que cambia es el nivel: la tasa real ex ante media es 2,4 % anual con la BADLAR,
6,6 % con documentos y 14,2 % con adelantos (el margen del banco más, en adelantos, una prima por plazo corto y
riesgo). Como la regresión estandariza el regresor, el nivel no importa; importa el movimiento conjunto.

El efecto sobre la FBKF en cantidades se mantiene. En la especificación base, un desvío más de tasa reduce la FBKF
entre 3,6 % y 5,7 % de su media con documentos y entre 4,3 % y 6,3 % con adelantos, contra 4,6 % a 6,5 % con la
BADLAR, siempre con $p<0{,}01$. En las ocho especificaciones por combinación, el efecto es negativo y significativo
al 5 % en **71 de 72** regresiones. La única excepción es documentos, sin 2020, en 2019–2024 (−2,3 %, p = 0,14), una
muestra de 18 trimestres. La prueba más exigente, las proyecciones locales con la tasa en diferencias, da el
mismo patrón que con la BADLAR: un efecto negativo en $h=0,\dots,6$ antes de 2019 y nada robusto en la muestra
agrupada ni en el segundo cepo. Los "+ en h = 8" de 2019–2024 son un solo horizonte, con 14 trimestres.

**Implicancia.** El canal de precio no depende de usar una tasa pasiva administrada: aparece igual con la tasa que
paga quien invierte. El paper lo incorpora en una tabla del apéndice ("H2 con la tasa que pagan las empresas") y en
el texto de robustez: "negativo y significativo al 5 % en 47 de 48 combinaciones" (las dos tasas activas; con la
BADLAR son 24 de 24). Esas cifras, la excepción y los seis efectos base están en la conciliación de la sección 7.1.
"""

H9A_DESCOMP = r"""
**Análisis.** La identidad separa dos etapas. Entre noviembre de 2023 y el piso de febrero de 2024, el crédito real
cae 24,8 puntos log y casi todo es **intermediación** (−22,4): con la devaluación y el salto inflacionario, el crédito
se licúa más rápido que los depósitos, y el cociente crédito/depósitos baja de 44,7 % a 35,7 %. Desde el piso hasta
agosto de 2026 el crédito sube 92,1 puntos: 25,0 por **remonetización** (los depósitos reales crecen) y 67,1 por
**intermediación** (el cociente casi se duplica, a 69,8 %). Solo alrededor de un cuarto de la recuperación es
remonetización.

La Tabla 5.5 muestra que la remonetización no vino de la vista en pesos, que cayó 1,8 billones de pesos de
noviembre de 2023 en todo el período. Vino de los depósitos en moneda extranjera (+9,6) y, desde el piso, de los
plazos fijos en pesos (+6,2, después de perder 3,2 en el primer trimestre).

**En el paper.** El paper incorpora este resultado en una figura del apéndice (cuya nota cita 92 = 25 + 67 y el
cociente de 36 % a 70 %) y reformula la conclusión: la recuperación del crédito fue común a todo el sistema y vino
sobre todo de prestar más por peso depositado, no de más depósitos. La desinflación explica la remonetización, pero
la mayor parte de la suba es intermediación, que es justamente el margen por el que podría haber operado el balance
liberado. La identidad no dice por qué subió la intermediación: puede ser demanda de crédito (desinflación,
expectativas) o un efecto del desarme común a todo el sistema. Lo que sí dice el diseño por banco (sección 6) es que
no subió **más** en los bancos liberados. Por eso este término es una cota superior del canal de cantidad a nivel
agregado, no una estimación. Las cinco cifras de la nota del paper están en la conciliación de la sección 7.1.
"""

H9B_INFERENCIA = r"""
**Análisis.** El atajo de Frisch-Waugh-Lovell reproduce exactamente la Tabla 6.8 (coeficientes y errores
agrupados), así que las miles de reestimaciones de permutación y bootstrap son las del mismo modelo.

**Placebo de fecha.** Ninguna de las 52 regresiones placebo (13 fechas falsas por 4 dependientes) es significativa
al 5 %; por puro azar se esperarían 2 o 3. El crédito placebo es chico y positivo (0,5 a 0,9 pp del activo; el
signo contrario al que tendría un *crowding in* adelantado). La deuda pública total es la única con coeficientes de
cierto tamaño (2,5 a 4,5 pp, p mínimo 0,105): los bancos que en noviembre de 2023 estaban más expuestos ya venían
acumulando algo más de deuda pública, que es lo que mide la exposición.

**Permutación y wild bootstrap.** Ninguna celda de la Tabla 2 cambia de lado del 5 %. El *wild bootstrap*
restringido da $p$-valores casi iguales a los agrupados (diferencia máxima 0,03). La permutación difiere más en
algunas celdas (depósitos del primer tramo: 0,46 contra 0,72), pero en ambas direcciones y sin cambiar ninguna
conclusión. Los tres resultados del paper sobreviven:

- la **primera etapa** (la deuda pública total cae 7,5 y 9,9 pp; p de permutación 0,005 y 0,001);
- la **pérdida de depósitos** en el último tramo (−11,7 pp; p de 0,025 a 0,032);
- la **ausencia de efecto sobre el crédito** en puntos del activo (p ≥ 0,27 con los tres métodos).

El crédito en logaritmos del segundo tramo queda cerca del 5 % con la permutación (p = 0,051), con signo
**negativo**: si algo, los bancos liberados prestaron menos, no más.

**Implicancia.** Con 61 bancos y ponderación por activo, los errores agrupados no están subestimando la
incertidumbre: la conclusión de la Tabla 2 no es un artefacto de la inferencia. El paper lo incorpora en una tabla
del apéndice ("inferencia con pocos bancos"), cuya nota dice además que ningún coeficiente placebo es significativo
al 10 % (el $p$ mínimo es 0,105). La sección 7.1 concilia las 48 celdas de esa tabla, leídas del `.tex` que usa el
paper.
"""

H9B_VISTA = r"""
**Análisis.** El detalle cubre entre 57 y 60 de los 61 bancos en cada uno de los cinco meses y suma exactamente lo
mismo que el panel (cociente 1,0000 en vista y en plazo fijo privado), así que es el mismo dato abierto en más
partes. Antes del desarme, la vista privada de todos los terciles era mayoritariamente **cuenta corriente** (52 % a
68 %). El tercil más expuesto tiene una porción grande de **cuenta sueldo y previsional** (30 %), típica de los
bancos públicos que pagan sueldos y jubilaciones.

Entre noviembre de 2023 y agosto de 2026, un banco con un desvío más de exposición pierde 4,1 pp del activo en
vista privada, y **3,7 de esos 4,1 son cuentas corrientes**, sobre todo de empresas. La caja de ahorros (−0,4) y la
cuenta sueldo (≈ 0) casi no cambian, y el plazo fijo privado tampoco (+0,1). El placebo de noviembre de 2022 a
noviembre de 2023 da coeficientes chicos y no significativos en todas las filas.

**Cautela.** Con cinco meses y diferencias largas entre unos 57 bancos, ningún coeficiente es significativo por sí
solo (cuentas corrientes: p = 0,19). La tabla vale por la **composición**, no por la significatividad: la pérdida de
fondeo que la sección 6.7 encuentra con la serie mensual completa se concentra en las cuentas operativas de
empresas, no en los ahorristas ni en los plazos fijos. Esto refuerza que los bancos expuestos no fondeaban las LELIQ
con plazos fijos remunerados que se fueron con el desarme. Es más compatible con que las empresas movieran sus
cuentas operativas a otros bancos (en la línea de la sección 6.8). Este análisis es posterior al paper y el paper
no lo cita.
"""

CONCLUSION_FINAL = r"""
**Qué obtuvimos.** El trabajo responde la pregunta en tres pasos:

1. **El mecanismo teórico (deuda → tasa, $\phi$) no se puede identificar.** El efecto agrupado es una diferencia
   de nivel entre regímenes cambiarios. Dentro de cada régimen, en diferencias o controlando por la brecha cambiaria,
   desaparece (sección 3).
2. **El canal de precio sí aparece.** Un desvío más de tasa real reduce la FBKF en cantidades entre 4,6 % y 6,5 % de
   su media. Es robusto a confusores, deflactores, regresión robusta y a usar tasas activas (sección 4).
3. **El desarme de 2023–2024 es el experimento.** En la serie agregada, el crédito real cambia de trayectoria justo
   cuando terminan los pases (julio de 2024) y queda muy por encima de lo que predice su dinámica previa (sección 5).
   Banco por banco, los bancos a los que el desarme les liberó más balance **no prestaron más** que el resto:
   perdieron depósitos, y el crédito siguió al fondeo (sección 6). Esto sobrevive a placebos, permutaciones y
   *wild bootstrap*.

**Por qué los resultados son coherentes con un *crowding in*.** La recuperación del crédito empieza con el fin de la
deuda remunerada y no con el cambio de gobierno. Es grande (de 35 a 105 puntos log por encima de los
contrafactuales) y persistente. La mayor parte vino de prestar más por peso depositado: el cociente
crédito/depósitos casi se duplicó, que es exactamente el margen por el que un balance liberado de LELIQ y pases
tendría que convertirse en crédito. Además, el diseño por banco mide efectos **relativos**. Si el desarme liberó
fondos que se movieron entre bancos (los depósitos que perdieron los expuestos aparecieron en otros, que prestaron
más), un efecto común a todo el sistema quedaría invisible en el DiD. El diseño descarta el canal de balance de cada
banco, pero no un *crowding in* a nivel sistema.

**Por qué no alcanza para probarlo.** En los mismos meses pasaron otras cosas que explican buena parte de la misma
suba:

- **La desinflación.** La inflación mensual bajó de 25,5 % en diciembre de 2023 a un promedio de 2,4 % en los
  últimos doce meses. Con la desinflación, el crédito deja de licuarse y vuelve la demanda de crédito en pesos.
- **La remonetización.** Desde el piso de febrero de 2024, un cuarto de la suba del crédito (25 de 92 puntos log)
  es simplemente que hay más depósitos reales, sobre todo en moneda extranjera y plazo fijo. Eso no tiene nada que
  ver con el balance liberado.
- **La licuación previa.** Parte de la suba de la intermediación es recuperar lo que se licuó entre noviembre de
  2023 y febrero de 2024: el cociente crédito/depósitos bajó de 44,7 % a 35,7 % y recién después subió a 69,8 %.
  Medido desde noviembre de 2023, la intermediación explica 45 de los 67 puntos, no 67 de 92.
- **El costo del crédito subió.** La tasa real ex ante pasó de −3,9 % anual (promedio enero de 2022 a noviembre de
  2023) a 10,7 % (promedio desde julio de 2024). Si el canal de precio estimado en la sección 4 opera, esto empuja
  la inversión **hacia abajo**. Un *crowding in* vía tasas no explica la recuperación.

La serie agregada es una sola historia con todos estos cambios superpuestos. El tamaño del efecto depende casi por
completo de qué se suponga que habría pasado sin desarme (35 o 105 puntos). El único diseño que separa el desarme de
lo demás, la comparación entre bancos, no encuentra el efecto de cantidad que predice el desplazamiento.

**Dónde estamos.** La respuesta defendible hoy es la del paper: **canal de precio sí, canal de cantidad no a nivel
de banco, $\phi$ no identificado**. La recuperación del crédito de 2024–2026 es compatible con un *crowding in* a nivel
sistema, pero es igual de compatible con la desinflación y la remonetización, y la evidencia disponible no permite
distinguirlos. Lo que sí se puede afirmar es que no ocurrió por el mecanismo más directo, que los bancos usaran el
balance liberado para prestar.

**Qué haría falta para probarlo.**

1. **Datos por deudor** (Central de Deudores del BCRA). Comparar a la misma empresa con dos bancos de distinta
   exposición, con efectos fijos de empresa, separa la oferta de la demanda de crédito (Khwaja y Mian, 2008).
2. **Un contrafactual de demanda.** Por ejemplo, otro país o sector que tuvo una desinflación sin un desarme
   equivalente, o el crédito en moneda extranjera, que no compitió con las LELIQ.
3. **Más tiempo y la inversión posterior a 2024.** La FBKF trimestral de la muestra termina en 2024. Con 2025–2026
   se podría ver si la inversión acompañó al crédito, que es lo que en definitiva importa para el modelo.
4. **Separar la remonetización por moneda.** Una buena parte del aumento real de los depósitos es en dólares, y
   habría que ver si ese fondeo se prestó en dólares o en pesos.
"""
