"""R5 - Revisión: experimento sintético exigente (el modelo generador NO es el de identificación).

Ventanas, tiempos, iluminación medida y temperaturas iniciales de las 487 ventanas reales. El generador
añade, respecto al modelo con el que se identifica (red de 8 nodos, entorno completo, a = 0,30, RK4):
  - albedo con zenit dependiente, a(mu) = a (1+d)/(1+2 d mu), d = 0,4 (Briegleb et al., 1986)
  - albedo variable en el tiempo: proceso de Ornstein-Uhlenbeck de 7 días (sd 0,05) + parte
    independiente por ventana (sd 0,04)
  - caras distintas: theta_alpha y theta_eps de cada cara x N(1; 0,05), fijos en cada realización
  - disipación de la electrónica variable: x (1 + 0,2 sin(2 pi t / P_k) + N(0; 0,1) por ventana)
  - fotodiodos con ganancias N(1; 0,05) y desplazamientos N(0; 3) cuentas por sensor
  - altitud con error N(0; 5 km) y |beta| con error N(0; 2 grados) por realización
  - ruido AR(1) de 1,5 °C con correlación de 10 min en cada sensor
Degradación: theta_alpha de todas las caras x (1 + r t), r = 0; 0,5; 1; 2; 3; 4; 5 %/año.
Uso: python -I R5_sintetico_exigente.py semilla_inicial n_realizaciones [tasas separadas por comas]
Salida: _work/R5/R5_s{semilla}.csv (una fila por ventana y tasa)
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import numpy as np
import pandas as pd

from E4_degradacion import ventanas
from entorno import Entorno, albedo_integrado, cargas, factor_sol, factor_vista
from ajuste_rk4 import ajustar_ventana
from modelo_termico import NOMBRES_7, Q_IR, S0, SIGMA, iluminacion

TASAS = (0.0, 0.005, 0.01, 0.02, 0.03, 0.04, 0.05)
OUT = AQUI.parent / "_work" / "R5"
DIA = 86400.0
# R5_SOLO=albedo_zenit,albedo_tiempo,caras,disipacion,fotodiodos,orbita: activa solo esas perturbaciones
# (análisis de sensibilidad de una en una); por defecto, todas. El ruido AR(1) está siempre.
import os
TODAS = ("albedo_zenit", "albedo_tiempo", "caras", "disipacion", "fotodiodos", "orbita")
SOLO = tuple(os.environ["R5_SOLO"].split(",")) if os.environ.get("R5_SOLO") else TODAS
A = {k: float(k in SOLO) for k in TODAS}
ETIQ = "" if SOLO == TODAS else "_" + "_".join(SOLO)
ENT = None


def theta_base():
    f = AQUI.parent / "_work" / "E4_ajustes_rk4.csv"
    E = pd.read_csv(f if f.exists() else AQUI.parent / "_work" / "E4_ajustes.csv")
    return E[E.modelo == "completo"][NOMBRES_7].median().values, E[E.modelo == "completo"].tau_s.median(), E.t0.min()


TH, TAU, T_INI = theta_base()


def generador(t, s, e, T0, Te0, ta6, te6, th, tqe_t, q_alb, F, fs, paso_max=10.0):
    """Red de 8 nodos con theta_alpha y theta_eps distintos por cara y disipación variable (RK4)."""
    _, _, tg, tgs, _, tge, tges = th
    T = np.asarray(T0, float) + 273.15
    Ts, Te = T.mean(), Te0 + 273.15
    Tf = T[:5].copy()
    out = np.empty((len(t), 6)); out[0, :5], out[0, 5] = Tf - 273.15, Te - 273.15
    q_sol = S0 * fs[:, None] * (s + q_alb[:, None])
    ir = Q_IR * F

    def der(T, Ts, Te, k):
        d = Ts - T; de = Te - Ts
        return (ta6 * q_sol[k] + te6 * (ir[k] - SIGMA * T**4) + tg * d,
                -tgs * d.sum() + tges * de, tqe_t[k] - tge * de)
    for k in range(len(t) - 1):
        h = t[k + 1] - t[k]; ns = max(1, int(np.ceil(h / paso_max))); hs = h / ns
        for _ in range(ns):
            a1 = der(T, Ts, Te, k)
            a2 = der(T + hs / 2 * a1[0], Ts + hs / 2 * a1[1], Te + hs / 2 * a1[2], k)
            a3 = der(T + hs / 2 * a2[0], Ts + hs / 2 * a2[1], Te + hs / 2 * a2[2], k)
            a4 = der(T + hs * a3[0], Ts + hs * a3[1], Te + hs * a3[2], k)
            T = T + hs / 6 * (a1[0] + 2 * a2[0] + 2 * a3[0] + a4[0])
            Ts = Ts + hs / 6 * (a1[1] + 2 * a2[1] + 2 * a3[1] + a4[1])
            Te = Te + hs / 6 * (a1[2] + 2 * a2[2] + 2 * a3[2] + a4[2])
        Tf = Tf + (1 - np.exp(-h / TAU)) * (T[:5] - Tf)
        out[k + 1, :5], out[k + 1, 5] = Tf - 273.15, Te - 273.15
    return out


def ruido_ar1(n, dt, sd, tau, rng):
    x = np.empty(n); x[0] = rng.normal(0, sd)
    for k in range(1, n):
        phi = np.exp(-dt[k - 1] / tau)
        x[k] = phi * x[k - 1] + rng.normal(0, sd * np.sqrt(1 - phi ** 2))
    return x


def realizacion_global(sem, t_ventanas):
    """Perturbaciones fijas de una realización y albedo OU evaluado en el inicio de cada ventana."""
    rng = np.random.default_rng(10_000 + sem)
    tv = np.sort(np.asarray(t_ventanas))
    ou = np.empty(len(tv)); ou[0] = rng.normal(0, 0.05 * A["albedo_tiempo"])
    for i in range(1, len(tv)):
        phi = np.exp(-(tv[i] - tv[i - 1]) / (7 * DIA))
        ou[i] = phi * ou[i - 1] + rng.normal(0, 0.05 * A["albedo_tiempo"] * np.sqrt(1 - phi ** 2))
    return dict(ou=dict(zip(tv, ou)), f_a=rng.normal(1, 0.05 * A["caras"], 6), f_e=rng.normal(1, 0.05 * A["caras"], 6),
                gan=rng.normal(1, 0.05 * A["fotodiodos"], 6), off=rng.normal(0, 3 * A["fotodiodos"], 6),
                dh=rng.normal(0, 5 * A["orbita"]), db=np.radians(rng.normal(0, 2 * A["orbita"])))


def ajustar(arg):
    w, sem, G, tasas = arg
    global ENT
    if ENT is None:
        ENT = Entorno()
    rng = np.random.default_rng((w["tramo"] * 100 + w["k"]) * 1000 + sem)
    t_abs, Yr = w["t_abs"], w["Y"]
    t = t_abs - t_abs[0]; dt = np.diff(t)
    s_m, e = iluminacion(w["sun"])                       # lo que ve el método
    sun_v = np.clip((w["sun"] - G["off"]) / G["gan"], 0, None)
    s_v, _ = iluminacion(sun_v)                          # iluminación verdadera
    s_v = s_v * e[:, None]
    años = (t_abs[0] - T_INI) / (365.25 * DIA)
    T0 = np.r_[Yr[0, :5], Yr[0, :5].mean()]
    fs = factor_sol(t_abs)
    # entorno verdadero: altitud y beta con error, albedo con zenit y variable en el tiempo
    h, beta, u, fiable = ENT.en(t_abs)
    a_v = float(np.clip(0.30 + G["ou"][t_abs[0]] + rng.normal(0, 0.04 * A["albedo_tiempo"]), 0.1, 0.5))
    hv = h + G["dh"]; bv = np.clip(beta + G["db"], 0, np.radians(80))
    q_v = a_v * albedo_integrado(hv, np.cos(bv) * np.cos(u), 0.4 if A["albedo_zenit"] else 0.0)
    F_v = factor_vista(hv)
    q_m, F_m = cargas(ENT, t_abs, e, a=0.30, modo="completo")
    P = np.interp(t_abs[0], ENT.tc, ENT.P)
    tqe_t = TH[4] * (1 + A["disipacion"] * (0.2 * np.sin(2 * np.pi * t / P + rng.uniform(0, 2 * np.pi)) + rng.normal(0, 0.1)))
    ruido = np.column_stack([ruido_ar1(len(t), dt, 1.5, 600.0, rng) for _ in range(6)])
    filas = []
    for r in tasas:
        fa = TH[0] * (1 + r * años)
        Y = generador(t, s_v, e, T0, Yr[0, 5], fa * G["f_a"], TH[1] * G["f_e"], TH, tqe_t, q_v, F_v, fs) + ruido
        x, R, o = ajustar_ventana(t, s_m, e, Y, dict(q_alb=q_m, F=F_m, fs=fs))
        thf = np.exp(x[:7])
        filas.append(dict(sem=sem, tramo=w["tramo"], k=w["k"], t0=t_abs[0], años=años, tasa=r, a_real=a_v,
                          beta=np.degrees(beta.mean()), cociente=thf[0] / thf[1], cociente_real=fa / TH[1],
                          rmse=np.sqrt(np.mean(R ** 2))))
    return filas


if __name__ == "__main__":
    s0 = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    nr = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    tasas = tuple(float(x) for x in sys.argv[3].split(",")) if len(sys.argv) > 3 else TASAS
    OUT.mkdir(exist_ok=True)
    ws = list(ventanas())
    for sem in range(s0, s0 + nr):
        f = OUT / f"R5{ETIQ}_s{sem}.csv"
        if f.exists():
            continue
        G = realizacion_global(sem, [w["t_abs"][0] for w in ws])
        filas = []
        with ProcessPoolExecutor(max_workers=int(__import__("os").environ.get("NPROC", "12"))) as ex:
            for fl in ex.map(ajustar, [(w, sem, G, tasas) for w in ws], chunksize=2):
                filas += fl
        pd.DataFrame(filas).to_csv(f, index=False)
        print(f"realización {sem} hecha", flush=True)
