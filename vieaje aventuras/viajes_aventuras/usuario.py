class Usuario:
    def __init__(self, nombre: str, email: str, password_hash: bytes, rol: str = "cliente", id_usuario: int = None):
        self.id = id_usuario
        self.nombre = nombre
        self.email = email
        self.password_hash = password_hash
        self.rol = rol