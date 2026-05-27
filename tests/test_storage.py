"""Tests for SQLiteStorage — round-trip persistence checks."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from habit_tracker.exceptions import StorageError
from habit_tracker.models.habit import Habit, HabitType, Periodicity
from habit_tracker.models.habit_event import HabitEvent
from habit_tracker.models.user import User
from habit_tracker.storage.sqlite_storage import SQLiteStorage


@pytest.fixture()
def db() -> SQLiteStorage:
    return SQLiteStorage(":memory:")


@pytest.fixture()
def persisted_user(db: SQLiteStorage) -> User:
    return db.create_user(User.create("alice", "pass"))


@pytest.fixture()
def persisted_habit(db: SQLiteStorage, persisted_user: User) -> Habit:
    h = Habit.create("Running", HabitType.GOOD, Periodicity.DAILY, "Fitness", persisted_user.user_id or 0)
    return db.create_habit(h)


class TestUserStorage:
    def test_create_user_assigns_id(self, db: SQLiteStorage) -> None:
        user = db.create_user(User.create("bob", "pass"))
        assert user.user_id is not None
        assert user.user_id > 0

    def test_get_user_by_username(self, db: SQLiteStorage, persisted_user: User) -> None:
        found = db.get_user_by_username("alice")
        assert found is not None
        assert found.username == "alice"

    def test_get_user_by_username_missing(self, db: SQLiteStorage) -> None:
        assert db.get_user_by_username("nobody") is None

    def test_get_user_by_id(self, db: SQLiteStorage, persisted_user: User) -> None:
        found = db.get_user_by_id(persisted_user.user_id or 0)
        assert found is not None
        assert found.username == "alice"

    def test_get_user_by_id_missing(self, db: SQLiteStorage) -> None:
        assert db.get_user_by_id(9999) is None

    def test_duplicate_username_raises(self, db: SQLiteStorage) -> None:
        db.create_user(User.create("alice", "pass"))
        with pytest.raises(StorageError):
            db.create_user(User.create("alice", "other"))


class TestHabitStorage:
    def test_create_habit_assigns_id(self, db: SQLiteStorage, persisted_habit: Habit) -> None:
        assert persisted_habit.habit_id is not None

    def test_get_habit_by_id(self, db: SQLiteStorage, persisted_habit: Habit, persisted_user: User) -> None:
        found = db.get_habit_by_id(persisted_habit.habit_id or 0, persisted_user.user_id or 0)
        assert found is not None
        assert found.name == "Running"

    def test_get_habit_wrong_user_returns_none(self, db: SQLiteStorage, persisted_habit: Habit) -> None:
        assert db.get_habit_by_id(persisted_habit.habit_id or 0, 9999) is None

    def test_get_habits_by_user(self, db: SQLiteStorage, persisted_habit: Habit, persisted_user: User) -> None:
        habits = db.get_habits_by_user(persisted_user.user_id or 0)
        assert len(habits) == 1
        assert habits[0].name == "Running"

    def test_delete_habit_soft_deletes(self, db: SQLiteStorage, persisted_habit: Habit, persisted_user: User) -> None:
        db.delete_habit(persisted_habit.habit_id or 0, persisted_user.user_id or 0)
        habits = db.get_habits_by_user(persisted_user.user_id or 0)
        assert len(habits) == 0

    def test_update_habit(self, db: SQLiteStorage, persisted_habit: Habit, persisted_user: User) -> None:
        persisted_habit.name = "Swimming"
        db.update_habit(persisted_habit)
        found = db.get_habit_by_id(persisted_habit.habit_id or 0, persisted_user.user_id or 0)
        assert found is not None
        assert found.name == "Swimming"

    def test_isolates_habits_between_users(self, db: SQLiteStorage) -> None:
        u1 = db.create_user(User.create("u1", "p"))
        u2 = db.create_user(User.create("u2", "p"))
        db.create_habit(Habit.create("H1", HabitType.GOOD, Periodicity.DAILY, "C", u1.user_id or 0))
        assert db.get_habits_by_user(u2.user_id or 0) == []


class TestEventStorage:
    def test_create_event_assigns_id(self, db: SQLiteStorage, persisted_habit: Habit) -> None:
        event = db.create_event(HabitEvent.create(persisted_habit.habit_id or 0))
        assert event.event_id is not None

    def test_get_events_by_habit(self, db: SQLiteStorage, persisted_habit: Habit) -> None:
        db.create_event(HabitEvent.create(persisted_habit.habit_id or 0))
        db.create_event(HabitEvent.create(persisted_habit.habit_id or 0))
        events = db.get_events_by_habit(persisted_habit.habit_id or 0)
        assert len(events) == 2

    def test_get_events_by_user(self, db: SQLiteStorage, persisted_habit: Habit, persisted_user: User) -> None:
        db.create_event(HabitEvent.create(persisted_habit.habit_id or 0))
        events = db.get_events_by_user(persisted_user.user_id or 0)
        assert len(events) == 1

    def test_event_count_stored_correctly(self, db: SQLiteStorage, persisted_habit: Habit) -> None:
        db.create_event(HabitEvent.create(persisted_habit.habit_id or 0, count=5))
        events = db.get_events_by_habit(persisted_habit.habit_id or 0)
        assert events[0].count == 5
