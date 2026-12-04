"""SQLite storage for Toth conversations, scoped to a save profile and thread."""

import json
from uuid import uuid4


GENERAL_THREAD = "general"


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def empty_state():
    return {"deck": None, "seed_id": None, "proposal": None, "facts": []}


def create_tables(db):
    statements = (
        """CREATE TABLE IF NOT EXISTS toth_threads (
            profile TEXT NOT NULL, thread TEXT NOT NULL, revision TEXT NOT NULL,
            payload TEXT NOT NULL, PRIMARY KEY (profile, thread)
        )""",
        """CREATE TABLE IF NOT EXISTS toth_messages (
            id INTEGER PRIMARY KEY, profile TEXT NOT NULL, thread TEXT NOT NULL, payload TEXT NOT NULL
        )""",
        """CREATE INDEX IF NOT EXISTS toth_messages_thread ON toth_messages(profile, thread, id)""",
        """CREATE INDEX IF NOT EXISTS toth_requests_thread ON toth_messages(profile, thread, id)
            WHERE json_extract(payload, '$.role') = 'user'""",
        """CREATE TABLE IF NOT EXISTS toth_turns (
            profile TEXT NOT NULL, thread TEXT NOT NULL, request_id TEXT NOT NULL, fingerprint TEXT NOT NULL,
            PRIMARY KEY (profile, thread, request_id)
        )""",
    )
    for statement in statements:
        db.execute(statement)


def migrate_legacy(db):
    db.execute("""
        INSERT INTO toth_messages(id, profile, thread, payload)
        SELECT id, profile, COALESCE(NULLIF(json_extract(payload, '$.deck_key'), ''), ?),
               CASE WHEN COALESCE(json_extract(payload, '$.deck_key'), '') IN ('', ?)
                    THEN json_remove(payload, '$.proposal') ELSE payload END
        FROM deck_ai_messages
    """, (GENERAL_THREAD, GENERAL_THREAD))
    # Old commits inserted exactly one user message and one receipt together.
    # Use their insertion order only for profiles with a complete correspondence.
    db.execute("""
        WITH messages AS (
            SELECT profile, thread, row_number() OVER (PARTITION BY profile ORDER BY id) AS sequence,
                   count(*) OVER (PARTITION BY profile) AS total
            FROM toth_messages WHERE json_extract(payload, '$.role') = 'user'
        ), receipts AS (
            SELECT profile, request_id, fingerprint,
                   row_number() OVER (PARTITION BY profile ORDER BY rowid) AS sequence,
                   count(*) OVER (PARTITION BY profile) AS total
            FROM deck_ai_turns
        )
        INSERT INTO toth_turns(profile, thread, request_id, fingerprint)
        SELECT m.profile, m.thread, r.request_id, r.fingerprint FROM messages m
        JOIN receipts r ON r.profile=m.profile AND r.sequence=m.sequence AND r.total=m.total
    """)
    for row in db.execute("SELECT profile, revision, payload FROM deck_ai_thread"):
        old = json.loads(row["payload"])
        deck = old.get("deck")
        active = (deck and deck.get("key")) or GENERAL_THREAD
        facts = old.get("facts", {})
        for thread in {key or GENERAL_THREAD for key in facts} | {active}:
            state = dict(empty_state(), facts=facts.get(thread, facts.get("", []) if thread == GENERAL_THREAD else []))
            revision = row["revision"] if thread == active else uuid4().hex
            if thread == active and thread != GENERAL_THREAD:
                proposal = old.get("proposal")
                if proposal is not None and proposal.get("deck_key") != thread:
                    proposal = None
                state.update(deck=deck, seed_id=old.get("seed_id"), proposal=proposal)
            db.execute("""INSERT INTO toth_threads(profile, thread, revision, payload)
                       VALUES (?, ?, ?, ?)""", (row["profile"], thread, revision, encode(state)))


class DeckThreads:
    def __init__(self, store):
        with store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            first_setup = not db.execute("PRAGMA table_info(toth_threads)").fetchall()
            create_tables(db)
            # Both the new tables and their imported data commit together.
            if first_setup and db.execute("PRAGMA table_info(deck_ai_thread)").fetchall():
                migrate_legacy(db)

    @staticmethod
    def read(db, profile, thread):
        query = "SELECT revision, payload FROM toth_threads WHERE profile=? AND thread=?"
        row = db.execute(query, (profile, thread)).fetchone()
        if row is None:
            db.execute("""INSERT OR IGNORE INTO toth_threads(profile, thread, revision, payload)
                       VALUES (?, ?, ?, ?)""", (profile, thread, uuid4().hex, encode(empty_state())))
            row = db.execute(query, (profile, thread)).fetchone()
        return {"revision": row["revision"], **json.loads(row["payload"])}

    @staticmethod
    def write(db, profile, thread, state):
        revision = uuid4().hex
        payload = {key: value for key, value in state.items() if key != "revision"}
        db.execute("""UPDATE toth_threads SET revision=?, payload=? WHERE profile=? AND thread=?""",
                   (revision, encode(payload), profile, thread))
        return {"revision": revision, **payload}

    @staticmethod
    def messages(db, profile, thread):
        rows = db.execute("SELECT payload FROM toth_messages WHERE profile=? AND thread=? ORDER BY id",
                          (profile, thread))
        return [json.loads(row["payload"]) for row in rows]

    @staticmethod
    def receipt(db, profile, thread, request_id):
        return db.execute("""SELECT fingerprint FROM toth_turns
                          WHERE profile=? AND thread=? AND request_id=?""", (profile, thread, request_id)).fetchone()

    @staticmethod
    def commit_turn(db, profile, thread, request_id, fingerprint, messages):
        db.executemany("INSERT INTO toth_messages(profile, thread, payload) VALUES (?, ?, ?)",
                       ((profile, thread, encode(message)) for message in messages))
        db.execute("INSERT INTO toth_turns(profile, thread, request_id, fingerprint) VALUES (?, ?, ?, ?)",
                   (profile, thread, request_id, fingerprint))

    @staticmethod
    def has_history(db, profile, thread):
        return db.execute("SELECT 1 FROM toth_messages WHERE profile=? AND thread=? LIMIT 1",
                          (profile, thread)).fetchone() is not None

    @staticmethod
    def reset_conversation(db, profile, thread, state):
        db.execute("DELETE FROM toth_messages WHERE profile=? AND thread=?", (profile, thread))
        db.execute("DELETE FROM toth_turns WHERE profile=? AND thread=?", (profile, thread))
        return DeckThreads.write(db, profile, thread, {**state, "proposal": None, "facts": [], "draft_goal": None})

    @staticmethod
    def move(db, profile, source, target):
        db.execute("""UPDATE toth_messages SET thread=?, payload=json_set(payload, '$.deck_key', ?)
                   WHERE profile=? AND thread=?""", (target, target, profile, source))
        db.execute("UPDATE toth_turns SET thread=? WHERE profile=? AND thread=?", (target, profile, source))
        db.execute("DELETE FROM toth_threads WHERE profile=? AND thread=?", (profile, source))


def archive_game_thread(db, profile, slot):
    """Archive a replaced slot's conversation in the caller's write transaction."""
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='toth_threads'").fetchone() is None:
        return
    thread = f"game-{slot}"
    archived = f"archived:{thread}:{uuid4().hex}"
    for table in ("toth_threads", "toth_messages", "toth_turns"):
        db.execute(f"UPDATE {table} SET thread=? WHERE profile=? AND thread=?", (archived, profile, thread))
    DeckThreads.read(db, profile, thread)
