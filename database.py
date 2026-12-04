from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

# Crea el archivo físico blog_portafolio.db en la raíz del proyecto
SQLALCHEMY_DATABASE_URL = "sqlite:///./blog_portafolio.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)


@event.listens_for(engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def ensure_schema_columns():
    """Agrega columnas nuevas de forma segura si la base SQLite ya existía."""
    inspector = inspect(engine)
    migrations = {
        "profiles": {
            "avatar_url": "TEXT",
            "skills": "JSON",
            "certificates": "JSON",
        },
        "projects": {
            "repo_url": "TEXT",
            "demo_url": "TEXT",
        },
    }
    with engine.begin() as conn:
        for table_name, columns in migrations.items():
            if not inspector.has_table(table_name):
                continue
            existing = {col["name"] for col in inspector.get_columns(table_name)}
            for col_name, col_type in columns.items():
                if col_name not in existing:
                    conn.execute(
                        text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_type}")
                    )


# Dependencia para inyectar la sesión de BD en cada petición HTTP
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
