"""Selección del backend, transpilación y ejecución local o en IBM Quantum."""

import os
from datetime import UTC, datetime
from importlib.metadata import version

import numpy as np
from dotenv import load_dotenv
from qiskit.primitives import StatevectorSampler
from qiskit.quantum_info import SparsePauliOp
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

from resultados import RAIZ, correlacion

try:
    from qiskit_aer import AerSimulator
except ModuleNotFoundError as error:
    if error.name != "qiskit_aer":
        raise
    AerSimulator = None

try:
    from qiskit_ibm_runtime import EstimatorV2, QiskitRuntimeService, SamplerV2
    from qiskit_ibm_runtime.accounts.exceptions import InvalidAccountError
    from qiskit_ibm_runtime.fake_provider import FakeTorino
except ModuleNotFoundError as error:
    if error.name != "qiskit_ibm_runtime":
        raise
    QiskitRuntimeService = None


def obtener_backend(modo, nombre):
    """Selecciona el destino y consulta IBM solo cuando corresponde."""
    if modo == "ideal":
        return None

    if modo not in ("hardware", "ruido_ibm", "ruido_demo"):
        raise ValueError(f"Modo desconocido: {modo}")

    if QiskitRuntimeService is None:
        raise RuntimeError("Instala qiskit-ibm-runtime en el entorno del notebook.")

    if modo == "ruido_demo":
        return FakeTorino()

    return servicio_ibm().backend(nombre)


def servicio_ibm():
    """Conecta con la cuenta local sin enviar circuitos."""
    if QiskitRuntimeService is None:
        raise RuntimeError("Instala qiskit-ibm-runtime en el entorno del notebook.")
    load_dotenv(RAIZ / ".env")

    token = os.getenv("IBM_QUANTUM_TOKEN")
    instancia = os.getenv("IBM_QUANTUM_INSTANCE") or None

    if token:
        servicio = QiskitRuntimeService(
            channel="ibm_quantum_platform",
            token=token,
            instance=instancia,
        )
    else:
        try:
            servicio = QiskitRuntimeService(instance=instancia)
        except InvalidAccountError as error:
            raise RuntimeError(
                "La cuenta guardada no es válida. Completa IBM_QUANTUM_TOKEN "
                "y la instancia correspondiente en el archivo .env local."
            ) from error

    return servicio


def procesadores_disponibles():
    """Lista procesadores operativos visibles para esta cuenta."""
    return sorted(b.name for b in servicio_ibm().backends(operational=True))


def confirmar_backend(modo, backend):
    """Comprueba la disponibilidad antes de preparar circuitos del experimento."""
    if modo == "ideal":
        return "Simulador local listo: StatevectorSampler."
    if modo == "ruido_demo":
        return f"Calibración de ejemplo cargada: {backend.name}. Simulación local."
    estado = backend.status()
    if not estado.operational or estado.status_msg == "internal":
        raise RuntimeError(
            f"El backend {backend.name} no está operativo: {estado.status_msg}."
        )
    if modo == "ruido_ibm":
        return f"Conexión con IBM confirmada para {backend.name}. Ejecución local con su calibración."
    return f"Conexión con IBM confirmada: {backend.name}. Trabajos en cola: {estado.pending_jobs}."


def compilar(tareas, destino, usa_trex, semilla):
    """Conserva el mapeo fisico elegido en cada circuito."""
    transpilados = []
    observables = []
    for tarea in tareas:
        circuito = tarea["circuito"]
        if usa_trex:
            circuito = circuito.remove_final_measurements(inplace=False)
        gestor = generate_preset_pass_manager(
            backend=destino,
            initial_layout=list(tarea["qubits"]),
            optimization_level=1,
            seed_transpiler=semilla,
        )
        compilado = gestor.run(circuito)
        transpilados.append(compilado)
        if usa_trex:
            observable = SparsePauliOp("Z" * circuito.num_qubits)
            observables.append(observable.apply_layout(compilado.layout))
    return transpilados, observables


def configurar_dd(primitiva, habilitado):
    """Aplica la misma secuencia DD a las dos primitivas de IBM."""
    primitiva.options.dynamical_decoupling.enable = habilitado

    if habilitado:
        primitiva.options.dynamical_decoupling.sequence_type = "XY4"


def enviar_a_ibm(backend, circuitos, observables, disparos, usa_trex, usa_dd):
    """Configura la primitiva y envía el lote al procesador."""
    if usa_trex:
        estimador = EstimatorV2(mode=backend)
        estimador.options.resilience_level = 1
        estimador.options.resilience.measure_mitigation = True
        estimador.options.default_shots = disparos
        configurar_dd(estimador, usa_dd)

        publicaciones = list(zip(circuitos, observables, strict=True))
        return estimador.run(publicaciones)

    muestreador = SamplerV2(mode=backend)
    configurar_dd(muestreador, usa_dd)
    return muestreador.run(circuitos, shots=disparos)


def ejecutar(tareas, modo, backend, disparos, semilla, condicion, cuenta=None):
    """Ejecuta la corrida y extrae una fila por circuito."""
    if not tareas or disparos < 1:
        raise ValueError("El lote debe incluir circuitos y disparos positivos.")

    if condicion not in ("crudo", "DD", "TREX", "DD_TREX"):
        raise ValueError(f"Condición desconocida: {condicion}")

    if condicion != "crudo" and modo != "hardware":
        raise ValueError("DD y TREX se comparan en hardware.")

    usa_trex = condicion in ("TREX", "DD_TREX")
    usa_dd = condicion in ("DD", "DD_TREX")
    inicio = datetime.now(UTC).isoformat()

    calibracion = None
    if backend is not None:
        propiedades = backend.properties()
        if propiedades is not None:
            calibracion = propiedades.to_dict()

    if modo == "ideal":
        circuitos = [tarea["circuito"] for tarea in tareas]
        job = StatevectorSampler(seed=np.random.default_rng(semilla)).run(
            circuitos, shots=disparos
        )
    elif modo == "hardware":
        circuitos, observables = compilar(tareas, backend, usa_trex, semilla)
        job = enviar_a_ibm(backend, circuitos, observables, disparos, usa_trex, usa_dd)
        print(f"Job IBM: {job.job_id()}", flush=True)
    else:
        if AerSimulator is None:
            raise RuntimeError("Instala qiskit-aer para simular con ruido.")
        circuitos, _ = compilar(tareas, backend, usa_trex, semilla)
        simulador = AerSimulator.from_backend(backend)
        job = simulador.run(circuitos, shots=disparos, seed_simulator=semilla)

    resultado = job.result()

    filas = []
    for i, tarea in enumerate(tareas):
        fila = {clave: valor for clave, valor in tarea.items() if clave != "circuito"}
        fila["profundidad_isa"] = circuitos[i].depth() if modo != "ideal" else None
        if usa_trex:
            pub = resultado[i]
            fila.update(
                valor=float(pub.data.evs),
                varianza=float(pub.data.stds) ** 2,
                metadatos=pub.metadata,
            )
        else:
            conteos = (
                resultado[i].data.c.get_counts()
                if modo in ("ideal", "hardware")
                else resultado.get_counts(i)
            )
            valor, varianza = correlacion(conteos)
            fila.update(conteos=conteos, valor=valor, varianza=varianza)
        filas.append(fila)
    metadatos = {
        "modo": modo,
        "condicion": condicion,
        "fecha_utc": inicio,
        "job_id": job.job_id(),
        "backend": backend.name if backend else None,
        "disparos": disparos,
        "semilla": semilla,
        "cuenta": cuenta if modo == "hardware" else None,
        "qiskit": version("qiskit"),
        "nivel_optimizacion": None if modo == "ideal" else 1,
    }
    return filas, metadatos, calibracion
