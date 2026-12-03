import os
import logging
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings

logger = logging.getLogger("optiroute.database")


def ensure_sqlite_directory(url: str) -> None:
    """Create parent directory for file-backed SQLite databases; fail loudly if not writable."""
    if url.startswith("sqlite:///") and ":memory:" not in url and "mode=ro" not in url:
        sqlite_path = url[len("sqlite:///"):]
        parent_dir = os.path.dirname(sqlite_path)
        if parent_dir:
            try:
                os.makedirs(parent_dir, exist_ok=True)
            except PermissionError as exc:
                raise PermissionError(
                    f"Cannot create SQLite database directory '{parent_dir}'. "
                    f"On Render Free without a Persistent Disk, leave DATABASE_PATH unset "
                    f"(uses /tmp/optiroute/optiroute.db) or set DATABASE_PATH=/tmp/optiroute/optiroute.db."
                ) from exc


db_url = settings.resolved_database_url
connect_args = {}

if db_url.startswith("sqlite"):
    ensure_sqlite_directory(db_url)
    connect_args = {"check_same_thread": False}
    engine = create_engine(
        db_url,
        connect_args=connect_args,
        pool_pre_ping=False
    )
else:
    # PostgreSQL configuration
    engine = create_engine(
        db_url,
        connect_args=connect_args,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def migrate_existing_db(target_engine=None):
    """
    Ensures backwards compatibility by adding newly required columns to existing
    tables without dropping tables or losing any existing rows.
    """
    eng = target_engine or engine
    bool_true = "1" if eng.dialect.name == "sqlite" else "TRUE"
    try:
        inspector = inspect(eng)
        tables = inspector.get_table_names()
        with eng.begin() as conn:
            # Check users table
            if "users" in tables:
                columns = [c["name"] for c in inspector.get_columns("users")]
                if "is_active" not in columns:
                    conn.execute(text(f"ALTER TABLE users ADD COLUMN is_active BOOLEAN DEFAULT {bool_true};"))
                    logger.info("Migrated users table: added is_active column.")
                if "theme_preference" not in columns:
                    conn.execute(text("ALTER TABLE users ADD COLUMN theme_preference VARCHAR(20) DEFAULT 'dark';"))
                    logger.info("Migrated users table: added theme_preference column.")

            # Check chat_sessions table
            if "chat_sessions" in tables:
                columns = [c["name"] for c in inspector.get_columns("chat_sessions")]
                if "user_id" not in columns:
                    conn.execute(text("ALTER TABLE chat_sessions ADD COLUMN user_id INTEGER;"))
                    logger.info("Migrated chat_sessions table: added user_id column.")
                if "source" not in columns:
                    conn.execute(text("ALTER TABLE chat_sessions ADD COLUMN source VARCHAR(40) DEFAULT 'Playground Chat';"))
                    logger.info("Migrated chat_sessions table: added source column.")
                if "test_status" not in columns:
                    conn.execute(text("ALTER TABLE chat_sessions ADD COLUMN test_status VARCHAR(30);"))
                    logger.info("Migrated chat_sessions table: added test_status column.")

            # Check chat_messages table
            if "chat_messages" in tables:
                columns = [c["name"] for c in inspector.get_columns("chat_messages")]
                for col_name, col_def in [
                    ("provider", "VARCHAR(100)"),
                    ("complexity_confidence", "FLOAT"),
                    ("input_tokens", "INTEGER"),
                    ("output_tokens", "INTEGER"),
                    ("total_tokens", "INTEGER"),
                    ("cost_status", "VARCHAR(40)"),
                    ("cost_display", "VARCHAR(60)"),
                    ("benchmark_comparison", "JSON"),
                    ("request_id", "VARCHAR(100)"),
                    ("source", "VARCHAR(40) DEFAULT 'Playground Chat'"),
                    ("test_status", "VARCHAR(30)"),
                    ("client_request_key", "VARCHAR(100)"),
                ]:
                    if col_name not in columns:
                        conn.execute(text(f"ALTER TABLE chat_messages ADD COLUMN {col_name} {col_def};"))
                indexes = [idx["name"] for idx in inspector.get_indexes("chat_messages")]
                if "ix_chat_messages_client_request_key" not in indexes:
                    conn.execute(text("CREATE INDEX ix_chat_messages_client_request_key ON chat_messages (client_request_key);"))

            # Check request_logs table
            if "request_logs" in tables:
                columns = [c["name"] for c in inspector.get_columns("request_logs")]
                if "user_id" not in columns:
                    conn.execute(text("ALTER TABLE request_logs ADD COLUMN user_id INTEGER;"))
                    logger.info("Migrated request_logs table: added user_id column.")
                if "cost_usd" not in columns:
                    conn.execute(text("ALTER TABLE request_logs ADD COLUMN cost_usd FLOAT DEFAULT 0.0;"))
                if "cost_inr" not in columns:
                    conn.execute(text("ALTER TABLE request_logs ADD COLUMN cost_inr FLOAT DEFAULT 0.0;"))
                if "cost_saved_usd" not in columns:
                    conn.execute(text("ALTER TABLE request_logs ADD COLUMN cost_saved_usd FLOAT DEFAULT 0.0;"))
                if "cost_saved_inr" not in columns:
                    conn.execute(text("ALTER TABLE request_logs ADD COLUMN cost_saved_inr FLOAT DEFAULT 0.0;"))
                if "actual_provider" not in columns:
                    conn.execute(text("ALTER TABLE request_logs ADD COLUMN actual_provider VARCHAR(100);"))
                if "actual_cost_status" not in columns:
                    conn.execute(text("ALTER TABLE request_logs ADD COLUMN actual_cost_status VARCHAR(40);"))
                if "gpt4o_equivalent_inr" not in columns:
                    conn.execute(text("ALTER TABLE request_logs ADD COLUMN gpt4o_equivalent_inr FLOAT;"))
                if "claude_sonnet_equivalent_inr" not in columns:
                    conn.execute(text("ALTER TABLE request_logs ADD COLUMN claude_sonnet_equivalent_inr FLOAT;"))
                if "claude_haiku_equivalent_inr" not in columns:
                    conn.execute(text("ALTER TABLE request_logs ADD COLUMN claude_haiku_equivalent_inr FLOAT;"))
                if "benchmark_pricing_version" not in columns:
                    conn.execute(text("ALTER TABLE request_logs ADD COLUMN benchmark_pricing_version VARCHAR(40);"))
                if "exchange_rate_used" not in columns:
                    conn.execute(text("ALTER TABLE request_logs ADD COLUMN exchange_rate_used FLOAT;"))
                if "currency_code" not in columns:
                    conn.execute(text("ALTER TABLE request_logs ADD COLUMN currency_code VARCHAR(10) DEFAULT 'INR';"))
                if "benchmark_details" not in columns:
                    conn.execute(text("ALTER TABLE request_logs ADD COLUMN benchmark_details JSON;"))

            # Check feedback table
            if "feedback" in tables:
                columns = [c["name"] for c in inspector.get_columns("feedback")]
                if "user_id" not in columns:
                    conn.execute(text("ALTER TABLE feedback ADD COLUMN user_id INTEGER;"))
                    logger.info("Migrated feedback table: added user_id column.")
    except Exception as e:
        logger.warning(f"Auto-migration check notice: {e}")

# Run automatic migration on startup
migrate_existing_db()
