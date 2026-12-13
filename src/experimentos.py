"""Construcción de circuitos Bell y Mermin y preparación de lotes E0–E5."""

from itertools import pairwise, product
from math import lcm, pi

from qiskit import QuantumCircuit

CONTEXTOS = [(0, pi / 4), (0, -pi / 4), (pi / 2, pi / 4), (pi / 2, -pi / 4)]
COEFICIENTES_CHSH = [1, 1, 1, -1]
COEFICIENTES_MERMIN = {
    3: (0, 1, 0, -1),
    4: (-1, 1, 1, -1, -1),
    5: (-1, 0, 1, 0, -1, 0),
}
FASES_MERMIN = {3: pi / 2, 4: 3 * pi / 4, 5: pi}


def espera_aplicada(backend, espera_us):
    """Devuelve la duracion del circuito y su equivalente en microsegundos."""
    if backend is None:
        return espera_us / 1e6, "s", espera_us
    objetivo = backend.target
    alineacion = lcm(
        objetivo.granularity, objetivo.pulse_alignment, objetivo.acquire_alignment
    )
    muestras = alineacion * round(espera_us / (1e6 * objetivo.dt * alineacion))
    if espera_us > 0 and muestras == 0:
        muestras = alineacion
    return muestras, "dt", muestras * objetivo.dt * 1e6


def circuito_bell(angulo_a, angulo_b, duracion=0, unidad="s"):
    """Prepara Phi+ y mide el par en dos direcciones del plano X-Z."""
    circuito = QuantumCircuit(2, 2)
    circuito.h(0)
    circuito.cx(0, 1)

    if duracion:
        circuito.barrier()
        circuito.delay(duracion, [0, 1], unit=unidad)
        circuito.barrier()

    circuito.ry(-angulo_a, 0)
    circuito.ry(-angulo_b, 1)

    circuito.measure(range(2), range(2))
    return circuito


def circuitos_mermin(n):
    """Genera todos los terminos no nulos de Alsina y Latorre."""
    circuitos = []
    for bases in product("XY", repeat=n):
        peso = COEFICIENTES_MERMIN[n][bases.count("Y")]
        if peso == 0:
            continue
        circuito = QuantumCircuit(n, n)
        circuito.h(0)
        for qubit in range(n - 1):
            circuito.cx(qubit, qubit + 1)
        circuito.p(FASES_MERMIN[n], 0)
        for qubit, base in enumerate(bases):
            if base == "Y":
                circuito.sdg(qubit)
            circuito.h(qubit)
        circuito.measure(range(n), range(n))
        circuitos.append(("".join(bases), peso, circuito))
    return circuitos


def elegir_mapeos(backend, mapeos, ejemplos):
    """Usa ejemplos logicos en ideal y exige mapeos explicitos para IBM."""
    if backend is None:
        return mapeos or ejemplos
    if not mapeos:
        raise ValueError(
            "Introduce los qubits fisicos segun la conectividad del backend."
        )
    enlaces = {frozenset(enlace) for enlace in backend.coupling_map.get_edges()}
    for camino in mapeos:
        if len(set(camino)) != len(camino) or any(
            frozenset((a, b)) not in enlaces for a, b in pairwise(camino)
        ):
            raise ValueError(
                f"El mapeo {camino} no es una cadena de qubits conectados."
            )
    return mapeos


def configurar_mapeos_mermin(backend, tamanos, mapeos):
    """Selecciona y valida una cadena por tamaño de GHZ configurado."""
    if not tamanos or any(n not in COEFICIENTES_MERMIN for n in tamanos):
        raise ValueError("Selecciona tamaños GHZ de 3, 4 o 5 qubits.")
    if not mapeos and backend is None:
        return {n: tuple(range(n)) for n in tamanos}
    if any(len(mapeos.get(n, ())) != n for n in tamanos):
        raise ValueError(
            "Indica una cadena con el número de qubits de cada tamaño GHZ."
        )
    elegir_mapeos(backend, [mapeos[n] for n in tamanos], [])
    return {n: mapeos[n] for n in tamanos}


def tareas_bell(pares, angulos, sublotes, esperas, coeficientes, backend):
    """Construye el orden por sublote, grupo y configuracion de medicion."""
    if not pares or any(len(par) != 2 or par[0] == par[1] for par in pares):
        raise ValueError("Cada enlace debe contener dos qubits distintos.")
    if not esperas or min(esperas) < 0 or len(set(esperas)) != len(esperas):
        raise ValueError("Usa esperas no negativas y sin duplicados.")
    tiempos = [espera_aplicada(backend, t)[2] for t in esperas]
    if len(set(tiempos)) != len(esperas):
        raise ValueError("Dos esperas coinciden al ajustarlas al reloj del backend.")
    tareas = []
    for sublote, par, espera in product(range(sublotes), pares, esperas):
        duracion, unidad, espera_real = espera_aplicada(backend, espera)
        for indice, ((a, b), coeficiente) in enumerate(
            zip(angulos, coeficientes, strict=True)
        ):
            tareas.append(
                {
                    "circuito": circuito_bell(a, b, duracion, unidad),
                    "qubits": tuple(par),
                    "espera_us": espera,
                    "espera_aplicada_us": espera_real,
                    "contexto": indice,
                    "angulo_a": a,
                    "angulo_b": b,
                    "peso": coeficiente,
                    "sublote": sublote,
                }
            )
    return tareas


def tareas_mermin(mapeos, repeticiones):
    """Construye los circuitos de Mermin en los mapeos fijados."""
    tareas = []
    for n, qubits in mapeos.items():
        for sublote in range(repeticiones):
            for bases, peso, circuito in circuitos_mermin(n):
                tareas.append(
                    {
                        "circuito": circuito,
                        "qubits": tuple(qubits),
                        "n": n,
                        "contexto": bases,
                        "peso": peso,
                        "sublote": sublote,
                    }
                )
    return tareas
