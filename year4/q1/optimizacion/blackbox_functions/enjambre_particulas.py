import argparse
import json
from pathlib import Path

import numpy as np
from api import ClienteOptimizacion


def leer_historial(funcion: int) -> list[dict]:
    historial = {}
    with Path('datos/evaluaciones.jsonl').open(encoding='utf-8') as archivo:
        for linea in archivo:
            if not linea.strip():
                continue
            punto = json.loads(linea)
            if punto['n'] == funcion:
                historial[(punto['x'], punto['y'])] = punto
    return sorted(historial.values(), key=lambda p: p['valor'])


def enjambre_particulas(cliente: ClienteOptimizacion, funcion: int, historial: list[dict], evaluaciones: int, particulas: int, semilla: int) -> None:
    rng = np.random.default_rng(semilla)
    indices = [0] + list(rng.choice(range(1, len(historial)), size=particulas - 1, replace=False))
    iniciales = [historial[i] for i in indices]

    posiciones = np.array([[p['x'], p['y']] for p in iniciales], dtype=float)
    velocidades = rng.uniform(-0.1, 0.1, size=(particulas, 2))
    mejores_posiciones = posiciones.copy()
    mejores_valores = np.array([p['valor'] for p in iniciales], dtype=float)

    mejor_indice = int(np.argmin(mejores_valores))
    mejor_global = mejores_posiciones[mejor_indice].copy()
    mejor_valor = float(mejores_valores[mejor_indice])

    omega, c1, c2 = 0.7, 1.5, 1.5

    for inicio in range(0, evaluaciones, particulas):
        cantidad = min(particulas, evaluaciones - inicio)
        grupo = slice(0, cantidad)

        r1 = rng.random((cantidad, 2))
        r2 = rng.random((cantidad, 2))
        velocidades[grupo] = (
            omega * velocidades[grupo]
            + c1 * r1 * (mejores_posiciones[grupo] - posiciones[grupo])
            + c2 * r2 * (mejor_global - posiciones[grupo])
        )
        posiciones[grupo] = np.clip(posiciones[grupo] + velocidades[grupo], 0, 1)

        resultados = cliente.evaluar_lote(
            funcion, [tuple(p) for p in posiciones[grupo]]
        )

        for i, resultado in enumerate(resultados):
            if resultado.valor < mejores_valores[i]:
                mejores_valores[i] = resultado.valor
                mejores_posiciones[i] = posiciones[i].copy()
            if resultado.valor < mejor_valor:
                mejor_valor = resultado.valor
                mejor_global = posiciones[i].copy()

        print(f'Evaluaciones propuestas: {inicio + cantidad}/{evaluaciones}; mejor f = {mejor_valor:.10g}')
        dispersion = np.mean(
        np.linalg.norm(posiciones - mejor_global, axis=1))
        print(
            f"Evaluaciones propuestas: {inicio + cantidad}/{evaluaciones}; "
            f"mejor f = {mejor_valor:.10g}; "
            f"dispersión = {dispersion:.6f}"
        )

    print(f'\nMejor punto: ({mejor_global[0]:.10f}, {mejor_global[1]:.10f}) ; f = {mejor_valor:.10g}')


def main() -> None:
    parser = argparse.ArgumentParser(description='Optimización por enjambre de partículas (PSO)')
    parser.add_argument('--funcion', type=int, choices=range(1, 6), required=True)
    parser.add_argument('--evaluaciones', type=int, default=100)
    parser.add_argument('--particulas', type=int, default=10)
    parser.add_argument('--semilla', type=int, default=42)
    args = parser.parse_args()

    historial = leer_historial(args.funcion)

    cliente = ClienteOptimizacion()
    enjambre_particulas(cliente, args.funcion, historial, args.evaluaciones, args.particulas, args.semilla)


if __name__ == '__main__':
    main()
