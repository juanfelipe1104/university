import argparse
import math

import numpy as np
from api import ClienteOptimizacion


def puntos_estratificados(n: int, semilla: int = 42) -> list[tuple[float, float]]:
    rng = np.random.default_rng(semilla)
    columnas = math.ceil(math.sqrt(n))
    filas = math.ceil(n / columnas)
    celdas = rng.choice(columnas * filas, size=n, replace=False)
    puntos = []
    for celda in celdas:
        fila, columna = divmod(int(celda), columnas)
        x = (columna + rng.random()) / columnas
        y = (fila + rng.random()) / filas
        puntos.append((float(x), float(y)))
    return puntos


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--funcion", type=int, choices=range(1, 6), required=True)
    parser.add_argument("--puntos", type=int, default=100)
    parser.add_argument("--semilla", type=int, default=42)
    args = parser.parse_args()

    puntos = puntos_estratificados(args.puntos, args.semilla)
    cliente = ClienteOptimizacion()
    evaluaciones = cliente.evaluar_lote(args.funcion, puntos)
    mejor = min(evaluaciones, key=lambda e: e.valor)
    print(
        f"Mejor punto observado: ({mejor.x:.8f}, {mejor.y:.8f}) ; f = {mejor.valor:.10g}"
    )


if __name__ == "__main__":
    main()
