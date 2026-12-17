"""Figura 1: (a) cargas térmicas sobre el satélite en órbita; (b) red térmica reducida de 8 nodos.
Salida: figuras/red_termica.png/.pdf (FIGLANG=en -> figuras/en/, rótulos en inglés).
Uso: python -I fig_red.py
"""
import os
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Wedge

AQUI = Path(__file__).resolve().parent
EN = os.environ.get("FIGLANG", "es").lower() == "en"
SALIDA = AQUI / "figuras" / "en" if EN else AQUI / "figuras"


def T(es, en):
    return en if EN else es


SOL, ALB, IR, EMI, CON, ELE = "#d99a16", "#e0b84a", "#c4452f", "#7a3b8f", "#4d5b66", "#2e7d4f"
AZUL, CELULA, MARCO = "#1f3b5c", "#25407a", "#8f99a3"
plt.rcParams.update({"font.size": 9, "mathtext.fontset": "dejavusans"})

fig, (axa, axb) = plt.subplots(1, 2, figsize=(10.4, 4.6), gridspec_kw=dict(width_ratios=[1, 1.08], wspace=0.04))
for ax in (axa, axb):
    ax.set_xlim(0, 10); ax.set_ylim(0, 8.0); ax.set_aspect("equal"); ax.axis("off")


def flecha(ax, a, b, c, lw=1.6, ls="-", estilo="-|>", ms=11, z=3, rad=0.0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=estilo, mutation_scale=ms, color=c, lw=lw, ls=ls, zorder=z,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))


def ondulada(ax, a, b, c, n=5, amp=0.09):
    a, b = np.array(a), np.array(b)
    d = b - a; L = np.hypot(*d); u = d / L; p = np.array([-u[1], u[0]])
    s = np.linspace(0, 1, 120)[:-12]
    pts = a + np.outer(s, d) + np.outer(amp * np.sin(2 * np.pi * n * s), p)
    ax.plot(pts[:, 0], pts[:, 1], color=c, lw=1.4, zorder=3)
    flecha(ax, pts[-1], b, c, lw=1.4)


# ---------------- (a) cargas sobre el satélite ----------------
ax = axa
# Tierra
ax.add_patch(Circle((5.0, -12.2), 13.6, fc="#2c5f8d", ec="none", zorder=1))
ax.add_patch(Circle((5.0, -12.2), 13.85, fc="none", ec="#9cc6e8", lw=3, alpha=0.45, zorder=1))
ax.text(5.0, 0.55, T("Tierra", "Earth"), color="white", ha="center", fontsize=10, fontweight="bold", zorder=2)
# Sol
ax.add_patch(Circle((0.95, 6.35), 0.55, fc="#ffd24a", ec="#f0a500", lw=1.2, zorder=3))
for k in range(12):
    t = 2 * np.pi * k / 12
    ax.plot([0.95 + 0.68 * np.cos(t), 0.95 + 0.86 * np.cos(t)], [6.35 + 0.68 * np.sin(t), 6.35 + 0.86 * np.sin(t)],
            color="#f0a500", lw=1.2, zorder=3)
ax.text(0.95, 5.25, T("Sol", "Sun"), ha="center", color=SOL, fontsize=9, fontweight="bold")

# CubeSat en perspectiva isométrica
c0, s = np.array([5.3, 4.0]), 1.25
ex, ey, ez = np.array([0.87, -0.5]) * s, np.array([-0.87, -0.5]) * s, np.array([0, 1.0]) * s
o = c0 - (ex + ey + ez) / 2


def cara(p0, u, v, fc, etiqueta=None):
    pts = [p0, p0 + u, p0 + u + v, p0 + v]
    ax.add_patch(Polygon(pts, closed=True, fc=MARCO, ec="#3a3f44", lw=1.0, zorder=4))
    m = 0.14
    cel = [p0 + m * u + m * v, p0 + (1 - m) * u + m * v, p0 + (1 - m) * u + (1 - m) * v, p0 + m * u + (1 - m) * v]
    ax.add_patch(Polygon(cel, closed=True, fc=fc, ec="#0f1d3d", lw=0.6, zorder=5))
    mid = [p0 + 0.5 * u + m * v, p0 + 0.5 * u + (1 - m) * v]
    ax.plot(*zip(*mid), color="#0f1d3d", lw=0.6, zorder=6)
    if etiqueta:
        g = p0 + 0.5 * u + 0.5 * v
        ax.text(*g, etiqueta, ha="center", va="center", color="white", fontsize=8, fontweight="bold", zorder=7)


cara(o + ex + ey + ez - ex - ey, ex, ey, "#2f4f94", "+Z")       # tapa
cara(o + ey, ex, ez, CELULA, "−Y")                               # frontal izquierda
cara(o + ex + ey, -ey, ez, "#1c3166", "+X")                      # frontal derecha
# antena

# radiación solar directa
for d in (-0.32, 0.0, 0.32):
    a = np.array([1.75, 5.85]) + d * np.array([0.45, 0.75])
    flecha(axa, a, a + np.array([2.05, -1.23]), SOL, lw=1.8)
ax.text(1.35, 3.75, T("radiación solar\n", "solar radiation\n") + r"$\alpha\,S\,s_i(t)$", color=SOL, fontsize=9, ha="center")
# albedo: reflejo en la Tierra
flecha(axa, (1.95, 5.55), (3.0, 1.75), ALB, lw=1.1, ls=(0, (3, 2)))
flecha(axa, (3.0, 1.75), (4.35, 3.0), ALB, lw=1.6)
ax.text(1.35, 2.2, T("albedo\n", "albedo\n") + r"$\alpha\,S\,b(t)$", color="#b88a14", fontsize=9, ha="center")
# IR terrestre
for x0 in (5.7, 6.35):
    ondulada(axa, (x0 + 0.35, 1.75), (x0 - 0.15, 2.95), IR)
ax.text(7.15, 2.1, T("IR terrestre\n", "Earth IR\n") + r"$\varepsilon\,q_{\mathrm{IR}}F(t)$", color=IR, fontsize=9, ha="left")
# emisión al espacio
for a, b in (((6.15, 5.1), (7.3, 6.15)), ((6.55, 4.45), (7.95, 5.25))):
    ondulada(axa, a, b, EMI, n=4, amp=0.07)
ax.text(7.75, 6.4, T("emisión al espacio\n", "emission to space\n") + r"$\varepsilon\,\sigma A\,T_i^4$", color=EMI, fontsize=9, ha="center")
ax.text(0.05, 7.95, T("(a) Cargas térmicas en órbita", "(a) Thermal loads in orbit"), fontsize=10.5, fontweight="bold", va="top")

# ---------------- (b) red térmica ----------------
ax = axb
cs = np.array([5.0, 4.25])          # estructura
ce = np.array([5.0, 1.05])           # electrónica
caras = [("+X", 160, 0), ("+Y", 118, 1), ("−X", 62, 2), ("−Y", 20, 3), ("+Z", -22, 4), ("−Z", 202, None)]
R = np.array([3.5, 2.3])
for nombre, ang, k in caras:
    t = np.radians(ang)
    u = np.array([np.cos(t), np.sin(t)])
    p = cs + R * u
    # conductancia cara-estructura
    ax.plot(*zip(cs + 0.8 * u, p - 0.5 * u), color=CON, lw=1.5, zorder=2)
    # cargas externas (entrante) y emisión (saliente)
    q = np.array([-u[1], u[0]])
    flecha(ax, p + 1.15 * u + 0.17 * q, p + 0.55 * u + 0.17 * q, SOL, lw=1.4, ms=8)
    flecha(ax, p + 0.55 * u - 0.17 * q, p + 1.15 * u - 0.17 * q, EMI, lw=1.4, ms=8)
    sin = k is None
    ax.add_patch(Circle(p, 0.5, fc="#eef0f2" if sin else "#dbe7f3", ec=AZUL, lw=1.4, ls="--" if sin else "-", zorder=4))
    ax.text(p[0], p[1] + 0.1, nombre, ha="center", va="center", fontsize=10, fontweight="bold", color=AZUL, zorder=5)
    ax.text(p[0], p[1] - 0.22, r"$s_6$" if sin else f"$s_{k + 1}$, $T_{k + 1}$", ha="center", va="center", fontsize=7.5,
            color="0.3", zorder=5)
# etiqueta G
t = np.radians(118); u = np.array([np.cos(t), np.sin(t)])
g = cs + 0.5 * R * u + np.array([0.25, 0.1])
ax.text(*g, r"$G$", color=CON, fontsize=10, ha="left", va="center", zorder=6,
        bbox=dict(fc="white", ec="none", pad=0.6))
# estructura
ax.add_patch(Circle(cs, 0.85, fc="#f3ead9", ec=AZUL, lw=1.4, ls="--", zorder=4))
ax.text(cs[0], cs[1] + 0.12, T("Estructura", "Structure"), ha="center", va="center", fontsize=7.5, fontweight="bold", color=AZUL, zorder=5)
ax.text(cs[0], cs[1] - 0.2, r"$T_s$", ha="center", va="center", fontsize=8, color="0.3", zorder=5)
# electrónica
ax.plot([cs[0], ce[0]], [cs[1] - 0.85, ce[1] + 0.75], color=CON, lw=1.5, zorder=2)
ax.text(cs[0] + 0.12, (cs[1] + ce[1]) / 2 - 0.1, r"$G_e$", color=CON, fontsize=10, ha="left", va="center",
        bbox=dict(fc="white", ec="none", pad=0.6))
ax.add_patch(Circle(ce, 0.75, fc="#e3f0e6", ec=AZUL, lw=1.4, zorder=4))
ax.text(ce[0], ce[1] + 0.1, T("Electrónica", "Electronics"), ha="center", va="center", fontsize=6.8, fontweight="bold", color=AZUL, zorder=5)
ax.text(ce[0], ce[1] - 0.2, r"$T_e$", ha="center", va="center", fontsize=8, color="0.3", zorder=5)
flecha(ax, (ce[0] + 1.55, ce[1]), (ce[0] + 0.8, ce[1]), ELE, lw=1.6)
ax.text(ce[0] + 1.65, ce[1], T(r"$Q$ (disipación)", r"$Q$ (dissipation)"), color=ELE, fontsize=9, va="center")
# leyenda
ly = 0.25
flecha(ax, (0.2, ly + 0.35), (0.7, ly + 0.35), SOL, lw=1.4, ms=8)
ax.text(0.8, ly + 0.35, T("cargas externas", "external loads"), fontsize=7.5, va="center")
flecha(ax, (0.2, ly), (0.7, ly), EMI, lw=1.4, ms=8)
ax.text(0.8, ly, T("emisión", "emission"), fontsize=7.5, va="center")
ax.add_patch(Circle((7.55, ly + 0.35), 0.13, fc="#dbe7f3", ec=AZUL, lw=1.1))
ax.text(7.78, ly + 0.35, T("con termistor", "with thermistor"), fontsize=7.5, va="center")
ax.add_patch(Circle((7.55, ly), 0.13, fc="#eef0f2", ec=AZUL, lw=1.1, ls="--"))
ax.text(7.78, ly, T("sin sensor de temperatura", "no temperature sensor"), fontsize=7.5, va="center")
ax.text(0.05, 7.95, T("(b) Red térmica de ocho nodos", "(b) Eight-node thermal network"), fontsize=10.5, fontweight="bold", va="top")

SALIDA.mkdir(parents=True, exist_ok=True)
fig.savefig(SALIDA / "red_termica.png", dpi=300 if EN else 220, bbox_inches="tight", pad_inches=0.05)
fig.savefig(SALIDA / "red_termica.pdf", bbox_inches="tight", pad_inches=0.05)
print("hecho")
