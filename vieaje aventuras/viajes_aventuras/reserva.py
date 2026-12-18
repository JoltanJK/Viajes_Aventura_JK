from datetime import datetime

class Reserva:
    def __init__(self, usuario_id: int, paquete_id: int, fecha_reserva: str = None, estado: str = "Confirmada", id_reserva: int = None):
        self.id = id_reserva
        self.usuario_id = usuario_id
        self.paquete_id = paquete_id
        self.fecha_reserva = fecha_reserva if fecha_reserva else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.estado = estado