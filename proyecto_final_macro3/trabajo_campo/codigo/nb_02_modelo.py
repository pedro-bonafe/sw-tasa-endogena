# Sección 2: el modelo teórico
md(r"""
# 2. El modelo que motiva el trabajo

El punto de partida es la restricción presupuestaria consolidada de Sargent y Wallace (1981): el déficit primario se
financia con emisión o con deuda que paga interés. La extensión de la tesis agrega dos relaciones de comportamiento y
un parámetro de política.

**Prima de riesgo (eslabón 1).** La tasa aumenta con la deuda per cápita del período anterior:
$$r_t = \bar r + \phi\, b_{t-1}, \qquad \phi > 0 .$$

**Déficit endógeno (eslabón 2).** Una tasa más alta encarece el capital, deprime la inversión y la actividad y reduce
la recaudación:
$$d_t = \bar d + \gamma\, r_t, \qquad \gamma > 0 .$$

**Esterilización.** Una fracción $z$ del déficit se financia con deuda y el resto con emisión:
$$b_t = \frac{1+r_t}{1+n}\, b_{t-1} + z\, d_t .$$

**Ley de movimiento cuadrática.** Reemplazando $r_t$ y $d_t$:
$$b_t=\underbrace{\frac{\phi}{1+n}}_{A}\,b_{t-1}^{2}+\underbrace{\Big(\frac{1+\bar r}{1+n}+z\gamma\phi\Big)}_{B(z)}\,b_{t-1}+\underbrace{z\,(\bar d+\gamma\bar r)}_{C(z)} .$$

Con $\phi=\gamma=0$ y $z=1$ colapsa a la ley lineal de Sargent y Wallace. Con $k\equiv\frac{n-\bar r}{1+n}$, los estados
estacionarios son
$$b^*_{\min,\max}=\frac{(k-z\gamma\phi)\mp\sqrt{(k-z\gamma\phi)^2-4AC}}{2A}.$$
$b^*_{\min}$ es estable; $b^*_{\max}$ es el **techo de deuda sostenible**: por encima, la espiral deuda → tasa →
recesión → déficit → más deuda hace explotar la deuda. Como $B(z)$ y $C(z)$ crecen con $z$, **más esterilización baja
el techo** ($\partial b^*_{\max}/\partial z<0$): es la *trampa de la esterilización*. El equilibrio deja de existir
cuando $z$ supera
$$z_{\max}=\frac{(2k\gamma\phi+\Lambda)-\sqrt{(4k\gamma\phi+\Lambda)\,\Lambda}}{2(\gamma\phi)^2},\qquad
\Lambda\equiv\frac{4\phi(\bar d+\gamma\bar r)}{1+n}.$$

**Qué testea el trabajo empírico.** El eslabón 1 estima $\phi$ (¿la deuda sube la tasa?). El eslabón 2 estima el
primer paso de $\gamma$ (¿la tasa deprime la inversión?). El análisis del desarme agrega un canal que **no está en el
modelo**: el de cantidad, en el que la deuda desplaza crédito porque ocupa el activo de los bancos aunque la tasa no se
mueva.

El bloque siguiente ilustra la mecánica con **parámetros ilustrativos, no calibrados** (no salen de los datos): calcula
los estados estacionarios para tres valores de $z$, verifica numéricamente la fórmula de $z_{\max}$ y dibuja el
diagrama de fases.
""")

code(r"""
n, rbar, phi, gamma, dbar = 0.03, 0.01, 0.01, 0.30, 0.006     # ilustrativos
A_ = phi / (1 + n)
k = (n - rbar) / (1 + n)
B = lambda z: (1 + rbar) / (1 + n) + z * gamma * phi
C = lambda z: z * (dbar + gamma * rbar)

def estacionarios(z):
    disc = (k - z * gamma * phi) ** 2 - 4 * A_ * C(z)
    if disc < 0:
        return np.nan, np.nan
    return ((k - z * gamma * phi) - np.sqrt(disc)) / (2 * A_), ((k - z * gamma * phi) + np.sqrt(disc)) / (2 * A_)

Lam = 4 * phi * (dbar + gamma * rbar) / (1 + n)
gp = gamma * phi
z_max = ((2 * k * gp + Lam) - np.sqrt((4 * k * gp + Lam) * Lam)) / (2 * gp ** 2)
zs = np.linspace(0, 1, 2001)
techo = np.array([estacionarios(z)[1] for z in zs])
z_num = zs[np.isfinite(techo)].max()

filas = []
for z in [0.25, 0.50, 0.75]:
    bmin, bmax = estacionarios(z)
    dz = 1e-4
    deriv = (estacionarios(z + dz)[1] - estacionarios(z - dz)[1]) / (2 * dz)
    filas.append({"z": z, "A": A_, "B(z)": B(z), "C(z)": C(z), "b*min": bmin, "b*max": bmax, "∂b*max/∂z": deriv})
tab = pd.DataFrame(filas).set_index("z")
tab.index = [ar(z, 2) for z in tab.index]; tab.index.name = "z"
tabla_latex(tab, "Tabla 2.1. Estados estacionarios con parámetros ilustrativos", "t2_1_modelo",
            dec={"A": 4, "B(z)": 4, "C(z)": 4, "b*min": 3, "b*max": 3, "∂b*max/∂z": 3},
            nota=f"n = {ar(n, 2)}, r̄ = {ar(rbar, 2)}, φ = {ar(phi, 2)}, γ = {ar(gamma, 2)}, d̄ = {ar(dbar, 3)}. "
                 f"z_max por la fórmula: {ar(z_max, 3)}; por búsqueda numérica del discriminante: {ar(z_num, 3)}.")

fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2))
ax = axes[0]
b = np.linspace(0, 2.6, 300)
ax.plot(b, b, color=MUTED, lw=0.9, ls="--", label="45°")
for z, color in [(0.25, AZUL), (0.50, VERDE), (0.75, ROJO)]:
    ax.plot(b, A_ * b ** 2 + B(z) * b + C(z), color=color, lw=1.6, label=f"z = {ar(z, 2)}")
    bmin, bmax = estacionarios(z)
    ax.plot([bmin, bmax], [bmin, bmax], "o", color=color, ms=4)
ax.set_xlabel("$b_{t-1}$"); ax.set_ylabel("$b_t$"); ax.set_xlim(0, 2.6); ax.set_ylim(0, 2.6)
ax.set_title("(a) Ley de movimiento", loc="left", fontsize=9, color=INK); ax.legend(frameon=False, fontsize=7.5)
limpiar(ax)
ax = axes[1]
ax.plot(zs, techo, color=ROJO, lw=1.8)
ax.axvline(z_max, color=MUTED, lw=0.8, ls=":")
ax.text(z_max, ax.get_ylim()[1] * 0.95, " $z_{max}$", fontsize=8, color=MUTED, va="top")
ax.set_xlabel("$z$ (fracción esterilizada)"); ax.set_ylabel("$b^*_{max}$")
ax.set_title("(b) Techo de deuda y esterilización", loc="left", fontsize=9, color=INK)
limpiar(ax)
fig.suptitle("Figura 2.1. La trampa de la esterilización (parámetros ilustrativos)", x=0.01, ha="left", fontsize=9.5, color=INK)
fig.tight_layout(); guardar(fig, "fig2_1_modelo"); plt.show()
""")

md(r"""
**Cómo leer la tabla y la figura.** En el panel (a), cada parábola es la ley de movimiento para un valor de $z$. Donde
la parábola corta la recta de 45° hay un estado estacionario: el primer corte es $b^*_{\min}$ (estable: la parábola
está por encima de la recta a su izquierda y por debajo a su derecha) y el segundo es $b^*_{\max}$ (inestable). A la
derecha de $b^*_{\max}$, la parábola queda por encima de la recta y la deuda crece sin límite. El panel (b) muestra cómo
cae el techo $b^*_{\max}$ a medida que aumenta $z$, hasta desaparecer en $z_{\max}$, donde la parábola deja de tocar
la recta. En la tabla, la última columna es la derivada numérica del techo respecto de $z$.
""")
analisis("MODELO")
