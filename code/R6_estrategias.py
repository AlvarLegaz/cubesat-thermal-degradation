"""R6 - Revisión: estrategias de identificación (entorno completo, RK4).

  A  los 7 theta y tau_s libres en cada ventana (E4_ajustes_rk4.csv)
  B  parámetros internos (theta_Gs, theta_Qe, theta_Ge, theta_Ges) y tau_s fijados en la mediana de A;
     theta_alpha, theta_eps y theta_G libres en cada ventana
  C  como B, pero también theta_G fijado: solo theta_alpha y theta_eps (es decir, kappa y theta_eps)
Para B y C se guardan los ajustes en _work/R6_ajustes_{B,C}{sufijo}.csv con el mismo formato que E4.
Uso: python -I R6_estrategias.py [modo de entorno, por defecto completo]
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import numpy as np
import pandas as pd

from ajuste_rk4 import ajustar_ventana
from E4_degradacion import ventanas
from entorno import Entorno, cargas, factor_sol
from modelo_termico import NOMBRES_7, iluminacion

MODO = sys.argv[1] if len(sys.argv) > 1 else "completo"
FA = AQUI.parent / "_work" / ("E4_ajustes_rk4.csv" if MODO in ("fijo", "altitud", "completo") else f"E4_ajustes_rk4_{MODO}.csv")
A = pd.read_csv(FA)
A = A[A.modelo == MODO]
MED = np.r_[np.log(A[NOMBRES_7].median().values), np.log(A.tau_s.median())]
FIJOS = {"B": {i: MED[i] for i in (3, 4, 5, 6, 7)}, "C": {i: MED[i] for i in (2, 3, 4, 5, 6, 7)}}
ENT = None


def ajustar(w):
    global ENT
    if ENT is None:
        ENT = Entorno()
    t_abs, Y = w["t_abs"], w["Y"]
    t = t_abs - t_abs[0]
    s, e = iluminacion(w["sun"])
    q, F = cargas(ENT, t_abs, e, modo=MODO)
    kw = dict(q_alb=q, F=F, fs=factor_sol(t_abs))
    out = []
    for est, fj in FIJOS.items():
        x, R, o = ajustar_ventana(t, s, e, Y, kw, x0=MED, fijos=fj)
        th = np.exp(x[:7])
        f = dict(estrategia=est, tramo=w["tramo"], k=w["k"], t0=t_abs[0], modelo=MODO, cociente=th[0] / th[1],
                 rmse_caras=np.sqrt(np.mean(R[:, :5] ** 2)), rmse_elec=np.sqrt(np.mean(R[:, 5] ** 2)))
        f.update(dict(zip(NOMBRES_7, th)))
        out.append(f)
    return out


if __name__ == "__main__":
    filas = []
    with ProcessPoolExecutor(max_workers=int(__import__("os").environ.get("NPROC", "12"))) as ex:
        for f in ex.map(ajustar, list(ventanas()), chunksize=2):
            filas += f
    d = pd.DataFrame(filas)
    for est, g in d.groupby("estrategia"):
        g.to_csv(AQUI.parent / "_work" / f"R6_ajustes_{est}_{MODO}.csv", index=False)
    print("hecho")
