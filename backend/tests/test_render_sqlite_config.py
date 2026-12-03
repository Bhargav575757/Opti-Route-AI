import os
from sqlalchemy import create_engine, inspect

from app.core.config import Settings, BACKEND_DIR
from app.core.database import Base, ensure_sqlite_directory, migrate_existing_db, db_url
import app.models  # noqa: F401


def test_render_database_path_resolution():
    render_cfg = Settings(
        ENVIRONMENT="production",
        SECRET_KEY="r" * 40,
        ALLOWED_ORIGINS="https://optiroute-ai.vercel.app",
        DATABASE_PATH="/var/data/optiroute.db",
        _env_file=None,
    )
    assert render_cfg.resolved_database_url == "sqlite:////var/data/optiroute.db"


def test_local_default_resolves_consistently_to_backend_optiroute_db():
    local_cfg = Settings(_env_file=None)
    expected = f"sqlite:///{os.path.join(BACKEND_DIR, 'optiroute.db')}"
    assert local_cfg.resolved_database_url == expected
    assert db_url == expected


def test_sqlite_directory_auto_created_and_tables_initialized(tmp_path):
    nested_db = tmp_path / "var" / "data" / "optiroute.db"
    assert not nested_db.parent.exists()

    cfg = Settings(DATABASE_PATH=str(nested_db), _env_file=None)
    url = cfg.resolved_database_url
    ensure_sqlite_directory(url)
    assert nested_db.parent.exists()

    eng = create_engine(url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    migrate_existing_db(target_engine=eng)

    tables = set(inspect(eng).get_table_names())
    expected_tables = {
        "users",
        "chat_sessions",
        "chat_messages",
        "request_logs",
        "cache_entries",
        "feedback",
        "llm_models",
        "system_settings",
        "user_usage_limits",
    }
    assert expected_tables.issubset(tables)
