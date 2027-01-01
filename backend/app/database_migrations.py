"""
Database migrations: changes to tables that already exist, applied in order on startup.

database.py creates missing tables, but never changes a table that's already in
the database. So when a field is added to (or renamed in) a models.py, add one
SQL statement to the end of MIGRATIONS. The database remembers how many steps
it has run (SQLite's `user_version`), so each step runs exactly once.

Never edit, reorder or remove a step once it's been deployed; add a new one instead.

A table that's new since the database last started is created whole, already
holding the columns later steps add to it. So a step that adds a column the
table already has is skipped: a database several steps behind (a restored
backup, a copy of the live one) still starts. Since agents were renamed
assistants (the steps at the end), that holds from step 49, where the live
database was; anything older is reseeded (scripts/seed_demo_entries.py).
"""

import re

from sqlalchemy import Engine, inspect, text

# One SQL statement per step, oldest first.
# Example: "ALTER TABLE entry ADD COLUMN location VARCHAR NOT NULL DEFAULT ''"
MIGRATIONS: list[str] = [
    "ALTER TABLE entry ADD COLUMN added_by VARCHAR NOT NULL DEFAULT 'owner'",
    "ALTER TABLE entry ADD COLUMN board VARCHAR NOT NULL DEFAULT 'home'",
    "CREATE INDEX IF NOT EXISTS ix_entry_board ON entry (board)",
    "ALTER TABLE agent ADD COLUMN tools JSON NOT NULL DEFAULT '[]'",
    "ALTER TABLE entry ADD COLUMN run_id VARCHAR",
    "CREATE INDEX IF NOT EXISTS ix_entry_run_id ON entry (run_id)",
    "ALTER TABLE agent_log_line ADD COLUMN run_id VARCHAR",
    "CREATE INDEX IF NOT EXISTS ix_agent_log_line_run_id ON agent_log_line (run_id)",
    "ALTER TABLE entry ADD COLUMN writeup_text VARCHAR NOT NULL DEFAULT ''",
    "ALTER TABLE entry ADD COLUMN readings JSON NOT NULL DEFAULT '{}'",
    "ALTER TABLE entry ADD COLUMN pinned BOOLEAN NOT NULL DEFAULT 0",
    # Kinds are kept lowercase from now on (entries/schemas.py); bring older ones in line.
    "UPDATE entry SET kind = CASE WHEN trim(kind) = '' THEN 'note' ELSE lower(trim(kind)) END",
    "ALTER TABLE run ADD COLUMN session_url VARCHAR NOT NULL DEFAULT ''",
    # Every token is a run: a run may reach several boards, and agents have no token of their own.
    "ALTER TABLE run ADD COLUMN boards JSON NOT NULL DEFAULT '[]'",
    "UPDATE run SET boards = json_array(board)",
    "ALTER TABLE run DROP COLUMN board",
    "DROP INDEX IF EXISTS ix_agent_token_hash",
    "ALTER TABLE agent DROP COLUMN token_hash",
    "ALTER TABLE agent ADD COLUMN skills JSON NOT NULL DEFAULT '[]'",
    # An agent's standing job lives on the agent; runs lose their task kind, note and
    # starting entry. SQLite can't drop a foreign-key column, so the run table is rebuilt.
    "ALTER TABLE agent ADD COLUMN manifest VARCHAR NOT NULL DEFAULT ''",
    "CREATE TABLE run_rebuilt (id VARCHAR NOT NULL PRIMARY KEY, agent VARCHAR NOT NULL, "
    "boards JSON, tools JSON, started_by VARCHAR NOT NULL, created_at DATETIME NOT NULL, "
    "expires_at DATETIME NOT NULL, finished_at DATETIME, session_url VARCHAR NOT NULL, summary VARCHAR NOT NULL)",
    "INSERT INTO run_rebuilt SELECT id, agent, boards, tools, started_by, created_at, expires_at, "
    "finished_at, session_url, summary FROM run",
    "DROP TABLE run",
    "ALTER TABLE run_rebuilt RENAME TO run",
    "CREATE INDEX IF NOT EXISTS ix_run_agent ON run (agent)",
    "CREATE INDEX IF NOT EXISTS ix_run_created_at ON run (created_at)",
    # Add-ons: an agent's outside tools (web, code, github) become its first add-ons, of the
    # same names (made on startup as built-in add-ons), and its runs' with them.
    "ALTER TABLE agent ADD COLUMN addons JSON NOT NULL DEFAULT '[]'",
    "UPDATE agent SET addons = COALESCE(tools, '[]')",
    "ALTER TABLE agent DROP COLUMN tools",
    "ALTER TABLE agent ADD COLUMN addon_instructions JSON NOT NULL DEFAULT '{}'",
    "ALTER TABLE run ADD COLUMN addons JSON NOT NULL DEFAULT '[]'",
    "UPDATE run SET addons = COALESCE(tools, '[]')",
    "ALTER TABLE run DROP COLUMN tools",
    # Agents get an id of their own, and each run the id of the agent it was issued to, so a
    # later agent given the same name doesn't inherit an earlier one's runs.
    "ALTER TABLE agent ADD COLUMN id VARCHAR NOT NULL DEFAULT ''",
    "UPDATE agent SET id = lower(hex(randomblob(4))) WHERE id = ''",
    "CREATE UNIQUE INDEX IF NOT EXISTS ix_agent_id ON agent (id)",
    "ALTER TABLE run ADD COLUMN agent_id VARCHAR NOT NULL DEFAULT ''",
    "UPDATE run SET agent_id = COALESCE((SELECT agent.id FROM agent WHERE agent.name = run.agent), '')",
    # The agent log splits up: what agents said about an entry becomes comments on it
    # (entry_comment, made on startup), plans and lines about no entry go on their run's own
    # record (run_note), and status lines go (the status stays on the agent).
    "INSERT INTO entry_comment (id, entry_id, author, kind, text, reply_to, run_id, created_at) "
    "SELECT id, entry_id, 'agent:' || agent, type, text, NULL, run_id, created_at FROM agent_log_line "
    "WHERE entry_id IS NOT NULL AND type IN ('thought', 'finding', 'question') "
    "AND entry_id IN (SELECT id FROM entry)",
    "INSERT INTO run_note (id, run_id, agent, board, type, text, created_at) "
    "SELECT id, run_id, agent, board, type, text, created_at FROM agent_log_line "
    "WHERE type = 'plan' OR (entry_id IS NULL AND type IN ('thought', 'finding', 'question'))",
    "DROP TABLE agent_log_line",
    # A comment can address teammates (@name), and a trigger (agent_trigger, made on startup) can
    # start a run for an agent; a run carries its task, how many hand-offs led to it, where its
    # sandbox was started, when its agent first called in and its status. The status moves from
    # the agent to its runs.
    "ALTER TABLE entry_comment ADD COLUMN mentions JSON NOT NULL DEFAULT '[]'",
    "ALTER TABLE run ADD COLUMN task VARCHAR NOT NULL DEFAULT ''",
    "ALTER TABLE run ADD COLUMN depth INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE run ADD COLUMN launched_on VARCHAR NOT NULL DEFAULT ''",
    "ALTER TABLE run ADD COLUMN started_at DATETIME",
    "ALTER TABLE run ADD COLUMN status VARCHAR NOT NULL DEFAULT ''",
    "UPDATE run SET started_at = created_at",
    "ALTER TABLE agent DROP COLUMN status",
    # Agents are called assistants (2026-12-05). On startup database.py has just made the new
    # assistant tables, empty; they go, and the old ones take their names, columns and indexes.
    "DROP TABLE IF EXISTS assistant_trigger",
    "DROP TABLE IF EXISTS assistant",
    "ALTER TABLE agent RENAME TO assistant",
    "ALTER TABLE agent_trigger RENAME TO assistant_trigger",
    "ALTER TABLE assistant_trigger RENAME COLUMN agent TO assistant",
    "ALTER TABLE run RENAME COLUMN agent TO assistant",
    "ALTER TABLE run RENAME COLUMN agent_id TO assistant_id",
    "ALTER TABLE run_note RENAME COLUMN agent TO assistant",
    "ALTER TABLE board RENAME COLUMN agents TO assistants",
    "DROP INDEX IF EXISTS ix_agent_id",
    "CREATE UNIQUE INDEX IF NOT EXISTS ix_assistant_id ON assistant (id)",
    "DROP INDEX IF EXISTS ix_agent_trigger_agent",
    "CREATE INDEX IF NOT EXISTS ix_assistant_trigger_assistant ON assistant_trigger (assistant)",
    "DROP INDEX IF EXISTS ix_run_agent",
    "CREATE INDEX IF NOT EXISTS ix_run_assistant ON run (assistant)",
    "DROP INDEX IF EXISTS ix_run_note_agent",
    "CREATE INDEX IF NOT EXISTS ix_run_note_assistant ON run_note (assistant)",
    "UPDATE entry SET added_by = 'assistant:' || substr(added_by, 7) WHERE added_by LIKE 'agent:%'",
    "UPDATE entry_comment SET author = 'assistant:' || substr(author, 7) WHERE author LIKE 'agent:%'",
    "UPDATE entrylink SET added_by = 'assistant:' || substr(added_by, 7) WHERE added_by LIKE 'agent:%'",
    # Leads (2026-12-06): the owner's lead grant on an assistant, which lead manages it and who made
    # it; a run of a lead carries the "lead" scope.
    "ALTER TABLE assistant ADD COLUMN lead BOOLEAN NOT NULL DEFAULT 0",
    "ALTER TABLE assistant ADD COLUMN lead_boards JSON NOT NULL DEFAULT '[]'",
    "ALTER TABLE assistant ADD COLUMN lead_can JSON NOT NULL DEFAULT '[]'",
    "ALTER TABLE assistant ADD COLUMN led_by VARCHAR NOT NULL DEFAULT ''",
    "ALTER TABLE assistant ADD COLUMN created_by VARCHAR NOT NULL DEFAULT 'owner'",
    "ALTER TABLE run ADD COLUMN lead BOOLEAN NOT NULL DEFAULT 0",
    # 2026-12-18: the studio chooses an assistant's skills from the catalog (assistants/skill_choice.py).
    "ALTER TABLE assistant ADD COLUMN chosen_skills JSON NOT NULL DEFAULT '[]'",
    "ALTER TABLE assistant ADD COLUMN skills_chosen_for VARCHAR NOT NULL DEFAULT ''",
    "ALTER TABLE assistant ADD COLUMN skills_chosen_at DATETIME",
    "ALTER TABLE assistant ADD COLUMN skills_left_out JSON NOT NULL DEFAULT '[]'",
    # A github add-on can name the repositories its runs' tokens reach (addons/github_access.py).
    "ALTER TABLE addon ADD COLUMN repositories JSON NOT NULL DEFAULT '[]'",
    "ALTER TABLE board ADD COLUMN default_view VARCHAR NOT NULL DEFAULT 'medium'",
    "ALTER TABLE board ADD COLUMN default_sort VARCHAR NOT NULL DEFAULT 'recent'",
    # When a run's token was last used (runs/live_runs.py). Its log is a new table, made on startup.
    "ALTER TABLE run ADD COLUMN last_called_at DATETIME",
    # The entry a triggered run is about, so its prompt can say what's there (runs/task_context.py).
    "ALTER TABLE run ADD COLUMN about_entry_id VARCHAR NOT NULL DEFAULT ''",
    # An assistant's own model for its runs, and the model each run was given.
    "ALTER TABLE assistant ADD COLUMN model VARCHAR NOT NULL DEFAULT ''",
    "ALTER TABLE run ADD COLUMN model VARCHAR NOT NULL DEFAULT ''",
]


def database_is_empty(engine: Engine) -> bool:
    """True before any table exists, i.e. a brand-new database."""
    return not inspect(engine).get_table_names()


def apply_migrations(engine: Engine, fresh_database: bool) -> None:
    """Run every step the database hasn't run yet."""
    with engine.begin() as connection:
        if fresh_database:
            # Tables were just created from models.py, so they already include every change.
            _set_version(connection, len(MIGRATIONS))
            return

        version = connection.execute(text("PRAGMA user_version")).scalar_one()
        for number, statement in enumerate(MIGRATIONS[version:], start=version + 1):
            if not _adds_a_column_already_there(connection, statement):
                connection.execute(text(statement))
            _set_version(connection, number)


_ADD_COLUMN = re.compile(r"^\s*ALTER\s+TABLE\s+(\w+)\s+ADD\s+COLUMN\s+(\w+)", re.IGNORECASE)


def _adds_a_column_already_there(connection, statement: str) -> bool:
    """True for "ALTER TABLE t ADD COLUMN c" when t already has c (create_all made it whole)."""
    match = _ADD_COLUMN.match(statement)
    if not match:
        return False
    table, column = match.groups()
    columns = connection.execute(text(f'PRAGMA table_info("{table}")')).all()
    return any(row[1] == column for row in columns)


def _set_version(connection, version: int) -> None:
    # PRAGMA can't take bound parameters; version is always our own integer.
    connection.execute(text(f"PRAGMA user_version = {int(version)}"))
