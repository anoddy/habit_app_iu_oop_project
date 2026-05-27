"""Tests for domain model classes."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from habit_tracker.models.habit import Habit, HabitType, Periodicity
from habit_tracker.models.habit_event import HabitEvent
from habit_tracker.models.user import User


class TestUser:
    """Tests for the User model."""

    def test_create_hashes_password(self) -> None:
        user = User.create("alice", "secret")
        assert user.password_hash != "secret"
        assert ":" in user.password_hash

    def test_verify_correct_password(self) -> None:
        user = User.create("alice", "secret")
        assert user.verify_password("secret") is True

    def test_verify_wrong_password(self) -> None:
        user = User.create("alice", "secret")
        assert user.verify_password("wrong") is False

    def test_username_stripped(self) -> None:
        user = User.create("  bob  ", "pass")
        assert user.username == "bob"

    def test_created_at_is_utc(self) -> None:
        user = User.create("carol", "pass")
        assert user.created_at.tzinfo is not None

    def test_user_id_initially_none(self) -> None:
        user = User.create("dave", "pass")
        assert user.user_id is None

    def test_repr(self) -> None:
        user = User(user_id=1, username="eve", password_hash="x:y")
        assert "eve" in repr(user)


class TestHabit:
    """Tests for the Habit model."""

    def test_create_habit(self) -> None:
        h = Habit.create("Run", HabitType.GOOD, Periodicity.DAILY, "Fitness", user_id=1)
        assert h.name == "Run"
        assert h.habit_type == HabitType.GOOD
        assert h.periodicity == Periodicity.DAILY
        assert h.is_active is True
        assert h.habit_id is None

    def test_name_stripped(self) -> None:
        h = Habit.create("  Run  ", HabitType.GOOD, Periodicity.DAILY, "Fitness", user_id=1)
        assert h.name == "Run"

    def test_target_count_minimum_one(self) -> None:
        h = Habit.create("Run", HabitType.GOOD, Periodicity.DAILY, "Fitness", user_id=1, target_count=0)
        assert h.target_count == 1

    def test_deactivate(self) -> None:
        h = Habit.create("Run", HabitType.GOOD, Periodicity.DAILY, "Fitness", user_id=1)
        h.deactivate()
        assert h.is_active is False

    def test_created_at_is_utc(self) -> None:
        h = Habit.create("Run", HabitType.GOOD, Periodicity.DAILY, "Fitness", user_id=1)
        assert h.created_at.tzinfo is not None

    def test_repr(self) -> None:
        h = Habit.create("Run", HabitType.GOOD, Periodicity.DAILY, "Fitness", user_id=1)
        h.habit_id = 5
        assert "Run" in repr(h)


class TestHabitEvent:
    """Tests for the HabitEvent model."""

    def test_create_event(self) -> None:
        e = HabitEvent.create(habit_id=1)
        assert e.habit_id == 1
        assert e.count == 1
        assert e.note == ""
        assert e.event_id is None

    def test_count_minimum_one(self) -> None:
        e = HabitEvent.create(habit_id=1, count=0)
        assert e.count == 1

    def test_custom_logged_at(self) -> None:
        dt = datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc)
        e = HabitEvent.create(habit_id=1, logged_at=dt)
        assert e.logged_at == dt

    def test_logged_at_defaults_utc(self) -> None:
        e = HabitEvent.create(habit_id=1)
        assert e.logged_at.tzinfo is not None

    def test_repr(self) -> None:
        e = HabitEvent.create(habit_id=7)
        assert "habit_id=7" in repr(e)
