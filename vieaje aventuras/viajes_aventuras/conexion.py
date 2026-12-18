import sqlite3

class ConexionDB:
    def __init__(self, db_name="viajes_aventura.db"):
        self.db_name = db_name
        self._inicializar_tablas()

    def obtener_conexion(self):
        conn = sqlite3.connect(self.db_name)
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _inicializar_tablas(self):
        with self.obtener_conexion() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS usuarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash BLOB NOT NULL,
                    rol TEXT NOT NULL DEFAULT 'cliente'
                )
            ''')

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS destinos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL,
                    pais TEXT NOT NULL,
                    descripcion TEXT,
                    costo_base REAL NOT NULL CHECK(costo_base >= 0)
                )
            ''')

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS paquetes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL,
                    fecha_inicio TEXT NOT NULL,
                    fecha_fin TEXT NOT NULL,
                    cupos_disponibles INTEGER NOT NULL CHECK(cupos_disponibles >= 0),
                    costo_total REAL NOT NULL
                )
            ''')

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS paquete_destinos (
                    paquete_id INTEGER,
                    destino_id INTEGER,
                    PRIMARY KEY (paquete_id, destino_id),
                    FOREIGN KEY (paquete_id) REFERENCES paquetes(id) ON DELETE CASCADE,
                    FOREIGN KEY (destino_id) REFERENCES destinos(id) ON DELETE CASCADE
                )
            ''')

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS reservas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario_id INTEGER NOT NULL,
                    paquete_id INTEGER NOT NULL,
                    fecha_reserva TEXT NOT NULL,
                    estado TEXT DEFAULT 'Confirmada',
                    FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
                    FOREIGN KEY (paquete_id) REFERENCES paquetes(id)
                )
            ''')
            conn.commit()