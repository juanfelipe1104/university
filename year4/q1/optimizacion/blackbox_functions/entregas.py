import json
from pathlib import Path

from api import ClienteOptimizacion

cliente = ClienteOptimizacion()

mejores = {}

with Path("datos/evaluaciones.jsonl").open(encoding="utf-8") as archivo:
    for linea in archivo:
        if not linea.strip():
            continue

        evaluacion = json.loads(linea)
        n = evaluacion["n"]

        if n not in mejores or evaluacion["valor"] < mejores[n]["valor"]:
            mejores[n] = evaluacion

print("Mejores resultados encontrados:")

for n in range(1, 6):
    punto = mejores[n]
    print(f"f{n}: ({punto['x']:.10f}, {punto['y']:.10f}) -> {punto['valor']:.10f}")

for n in range(1, 6):
    punto = mejores[n]
    cliente.entregar(n, punto["x"], punto["y"])
