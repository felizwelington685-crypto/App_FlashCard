import sqlite3
import os

class BaseDatos:

    def __init__(self, nombre_db="flashcards.db"):
        # En Android/Producción, Flet define FLET_APP_STORAGE_DATA como ruta segura y persistente.
        # Si estamos en PC (desarrollo), usa la carpeta actual "." por defecto.
        carpeta_datos = os.getenv("FLET_APP_STORAGE_DATA", ".")
        self.nombre_db = os.path.join(carpeta_datos, nombre_db)

    def conectar(self):
        # Establece la conexión con SQLite y activa las llaves foráneas
        conexion = sqlite3.connect(self.nombre_db)
        conexion.execute("PRAGMA foreign_keys = ON")
        return conexion

    def crear_tablas(self):
        with self.conectar() as conn:
            cursor = conn.cursor()
            # Tabla de carpetas (soporta temas y subtemas mediante padre_id)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS carpetas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL,
                    padre_id INTEGER,
                    FOREIGN KEY (padre_id) REFERENCES carpetas(id) ON DELETE CASCADE
                )
            """)
            # Tabla de flashcards vinculadas a una carpeta y con fecha de recordatorio
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS flashcards (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    carpeta_id INTEGER NOT NULL,
                    pregunta TEXT NOT NULL,
                    respuesta TEXT NOT NULL,
                    fecha_repaso TEXT NOT NULL,
                    FOREIGN KEY (carpeta_id) REFERENCES carpetas(id) ON DELETE CASCADE
                )
            """)
            conn.commit()

    # --- MÉTODOS PARA CARPETAS ---
    def crear_carpeta(self, nombre, padre_id=None):
        with self.conectar() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO carpetas (nombre, padre_id) VALUES (?, ?)",
                (nombre, padre_id),
            )
            conn.commit()
            return cursor.lastrowid

    def obtener_carpetas(self, padre_id=None):
        with self.conectar() as conn:
            cursor = conn.cursor()
            if padre_id is None:
                cursor.execute(
                    "SELECT id, nombre FROM carpetas WHERE padre_id IS NULL"
                )
            else:
                cursor.execute(
                    "SELECT id, nombre FROM carpetas WHERE padre_id = ?",
                    (padre_id,),
                )
            return cursor.fetchall()

    def eliminar_carpeta(self, carpeta_id):
        # Elimina la carpeta y, gracias a ON DELETE CASCADE, borra también
        # todas sus subcarpetas y tarjetas internas automáticamente
        with self.conectar() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM carpetas WHERE id = ?",
                (carpeta_id,),
            )
            conn.commit()

    # --- MÉTODOS PARA FLASHCARDS ---
    def crear_tarjeta(self, carpeta_id, pregunta, respuesta, fecha_repaso):
        with self.conectar() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO flashcards (carpeta_id, pregunta, respuesta, fecha_repaso)
                VALUES (?, ?, ?, ?)
                """,
                (carpeta_id, pregunta, respuesta, fecha_repaso),
            )
            conn.commit()
            return cursor.lastrowid

    def obtener_tarjetas_por_carpeta(self, carpeta_id):
        with self.conectar() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, pregunta, respuesta, fecha_repaso 
                FROM flashcards 
                WHERE carpeta_id = ?
                """,
                (carpeta_id,),
            )
            return cursor.fetchall()

    def actualizar_fecha_tarjeta(self, tarjeta_id, nueva_fecha):
        # Actualiza únicamente la fecha de recordatorio de una tarjeta
        with self.conectar() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE flashcards SET fecha_repaso = ? WHERE id = ?",
                (nueva_fecha, tarjeta_id),
            )
            conn.commit()

    def obtener_recordatorios_hoy(self, fecha_hoy):
        # Busca todas las tarjetas cuya fecha de recordatorio sea hoy o anterior
        with self.conectar() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT f.id, f.pregunta, f.respuesta, f.fecha_repaso, c.nombre
                FROM flashcards f
                JOIN carpetas c ON f.carpeta_id = c.id
                WHERE f.fecha_repaso <= ?
                ORDER BY f.fecha_repaso ASC
                """,
                (fecha_hoy,),
            )
            return cursor.fetchall()

    def actualizar_tarjeta(self, tarjeta_id, nueva_pregunta, nueva_respuesta):
        # Modifica la pregunta y respuesta de una tarjeta existente usando su ID
        with self.conectar() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE flashcards 
                SET pregunta = ?, respuesta = ? 
                WHERE id = ?
                """,
                (nueva_pregunta, nueva_respuesta, tarjeta_id),
            )
            conn.commit()

    def eliminar_tarjeta(self, tarjeta_id):
        # Elimina permanentemente la tarjeta indicada de la base de datos
        with self.conectar() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM flashcards WHERE id = ?",
                (tarjeta_id,),
            )
            conn.commit()
    def buscar_tarjetas(self, texto):
        # Busca tarjetas cuya pregunta o respuesta contenga 'texto' (insensible a mayúsculas)
        patron = f"%{texto}%"
        with self.conectar() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT f.id, f.pregunta, f.respuesta, f.fecha_repaso, c.nombre
                FROM flashcards f
                JOIN carpetas c ON f.carpeta_id = c.id
                WHERE f.pregunta LIKE ? OR f.respuesta LIKE ?
                ORDER BY f.id DESC
                """,
                (patron, patron),
            )
            return cursor.fetchall()
