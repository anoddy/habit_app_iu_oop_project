"""Shared pytest fixtures."""

from __future__ import annotations

import pytest

from habit_tracker.models.habit import Habit, HabitType, Periodicity
from habit_tracker.models.habit_event import HabitEvent
from habit_tracker.models.user import User
from habit_tracker.services.habit_manager import HabitManager
from habit_tracker.services.user_service import UserService
from habit_tracker.storage.sqlite_storage import SQLiteStorage


@pytest.fixture()
def storage() -> SQLiteStorage:
    """Provide a fresh in-memory SQLite storage instance for each test."""
    return SQLiteStorage(":memory:")


@pytest.fixture()
def user_service(storage: SQLiteStorage) -> UserService:
    """Provide a UserService backed by in-memory storage."""
    return UserService(storage)


@pytest.fixture()
def registered_user(user_service: UserService) -> User:
    """Register and return a demo user."""
    return user_service.register("testuser", "password123")


@pytest.fixture()
def habit_manager(storage: SQLiteStorage, registered_user: User) -> HabitManager:
    """Provide a HabitManager for the registered test user."""
    return HabitManager(storage, registered_user.user_id or 0)


@pytest.fixture()
def sample_habit(habit_manager: HabitManager) -> Habit:
    """Create and return a simple daily good habit."""
    return habit_manager.create_habit(
        name="Cold Shower",
        habit_type=HabitType.GOOD,
        periodicity=Periodicity.DAILY,
        category="Morning Routine",
        target_count=1,
    )


@pytest.fixture()
def weekly_habit(habit_manager: HabitManager) -> Habit:
    """Create and return a weekly habit."""
    return habit_manager.create_habit(
        name="Gym",
        habit_type=HabitType.GOOD,
        periodicity=Periodicity.WEEKLY,
        category="Fitness",
        target_count=1,
    )
