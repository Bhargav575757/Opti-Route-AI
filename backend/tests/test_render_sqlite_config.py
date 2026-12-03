import os
from unittest.mock import patch
import pytest
from sqlalchemy import create_engine, inspect

from app.core.config import Settings, BACKEND_DIR
from app.core.database import Base, ensure_sqlite_directory, migrate_existing_db, db_url
import app.models  # noqa: F401


def test_local_sqlite_path_default(monkeypatch):
    monkeypatch.delenv("RENDER", raising=False)
    monkeypatch.delenv("DATABASE_PATH", raising=False)
    local_cfg = Settings(ENVIRONMENT="development", _env_file=None)
    expected = f"sqlite:///{os.path.join(BACKEND_DIR, 'optiroute.db')}"
    assert local_cfg.resolved_database_url == expected
    assert db_url == expected


def test_render_free_uses_tmp_optiroute_without_var_data(monkeypatch):
    monkeypatch.delenv("DATABASE_PATH", raising=False)
    monkeypatch.setenv("RENDER", "true")
    render_free_cfg = Settings(
        ENVIRONMENT="production",
        SECRET_KEY="r" * 40,
        ALLOWED_ORIGINS="https://optiroute-ai.vercel.app",
        _env_file=None,
    )
    assert render_free_cfg.resolved_database_url == "sqlite:////tmp/optiroute/optiroute.db"
    assert "/var/data" not in render_free_cfg.resolved_database_url

    # Also test production mode even without RENDER env var
    monkeypatch.delenv("RENDER", raising=False)
    prod_cfg = Settings(
        ENVIRONMENT="production",
        SECRET_KEY="r" * 40,
        ALLOWED_ORIGINS="https://optiroute-ai.vercel.app",
        _env_file=None,
    )
    assert prod_cfg.resolved_database_url == "sqlite:////tmp/optiroute/optiroute.db"


def test_explicit_database_path_takes_precedence_and_never_falls_back_silently(tmp_path, monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    custom_path = str(tmp_path / "explicit" / "custom.db")
    cfg = Settings(
        ENVIRONMENT="production",
        SECRET_KEY="r" * 40,
        DATABASE_PATH=custom_path,
        _env_file=None,
    )
    assert cfg.resolved_database_url == f"sqlite:///{os.path.abspath(custom_path)}"

    # If explicit directory creation fails with PermissionError, it must raise (not fall back)
    with patch("app.core.database.os.makedirs", side_effect=PermissionError("Permission denied")):
        with pytest.raises(PermissionError, match="Cannot create SQLite database directory"):
            ensure_sqlite_directory("sqlite:////var/data/optiroute.db")


def test_sqlite_directory_auto_created_and_tables_initialized(tmp_path):
    nested_db = tmp_path / "optiroute_free" / "optiroute.db"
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
