"""
Tests for database_migrations.py: steps run once and in order on an existing
database, and a brand-new database skips them (its tables are already current);
a step that adds a column a newly created table already has is skipped, so a
database several steps behind still starts.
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


def test_a_step_adding_a_column_a_new_table_already_has_is_skipped(tmp_path, monkeypatch):
    """A database several steps behind: a table that's new since it last started is made whole
    (by create_all, before the steps run), so the step that once added a column to it is passed
    over, while the other steps still run and the version still moves on."""
    engine = create_engine(f"sqlite:///{tmp_path / 'behind.db'}")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE entry (id VARCHAR PRIMARY KEY)"))
        # Made whole on this start, as create_all does for a table the database didn't have.
        connection.execute(text("CREATE TABLE entry_comment (id VARCHAR PRIMARY KEY, mentions JSON NOT NULL DEFAULT '[]')"))
    monkeypatch.setattr(
        database_migrations,
        "MIGRATIONS",
        [
            "ALTER TABLE entry ADD COLUMN location VARCHAR NOT NULL DEFAULT ''",
            "ALTER TABLE entry_comment ADD COLUMN mentions JSON NOT NULL DEFAULT '[]'",
            "alter table entry add column pinned BOOLEAN NOT NULL DEFAULT 0",
        ],
    )

    database_migrations.apply_migrations(engine, fresh_database=False)

    assert _columns(engine) == ["id", "location", "pinned"]
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA user_version")).scalar_one() == 3


def test_the_real_steps_start_a_database_from_before_comments(tmp_path):
    """The case that stopped a local server: a database at the last step before comments
    (38), opened by today's code. create_all makes entry_comment whole, mentions and all,
    and every step after 38 still applies."""
    from sqlmodel import SQLModel

    from app import database as _database  # noqa: F401  (registers every table)

    engine = create_engine(f"sqlite:///{tmp_path / 'v38.db'}")
    SQLModel.metadata.create_all(engine)
    with engine.begin() as connection:
        # What a database at step 38 still had: the agent log, and agents with a status.
        connection.execute(text(
            "CREATE TABLE agent_log_line (id VARCHAR, agent VARCHAR, board VARCHAR, type VARCHAR, "
            "text VARCHAR, entry_id VARCHAR, run_id VARCHAR, created_at DATETIME)"
        ))
        connection.execute(text("ALTER TABLE agent ADD COLUMN status VARCHAR NOT NULL DEFAULT ''"))
        connection.execute(text("PRAGMA user_version = 38"))

    database_migrations.apply_migrations(engine, fresh_database=False)

    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA user_version")).scalar_one() == len(database_migrations.MIGRATIONS)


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
