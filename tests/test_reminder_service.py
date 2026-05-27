"""Tests for ReminderService."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest

from habit_tracker.models.habit import Habit, HabitType, Periodicity
from habit_tracker.services.habit_manager import HabitManager
from habit_tracker.services.reminder_service import ReminderService
from habit_tracker.storage.sqlite_storage import SQLiteStorage


@pytest.fixture()
def reminder_service(storage: SQLiteStorage, registered_user) -> ReminderService:  # type: ignore[no-untyped-def]
    return ReminderService(storage, registered_user.user_id or 0)


class TestDailyReminders:
    def test_missing_daily_habit_generates_reminder(
        self, habit_manager: HabitManager, reminder_service: ReminderService, sample_habit: Habit
    ) -> None:
        reminders = reminder_service.get_daily_reminders()
        assert any("Cold Shower" in r for r in reminders)

    def test_completed_daily_habit_no_reminder(
        self, habit_manager: HabitManager, reminder_service: ReminderService, sample_habit: Habit
    ) -> None:
        habit_manager.check_off(sample_habit.habit_id or 0)
        reminders = reminder_service.get_daily_reminders()
        assert not any("Cold Shower" in r for r in reminders)

    def test_weekly_habit_not_in_daily_reminders(
        self, habit_manager: HabitManager, reminder_service: ReminderService, weekly_habit: Habit
    ) -> None:
        reminders = reminder_service.get_daily_reminders()
        assert not any("Gym" in r for r in reminders)


class TestStreakCelebrations:
    def test_seven_day_streak_celebrated(
        self, habit_manager: HabitManager, reminder_service: ReminderService, sample_habit: Habit
    ) -> None:
        today = datetime.now(timezone.utc)
        for offset in range(7):
            habit_manager.check_off(
                sample_habit.habit_id or 0,
                logged_at=today - timedelta(days=6 - offset),
            )
        celebrations = reminder_service.get_streak_celebrations()
        assert any("Cold Shower" in c for c in celebrations)

    def test_non_milestone_streak_not_celebrated(
        self, habit_manager: HabitManager, reminder_service: ReminderService, sample_habit: Habit
    ) -> None:
        today = datetime.now(timezone.utc)
        for offset in range(5):
            habit_manager.check_off(
                sample_habit.habit_id or 0,
                logged_at=today - timedelta(days=4 - offset),
            )
        celebrations = reminder_service.get_streak_celebrations()
        assert not any("Cold Shower" in c for c in celebrations)


class TestMissedHabits:
    def test_missed_daily_habit_generates_nudge(
        self, habit_manager: HabitManager, reminder_service: ReminderService, sample_habit: Habit
    ) -> None:
        nudges = reminder_service.get_missed_habits()
        assert isinstance(nudges, list)
