"""R4 - Revisión: identificabilidad práctica con datos reales y sintéticos.

En 60 ventanas reales (40 al azar + 20 con los theta más extremos, ajuste RK4 de E4, entorno completo)
y en las mismas ventanas con datos sintéticos sin ruido (theta de referencia), se calcula la matriz de
sensibilidades J = d(temperaturas)/d(ln theta, ln tau_s) y:
  - valores singulares (normalizados por el mayor) y número de condición
  - dirección peor determinada (vector singular menor)
  - correlaciones entre parámetros y desviación típica de ln theta y de ln kappa (Fisher, sigma = RMSE)
Perfiles de verosimilitud en 6 ventanas: se fija ln theta_alpha en una rejilla y se reajusta el resto;
se anota el aumento de la suma de cuadrados y el kappa resultante.
Salida: R4_resumen.txt
Uso: python -I R4_identificabilidad.py
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from E2_iluminacion import X0
from E4_degradacion import ventanas
from entorno import Entorno, cargas, factor_sol
from modelo_termico import NOMBRES_7, iluminacion, simular_2nodos_rk4

NOM = NOMBRES_7 + ["tau_s"]
E4 = pd.read_csv(AQUI.parent / "_work" / "E4_ajustes_rk4.csv")
C = E4[E4.modelo == "completo"].set_index(["tramo", "k"])
LO = np.r_[X0[:7] - 3, np.log(1.0)]
HI = np.r_[X0[:7] + 3, np.log(3000.0)]
ENT = None


def preparar(w):
    global ENT
    if ENT is None:
        ENT = Entorno()
    t_abs, Y = w["t_abs"], w["Y"]
    t = t_abs - t_abs[0]
    s, e = iluminacion(w["sun"])
    q_alb, F = cargas(ENT, t_abs, e, modo="completo")
    return t, s, e, Y, dict(q_alb=q_alb, F=F, fs=factor_sol(t_abs))


def sim(x, t, s, e, Y, kw):
    """x: (m, 8) en logaritmo -> (m, n, 6)."""
    x = np.atleast_2d(x)
    T0 = np.r_[Y[0, :5], Y[0, :5].mean()]
    outs = [simular_2nodos_rk4(t, s, e, T0, Y[0, 5], np.exp(xi[:7]), np.exp(xi[7]), **kw, paso_max=10.0) for xi in x]
    return np.array(outs)


def jac(x, t, s, e, Y, kw, h=1e-4):
    X = np.vstack([x] + [x + h * np.eye(8)[i] for i in range(8)])
    S = sim(X, t, s, e, Y, kw).reshape(9, -1)
    return ((S[1:] - S[0]) / h).T, S[0]


def analizar(w, x, sintetico):
    t, s, e, Y, kw = preparar(w)
    if sintetico:
        Y = sim(x, t, s, e, Y, kw)[0]
    J, y0 = jac(x, t, s, e, Y, kw)
    sv = np.linalg.svd(J, compute_uv=True)
    U, S, Vt = sv
    sig = np.sqrt(np.mean((y0 - Y.ravel()) ** 2)) if not sintetico else 1.0
    cov = sig ** 2 * np.linalg.pinv(J.T @ J)
    sd = np.sqrt(np.diag(cov))
    corr = cov / np.outer(sd, sd)
    g = np.zeros(8); g[0], g[1] = 1, -1
    sd_lk = float(np.sqrt(g @ cov @ g))
    return dict(tramo=w["tramo"], k=w["k"], sintetico=sintetico, sv=S / S[0], cond=S[0] / S[-1],
                v_menor=Vt[-1] * np.sign(Vt[-1][np.argmax(np.abs(Vt[-1]))]), sd=sd, corr_ae=corr[0, 1],
                corr_max=np.max(np.abs(corr[np.triu_indices(8, 1)])), sd_lk=sd_lk, sig=sig)


def perfil(w, x):
    t, s, e, Y, kw = preparar(w)
    filas = []
    for dl in np.linspace(-1.0, 1.0, 9):
        xa = x[0] + dl

        def res(z):
            xx = np.r_[xa, z]
            r = (sim(xx, t, s, e, Y, kw)[0] - Y).ravel()
            return np.where(np.isfinite(r), r, 1e3)
        o = least_squares(res, np.clip(x[1:], LO[1:] + 1e-9, HI[1:] - 1e-9), bounds=(LO[1:], HI[1:]), diff_step=1e-4, max_nfev=300)
        filas.append((dl, 2 * o.cost, np.exp(xa - o.x[0])))
    return w["tramo"], w["k"], filas


def tarea(arg):
    w, x, tipo = arg
    if tipo == "perfil":
        return ("perfil", perfil(w, x))
    return ("j", analizar(w, x, tipo == "sint"))


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    lth = np.log(C[NOMBRES_7]).sub(np.log(C[NOMBRES_7]).median())
    ext = lth.abs().max(axis=1).sort_values(ascending=False).index[:20].tolist()
    todos = C.index.tolist()
    alea = [todos[j] for j in rng.permutation(len(todos)) if todos[j] not in ext][:40]
    sel = set(map(tuple, alea)) | set(map(tuple, ext))
    perf = set(map(tuple, alea[:3])) | set(map(tuple, ext[:3]))
    ref = np.r_[X0[:7], np.log(100.0)]
    trabajos = []
    for w in ventanas():
        key = (w["tramo"], w["k"])
        if key not in sel:
            continue
        x = np.r_[np.log(C.loc[key, NOMBRES_7].values.astype(float)), np.log(C.loc[key, "tau_s"])]
        trabajos += [(w, x, "real"), (w, ref, "sint")]
        if key in perf:
            trabajos.append((w, x, "perfil"))
    R, P = [], []
    with ProcessPoolExecutor(max_workers=int(__import__("os").environ.get("NPROC", "12"))) as ex:
        for tipo, r in ex.map(tarea, trabajos):
            (R if tipo == "j" else P).append(r)
    d = pd.DataFrame(R)
    d["extremo"] = [(a, b) in set(map(tuple, ext)) for a, b in zip(d.tramo, d.k)]
    lin = []
    for (sint, extr), g in d.groupby(["sintetico", "extremo"]):
        sv = np.vstack(g.sv.values); sd = np.vstack(g.sd.values); vm = np.vstack(g.v_menor.values)
        lin.append(f"== {'sintético sin ruido (theta de referencia)' if sint else 'real'}, {'ventanas extremas' if extr else 'ventanas al azar'} ({len(g)})")
        lin.append("  valores singulares / mayor (mediana): " + " ".join(f"{v:.1e}" for v in np.median(sv, 0)))
        lin.append(f"  número de condición: mediana {g.cond.median():.1e}, máx {g.cond.max():.1e}")
        lin.append("  vector singular menor (mediana de |componente|): " + " ".join(f"{n.replace('theta_','')}:{v:.2f}" for n, v in zip(NOM, np.median(np.abs(vm), 0))))
        if not sint:
            lin.append("  sd de ln(param) (mediana): " + " ".join(f"{n.replace('theta_','')}:{v:.3f}" for n, v in zip(NOM, np.median(sd, 0))))
            lin.append(f"  sd ln kappa mediana {g.sd_lk.median():.4f}; corr(alpha, eps) mediana {g.corr_ae.median():.3f}; |corr| máxima mediana {g.corr_max.median():.3f}")
    lin.append("== perfiles de verosimilitud (ln theta_alpha desplazado; aumento de SC relativo al mínimo, kappa)")
    for tr, k, filas in P:
        sc0 = min(f[1] for f in filas)
        lin.append(f"  {tr}-{k}{' (extrema)' if (tr, k) in set(map(tuple, ext)) else ''}: " +
                   "; ".join(f"{dl:+.2f}: +{100*(sc/sc0-1):.1f} %, kappa {kk:.3f}" for dl, sc, kk in filas))
    (AQUI / "R4_resumen.txt").write_text("\n".join(lin) + "\n", encoding="utf-8")
    print("\n".join(lin))
