import os
import psycopg2
from pgvector.psycopg2 import register_vector

def get_db_connection():
    conn = psycopg2.connect(
        host=os.getenv("DB_HOST", "postgres_db"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("DB_NAME", "access_control_db"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "mysecretpassword")
    )
    register_vector(conn)
    return conn

def init_db():
    """Ya no es necesaria porque el esquema lo crea init.sql.
    La dejamos por compatibilidad con main.py."""
    pass
