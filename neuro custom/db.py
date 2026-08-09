"""
db.py — the only place SQL lives. Plain sqlite3 (stdlib), no ORM, so the
whole persistence layer is readable in one file.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).resolve().parent / "neuropulse.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    display_name TEXT NOT NULL,
    profile_type TEXT NOT NULL CHECK (profile_type IN ('kid', 'adult')),
    avatar_color TEXT NOT NULL DEFAULT '#A855F7',
    color_scheme TEXT NOT NULL DEFAULT 'light' CHECK (color_scheme IN ('light', 'dark')),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS activity_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    activity_id TEXT NOT NULL,
    activity_name TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('kids_game', 'adult_exercise', 'stem_puzzle')),
    reps INTEGER NOT NULL DEFAULT 0,
    duration_seconds INTEGER NOT NULL DEFAULT 0,
    xp_earned INTEGER NOT NULL DEFAULT 0,
    accuracy INTEGER NOT NULL DEFAULT 0,
    logged_on TEXT NOT NULL DEFAULT (date('now')),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS plan_completion (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plan_item_id TEXT NOT NULL,
    completed_on TEXT NOT NULL DEFAULT (date('now')),
    UNIQUE(user_id, plan_item_id, completed_on)
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    sender TEXT NOT NULL CHECK (sender IN ('user', 'buddy')),
    message TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS biomechanics_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    activity_id TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('kids_game', 'adult_exercise', 'stem_puzzle')),
    knee_min_angle REAL,
    symmetry_score REAL,
    reaction_ms REAL,
    jump_explosion_index REAL,
    hip_alignment_score REAL,
    accuracy REAL,
    logged_on TEXT NOT NULL DEFAULT (date('now')),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS health_conditions (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    condition_id TEXT NOT NULL,
    PRIMARY KEY (user_id, condition_id)
);

CREATE TABLE IF NOT EXISTS session_state (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    category TEXT NOT NULL,
    activity_id TEXT NOT NULL,
    activity_name TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def _migrate(conn: sqlite3.Connection) -> None:
    """Best-effort ALTERs for columns added after someone may already have a
    neuropulse.db on disk. CREATE TABLE IF NOT EXISTS doesn't retrofit new
    columns onto an existing table, so this closes that gap by hand."""
    existing_columns = {row["name"] for row in conn.execute("PRAGMA table_info(users)")}
    if "color_scheme" not in existing_columns:
        conn.execute("ALTER TABLE users ADD COLUMN color_scheme TEXT NOT NULL DEFAULT 'light'")


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_db() as conn:
        conn.executescript(SCHEMA)
        _migrate(conn)


# ---- users -----------------------------------------------------------------

def create_user(username: str, password_hash: str, display_name: str, profile_type: str, avatar_color: str) -> int:
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO users (username, password_hash, display_name, profile_type, avatar_color) "
            "VALUES (?, ?, ?, ?, ?)",
            (username, password_hash, display_name, profile_type, avatar_color),
        )
        return cur.lastrowid


def get_user_by_username(username: str) -> Optional[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def get_user_by_id(user_id: int) -> Optional[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


# ---- activity log ------------------------------------------------------------

def log_activity(user_id: int, activity_id: str, activity_name: str, category: str,
                  reps: int, duration_seconds: int, xp_earned: int, accuracy: int) -> None:
    with get_db() as conn:
        conn.execute(
            "INSERT INTO activity_log (user_id, activity_id, activity_name, category, reps, "
            "duration_seconds, xp_earned, accuracy) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, activity_id, activity_name, category, reps, duration_seconds, xp_earned, accuracy),
        )


def get_today_activity(user_id: int) -> list[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM activity_log WHERE user_id = ? AND logged_on = date('now') ORDER BY created_at DESC",
            (user_id,),
        ).fetchall()


def get_recent_activity(user_id: int, limit: int = 10) -> list[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM activity_log WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()


def get_totals(user_id: int) -> sqlite3.Row:
    with get_db() as conn:
        return conn.execute(
            "SELECT COALESCE(SUM(xp_earned),0) AS total_xp, COALESCE(SUM(reps),0) AS total_reps, "
            "COUNT(*) AS total_sessions FROM activity_log WHERE user_id = ?",
            (user_id,),
        ).fetchone()


def get_streak_days(user_id: int) -> int:
    """Consecutive days (including today) with at least one logged activity."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT DISTINCT logged_on FROM activity_log WHERE user_id = ? ORDER BY logged_on DESC",
            (user_id,),
        ).fetchall()
    days = {r["logged_on"] for r in rows}
    streak = 0
    cursor = date.today()
    while cursor.isoformat() in days:
        streak += 1
        cursor = cursor.fromordinal(cursor.toordinal() - 1)
    return streak


# ---- daily plan completion ---------------------------------------------------

def mark_plan_item_done(user_id: int, plan_item_id: str) -> None:
    with get_db() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO plan_completion (user_id, plan_item_id) VALUES (?, ?)",
            (user_id, plan_item_id),
        )


def unmark_plan_item(user_id: int, plan_item_id: str) -> None:
    with get_db() as conn:
        conn.execute(
            "DELETE FROM plan_completion WHERE user_id = ? AND plan_item_id = ? AND completed_on = date('now')",
            (user_id, plan_item_id),
        )


def get_today_plan_completion(user_id: int) -> set[str]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT plan_item_id FROM plan_completion WHERE user_id = ? AND completed_on = date('now')",
            (user_id,),
        ).fetchall()
    return {r["plan_item_id"] for r in rows}


# ---- chat history --------------------------------------------------------------

def save_chat_message(user_id: int, sender: str, message: str) -> None:
    with get_db() as conn:
        conn.execute(
            "INSERT INTO chat_messages (user_id, sender, message) VALUES (?, ?, ?)",
            (user_id, sender, message),
        )


def get_chat_history(user_id: int, limit: int = 30) -> list[sqlite3.Row]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM chat_messages WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    return list(reversed(rows))


# ---- biomechanics log ------------------------------------------------------------

def log_biomechanics(
    user_id: int,
    activity_id: str,
    category: str,
    knee_min_angle: Optional[float],
    symmetry_score: Optional[float],
    reaction_ms: Optional[float],
    jump_explosion_index: Optional[float],
    hip_alignment_score: Optional[float],
    accuracy: Optional[float],
) -> None:
    with get_db() as conn:
        conn.execute(
            "INSERT INTO biomechanics_log (user_id, activity_id, category, knee_min_angle, symmetry_score, "
            "reaction_ms, jump_explosion_index, hip_alignment_score, accuracy) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, activity_id, category, knee_min_angle, symmetry_score, reaction_ms,
             jump_explosion_index, hip_alignment_score, accuracy),
        )


def get_biomechanics_history(user_id: int, limit: int = 60) -> list[sqlite3.Row]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM biomechanics_log WHERE user_id = ? ORDER BY created_at ASC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    return rows


def get_recent_biomechanics(user_id: int, limit: int = 10) -> list[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM biomechanics_log WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()


# ---- health conditions ------------------------------------------------------------

def get_health_conditions(user_id: int) -> set[str]:
    with get_db() as conn:
        rows = conn.execute("SELECT condition_id FROM health_conditions WHERE user_id = ?", (user_id,)).fetchall()
    return {r["condition_id"] for r in rows}


def set_health_conditions(user_id: int, condition_ids: list[str]) -> None:
    with get_db() as conn:
        conn.execute("DELETE FROM health_conditions WHERE user_id = ?", (user_id,))
        conn.executemany(
            "INSERT INTO health_conditions (user_id, condition_id) VALUES (?, ?)",
            [(user_id, c) for c in condition_ids],
        )


# ---- "continue where you left off" ------------------------------------------------

def update_last_activity(user_id: int, category: str, activity_id: str, activity_name: str) -> None:
    with get_db() as conn:
        conn.execute(
            "INSERT INTO session_state (user_id, category, activity_id, activity_name, updated_at) "
            "VALUES (?, ?, ?, ?, datetime('now')) "
            "ON CONFLICT(user_id) DO UPDATE SET category=excluded.category, activity_id=excluded.activity_id, "
            "activity_name=excluded.activity_name, updated_at=excluded.updated_at",
            (user_id, category, activity_id, activity_name),
        )


def get_last_activity(user_id: int) -> Optional[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute("SELECT * FROM session_state WHERE user_id = ?", (user_id,)).fetchone()


# ---- theme preference ---------------------------------------------------------------

def set_color_scheme(user_id: int, scheme: str) -> None:
    if scheme not in ("light", "dark"):
        scheme = "light"
    with get_db() as conn:
        conn.execute("UPDATE users SET color_scheme = ? WHERE id = ?", (scheme, user_id))


# ---- account data (transparency / export / deletion) ---------------------------------

def get_full_activity_history(user_id: int) -> list[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM activity_log WHERE user_id = ? ORDER BY created_at DESC", (user_id,)
        ).fetchall()


def get_full_biomechanics_history(user_id: int) -> list[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM biomechanics_log WHERE user_id = ? ORDER BY created_at DESC", (user_id,)
        ).fetchall()


def get_full_chat_history(user_id: int) -> list[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM chat_messages WHERE user_id = ? ORDER BY created_at ASC", (user_id,)
        ).fetchall()


def delete_user_account(user_id: int) -> None:
    """Deletes the user row; every related table cascades via ON DELETE
    CASCADE (activity log, biomechanics log, chat history, plan completion,
    health conditions, last-activity state). This is a hard, irreversible
    delete — the route calling this should re-confirm with a password."""
    with get_db() as conn:
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
