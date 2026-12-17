"""E1 - ¿Qué parámetros se pueden sacar de los datos? (modelo de dos nodos internos, 7 theta)

(a) Simetría estructural: escalar (alpha-eta, eps, C_f, C_s, C_e, G, G_e, Q) por el mismo k deja
    igual las 7 combinaciones theta y, por tanto, las temperaturas.
(b) Recuperación sintética: datos generados con theta conocido + ruido; ajuste desde 20 arranques.
(c) Información de Fisher con distintas ventanas de datos: incertidumbre y correlaciones.
(d) Perfiles de verosimilitud de theta_alpha y theta_eps.
(e) Robustez: datos generados con un entorno distinto del supuesto (albedo, IR, retraso del sensor).

Valores "verdaderos": medianas de los ajustes reales del Experimento 2 (si existen) o literatura.
Iluminación: la medida en el tramo 25-12-2019 03:00 (3 órbitas).
Salidas: figuras/E1_identificabilidad.png/.pdf, E1_resumen.txt
Uso: python -I E1_identificabilidad.py
"""
import os
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
EN = os.environ.get("FIGLANG", "es").lower() == "en"   # FIGLANG=en -> figuras/en/, rótulos en inglés
SALIDA = AQUI / "figuras" / "en" if EN else AQUI / "figuras"


def T(es, en):
    return en if EN else es


# rótulos en inglés de las ventanas (c) y escenarios (e); las claves no cambian
EN_ETQ = {"1 órbita": "1 orbit", "3 órbitas": "3 orbits", "3 órbitas, solo sol": "3 orbits, sunlit only",
          "3 órbitas, solo eclipse": "3 orbits, eclipse only",
          "albedo 0,45 (supuesto 0,30)": "albedo 0.45 (assumed 0.30)", "IR terrestre -10 %": "Earth IR −10 %",
          "retraso del termistor 150 s": "thermistor lag 150 s"}


def L(nom):
    return EN_ETQ[nom] if EN else nom
sys.path.insert(0, str(AQUI))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import ScalarFormatter
from scipy.optimize import least_squares

from modelo_termico import LITERATURA, NOMBRES_7, iluminacion, simular_2nodos, theta_2nodos_lit

RUIDO = 0.5      # °C
P_ORB = 91 * 60
NP = 7
rng = np.random.default_rng(1)
ETQ = [r"$\theta_\alpha$", r"$\theta_\varepsilon$", r"$\theta_G$", r"$\theta_{G,s}$",
       r"$\theta_{Q}$", r"$\theta_{G,e}$", r"$\theta_{G,es}$"]

df = pd.read_parquet(AQUI.parent / "_work" / "telemetria_limpia.parquet")
SUN = [f"sunSensor{i}" for i in range(6)]
TMP = [f"solarPanelTemp{i}" for i in range(5)]
t0 = pd.Timestamp("2019-12-25 03:00", tz="UTC").timestamp()
g = df[(df.timestamp >= t0) & (df.timestamp < t0 + 3 * P_ORB)].dropna(subset=SUN + TMP + ["obcTemp0"])
t = g.timestamp.values - g.timestamp.values[0]
s, e = iluminacion(g[SUN].values)
Tm0 = g[TMP].values[0]
T0 = np.r_[Tm0, Tm0.mean()]
Te0 = g.obcTemp0.values[0]

f_e2 = AQUI.parent / "_work" / "E2_ajustes.csv"
if f_e2.exists():
    m = pd.read_csv(f_e2).query("modelo == 'medida'")
    th_v = m[NOMBRES_7].median().values
    origen = "medianas de los ajustes reales (E2)"
else:
    th_v = theta_2nodos_lit()
    origen = "literatura"
res = [f"Valores verdaderos ({origen}): " + ", ".join(f"{n}={v:.3e}" for n, v in zip(NOMBRES_7, th_v)), ""]


# ---------- (a) simetría ----------
def fisica_a_theta(p):
    return np.array([(p["alpha"] - p["eta"]) * p["A"] / p["C_f"], p["eps"] * p["A"] / p["C_f"], p["G"] / p["C_f"],
                     p["G"] / p["C_s"], p["Q"] / p["C_e"], p["G_e"] / p["C_e"], p["G_e"] / p["C_s"]])


p1 = dict(alpha=LITERATURA["alpha"], eta=LITERATURA["eta"], eps=LITERATURA["eps"], A=0.01, C_f=45.0,
          C_s=150.0, C_e=450.0, G=0.05, G_e=0.1, Q=0.8)
k = 0.5
p2 = {c: (v * k if c not in ("A",) else v) for c, v in p1.items()}
th1, th2 = fisica_a_theta(p1), fisica_a_theta(p2)
o1 = simular_2nodos(t, s, e, T0, Te0, th1)
o2 = simular_2nodos(t, s, e, T0, Te0, th2)
res += ["(a) Simetría: multiplicar alpha, eta, eps, C_f, C_s, C_e, G, G_e y Q por k=0.5",
        f"  max |theta2/theta1 - 1| = {np.abs(th2 / th1 - 1).max():.1e};  "
        f"diferencia máxima de temperatura = {np.abs(o1 - o2).max():.1e} °C", ""]


# ---------- modelo en theta ----------
def salida(lth):
    return simular_2nodos(t, s, e, T0, Te0, np.exp(lth))


Y_verd = salida(np.log(th_v))
Y_obs = Y_verd + rng.normal(0, RUIDO, Y_verd.shape)


def residuo(lth, Y=None):
    r = (salida(lth) - (Y_obs if Y is None else Y)).ravel() / RUIDO
    return np.where(np.isfinite(r), r, 1e4)


LO = np.log(th_v) - 3
HI = np.log(th_v) + 3   # RK4: sin cotas por estabilidad

# ---------- (b) recuperación sintética ----------
ajustes = []
for i in range(20):
    x0 = np.clip(np.log(th_v) + rng.uniform(-0.7, 0.7, NP), LO + 1e-6, HI - 1e-6)
    r = least_squares(residuo, x0, bounds=(LO, HI), diff_step=1e-4, max_nfev=800)
    ajustes.append(np.exp(r.x) / th_v - 1)
ajustes = np.array(ajustes)
res += ["(b) Recuperación sintética (20 arranques entre x0.5 y x2, ruido 0.5 °C): error relativo mediana / máximo"]
for j, nom in enumerate(NOMBRES_7):
    res.append(f"  {nom:11s} {100*np.median(np.abs(ajustes[:, j])):6.2f} % / {100*np.abs(ajustes[:, j]).max():6.2f} %")
cr = np.exp(np.log1p(ajustes[:, 0]) - np.log1p(ajustes[:, 1])) - 1
res += [f"  cociente     {100*np.median(np.abs(cr)):6.2f} % / {100*np.abs(cr).max():6.2f} %", ""]


# ---------- (c) Fisher por ventanas ----------
def jacobiano(lth, h=1e-3):
    J = []
    for j in range(NP):
        d = np.zeros(NP); d[j] = h
        J.append((salida(lth + d) - salida(lth - d)) / (2 * h))
    return np.stack(J, axis=-1)                           # (n, 6, NP)


J = jacobiano(np.log(th_v))
n = len(t)
ventanas = {
    "1 órbita": np.repeat((t < P_ORB)[:, None], 6, axis=1),
    "3 órbitas": np.ones((n, 6), bool),
    "3 órbitas, solo sol": np.repeat((e == 1)[:, None], 6, axis=1),
    "3 órbitas, solo eclipse": np.repeat((e == 0)[:, None], 6, axis=1),
}
fisher = {}
res.append("(c) Incertidumbre relativa (1 sigma, %), por ventana; incertidumbre del cociente")
for nom, msk in ventanas.items():
    Jm = J[msk] / RUIDO
    F = Jm.T @ Jm
    cov = np.linalg.pinv(F)
    sd = np.sqrt(np.diag(cov))
    corr = cov / np.outer(sd, sd)
    sdc = np.sqrt(cov[0, 0] + cov[1, 1] - 2 * cov[0, 1])
    fisher[nom] = (sd, corr, np.linalg.cond(F), sdc)
    res.append(f"  {nom:24s} " + "  ".join(f"{NOMBRES_7[j][6:]}={100*sd[j]:.2g}" for j in range(NP))
               + f"  | cociente={100*sdc:.2g}  corr(a,e)={corr[0,1]:+.3f}  cond={np.linalg.cond(F):.1e}")
res.append("")
Jm = J.reshape(-1, NP) / RUIDO
val, vec = np.linalg.eigh(Jm.T @ Jm)
res.append("(c2) Direcciones propias de Fisher, 3 órbitas (de peor a mejor determinada):")
for q in range(NP):
    v = vec[:, q] * np.sign(vec[np.argmax(np.abs(vec[:, q])), q])
    res.append(f"  sigma={100/np.sqrt(val[q]):.3g} %  " + " ".join(f"{NOMBRES_7[j][6:]}:{v[j]:+.2f}" for j in range(NP)))
res.append("")

# ---------- (e) robustez ----------
lag = 150.0
escenarios = {
    "albedo 0,45 (supuesto 0,30)": simular_2nodos(t, s, e, T0, Te0, th_v, albedo=0.45),
    "IR terrestre -10 %": simular_2nodos(t, s, e, T0, Te0, th_v, q_ir=0.9 * 237.0),
    f"retraso del termistor {lag:.0f} s": simular_2nodos(t, s, e, T0, Te0, th_v, tau_s=lag),
}
sesgos = {}
res.append("(e) Sesgo de los parámetros ajustados cuando el entorno real difiere del supuesto (%):")
for nom, Yv in escenarios.items():
    Yo = Yv + rng.normal(0, RUIDO, Yv.shape)
    r = least_squares(residuo, np.log(th_v), args=(Yo,), bounds=(LO, HI), diff_step=1e-4, max_nfev=800)
    b = np.exp(r.x) / th_v - 1
    bc = np.exp(r.x[0] - r.x[1]) / (th_v[0] / th_v[1]) - 1
    sesgos[nom] = np.r_[b, bc]
    rmse = np.sqrt(np.mean((salida(r.x) - Yo) ** 2))
    res.append(f"  {nom:30s} " + "  ".join(f"{NOMBRES_7[j][6:]}={100*b[j]:+.1f}" for j in range(NP))
               + f"  | cociente={100*bc:+.1f}  | RMSE ajuste {rmse:.2f} °C")
res.append("")

# ---------- (d) perfiles ----------
rejilla = np.linspace(-0.02, 0.02, 13)
perfiles = {}
for j in (0, 1):
    chi = []
    x_ini = np.delete(np.log(th_v), j)
    for dlt in rejilla:
        fijo = np.log(th_v[j]) + dlt
        r = least_squares(lambda x: residuo(np.insert(x, j, fijo)), x_ini,
                          bounds=(np.delete(LO, j), np.delete(HI, j)), diff_step=1e-4, max_nfev=800)
        chi.append(2 * r.cost)
        x_ini = r.x
    perfiles[j] = np.array(chi) - min(chi)
    dentro = rejilla[perfiles[j] < 3.84]
    res.append(f"(d) Perfil {NOMBRES_7[j]}: intervalo 95 % ≈ [{100*(np.exp(dentro.min())-1):+.2f} %, "
               f"{100*(np.exp(dentro.max())-1):+.2f} %]")

# ---------- figura ----------
fig, axs = plt.subplots(2, 2, figsize=(10, 7.6))
axs = axs.ravel()
sd, corr, _, _ = fisher["3 órbitas"]
im = axs[0].imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
axs[0].set_xticks(range(NP)); axs[0].set_xticklabels(ETQ, fontsize=7)
axs[0].set_yticks(range(NP)); axs[0].set_yticklabels(ETQ, fontsize=7)
for a in range(NP):
    for b in range(NP):
        axs[0].text(b, a, f"{corr[a, b]:.2f}", ha="center", va="center", fontsize=6,
                    color="white" if abs(corr[a, b]) > 0.6 else "black")
axs[0].set_title(T("(a) Correlación (3 órbitas)", "(a) Correlation (3 orbits)"), fontsize=10)
fig.colorbar(im, ax=axs[0], fraction=0.046)

colores = ["#9bb7d4", "#1f3b5c", "#e0a458", "#5b8e7d"]
etq_c = ETQ + [r"$\theta_\alpha/\theta_\varepsilon$"]
for q, (nom, (sd, _, _, sdc)) in enumerate(fisher.items()):
    axs[1].bar(np.arange(NP + 1) + (q - 1.5) * 0.2, 100 * np.r_[sd, sdc], 0.2, label=L(nom), color=colores[q])
axs[1].set_yscale("log")
axs[1].set_xticks(range(NP + 1)); axs[1].set_xticklabels(etq_c, fontsize=7)
axs[1].set_ylabel(T("Incertidumbre relativa (%)", "Relative uncertainty (%)"))
axs[1].set_title(T("(b) Incertidumbre según los datos usados", "(b) Uncertainty vs. data used"), fontsize=10)
axs[1].legend(fontsize=7, frameon=False)
axs[1].yaxis.set_major_formatter(ScalarFormatter())
axs[1].tick_params(axis="y", which="both", labelsize=7)

for j, c in ((0, "#d1495b"), (1, "#1f3b5c")):
    axs[2].plot(100 * (np.exp(rejilla) - 1), perfiles[j], "o-", ms=3, color=c, label=ETQ[j])
axs[2].axhline(3.84, color="0.5", ls="--", lw=0.8)
axs[2].text(100 * rejilla[0], 4.3, T("umbral 95 %", "95 % threshold"), fontsize=7, color="0.4")
axs[2].set_ylim(0, 20)
axs[2].set_xlabel(T("Desviación respecto al valor verdadero (%)", "Deviation from true value (%)"))
axs[2].set_ylabel(r"$\Delta\chi^2$")
axs[2].set_title(T("(c) Perfiles de verosimilitud", "(c) Likelihood profiles"), fontsize=10)
axs[2].legend(fontsize=8, frameon=False)

for q, (nom, b) in enumerate(sesgos.items()):
    axs[3].bar(np.arange(NP + 1) + (q - 1) * 0.27, 100 * b, 0.27, label=L(nom), color=colores[q + 1])
axs[3].axhline(0, color="0.5", lw=0.8)
axs[3].set_xticks(range(NP + 1)); axs[3].set_xticklabels(etq_c, fontsize=7)
axs[3].set_ylabel(T("Sesgo del ajuste (%)", "Fit bias (%)"))
axs[3].set_title(T("(d) Sesgo con errores de modelo", "(d) Bias under model errors"), fontsize=10)
axs[3].legend(fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
for ax in axs[1:]:
    ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
SALIDA.mkdir(parents=True, exist_ok=True)
fig.savefig(SALIDA / "E1_identificabilidad.png", dpi=300 if EN else 200)
fig.savefig(SALIDA / "E1_identificabilidad.pdf")

if not EN:   # el resumen solo se escribe en la ejecución en español
    (AQUI / "E1_resumen.txt").write_text("\n".join(res) + "\n", encoding="utf-8")
print("hecho")
