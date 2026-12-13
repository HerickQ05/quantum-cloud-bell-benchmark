"""Tablas por trabajo y comparaciones sobre los archivos guardados."""

import json
from collections import Counter, defaultdict
from math import cos, sqrt

import matplotlib.pyplot as plt
import pandas as pd

import estadistica as est
import resultados

COTAS = {3: 2, 4: 4, 5: 4}
IDEALES = {3: 4, 4: 8 * sqrt(2), 5: 16}


def tabla_corrida(experimento, filas, calibracion):
    """Calcula los indicadores por observable sin mezclar pares ni esperas."""
    grupos = defaultdict(list)
    for fila in filas:
        grupos[str(tuple(fila["qubits"]))].append(fila)
    resumen = resultados.resumir(filas, e2=experimento == "E2")
    for dato in resumen:
        grupo = grupos[dato["qubits"]]
        base = grupo[0]
        valor = dato["valor"]
        n = dato["n"]
        if n == 2:
            dato.update(est.calibrar(base["qubits"], calibracion))
        if experimento == "E2":
            dato["angulo_a"] = base["angulo_a"]
            dato["ideal"] = cos(base["angulo_a"] - dato["angulo"])
        else:
            dato["ideal"] = 2 * sqrt(2) if n == 2 else IDEALES[n]
            dato["limite"] = 2 if n == 2 else COTAS[n]
            dato["ventaja"] = abs(valor) / dato["limite"]
            dato["violacion_95"] = (
                abs(valor) - 1.96 * dato["error_estandar"] > dato["limite"]
            )
        dato["diferencia_ideal"] = valor - dato["ideal"]
        dato["inf95"] = valor - 1.96 * dato["error_estandar"]
        dato["sup95"] = valor + 1.96 * dato["error_estandar"]
        if experimento == "E5" and "conteos" in base:
            dato.update(resultados.marginales_chsh(grupo))
    tabla = pd.DataFrame(resumen)
    if experimento == "E1":
        for campo in ("error_2q", "error_lectura"):
            pares = tabla[[campo, "valor"]].dropna()
            if len(pares) >= 3 and pares.nunique().min() > 1:
                tabla[f"rho_{campo}"] = pares[campo].corr(
                    pares.valor, method="spearman"
                )
    if experimento == "E2":
        tabla = tabla.assign(**est.visibilidad(tabla.angulo, tabla.valor))
    if experimento == "E3":
        tabla = tabla.assign(**est.decaimiento(tabla))
    return tabla


def registrar(experimento, sesion, filas, metadatos, calibracion):
    """Persiste los datos originales antes de ejecutar los ajustes."""
    ruta = resultados.guardar(
        experimento,
        sesion,
        filas,
        metadatos,
        calibracion,
        resultados.resumir(filas, e2=experimento == "E2"),
    )
    tabla = tabla_corrida(experimento, filas, calibracion)
    tabla.to_csv(ruta, index=False)
    print(ruta)
    return tabla


def leer_corridas(experimento, modo=None):
    """Recupera datos crudos y calibraciones por identificador de trabajo."""
    raiz = resultados.RAIZ / "data"
    carpeta = raiz / "raw" / experimento
    tablas = []
    for ruta in sorted(carpeta.glob(f"{modo or '*'}/*.json")):
        datos = json.loads(ruta.read_text())
        meta = datos["metadatos"]
        filas = datos["circuitos"]
        archivo = raiz / "calibration" / experimento / ruta.parent.name / ruta.name
        cal = (
            json.loads(archivo.read_text())["propiedades"] if archivo.exists() else None
        )
        tabla = tabla_corrida(experimento, filas, cal)
        conteos = defaultdict(Counter)
        if experimento == "E5" and "conteos" in filas[0]:
            for f in filas:
                for bits, n in f["conteos"].items():
                    conteos[str(tuple(f["qubits"]))][(f["contexto"], bits)] += n
        tabla["histograma"] = [conteos.get(q) for q in tabla.qubits]
        tabla["calibracion"] = str((cal or {}).get("last_update_date") or "")
        tablas.append(tabla.assign(experimento=experimento, **meta))
    return pd.concat(tablas, ignore_index=True) if tablas else pd.DataFrame()


def deriva(modo, backend, condicion, pares, disparos, sublotes, sesiones=None):
    """Compara por par con su primera sesión y conserva el último intento."""
    tabla = leer_corridas("E5", modo)
    if tabla.empty:
        return tabla
    tabla = tabla[
        (tabla.backend.fillna("") == (backend or ""))
        & (tabla.condicion == condicion)
        & (tabla.disparos == disparos)
        & (tabla.n_bins == sublotes)
        & tabla.qubits.isin([str(tuple(p)) for p in pares])
    ]
    if sesiones is not None:
        tabla = tabla[tabla.sesion.isin(sesiones)]
    series = []
    for _, grupo in tabla.groupby("qubits"):
        grupo = (
            grupo.sort_values("fecha_utc").drop_duplicates("sesion", keep="last").copy()
        )
        inicial = grupo.iloc[0]
        if inicial.histograma:
            grupo["H_inicial"] = [
                est.hellinger(inicial.histograma, h) for h in grupo.histograma
            ]
        grupo["delta_S"] = grupo.valor - inicial.valor
        grupo["error_delta_S"] = (
            grupo.error_estandar**2 + inicial.error_estandar**2
        ) ** 0.5
        grupo.loc[grupo.index[0], "error_delta_S"] = 0
        grupo["cambio_95"] = grupo.delta_S.abs() > 1.96 * grupo.error_delta_S
        grupo["dias_lima"] = (
            pd.to_datetime(grupo.fecha_utc, utc=True)
            .dt.tz_convert("America/Lima")
            .dt.date.nunique()
        )
        grupo["sesiones_planificadas"] = (
            len(grupo) >= 4 and grupo.dias_lima.iloc[0] >= 3
        )
        series.append(grupo.assign(**est.intervalo(grupo.valor, "sesiones")))
    return (
        pd.concat(series, ignore_index=True).drop(columns="histograma")
        if series
        else pd.DataFrame()
    )


def comparar(experimento, backend, sesion):
    """Contrasta condiciones equivalentes en una sesión de un procesador."""
    tabla = leer_corridas(experimento)
    if tabla.empty:
        return tabla
    tabla = tabla[
        (tabla.sesion == sesion)
        & (tabla.backend == backend)
        & tabla.modo.isin(["hardware", "ruido_ibm"])
    ].copy()
    if tabla.empty:
        return tabla
    tabla["serie"] = tabla.condicion.where(tabla.modo == "hardware", "ruido_ibm")
    claves = ["qubits", "espera_us", "angulo", "disparos", "n_bins"]
    if "angulo_a" in tabla:
        claves.append("angulo_a")
    tabla = tabla.sort_values("fecha_utc").drop_duplicates(
        claves + ["serie"], keep="last"
    )
    for _, grupo in tabla.groupby(claves, dropna=False):
        for nombre in ("crudo", "ruido_ibm"):
            base = grupo[grupo.serie == nombre]
            if base.empty:
                continue
            ref = base.iloc[0]
            for i, fila in grupo.iterrows():
                if nombre == "ruido_ibm" and (
                    not ref.calibracion or fila.calibracion != ref.calibracion
                ):
                    continue
                tabla.loc[i, f"delta_{nombre}"] = fila.valor - ref.valor
                if fila.histograma and ref.histograma:
                    tabla.loc[i, f"H_{nombre}"] = est.hellinger(
                        fila.histograma, ref.histograma
                    )
    return tabla.drop(columns="histograma")


def graficar_comparacion(tabla):
    """Grafica valores e intervalos puntuales por condición."""
    fig, eje = plt.subplots(figsize=(9, 4))
    experimento = tabla.experimento.iloc[0]
    campo = {"E2": "angulo", "E3": "espera_us", "E4": "n"}.get(experimento, "qubits")
    ideal = tabla.sort_values(campo).drop_duplicates(campo)
    eje.plot(
        ideal[campo], ideal.ideal, linestyle="--", color="gray", label="Teoría ideal"
    )
    for etiqueta, grupo in tabla.groupby("serie"):
        grupo = grupo.sort_values(campo)
        eje.errorbar(
            grupo[campo],
            grupo.valor,
            yerr=1.96 * grupo.error_estandar,
            fmt="o",
            label=etiqueta,
        )
    eje.set(
        xlabel={
            "angulo": "Ángulo de Bob (rad)",
            "espera_us": "Espera (µs)",
            "n": "Número de qubits",
            "qubits": "Par físico",
        }[campo],
        ylabel={"E2": "E", "E4": "Mermin"}.get(experimento, "S"),
        title=experimento,
    )
    eje.legend()
    fig.tight_layout()
    return fig
