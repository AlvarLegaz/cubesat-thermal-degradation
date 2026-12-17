"""E4 - Tendencia del cociente (alpha-eta)/eps a lo largo de la misión, con y sin corregir el entorno.

Ventanas: todas las ventanas de 3 órbitas sin solape dentro de los tramos continuos (iluminación medida).
En cada ventana se ajusta la red (7 theta + tau_s) con tres modelos de entorno (entorno.py):
  fijo      F = 0,33 (400 km), albedo constante con sol y S = S0 todo el año (modelo de E1-E2)
  altitud   F(h) con h deducida del periodo orbital medido, y S = S0/r^2
  completo  como altitud, con albedo proporcional al coseno del ángulo cenital solar en el subsatélite (beta, fase)
Salida: _work/E4_ajustes.csv. Análisis y figura: E6_figuras_degradacion.py
Uso: python -I E4_degradacion.py
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from E2_iluminacion import HI, LO, X0
from entorno import Entorno, cargas, factor_sol
from modelo_termico import NOMBRES_7, iluminacion, simular_2nodos, simular_2nodos_rk4

# INTEG=rk4 (revisión): RK4 con subpasos de 20 s y sin la cota de theta_Gs y theta_Ges impuesta por
# la estabilidad de Euler (cotas de +-3 en logaritmo para todos); salida E4_ajustes_rk4.csv
import os
RK4 = True   # revisión: siempre RK4 (Euler solo se conserva para comparar en R2)
if RK4:
    from ajuste_rk4 import HI, ajustar_ventana
MODOS = ("fijo", "altitud", "completo")
SUF = os.environ.get("SUF", "")
# MODOS=integrado_d0,integrado_d0.4 (revisión): otros entornos; se añaden al nombre de salida
if os.environ.get("MODOS"):
    MODOS = tuple(os.environ["MODOS"].split(","))
    SUF += "_" + "_".join(MODOS)

SUN = [f"sunSensor{i}" for i in range(6)]
TMP = [f"solarPanelTemp{i}" for i in range(5)]
P_ORB = 91 * 60
ENT = None


def ventanas():
    df = pd.read_parquet(AQUI.parent / "_work" / "telemetria_limpia.parquet")
    df = df.dropna(subset=SUN + TMP + ["obcTemp0"])
    for tr, g in df.groupby("tramo"):
        ts = g.timestamp.values
        k = 0
        while ts[-1] - (ts[0] + k * 3 * P_ORB) >= 3 * P_ORB:
            a = ts[0] + k * 3 * P_ORB
            w = g[(g.timestamp >= a) & (g.timestamp < a + 3 * P_ORB)]
            k += 1
            if len(w) < 100:
                continue
            yield dict(tramo=int(tr), k=k - 1, t_abs=w.timestamp.values.astype(float),
                       sun=w[SUN].values.astype(float), Y=np.column_stack([w[TMP].values, w.obcTemp0.values]))


def ajustar(w):
    global ENT
    if ENT is None:
        ENT = Entorno()
    t_abs, Y = w["t_abs"], w["Y"]
    t = t_abs - t_abs[0]
    s, e = iluminacion(w["sun"])
    T0 = np.r_[Y[0, :5], Y[0, :5].mean()]
    h, beta, u, fiable = ENT.en(t_abs)
    filas = []
    f_sol = factor_sol(t_abs)
    for modo in MODOS:
        q_alb, F = cargas(ENT, t_abs, e, modo=modo)
        fs = None if modo == "fijo" else f_sol   # el entorno fijo supone S = S0 todo el año

        if RK4:
            # RK4 con jacobiano simulado en bloque (ajuste_rk4.py); mismos resultados, más rápido
            xx, R, r = ajustar_ventana(t, s, e, Y, dict(q_alb=q_alb, F=F, fs=fs))
            r.x = xx
            if r.jac.shape[1] < 8:
                r.jac = np.c_[r.jac, np.zeros((len(r.jac), 8 - r.jac.shape[1]))]
        else:
            def res(x):
                r = (simular_2nodos(t, s, e, T0, Y[0, 5], np.exp(x[:7]), np.exp(x[7]), q_alb=q_alb, F=F, fs=fs) - Y).ravel()
                return np.where(np.isfinite(r), r, 1e3)
            r = least_squares(res, np.clip(X0, LO + 1e-9, HI - 1e-9), bounds=(LO, HI), diff_step=1e-4, max_nfev=500)
            R = res(r.x).reshape(Y.shape)
        try:
            s2 = (r.fun ** 2).sum() / (r.fun.size - 8)
            cov = s2 * np.linalg.inv(r.jac.T @ r.jac)
            sd_lr = float(np.sqrt(cov[0, 0] + cov[1, 1] - 2 * cov[0, 1]))
        except np.linalg.LinAlgError:
            sd_lr = np.nan
        th = np.exp(r.x[:7])
        fila = dict(tramo=w["tramo"], k=w["k"], t0=t_abs[0], modelo=modo, n=len(t), frac_sol=e.mean(),
                    h=h.mean(), beta=np.degrees(beta.mean()), fase_fiable=fiable.mean(),
                    alb_medio=q_alb.mean(), F_medio=F.mean(), f_sol=f_sol.mean())
        fila.update({k: v for k, v in zip(NOMBRES_7, th)})
        fila.update(tau_s=np.exp(r.x[7]), cociente=th[0] / th[1], sd_log_cociente=sd_lr,
                    rmse_caras=np.sqrt(np.mean(R[:, :5] ** 2)), rmse_elec=np.sqrt(np.mean(R[:, 5] ** 2)),
                    en_cota=int(np.sum(np.isclose(r.x, LO, atol=1e-3) | np.isclose(r.x, HI, atol=1e-3))),
                    ok=bool(r.success))
        filas.append(fila)
    return filas


if __name__ == "__main__":
    ws = list(ventanas())
    print(f"{len(ws)} ventanas", flush=True)
    filas = []
    with ProcessPoolExecutor(max_workers=int(__import__("os").environ.get("NPROC", "12"))) as ex:
        for i, f in enumerate(ex.map(ajustar, ws, chunksize=2)):
            filas += f
            if i % 50 == 0:
                print(f"  {i}/{len(ws)}", flush=True)
    pd.DataFrame(filas).to_csv(AQUI.parent / "_work" / f"E4_ajustes{SUF}.csv", index=False)
    print("hecho")
