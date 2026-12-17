"""Figuras del artículo de degradación.

  figuras/D2_sintetico.png    tasa estimada frente a la real (datos sintéticos, 10 realizaciones), con y sin entorno corregido
  figuras/D3_tendencia.png    cociente por ventana frente a la fecha en 1KUNS-PF con los tres entornos
y D_resumen.txt con los números que cita el texto.
Uso: python -I E6_figuras_degradacion.py [sigma_albedo]   (por defecto 0.065: dispersión igual a la real)
"""
import glob
import os
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

WORK = AQUI.parent / "_work"
# FIGLANG=en: D2 y D3 con rótulos en inglés en figuras/en/; no escribe D_resumen.txt
EN = os.environ.get("FIGLANG", "es").lower() == "en"
FIG = AQUI / "figuras" / "en" if EN else AQUI / "figuras"
FIG.mkdir(parents=True, exist_ok=True)
DPI = 300 if EN else 200
SIG = sys.argv[1] if len(sys.argv) > 1 else "0.065"
COL = {"fijo": "#E69F00", "altitud": "#56B4E9", "completo": "#CC79A7", "completo_sinS": "#009E73"}
NOM = {"fijo": "Entorno fijo", "altitud": "Altitud y $S(t)$", "completo": "Completo y $S(t)$"}
if EN:
    NOM = {"fijo": "Fixed environment", "altitud": "Altitude and $S(t)$", "completo": "Full and $S(t)$"}
AÑO = 365.25 * 86400
res = []


def estilo(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=8)


def pendiente(t, c):
    x = (t - t.min()) / AÑO
    return 100 * np.polyfit(x, np.log(c), 1)[0]


# ---------- D1: entorno ----------
ev = pd.read_csv(WORK / "entorno_eventos.csv")
ev["fecha"] = pd.to_datetime(ev.t_c, unit="s")
q = ev.set_index("fecha").h.resample("QS").median()
res.append("D1 altitud mediana por trimestre (km): " + ", ".join(f"{k:%Y-%m} {v:.0f}" for k, v in q.items()))
res.append(f"D1 eclipses {len(ev)}, con periodo propio {ev.P_evento.notna().sum()}, |beta| mediana {np.degrees(ev.beta).median():.1f}")

# ---------- D2: sintético ----------
ficheros = sorted(glob.glob(str(WORK / f"E5_ajustes*_a{SIG}.csv")))
filas = []
for f in ficheros:
    d = pd.read_csv(f)
    for (r, m), g in d.groupby(["tasa", "modelo"]):
        filas.append(dict(sem=f, tasa=100 * r, modelo=m, est=pendiente(g["años"].values * AÑO, g.cociente.values),
                          cv=g.cociente.std() / g.cociente.mean()))
S = pd.DataFrame(filas)
# Figura única, 2 x 2: (a)-(c) kappa simulado con r = 0, 2 y 5 %/año (una realización, entorno completo);
# (d) kappa real de 1KUNS-PF con el entorno completo. Mismos ejes, para comparar el caso real con los simulados.
UD = "%/yr" if EN else "%/año"
fig, axs = plt.subplots(2, 2, figsize=(8.5, 6.2), sharex=True, sharey=True)
axs_s = [axs[0, 0], axs[0, 1], axs[1, 0]]
axr = axs[1, 1]
YL = (0.78, 1.045)
d1 = pd.read_csv(ficheros[0]); d1 = d1[d1.modelo == "completo"]
for k, (ax, r) in enumerate(zip(axs_s, (0.0, 0.02, 0.05))):
    g = d1[np.isclose(d1.tasa, r)].sort_values("años")
    x, y = g["años"].values, g.cociente.values
    b, a = np.polyfit(x, np.log(y), 1)
    xx = np.linspace(x.min(), x.max(), 50)
    ax.plot(x, y, "o", ms=2.2, color=COL["completo"], alpha=0.22, mec="none", label="Simulated $\\kappa$ (each window)" if EN else "$\\kappa$ simulado (cada ventana)")
    ax.plot(xx, np.exp(a) * (1 + r * xx), color="k", lw=1.6, ls="--", zorder=4, label="Simulated degradation (true)" if EN else "Degradación simulada (verdadera)")
    ax.plot(xx, np.exp(a + b * xx), color="#a3326f", lw=3, zorder=3, label="Estimated trend" if EN else "Tendencia estimada")
    ax.set_title(f"({'abc'[k]}) " + ("Simulated" if EN else "Simulado") + f", r = {100*r:.0f} {UD}", fontsize=10, loc="left")
    ax.text(0.5, 0.96, (f"true {100*r:.0f} · estimated {100*b:+.1f} {UD}" if EN else
                        f"verdadera {100*r:.0f} · estimada {100*b:+.1f} {UD}"),
            transform=ax.transAxes, fontsize=8.5, ha="center", va="top", weight="bold",
            bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#a3326f", lw=1))
    ax.set_ylim(YL); ax.set_xticks([0, 0.5, 1.0])
    estilo(ax)
for a_ in (axs[0, 0], axs[1, 0]):
    a_.set_ylabel(r"$\kappa = (\alpha-\eta)/\varepsilon$", fontsize=9)
axs_s[0].legend(fontsize=7.5, frameon=False, loc="lower left", handlelength=1.8, markerscale=2.5)
# los casos sin degradación con entornos incompletos van en la tabla de tendencias del texto, no en la figura
for (m, t), g in S.groupby(["modelo", "tasa"]):
    res.append(f"D2 {m:9s} tasa {t:.0f}: estimada {g.est.mean():+.2f} sd {g.est.std():.2f} (n={len(g)}), CV medio {g.cv.mean():.3f}")

# ---------- D3: tendencia en 1KUNS-PF ----------
E = pd.read_csv(WORK / "E4_ajustes.csv")
E["fecha"] = pd.to_datetime(E.t0, unit="s")
ax = axr
g = E[E.modelo == "completo"].sort_values("t0")
x = ((g.t0 - E.t0.min()) / AÑO).values; y = g.cociente.values
b, a = np.polyfit(x, np.log(y), 1)
xx = np.linspace(x.min(), x.max(), 50)
ax.plot(x, y, "o", ms=2.2, color="0.35", alpha=0.3, mec="none", label="Real $\\kappa$ (each window)" if EN else "$\\kappa$ real (cada ventana)")
ax.plot(xx, np.exp(a + b * xx), color="#a3326f", lw=3, zorder=3, label="Estimated trend" if EN else "Tendencia estimada")
ax.set_title("(d) 1KUNS-PF, real data" if EN else "(d) 1KUNS-PF, datos reales", fontsize=10, loc="left")
ax.text(0.5, 0.96, (f"true unknown · estimated {100*b:+.1f} {UD}" if EN else
                    f"verdadera desconocida · estimada {100*b:+.1f} {UD}"),
        transform=ax.transAxes, fontsize=8.5, ha="center", va="top", weight="bold",
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#a3326f", lw=1))
ax.set_ylim(YL); ax.set_xticks([0, 0.5, 1.0])
ax.legend(fontsize=7.5, frameon=False, loc="lower left", handlelength=1.8, markerscale=2.5)
estilo(ax)
for a_ in (axs[1, 0], axs[1, 1]):
    a_.set_xlabel("Years since start" if EN else "Años desde el inicio", fontsize=9)
axr.set_facecolor("#f3f3f3")
for sp in ("left", "bottom"):
    axr.spines[sp].set_linewidth(1.4)
fig.tight_layout()
fig.savefig(FIG / "D_degradacion.png", dpi=DPI); fig.savefig(FIG / "D_degradacion.pdf")
for m, g in E.groupby("modelo", sort=False):
    res.append(f"D3 {m:9s} n {len(g)} RMSE {g.rmse_caras.median():.2f} cociente {g.cociente.median():.3f} "
               f"CV {g.cociente.std()/g.cociente.mean():.3f} tendencia {pendiente(g.t0.values, g.cociente.values):+.2f}")
w = E.pivot_table(index=["tramo", "k"], columns="modelo", values="rmse_caras")
res.append(f"D3 completo mejor que fijo en {(w.completo < w.fijo).mean():.3f} de las ventanas")
x = (E[E.modelo == "completo"].t0 - E.t0.min()) / AÑO
res.append(f"D3 desviación típica de las fechas {x.std():.3f} años, N = {len(x)}")

if EN:   # solo figuras; D_resumen.txt queda como lo deja la ejecución en español
    print("hecho (figuras en inglés)")
    sys.exit(0)

# ---------- estadística de la tendencia (todas las cifras del texto) ----------
from scipy import stats
EPS = 0.82        # emisividad de referencia: cota de Delta(alpha - eta)/año = cota de r * kappa * eps
SEMILLA = 0       # mismo generador y semilla que R1_estadistica.py: los dos dan el mismo bootstrap por meses
Z80 = 1.959964 + 0.841621   # r_min = (z_0.975 + z_0.8) SE, potencia 80 %


def boot(X, y, grupos, B=2000):
    """Bootstrap por bloques: cada llamada usa un generador nuevo con la misma semilla (reproducible)."""
    rng = np.random.default_rng(SEMILLA)
    u = np.unique(grupos); idx_g = [np.flatnonzero(grupos == v) for v in u]; out = []
    for _ in range(B):
        idx = np.concatenate([idx_g[i] for i in rng.integers(0, len(u), len(u))])
        out.append(np.linalg.lstsq(X[idx], y[idx], rcond=None)[0][1])
    return np.array(out)


for m, g in E.groupby("modelo", sort=False):
    x = ((g.t0 - E.t0.min()) / AÑO).values; y = np.log(g.cociente.values)
    X = np.c_[np.ones(len(x)), x]; Xc = np.c_[X, np.abs(g.beta.values), g.frac_sol.values]
    b = np.linalg.lstsq(X, y, rcond=None)[0][1]; bc = np.linalg.lstsq(Xc, y, rcond=None)[0][1]
    mes = g.fecha.dt.to_period("M").astype(str).values
    bt = boot(X, y, g.tramo.values); bm = boot(X, y, mes); bmc = boot(Xc, y, mes)
    ts = stats.theilslopes(y, x)
    se = bm.std(); sc = g.cociente.std() / g.cociente.mean()
    neff = (sc / (x.std() * se)) ** 2
    lo, hi = np.percentile(bm, [2.5, 97.5]); loc, hic = np.percentile(bmc, [2.5, 97.5])
    res.append(f"T {m:9s} pendiente {100*b:+.2f} | IC tramos [{100*np.percentile(bt,2.5):+.2f}, {100*np.percentile(bt,97.5):+.2f}]"
               f" | IC meses [{100*lo:+.2f}, {100*hi:+.2f}] SE {100*se:.2f} | covariables {100*bc:+.2f} IC meses [{100*loc:+.2f}, {100*hic:+.2f}]"
               f" | Theil-Sen {100*ts[0]:+.2f} | CV {sc:.3f} N {len(x)} N_ef {neff:.0f} r_min {100*Z80*se:.2f}"
               f" | cota sup %/año {100*hi:+.2f} -> D(alfa-eta)/año {hi*g.cociente.median()*EPS:.4f}")
    rho = [stats.spearmanr(g.cociente, v)[0] for v in (g.frac_sol, np.abs(g.beta), g.h)]
    res.append(f"T {m:9s} Spearman frac_sol {rho[0]:+.2f} |beta| {rho[1]:+.2f} h {rho[2]:+.2f}")
    sem = [(a, c) for a, c in (("2019-03-01", "2019-09-01"), ("2019-09-01", "2020-03-01"), ("2020-03-01", "2020-09-01"))]
    res.append(f"T {m:9s} medianas semestrales " + ", ".join(f"{g.cociente[(g.fecha >= a) & (g.fecha < c)].median():.3f}" for a, c in sem))
g = E[E.modelo == "fijo"]
f = g.cociente / g.f_sol if "f_sol" in g else None
if f is not None:
    res.append(f"T fijo dividido por S/S0 (equivale a fijo con S(t)): pendiente {pendiente(g.t0.values, f.values):+.2f}")
    gc = E[E.modelo == "completo"]
    res.append(f"T completo multiplicado por S/S0 (equivale a completo con S constante): pendiente {pendiente(gc.t0.values, (gc.cociente * gc.f_sol).values):+.2f}")
res.append(f"T fracción de ventanas con algún parámetro en su cota: {(E.en_cota > 0).mean():.2f}")
(AQUI / "D_resumen.txt").write_text("\n".join(res) + "\n", encoding="utf-8")
print("\n".join(res))
