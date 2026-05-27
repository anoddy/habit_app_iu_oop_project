"""Additional analytics tests to cover weekly paths and edge cases."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest

from habit_tracker.analytics.analytics import (
    calculate_completion_rate,
    calculate_longest_streak,
    calculate_streak,
    get_struggling_habits,
)
from habit_tracker.models.habit import Habit, HabitType, Periodicity
from habit_tracker.models.habit_event import HabitEvent


def _utc(d: date) -> datetime:
    return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)


def _habit(hid: int, period: Periodicity = Periodicity.DAILY) -> Habit:
    h = Habit.create("H", HabitType.GOOD, period, "C", user_id=1)
    h.habit_id = hid
    return h


def _event(hid: int, d: date, count: int = 1) -> HabitEvent:
    return HabitEvent.create(habit_id=hid, count=count, logged_at=_utc(d))


class TestCalculateLongestStreakWeekly:
    def test_no_events_weekly(self) -> None:
        assert calculate_longest_streak([], Periodicity.WEEKLY) == 0

    def test_single_week(self) -> None:
        events = [_event(1, date(2026, 1, 5))]
        assert calculate_longest_streak(events, Periodicity.WEEKLY) == 1

    def test_four_consecutive_weeks(self) -> None:
        base = date(2026, 1, 5)
        events = [_event(1, base + timedelta(weeks=w)) for w in range(4)]
        assert calculate_longest_streak(events, Periodicity.WEEKLY) == 4

    def test_weekly_gap_breaks_streak(self) -> None:
        events = [
            _event(1, date(2026, 1, 5)),
            _event(1, date(2026, 1, 12)),
            _event(1, date(2026, 1, 26)),  # skips week 3
            _event(1, date(2026, 2, 2)),
        ]
        assert calculate_longest_streak(events, Periodicity.WEEKLY) == 2

    def test_current_weekly_streak_no_events(self) -> None:
        assert calculate_streak([], Periodicity.WEEKLY) == 0

    def test_current_weekly_streak_single(self) -> None:
        events = [_event(1, date(2026, 1, 5))]
        assert calculate_streak(events, Periodicity.WEEKLY) == 1


class TestCompletionRateWeekly:
    def test_weekly_full_completion(self) -> None:
        habit = _habit(1, Periodicity.WEEKLY)
        # 4 weeks: Jan 5 to Feb 1 (Mon–Mon)
        base = date(2026, 1, 5)
        events = [_event(1, base + timedelta(weeks=w)) for w in range(4)]
        rate = calculate_completion_rate(habit, events, date(2026, 1, 5), date(2026, 2, 1))
        assert rate == pytest.approx(1.0, abs=0.1)

    def test_weekly_no_events(self) -> None:
        habit = _habit(1, Periodicity.WEEKLY)
        rate = calculate_completion_rate(habit, [], date(2026, 1, 5), date(2026, 1, 25))
        assert rate == 0.0

    def test_weekly_invalid_range(self) -> None:
        habit = _habit(1, Periodicity.WEEKLY)
        rate = calculate_completion_rate(habit, [], date(2026, 2, 1), date(2026, 1, 1))
        assert rate == 0.0


class TestGetStrugglingHabitsWeekly:
    def test_struggling_weekly_habit(self) -> None:
        habit = _habit(1, Periodicity.WEEKLY)
        since = date(2026, 1, 5)
        until = date(2026, 2, 1)
        # Zero events → 0 % completion → struggling
        struggling = get_struggling_habits([habit], {}, since, until)
        assert len(struggling) == 1
        assert struggling[0][0].habit_id == 1
        assert struggling[0][1] == pytest.approx(0.0)

    def test_sorted_ascending_by_rate(self) -> None:
        h1 = _habit(1)
        h2 = _habit(2)
        since = date(2026, 1, 1)
        until = date(2026, 1, 10)
        # h2 has one event (better rate than h1 with zero)
        events_by_habit = {2: [_event(2, date(2026, 1, 1))]}
        struggling = get_struggling_habits([h1, h2], events_by_habit, since, until)
        # h1 should come first (lower rate)
        rates = [r for _, r in struggling]
        assert rates == sorted(rates)

    def test_empty_habits(self) -> None:
        result = get_struggling_habits([], {}, date(2026, 1, 1), date(2026, 1, 28))
        assert result == []
