import json
import os
import time
from dataclasses import dataclass
from pathlib import Path

import requests
from dotenv import load_dotenv

API_URL = "https://mathgames.es/optim-api"


@dataclass(frozen=True)
class Evaluacion:
    funcion: int
    x: float
    y: float
    valor: float
    coste: float = 0.0


class ClienteOptimizacion:
    def __init__(
        self,
        clave: str | None = None,
        directorio: str | Path = "datos",
        timeout: int = 45,
    ):
        load_dotenv()
        self.clave = clave or os.getenv("API_KEY")
        if not self.clave:
            raise ValueError("Configura API_KEY con tu clave de acceso.")
        self.directorio = Path(directorio)
        self.directorio.mkdir(parents=True, exist_ok=True)
        self.registro = self.directorio / "evaluaciones.jsonl"
        self.timeout = timeout
        self.session = requests.Session()
        self._cache: dict[tuple[int, float, float], float] = {}
        self._cargar_registro()

    @staticmethod
    def _llave(n: int, x: float, y: float) -> tuple[int, float, float]:
        return n, float(x), float(y)

    def _cargar_registro(self) -> None:
        if not self.registro.exists():
            return
        with self.registro.open(encoding="utf-8") as archivo:
            for linea in archivo:
                if linea.strip():
                    fila = json.loads(linea)
                    self._cache[self._llave(fila["n"], fila["x"], fila["y"])] = float(
                        fila["valor"]
                    )

    def _pide(self, metodo: str, ruta: str, **kwargs) -> dict:
        r = self.session.request(
            metodo, f"{API_URL}/{ruta}", timeout=self.timeout, **kwargs
        )
        datos: dict = r.json()
        if r.status_code != 200:
            raise RuntimeError(datos.get("error", r.text))
        return datos

    def estado(self) -> dict:
        return self._pide("GET", "estado", params={"clave": self.clave})

    def historial(self, n: int | None = None) -> dict:
        parametros: dict = {"clave": self.clave}
        if n is not None:
            parametros["f"] = n
        return self._pide("GET", "historial", params=parametros)

    def evaluar_lote(
        self, n: int, puntos: list[tuple[float, float]]
    ) -> list[Evaluacion]:
        pendientes = list(
            dict.fromkeys(p for p in puntos if self._llave(n, *p) not in self._cache)
        )

        costes_nuevos: dict[tuple[float, float], float] = {}
        if pendientes:
            datos = self._pide(
                "POST",
                "evaluar-lote",
                json={
                    "clave": self.clave,
                    "f": n,
                    "puntos": [[x, y] for x, y in pendientes],
                },
            )
            valores = datos.get("valores")
            costes = datos.get("costes")
            with self.registro.open("a", encoding="utf-8") as archivo:
                for (x, y), valor, coste in zip(pendientes, valores, costes):
                    valor, coste = float(valor), float(coste)
                    fila = {
                        "n": n,
                        "x": x,
                        "y": y,
                        "valor": valor,
                        "coste": coste,
                        "timestamp": time.time(),
                    }
                    archivo.write(json.dumps(fila) + "\n")
                    archivo.flush()
                    self._cache[self._llave(n, x, y)] = valor
                    costes_nuevos[(x, y)] = coste
        return [
            Evaluacion(
                n,
                x,
                y,
                self._cache[self._llave(n, x, y)],
                costes_nuevos.get((x, y), 0.0),
            )
            for x, y in puntos
        ]

    def evaluar(self, n: int, x: float, y: float) -> Evaluacion:
        return self.evaluar_lote(n, [(x, y)])[0]

    def entregar(self, n: int, x: float, y: float) -> dict:
        return self._pide(
            "POST", "entregar", data={"clave": self.clave, "f": n, "x": x, "y": y}
        )
