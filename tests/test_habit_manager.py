"""Tests for HabitManager service."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest

from habit_tracker.exceptions import HabitAlreadyExistsError, HabitNotFoundError
from habit_tracker.models.habit import Habit, HabitType, Periodicity
from habit_tracker.services.habit_manager import HabitManager


class TestCreateHabit:
    def test_creates_habit_with_id(self, habit_manager: HabitManager) -> None:
        habit = habit_manager.create_habit("Meditation", HabitType.GOOD, Periodicity.DAILY, "Mindfulness")
        assert habit.habit_id is not None

    def test_duplicate_name_raises(self, habit_manager: HabitManager) -> None:
        habit_manager.create_habit("Meditation", HabitType.GOOD, Periodicity.DAILY, "Mindfulness")
        with pytest.raises(HabitAlreadyExistsError):
            habit_manager.create_habit("Meditation", HabitType.GOOD, Periodicity.DAILY, "Mindfulness")

    def test_case_insensitive_duplicate(self, habit_manager: HabitManager) -> None:
        habit_manager.create_habit("meditation", HabitType.GOOD, Periodicity.DAILY, "C")
        with pytest.raises(HabitAlreadyExistsError):
            habit_manager.create_habit("MEDITATION", HabitType.GOOD, Periodicity.DAILY, "C")


class TestGetHabits:
    def test_returns_empty_initially(self, habit_manager: HabitManager) -> None:
        assert habit_manager.get_habits() == []

    def test_returns_created_habits(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        habits = habit_manager.get_habits()
        assert len(habits) == 1
        assert habits[0].name == "Cold Shower"


class TestGetHabit:
    def test_get_existing_habit(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        found = habit_manager.get_habit(sample_habit.habit_id or 0)
        assert found.name == "Cold Shower"

    def test_get_missing_habit_raises(self, habit_manager: HabitManager) -> None:
        with pytest.raises(HabitNotFoundError):
            habit_manager.get_habit(9999)


class TestDeleteHabit:
    def test_delete_removes_from_list(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        habit_manager.delete_habit(sample_habit.habit_id or 0)
        assert habit_manager.get_habits() == []

    def test_delete_missing_habit_raises(self, habit_manager: HabitManager) -> None:
        with pytest.raises(HabitNotFoundError):
            habit_manager.delete_habit(9999)


class TestCheckOff:
    def test_check_off_creates_event(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        event = habit_manager.check_off(sample_habit.habit_id or 0)
        assert event.event_id is not None
        assert event.habit_id == sample_habit.habit_id

    def test_check_off_with_note(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        event = habit_manager.check_off(sample_habit.habit_id or 0, note="Felt great!")
        assert event.note == "Felt great!"

    def test_check_off_custom_count(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        event = habit_manager.check_off(sample_habit.habit_id or 0, count=3)
        assert event.count == 3

    def test_check_off_missing_habit_raises(self, habit_manager: HabitManager) -> None:
        with pytest.raises(HabitNotFoundError):
            habit_manager.check_off(9999)


class TestGetEvents:
    def test_get_events_empty(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        assert habit_manager.get_events(sample_habit.habit_id or 0) == []

    def test_get_events_after_checkoff(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        habit_manager.check_off(sample_habit.habit_id or 0)
        habit_manager.check_off(sample_habit.habit_id or 0)
        events = habit_manager.get_events(sample_habit.habit_id or 0)
        assert len(events) == 2

    def test_get_events_wrong_habit_raises(self, habit_manager: HabitManager) -> None:
        with pytest.raises(HabitNotFoundError):
            habit_manager.get_events(9999)


class TestStreaks:
    def test_streak_no_events(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        assert habit_manager.get_streak(sample_habit.habit_id or 0) == 0

    def test_streak_consecutive_days(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        today = datetime.now(timezone.utc)
        for offset in range(5):
            dt = today - timedelta(days=4 - offset)
            habit_manager.check_off(sample_habit.habit_id or 0, logged_at=dt)
        assert habit_manager.get_streak(sample_habit.habit_id or 0) == 5

    def test_longest_streak(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        today = datetime.now(timezone.utc)
        # 7-day run, gap, then 2-day run
        for offset in range(7):
            dt = today - timedelta(days=15 - offset)
            habit_manager.check_off(sample_habit.habit_id or 0, logged_at=dt)
        for offset in range(2):
            dt = today - timedelta(days=offset)
            habit_manager.check_off(sample_habit.habit_id or 0, logged_at=dt)
        assert habit_manager.get_longest_streak(sample_habit.habit_id or 0) == 7

    def test_global_longest_streak(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        today = datetime.now(timezone.utc)
        for offset in range(3):
            habit_manager.check_off(sample_habit.habit_id or 0, logged_at=today - timedelta(days=2 - offset))
        name, streak = habit_manager.get_global_longest_streak()
        assert streak == 3
        assert name == "Cold Shower"


class TestCompletionRate:
    def test_no_events_zero_rate(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        rate = habit_manager.get_completion_rate(sample_habit.habit_id or 0)
        assert rate == 0.0

    def test_full_completion_rate(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        today = datetime.now(timezone.utc)
        for offset in range(28):
            habit_manager.check_off(sample_habit.habit_id or 0, logged_at=today - timedelta(days=27 - offset))
        rate = habit_manager.get_completion_rate(sample_habit.habit_id or 0)
        assert rate == pytest.approx(1.0)


class TestGoodVsBadSummary:
    def test_summary_counts(self, habit_manager: HabitManager) -> None:
        good = habit_manager.create_habit("Run", HabitType.GOOD, Periodicity.DAILY, "C")
        bad = habit_manager.create_habit("Smoke", HabitType.BAD, Periodicity.DAILY, "C")
        habit_manager.check_off(good.habit_id or 0, count=2)
        habit_manager.check_off(bad.habit_id or 0, count=3)
        summary = habit_manager.get_good_vs_bad_summary()
        assert summary["good_completions"] == 2
        assert summary["bad_occurrences"] == 3


class TestMonthlyCountsForHabit:
    def test_monthly_counts(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        dt = datetime(2026, 3, 15, tzinfo=timezone.utc)
        habit_manager.check_off(sample_habit.habit_id or 0, count=5, logged_at=dt)
        monthly = habit_manager.get_monthly_counts_for(sample_habit.habit_id or 0)
        assert monthly.get("2026-03") == 5


class TestEditHabit:
    def test_edit_name(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        updated = habit_manager.edit_habit(sample_habit.habit_id or 0, name="Hot Shower")
        assert updated.name == "Hot Shower"

    def test_edit_category(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        updated = habit_manager.edit_habit(sample_habit.habit_id or 0, category="Wellness")
        assert updated.category == "Wellness"

    def test_edit_habit_type(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        updated = habit_manager.edit_habit(sample_habit.habit_id or 0, habit_type=HabitType.BAD)
        assert updated.habit_type == HabitType.BAD

    def test_edit_periodicity(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        updated = habit_manager.edit_habit(sample_habit.habit_id or 0, periodicity=Periodicity.WEEKLY)
        assert updated.periodicity == Periodicity.WEEKLY

    def test_edit_target_count(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        updated = habit_manager.edit_habit(sample_habit.habit_id or 0, target_count=3)
        assert updated.target_count == 3

    def test_edit_target_count_minimum_one(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        updated = habit_manager.edit_habit(sample_habit.habit_id or 0, target_count=0)
        assert updated.target_count == 1

    def test_edit_no_args_is_noop(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        updated = habit_manager.edit_habit(sample_habit.habit_id or 0)
        assert updated.name == sample_habit.name

    def test_edit_name_duplicate_raises(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        other = habit_manager.create_habit("Meditation", HabitType.GOOD, Periodicity.DAILY, "C")
        with pytest.raises(HabitAlreadyExistsError):
            habit_manager.edit_habit(sample_habit.habit_id or 0, name="Meditation")

    def test_edit_name_same_as_own_allowed(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        updated = habit_manager.edit_habit(sample_habit.habit_id or 0, name="Cold Shower")
        assert updated.name == "Cold Shower"

    def test_edit_missing_habit_raises(self, habit_manager: HabitManager) -> None:
        with pytest.raises(HabitNotFoundError):
            habit_manager.edit_habit(9999, name="X")

    def test_edit_persisted_after_fetch(self, habit_manager: HabitManager, sample_habit: Habit) -> None:
        habit_manager.edit_habit(sample_habit.habit_id or 0, name="Arctic Shower", category="Wellness")
        fetched = habit_manager.get_habit(sample_habit.habit_id or 0)
        assert fetched.name == "Arctic Shower"
        assert fetched.category == "Wellness"
