"""A2 - Asignación de sensores a caras, deducida solo de la telemetría.

(a) Caras opuestas: dos sensores en caras opuestas no pueden estar muy iluminados a la vez.
    Se mide la fracción de muestras en que ambos están en su 10 % más alto.
(b) Termómetro de cada cara: correlación entre la luz del sensor i y la temperatura del
    termómetro j, con el retardo (0-15 muestras) que la maximiza, dentro de tramos continuos.

Entrada: _work/telemetria_limpia.parquet (de A1).
Salida: figuras/A2_mapa_caras.png/.pdf y A2_resumen.txt
Uso: python -I A2_mapa_caras.py
"""
import itertools
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
df = pd.read_parquet(AQUI.parent / "_work" / "telemetria_limpia.parquet")
SUN = [f"sunSensor{i}" for i in range(6)]
TMP = [f"solarPanelTemp{i}" for i in range(5)]
df = df.dropna(subset=SUN + TMP)

# (a) co-iluminación
s = df[SUN].values
fuerte = s > np.percentile(s, 90, axis=0)
co = np.full((6, 6), np.nan)
for i, j in itertools.combinations(range(6), 2):
    co[i, j] = co[j, i] = 100 * (fuerte[:, i] & fuerte[:, j]).mean()

emparejamientos = []
def particiones(resto):
    if not resto:
        yield []
        return
    a = resto[0]
    for b in resto[1:]:
        for p in particiones([x for x in resto[1:] if x != b]):
            yield [(a, b)] + p
for p in particiones(list(range(6))):
    emparejamientos.append((sum(co[a, b] for a, b in p), p))
emparejamientos.sort()

# (b) correlación con retardo, solo dentro de tramos largos (> 300 muestras)
n = df.groupby("tramo").tramo.transform("size")
d = df[n > 300].copy()
for c in SUN + TMP:
    d[c] = d[c] - d.groupby("tramo")[c].transform("mean")
R = np.zeros((6, 5)); L = np.zeros((6, 5), int)
for lag in range(16):
    x = d.groupby("tramo")[SUN].shift(lag) if lag else d[SUN]
    ok = x.notna().all(axis=1)
    for i in range(6):
        for j in range(5):
            r = np.corrcoef(x.loc[ok, SUN[i]], d.loc[ok, TMP[j]])[0, 1]
            if r > R[i, j]:
                R[i, j], L[i, j] = r, lag
paso = np.median(np.diff(d.timestamp.values))

# figura
fig, ax = plt.subplots(1, 2, figsize=(9, 3.8), gridspec_kw={"width_ratios": [6, 5.4]})
im0 = ax[0].imshow(co, cmap="Blues", vmin=0)
ax[0].set_title("(a) Iluminación fuerte simultánea (%)", fontsize=10)
ax[0].set_xticks(range(6)); ax[0].set_yticks(range(6))
ax[0].set_xlabel("Sensor solar"); ax[0].set_ylabel("Sensor solar")
for i in range(6):
    for j in range(6):
        if i != j:
            ax[0].text(j, i, f"{co[i, j]:.1f}", ha="center", va="center", fontsize=8,
                       color="white" if co[i, j] > np.nanmax(co) * 0.6 else "black")
for a, b in emparejamientos[0][1]:
    for (p, q) in [(a, b), (b, a)]:
        ax[0].add_patch(plt.Rectangle((q - .5, p - .5), 1, 1, fill=False, ec="#c0392b", lw=2))
fig.colorbar(im0, ax=ax[0], fraction=0.046)

im1 = ax[1].imshow(R, cmap="Oranges", vmin=0, vmax=1)
ax[1].set_title("(b) Correlación luz → temperatura", fontsize=10)
ax[1].set_xticks(range(5)); ax[1].set_yticks(range(6))
ax[1].set_xlabel("Termómetro"); ax[1].set_ylabel("Sensor solar")
for i in range(6):
    for j in range(5):
        ax[1].text(j, i, f"{R[i, j]:.2f}", ha="center", va="center", fontsize=8,
                   color="white" if R[i, j] > 0.45 else "black")
fig.colorbar(im1, ax=ax[1], fraction=0.05)
fig.tight_layout()
fig.savefig(AQUI / "figuras" / "A2_mapa_caras.png", dpi=200)
fig.savefig(AQUI / "figuras" / "A2_mapa_caras.pdf")

res = ["(a) Mejores emparejamientos de caras opuestas (suma de % de co-iluminación, menor = mejor):"]
res += [f"  {p}: {sc:.2f}" for sc, p in emparejamientos[:3]]
res += ["", f"(b) Paso de muestreo en tramos largos: {paso:.0f} s",
        "Termómetro más correlacionado con cada sensor (r, retardo):"]
for i in range(6):
    j = int(np.argmax(R[i]))
    res.append(f"  sensor {i} -> termómetro {j}: r = {R[i, j]:.2f}, retardo {L[i, j]} muestras "
               f"({L[i, j] * paso / 60:.1f} min)")
(AQUI / "A2_resumen.txt").write_text("\n".join(res) + "\n", encoding="utf-8")
print("\n".join(res))
