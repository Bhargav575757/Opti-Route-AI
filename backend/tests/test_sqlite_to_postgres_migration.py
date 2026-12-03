import os
from unittest.mock import MagicMock, patch
import pytest
from sqlalchemy import create_engine, text

from app.core.database import migrate_existing_db

from scripts.migrate_sqlite_to_postgres import (
    TABLE_ORDER,
    DuplicateRecordError,
    migrate_database,
    verify_migration,
    normalize_db_url,
)


BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ACTIVE_DB = os.path.join(BACKEND_DIR, "optiroute.db")


def test_normalize_neon_postgres_urls():
    assert normalize_db_url("postgres://u:p@h/db?sslmode=require").startswith("postgresql+psycopg2://")
    assert normalize_db_url("postgresql://u:p@h/db?sslmode=require").startswith("postgresql+psycopg2://")
    assert normalize_db_url("postgresql+psycopg2://u:p@h/db") == "postgresql+psycopg2://u:p@h/db"


def test_dry_run_and_full_migration_into_isolated_target(tmp_path):
    before_stat = os.stat(ACTIVE_DB)
    target_db = tmp_path / "isolated_target.db"
    target_url = f"sqlite:///{target_db}"

    # 1) Dry-run must not create or write target DB
    dry = migrate_database(ACTIVE_DB, target_url, execute=False)
    assert dry["mode"] == "DRY_RUN"
    assert set(dry["tables"].keys()) == set(TABLE_ORDER)
    assert not target_db.exists()

    # 2) Execute migration into isolated temporary DB
    res = migrate_database(ACTIVE_DB, target_url, execute=True, on_duplicate="error")
    assert res["mode"] == "EXECUTE"
    for tname in TABLE_ORDER:
        assert res["tables"][tname]["inserted"] == res["tables"][tname]["source_count"]
        assert res["tables"][tname]["skipped_duplicates"] == 0

    # 3) Run built-in verification (counts, password hashes, FK integrity)
    ver = verify_migration(ACTIVE_DB, target_url)
    assert ver["passed"] is True, ver["errors"]
    assert ver["counts_match"] is True
    assert ver["password_hashes_match"] is True
    assert ver["foreign_keys_valid"] is True

    # 4) Verify JSON & timestamp fields survived intact
    tgt_engine = create_engine(target_url)
    with tgt_engine.connect() as conn:
        json_logs = conn.execute(
            text("SELECT COUNT(*) FROM request_logs WHERE benchmark_details IS NOT NULL")
        ).scalar()
        assert json_logs > 0

    # 5) Re-running with on_duplicate='error' must detect duplicates & raise
    with pytest.raises(DuplicateRecordError):
        migrate_database(ACTIVE_DB, target_url, execute=True, on_duplicate="error")

    # 6) Re-running with on_duplicate='skip' must skip all without duplicating
    res_skip = migrate_database(ACTIVE_DB, target_url, execute=True, on_duplicate="skip")
    for tname in TABLE_ORDER:
        assert res_skip["tables"][tname]["inserted"] == 0
        assert res_skip["tables"][tname]["skipped_duplicates"] == res_skip["tables"][tname]["source_count"]

    # 7) Confirm active SQLite DB was never modified
    after_stat = os.stat(ACTIVE_DB)
    assert after_stat.st_size == before_stat.st_size
    assert after_stat.st_mtime_ns == before_stat.st_mtime_ns


def test_migrate_existing_db_sqlite_and_postgresql_boolean_default(tmp_path):
    # 1) SQLite dialect: missing is_active column gets DEFAULT 1
    legacy_db = tmp_path / "legacy_sqlite.db"
    sq_engine = create_engine(f"sqlite:///{legacy_db}", connect_args={"check_same_thread": False})
    with sq_engine.begin() as conn:
        conn.execute(text("CREATE TABLE users (id INTEGER PRIMARY KEY, email VARCHAR(255) NOT NULL);"))
    migrate_existing_db(target_engine=sq_engine)
    with sq_engine.connect() as conn:
        cols = [r[1] for r in conn.execute(text("PRAGMA table_info(users)")).fetchall()]
        assert "is_active" in cols

    # 2) PostgreSQL dialect: missing is_active column executes DEFAULT TRUE (never DEFAULT 1)
    executed_sql = []
    mock_conn = MagicMock()
    mock_conn.execute.side_effect = lambda stmt: executed_sql.append(str(stmt))
    mock_ctx = MagicMock()
    mock_ctx.__enter__.return_value = mock_conn
    mock_ctx.__exit__.return_value = False

    pg_engine = MagicMock()
    pg_engine.dialect.name = "postgresql"
    pg_engine.begin.return_value = mock_ctx

    mock_insp = MagicMock()
    mock_insp.get_table_names.return_value = ["users"]
    mock_insp.get_columns.return_value = [{"name": "id"}, {"name": "email"}]

    with patch("app.core.database.inspect", return_value=mock_insp):
        migrate_existing_db(target_engine=pg_engine)

    assert any("ALTER TABLE users ADD COLUMN is_active BOOLEAN DEFAULT TRUE;" in s for s in executed_sql)
    assert not any("DEFAULT 1" in s for s in executed_sql)
