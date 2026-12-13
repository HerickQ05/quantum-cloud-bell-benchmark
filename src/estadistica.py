"""Indicadores del piloto. Los tiempos se expresan en microsegundos."""

from math import sqrt
from statistics import mean, stdev
from warnings import catch_warnings, simplefilter

import numpy as np
from scipy.optimize import OptimizeWarning, curve_fit
from scipy.stats import t


def intervalo(valores, nombre):
    """Intervalo t bilateral para la media de repeticiones independientes."""
    valores = list(valores)
    n = len(valores)
    centro = mean(valores)
    datos = {f"n_{nombre}": n, f"media_{nombre}": centro}
    if n >= 2:
        de = stdev(valores)
        margen = t.ppf(0.975, n - 1) * de / sqrt(n)
        datos.update(
            {
                f"de_{nombre}": de,
                f"inf95_{nombre}": centro - margen,
                f"sup95_{nombre}": centro + margen,
            }
        )
    return datos


def hellinger(a, b):
    """Distancia entre histogramas normalizados sobre el mismo soporte."""
    na, nb = sum(a.values()), sum(b.values())
    return sqrt(
        sum(
            (sqrt(a.get(k, 0) / na) - sqrt(b.get(k, 0) / nb)) ** 2
            for k in a.keys() | b.keys()
        )
        / 2
    )


def calibrar(par, propiedades):
    """Extrae los datos del enlace, conservando ausencias como valores nulos."""
    datos = {}
    propiedades = propiedades or {}
    qubits = propiedades.get("qubits", [])
    factores = {"s": 1e6, "ms": 1e3, "us": 1, "µs": 1, "ns": 0.001}
    for i, q in enumerate(par):
        parametros = {v["name"]: v for v in qubits[q]} if q < len(qubits) else {}
        for nombre in ("T1", "T2"):
            p = parametros.get(nombre, {})
            factor = factores.get(p.get("unit"))
            datos[f"{nombre}_{i}_us"] = (
                p["value"] * factor if factor and p.get("value") is not None else None
            )
        datos[f"lectura_{i}"] = parametros.get("readout_error", {}).get("value")
    lecturas = [datos["lectura_0"], datos["lectura_1"]]
    datos["error_lectura"] = mean(lecturas) if None not in lecturas else None
    puertas = [
        g
        for g in propiedades.get("gates", [])
        if g["gate"] in ("cz", "cx", "ecr") and set(g["qubits"]) == set(par)
    ]
    puerta = next(
        (g for g in puertas if tuple(g["qubits"]) == tuple(par)),
        puertas[0] if puertas else {},
    )
    datos["puerta"] = puerta.get("name")
    datos["error_2q"] = next(
        (v["value"] for v in puerta.get("parameters", []) if v["name"] == "gate_error"),
        None,
    )
    return datos


def visibilidad(angulos, valores):
    """Ajusta E = c + a cos(theta) + b sin(theta) por mínimos cuadrados."""
    matriz = np.column_stack((np.ones(len(angulos)), np.cos(angulos), np.sin(angulos)))
    (c, a, b), _, rango, _ = np.linalg.lstsq(matriz, valores, rcond=None)
    if rango < 3:
        return {"estado": "Ángulos insuficientes para estimar la visibilidad"}
    return {"visibilidad": np.hypot(a, b), "offset": c, "fase_rad": np.arctan2(b, a)}


def exponencial(tiempo, amplitud, tau):
    """Modelo piloto sin desplazamiento para la ventana observada."""
    return amplitud * np.exp(-tiempo / tau)


def decaimiento(tabla):
    """Distingue el cruce observado del ajuste exponencial exploratorio."""
    tabla = tabla.sort_values("espera_us")
    x = tabla.espera_us.to_numpy()
    y = np.abs(tabla.valor.to_numpy())
    error = tabla.error_estandar.to_numpy()
    salida = {"cruce": "Sin cruce descendente observado"}
    for i in range(1, len(y)):
        if y[i - 1] > 2 >= y[i]:
            salida.update(
                cruce="Interpolación local",
                extremos_separados_95=bool(
                    y[i - 1] - 1.96 * error[i - 1] > 2 and y[i] + 1.96 * error[i] < 2
                ),
                desde_us=x[i - 1],
                hasta_us=x[i],
                cruce_us=x[i - 1]
                + (x[i] - x[i - 1]) * (y[i - 1] - 2) / (y[i - 1] - y[i]),
            )
            break
    if len(x) < 4 or y[0] - y[-1] <= 1.96 * np.hypot(error[0], error[-1]):
        return dict(salida, ajuste="Descenso insuficiente o pocos puntos")
    try:
        with catch_warnings():
            simplefilter("error", OptimizeWarning)
            parametros, cov = curve_fit(
                exponencial, x, y, p0=(y[0], max(x)), bounds=(0, np.inf)
            )
    except (RuntimeError, ValueError, OptimizeWarning) as exc:
        return dict(salida, ajuste=f"Ajuste no estimable: {exc}")
    amplitud, tau = parametros
    margen = t.ppf(0.975, len(x) - 2) * sqrt(cov[1, 1])
    salida.update(
        ajuste="Exponencial exploratoria",
        amplitud=amplitud,
        tau_us=tau,
        tau_inf95_us=max(0, tau - margen),
        tau_sup95_us=tau + margen,
        rmse=np.sqrt(np.mean((y - exponencial(x, *parametros)) ** 2)),
    )
    for i in (0, 1):
        t2 = tabla.iloc[0].get(f"T2_{i}_us")
        if t2 and np.isfinite(t2):
            salida[f"tau_sobre_T2_{i}"] = tau / t2
    return salida
