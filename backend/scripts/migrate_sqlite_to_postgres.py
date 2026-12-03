#!/usr/bin/env python3
"""
Non-destructive SQLite -> Neon PostgreSQL migration & verification utility for OptiRoute AI.

Safety guarantees:
- Opens source SQLite in read-only mode; never modifies or deletes source records.
- Defaults to DRY-RUN unless --execute is explicitly passed.
- Runs writes inside a single transaction and rolls back on any error.
- Detects duplicate primary keys and unique keys rather than silently overwriting.
- Preserves primary keys, foreign keys, password hashes, timestamps, and JSON columns.
- Resets PostgreSQL SERIAL sequences after migration.
"""

import argparse
import os
import sys
from typing import Dict, Any, List, Optional
from sqlalchemy import create_engine, select, func, text

# Ensure backend/ is importable when running from repo root or backend/
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.core.database import Base  # noqa: E402
import app.models  # noqa: E402, F401  (registers all SQLAlchemy models on Base.metadata)

TABLE_ORDER: List[str] = [
    "users",
    "llm_models",
    "system_settings",
    "cache_entries",
    "feedback",
    "chat_sessions",
    "chat_messages",
    "request_logs",
    "user_usage_limits",
]

UNIQUE_KEY_COLUMN: Dict[str, str] = {
    "users": "email",
    "llm_models": "name",
    "system_settings": "key",
    "cache_entries": "cache_key",
    "chat_sessions": "session_id",
    "request_logs": "request_id",
    "user_usage_limits": "user_id",
}


class DuplicateRecordError(RuntimeError):
    """Raised when a target table already contains a conflicting PK or unique key."""


def normalize_db_url(url: str) -> str:
    cleaned = (url or "").strip()
    if cleaned.startswith("postgres://"):
        cleaned = "postgresql+psycopg2://" + cleaned[len("postgres://"):]
    elif cleaned.startswith("postgresql://") and "+psycopg2" not in cleaned and "+asyncpg" not in cleaned:
        cleaned = "postgresql+psycopg2://" + cleaned[len("postgresql://"):]
    return cleaned


def build_sqlite_ro_url(sqlite_path: str) -> str:
    abs_path = os.path.abspath(sqlite_path)
    if not os.path.exists(abs_path):
        raise FileNotFoundError(f"Source SQLite database not found: {abs_path}")
    return f"sqlite:///file:{abs_path}?mode=ro&uri=true"


def migrate_database(
    source_sqlite_path: str,
    target_db_url: str,
    execute: bool = False,
    on_duplicate: str = "error",
) -> Dict[str, Any]:
    src_url = build_sqlite_ro_url(source_sqlite_path)
    tgt_url = normalize_db_url(target_db_url)

    src_engine = create_engine(src_url, connect_args={"check_same_thread": False})
    tgt_engine = create_engine(tgt_url, pool_pre_ping=True)

    summary: Dict[str, Any] = {
        "mode": "EXECUTE" if execute else "DRY_RUN",
        "source": os.path.abspath(source_sqlite_path),
        "target_dialect": tgt_engine.dialect.name,
        "tables": {},
    }

    # Read all source tables first (read-only)
    source_rows_by_table: Dict[str, List[Dict[str, Any]]] = {}
    with src_engine.connect() as src_conn:
        for tname in TABLE_ORDER:
            table = Base.metadata.tables[tname]
            rows = [dict(r._mapping) for r in src_conn.execute(select(table)).fetchall()]
            source_rows_by_table[tname] = rows
            summary["tables"][tname] = {
                "source_count": len(rows),
                "inserted": 0,
                "skipped_duplicates": 0,
            }

    if not execute:
        return summary

    # Create target schema (non-destructive; only creates missing tables)
    Base.metadata.create_all(bind=tgt_engine)

    with tgt_engine.begin() as tgt_conn:
        for tname in TABLE_ORDER:
            table = Base.metadata.tables[tname]
            rows = source_rows_by_table[tname]
            if not rows:
                continue

            existing_ids = {r[0] for r in tgt_conn.execute(select(table.c.id)).fetchall()}
            uk_col = UNIQUE_KEY_COLUMN.get(tname)
            existing_uks = set()
            if uk_col:
                existing_uks = {r[0] for r in tgt_conn.execute(select(table.c[uk_col])).fetchall()}

            to_insert: List[Dict[str, Any]] = []
            skipped = 0
            for row in rows:
                is_dup_id = row.get("id") in existing_ids
                is_dup_uk = bool(uk_col and row.get(uk_col) in existing_uks)
                if is_dup_id or is_dup_uk:
                    if on_duplicate == "skip":
                        skipped += 1
                        continue
                    raise DuplicateRecordError(
                        f"Duplicate detected in '{tname}' (id={row.get('id')}, {uk_col}={row.get(uk_col) if uk_col else 'N/A'})"
                    )
                to_insert.append(row)

            if to_insert:
                tgt_conn.execute(table.insert(), to_insert)

            summary["tables"][tname]["inserted"] = len(to_insert)
            summary["tables"][tname]["skipped_duplicates"] = skipped

        # Reset PostgreSQL SERIAL sequences after preserving explicit primary key IDs
        if tgt_engine.dialect.name == "postgresql":
            for tname in TABLE_ORDER:
                tgt_conn.execute(
                    text(
                        f"SELECT setval(pg_get_serial_sequence('{tname}', 'id'), "
                        f"COALESCE((SELECT MAX(id) FROM {tname}), 1), "
                        f"(SELECT MAX(id) IS NOT NULL FROM {tname}));"
                    )
                )

    return summary


def verify_migration(source_sqlite_path: str, target_db_url: str) -> Dict[str, Any]:
    src_url = build_sqlite_ro_url(source_sqlite_path)
    tgt_url = normalize_db_url(target_db_url)

    src_engine = create_engine(src_url, connect_args={"check_same_thread": False})
    tgt_engine = create_engine(tgt_url, pool_pre_ping=True)

    report: Dict[str, Any] = {
        "counts_match": True,
        "password_hashes_match": True,
        "foreign_keys_valid": True,
        "sequences_valid": True,
        "tables": {},
        "errors": [],
    }

    with src_engine.connect() as src_conn, tgt_engine.connect() as tgt_conn:
        for tname in TABLE_ORDER:
            table = Base.metadata.tables[tname]
            s_cnt = src_conn.execute(select(func.count()).select_from(table)).scalar() or 0
            t_cnt = tgt_conn.execute(select(func.count()).select_from(table)).scalar() or 0
            match = s_cnt == t_cnt
            report["tables"][tname] = {"source": s_cnt, "target": t_cnt, "match": match}
            if not match:
                report["counts_match"] = False
                report["errors"].append(f"Row count mismatch on {tname}: source={s_cnt} target={t_cnt}")

        # Verify password hash preservation across all users
        users_tbl = Base.metadata.tables["users"]
        src_users = {r[0]: r[1] for r in src_conn.execute(select(users_tbl.c.email, users_tbl.c.hashed_password)).fetchall()}
        tgt_users = {r[0]: r[1] for r in tgt_conn.execute(select(users_tbl.c.email, users_tbl.c.hashed_password)).fetchall()}
        for email, hpw in src_users.items():
            if tgt_users.get(email) != hpw:
                report["password_hashes_match"] = False
                report["errors"].append(f"Password hash mismatch for user {email}")
                break

        # Verify FK integrity in target
        orphan_msgs = tgt_conn.execute(
            text("SELECT COUNT(*) FROM chat_messages WHERE session_id NOT IN (SELECT session_id FROM chat_sessions)")
        ).scalar() or 0
        invalid_sess = tgt_conn.execute(
            text("SELECT COUNT(*) FROM chat_sessions WHERE user_id IS NOT NULL AND user_id NOT IN (SELECT id FROM users)")
        ).scalar() or 0
        invalid_limits = tgt_conn.execute(
            text("SELECT COUNT(*) FROM user_usage_limits WHERE user_id NOT IN (SELECT id FROM users)")
        ).scalar() or 0
        if orphan_msgs or invalid_sess or invalid_limits:
            report["foreign_keys_valid"] = False
            report["errors"].append(
                f"FK integrity failure: orphan_msgs={orphan_msgs}, invalid_sess={invalid_sess}, invalid_limits={invalid_limits}"
            )

        # Verify PostgreSQL sequences
        if tgt_engine.dialect.name == "postgresql":
            for tname in TABLE_ORDER:
                max_id = tgt_conn.execute(text(f"SELECT COALESCE(MAX(id), 0) FROM {tname}")).scalar() or 0
                if max_id > 0:
                    seq_val = tgt_conn.execute(
                        text(f"SELECT last_value FROM pg_get_serial_sequence('{tname}', 'id')")
                    ).scalar()
                    if seq_val is None or seq_val < max_id:
                        report["sequences_valid"] = False
                        report["errors"].append(f"Sequence behind MAX(id) on {tname}: seq={seq_val}, max_id={max_id}")

    report["passed"] = (
        report["counts_match"]
        and report["password_hashes_match"]
        and report["foreign_keys_valid"]
        and report["sequences_valid"]
    )
    return report


def main():
    parser = argparse.ArgumentParser(description="Safely migrate OptiRoute AI SQLite data to PostgreSQL.")
    parser.add_argument("--source", default=os.path.join(BACKEND_DIR, "optiroute.db"), help="Path to active SQLite DB")
    parser.add_argument("--target", default=os.getenv("TARGET_DATABASE_URL", ""), help="Target PostgreSQL DATABASE_URL")
    parser.add_argument("--execute", action="store_true", help="Actually write to target DB (default is dry-run)")
    parser.add_argument("--on-duplicate", choices=["error", "skip"], default="error", help="Duplicate handling policy")
    parser.add_argument("--verify-only", action="store_true", help="Only run post-migration verification checks")
    args = parser.parse_args()

    if args.verify_only:
        if not args.target:
            raise SystemExit("ERROR: --target or TARGET_DATABASE_URL is required for --verify-only.")
        ver = verify_migration(args.source, args.target)
        print("VERIFICATION:", ver)
        raise SystemExit(0 if ver["passed"] else 1)

    if args.execute and not args.target:
        raise SystemExit("ERROR: --target or TARGET_DATABASE_URL is required with --execute.")

    target_url = args.target or f"sqlite:///{os.path.abspath(args.source)}"
    res = migrate_database(args.source, target_url, execute=args.execute, on_duplicate=args.on_duplicate)
    print("MIGRATION SUMMARY:", res)

    if args.execute:
        ver = verify_migration(args.source, target_url)
        print("VERIFICATION:", ver)
        raise SystemExit(0 if ver["passed"] else 1)


if __name__ == "__main__":
    main()
