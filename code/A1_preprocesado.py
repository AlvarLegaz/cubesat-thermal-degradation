"""A1 - Preprocesado de la telemetría WOD de 1KUNS-PF (Zenodo 4394104).

Qué hace:
  1. Lee wod.csv, ordena por tiempo y quita marcas de tiempo duplicadas.
  2. Marca como inválidos los valores fuera de rango o códigos de error
     (sensores solares fuera de 0-4095; temperaturas -64 y -128, que son códigos).
  3. Divide la serie en tramos continuos (hueco > 61 s = tramo nuevo).
  4. Guarda la serie limpia (_work/telemetria_limpia.parquet) y produce:
       - Tabla 1 (LaTeX): canales usados, unidades, rango y % de datos válidos.
       - Figura de cobertura temporal (muestras por día).
       - Resumen en texto (A1_resumen.txt).

Uso: python -I A1_preprocesado.py
"""
import zipfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
ZIP = RAIZ / "_data_audit" / "zenodo_1kunspf_4394104" / "wod.csv.zip"
SALIDA = RAIZ / "_work" / "telemetria_limpia.parquet"
FIG = AQUI / "figuras"
FIG.mkdir(exist_ok=True)

SUN = [f"sunSensor{i}" for i in range(6)]
TMP = [f"solarPanelTemp{i}" for i in range(6)]
GYR = ["gyroX", "gyroY", "gyroZ"]
OBC = ["obcTemp0"]
HUECO = 61  # s

# (canal, magnitud, unidad) para la Tabla 1
DESCR = ([(c, f"Sensor solar cara {i}", "cuentas ADC") for i, c in enumerate(SUN)]
         + [(c, f"Temperatura panel cara {i}", r"\si{\celsius}") for i, c in enumerate(TMP)]
         + [("obcTemp0", "Temperatura ordenador de a bordo", r"\si{\celsius}")]
         + [(c, f"Velocidad angular eje {c[-1]}", "sin verificar") for c in GYR])

with zipfile.ZipFile(ZIP) as z:
    bruto = pd.read_csv(z.open("wod.csv"), usecols=["timestamp"] + SUN + TMP + GYR + OBC)
n_bruto = len(bruto)
df = bruto.sort_values("timestamp").drop_duplicates("timestamp").reset_index(drop=True)
n_dup = n_bruto - len(df)

# --- validez por canal ---
crudo = df.copy()
# 1024 exacto aparece 24 veces solo en sunSensor1 (el resto no pasa de ~610): valor de error.
df[SUN] = df[SUN].where((df[SUN] >= 0) & (df[SUN] < 1024))
for c in TMP + OBC:
    df[c] = df[c].where(~df[c].isin([-64.0, -128.0]) & (df[c].abs() < 150))
# Cara 5: fuera de los códigos de error solo marca 0.0-0.2 °C constantes -> termómetro muerto.
df["solarPanelTemp5"] = np.nan

filas = []
for c, mag, uni in DESCR:
    v = df[c].dropna()
    filas.append((c, mag, uni, v.min() if len(v) else np.nan, v.max() if len(v) else np.nan,
                  100 * df[c].notna().mean()))

# --- tramos continuos ---
t = df.timestamp.values
df["tramo"] = np.cumsum(np.r_[0, np.diff(t) > HUECO])
dt = np.diff(t)
dur = df.groupby("tramo").timestamp.agg(lambda s: s.iloc[-1] - s.iloc[0])
P_ORB = 91 * 60
largos = dur[dur >= 3 * P_ORB]

df.to_parquet(SALIDA, index=False)

# --- Tabla 1 en LaTeX ---
lin = [r"\begin{table}[t]", r"\centering",
       r"\caption{Canales de telemetría utilizados, rango tras el filtrado y fracción de muestras válidas.}",
       r"\label{tab:canales}", r"\small",
       r"\begin{tabular}{llllr}", r"\toprule",
       r"Canal & Magnitud & Unidad & Rango válido & Válidas (\%) \\", r"\midrule"]
for c, mag, uni, lo, hi, pv in filas:
    rango = "---" if np.isnan(lo) else f"{lo:.0f} a {hi:.0f}" if "ADC" in uni else f"{lo:.1f} a {hi:.1f}"
    lin.append(rf"\texttt{{{c}}} & {mag} & {uni} & {rango} & {pv:.1f} \\")
lin += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
(AQUI / "tabla1_canales.tex").write_text("\n".join(lin) + "\n", encoding="utf-8")

# --- figura de cobertura ---
dia = pd.to_datetime(df.timestamp, unit="s", utc=True).dt.floor("D")
por_dia = dia.value_counts().sort_index()
fig, ax = plt.subplots(figsize=(7, 2.6))
ax.bar(por_dia.index, por_dia.values, width=1.0, color="#3b6ea8")
ax.axhline(86400 / 20, color="0.4", ls="--", lw=0.8)
ax.text(por_dia.index[0], 86400 / 20 * 1.03, "continuo a 20 s", fontsize=8, color="0.3")
ax.set_ylabel("Muestras por día")
ax.set_xlabel("Fecha (UTC)")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(FIG / "A1_cobertura.png", dpi=200)
fig.savefig(FIG / "A1_cobertura.pdf")

# --- resumen ---
ini, fin = (pd.to_datetime(x, unit="s", utc=True) for x in (t[0], t[-1]))
res = [
    f"Muestras en bruto: {n_bruto}",
    f"Duplicadas eliminadas: {n_dup}",
    f"Muestras finales: {len(df)}",
    f"Periodo: {ini:%Y-%m-%d} a {fin:%Y-%m-%d} ({(fin - ini).days} días)",
    f"Paso de muestreo: mediana {np.median(dt):.1f} s; % de pasos <= 21 s: {100 * (dt <= 21).mean():.1f}",
    f"Tramos continuos (hueco <= {HUECO} s): {len(dur)}",
    f"Tramos de >= 3 órbitas: {len(largos)} (duración mediana {largos.median() / 3600:.1f} h, máx {largos.max() / 3600:.1f} h)",
    f"Horas totales dentro de tramos de >= 3 órbitas: {largos.sum() / 3600:.0f}",
    f"Muestras con los 6 sensores solares y las temperaturas 0-4 válidas: "
    f"{100 * df[SUN + TMP[:5]].notna().all(axis=1).mean():.1f} %",
    "",
    "Códigos de error en temperaturas (% de muestras con -64 o -128):",
]
for c in TMP + OBC:
    res.append(f"  {c}: {100 * crudo[c].isin([-64.0, -128.0]).mean():.1f} %")
(AQUI / "A1_resumen.txt").write_text("\n".join(res) + "\n", encoding="utf-8")
print("\n".join(res))
print("\nTabla 1:")
for f in filas:
    print(f"  {f[0]:18s} {f[3]:9.1f} {f[4]:9.1f} {f[5]:6.1f} %")
