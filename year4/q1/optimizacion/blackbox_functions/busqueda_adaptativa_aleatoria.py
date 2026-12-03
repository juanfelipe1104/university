import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from api import ClienteOptimizacion


def leer_historial(funcion: int) -> list[dict]:
    historial = []
    with Path("datos/evaluaciones.jsonl").open(encoding="utf-8") as archivo:
        for linea in archivo:
            if not linea.strip():
                continue

            punto = json.loads(linea)
            if punto["n"] == funcion:
                historial.append(punto)
    return sorted(historial, key=lambda p: p["valor"])


def seleccionar_puntos_iniciales(
    historial: list[dict], cantidad: int, distancia: float
) -> list[dict]:
    elegidos = []
    for punto in historial:
        if all(
            math.dist((punto["x"], punto["y"]), (otro["x"], otro["y"])) >= distancia
            for otro in elegidos
        ):
            elegidos.append(punto)

        if len(elegidos) == cantidad:
            return elegidos

    for punto in historial:
        if punto not in elegidos:
            elegidos.append(punto)
        if len(elegidos) == cantidad:
            break

    return elegidos


def busqueda_adaptativa_aleatoria(
    cliente: ClienteOptimizacion,
    funcion: int,
    inicios: list[dict],
    evaluaciones: int,
    semilla: int,
    radio: float,
    alpha: float,
    beta: float,
) -> None:
    rng = np.random.default_rng(semilla)

    cuotas = [
        evaluaciones // len(inicios) + (i < evaluaciones % len(inicios))
        for i in range(len(inicios))
    ]

    historial = leer_historial(funcion)
    puntos_vistos = {(p["x"], p["y"]) for p in historial}

    for inicio, cuota in zip(inicios, cuotas):
        actual = np.array([inicio["x"], inicio["y"]])
        valor_actual = inicio["valor"]
        sigma = radio

        for _ in range(cuota):
            candidato = None
            for _ in range(30):
                propuesta = np.clip(actual + sigma * rng.normal(size=2), 0, 1)
                punto = (float(propuesta[0]), float(propuesta[1]))

                if punto not in puntos_vistos and not np.array_equal(propuesta, actual):
                    candidato = propuesta
                    break

            if candidato is None:
                break

            resultado = cliente.evaluar(
                funcion, float(candidato[0]), float(candidato[1])
            )

            puntos_vistos.add(punto)

            if resultado.valor < valor_actual:
                actual = candidato
                valor_actual = resultado.valor
                sigma = min(0.4, sigma * alpha)
            else:
                sigma = max(1e-5, sigma * beta)

    mejor = leer_historial(funcion)[0]

    print(
        f"Mejor resultado historico: ({mejor['x']:.10f}, {mejor['y']:.10f}) ; f = {mejor['valor']:.10g}"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--funcion", type=int, choices=range(1, 6), required=True)
    parser.add_argument("--evaluaciones", type=int, default=150)
    parser.add_argument("--inicios", type=int, default=3)
    parser.add_argument("--distancia", type=float, default=0.15)
    parser.add_argument("--radio", type=float, default=0.05)
    parser.add_argument("--alpha", type=float, default=1.2)
    parser.add_argument("--beta", type=float, default=0.9)
    parser.add_argument("--semilla", type=int, default=42)
    args = parser.parse_args()

    historial = leer_historial(args.funcion)

    inicios = seleccionar_puntos_iniciales(historial, args.inicios, args.distancia)

    cliente = ClienteOptimizacion()
    busqueda_adaptativa_aleatoria(
        cliente,
        args.funcion,
        inicios,
        args.evaluaciones,
        args.semilla,
        args.radio,
        args.alpha,
        args.beta,
    )


if __name__ == "__main__":
    main()
