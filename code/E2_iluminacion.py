"""E2 - Iluminación medida frente a actitud supuesta (hipótesis H1).

Para cada uno de los 243 tramos continuos de >= 3 órbitas se toma la ventana de sus 3 primeras
órbitas y se ajustan dos versiones del modelo de dos nodos internos (7 theta + retraso tau_s):
  - MEDIDA:   s_i(t) a partir de la dirección del Sol medida por los sensores.
  - SUPUESTA: actitud aleatoria, cada cara recibe 1/4 del Sol cuando no hay eclipse.
El eclipse e(t) es el mismo en ambas (se conocería por la geometría orbital).
Salida: _work/E2_ajustes.csv (una fila por ventana y modelo). La figura la hace E2_figura.py.
Uso: python -I E2_iluminacion.py
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from modelo_termico import NOMBRES_7, iluminacion, iluminacion_supuesta, simular_2nodos, theta_2nodos_lit

SUN = [f"sunSensor{i}" for i in range(6)]
TMP = [f"solarPanelTemp{i}" for i in range(5)]
P_ORB = 91 * 60
LIT = theta_2nodos_lit()
X0 = np.r_[np.log(LIT), np.log(100.0)]
# Cotas en log: un factor e^3 (unas 20 veces) a cada lado del valor de referencia. Con RK4 ya no
# hace falta limitar las conductancias de la estructura por estabilidad (versión original: Euler).
LO = np.r_[X0[:7] - 3, np.log(1.0)]
HI = np.r_[X0[:7] + 3, np.log(3000.0)]


def ventanas():
    df = pd.read_parquet(AQUI.parent / "_work" / "telemetria_limpia.parquet")
    df = df.dropna(subset=SUN + TMP + ["obcTemp0"])
    for tr, g in df.groupby("tramo"):
        if g.timestamp.iloc[-1] - g.timestamp.iloc[0] < 3 * P_ORB:
            continue
        g = g[g.timestamp < g.timestamp.iloc[0] + 3 * P_ORB]
        yield dict(tramo=int(tr), t0=float(g.timestamp.iloc[0]), t=g.timestamp.values - g.timestamp.values[0],
                   sun=g[SUN].values.astype(float), Y=np.column_stack([g[TMP].values, g.obcTemp0.values]))


def modelo(x, t, s, e, T0, Te0):
    return simular_2nodos(t, s, e, T0, Te0, np.exp(x[:7]), np.exp(x[7]))


def ajustar_ventana(t, s, e, Y, x0=X0):
    # RK4 con jacobiano simulado en bloque (ajuste_rk4.py)
    from ajuste_rk4 import ajustar_ventana as ajv
    x, R, r = ajv(t, s, e, Y, {}, x0=x0, lo=LO, hi=HI)
    r.x = x
    return r, R


def ajustar(w):
    t, Y = w["t"], w["Y"]
    s_med, e = iluminacion(w["sun"])
    filas = []
    for nombre, s in (("medida", s_med), ("supuesta", iluminacion_supuesta(e))):
        r, R = ajustar_ventana(t, s, e, Y)
        try:
            s2 = (r.fun ** 2).sum() / (r.fun.size - 8)
            cov = s2 * np.linalg.inv(r.jac.T @ r.jac)
            sd_lr = float(np.sqrt(cov[0, 0] + cov[1, 1] - 2 * cov[0, 1]))
        except np.linalg.LinAlgError:
            sd_lr = np.nan
        th = np.exp(r.x[:7])
        fila = dict(tramo=w["tramo"], t0=w["t0"], modelo=nombre, n=len(t), frac_sol=e.mean())
        fila.update({k: v for k, v in zip(NOMBRES_7, th)})
        fila.update(tau_s=np.exp(r.x[7]), cociente=th[0] / th[1], sd_log_cociente=sd_lr,
                    rmse_caras=np.sqrt(np.mean(R[:, :5] ** 2)), rmse_elec=np.sqrt(np.mean(R[:, 5] ** 2)),
                    en_cota=int(np.sum(np.isclose(r.x, LO, atol=1e-3) | np.isclose(r.x, HI, atol=1e-3))),
                    nfev=r.nfev, ok=bool(r.success))
        filas.append(fila)
    return filas


if __name__ == "__main__":
    ws = list(ventanas())
    print(f"{len(ws)} ventanas", flush=True)
    filas = []
    with ProcessPoolExecutor(max_workers=int(__import__("os").environ.get("NPROC", "12"))) as ex:
        for i, f in enumerate(ex.map(ajustar, ws, chunksize=2)):
            filas += f
            if i % 40 == 0:
                print(f"  {i}/{len(ws)}", flush=True)
    pd.DataFrame(filas).to_csv(AQUI.parent / "_work" / "E2_ajustes.csv", index=False)
    print("hecho")
