"""
Tests for database_migrations.py: steps run once and in order on an existing
database, and a brand-new database skips them (its tables are already current).
"""

from sqlalchemy import create_engine, text

from app import database_migrations


def _columns(engine) -> list[str]:
    with engine.connect() as connection:
        return [row[1] for row in connection.execute(text("PRAGMA table_info(entry)"))]


def test_existing_database_runs_new_steps_once(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE entry (id VARCHAR PRIMARY KEY)"))
    monkeypatch.setattr(
        database_migrations,
        "MIGRATIONS",
        ["ALTER TABLE entry ADD COLUMN location VARCHAR NOT NULL DEFAULT ''"],
    )

    database_migrations.apply_migrations(engine, fresh_database=False)
    database_migrations.apply_migrations(engine, fresh_database=False)

    assert _columns(engine) == ["id", "location"]


def test_fresh_database_skips_steps(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'new.db'}")
    assert database_migrations.database_is_empty(engine)
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE entry (id VARCHAR PRIMARY KEY, location VARCHAR)"))
    monkeypatch.setattr(database_migrations, "MIGRATIONS", ["ALTER TABLE entry ADD COLUMN location VARCHAR"])

    database_migrations.apply_migrations(engine, fresh_database=True)

    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA user_version")).scalar_one() == 1


def test_the_agent_log_splits_into_comments_and_run_notes(tmp_path):
    """The real steps that retire the agent log: lines about an entry become its comments,
    plans and lines about no entry go on their run, status lines go."""
    from sqlmodel import SQLModel

    from app.features.comments import models as _comments  # noqa: F401
    from app.features.runs import models as _runs  # noqa: F401

    engine = create_engine(f"sqlite:///{tmp_path / 'log.db'}")
    SQLModel.metadata.create_all(engine)
    steps = [step for step in database_migrations.MIGRATIONS if "agent_log_line" in step][-3:]
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE agent_log_line (id VARCHAR, agent VARCHAR, board VARCHAR, type VARCHAR, "
            "text VARCHAR, entry_id VARCHAR, run_id VARCHAR, created_at DATETIME)"
        ))
        connection.execute(text(
            "INSERT INTO entry (id, title, description, kind, source_name, source_url, media, visibility, "
            "tags, embedding, embedding_model, created_at, updated_at, added_by, board, run_id, writeup_text, "
            "readings, pinned, occurred_at) VALUES ('e1', 't', '', 'note', '', '', '[]', 'private', '[]', NULL, '', "
            "'2026-01-01', '2026-01-01', 'owner', 'home', NULL, '', '{}', 0, '2026-01-01')"
        ))
        for row in [
            ("a", "plan", None), ("b", "finding", "e1"), ("c", "question", None), ("d", "status", None)
        ]:
            connection.execute(
                text("INSERT INTO agent_log_line VALUES (:id, 'scout', 'bread', :type, 'x', :entry, 'r1', '2026-01-01')"),
                {"id": row[0], "type": row[1], "entry": row[2]},
            )
        for step in steps:
            connection.execute(text(step))
        comments = connection.execute(text("SELECT id, author, kind FROM entry_comment")).all()
        notes = connection.execute(text("SELECT id, type FROM run_note ORDER BY id")).all()
        tables = [row[0] for row in connection.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))]
    assert comments == [("b", "agent:scout", "finding")]
    assert notes == [("a", "plan"), ("c", "question")]
    assert "agent_log_line" not in tables
