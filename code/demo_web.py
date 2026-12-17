"""Prepara los datos de demostración de la herramienta web y los resultados de referencia en Python.

1. demo_1kunspf.csv: las 487 ventanas de E4, remuestreadas a 60 s (una muestra por minuto).
   Columnas: timestamp (s Unix), sol0..sol5 (cuentas), T0..T4 (°C, caras +X,+Y,-X,-Y,+Z), Tint (°C, OBC).
   Datos: 1KUNS-PF, Zenodo 10.5281/zenodo.4394104 (A. Rodionov), CC BY 4.0.
2. demo_referencia.csv: ajuste de cada ventana con el pipeline de Python sobre ESE MISMO fichero
   (entorno deducido de los eclipses del propio fichero), para validar la versión JavaScript.
Uso: python -I demo_web.py
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import numpy as np
import pandas as pd

SAL = AQUI.parent / "_work" / "web"
SAL.mkdir(exist_ok=True)
SUN = [f"sunSensor{i}" for i in range(6)]
TMP = [f"solarPanelTemp{i}" for i in range(5)]


def crear_demo():
    from E4_degradacion import ventanas
    trozos = []
    for w in ventanas():
        t = w["t_abs"]
        # una muestra por minuto: la más próxima a cada minuto desde el inicio de la ventana
        idx = np.unique(np.searchsorted(t, np.arange(t[0], t[-1] + 1, 60.0)).clip(0, len(t) - 1))
        d = pd.DataFrame({"timestamp": t[idx].astype(np.int64)})
        for i in range(6):
            d[f"sol{i}"] = w["sun"][idx, i].astype(int)
        for i in range(5):
            d[f"T{i}"] = np.round(w["Y"][idx, i], 1)
        d["Tint"] = np.round(w["Y"][idx, 5], 1)
        trozos.append(d)
    demo = pd.concat(trozos).drop_duplicates("timestamp").sort_values("timestamp")
    demo.to_csv(SAL / "demo_1kunspf.csv", index=False)
    return demo


if __name__ == "__main__":
    demo = crear_demo()
    print("filas", len(demo), "MB", round((SAL / "demo_1kunspf.csv").stat().st_size / 1e6, 1))
