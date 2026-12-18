import sqlite3
from conexion import ConexionDB
from seguridad import Seguridad
from usuario import Usuario
from destino import Destino
from paquete import Paquete
from reserva import Reserva

class AgenciaService:
    def __init__(self):
        self.db = ConexionDB()

    def registrar_usuario(self, nombre: str, email: str, password: str, rol: str = "cliente") -> tuple[bool, str]:
        if not Seguridad.validar_email(email):
            return False, "Formato de correo inválido."
        if not Seguridad.validar_password_segura(password):
            return False, "La contraseña debe tener mínimo 8 caracteres, mayúscula, minúscula y número."
        
        pwd_hash = Seguridad.encriptar_password(password)
        try:
            with self.db.obtener_conexion() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO usuarios (nombre, email, password_hash, rol) VALUES (?, ?, ?, ?)",
                    (nombre.strip(), email.strip().lower(), pwd_hash, rol)
                )
                conn.commit()
            return True, "Usuario registrado exitosamente."
        except sqlite3.IntegrityError:
            return False, "El correo ya está registrado."

    def autenticar_usuario(self, email: str, password: str) -> Usuario | None:
        with self.db.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, nombre, email, password_hash, rol FROM usuarios WHERE email = ?", (email.strip().lower(),))
            fila = cursor.fetchone()
            if fila and Seguridad.verificar_password(password, fila[3]):
                return Usuario(id_usuario=fila[0], nombre=fila[1], email=fila[2], password_hash=fila[3], rol=fila[4])
        return None

    def crear_destino(self, destino: Destino) -> bool:
        with self.db.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO destinos (nombre, pais, descripcion, costo_base) VALUES (?, ?, ?, ?)",
                (destino.nombre, destino.pais, destino.descripcion, destino.costo_base)
            )
            conn.commit()
            return True

    def listar_destinos(self) -> list[Destino]:
        with self.db.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, nombre, pais, descripcion, costo_base FROM destinos")
            return [Destino(id_destino=f[0], nombre=f[1], pais=f[2], descripcion=f[3], costo_base=f[4]) for f in cursor.fetchall()]

    def modificar_destino(self, id_destino: int, nuevo_nombre: str, nuevo_costo: float) -> bool:
        with self.db.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE destinos SET nombre = ?, costo_base = ? WHERE id = ?", (nuevo_nombre, nuevo_costo, id_destino))
            conn.commit()
            return cursor.rowcount > 0

    def eliminar_destino(self, id_destino: int) -> bool:
        with self.db.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM destinos WHERE id = ?", (id_destino,))
            conn.commit()
            return cursor.rowcount > 0

    def crear_paquete(self, paquete: Paquete) -> bool:
        with self.db.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO paquetes (nombre, fecha_inicio, fecha_fin, cupos_disponibles, costo_total) VALUES (?, ?, ?, ?, ?)",
                (paquete.nombre, paquete.fecha_inicio, paquete.fecha_fin, paquete.cupos_disponibles, paquete.costo_total)
            )
            paquete_id = cursor.lastrowid
            for dest in paquete.destinos:
                cursor.execute("INSERT INTO paquete_destinos (paquete_id, destino_id) VALUES (?, ?)", (paquete_id, dest.id))
            conn.commit()
            return True

    def listar_paquetes_disponibles(self):
        with self.db.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, nombre, fecha_inicio, fecha_fin, cupos_disponibles, costo_total FROM paquetes WHERE cupos_disponibles > 0")
            return cursor.fetchall()

    def realizar_reserva(self, usuario_id: int, paquete_id: int) -> tuple[bool, str]:
        with self.db.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT cupos_disponibles FROM paquetes WHERE id = ?", (paquete_id,))
            fila = cursor.fetchone()
            
            if not fila:
                return False, "Paquete no encontrado."
            if fila[0] <= 0:
                return False, "No quedan cupos disponibles para este paquete."

            reserva = Reserva(usuario_id=usuario_id, paquete_id=paquete_id)
            cursor.execute(
                "INSERT INTO reservas (usuario_id, paquete_id, fecha_reserva, estado) VALUES (?, ?, ?, ?)",
                (reserva.usuario_id, reserva.paquete_id, reserva.fecha_reserva, reserva.estado)
            )
            cursor.execute("UPDATE paquetes SET cupos_disponibles = cupos_disponibles - 1 WHERE id = ?", (paquete_id,))
            conn.commit()
            return True, "Reserva realizada con éxito."

    def historial_reservas_usuario(self, usuario_id: int):
        with self.db.obtener_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT r.id, p.nombre, p.fecha_inicio, p.costo_total, r.fecha_reserva, r.estado
                FROM reservas r
                JOIN paquetes p ON r.paquete_id = p.id
                WHERE r.usuario_id = ?
            ''', (usuario_id,))
            return cursor.fetchall()