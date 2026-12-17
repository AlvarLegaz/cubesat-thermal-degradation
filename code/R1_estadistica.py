"""R1 - Revisión: estadística de la tendencia de kappa (1KUNS-PF, E4_ajustes.csv).

  - bootstrap por bloques de calendario de 7, 14, 30, 45 y 60 días (y por meses naturales)
  - regresión con errores correlados en el tiempo (GLS, correlación exp(-|dt|/tau) + ruido
    independiente, tau y fracción por máxima verosimilitud): admite muestreo irregular
  - autocorrelación de los residuos frente a la separación temporal
  - límite de detección con potencia explícita: r_min = (z_{1-a/2} + z_{1-b}) SE
  - diferencia entre tasa lineal (kappa (1 + r t)) y pendiente de ln kappa
Salida: R1_resumen.txt
Uso: python -I R1_estadistica.py [fichero E4]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import minimize_scalar

AQUI = Path(__file__).resolve().parent
F = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI.parent / "_work" / "E4_ajustes.csv"
AÑO = 365.25 * 86400
E = pd.read_csv(F)
T0 = E.t0.min()
SEMILLA = 0   # mismo generador y semilla que E6_figuras_degradacion.py: los dos dan el mismo bootstrap por meses
lin = [f"fichero {F.name}"]


def ols(x, y):
    X = np.c_[np.ones(len(x)), x]
    return np.linalg.lstsq(X, y, rcond=None)[0]


def boot_bloques(x, y, grupos, B=2000):
    u, inv = np.unique(grupos, return_inverse=True)
    idx_g = [np.flatnonzero(inv == i) for i in range(len(u))]
    rng = np.random.default_rng(SEMILLA)   # generador nuevo en cada llamada: resultados reproducibles
    out = np.empty(B)
    for b in range(B):
        idx = np.concatenate([idx_g[i] for i in rng.integers(0, len(u), len(u))])
        out[b] = ols(x[idx], y[idx])[1]
    return out, len(u)


def gls(x, y, dias):
    """GLS con covarianza s2 [f exp(-|dt|/tau) + (1-f) I]; tau y f por verosimilitud perfilada."""
    D = np.abs(dias[:, None] - dias[None, :])
    X = np.c_[np.ones(len(x)), x]

    def nll(tau, f):
        R = f * np.exp(-D / tau) + (1 - f) * np.eye(len(x))
        L = np.linalg.cholesky(R)
        Xw = np.linalg.solve(L, X); yw = np.linalg.solve(L, y)
        bta = np.linalg.lstsq(Xw, yw, rcond=None)[0]
        r = yw - Xw @ bta
        s2 = r @ r / len(x)
        ld = 2 * np.log(np.diag(L)).sum()
        cov = s2 * np.linalg.inv(Xw.T @ Xw)
        return 0.5 * (len(x) * np.log(s2) + ld), bta, cov
    mejor = None
    for f in np.linspace(0.05, 0.95, 19):
        o = minimize_scalar(lambda lt: nll(np.exp(lt), f)[0], bounds=(np.log(0.5), np.log(200)), method="bounded")
        if mejor is None or o.fun < mejor[0]:
            mejor = (o.fun, np.exp(o.x), f)
    _, tau, f = mejor
    _, bta, cov = nll(tau, f)
    return bta[1], np.sqrt(cov[1, 1]), tau, f


def acf_dias(dias, r, bordes=(0, 1, 3, 7, 14, 30, 60, 120)):
    D = np.abs(dias[:, None] - dias[None, :]); P = np.outer(r, r) / r.var()
    iu = np.triu_indices(len(r), 1)
    d, p = D[iu], P[iu]
    return [(a, b, p[(d >= a) & (d < b)].mean(), int(((d >= a) & (d < b)).sum())) for a, b in zip(bordes[:-1], bordes[1:])]


Z = stats.norm.ppf
for m in E.modelo.unique():
    g = E[E.modelo == m].sort_values("t0")
    x = ((g.t0 - T0) / AÑO).values; dias = x * 365.25
    y = np.log(g.cociente.values)
    a, b = ols(x, y)
    r = y - a - b * x
    lin.append(f"\n== {m}: N {len(x)}, pendiente OLS {100*b:+.2f} %/año, CV {g.cociente.std()/g.cociente.mean():.3f}")
    fechas = pd.to_datetime(g.t0, unit="s")
    lin.append("  ventanas por mes: " + " ".join(f"{k}:{v}" for k, v in fechas.dt.to_period("M").value_counts().sort_index().items()))
    ses = {}
    for L in (7, 14, 30, 45, 60):
        bs, nb = boot_bloques(x, y, np.floor(dias / L).astype(int))
        ses[L] = bs.std()
        lin.append(f"  bootstrap bloques {L:2d} d ({nb:3d} bloques): SE {100*bs.std():.2f}  IC95 [{100*np.percentile(bs,2.5):+.2f}, {100*np.percentile(bs,97.5):+.2f}]")
    bs, nb = boot_bloques(x, y, fechas.dt.to_period("M").astype(str).values)
    lin.append(f"  bootstrap meses naturales ({nb} bloques): SE {100*bs.std():.2f}  IC95 [{100*np.percentile(bs,2.5):+.2f}, {100*np.percentile(bs,97.5):+.2f}]")
    se_ind = np.sqrt(r.var(ddof=2) / ((x - x.mean()) ** 2).sum())
    lin.append(f"  SE suponiendo ventanas independientes: {100*se_ind:.2f}")
    bg, seg, tau, f = gls(x, y, dias)
    lin.append(f"  GLS errores correlados: pendiente {100*bg:+.2f} SE {100*seg:.2f} IC95 [{100*(bg-1.96*seg):+.2f}, {100*(bg+1.96*seg):+.2f}]; tau {tau:.1f} d, fracción correlada {f:.2f}")
    lin.append("  autocorrelación residuos (días: media, pares): " + "; ".join(f"{a}-{b2}: {p:+.2f} ({n})" for a, b2, p, n in acf_dias(dias, r)))
    for nom in ("beta", "frac_sol", "h"):
        if nom not in g:
            continue
        v = np.abs(g[nom].values)
        lin.append(f"  Spearman residuo-{nom}: {stats.spearmanr(r, v)[0]:+.2f}")
    se = bs.std()
    lin.append("  r_min (alfa 5 %, bilateral) con SE meses {:.2f}: ".format(100 * se) +
               ", ".join(f"potencia {int(p*100)} % -> {100*(Z(0.975)+Z(p))*se:.2f}" for p in (0.8, 0.9, 0.95, 0.975)))
    lin.append(f"  r_min potencia 80 % con SE GLS: {100*(Z(0.975)+Z(0.8))*seg:.2f}")

# tasa lineal frente a pendiente de ln: kappa = k0 (1 + r t) con las fechas reales
g = E[E.modelo == E.modelo.unique()[-1]]
x = ((g.t0 - T0) / AÑO).values
lin.append("\n== tasa lineal r (kappa = k0 (1 + r t)) frente a pendiente de ln kappa con las fechas reales:")
for r in (0.005, 0.01, 0.02, 0.05):
    lin.append(f"  r {100*r:.1f} %/año -> pendiente ln {100*ols(x, np.log(1 + r*x))[1]:.3f} %/año")
# conversión a absortancia: Delta(alpha-eta) = r kappa eps (eps constante)
lin.append("\n== conversión del límite superior (2,2 %/año) a absortancia con eps = 0,82:")
for m in E.modelo.unique():
    k = E[E.modelo == m].cociente.median()
    lin.append(f"  {m}: kappa {k:.3f}, alfa-eta {k*0.82:.3f}, 2,2 %/año -> {0.022*k*0.82:.4f} /año")
(AQUI / ("R1_resumen" + F.stem.replace("E4_ajustes", "") + ".txt")).write_text("\n".join(lin) + "\n", encoding="utf-8")
print("\n".join(lin))
