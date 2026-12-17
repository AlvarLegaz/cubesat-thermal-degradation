"""Ajuste por mínimos cuadrados de la red de 8 nodos con RK4 (revisión).

El jacobiano por diferencias finitas se calcula simulando a la vez los 9 juegos de parámetros
(base + 8 perturbados) con simular_2nodos_rk4 vectorizada, lo que reduce mucho el coste.
Subpasos de como mucho 20 s: error de integración < 0,01 °C (R2_convergencia).
"""
import numpy as np
from scipy.optimize import least_squares

from E2_iluminacion import X0
from modelo_termico import simular_2nodos_rk4

LO = np.r_[X0[:7] - 3, np.log(1.0)]
HI = np.r_[X0[:7] + 3, np.log(3000.0)]
PASO = 20.0


def ajustar_ventana(t, s, e, Y, kw, x0=X0, lo=LO, hi=HI, fijos=None, paso_max=PASO, max_nfev=500):
    """Ajusta ln(theta) y ln(tau_s). fijos: dict {índice: valor en log} de parámetros fijados.
    Devuelve (x completo, residuos (n, 6), objeto de least_squares)."""
    T0 = np.r_[Y[0, :5], Y[0, :5].mean()]
    libres = [i for i in range(8) if not fijos or i not in fijos]
    base = np.array(x0, float).copy()
    if fijos:
        for i, v in fijos.items():
            base[i] = v

    def completo(z):
        x = base.copy(); x[libres] = z
        return x

    cache = {}

    def simular(X):
        X = np.atleast_2d(X)
        th = np.exp(X[:, :7])
        out = np.empty((len(X), len(t), 6))
        # tau_s distinto en cada juego: se agrupan por tau_s
        for tau in np.unique(X[:, 7]):
            m = X[:, 7] == tau
            o = simular_2nodos_rk4(t, s, e, T0, Y[0, 5], th[m], np.exp(tau), **kw, paso_max=paso_max)
            out[m] = o if o.ndim == 3 else o[None]
        return out

    def fun(z):
        key = z.tobytes()
        if key not in cache:
            r = (simular(completo(z)[None])[0] - Y).ravel()
            cache.clear(); cache[key] = np.where(np.isfinite(r), r, 1e3)
        return cache[key]

    def jac(z):
        h = 1e-4
        x = completo(z)
        X = np.vstack([x] + [x + h * np.eye(8)[i] for i in libres])
        S = simular(X).reshape(len(X), -1)
        S = np.where(np.isfinite(S), S, 1e3)
        return ((S[1:] - S[0]) / h).T

    z0 = np.clip(base[libres], lo[libres] + 1e-9, hi[libres] - 1e-9)
    o = least_squares(fun, z0, jac=jac, bounds=(lo[libres], hi[libres]), max_nfev=max_nfev)
    x = completo(o.x)
    return x, fun(o.x).reshape(Y.shape), o
