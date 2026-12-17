"""Resultados de referencia (Python) sobre el fichero de demostración de la herramienta web.

Lee _work/web/demo_1kunspf.csv, corta tramos (huecos > 150 s) y ventanas de 3 órbitas (3 x 91 min,
sin solape, >= 200 muestras), deduce el entorno de los eclipses del propio fichero y ajusta cada
ventana con los tres modelos de entorno, con el ajuste del artículo (RK4 con subpasos de 20 s, ajuste_rk4.py)
y la irradiancia S(t) en los entornos altitud y completo. Salida: _work/web/demo_referencia.csv
Uso: python -I demo_referencia.py
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import numpy as np
import pandas as pd
import entorno
from ajuste_rk4 import ajustar_ventana
from modelo_termico import NOMBRES_7, iluminacion

WEB = AQUI.parent / "_work" / "web"
SOL = [f"sol{i}" for i in range(6)]
TT = [f"T{i}" for i in range(5)]
P_ORB = 91 * 60
ENT = None


def leer():
    d = pd.read_csv(WEB / "demo_1kunspf.csv")
    d["tramo"] = np.cumsum(np.r_[1, np.diff(d.timestamp.values) > 150])
    return d


def ventanas(d):
    for tr, g in d.groupby("tramo"):
        ts = g.timestamp.values.astype(float)
        k = 0
        while ts[-1] - (ts[0] + k * 3 * P_ORB) >= 3 * P_ORB - 120:
            a = ts[0] + k * 3 * P_ORB
            w = g[(g.timestamp >= a) & (g.timestamp < a + 3 * P_ORB)]
            k += 1
            if len(w) < 200:
                continue
            yield dict(tramo=int(tr), t_abs=w.timestamp.values.astype(float), sun=w[SOL].values.astype(float),
                       Y=np.column_stack([w[TT].values, w.Tint.values]))


def ajustar(w):
    global ENT
    if ENT is None:
        ENT = entorno.Entorno(pd.read_csv(WEB / "demo_eventos.csv"))
    t_abs, Y = w["t_abs"], w["Y"]
    t = t_abs - t_abs[0]
    s, e = iluminacion(w["sun"])
    f_sol = entorno.factor_sol(t_abs)
    filas = []
    for modo in ("fijo", "altitud", "completo"):
        q_alb, F = entorno.cargas(ENT, t_abs, e, modo=modo)
        kw = dict(q_alb=q_alb, F=F, fs=None if modo == "fijo" else f_sol)   # el entorno fijo supone S = S0
        x, res, _ = ajustar_ventana(t, s, e, Y, kw)
        th = np.exp(x[:7])
        filas.append(dict(t0=t_abs[0], modelo=modo, n=len(t), cociente=th[0] / th[1],
                          rmse_caras=np.sqrt(np.mean(res[:, :5] ** 2)),
                          **{k: v for k, v in zip(NOMBRES_7, th)}, tau_s=np.exp(x[7])))
    return filas


if __name__ == "__main__":
    d = leer()
    ev = entorno.eventos(d.rename(columns={f"sol{i}": f"sunSensor{i}" for i in range(6)})[["timestamp", "tramo"] + entorno.SUN])
    ev.to_csv(WEB / "demo_eventos.csv", index=False)
    print("eclipses", len(ev), "con periodo", ev.P_evento.notna().sum())
    ws = list(ventanas(d))
    print("ventanas", len(ws))
    filas = []
    with ProcessPoolExecutor(max_workers=int(__import__("os").environ.get("NPROC", "12"))) as ex:
        for f in ex.map(ajustar, ws, chunksize=2):
            filas += f
    R = pd.DataFrame(filas)
    R.to_csv(WEB / "demo_referencia.csv", index=False)
    años = (R.t0 - R.t0.min()) / (365.25 * 86400)
    for m, g in R.groupby("modelo", sort=False):
        p = np.polyfit(años[g.index], np.log(g.cociente), 1)[0]
        print(f"{m:9s} RMSE {g.rmse_caras.median():.2f} cociente {g.cociente.median():.3f} tendencia {100*p:+.2f} %/año")
