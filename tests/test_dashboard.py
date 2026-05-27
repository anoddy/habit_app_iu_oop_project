"""Tests for AnalyticsDashboard."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from io import StringIO

import pytest
from rich.console import Console

from habit_tracker.models.habit import Habit, HabitType, Periodicity
from habit_tracker.services.habit_manager import HabitManager
from habit_tracker.ui.dashboard import AnalyticsDashboard


@pytest.fixture()
def console() -> Console:
    return Console(file=StringIO(), width=120)


@pytest.fixture()
def dashboard(habit_manager: HabitManager, console: Console) -> AnalyticsDashboard:
    return AnalyticsDashboard(habit_manager, console)


class TestShowHabits:
    def test_no_habits_prints_message(
        self, dashboard: AnalyticsDashboard, console: Console
    ) -> None:
        dashboard.show_habits()
        output = console.file.getvalue()  # type: ignore[union-attr]
        assert "No habits" in output

    def test_shows_habit_name(
        self,
        dashboard: AnalyticsDashboard,
        habit_manager: HabitManager,
        console: Console,
        sample_habit: Habit,
    ) -> None:
        dashboard.show_habits()
        output = console.file.getvalue()  # type: ignore[union-attr]
        assert "Cold Shower" in output


class TestShowStreaks:
    def test_shows_streaks_table(
        self,
        dashboard: AnalyticsDashboard,
        habit_manager: HabitManager,
        sample_habit: Habit,
        console: Console,
    ) -> None:
        today = datetime.now(timezone.utc)
        for offset in range(3):
            habit_manager.check_off(sample_habit.habit_id or 0, logged_at=today - timedelta(days=2 - offset))
        dashboard.show_streaks()
        output = console.file.getvalue()  # type: ignore[union-attr]
        assert "Cold Shower" in output

    def test_no_habits_message(
        self, dashboard: AnalyticsDashboard, console: Console
    ) -> None:
        dashboard.show_streaks()
        output = console.file.getvalue()  # type: ignore[union-attr]
        assert "No habits" in output


class TestShowGoodVsBad:
    def test_returns_summary_dict(
        self,
        dashboard: AnalyticsDashboard,
        habit_manager: HabitManager,
        sample_habit: Habit,
    ) -> None:
        habit_manager.check_off(sample_habit.habit_id or 0, count=4)
        result = dashboard.show_good_vs_bad_summary()
        assert result["good_completions"] == 4
        assert result["bad_occurrences"] == 0


class TestShowMonthlySummary:
    def test_no_events_shows_message(
        self,
        dashboard: AnalyticsDashboard,
        sample_habit: Habit,
        console: Console,
    ) -> None:
        dashboard.show_monthly_summary(sample_habit.habit_id or 0)
        output = console.file.getvalue()  # type: ignore[union-attr]
        assert "No events" in output

    def test_with_events_shows_table(
        self,
        dashboard: AnalyticsDashboard,
        habit_manager: HabitManager,
        sample_habit: Habit,
        console: Console,
    ) -> None:
        dt = datetime(2026, 5, 1, tzinfo=timezone.utc)
        habit_manager.check_off(sample_habit.habit_id or 0, logged_at=dt)
        dashboard.show_monthly_summary(sample_habit.habit_id or 0)
        output = console.file.getvalue()  # type: ignore[union-attr]
        assert "2026-05" in output


class TestShowCompletionRates:
    def test_no_habits_message(
        self, dashboard: AnalyticsDashboard, console: Console
    ) -> None:
        dashboard.show_completion_rates()
        output = console.file.getvalue()  # type: ignore[union-attr]
        assert "No habits" in output

    def test_shows_rate(
        self,
        dashboard: AnalyticsDashboard,
        habit_manager: HabitManager,
        sample_habit: Habit,
        console: Console,
    ) -> None:
        dashboard.show_completion_rates()
        output = console.file.getvalue()  # type: ignore[union-attr]
        assert "Cold Shower" in output


class TestShowStrugglingHabits:
    def test_all_on_track_message(
        self,
        dashboard: AnalyticsDashboard,
        habit_manager: HabitManager,
        sample_habit: Habit,
        console: Console,
    ) -> None:
        today = datetime.now(timezone.utc)
        for offset in range(28):
            habit_manager.check_off(sample_habit.habit_id or 0, logged_at=today - timedelta(days=27 - offset))
        dashboard.show_struggling_habits()
        output = console.file.getvalue()  # type: ignore[union-attr]
        assert "on track" in output
