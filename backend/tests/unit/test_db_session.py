"""Tests for app.db.session's engine/session plumbing.

Reloads the module with an isolated temp-file DATABASE_URL so these
tests never touch the real default `railway_dss.db` file.
"""
from __future__ import annotations

import importlib


def test_init_db_creates_tables(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    from app.db import session as session_module

    importlib.reload(session_module)
    session_module.init_db()

    from sqlalchemy import inspect

    inspector = inspect(session_module.engine)
    tables = set(inspector.get_table_names())

    assert {
        "stations",
        "tracks",
        "signals",
        "switches",
        "trains",
        "candidate_actions",
        "safety_validation_results",
        "recommendations",
    }.issubset(tables)


def test_get_db_yields_and_closes_session(tmp_path, monkeypatch):
    db_path = tmp_path / "test2.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    from app.db import session as session_module

    importlib.reload(session_module)
    session_module.init_db()

    gen = session_module.get_db()
    db = next(gen)
    assert db.is_active

    # Exhausting the generator triggers the `finally: db.close()` path.
    try:
        next(gen)
    except StopIteration:
        pass
