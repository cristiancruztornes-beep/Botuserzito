import os
import psycopg

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
if not DATABASE_URL:
    raise RuntimeError("Falta la variable de entorno DATABASE_URL en Render.")

_conn = None


def _conectar():
    global _conn
    _conn = psycopg.connect(DATABASE_URL, autocommit=True)
    with _conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS memoria (
                id SERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                nombre TEXT,
                nota TEXT NOT NULL,
                creada TIMESTAMPTZ DEFAULT NOW()
            )
        """)
        cur.execute("CREATE INDEX IF NOT EXISTS idx_memoria_user ON memoria(user_id)")
    return _conn


def _ejecutar(sql, params=(), leer=False):
    """Neon suspende la conexión si está inactiva: si se cae, reconecta y reintenta una vez."""
    global _conn
    for intento in range(2):
        try:
            if _conn is None or _conn.closed:
                _conectar()
            with _conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.fetchall() if leer else None
        except psycopg.OperationalError:
            if intento == 1:
                raise
            _conn = None


def guardar_nota(user_id, nombre, nota):
    """Añade una ficha nueva. Nunca borra filas: la más reciente es la que vale."""
    _ejecutar(
        "INSERT INTO memoria (user_id, nombre, nota) VALUES (%s, %s, %s)",
        (user_id, nombre, nota),
    )


def leer_ultima_todas():
    """Devuelve [(user_id, nombre, nota)] con la ficha más reciente de cada persona."""
    filas = _ejecutar(
        """
        SELECT DISTINCT ON (user_id) user_id, nombre, nota
        FROM memoria
        ORDER BY user_id, id DESC
        """,
        leer=True,
    )
    return filas or []
