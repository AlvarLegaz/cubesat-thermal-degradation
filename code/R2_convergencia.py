"""R2 - Revisión: convergencia temporal del integrador.

Para 40 ventanas reales (20 al azar y 20 con theta_Gs en su cota superior) se simula la red con los
parámetros ajustados en E4 (entorno completo) con:
  Euler explícito, un paso por registro (el de E1-E5)
  RK4 con subpasos de como mucho 60, 20, 10 y 5 s
y se compara con RK4 con subpasos de 1 s (referencia). También con theta_Gs 5 veces mayor.
Salida: R2_resumen.txt
Uso: python -I R2_convergencia.py
"""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import numpy as np
import pandas as pd

from E4_degradacion import ventanas
from entorno import Entorno, cargas, factor_sol
from modelo_termico import NOMBRES_7, iluminacion, simular_2nodos_rk4
from modelo_termico import simular_2nodos_euler as simular_2nodos

_V1 = AQUI.parent / "_v1_antes_revision" / "_work" / "E4_ajustes.csv"   # ajustes originales (Euler), si existen
E4 = pd.read_csv(_V1 if _V1.exists() else AQUI.parent / "_work" / "E4_ajustes.csv")
C = E4[E4.modelo == "completo"].set_index(["tramo", "k"])
cota = C.theta_Gs > 0.0029
rng = np.random.default_rng(0)
elegidas = set(map(tuple, rng.permutation(C.index[~cota].tolist())[:20])) | set(map(tuple, rng.permutation(C.index[cota].tolist())[:20]))
ENT = Entorno()
filas = []
for w in ventanas():
    if (w["tramo"], w["k"]) not in elegidas:
        continue
    c = C.loc[(w["tramo"], w["k"])]
    t_abs, Y = w["t_abs"], w["Y"]
    t = t_abs - t_abs[0]
    s, e = iluminacion(w["sun"])
    q_alb, F = cargas(ENT, t_abs, e, modo="completo")
    fs = factor_sol(t_abs)
    T0 = np.r_[Y[0, :5], Y[0, :5].mean()]
    for factor in (1, 5):
        th = c[NOMBRES_7].values.astype(float).copy()
        th[3] *= factor
        args = (t, s, e, T0, Y[0, 5], th, c.tau_s)
        kw = dict(q_alb=q_alb, F=F, fs=fs)
        ref = simular_2nodos_rk4(*args, **kw, paso_max=1.0)
        fila = dict(tramo=w["tramo"], k=w["k"], en_cota=bool(c.theta_Gs > 0.0029), factor=factor,
                    dt_med=np.median(np.diff(t)), dt_max=np.diff(t).max())
        with np.errstate(all="ignore"):
            eu = simular_2nodos(*args, **kw)
        fila["euler"] = np.nanmax(np.abs(eu - ref)) if np.all(np.isfinite(eu)) else np.inf
        for pm in (60, 20, 10, 5):
            fila[f"rk4_{pm}"] = np.abs(simular_2nodos_rk4(*args, **kw, paso_max=pm) - ref).max()
        filas.append(fila)
d = pd.DataFrame(filas)
lin = [f"ventanas {d[['tramo','k']].drop_duplicates().shape[0]}; paso entre registros: mediana {d.dt_med.median():.0f} s, máximo {d.dt_max.max():.0f} s",
       "error máximo frente a RK4 con 1 s (°C): mediana / percentil 95 / máximo"]
for (f, cot), g in d.groupby(["factor", "en_cota"]):
    lin.append(f"  theta_Gs x{f}, {'en cota' if cot else 'sin cota'} ({len(g)}):")
    for col in ("euler", "rk4_60", "rk4_20", "rk4_10", "rk4_5"):
        v = g[col].replace(np.inf, np.nan)
        lin.append(f"    {col:7s} {v.median():.3f} / {v.quantile(0.95):.3f} / {v.max():.3f}   divergentes {int(np.isinf(g[col]).sum())}")
(AQUI / "R2_resumen.txt").write_text("\n".join(lin) + "\n", encoding="utf-8")
print("\n".join(lin))
