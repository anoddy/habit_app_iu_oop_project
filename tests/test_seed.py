"""Tests for seed_user_habits and seed_database."""

from __future__ import annotations

import pytest

from habit_tracker.seed.seed_data import (
    DEFAULT_HABITS,
    DEMO_PASSWORD,
    DEMO_USERNAME,
    seed_database,
    seed_user_habits,
)
from habit_tracker.services.habit_manager import HabitManager
from habit_tracker.services.user_service import UserService
from habit_tracker.storage.sqlite_storage import SQLiteStorage


@pytest.fixture()
def db() -> SQLiteStorage:
    return SQLiteStorage(":memory:")


class TestSeedUserHabits:
    def test_creates_all_default_habits(self, db: SQLiteStorage) -> None:
        user = db.create_user(__import__("habit_tracker.models.user", fromlist=["User"]).User.create("u", "p"))
        seed_user_habits(db, user.user_id or 0)
        habits = db.get_habits_by_user(user.user_id or 0)
        assert len(habits) == len(DEFAULT_HABITS)

    def test_default_habits_have_correct_names(self, db: SQLiteStorage) -> None:
        user = db.create_user(__import__("habit_tracker.models.user", fromlist=["User"]).User.create("u", "p"))
        seed_user_habits(db, user.user_id or 0)
        habits = db.get_habits_by_user(user.user_id or 0)
        names = {h.name for h in habits}
        assert "Morning Meditation" in names
        assert "Morning Stretches" in names
        assert "Sauna" in names
        assert "Alcohol" in names
        assert "Kebab Teller" in names

    def test_idempotent_safe_to_call_twice(self, db: SQLiteStorage) -> None:
        user = db.create_user(__import__("habit_tracker.models.user", fromlist=["User"]).User.create("u", "p"))
        seed_user_habits(db, user.user_id or 0)
        seed_user_habits(db, user.user_id or 0)  # should not raise or duplicate
        habits = db.get_habits_by_user(user.user_id or 0)
        assert len(habits) == len(DEFAULT_HABITS)

    def test_different_users_are_isolated(self, db: SQLiteStorage) -> None:
        from habit_tracker.models.user import User
        u1 = db.create_user(User.create("u1", "p"))
        u2 = db.create_user(User.create("u2", "p"))
        seed_user_habits(db, u1.user_id or 0)
        seed_user_habits(db, u2.user_id or 0)
        h1 = db.get_habits_by_user(u1.user_id or 0)
        h2 = db.get_habits_by_user(u2.user_id or 0)
        assert len(h1) == len(DEFAULT_HABITS)
        assert len(h2) == len(DEFAULT_HABITS)
        # IDs must be different
        ids1 = {h.habit_id for h in h1}
        ids2 = {h.habit_id for h in h2}
        assert ids1.isdisjoint(ids2)

    def test_habits_categorised_correctly(self, db: SQLiteStorage) -> None:
        from habit_tracker.models.user import User
        user = db.create_user(User.create("u", "p"))
        seed_user_habits(db, user.user_id or 0)
        habits = db.get_habits_by_user(user.user_id or 0)
        by_name = {h.name: h for h in habits}
        from habit_tracker.models.habit import HabitType, Periodicity
        assert by_name["Morning Meditation"].category == "Good Habits"
        assert by_name["Sauna"].periodicity == Periodicity.WEEKLY
        assert by_name["Alcohol"].habit_type == HabitType.BAD
        assert by_name["Kebab Teller"].periodicity == Periodicity.WEEKLY


class TestSeedDatabase:
    def test_creates_demo_user(self, db: SQLiteStorage) -> None:
        seed_database(db)
        user = db.get_user_by_username(DEMO_USERNAME)
        assert user is not None

    def test_demo_user_can_login(self, db: SQLiteStorage) -> None:
        seed_database(db)
        svc = UserService(db)
        user = svc.login(DEMO_USERNAME, DEMO_PASSWORD)
        assert user.username == DEMO_USERNAME

    def test_demo_user_has_default_habits(self, db: SQLiteStorage) -> None:
        seed_database(db)
        user = db.get_user_by_username(DEMO_USERNAME)
        assert user is not None
        habits = db.get_habits_by_user(user.user_id or 0)
        assert len(habits) == len(DEFAULT_HABITS)

    def test_demo_user_has_sample_events(self, db: SQLiteStorage) -> None:
        seed_database(db)
        user = db.get_user_by_username(DEMO_USERNAME)
        assert user is not None
        events = db.get_events_by_user(user.user_id or 0)
        assert len(events) > 0

    def test_idempotent_second_call_is_noop(self, db: SQLiteStorage) -> None:
        seed_database(db)
        seed_database(db)  # should not raise or duplicate
        user = db.get_user_by_username(DEMO_USERNAME)
        assert user is not None
        habits = db.get_habits_by_user(user.user_id or 0)
        assert len(habits) == len(DEFAULT_HABITS)
