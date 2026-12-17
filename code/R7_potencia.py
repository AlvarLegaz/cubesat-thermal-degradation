"""R7 - Revisión: sesgo, cobertura, falsos positivos y potencia con los datos sintéticos de R5.

Para cada realización y tasa: pendiente de ln kappa (MCO) e IC95 por bootstrap de bloques mensuales.
La tasa verdadera de referencia es la pendiente de ln(1 + r t) con las fechas reales (la degradación
se simula lineal en kappa). Resultados por tasa: sesgo, RMSE, sd, cobertura del IC, fracción de
realizaciones en que el IC excluye el cero (falsos positivos con r = 0; potencia con r > 0), y
el límite analítico (z_0,975 + z_0,8) SE con el SE medio, para compararlo con la curva simulada.
Uso: python -I R7_potencia.py [prefijo, por defecto R5_s]
Salida: R7_resumen{prefijo}.txt y _work/R5/R7_por_realizacion{prefijo}.csv
"""
import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

AQUI = Path(__file__).resolve().parent
DIR = AQUI.parent / "_work" / "R5"
PRE = sys.argv[1] if len(sys.argv) > 1 else "R5_s"
AÑO = 365.25 * 86400
B = 1000
filas = []
for f in sorted(glob.glob(str(DIR / f"{PRE}[0-9]*.csv"))):
    d = pd.read_csv(f)
    for r, g in d.groupby("tasa"):
        g = g.sort_values("t0")
        x = g["años"].values; y = np.log(g.cociente.values)
        X = np.c_[np.ones(len(x)), x]
        b = np.linalg.lstsq(X, y, rcond=None)[0][1]
        mes = pd.to_datetime(g.t0, unit="s").dt.to_period("M").astype(str).values
        u, inv = np.unique(mes, return_inverse=True)
        idx_g = [np.flatnonzero(inv == i) for i in range(len(u))]
        rng = np.random.default_rng(int(g["sem"].iloc[0]) * 7 + int(1000 * r))
        bs = np.empty(B)
        for i in range(B):
            idx = np.concatenate([idx_g[j] for j in rng.integers(0, len(u), len(u))])
            bs[i] = np.linalg.lstsq(X[idx], y[idx], rcond=None)[0][1]
        lo, hi = np.percentile(bs, [2.5, 97.5])
        verd = np.linalg.lstsq(X, np.log(1 + r * x), rcond=None)[0][1]
        filas.append(dict(sem=g["sem"].iloc[0], tasa=r, verd=verd, est=b, lo=lo, hi=hi, se=bs.std(),
                          cv=g.cociente.std() / g.cociente.mean(), rmse=g.rmse.median()))
D = pd.DataFrame(filas)
D.to_csv(DIR / f"R7_por_realizacion{PRE}.csv", index=False)
Z = stats.norm.ppf(0.975) + stats.norm.ppf(0.8)
lin = [f"{D["sem"].nunique()} realizaciones ({PRE})", "tasa | verdadera(ln) | media est | sesgo | sd | RMSE | SE boot medio | cobertura IC | IC excluye 0 | CV | RMSE térmico"]
for r, g in D.groupby("tasa"):
    e = g.est - g.verd
    cov = ((g.lo <= g.verd) & (g.verd <= g.hi)).mean()
    det = ((g.lo > 0) | (g.hi < 0)).mean()
    n = len(g)
    lin.append(f"{100*r:4.1f} | {100*g.verd.mean():.2f} | {100*g.est.mean():+.2f} | {100*e.mean():+.2f} | {100*g.est.std():.2f} | "
               f"{100*np.sqrt((e**2).mean()):.2f} | {100*g.se.mean():.2f} | {cov:.2f} | {det:.2f} (±{np.sqrt(det*(1-det)/n):.2f}) | {g.cv.mean():.3f} | {g.rmse.mean():.2f}")
se0 = D[D.tasa == 0].se.mean()
lin.append(f"límite analítico con potencia 80 %: {100*Z*se0:.2f} %/año (SE medio {100*se0:.2f}); "
           f"con la sd real de las estimaciones ({100*D[D.tasa == 0].est.std():.2f}): {100*Z*D[D.tasa == 0].est.std():.2f}")
txt = "\n".join(lin)
(AQUI / f"R7_resumen{PRE}.txt").write_text(txt + "\n", encoding="utf-8")
print(txt)
