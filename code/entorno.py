"""Entorno orbital deducido SOLO de la telemetría (sin TLE).

A partir de los eclipses que ven los sensores solares:
  - periodo orbital P (tiempo entre centros de eclipses consecutivos) -> altitud h (3.ª ley de Kepler)
  - duración del eclipse + h -> |beta| (Ec. eq:eclipse invertida)
  - centro del eclipse -> fase orbital u(t) (u = pi en el centro del eclipse, u = 0 en el punto subsolar)
Con ello:
  F(h)        = (1 - cos rho)/2, sin rho = R/(R+h)           factor de vista cara-Tierra (orientación aleatoria)
  albedo(t)   = a * F(h) * max(cos psi, 0), cos psi = cos(beta) cos(u)   ángulo cenital solar en el subsatélite
Salida: _work/entorno_eventos.csv (un eclipse por fila) y la función entorno_en(t_abs) para el ajuste.
Uso: python -I entorno.py   (resumen y comprobaciones)
"""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import numpy as np
import pandas as pd

from modelo_termico import iluminacion

R_T = 6378.137      # km
MU = 398600.4418    # km^3/s^2
SUN = [f"sunSensor{i}" for i in range(6)]
CSV = AQUI.parent / "_work" / "entorno_eventos.csv"


def altitud_de_periodo(P_s):
    return (MU * (np.asarray(P_s) / (2 * np.pi)) ** 2) ** (1 / 3) - R_T


def factor_vista(h):
    return (1 - np.sqrt(1 - (R_T / (R_T + np.asarray(h))) ** 2)) / 2


def duracion_eclipse(beta_rad, h):
    a = R_T + h
    P = 2 * np.pi * np.sqrt(a ** 3 / MU)
    x = np.sqrt(h ** 2 + 2 * R_T * h) / (a * np.cos(beta_rad))
    return np.where(x < 1, np.arccos(np.clip(x, -1, 1)) / np.pi * P, 0.0)


def beta_de_duracion(d_s, h):
    b = np.radians(np.linspace(0, 75, 1501))
    tab = duracion_eclipse(b, h)
    return float(np.interp(-d_s, -tab, b))


def eventos(df=None):
    """Detecta eclipses completos dentro de tramos continuos (df: timestamp, tramo, sunSensor0..5)."""
    if df is None:
        df = pd.read_parquet(AQUI.parent / "_work" / "telemetria_limpia.parquet", columns=["timestamp", "tramo"] + SUN)
    df = df.dropna(subset=SUN)
    filas = []
    for tr, g in df.groupby("tramo"):
        if len(g) < 200:
            continue
        t = g.timestamp.values.astype(float)
        _, e = iluminacion(g[SUN].values.astype(float))
        ecl = (e == 0).astype(int)
        d = np.diff(ecl)
        ini = np.flatnonzero(d == 1) + 1
        fin = np.flatnonzero(d == -1) + 1
        for i0 in ini:
            f = fin[fin > i0]
            if len(f) == 0:
                break
            # bordes a mitad de muestra
            ta = 0.5 * (t[i0 - 1] + t[i0]); tb = 0.5 * (t[f[0] - 1] + t[f[0]])
            filas.append((int(tr), 0.5 * (ta + tb), tb - ta))
    ev = pd.DataFrame(filas, columns=["tramo", "t_c", "dur"])
    ev = ev[(ev.dur > 600) & (ev.dur < 2700)].sort_values("t_c").reset_index(drop=True)
    # periodo: centros consecutivos dentro del mismo tramo, separados ~1 órbita
    dtc = ev.t_c.diff()
    mismo = ev.tramo.eq(ev.tramo.shift())
    n = np.round(dtc / 5460)
    P = np.where(mismo & (n >= 1) & (n <= 3), dtc / n, np.nan)
    ev["P_evento"] = P
    ev.loc[~ev.P_evento.between(5300, 5600), "P_evento"] = np.nan
    # periodo suavizado: mediana móvil de 3 días (el decaimiento es lento)
    s = pd.Series(ev.P_evento.values, index=pd.to_datetime(ev.t_c, unit="s"))
    ev["P"] = s.rolling("3D", center=True, min_periods=5).median().values
    ev["P"] = ev.P.interpolate(limit_direction="both")
    ev["h"] = altitud_de_periodo(ev.P)
    ev["beta"] = [beta_de_duracion(d, h) for d, h in zip(ev.dur, ev.h)]
    return ev


def cargar():
    if not CSV.exists():
        eventos().to_csv(CSV, index=False)
    return pd.read_csv(CSV)


class Entorno:
    """Interpola h, |beta| y la fase orbital en cualquier instante."""

    def __init__(self, ev=None):
        ev = cargar() if ev is None else ev
        self.tc = ev.t_c.values
        self.P = ev.P.values
        self.h = ev.h.values
        # beta suavizado (varía en semanas): mediana móvil de 1 día
        s = pd.Series(ev.beta.values, index=pd.to_datetime(ev.t_c, unit="s"))
        self.beta = s.rolling("1D", center=True, min_periods=3).median().fillna(s).values

    def en(self, t_abs):
        """Devuelve h (km), beta (rad), u (rad) en los instantes t_abs (s, Unix)."""
        t_abs = np.asarray(t_abs, float)
        h = np.interp(t_abs, self.tc, self.h)
        beta = np.interp(t_abs, self.tc, self.beta)
        P = np.interp(t_abs, self.tc, self.P)
        k = np.clip(np.searchsorted(self.tc, t_abs), 1, len(self.tc) - 1)
        cerca = np.where(np.abs(t_abs - self.tc[k - 1]) < np.abs(t_abs - self.tc[k]), self.tc[k - 1], self.tc[k])
        u = np.pi + 2 * np.pi * (t_abs - cerca) / P
        # si el eclipse más próximo está lejos (>1 día) la fase no es fiable
        fiable = np.abs(t_abs - cerca) < 86400
        return h, beta, u, fiable


def factor_sol(t_abs):
    """Irradiancia solar relativa a S0 = 1/r^2, con r la distancia Tierra-Sol en UA
    (r = 1 - e cos M, e = 0,0167, perihelio el 4 de enero)."""
    d = pd.to_datetime(np.atleast_1d(t_abs), unit="s")
    M = 2 * np.pi * (d.dayofyear.values - 4 + d.hour.values / 24) / 365.256
    return 1.0 / (1 - 0.01671 * np.cos(M)) ** 2


_TABLA_ALB = {}


def tabla_albedo(hs=np.arange(200.0, 461.0, 10.0), psis=np.radians(np.arange(0.0, 180.5, 1.0)), ng=600, nf=360, d=0.0):
    """G(h, psi) = 1/(4 pi) * integral, sobre la parte visible de la Tierra, de max(cos zenit solar, 0) dOmega.
    Es el albedo (por unidad de a S) que recibe de media una cara de orientación aleatoria (media de
    max(cos, 0) = 1/4) con Tierra esférica lambertiana de albedo uniforme. psi: ángulo entre la dirección
    al Sol y la vertical del satélite. Incluye la Tierra iluminada que se ve más allá del terminador
    (también durante el eclipse). Con radiancia uniforme la misma integral da F(h) (IR).
    d: dependencia del albedo con el ángulo cenital solar, a(mu) = a (1 + d)/(1 + 2 d mu) (forma de
    Briegleb et al., 1986; d = 0: lambertiano de albedo constante; a(0,5) = a en todos los casos)."""
    G = np.empty((len(hs), len(psis)))
    for i, h in enumerate(hs):
        r = R_T + h
        gmax = np.arccos(R_T / r)
        g = (np.arange(ng) + 0.5) / ng * gmax
        f = (np.arange(nf) + 0.5) / nf * 2 * np.pi
        gg, ff = np.meshgrid(g, f, indexing="ij")
        d2 = R_T ** 2 + r ** 2 - 2 * R_T * r * np.cos(gg)
        cem = (r * np.cos(gg) - R_T) / np.sqrt(d2)
        dO = cem * R_T ** 2 * np.sin(gg) / d2 * (gmax / ng) * (2 * np.pi / nf)
        px, pz = np.sin(gg) * np.cos(ff), np.cos(gg)
        for j, p in enumerate(psis):
            cz = np.clip(px * np.sin(p) + pz * np.cos(p), 0, None)
            G[i, j] = (cz * (1 + d) / (1 + 2 * d * cz) * dO).sum() / (4 * np.pi)
    return hs, psis, G


def albedo_integrado(h, cpsi, d=0.0):
    """G(h, psi) interpolado (h en km, cpsi = cos psi)."""
    if d not in _TABLA_ALB:
        from scipy.interpolate import RegularGridInterpolator
        hs, ps, G = tabla_albedo(d=d)
        _TABLA_ALB[d] = RegularGridInterpolator((hs, ps), G, bounds_error=False, fill_value=None)
    h = np.clip(np.asarray(h, float), 200, 460)
    psi = np.arccos(np.clip(cpsi, -1, 1))
    return _TABLA_ALB[d](np.column_stack([np.broadcast_to(h, psi.shape), psi]))


def cargas(ent, t_abs, e, a=0.30, modo="completo"):
    """Factor de albedo (n,) que multiplica a S0 y factor de vista F (n,) para el IR.
    modo 'fijo': como el modelo original (F=0.33, albedo a F e).
    modo 'altitud': F(h), albedo a F(h) e.
    modo 'completo': F(h), albedo a F(h) max(cos beta cos u, 0)."""
    n = len(t_abs)
    if modo == "fijo":
        F = np.full(n, 0.33)
        return a * F * e, F
    h, beta, u, fiable = ent.en(t_abs)
    F = factor_vista(h)
    if modo == "altitud":
        return a * F * e, F
    if modo.startswith("integrado"):
        dz = float(modo.split("_d")[1]) if "_d" in modo else 0.0
        # albedo integrado sobre la Tierra visible (tabla_albedo); sin fase fiable, la media sobre la órbita
        cp = np.cos(beta) * np.cos(u)
        g = albedo_integrado(h, cp, dz)
        if not np.all(fiable):
            uu = np.linspace(0, 2 * np.pi, 73)[:-1]
            gm = np.array([albedo_integrado(hh, np.cos(bb) * np.cos(uu), dz).mean() for hh, bb in zip(h[~fiable], beta[~fiable])])
            g = g.copy(); g[~fiable] = gm
        return a * g, F
    cpsi = np.clip(np.cos(beta) * np.cos(u), 0, None)
    alb = np.where(fiable, a * F * cpsi, a * F * e * 2 / np.pi)
    return alb, F


if __name__ == "__main__":
    ev = eventos()
    ev.to_csv(CSV, index=False)
    ev["fecha"] = pd.to_datetime(ev.t_c, unit="s", utc=True)
    print(f"eclipses: {len(ev)}; con periodo propio: {ev.P_evento.notna().sum()}")
    q = ev.set_index("fecha")[["P", "h", "beta"]].resample("QS").median()
    q["P"] /= 60; q["beta"] = np.degrees(q.beta)
    print(q.round(2).to_string())
    print("F(h) de", factor_vista(ev.h.max()).round(4), "a", factor_vista(ev.h.min()).round(4))
