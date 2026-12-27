"""
Tests for database_migrations.py: steps run once and in order on an existing
database, and a brand-new database skips them (its tables are already current);
a step that adds a column a newly created table already has is skipped, so a
database several steps behind still starts; the live database (step 49) comes
through the rename of agents to assistants whole, and gets the lead fields.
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


def test_the_real_steps_rename_agents_to_assistants(tmp_path):
    """The live database as it was at step 49, with agents, opened by today's code: create_all
    makes the assistant tables empty first, then the rename steps put the agents' rows in them,
    and an agent's entries, comments and links are signed by the assistant."""
    from sqlmodel import SQLModel

    from app import database as _database  # noqa: F401  (registers every table)

    engine = create_engine(f"sqlite:///{tmp_path / 'v49.db'}")
    SQLModel.metadata.create_all(engine)
    with engine.begin() as connection:
        # Today's tables put back in their step-49 names, holding one agent's work.
        for statement in [
            # Fields added since (leads, chosen skills, models, how a board opens) go first: at step 49 there were none.
            *(f"ALTER TABLE assistant DROP COLUMN {column}" for column in (
                "lead", "lead_boards", "lead_can", "led_by", "created_by",
                "chosen_skills", "skills_chosen_for", "skills_chosen_at", "skills_left_out", "model",
            )),
            "ALTER TABLE run DROP COLUMN lead",
            "ALTER TABLE run DROP COLUMN model",
            "ALTER TABLE board DROP COLUMN default_view",
            "ALTER TABLE board DROP COLUMN default_sort",
            "ALTER TABLE assistant RENAME TO agent",
            "ALTER TABLE assistant_trigger RENAME TO agent_trigger",
            "ALTER TABLE agent_trigger RENAME COLUMN assistant TO agent",
            "ALTER TABLE run RENAME COLUMN assistant TO agent",
            "ALTER TABLE run RENAME COLUMN assistant_id TO agent_id",
            "ALTER TABLE run_note RENAME COLUMN assistant TO agent",
            "ALTER TABLE board RENAME COLUMN assistants TO agents",
            "DROP INDEX ix_assistant_id",
            "CREATE UNIQUE INDEX ix_agent_id ON agent (id)",
            "DROP INDEX ix_assistant_trigger_assistant",
            "CREATE INDEX ix_agent_trigger_agent ON agent_trigger (agent)",
            "DROP INDEX ix_run_assistant",
            "CREATE INDEX ix_run_agent ON run (agent)",
            "DROP INDEX ix_run_note_assistant",
            "CREATE INDEX ix_run_note_agent ON run_note (agent)",
            "INSERT INTO agent (name, id, description, manifest, skills, addons, addon_instructions, active, "
            "created_at) VALUES ('scout', 'a1', '', '', '[]', '[]', '{}', 1, '2026-01-01')",
            "INSERT INTO agent_trigger (id, agent, kind, boards, from_authors, tags, days, time, instructions, "
            "active, created_at) VALUES ('t1', 'scout', 'mention', '[]', '[]', '[]', '[]', '', '', 1, '2026-01-01')",
            "INSERT INTO board (slug, name, description, agents, created_at) VALUES ('os', 'os', '', '[\"scout\"]', "
            "'2026-01-01')",
            "INSERT INTO entry (id, title, description, kind, source_name, source_url, media, visibility, tags, "
            "embedding, embedding_model, created_at, updated_at, added_by, board, run_id, writeup_text, readings, "
            "pinned, occurred_at) VALUES ('e1', 't', '', 'note', '', '', '[]', 'unlisted', '[]', NULL, '', "
            "'2026-01-01', '2026-01-01', 'agent:scout', 'os', NULL, '', '{}', 0, '2026-01-01')",
            "INSERT INTO entry_comment (id, entry_id, author, kind, text, run_id, mentions, created_at) "
            "VALUES ('c1', 'e1', 'agent:scout', 'finding', 'x', NULL, '[]', '2026-01-01')",
            "PRAGMA user_version = 49",
        ]:
            connection.execute(text(statement))
    SQLModel.metadata.create_all(engine)  # as on startup: the assistant tables, new and empty

    database_migrations.apply_migrations(engine, fresh_database=False)

    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA user_version")).scalar_one() == len(database_migrations.MIGRATIONS)
        assert connection.execute(text("SELECT name, id FROM assistant")).all() == [("scout", "a1")]
        assert connection.execute(text("SELECT assistant FROM assistant_trigger")).all() == [("scout",)]
        assert connection.execute(text("SELECT assistants FROM board")).all() == [('["scout"]',)]
        assert connection.execute(text("SELECT added_by FROM entry")).all() == [("assistant:scout",)]
        assert connection.execute(text("SELECT author FROM entry_comment")).all() == [("assistant:scout",)]
        assert connection.execute(text("SELECT lead, led_by, created_by FROM assistant")).all() == [(0, "", "owner")]
        tables = [row[0] for row in connection.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))]
    assert "agent" not in tables and "agent_trigger" not in tables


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
        # run_note as it was when these steps ran, before agents were called assistants.
        connection.execute(text("ALTER TABLE run_note RENAME COLUMN assistant TO agent"))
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
