"""Modelo térmico nodal del CubeSat 1U: 6 nodos de cara + 1 nodo interior.

Ecuación de cada cara i (Ec. eq:nodo del paper):
  C_f dT_i/dt = a_ef A S s_i(t)                 sol directo (medido por los sensores)
              + a_ef A a S F e(t)               albedo (solo con sol)
              + eps A q_IR F                    infrarrojo terrestre
              - eps sigma A T_i^4               emisión
              + G (T_int - T_i)                 conducción con el interior
Nodo interior:
  C_int dT_int/dt = Q_int + sum_i G (T_i - T_int)

s_i(t): coseno del ángulo entre el Sol y la normal de la cara, sacado de la DIRECCIÓN
del vector solar medido (pares opuestos 0-2, 1-3, 4-5), así que no se supone actitud.
e(t) = 1 con sol, 0 en eclipse.
"""
import numpy as np

SIGMA = 5.670374419e-8
S0 = 1361.0          # W/m2, constante solar
A_ALB = 0.30         # albedo terrestre medio
Q_IR = 237.0         # W/m2, IR terrestre medio
F_TIERRA = 0.33      # factor de vista medio cara-Tierra a 400 km, orientación aleatoria: (1-cos rho)/2

# Modelo "de literatura": CubeSat 1U con paneles de células de SILICIO de fabricación propia
# (Gunter's Space Page: "Silicon cell solar panel"). Valores típicos de células de Si con
# vidrio protector (Gilmore 2002, tablas de propiedades termoópticas; pendiente de verificar).
LITERATURA = dict(
    alpha=0.78,      # absortancia solar de las células de Si con vidrio
    eta=0.13,        # eficiencia de células de Si de fabricación propia (no calienta la cara)
    eps=0.82,        # emisividad (vidrio protector)
    A=0.01,          # m2, cara de 10 x 10 cm
    C_f=45.0,        # J/K, panel ~50 g x 900 J/(kg K)
    C_int=600.0,     # J/K, estructura + electrónica ~0.7 kg
    G=0.05,          # W/K, conductancia cara-interior
    Q_int=0.8,       # W, consumo medio (~95 mA a 8.3 V)
)

PARES = [(0, 2), (1, 3), (4, 5)]   # caras opuestas: +X/-X, +Y/-Y, +Z/-Z


def iluminacion(sun, umbral=122):
    """sun: (n,6) cuentas. Devuelve s (n,6) en [0,1] y e (n,) 1 con sol / 0 en eclipse."""
    v = np.stack([sun[:, a] - sun[:, b] for a, b in PARES], axis=1)
    norma = np.linalg.norm(v, axis=1)
    e = (sun.max(axis=1) >= umbral).astype(float)
    u = v / np.where(norma > 0, norma, 1)[:, None]
    s = np.zeros_like(sun, dtype=float)
    for k, (a, b) in enumerate(PARES):
        s[:, a] = np.clip(u[:, k], 0, None)
        s[:, b] = np.clip(-u[:, k], 0, None)
    return s * e[:, None], e


NOMBRES_THETA = ["theta_alpha", "theta_eps", "theta_G", "theta_Q", "theta_Gint"]


def a_theta(p=LITERATURA):
    """Parámetros físicos -> combinaciones que realmente aparecen en las ecuaciones (Ec. eq:reparam).
    theta_alpha=(alpha-eta)A/C_f, theta_eps=eps A/C_f, theta_G=G/C_f, theta_Q=Q_int/C_int, theta_Gint=G/C_int."""
    return np.array([(p["alpha"] - p["eta"]) * p["A"] / p["C_f"], p["eps"] * p["A"] / p["C_f"],
                     p["G"] / p["C_f"], p["Q_int"] / p["C_int"], p["G"] / p["C_int"]])


def simular_theta(t, s, e, T0, Tint0, th, dt=10.0, albedo=A_ALB, q_ir=Q_IR):
    """Mismo modelo escrito solo con theta (5 valores). Devuelve T (n,6), Tint (n,) en °C."""
    ta, te, tg, tq, tgi = th
    T = np.asarray(T0, float) + 273.15
    Ti = Tint0 + 273.15
    salida = np.empty((len(t), 6)); sal_int = np.empty(len(t))
    salida[0], sal_int[0] = T - 273.15, Ti - 273.15
    ir = q_ir * F_TIERRA
    for k in range(len(t) - 1):
        q_sol = ta * S0 * (s[k] + albedo * F_TIERRA * e[k])
        h = t[k + 1] - t[k]
        n = max(1, int(np.ceil(h / dt)))
        paso = h / n
        for _ in range(n):
            d = Ti - T
            T = T + paso * (q_sol + te * (ir - SIGMA * T**4) + tg * d)
            Ti = Ti + paso * (tq - tgi * d.sum())
        salida[k + 1], sal_int[k + 1] = T - 273.15, Ti - 273.15
    return salida, sal_int


def simular_rapido(t, s, e, T0, Tint0, th, tau_s=None, tq_sol=0.0):
    """Versión rápida para ajustes: un paso de Euler por muestra (dt ~20 s, estable aquí) y,
    opcionalmente, retraso de primer orden del termistor de constante tau_s (s).
    tq_sol: disipación interna adicional con sol (carga de batería, pérdidas de regulación), en K/s.
    Devuelve (n, 6): temperaturas de las 5 caras con termistor (tal como las vería el sensor) + interior."""
    ta, te, tg, tq, tgi = th
    n = len(t)
    T = np.asarray(T0, float) + 273.15
    Ti = Tint0 + 273.15
    Tf = T[:5].copy()                      # lectura del termistor
    out = np.empty((n, 6))
    out[0, :5], out[0, 5] = Tf - 273.15, Ti - 273.15
    ir = Q_IR * F_TIERRA
    q_sol = ta * S0 * (s + A_ALB * F_TIERRA * e[:, None])
    dts = np.diff(t)
    for k in range(n - 1):
        h = dts[k]
        d = Ti - T
        T = T + h * (q_sol[k] + te * (ir - SIGMA * T**4) + tg * d)
        Ti = Ti + h * (tq + tq_sol * e[k] - tgi * d.sum())
        if tau_s is None:
            Tf = T[:5]
        else:
            Tf = Tf + (1 - np.exp(-h / tau_s)) * (T[:5] - Tf)
        out[k + 1, :5], out[k + 1, 5] = Tf - 273.15, Ti - 273.15
    return out


NOMBRES_8 = ["theta_alpha", "theta_eps", "theta_G", "theta_Gs", "theta_Qe", "theta_Ge", "tau_s"]


def simular_2nodos(t, s, e, T0, Te0, th, tau_s=None, albedo=A_ALB, q_ir=Q_IR, q_alb=None, F=None, fs=None):
    """Red de 8 nodos integrada con RK4 y subpasos de 20 s (revisión; ver simular_2nodos_rk4).
    El integrador original (Euler, un paso por registro) se conserva en simular_2nodos_euler."""
    return simular_2nodos_rk4(t, s, e, T0, Te0, th, tau_s, albedo, q_ir, q_alb, F, fs, paso_max=20.0)


def simular_2nodos_euler(t, s, e, T0, Te0, th, tau_s=None, albedo=A_ALB, q_ir=Q_IR, q_alb=None, F=None, fs=None):
    """Caras (6) + estructura (marco) + electrónica (ordenador de a bordo).
      cara i:      dT_i/dt  = ta S0 (s_i + a F e) + te (q_IR F - sigma T_i^4) + tg (T_s - T_i)
      estructura:  dT_s/dt  = tgs sum_i (T_i - T_s) + tges (T_e - T_s)
      electrónica: dT_e/dt  = tqe + tge (T_s - T_e)
    con tgs = G/C_s, tqe = Q/C_e, tge = G_e/C_e, tges = G_e/C_s: el calor de la electrónica
    pasa a la estructura y de ahí a las caras y al espacio (balance de energía cerrado).
    th = (ta, te, tg, tgs, tqe, tge, tges); con 6 valores, tges = 0.
    La estructura arranca a la media de las caras.
    Devuelve (n, 6): 5 caras con termistor (con retraso tau_s si se da) + electrónica.
    Entorno variable (opcional): q_alb (n,) factor de albedo que multiplica a S0 (sustituye a
    albedo*F*e) y F (n,) factor de vista para el IR terrestre.
    fs (n,) o escalar: irradiancia solar relativa a S0 (distancia Tierra-Sol, 1/r^2); por defecto 1."""
    ta, te, tg, tgs, tqe, tge = th[:6]
    tges = th[6] if len(th) > 6 else 0.0
    n = len(t)
    T = np.asarray(T0, float) + 273.15
    Ts = T.mean()
    Te = Te0 + 273.15
    Tf = T[:5].copy()
    out = np.empty((n, 6))
    out[0, :5], out[0, 5] = Tf - 273.15, Te - 273.15
    ir = q_ir * (np.full(n, F_TIERRA) if F is None else np.asarray(F, float))
    alb = albedo * F_TIERRA * e if q_alb is None else np.asarray(q_alb, float)
    fsol = np.ones(n) if fs is None else np.broadcast_to(np.asarray(fs, float), (n,))
    q_sol = ta * S0 * fsol[:, None] * (s + alb[:, None])
    dts = np.diff(t)
    for k in range(n - 1):
        h = dts[k]
        d = Ts - T
        T = T + h * (q_sol[k] + te * (ir[k] - SIGMA * T**4) + tg * d)
        de = Te - Ts
        Te = Te + h * (tqe - tge * de)
        Ts = Ts + h * (-tgs * d.sum() + tges * de)
        Tf = T[:5] if tau_s is None else Tf + (1 - np.exp(-h / tau_s)) * (T[:5] - Tf)
        out[k + 1, :5], out[k + 1, 5] = Tf - 273.15, Te - 273.15
    return out


def simular_2nodos_rk4(t, s, e, T0, Te0, th, tau_s=None, albedo=A_ALB, q_ir=Q_IR, q_alb=None, F=None, fs=None,
                       paso_max=10.0):
    """Mismas ecuaciones que simular_2nodos, integradas con Runge-Kutta de 4.º orden y subpasos
    de como mucho paso_max segundos (entradas constantes entre registros, como en la versión Euler).
    Vectorizada: th puede ser (7,) o (m, 7) para simular m juegos de parámetros a la vez."""
    th = np.atleast_2d(np.asarray(th, float))
    m = th.shape[0]
    if th.shape[1] == 6:
        th = np.c_[th, np.zeros(m)]
    ta, te, tg, tgs, tqe, tge, tges = (th[:, i:i + 1] for i in range(7))
    n = len(t)
    T = np.repeat(np.asarray(T0, float)[None, :] + 273.15, m, 0)
    Ts = T.mean(1, keepdims=True)
    Te = np.full((m, 1), Te0 + 273.15)
    Tf = T[:, :5].copy()
    out = np.empty((m, n, 6))
    out[:, 0, :5], out[:, 0, 5] = Tf - 273.15, Te[:, 0] - 273.15
    ir = q_ir * (np.full(n, F_TIERRA) if F is None else np.asarray(F, float))
    alb = albedo * F_TIERRA * e if q_alb is None else np.asarray(q_alb, float)
    fsol = np.ones(n) if fs is None else np.broadcast_to(np.asarray(fs, float), (n,))
    q_sol = S0 * fsol[:, None] * (s + alb[:, None])

    def der(T, Ts, Te, qs, irk):
        d = Ts - T
        de = Te - Ts
        return (ta * qs + te * (irk - SIGMA * T**4) + tg * d,
                -tgs * d.sum(1, keepdims=True) + tges * de,
                tqe - tge * de)
    dts = np.diff(t)
    for k in range(n - 1):
        h = dts[k]
        ns = max(1, int(np.ceil(h / paso_max)))
        hs = h / ns
        qs, irk = q_sol[k][None, :], ir[k]
        for _ in range(ns):
            k1 = der(T, Ts, Te, qs, irk)
            k2 = der(T + hs / 2 * k1[0], Ts + hs / 2 * k1[1], Te + hs / 2 * k1[2], qs, irk)
            k3 = der(T + hs / 2 * k2[0], Ts + hs / 2 * k2[1], Te + hs / 2 * k2[2], qs, irk)
            k4 = der(T + hs * k3[0], Ts + hs * k3[1], Te + hs * k3[2], qs, irk)
            T = T + hs / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
            Ts = Ts + hs / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
            Te = Te + hs / 6 * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2])
        Tf = T[:, :5] if tau_s is None else Tf + (1 - np.exp(-h / tau_s)) * (T[:, :5] - Tf)
        out[:, k + 1, :5], out[:, k + 1, 5] = Tf - 273.15, Te[:, 0] - 273.15
    return out[0] if m == 1 else out


NOMBRES_7 = ["theta_alpha", "theta_eps", "theta_G", "theta_Gs", "theta_Qe", "theta_Ge", "theta_Ges"]
C_S, G_E = 150.0, 0.10   # J/K marco de aluminio (~0.17 kg x 900); W/K electrónica-estructura


def theta_2nodos_lit(p=LITERATURA, C_s=C_S, G_e=G_E):
    """Valores a priori del modelo de dos nodos internos (C_int se reparte en marco y electrónica)."""
    C_e = p["C_int"] - C_s
    return np.array([(p["alpha"] - p["eta"]) * p["A"] / p["C_f"], p["eps"] * p["A"] / p["C_f"],
                     p["G"] / p["C_f"], p["G"] / C_s, p["Q_int"] / C_e, G_e / C_e, G_e / C_s])


def iluminacion_supuesta(e):
    """Sin sensores solares: actitud aleatoria -> cada cara recibe de media max(cos,0) = 1/4 con sol."""
    return np.repeat(0.25 * e[:, None], 6, axis=1)


def simular(t, s, e, T0, Tint0, p=LITERATURA, dt=5.0):
    """Integra el modelo. t (n,) s; s (n,6); e (n,); T0 (6,) °C; Tint0 °C. Devuelve T (n,6), Tint (n,) en °C."""
    a_ef = p["alpha"] - p["eta"]
    A, eps, G = p["A"], p["eps"], p["G"]
    q_fija = eps * A * Q_IR * F_TIERRA
    T = np.asarray(T0, float) + 273.15
    Ti = Tint0 + 273.15
    salida = np.empty((len(t), 6)); sal_int = np.empty(len(t))
    salida[0], sal_int[0] = T - 273.15, Ti - 273.15
    for k in range(len(t) - 1):
        q_sol = a_ef * A * S0 * (s[k] + A_ALB * F_TIERRA * e[k])   # retención de orden cero entre muestras
        h = t[k + 1] - t[k]
        n = max(1, int(np.ceil(h / dt)))
        paso = h / n
        for _ in range(n):
            q_cond = G * (Ti - T)
            dT = (q_sol + q_fija - eps * SIGMA * A * T**4 + q_cond) / p["C_f"]
            dTi = (p["Q_int"] - q_cond.sum()) / p["C_int"]
            T = T + paso * dT
            Ti = Ti + paso * dTi
        salida[k + 1], sal_int[k + 1] = T - 273.15, Ti - 273.15
    return salida, sal_int
