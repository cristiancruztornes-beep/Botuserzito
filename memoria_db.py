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
    """Neon suspende la conexión cuando está inactiva: si se cae, reconecta y reintenta una vez."""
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
    """Añade una nota. Nunca borra nada."""
    _ejecutar(
        "INSERT INTO memoria (user_id, nombre, nota) VALUES (%s, %s, %s)",
        (user_id, nombre, nota),
    )

def leer_notas(user_id, limite=10):
    """Devuelve las últimas notas de esa persona, de la más antigua a la más reciente."""
    filas = _ejecutar(
        "SELECT nota FROM memoria WHERE user_id = %s ORDER BY id DESC LIMIT %s",
        (user_id, limite),
        leer=True,
    )
    return " | ".join(f[0] for f in reversed(filas))
