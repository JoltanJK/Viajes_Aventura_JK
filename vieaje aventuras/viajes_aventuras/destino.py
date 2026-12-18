class Destino:
    def __init__(self, nombre: str, pais: str, descripcion: str, costo_base: float, id_destino: int = None):
        self.id = id_destino
        self.nombre = nombre
        self.pais = pais
        self.descripcion = descripcion
        self.costo_base = costo_base