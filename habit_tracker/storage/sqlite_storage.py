"""SQLite-backed implementation of AbstractStorage."""

from __future__ import annotations

import logging
import sqlite3
from datetime import datetime, timezone
from typing import List, Optional

from habit_tracker.exceptions import StorageError
from habit_tracker.models.habit import Habit, HabitType, Periodicity
from habit_tracker.models.habit_event import HabitEvent
from habit_tracker.models.user import User
from habit_tracker.storage.base import AbstractStorage

logger = logging.getLogger(__name__)

_CREATE_USERS = """
CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    created_at    TEXT    NOT NULL
);
"""

_CREATE_HABITS = """
CREATE TABLE IF NOT EXISTS habits (
    habit_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(user_id),
    name         TEXT    NOT NULL,
    habit_type   TEXT    NOT NULL,
    periodicity  TEXT    NOT NULL,
    category     TEXT    NOT NULL,
    target_count INTEGER NOT NULL DEFAULT 1,
    created_at   TEXT    NOT NULL,
    is_active    INTEGER NOT NULL DEFAULT 1
);
"""

_CREATE_EVENTS = """
CREATE TABLE IF NOT EXISTS habit_events (
    event_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    habit_id  INTEGER NOT NULL REFERENCES habits(habit_id),
    logged_at TEXT    NOT NULL,
    count     INTEGER NOT NULL DEFAULT 1,
    note      TEXT    NOT NULL DEFAULT ''
);
"""


def _parse_dt(value: str) -> datetime:
    """Parse an ISO-8601 string stored in SQLite into an aware UTC datetime.

    Args:
        value: ISO-8601 datetime string (with or without timezone offset).

    Returns:
        Timezone-aware datetime in UTC.
    """
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


class SQLiteStorage(AbstractStorage):
    """Stores users, habits, and habit events in a local SQLite database.

    Uses constructor injection to receive the database path, making it
    straightforward to substitute an in-memory database during testing.

    Args:
        db_path: Path to the SQLite file, or ``":memory:"`` for tests.
    """

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        self._conn: Optional[sqlite3.Connection] = None
        self._init_db()

    # --- connection management --------------------------------------------

    def _get_conn(self) -> sqlite3.Connection:
        """Return the active connection, creating one if necessary.

        Returns:
            An open sqlite3.Connection with row_factory set.
        """
        if self._conn is None:
            self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA foreign_keys = ON")
        return self._conn

    def _init_db(self) -> None:
        """Create tables if they do not yet exist."""
        try:
            conn = self._get_conn()
            conn.execute(_CREATE_USERS)
            conn.execute(_CREATE_HABITS)
            conn.execute(_CREATE_EVENTS)
            conn.commit()
            logger.debug("Database initialised at %s", self._db_path)
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to initialise database: {exc}") from exc

    def close(self) -> None:
        """Close the underlying database connection."""
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    # --- users ------------------------------------------------------------

    def create_user(self, user: User) -> User:
        """Persist a new user.

        Args:
            user: Unpersisted User instance.

        Returns:
            User with user_id assigned.

        Raises:
            StorageError: On database failure.
        """
        try:
            conn = self._get_conn()
            cursor = conn.execute(
                "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                (user.username, user.password_hash, user.created_at.isoformat()),
            )
            conn.commit()
            user.user_id = cursor.lastrowid
            logger.info("Created user '%s' (id=%s)", user.username, user.user_id)
            return user
        except sqlite3.IntegrityError as exc:
            raise StorageError(f"Username '{user.username}' already exists.") from exc
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to create user: {exc}") from exc

    def get_user_by_username(self, username: str) -> Optional[User]:
        """Retrieve a user by username.

        Args:
            username: The username to search for.

        Returns:
            Matching User or None.
        """
        try:
            row = self._get_conn().execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()
            return self._row_to_user(row) if row else None
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to fetch user: {exc}") from exc

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Retrieve a user by primary key.

        Args:
            user_id: The user's primary key.

        Returns:
            Matching User or None.
        """
        try:
            row = self._get_conn().execute(
                "SELECT * FROM users WHERE user_id = ?", (user_id,)
            ).fetchone()
            return self._row_to_user(row) if row else None
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to fetch user: {exc}") from exc

    # --- habits -----------------------------------------------------------

    def create_habit(self, habit: Habit) -> Habit:
        """Persist a new habit.

        Args:
            habit: Unpersisted Habit instance.

        Returns:
            Habit with habit_id assigned.

        Raises:
            StorageError: On database failure.
        """
        try:
            conn = self._get_conn()
            cursor = conn.execute(
                """INSERT INTO habits
                   (user_id, name, habit_type, periodicity, category,
                    target_count, created_at, is_active)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    habit.user_id,
                    habit.name,
                    habit.habit_type.value,
                    habit.periodicity.value,
                    habit.category,
                    habit.target_count,
                    habit.created_at.isoformat(),
                    int(habit.is_active),
                ),
            )
            conn.commit()
            habit.habit_id = cursor.lastrowid
            logger.info("Created habit '%s' (id=%s)", habit.name, habit.habit_id)
            return habit
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to create habit: {exc}") from exc

    def get_habit_by_id(self, habit_id: int, user_id: int) -> Optional[Habit]:
        """Retrieve an active habit owned by the given user.

        Args:
            habit_id: The habit's primary key.
            user_id: The requesting user's ID.

        Returns:
            Matching Habit or None.
        """
        try:
            row = self._get_conn().execute(
                "SELECT * FROM habits WHERE habit_id = ? AND user_id = ? AND is_active = 1",
                (habit_id, user_id),
            ).fetchone()
            return self._row_to_habit(row) if row else None
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to fetch habit: {exc}") from exc

    def get_habits_by_user(self, user_id: int) -> List[Habit]:
        """Return all active habits for a user.

        Args:
            user_id: The requesting user's ID.

        Returns:
            List of active Habit instances.
        """
        try:
            rows = self._get_conn().execute(
                "SELECT * FROM habits WHERE user_id = ? AND is_active = 1 ORDER BY created_at",
                (user_id,),
            ).fetchall()
            return [self._row_to_habit(r) for r in rows]
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to fetch habits: {exc}") from exc

    def update_habit(self, habit: Habit) -> Habit:
        """Persist changes to an existing habit.

        Args:
            habit: Habit with updated fields.

        Returns:
            The updated Habit.
        """
        try:
            conn = self._get_conn()
            conn.execute(
                """UPDATE habits SET
                   name = ?, habit_type = ?, periodicity = ?, category = ?,
                   target_count = ?, is_active = ?
                   WHERE habit_id = ? AND user_id = ?""",
                (
                    habit.name,
                    habit.habit_type.value,
                    habit.periodicity.value,
                    habit.category,
                    habit.target_count,
                    int(habit.is_active),
                    habit.habit_id,
                    habit.user_id,
                ),
            )
            conn.commit()
            logger.info("Updated habit '%s' (id=%s)", habit.name, habit.habit_id)
            return habit
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to update habit: {exc}") from exc

    def delete_habit(self, habit_id: int, user_id: int) -> None:
        """Soft-delete a habit by setting is_active = 0.

        Args:
            habit_id: The habit's primary key.
            user_id: The requesting user's ID (access control).
        """
        try:
            conn = self._get_conn()
            conn.execute(
                "UPDATE habits SET is_active = 0 WHERE habit_id = ? AND user_id = ?",
                (habit_id, user_id),
            )
            conn.commit()
            logger.info("Deleted habit id=%s for user id=%s", habit_id, user_id)
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to delete habit: {exc}") from exc

    # --- habit events -----------------------------------------------------

    def create_event(self, event: HabitEvent) -> HabitEvent:
        """Persist a new habit event.

        Args:
            event: Unpersisted HabitEvent instance.

        Returns:
            HabitEvent with event_id assigned.
        """
        try:
            conn = self._get_conn()
            cursor = conn.execute(
                "INSERT INTO habit_events (habit_id, logged_at, count, note) VALUES (?, ?, ?, ?)",
                (event.habit_id, event.logged_at.isoformat(), event.count, event.note),
            )
            conn.commit()
            event.event_id = cursor.lastrowid
            logger.debug("Logged event for habit id=%s at %s", event.habit_id, event.logged_at)
            return event
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to create event: {exc}") from exc

    def get_events_by_habit(self, habit_id: int) -> List[HabitEvent]:
        """Return all events for a habit, ordered by date ascending.

        Args:
            habit_id: The habit's primary key.

        Returns:
            List of HabitEvent instances.
        """
        try:
            rows = self._get_conn().execute(
                "SELECT * FROM habit_events WHERE habit_id = ? ORDER BY logged_at",
                (habit_id,),
            ).fetchall()
            return [self._row_to_event(r) for r in rows]
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to fetch events: {exc}") from exc

    def get_events_by_user(self, user_id: int) -> List[HabitEvent]:
        """Return all events for all habits owned by a user.

        Args:
            user_id: The requesting user's ID.

        Returns:
            List of HabitEvent instances ordered by logged_at ascending.
        """
        try:
            rows = self._get_conn().execute(
                """SELECT e.* FROM habit_events e
                   JOIN habits h ON h.habit_id = e.habit_id
                   WHERE h.user_id = ?
                   ORDER BY e.logged_at""",
                (user_id,),
            ).fetchall()
            return [self._row_to_event(r) for r in rows]
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to fetch events: {exc}") from exc

    # --- row mappers ------------------------------------------------------

    @staticmethod
    def _row_to_user(row: sqlite3.Row) -> User:
        return User(
            user_id=row["user_id"],
            username=row["username"],
            password_hash=row["password_hash"],
            created_at=_parse_dt(row["created_at"]),
        )

    @staticmethod
    def _row_to_habit(row: sqlite3.Row) -> Habit:
        return Habit(
            habit_id=row["habit_id"],
            user_id=row["user_id"],
            name=row["name"],
            habit_type=HabitType(row["habit_type"]),
            periodicity=Periodicity(row["periodicity"]),
            category=row["category"],
            target_count=row["target_count"],
            created_at=_parse_dt(row["created_at"]),
            is_active=bool(row["is_active"]),
        )

    @staticmethod
    def _row_to_event(row: sqlite3.Row) -> HabitEvent:
        return HabitEvent(
            event_id=row["event_id"],
            habit_id=row["habit_id"],
            logged_at=_parse_dt(row["logged_at"]),
            count=row["count"],
            note=row["note"],
        )
