from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings

connect_args = {}
engine_kwargs = {"pool_pre_ping": True}
if settings.sqlalchemy_url.startswith("sqlite"):
    connect_args["check_same_thread"] = False
else:
    engine_kwargs["pool_recycle"] = 280
    if settings.requires_db_ssl:
        connect_args["ssl"] = {}

engine = create_engine(
    settings.sqlalchemy_url,
    connect_args=connect_args,
    **engine_kwargs,
)


@event.listens_for(engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
    if settings.sqlalchemy_url.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def ensure_schema() -> None:
    """Create missing tables and add additive columns on existing databases."""
    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    additive_columns = {
        "users": [
            ("failed_login_attempts", "INTEGER NOT NULL DEFAULT 0"),
            ("locked_until", "DATETIME"),
        ],
        "donor_profiles": [
            ("address", "VARCHAR(255)"),
            ("alert_in_app", "BOOLEAN NOT NULL DEFAULT 1"),
            ("alert_email", "BOOLEAN NOT NULL DEFAULT 0"),
            ("alert_sms", "BOOLEAN NOT NULL DEFAULT 0"),
            ("alert_whatsapp", "BOOLEAN NOT NULL DEFAULT 0"),
        ],
        "hospital_profiles": [
            ("lat", "FLOAT"),
            ("lng", "FLOAT"),
        ],
        "emergency_requests": [
            ("area", "VARCHAR(120)"),
            ("lat", "FLOAT"),
            ("lng", "FLOAT"),
            ("contact_info", "VARCHAR(200)"),
            ("updated_at", "DATETIME"),
            ("escalation_level", "INTEGER NOT NULL DEFAULT 0"),
            ("last_escalated_at", "DATETIME"),
        ],
        "request_responses": [
            ("updated_at", "DATETIME"),
        ],
        "notifications": [
            ("request_id", "INTEGER"),
            ("urgency", "VARCHAR(20)"),
            ("event_key", "VARCHAR(120)"),
            ("is_demo", "BOOLEAN NOT NULL DEFAULT 0"),
            ("message_key", "VARCHAR(80)"),
            ("message_params", "TEXT"),
        ],
    }
    with engine.begin() as conn:
        existing_tables = set(inspector.get_table_names())
        for table, columns in additive_columns.items():
            if table not in existing_tables:
                continue
            existing_cols = {col["name"] for col in inspector.get_columns(table)}
            for col_name, col_type in columns:
                if col_name not in existing_cols:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_type}"))
        if "emergency_requests" in existing_tables:
            conn.execute(text("UPDATE emergency_requests SET updated_at = created_at WHERE updated_at IS NULL"))
        if "request_responses" in existing_tables:
            conn.execute(text("UPDATE request_responses SET updated_at = created_at WHERE updated_at IS NULL"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
