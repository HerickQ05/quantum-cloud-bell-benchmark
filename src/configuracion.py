"""Selección física compartida por el equipo y evidencia del criterio aplicado."""

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from itertools import pairwise
from math import isfinite

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import ejecucion
from estadistica import calibrar
from resultados import RAIZ

CARPETA = RAIZ / "configuracion"
ARCHIVO = CARPETA / "seleccion.json"


@dataclass
class Seleccion:
    """Valores comunes a ambas cuentas, sin credenciales ni sesión."""

    procesador: str
    pares: list[tuple]
    par: tuple
    cadenas: dict[int, tuple]


def leer():
    """Lee la selección publicada sin consultar IBM."""
    if not ARCHIVO.exists():
        raise FileNotFoundError(
            "Falta configuracion/seleccion.json. El archivo se genera en 00_seleccion_backend.ipynb."
        )
    try:
        datos = json.loads(ARCHIVO.read_text(encoding="utf-8"))
        return Seleccion(
            datos["procesador"],
            [tuple(p) for p in datos["pares"]],
            tuple(datos["par"]),
            {int(n): tuple(c) for n, c in datos["cadenas"].items()},
        )
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        raise ValueError(
            "Selección física inválida. El archivo JSON no tiene el formato esperado."
        ) from error


def enlaces_disponibles(backend, propiedades):
    """Excluye enlaces con qubits o compuertas 2Q marcados como defectuosos."""
    fallos = set(propiedades.faulty_qubits())
    puertas = {
        tuple(sorted(g.qubits))
        for g in propiedades.faulty_gates()
        if len(g.qubits) == 2
    }
    return {
        tuple(sorted((a, b)))
        for a, b in backend.coupling_map.get_edges()
        if a != b and a not in fallos and b not in fallos
    } - puertas


def inventario(backend):
    """Registra la calibración disponible y marca los enlaces elegibles."""
    propiedades = backend.properties()
    if propiedades is None:
        raise ValueError(
            "El procesador no ofrece calibración para seleccionar enlaces."
        )
    datos = propiedades.to_dict()
    filas = []
    for a, b in sorted(enlaces_disponibles(backend, propiedades)):
        medidas = calibrar((a, b), datos)
        errores = [medidas[k] for k in ("error_2q", "lectura_0", "lectura_1")]
        elegible = all(e is not None and isfinite(e) and 0 <= e < 1 for e in errores)
        filas.append(dict(a=a, b=b, elegible=elegible, **medidas))
    if not filas:
        raise ValueError("No hay enlaces físicos disponibles.")
    tabla = pd.DataFrame(filas)
    tabla.attrs["procesador"] = backend.name
    tabla.attrs["calibracion"] = str(datos.get("last_update_date") or "sin fecha")
    tabla.attrs["consulta_utc"] = datetime.now(UTC).isoformat()
    return tabla


def cadenas_ghz(tabla):
    """Busca caminos simples de menor suma de errores 2Q, con desempate por lectura."""
    vecinos = {}
    lecturas = {}
    for f in tabla.itertuples():
        vecinos.setdefault(f.a, {})[f.b] = f.error_2q
        vecinos.setdefault(f.b, {})[f.a] = f.error_2q
        lecturas[f.a], lecturas[f.b] = f.lectura_0, f.lectura_1
    mejores = {}

    def explorar(camino, error):
        n = len(camino)
        if n >= 3 and camino[0] < camino[-1]:
            candidato = (error, sum(lecturas[q] for q in camino), camino)
            if n not in mejores or candidato < mejores[n]:
                mejores[n] = candidato
        if n < 5:
            for q, coste in vecinos[camino[-1]].items():
                if q not in camino:
                    explorar((*camino, q), error + coste)

    for origen in vecinos:
        explorar((origen,), 0)
    if len(mejores) != 3:
        raise ValueError(
            "Falta una cadena calibrada de cinco qubits. El procesador no cumple el criterio de selección."
        )
    return {n: mejores[n][2] for n in (3, 4, 5)}


def recomendar(tabla):
    """Elige un enlace de baja lectura por quintil de error de compuerta."""
    orden = tabla[tabla.elegible].sort_values(["error_2q", "error_lectura", "a", "b"])
    if len(orden) < 5:
        raise ValueError(
            "Se necesitan cinco enlaces con errores de lectura y puerta disponibles."
        )
    pares = []
    for grupo in np.array_split(orden.index.to_numpy(), 5):
        mejor = (
            orden.loc[grupo]
            .sort_values(["error_lectura", "error_2q", "a", "b"])
            .iloc[0]
        )
        pares.append((int(mejor.a), int(mejor.b)))
    return Seleccion(tabla.attrs["procesador"], pares, pares[0], cadenas_ghz(orden))


def validar(seleccion, procesador, enlaces):
    """Impide sustituir el backend o usar mapeos incompletos o desconectados."""
    if procesador != seleccion.procesador:
        raise ValueError("El procesador no coincide con la selección compartida.")
    pares = seleccion.pares
    if (
        len(pares) != 5
        or any(len(p) != 2 for p in pares)
        or len({frozenset(p) for p in pares}) != 5
    ):
        raise ValueError("Se requieren cinco enlaces distintos.")
    if seleccion.par not in pares:
        raise ValueError("El par de E2 y E3 debe mantener la orientación de E1.")
    if set(seleccion.cadenas) != {3, 4, 5} or any(
        len(c) != n for n, c in seleccion.cadenas.items()
    ):
        raise ValueError("Se requiere una cadena por tamaño GHZ de 3, 4 y 5.")
    for camino in [*pares, *seleccion.cadenas.values()]:
        if len(set(camino)) != len(camino) or any(
            tuple(sorted(p)) not in enlaces for p in pairwise(camino)
        ):
            raise ValueError(
                f"Mapeo no disponible: {camino}. La selección requiere revisión."
            )


def preparar(modo):
    """Conserva los mapeos físicos entre sesiones. Las pruebas locales quedan aisladas."""
    if modo == "ideal":
        return None, Seleccion(
            "ideal",
            [(i, i + 1) for i in range(5)],
            (0, 1),
            {n: tuple(range(n)) for n in (3, 4, 5)},
        )
    if modo == "ruido_demo":
        backend = ejecucion.obtener_backend(modo, "")
        return backend, recomendar(inventario(backend))
    seleccion = leer()
    backend = ejecucion.obtener_backend(modo, seleccion.procesador)
    propiedades = backend.properties()
    if propiedades is None:
        raise ValueError("Sin propiedades del procesador para comprobar el mapeo.")
    validar(seleccion, backend.name, enlaces_disponibles(backend, propiedades))
    return backend, seleccion


def evidencia(tabla, seleccion):
    """Identifica en la calibración los enlaces usados por cada experimento."""
    disponibles = {(f.a, f.b) for f in tabla.itertuples() if f.elegible}
    validar(seleccion, tabla.attrs["procesador"], disponibles)
    usos = {}
    for par in seleccion.pares:
        usos[tuple(sorted(par))] = ["E1/E5"]
    usos[tuple(sorted(seleccion.par))].append("E2/E3")
    for n, camino in seleccion.cadenas.items():
        for par in pairwise(camino):
            usos.setdefault(tuple(sorted(par)), []).append(f"GHZ{n}")
    return tabla.assign(
        uso=[", ".join(usos.get((f.a, f.b), [])) for f in tabla.itertuples()]
    )


def topologia(tabla):
    """Dibuja la conectividad lógica mediante una proyección espectral."""
    nodos = sorted(set(tabla.a) | set(tabla.b))
    indice = {q: i for i, q in enumerate(nodos)}
    matriz = np.zeros((len(nodos), len(nodos)))
    for f in tabla.itertuples():
        i, j = indice[f.a], indice[f.b]
        matriz[i, j] = matriz[j, i] = 1
    _, vectores = np.linalg.eigh(np.diag(matriz.sum(axis=1)) - matriz)
    # Separar etiquetas cercanas sin depender de coordenadas privadas del chip.
    xy = vectores[:, 1:3] / np.maximum(np.ptp(vectores[:, 1:3], axis=0), 1e-9)
    xy += np.random.default_rng(23).normal(0, 0.0001, xy.shape)
    for _ in range(80):
        distancia = xy[:, None, :] - xy[None, :, :]
        norma = np.maximum(np.linalg.norm(distancia, axis=2), 1e-9)
        empuje = np.maximum(0, 0.042 - norma) / norma
        xy += 0.35 * (distancia * empuje[:, :, None]).sum(axis=1)
    fig, eje = plt.subplots(figsize=(16, 11))
    colores = {
        "Disponible": "#cbd5e1",
        "Sin calibración completa": "#777777",
        "GHZ": "#9333ea",
        "E1/E5": "#0284c7",
        "E2/E3": "#e85d04",
    }
    etiquetas = set()
    for f in tabla.itertuples():
        uso = "Disponible" if f.elegible else "Sin calibración completa"
        for marca in ("GHZ", "E1/E5", "E2/E3"):
            if marca in f.uso:
                uso = marca
        puntos = xy[[indice[f.a], indice[f.b]]]
        eje.plot(
            *puntos.T,
            color=colores[uso],
            lw=5 if f.uso else 1.5,
            label=None if uso in etiquetas else uso,
        )
        etiquetas.add(uso)
    for q, (x, y) in zip(nodos, xy, strict=True):
        eje.text(
            x,
            y,
            str(q),
            ha="center",
            va="center",
            fontsize=8,
            bbox={
                "facecolor": "white",
                "edgecolor": "#94a3b8",
                "boxstyle": "circle,pad=0.25",
            },
        )
    eje.set_title(f"{tabla.attrs['procesador']} · Conectividad y selección de enlaces")
    eje.axis("off")
    eje.legend(loc="lower right")
    fig.tight_layout()
    return fig


def guardar(tabla, seleccion):
    """Publica localmente el mapeo tras revisarlo, sin reemplazar una selección previa."""
    if seleccion.procesador.lower().startswith("fake"):
        raise ValueError("La calibración de ejemplo solo se usa para ensayar.")
    datos = evidencia(tabla, seleccion)
    CARPETA.mkdir(exist_ok=True)
    if ARCHIVO.exists():
        raise FileExistsError(
            "Ya existe una selección. Se conserva el archivo existente."
        )
    datos.to_csv(CARPETA / "enlaces.csv", index=False)
    figura = topologia(datos)
    figura.savefig(CARPETA / "topologia.png", dpi=160)
    plt.close(figura)
    contenido = {**asdict(seleccion), **tabla.attrs}
    with ARCHIVO.open("x", encoding="utf-8") as archivo:
        json.dump(contenido, archivo, ensure_ascii=False, indent=2)
        archivo.write("\n")
    return ARCHIVO
