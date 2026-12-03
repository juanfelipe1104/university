import argparse
import json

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
    return mejor


def nelder_mead(cliente: ClienteOptimizacion, funcion: int, evaluaciones: int, tamano: float) -> None:
    inicio = mejor_historico(cliente.registro, funcion)
    mejor_historico_valor = float(inicio["valor"])

    x, y = float(inicio["x"]), float(inicio["y"])
    dx = tamano if x + tamano <= 1 else -tamano
    dy = tamano if y + tamano <= 1 else -tamano

    # En dos dimensiones, el símplex es un triángulo con tres vértices.
    puntos = np.array([[x, y], [x + dx, y], [x, y + dy]], dtype=float)
    valores = np.array([mejor_historico_valor, 0.0, 0.0])
    consultas = 0

    # El vértice inicial ya está en el historial; solo faltan los otros dos.
    for i in (1, 2):
        valores[i] = cliente.evaluar(funcion, *puntos[i]).valor
        consultas += 1

    mejor_punto = puntos[int(np.argmin(valores))].copy()
    mejor_valor = float(np.min(valores))

    def evaluar(punto):
        nonlocal consultas
        if consultas >= evaluaciones:
            return None
        punto = np.clip(punto, 0, 1)
        resultado = cliente.evaluar(funcion, *punto)
        consultas += 1
        return float(resultado.valor)

    siguiente_informe = 10
    while consultas < evaluaciones:
        orden = np.argsort(valores)
        puntos, valores = puntos[orden], valores[orden]

        mejor, intermedio, peor = puntos
        f_mejor, f_intermedio, f_peor = valores
        centro = (mejor + intermedio) / 2

        # Reflexión del peor vértice respecto al centroide
        reflejado = np.clip(centro + (centro - peor), 0, 1)
        f_reflejado = evaluar(reflejado)
        if f_reflejado is None:
            break

        if f_reflejado < f_mejor:
            # Expansión si la reflexión supera al mejor vértice.
            expandido = np.clip(centro + 2 * (reflejado - centro), 0, 1)
            f_expandido = evaluar(expandido)
            if f_expandido is None:
                puntos[2], valores[2] = reflejado, f_reflejado
            elif f_expandido < f_reflejado:
                puntos[2], valores[2] = expandido, f_expandido
            else:
                puntos[2], valores[2] = reflejado, f_reflejado

        elif f_reflejado < f_intermedio:
            # Reflexión suficientemente buena.
            puntos[2], valores[2] = reflejado, f_reflejado

        else:
            # Contracción exterior o interior según el valor reflejado
            if f_reflejado < f_peor:
                contraido = centro + 0.5 * (reflejado - centro)
                limite = f_reflejado
            else:
                contraido = centro + 0.5 * (peor - centro)
                limite = f_peor

            contraido = np.clip(contraido, 0, 1)
            f_contraido = evaluar(contraido)
            if f_contraido is None:
                break

            if f_contraido <= limite:
                puntos[2], valores[2] = contraido, f_contraido
            else:
                # Encogimiento: acercamos los otros vértices al mejor.
                if evaluaciones - consultas < 2:
                    break
                for i in (1, 2):
                    puntos[i] = np.clip(mejor + 0.5 * (puntos[i] - mejor), 0, 1)
                    valores[i] = evaluar(puntos[i])

        indice = int(np.argmin(valores))
        if valores[indice] < mejor_valor:
            mejor_valor = float(valores[indice])
            mejor_punto = puntos[indice].copy()

        if consultas >= siguiente_informe:
            print(
                f"Propuestas: {consultas}/{evaluaciones}; mejor f = {mejor_valor:.10g}"
            )
            siguiente_informe += 10

    print(
        f"Mejor punto: ({mejor_punto[0]:.10f}, {mejor_punto[1]:.10f}); f = {mejor_valor:.10g}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Nelder-Mead en el cuadrado [0,1]²")
    parser.add_argument("--funcion", type=int, choices=range(1, 6), required=True)
    parser.add_argument("--evaluaciones", type=int, default=50)
    parser.add_argument("--tamano", type=float, default=0.05)
    args = parser.parse_args()

    cliente = ClienteOptimizacion()
    nelder_mead(cliente, args.funcion, args.evaluaciones, args.tamano)


if __name__ == "__main__":
    main()
