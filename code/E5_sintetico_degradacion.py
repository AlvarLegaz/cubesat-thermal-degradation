"""E5 - Sensibilidad del método a una degradación conocida (datos sintéticos).

Para cada una de las 487 ventanas de E4 se generan temperaturas sintéticas con:
  - iluminación, eclipses, tiempos y condiciones iniciales REALES de la ventana
  - entorno 'completo' (altitud deducida del periodo, albedo según beta y fase) con albedo
    aleatorio por ventana a ~ N(0,30; sigma_a) (nubosidad variable); sigma_a = 0,065 se elige
    para reproducir la dispersión real del cociente entre ventanas
  - irradiancia solar S0/r^2 (distancia Tierra-Sol)
  - theta = medianas de E4 (modelo completo), con theta_alpha multiplicado por (1 + r * años)
  - ruido AR(1) de 1,5 °C con correlación de 10 min (error de modelo)
y se ajustan con el modelo 'completo' (a = 0,30 fijo). r = 0, 1, 2 y 5 %/año.
Además, con r = 0 se ajusta con el entorno 'fijo' para ver la degradación aparente que produce
la caída de la órbita junto con la variación anual de S, y con el entorno completo sin
corregir S ('completo_sinS') para aislar el efecto de la distancia Tierra-Sol.
Salida: _work/E5_ajustes.csv y E5_resumen.txt
Uso: python -I E5_sintetico_degradacion.py
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from ajuste_rk4 import ajustar_ventana
from E4_degradacion import ventanas
from entorno import Entorno, cargas, factor_sol
from modelo_termico import NOMBRES_7, iluminacion, simular_2nodos

TASAS = (0.0, 0.01, 0.02, 0.05)
SEMILLA = int(sys.argv[1]) if len(sys.argv) > 1 else 0
SIGMA_A = float(sys.argv[2]) if len(sys.argv) > 2 else 0.05
SUF = (f"_s{SEMILLA}" if SEMILLA else "") + (f"_a{SIGMA_A:g}" if SIGMA_A != 0.05 else "")
ENT = None
E4 = pd.read_csv(AQUI.parent / "_work" / "E4_ajustes.csv")
TH = E4[E4.modelo == "completo"][NOMBRES_7].median().values
T_INI = E4.t0.min()


def ruido_ar1(n, dt, sd, tau, rng):
    x = np.empty(n); x[0] = rng.normal(0, sd)
    for k in range(1, n):
        phi = np.exp(-dt[k - 1] / tau)
        x[k] = phi * x[k - 1] + rng.normal(0, sd * np.sqrt(1 - phi ** 2))
    return x


def ajustar(w):
    global ENT
    if ENT is None:
        ENT = Entorno()
    rng = np.random.default_rng(w["tramo"] * 100 + w["k"] + 1_000_003 * SEMILLA)
    t_abs, Yr = w["t_abs"], w["Y"]
    t = t_abs - t_abs[0]
    s, e = iluminacion(w["sun"])
    años = (t_abs[0] - T_INI) / (365.25 * 86400)
    T0 = np.r_[Yr[0, :5], Yr[0, :5].mean()]
    a_real = float(np.clip(rng.normal(0.30, SIGMA_A), 0.1, 0.5))
    alb_v, F_v = cargas(ENT, t_abs, e, a=a_real, modo="completo")
    alb_m, F_m = cargas(ENT, t_abs, e, a=0.30, modo="completo")
    alb_f, F_f = cargas(ENT, t_abs, e, modo="fijo")
    f_sol = factor_sol(t_abs)
    dt = np.diff(t)
    ruido = np.column_stack([ruido_ar1(len(t), dt, 1.5, 600.0, rng) for _ in range(6)])
    filas = []
    casos = [(r, "completo") for r in TASAS] + [(0.0, "fijo"), (0.0, "completo_sinS")]
    for r, modo in casos:
        th = TH.copy(); th[0] *= 1 + r * años
        Y = simular_2nodos(t, s, e, T0, Yr[0, 5], th, q_alb=alb_v, F=F_v, fs=f_sol) + ruido
        qa, F = (alb_f, F_f) if modo == "fijo" else (alb_m, F_m)
        fs = f_sol if modo == "completo" else None
        x, R, o = ajustar_ventana(t, s, e, Y, dict(q_alb=qa, F=F, fs=fs))
        thf = np.exp(x[:7])
        filas.append(dict(tramo=w["tramo"], k=w["k"], años=años, tasa=r, modelo=modo, a_real=a_real,
                          cociente=thf[0] / thf[1], cociente_real=th[0] / th[1],
                          rmse=np.sqrt(np.mean(R ** 2))))
    return filas


def resumir(d):
    rng = np.random.default_rng(0)
    lin = []
    for (r, m), g in d.groupby(["tasa", "modelo"]):
        y = np.log(g.cociente.values); x = g["años"].values
        X = np.c_[np.ones(len(x)), x]
        p = np.linalg.lstsq(X, y, rcond=None)[0][1]
        tr = g.tramo.values; ut = np.unique(tr); bs = []
        for _ in range(1000):
            sel = rng.choice(ut, len(ut)); idx = np.concatenate([np.flatnonzero(tr == u) for u in sel])
            bs.append(np.linalg.lstsq(X[idx], y[idx], rcond=None)[0][1])
        lo, hi = np.percentile(bs, [2.5, 97.5])
        err = np.median(g.cociente / g.cociente_real - 1)
        lin.append(f"tasa real {100*r:+.0f} %/año, ajuste '{m}': estimada {100*p:+.2f} %/año "
                   f"IC95 [{100*lo:+.2f}, {100*hi:+.2f}]; sesgo mediano del cociente {100*err:+.1f} %; "
                   f"CV entre ventanas {g.cociente.std()/g.cociente.mean():.3f}; RMSE {g.rmse.median():.2f}")
    return lin


if __name__ == "__main__":
    ws = list(ventanas())
    print(f"{len(ws)} ventanas", flush=True)
    filas = []
    with ProcessPoolExecutor(max_workers=int(__import__("os").environ.get("NPROC", "12"))) as ex:
        for i, f in enumerate(ex.map(ajustar, ws, chunksize=2)):
            filas += f
            if i % 100 == 0:
                print(f"  {i}/{len(ws)}", flush=True)
    d = pd.DataFrame(filas)
    d.to_csv(AQUI.parent / "_work" / f"E5_ajustes{SUF}.csv", index=False)
    lin = resumir(d)
    (AQUI / f"E5_resumen{SUF}.txt").write_text("\n".join(lin) + "\n", encoding="utf-8")
    print("hecho")
