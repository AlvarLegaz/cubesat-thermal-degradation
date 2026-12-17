"""Figura y resumen del Experimento 2 a partir de _work/E2_ajustes.csv.
Uso: python -I E2_figura.py
"""
import os
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
EN = os.environ.get("FIGLANG", "es").lower() == "en"   # FIGLANG=en -> figuras/en/, rótulos en inglés
SALIDA = AQUI / "figuras" / "en" if EN else AQUI / "figuras"


def T(es, en):
    return en if EN else es


EN_ILUM = {"medida": "measured illumination", "supuesta": "assumed attitude"}
sys.path.insert(0, str(AQUI))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import E2_iluminacion as E
from modelo_termico import iluminacion, iluminacion_supuesta, theta_2nodos_lit

d = pd.read_csv(AQUI.parent / "_work" / "E2_ajustes.csv")
d["fecha"] = pd.to_datetime(d.t0, unit="s")
M, S = d[d.modelo == "medida"].set_index("tramo"), d[d.modelo == "supuesta"].set_index("tramo")
LIT = theta_2nodos_lit()
COL = {"medida": "#1f3b5c", "supuesta": "#e0a458"}

# ventana representativa: la de RMSE mediano con iluminación medida
tr_rep = (M.rmse_caras - M.rmse_caras.median()).abs().idxmin()
w = next(v for v in E.ventanas() if v["tramo"] == tr_rep)
t, Y = w["t"], w["Y"]
s_med, e = iluminacion(w["sun"])
sims = {}
for nombre, s in (("medida", s_med), ("supuesta", iluminacion_supuesta(e))):
    r, R = E.ajustar_ventana(t, s, e, Y)
    sims[nombre] = R + Y
# modelo de referencia sin ajustar (Tabla 2) con la iluminación medida
sim_ref = E.modelo(E.X0, t, s_med, e, np.r_[Y[0, :5], Y[0, :5].mean()], Y[0, 5])
cara =int(np.argmax(np.ptp(Y[:, :5], axis=0)))
CARA = ["+X", "+Y", "−X", "−Y", "+Z"]

fig, axs = plt.subplots(1, 2, figsize=(10, 3.9), squeeze=False)
ax = axs[0, 0]
h = t / 3600
ecl = e == 0
b = np.flatnonzero(np.diff(np.r_[0, ecl.astype(int), 0]))
for a0, a1 in zip(b[::2], b[1::2]):
    ax.axvspan(h[a0], h[min(a1, len(h) - 1)], color="0.9", lw=0)
ax.plot(h, Y[:, cara], color="k", lw=1.4, label=T("medida", "Measured"))
ax.plot(h, sim_ref[:, cara], color="#b5443a", lw=1.1, ls=":",
        label=T("referencia, sin ajustar", "Reference, not fitted"))
print("RMSE cara", CARA[cara], "referencia", np.sqrt(np.mean((sim_ref[:, cara] - Y[:, cara])**2)),
      "ajuste medida", np.sqrt(np.mean((sims['medida'][:, cara] - Y[:, cara])**2)),
      "| RMSE caras referencia", np.sqrt(np.nanmean((sim_ref[:, :5] - Y[:, :5])**2)))
for nombre in ("medida", "supuesta"):
    ax.plot(h, sims[nombre][:, cara], color=COL[nombre], lw=1.2, ls="--",
            label=T("ajuste, iluminación medida" if nombre == "medida" else "ajuste, actitud supuesta", f"Fit, {EN_ILUM[nombre]}"))
ax.set_xlabel(T("Tiempo (h)", "Time (h)")); ax.set_ylabel("T (°C)")
ax.set_title(f"(a) {T('Ejemplo de ajuste: cara', 'Fit example: face')} {CARA[cara]}, {pd.to_datetime(w['t0'], unit='s'):%Y-%m-%d}", fontsize=10)
# leyenda en una fila arriba, sin tapar las curvas
ax.set_ylim(top=ax.get_ylim()[1] + 26)
ax.legend(fontsize=7, frameon=False, ncol=2, loc="upper center", columnspacing=1.0, handlelength=1.6)

ax = axs[0, 1]
datos = [M.rmse_caras, S.rmse_caras, M.rmse_elec, S.rmse_elec]
bp = ax.boxplot(datos, positions=[0, 1, 3, 4], widths=0.7, showfliers=False, patch_artist=True)
for p, c in zip(bp["boxes"], [COL["medida"], COL["supuesta"]] * 2):
    p.set_facecolor(c); p.set_alpha(0.75)
ax.set_xticks([0.5, 3.5]); ax.set_xticklabels([T("Caras", "Faces"), T("Electrónica", "Electronics")])
ax.set_ylabel(T("RMSE de ajuste (°C)", "Fit RMSE (°C)"))
ax.set_title(T("(b) Error de ajuste en 243 ventanas", "(b) Fit error over 243 windows"), fontsize=10)
ax.legend([bp["boxes"][0], bp["boxes"][1]], T(["iluminación medida", "actitud supuesta"], ["Measured illumination", "Assumed attitude"]), fontsize=7, frameon=False)

for a in axs.flat:
    a.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
SALIDA.mkdir(parents=True, exist_ok=True)
fig.savefig(SALIDA / "E2_iluminacion.png", dpi=300 if EN else 200)
fig.savefig(SALIDA / "E2_iluminacion.pdf")
if EN:   # el resumen solo se escribe en la ejecución en español
    print("hecho")
    sys.exit(0)


def q(x):
    return f"{x.median():.3f} [{x.quantile(.25):.3f}-{x.quantile(.75):.3f}]"


res = [f"Ventanas: {len(M)} (3 órbitas cada una), {M.fecha.min():%Y-%m-%d} a {M.fecha.max():%Y-%m-%d}",
       f"Ventana representativa: tramo {tr_rep}, cara {CARA[cara]}"]
for nombre, X in (("medida", M), ("supuesta", S)):
    res += [f"{nombre}: RMSE caras {q(X.rmse_caras)}  electrónica {q(X.rmse_elec)}",
            f"   cociente {q(X.cociente)}  CV {X.cociente.std()/X.cociente.mean():.3f}  "
            f"sd formal (log) mediana {X.sd_log_cociente.median():.4f}",
            f"   CV theta_alpha {X.theta_alpha.std()/X.theta_alpha.mean():.2f}, theta_eps {X.theta_eps.std()/X.theta_eps.mean():.2f}; "
            f"theta_alpha/lit P5-P95 {X.theta_alpha.quantile(.05)/LIT[0]:.2f}-{X.theta_alpha.quantile(.95)/LIT[0]:.2f}, "
            f"máx {X.theta_alpha.max()/LIT[0]:.1f}; ventanas con theta_alpha > 2x lit: {(X.theta_alpha > 2*LIT[0]).sum()}",
            f"   corr(cociente, fracción al sol) {np.corrcoef(X.frac_sol, X.cociente)[0,1]:+.2f}, "
            f"corr(cociente, fecha) {np.corrcoef(X.t0, X.cociente)[0,1]:+.2f}",
            f"   mediana por año: " + ", ".join(f"{k}: {v:.3f}" for k, v in X.groupby(X.fecha.dt.year).cociente.median().items()),
            f"   tau_s: mediana {X.tau_s.median():.1f} s, fracción > 10 s: {(X.tau_s > 10).mean():.2f}"]
res += [f"Iluminación medida mejor en caras: {(M.rmse_caras < S.rmse_caras).mean():.3f}; "
        f"en electrónica: {(M.rmse_elec < S.rmse_elec).mean():.3f}",
        f"Literatura (Si): cociente {LIT[0]/LIT[1]:.3f}",
        "Medianas theta (medida) / literatura: " + ", ".join(
            f"{c}={M[c].median()/l:.2f}" for c, l in zip(["theta_alpha", "theta_eps", "theta_G", "theta_Gs", "theta_Qe", "theta_Ge", "theta_Ges"], LIT))]
(AQUI / "E2_resumen.txt").write_text("\n".join(res) + "\n", encoding="utf-8")
print("hecho")
