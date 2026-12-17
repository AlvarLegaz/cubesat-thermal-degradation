"""E3 - Validación predictiva por bloques temporales (hacia delante).

Los 243 tramos continuos de >= 3 órbitas se ordenan por fecha y se dividen en 4 bloques con el
mismo número de tramos. En cada pliegue k = 1, 2, 3 se calibra con los bloques anteriores y se
predice el bloque k (nunca se usa información posterior al bloque predicho):
  - LITERATURA:         theta de la Tabla de literatura (sin calibrar).
  - CALIBRADO-SUPUESTA: mediana de los theta ajustados con actitud supuesta (E2) en entrenamiento.
  - CALIBRADO-MEDIDA:   mediana de los theta ajustados con iluminación medida (E2) en entrenamiento.
Cada tramo de prueba se simula COMPLETO (no solo 3 órbitas), sin reajustar nada, partiendo de las
temperaturas medidas en su primer registro.
Incertidumbre: conjunto de 40 juegos de theta de ventanas de entrenamiento + error residual típico
del entrenamiento -> intervalos de predicción; se mide su cobertura real.
Entrada: _work/telemetria_limpia.parquet, _work/E2_ajustes.csv
Salidas: _work/E3_resultados.csv, figuras/E3_validacion.png/.pdf, E3_resumen.txt
Uso: python -I E3_validacion.py
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent
# FIGLANG=en: solo rehace la figura, en inglés, en figuras/en/, a partir de _work/E3_resultados.csv (no recalcula
# los pliegues ni toca E3_resultados.csv / E3_resumen.txt); solo vuelve a simular el tramo del panel (a).
EN = os.environ.get("FIGLANG", "es").lower() == "en"
SALIDA = AQUI / "figuras" / "en" if EN else AQUI / "figuras"


def T(es, en):
    return en if EN else es
sys.path.insert(0, str(AQUI))

import numpy as np
import pandas as pd

from modelo_termico import NOMBRES_7, iluminacion, iluminacion_supuesta, simular_2nodos, theta_2nodos_lit
from entorno import factor_sol


def theta_1au(df):
    """theta de las ventanas con theta_alpha referido a 1 au: los ajustes de E2 usan S = S0, así que su
    theta_alpha incluye el factor (1/d^2) de la fecha de la ventana; se divide por él."""
    X = df[NOMBRES_7].values.astype(float).copy()
    X[:, 0] /= factor_sol(df.t0.values)
    return X

SUN = [f"sunSensor{i}" for i in range(6)]
TMP = [f"solarPanelTemp{i}" for i in range(5)]
P_ORB = 91 * 60
N_ENS = 40
NIVELES = [0.5, 0.8, 0.9, 0.95]
Z = {0.5: 0.674, 0.8: 1.282, 0.9: 1.645, 0.95: 1.960}


def cargar_tramos(ids):
    df = pd.read_parquet(AQUI.parent / "_work" / "telemetria_limpia.parquet")
    df = df.dropna(subset=SUN + TMP + ["obcTemp0"])
    out = {}
    for tr, g in df[df.tramo.isin(ids)].groupby("tramo"):
        out[int(tr)] = dict(t=g.timestamp.values - g.timestamp.values[0], sun=g[SUN].values.astype(float),
                            Y=np.column_stack([g[TMP].values, g.obcTemp0.values]), t0=float(g.timestamp.values[0]))
    return out


def evaluar(args):
    tr, d, modelos, ens, sig = args
    t, Y = d["t"], d["Y"]
    s_med, e = iluminacion(d["sun"])
    s_sup = iluminacion_supuesta(e)
    T0 = np.r_[Y[0, :5], Y[0, :5].mean()]
    orb = (t // P_ORB).astype(int)
    fs = factor_sol(t + d["t0"])          # irradiancia S0/d(t)^2 en todos los modelos
    filas, curvas = [], {}
    for nombre, (th, ilum) in modelos.items():
        P = simular_2nodos(t, s_med if ilum == "medida" else s_sup, e, T0, Y[0, 5], th, fs=fs)
        R = P - Y
        fila = dict(tramo=tr, modelo=nombre, horas=t[-1] / 3600,
                    rmse_caras=np.sqrt(np.mean(R[:, :5] ** 2)), rmse_elec=np.sqrt(np.mean(R[:, 5] ** 2)),
                    sesgo_caras=R[:, :5].mean(), sesgo_elec=R[:, 5].mean())
        for k in range(8):
            m = orb == k
            if m.any():
                fila[f"rmse_orb{k}"] = np.sqrt(np.mean(R[m, :5] ** 2))
        filas.append(fila)
        curvas[nombre] = P
    # conjunto: dispersión de parámetros + error residual
    E = np.stack([simular_2nodos(t, s_med, e, T0, Y[0, 5], th, fs=fs) for th in ens])      # (N, n, 6)
    centro = np.median(E, axis=0)
    sd_par = E.std(axis=0)
    sd_tot = np.sqrt(sd_par ** 2 + np.r_[[sig[0]] * 5, sig[1]] ** 2)
    cob = {}
    for q in NIVELES:
        dentro = np.abs(Y - centro) <= Z[q] * sd_tot
        cob[f"cob_caras_{q}"] = dentro[:, :5].mean()
        cob[f"cob_elec_{q}"] = dentro[:, 5].mean()
    cob["ancho90_caras"] = 2 * Z[0.9] * sd_tot[:, :5].mean()
    for f in filas:
        if f["modelo"] == "calibrado-medida":
            f.update(cob)
    return filas, (tr, curvas, centro, sd_tot)


if __name__ == "__main__":
    A = pd.read_csv(AQUI.parent / "_work" / "E2_ajustes.csv")
    M = A[A.modelo == "medida"].sort_values("t0").reset_index(drop=True)
    S = A[A.modelo == "supuesta"].set_index("tramo")
    M["bloque"] = np.repeat(np.arange(4), int(np.ceil(len(M) / 4)))[:len(M)]
    rng = np.random.default_rng(3)
    lit = theta_2nodos_lit()

    def pliegue(k):
        ent = M[M.bloque < k]
        pru = M[M.bloque == k]
        X = theta_1au(ent)
        th_med = np.median(X, axis=0)
        th_sup = np.median(theta_1au(S.loc[ent.tramo]), axis=0)
        ens = X[rng.choice(len(ent), min(N_ENS, len(ent)), replace=False)]
        sig = (ent.rmse_caras.median(), ent.rmse_elec.median())
        modelos = {"literatura": (lit, "medida"), "calibrado-supuesta": (th_sup, "supuesta"),
                   "calibrado-medida": (th_med, "medida")}
        return ent, pru, th_med, modelos, ens, sig

    if EN:
        # resultados guardados; se repiten las extracciones de rng de los pliegues 1..k para obtener el
        # mismo conjunto y se simula solo el tramo de prueba más largo (panel a)
        R = pd.read_csv(AQUI.parent / "_work" / "E3_resultados.csv")
        trl = int(R[R.modelo == "literatura"].sort_values("horas").tramo.iloc[-1])
        k_trl = int(R[R.tramo == trl].pliegue.iloc[0])
        for k in range(1, k_trl + 1):
            _, _, _, modelos, ens, sig = pliegue(k)
        tramos = cargar_tramos([trl])
        f_trl, ej_trl = evaluar((trl, tramos[trl], modelos, ens, sig))
        ejemplos = {trl: ej_trl}
        # comprobación: la simulación repetida reproduce las filas guardadas de ese tramo
        for f in f_trl:
            g = R[(R.tramo == trl) & (R.modelo == f["modelo"])].iloc[0]
            assert all(np.isclose(f[c], g[c], rtol=1e-9, atol=0) for c in f if c not in ("tramo", "modelo")), f["modelo"]
    else:
        tramos = cargar_tramos(M.tramo.tolist())
        filas, ejemplos = [], {}
        res = []
        for k in (1, 2, 3):
            ent, pru, th_med, modelos, ens, sig = pliegue(k)
            args = [(int(tr), tramos[int(tr)], modelos, ens, sig) for tr in pru.tramo]
            with ProcessPoolExecutor(max_workers=int(__import__("os").environ.get("NPROC", "12"))) as ex:
                for f, ej in ex.map(evaluar, args, chunksize=2):
                    for x in f:
                        x["pliegue"] = k
                    filas += f
                    ejemplos[ej[0]] = ej
            fe = lambda x: pd.to_datetime(x, unit="s").strftime("%Y-%m-%d")
            res.append(f"Pliegue {k}: entrenamiento {len(ent)} ventanas ({fe(ent.t0.min())} a {fe(ent.t0.max())}), "
                       f"prueba {len(pru)} tramos ({fe(pru.t0.min())} a {fe(pru.t0.max())}); "
                       f"cociente calibrado {th_med[0]/th_med[1]:.3f}")
        R = pd.DataFrame(filas)
        R.to_csv(AQUI.parent / "_work" / "E3_resultados.csv", index=False)

        # ---------- resumen ----------
        res.append("")
        res.append(f"Tramos de prueba: {R.tramo.nunique()}, {R[R.modelo=='literatura'].horas.sum():.0f} h; "
                   f"duración mediana {R[R.modelo=='literatura'].horas.median():.1f} h, máx {R.horas.max():.1f} h")
        for nombre in ("literatura", "calibrado-supuesta", "calibrado-medida"):
            x = R[R.modelo == nombre]
            res.append(f"{nombre:19s} RMSE caras {x.rmse_caras.median():.2f} [{x.rmse_caras.quantile(.25):.2f}-{x.rmse_caras.quantile(.75):.2f}]"
                       f"  elec {x.rmse_elec.median():.2f} [{x.rmse_elec.quantile(.25):.2f}-{x.rmse_elec.quantile(.75):.2f}]"
                       f"  sesgo caras {x.sesgo_caras.median():+.2f}  sesgo elec {x.sesgo_elec.median():+.2f}")
        p = R.pivot(index="tramo", columns="modelo", values="rmse_caras")
        q = R.pivot(index="tramo", columns="modelo", values="rmse_elec")
        res.append(f"calibrado-medida mejor que literatura: caras {(p['calibrado-medida'] < p['literatura']).mean():.3f}, "
                   f"electrónica {(q['calibrado-medida'] < q['literatura']).mean():.3f}")
        res.append(f"calibrado-medida mejor que calibrado-supuesta: caras {(p['calibrado-medida'] < p['calibrado-supuesta']).mean():.3f}")
        for k in (1, 2, 3):
            x = R[R.pliegue == k]
            res.append(f"  pliegue {k}: " + "  ".join(f"{m} {x[x.modelo==m].rmse_caras.median():.2f}/{x[x.modelo==m].rmse_elec.median():.2f}"
                                                      for m in ("literatura", "calibrado-supuesta", "calibrado-medida")))
        res.append("RMSE caras por órbita desde el inicio (mediana):")
        for m in ("literatura", "calibrado-supuesta", "calibrado-medida"):
            x = R[R.modelo == m]
            res.append(f"  {m:19s} " + " ".join(f"{x[f'rmse_orb{k}'].median():.2f}" for k in range(8) if f"rmse_orb{k}" in x))
        x = R[R.modelo == "calibrado-medida"]
        res.append("Cobertura de los intervalos de predicción (nominal: caras / electrónica):")
        for qq in NIVELES:
            res.append(f"  {qq:.2f}: {x[f'cob_caras_{qq}'].mean():.3f} / {x[f'cob_elec_{qq}'].mean():.3f}")
        res.append(f"Ancho medio del intervalo del 90 % en las caras: {x.ancho90_caras.mean():.1f} °C")
        (AQUI / "E3_resumen.txt").write_text("\n".join(res) + "\n", encoding="utf-8")

    # ---------- figura ----------
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    COL = {"literatura": "#9a9a9a", "calibrado-supuesta": "#e0a458", "calibrado-medida": "#1f3b5c"}
    ETQ = {"literatura": "referencia (sin calibrar)", "calibrado-supuesta": "calibrado, actitud supuesta",
           "calibrado-medida": "calibrado, iluminación medida"}
    if EN:
        ETQ = {"literatura": "Reference (uncalibrated)", "calibrado-supuesta": "Calibrated, assumed attitude",
               "calibrado-medida": "Calibrated, measured illumination"}
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.9), squeeze=False)
    # (a) tramo de prueba más largo
    trl = R[R.modelo == "literatura"].sort_values("horas").tramo.iloc[-1]
    _, curvas, centro, sd_tot = ejemplos[trl]
    d = tramos[int(trl)]
    h = d["t"] / 3600
    cara = int(np.argmax(np.ptp(d["Y"][:, :5], axis=0)))
    ax = axs[0, 0]
    sl = h < 12
    ax.fill_between(h[sl], (centro - Z[0.9] * sd_tot)[sl, cara], (centro + Z[0.9] * sd_tot)[sl, cara],
                    color=COL["calibrado-medida"], alpha=0.15, lw=0, label=T("intervalo del 90 %", "90 % interval"))
    ax.plot(h[sl], d["Y"][sl, cara], color="k", lw=1.2, label=T("medida", "Measured"))
    ax.plot(h[sl], curvas["literatura"][sl, cara], color=COL["literatura"], lw=1, ls="--", label=ETQ["literatura"])
    ax.plot(h[sl], curvas["calibrado-medida"][sl, cara], color=COL["calibrado-medida"], lw=1, ls="--",
            label=ETQ["calibrado-medida"])
    ax.set_xlabel(T("Horas desde el inicio del tramo", "Hours since start of segment")); ax.set_ylabel("T (°C)")
    ax.set_title(T("(a) Simulación fuera de muestra: cara ", "(a) Out-of-sample simulation: face ") + f"{['+X','+Y','−X','−Y','+Z'][cara]}, "
                 f"{pd.to_datetime(d['t0'], unit='s'):%Y-%m-%d} " + T("(primeras 12 h)", "(first 12 h)"), fontsize=10)
    # leyenda arriba, sin tapar las curvas
    ax.set_ylim(top=ax.get_ylim()[1] + 28)
    ax.legend(fontsize=7, frameon=False, ncol=2, loc="upper center", columnspacing=1.0, handlelength=1.6)
    # (b) RMSE
    ax = axs[0, 1]
    ms = ["literatura", "calibrado-supuesta", "calibrado-medida"]
    bp = ax.boxplot([R[R.modelo == m].rmse_caras for m in ms] + [R[R.modelo == m].rmse_elec for m in ms],
                    positions=[0, 1, 2, 4, 5, 6], widths=0.75, showfliers=False, patch_artist=True)
    for b_, m in zip(bp["boxes"], ms * 2):
        b_.set_facecolor(COL[m]); b_.set_alpha(0.8)
    ax.set_xticks([1, 5]); ax.set_xticklabels([T("Caras", "Faces"), T("Electrónica", "Electronics")])
    ax.set_ylabel(T("RMSE fuera de muestra (°C)", "Out-of-sample RMSE (°C)"))
    ax.set_title(T(f"(b) Error fuera de muestra en {R.tramo.nunique()} tramos", f"(b) Out-of-sample error over {R.tramo.nunique()} segments"), fontsize=10)
    ax.legend(bp["boxes"][:3], [ETQ[m] for m in ms], fontsize=7, frameon=False)
    for a in axs.flat:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    SALIDA.mkdir(parents=True, exist_ok=True)
    fig.savefig(SALIDA / "E3_validacion.png", dpi=300 if EN else 200)
    fig.savefig(SALIDA / "E3_validacion.pdf")
    print("hecho")
