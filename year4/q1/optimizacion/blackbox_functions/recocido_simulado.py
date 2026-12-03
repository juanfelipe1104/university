import argparse
import json
import math

import numpy as np
from api import ClienteOptimizacion


def mejor_historico(ruta, funcion: int) -> dict:
    mejor = None
    with ruta.open(encoding="utf-8") as archivo:
        for linea in archivo:
            if not linea.strip():
                continue
            punto = json.loads(linea)
            if punto["n"] == funcion and (
                mejor is None or punto["valor"] < mejor["valor"]
            ):
                mejor = punto
    if mejor is None:
        raise ValueError(f"No hay evaluaciones históricas de la función {funcion}.")
    return mejor


def recocido_simulado(
    cliente: ClienteOptimizacion,
    funcion: int,
    evaluaciones: int,
    semilla: int,
    salto: float,
    temperatura: float,
    gamma: float,
) -> None:
    rng = np.random.default_rng(semilla)
    inicio = mejor_historico(cliente.registro, funcion)
    actual = np.array([inicio["x"], inicio["y"]], dtype=float)
    valor_actual = float(inicio["valor"])
    mejor = actual.copy()
    mejor_valor = valor_actual
    aceptados_peores = 0

    print(f"Inicio: {tuple(actual)}; f = {valor_actual:.10g}")

    for paso in range(evaluaciones):
        propuesta = np.clip(actual + rng.uniform(-salto, salto, size=2), 0, 1)
        resultado = cliente.evaluar(funcion, float(propuesta[0]), float(propuesta[1]))
        diferencia = resultado.valor - valor_actual

        if diferencia <= 0 or rng.random() < math.exp(-diferencia / temperatura):
            if diferencia > 0:
                aceptados_peores += 1
            actual = propuesta
            valor_actual = resultado.valor

        if valor_actual < mejor_valor:
            mejor = actual.copy()
            mejor_valor = valor_actual

        temperatura *= gamma

        if (paso + 1) % 10 == 0 or paso + 1 == evaluaciones:
            print(
                f"Propuestas: {paso + 1}/{evaluaciones}; mejor f = {mejor_valor:.10g}"
            )

    print(f"\nEmpeoramientos aceptados: {aceptados_peores}")
    print(f"Mejor punto: ({mejor[0]:.10f}, {mejor[1]:.10f}); f = {mejor_valor:.10g}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Recocido simulado en el cuadrado [0,1]²"
    )
    parser.add_argument("--funcion", type=int, choices=range(1, 6), required=True)
    parser.add_argument("--evaluaciones", type=int, default=100)
    parser.add_argument("--semilla", type=int, default=42)
    parser.add_argument("--salto", type=float, default=0.08)
    parser.add_argument("--temperatura", type=float, default=0.5)
    parser.add_argument("--gamma", type=float, default=0.97)
    args = parser.parse_args()

    cliente = ClienteOptimizacion()
    recocido_simulado(
        cliente,
        args.funcion,
        args.evaluaciones,
        args.semilla,
        args.salto,
        args.temperatura,
        args.gamma,
    )


if __name__ == "__main__":
    main()
