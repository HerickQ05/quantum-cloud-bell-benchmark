"""Correlaciones, resumen y archivos de evidencia por corrida."""

import csv
import json
from collections import Counter
from math import erfc, sqrt
from pathlib import Path

from estadistica import intervalo
from experimentos import CONTEXTOS

RAIZ = Path(__file__).resolve().parents[1]


def correlacion(conteos):
    """Estima el valor esperado de la paridad y su varianza de muestreo."""
    total = sum(conteos.values())
    valor = sum((-1) ** bits.count("1") * n for bits, n in conteos.items()) / total
    return valor, max(0, 1 - valor**2) / total


def marginales_chsh(filas):
    """Calcula diferencias marginales y prueba bilateral de dos proporciones."""
    conteos = [Counter() for _ in CONTEXTOS]
    for fila in filas:
        conteos[fila["contexto"]].update(fila["conteos"])
    pruebas = {}
    diferencias, valores_p = [], []
    for qubit, i, j in [(0, 0, 1), (0, 2, 3), (1, 0, 2), (1, 1, 3)]:
        n_i, n_j = sum(conteos[i].values()), sum(conteos[j].values())
        x_i = sum(n for bits, n in conteos[i].items() if bits[-1 - qubit] == "1")
        x_j = sum(n for bits, n in conteos[j].items() if bits[-1 - qubit] == "1")
        diferencia = x_i / n_i - x_j / n_j
        p = (x_i + x_j) / (n_i + n_j)
        error = sqrt(p * (1 - p) * (1 / n_i + 1 / n_j))
        diferencias.append(abs(diferencia))
        valores_p.append(erfc(abs(diferencia) / (sqrt(2) * error)) if error else 1.0)
        etiqueta = f"A{i // 2}" if qubit == 0 else f"B{i}"
        pruebas[f"delta_{etiqueta}"] = diferencia
        pruebas[f"p_{etiqueta}"] = valores_p[-1]
    return {
        **pruebas,
        "min_p": min(valores_p),
        "max_delta_p": max(diferencias),
        "p_bonferroni": min(1, 4 * min(valores_p)),
    }


def resumir(filas, e2=False):
    """Calcula CHSH, Mermin o E angular con error estandar por grupo."""
    grupos = {}
    for fila in filas:
        grupo = (
            tuple(fila["qubits"]),
            fila.get("espera_aplicada_us"),
            fila["contexto"] if e2 else None,
        )
        grupos.setdefault(grupo, {}).setdefault(fila["contexto"], []).append(fila)
    resumen = []
    for (qubits, espera, contexto), terminos in grupos.items():
        por_sublote = Counter()
        total = varianza = 0.0
        base = next(iter(terminos.values()))[0]
        for repeticiones in terminos.values():
            peso = repeticiones[0]["peso"]
            for dato in repeticiones:
                por_sublote[dato["sublote"]] += peso * dato["valor"]
            if "conteos" in repeticiones[0]:
                conteos = Counter()
                for dato in repeticiones:
                    conteos.update(dato["conteos"])
                valor, error = correlacion(conteos)
            else:
                n = len(repeticiones)
                valor = sum(dato["valor"] for dato in repeticiones) / n
                error = sum(dato["varianza"] for dato in repeticiones) / n**2
            total += peso * valor
            varianza += peso**2 * error
        resumen.append(
            {
                "qubits": str(qubits),
                "n": len(qubits),
                "espera_us": espera,
                "angulo": base.get("angulo_b") if contexto is not None else None,
                "valor": total,
                "error_estandar": sqrt(varianza),
                **intervalo(por_sublote.values(), "bins"),
            }
        )
    return resumen


def guardar(experimento, sesion, filas, metadatos, calibracion, resumen):
    """Escribe JSON y CSV vinculados por el identificador del job."""
    metadatos = {**metadatos, "sesion": sesion}
    destino = RAIZ / "data"
    modo = metadatos["modo"]
    nombre = f"{sesion}_{metadatos['condicion']}_{metadatos['job_id']}"
    for carpeta, datos in (
        ("raw", {"metadatos": metadatos, "circuitos": filas}),
        ("calibration", {"metadatos": metadatos, "propiedades": calibracion}),
    ):
        if carpeta == "calibration" and calibracion is None:
            continue
        ruta = destino / carpeta / experimento / modo / f"{nombre}.json"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(
            json.dumps(datos, indent=2, default=str) + "\n", encoding="utf-8"
        )
    ruta = destino / "processed" / experimento / modo / f"{nombre}.csv"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(resumen[0]))
        escritor.writeheader()
        escritor.writerows(resumen)
    return ruta
