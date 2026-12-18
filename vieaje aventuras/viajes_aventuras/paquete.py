from typing import List
from destino import Destino

class Paquete:
    def __init__(self, nombre: str, fecha_inicio: str, fecha_fin: str, cupos: int, destinos: List[Destino] = None, id_paquete: int = None):
        self.id = id_paquete
        self.nombre = nombre
        self.fecha_inicio = fecha_inicio
        self.fecha_fin = fecha_fin
        self.cupos_disponibles = cupos
        self.destinos = destinos if destinos else []
        self.costo_total = self.calcular_costo()

    def calcular_costo(self) -> float:
        return sum(d.costo_base for d in self.destinos)